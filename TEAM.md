# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): NguyenBaoDuy
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/baoduy2048/K5-L3B-Track3-DAY19-NguyenBaoDuy-2A202603890-SyntheticDatasetLab
- Task nhóm chọn: Text-to-SQL trên DB SQLite có dữ liệu bẩn; verifier so kết quả truy vấn với lời giải tham chiếu trên DB thấy được và một DB ẩn

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Nguyễn Bảo Duy | 2A202603890 | Environment, Verifier, Dataset và README (làm một mình) |
|   2 |           |      |     |
|   3 |           |      |     |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## NguyenBaoDuy-2A202603890

### Phần việc phụ trách

Cả hai phần. Phần 1: `sqllab/db.py`, `tasks.py`, `env.py`, `verifier.py`, `redteam.py`. Phần 2: `sqllab/generate.py`, `filter.py`, `results/`, `dataset/`.

### Đóng góp cụ thể

- **Task:** model nhận schema và câu hỏi tiếng Việt, viết một câu SQLite. Bộ chính v3 có 9 dạng câu, chạy trên bảng `orders` có `status` và `order_date` không nhất quán.
- **Verifier:** câu trả lời phải có đúng 1 khối ```` ```sql ````; truy vấn chạy chỉ đọc (authorizer), 1 câu lệnh, tối đa 2 giây và 1000 dòng; kết quả phải khớp lời giải tham chiếu trên DB thấy được **và** DB ẩn (sai số 0.01, thứ tự chỉ kiểm khi đề yêu cầu).
- **Thử lừa:** 30 ca trong `redteam.py`, cả 30 ra đúng verdict mong muốn. Hardcode đáp án bị DB ẩn chặn. Ca **lách được**: đọc `db.py` để tính sẵn đáp án DB ẩn mặc định. Vá bằng seed bí mật `SQLLAB_HIDDEN_VARIANT`, có ca kiểm chứng.
- **Dataset** (`gemini-3.5-flash-lite`): sinh 180 lượt (45 task × 4), giữ 134, loại 46 (sai số dòng 17, sai giá trị 14, lỗi SQL 14, nhiều khối code 1). 19/45 task có cả PASS lẫn FAIL. Trước đó có 3 vòng thử (v1 89%, v2 96%, Gemma trên v2 100%), dẫn tới quyết định làm bẩn dữ liệu.
- Có dùng AI coding assistant (Claude Code) để viết code và README; số liệu lấy từ output của script.

### Bằng chứng

- Tính lại số liệu (không gọi API): `cd sqllab && python filter.py --runs results/runs_v3.jsonl` → `results/stats_v3.md`.
- Thử lừa verifier: `cd sqllab && python redteam.py` → `results/redteam.md`.
- Log từng lượt: `sqllab/results/runs_v1_pilot.jsonl`, `runs_v2.jsonl`, `runs_v2_gemma.jsonl`, `runs_v3.jsonl`.
- Chưa làm: chưa khử trùng dataset (27 câu hỏi khác nhau, 84 cặp câu hỏi–SQL khác nhau trong 134 dòng giữ); chưa thử model yếu hơn trên v3. Đã ghi trong README.
