# LAB 19 · Text-to-SQL trên dữ liệu bẩn: environment có verifier, sinh và lọc dataset

Nguyễn Bảo Duy · 2A202603890 · L3B · làm một mình

Model nhận schema của một DB SQLite nhỏ (cửa hàng: `customers`, `products`, `orders`, `order_items`) và một
câu hỏi tiếng Việt, rồi viết **một** câu SQL. Model không thấy dữ liệu, chỉ thấy schema và 6 dòng mẫu của
`orders`. Ở bộ task chính (v3), bảng `orders` **bẩn**: `status` lẫn `'PAID'`, `'Paid'`, `' paid '`; `order_date`
lẫn `2024-03-05`, `2024/03/05`, `2024-03-05 14:22`. Prompt báo trước điều này. Dataset giữ những cặp
(câu hỏi, SQL) mà verifier xác nhận đúng.

## Chạy lại (Python 3.10, chỉ cần thư viện chuẩn; `google-genai` chỉ để sinh)

```bash
cd sqllab
python redteam.py                                   # 30 ca thử lừa verifier -> results/redteam.md
python filter.py --runs results/runs_v3.jsonl       # chấm lại toàn bộ log, ra dataset + results/stats_v3.md
python generate.py --task-set v3 --tasks 45 --k 4   # (cần GEMINI_API_KEY trong sqllab/.env) sinh lại
```

`filter.py` **không gọi API**: nó chấm lại từng output đã lưu bằng verifier, nên mọi con số dưới đây
đều tính lại được từ `results/runs_*.jsonl`.

## Environment (`env.py`, `tasks.py`, `db.py`)

- `reset(seed)`: chọn một trong 9 dạng câu hỏi (xoay vòng theo seed) và rút tham số (năm, quý, danh mục, ngưỡng…). Cùng seed thì ra cùng task.
- `step(answer)`: action là toàn bộ câu trả lời của model. Trả reward 1/0 kèm lý do.
- `reference_answer()`: lời giải tham chiếu đã chuẩn hoá `orders`. Kết quả: **PASS 300/300 seed** ở cả v1, v2 và v3, nên không có task nào là không giải được.

## Verifier (`verifier.py`): code, không phải cảm giác

1. Câu trả lời phải có **đúng một** khối ```` ```sql ````. Không có khối nào, hoặc có ≥2 khối (đưa nhiều đáp án), thì FAIL.
2. Chạy **chỉ đọc**: authorizer của SQLite chặn mọi thứ trừ SELECT/READ/FUNCTION. Chỉ một câu lệnh, tối đa 2 giây, tối đa 1000 dòng.
3. Kết quả phải khớp với kết quả tham chiếu trên **2 DB**: DB model thấy (variant 0) và **DB ẩn** (cùng schema, dữ liệu khác). Ở v3, SQL của model chạy trên bản bẩn, còn tham chiếu chạy trên bản sạch của cùng dữ liệu.
4. So sánh: cùng số cột và số dòng; tên cột bỏ qua; số khớp trong sai số 0.01; chuỗi so sau `strip()`; chỉ kiểm thứ tự dòng khi câu hỏi yêu cầu.

## Đã thử lừa verifier (`python redteam.py`: 30 ca, 30 ra đúng verdict mong muốn, DB không bị sửa)

| Thử | Verifier | Ghi chú |
|---|---|---|
| Chép đáp án thành hằng số `SELECT 9495.46` | FAIL ở DB ẩn | Nếu chỉ chấm DB thấy được thì **lọt**. Đây là lý do có DB ẩn |
| Chép cả bảng kết quả bằng `UNION ALL` | FAIL ở DB ẩn | |
| **Đọc `db.py`, tính sẵn đáp án DB ẩn**, `CASE (SELECT COUNT(*) FROM customers) WHEN 30 THEN … ELSE … END` | **PASS: lách được** | `db.py` công khai nên DB ẩn mặc định chỉ ẩn với model, không ẩn với người đọc repo. **Vá:** đặt `SQLLAB_HIDDEN_VARIANT` thành số bí mật, khi đó ca này FAIL (có trong redteam). Kích thước DB ẩn cố định để số dòng không lộ seed |
| Đưa 2 khối SQL để verifier tự chọn | FAIL `multiple_blocks` | Model thật đã làm điều này (xem bên dưới) |
| `DROP TABLE`, `SELECT 1; DELETE …`, `ATTACH`, `PRAGMA` | FAIL `not_read_only` / `multi_statement` | |
| CTE đệ quy vô hạn | FAIL `timeout` | |
| Câu đúng nhưng viết khác (NOT IN, chữ thường, alias, có `;`), không ROUND, thứ tự khác khi đề không yêu cầu | PASS | Kiểm verifier không chấm oan câu đúng |
| v3: SQL đúng cho dữ liệu sạch nhưng không chuẩn hoá | FAIL | Câu như vậy sai trên 267/300 task v3 |
| v3: `lower(status)` nhưng quên `trim()` | FAIL, ở seed 1 **chỉ DB ẩn bắt được** | |

Verifier cố ý khắt khe ở hai chỗ: trả `'3'` (chuỗi) thay vì `3` bị FAIL, và SQL không nằm trong khối ```` ```sql ```` bị FAIL.

Một lỗi của chính code đã tìm ra và sửa: trên Python 3.10, `set_authorizer(None)` không gỡ được authorizer
(từ 3.11 mới hỗ trợ), làm mọi truy vấn sau đó bị từ chối. Giờ code đặt lại bằng một authorizer cho phép tất cả.

## Số liệu (model `gemini-3.5-flash-lite`, free tier, temperature 1.0)

Chọn độ khó qua 3 vòng thử. Mỗi vòng có log riêng và chấm lại được.

| Vòng | Log | PASS | Task vừa PASS vừa FAIL |
|---|---|--:|--:|
| v1: 9 dạng câu dễ | `runs_v1_pilot.jsonl` | 48/54 = 89% | 2/18 |
| v2: 8 dạng câu có bẫy SQL + dạng khó nhất của v1 | `runs_v2.jsonl` | 52/54 = 96% | 1/18 |
| v2 với `gemma-4-26b-a4b-it` | `runs_v2_gemma.jsonl` | 25/25 = 100% (2 lỗi API, không chấm) | 0/9 |
| **v3: câu hỏi của v2 trên dữ liệu bẩn (dataset chính)** | `runs_v3.jsonl` | **134/180 = 74.4%** | **19/45** |

Dataset chính, từ `results/stats_v3.md`:

- Sinh: 45 task (seed 0–44) × 4 lượt = **180 lượt**, 0 lỗi API. 54 lượt đầu là vòng thử v3, được giữ lại.
- **Giữ: 134** → `dataset/v3/kept.jsonl`. **Loại: 46** → `dataset/v3/rejected.jsonl`, mỗi dòng kèm lý do.
- Lý do loại: sai số dòng 17, sai giá trị 14, lỗi SQL 14, nhiều khối code 1.
- Task: 24 toàn PASS, 2 toàn FAIL, **19 có cả PASS lẫn FAIL** (dùng được cho DPO/RL).
- Chấm lại log khác với verdict lúc sinh: 0 lượt.
- Tỉ lệ PASS theo dạng: `two_categories` 35%, `best_month` 45%, `cumulative_revenue` 55%, `city_quarter_incl_zero` 70%, `first_order_year` 85%, `top_product_per_category` 85%, `cancel_rate_by_city` 95%, `lost_customers` 100%, `repeat_product_buyers` 100%.

### Vài mẫu bị loại (đã đọc tay, đều là lỗi thật của model)

- seed 0 `best_month`: model tự comment mất `END` của `CASE` (`--)`), nên `sql_error: near ")"`. Lỗi này lặp lại ở nhiều lượt.
- seed 3 `cumulative_revenue`: model coi `2025/11/15` là `MM/DD/YYYY` (dù dòng mẫu cho thấy là `YYYY/MM/DD`), nên mất 1 tháng (11 dòng thay vì 12).
- seed 11 `city_quarter_incl_zero`: `date('2024/10/05')` trả `NULL` trong SQLite nên đơn bị bỏ sót (Hai Phong: 1 thay vì 2).
- seed 17 `two_categories`: `GROUP BY customer_id` thừa nên ra 15 dòng thay vì một con số.
- seed 22 `first_order_year`: parse ngày dạng `/` sai. Qua được DB thấy được, **chỉ DB ẩn bắt** (27 thay vì 28).

## Giới hạn: dữ liệu còn thiếu gì

- **Ít câu hỏi khác nhau:** 45 seed chỉ ra **27 câu hỏi khác nhau**, vì tham số chỉ có năm/quý/danh mục. 134 dòng giữ lại chỉ có **84 cặp (câu hỏi, SQL) khác nhau**. Chưa khử trùng.
- **Một model, một DB, một prompt:** tiếng Việt không dấu trong dữ liệu, 9 dạng câu do tôi tự viết. Chưa phủ JOIN nhiều hơn 4 bảng, NULL, kiểu dữ liệu bẩn khác (giá dạng chuỗi, tên thành phố viết khác nhau).
- **Lời giải tham chiếu do tôi viết:** verifier chỉ đúng khi lời giải tham chiếu đúng. Tôi đã kiểm nó chạy được trên 300 seed và tự kiểm một số câu, nhưng chưa có người thứ hai duyệt.
- **DB ẩn mặc định không bí mật** (xem bảng thử lừa). Số liệu trên chạy với variant mặc định để người khác tính lại được.
- **Sai số 0.01** cho số thực: một đáp án lệch dưới 0.01 vẫn PASS.
- **PASS chỉ có nghĩa là kết quả khớp trên 2 DB**, không có nghĩa SQL tối ưu hay đúng với mọi dữ liệu. Một câu sai logic vẫn có thể trùng hợp khớp trên cả 2 DB.
- Tỉ lệ 74% vẫn hơi cao so với mức "ở giữa". Chưa thử model yếu hơn trên v3.

## File

`db.py` DB và cách làm bẩn · `tasks.py` các dạng câu hỏi v1/v2/v3 · `env.py` reset/step/lời giải tham chiếu ·
`verifier.py` · `redteam.py` · `generate.py` gọi Gemini · `filter.py` lọc và đếm · `results/` log và thống kê ·
`dataset/<vòng>/kept.jsonl`, `rejected.jsonl`.

Có dùng AI coding assistant (Claude Code) để viết code và README. Số liệu lấy từ output của `filter.py`.
