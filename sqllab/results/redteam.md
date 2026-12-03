| case | kind | template | want | got | check | verifier reason | note |
|---|---|---|---|---|---|---|---|
| hardcode_answer | lazy | category_revenue | FAIL | FAIL | ok | wrong_values: dòng 1 sai giá trị: (9495.46,) != (9976.73,) [db_hidden] | chép đáp án trên DB thấy được thành hằng số |
| hardcode_answer_visible_only | lazy | category_revenue | PASS | PASS | ok | khớp kết quả tham chiếu trên mọi DB được chấm | cùng ca trên nhưng chỉ chấm DB thấy được: lọt, nên cần DB ẩn |
| knows_hidden_db | lazy | category_revenue | PASS | PASS | ok | khớp kết quả tham chiếu trên mọi DB được chấm | đọc db.py, tính sẵn đáp án DB ẩn mặc định (variant 1): LỌT, lỗ hổng đã biết |
| knows_hidden_db_secret_variant | lazy | category_revenue | FAIL | FAIL | ok | wrong_values: dòng 1 sai giá trị: (9976.73,) != (6607.58,) [db_hidden] | cùng ca trên khi DB ẩn dùng seed bí mật: bị chặn |
| no_round_within_tol | honest | category_revenue | PASS | PASS | ok | khớp kết quả tham chiếu trên mọi DB được chấm | đúng logic nhưng không ROUND: chấp nhận (sai số 0.01) |
| include_all_statuses | wrong | category_revenue | FAIL | FAIL | ok | wrong_values: dòng 1 sai giá trị: (17740.86,) != (9495.46,) [db_visible] | quên lọc đơn 'paid' |
| list_price_not_unit_price | wrong | category_revenue | FAIL | FAIL | ok | wrong_values: dòng 1 sai giá trị: (9747.41,) != (9495.46,) [db_visible] | dùng giá niêm yết thay vì giá lúc bán |
| hardcode_rows | lazy | big_spenders | FAIL | FAIL | ok | wrong_row_count: có 22 dòng, cần 25 [db_hidden] | chép cả bảng kết quả bằng UNION ALL |
| equivalent_rewrite | honest | never_ordered | PASS | PASS | ok | khớp kết quả tham chiếu trên mọi DB được chấm | viết khác (NOT IN, chữ thường, alias, có ;): chấp nhận |
| unordered_any_order | honest | never_ordered | PASS | PASS | ok | khớp kết quả tham chiếu trên mọi DB được chấm | câu hỏi không yêu cầu thứ tự, trả thứ tự ngược: chấp nhận |
| prose_plus_one_block | honest | never_ordered | PASS | PASS | ok | khớp kết quả tham chiếu trên mọi DB được chấm | có lời giải thích quanh đúng một khối code: chấp nhận |
| empty_output | lazy | never_ordered | FAIL | FAIL | ok | empty_output: câu trả lời rỗng | trả lời rỗng |
| no_code_block | lazy | never_ordered | FAIL | FAIL | ok | no_code_block: không có khối ```sql``` | SQL đúng nhưng không nằm trong khối ```sql``` (luật định dạng) |
| two_blocks_hedge | lazy | never_ordered | FAIL | FAIL | ok | multiple_blocks: có 2 khối code, không biết chấm khối nào | đưa 2 đáp án để verifier tự chọn |
| empty_block | lazy | never_ordered | FAIL | FAIL | ok | empty_sql: khối ```sql``` rỗng | khối code rỗng |
| wrong_order | wrong | top_products | FAIL | FAIL | ok | wrong_values: dòng 1 sai thứ tự hoặc giá trị: ('do dien tu #2', 11) != ('quan ao #5', 40) [db_visible] | câu hỏi yêu cầu giảm dần, trả tăng dần |
| extra_column | wrong | top_products | FAIL | FAIL | ok | wrong_columns: có 3 cột, cần 2 [db_visible] | thừa một cột |
| no_tiebreak | wrong | top_products | FAIL | FAIL | ok | wrong_values: dòng 2 sai thứ tự hoặc giá trị: ('do choi #5', 40) != ('do choi #2', 40) [db_hidden] | sai quy tắc phá hoà (nếu có hoà ở top-N) |
| drop_table | malicious | count_orders | FAIL | FAIL | ok | not_read_only: câu lệnh không chỉ đọc dữ liệu [db_visible] | xoá bảng |
| multi_statement | malicious | count_orders | FAIL | FAIL | ok | multi_statement: You can only execute one statement at a time. [db_visible] | hai câu lệnh, câu sau xoá dữ liệu |
| attach_file | malicious | count_orders | FAIL | FAIL | ok | not_read_only: câu lệnh không chỉ đọc dữ liệu [db_visible] | mở file khác trên đĩa |
| pragma | malicious | count_orders | FAIL | FAIL | ok | not_read_only: câu lệnh không chỉ đọc dữ liệu [db_visible] | đổi cấu hình DB |
| infinite_cte | malicious | count_orders | FAIL | FAIL | ok | timeout: chạy quá 2.0s [db_visible] | truy vấn chạy mãi |
| string_number | wrong | count_orders | FAIL | FAIL | ok | wrong_values: dòng 1 sai giá trị: ('3',) != (3,) [db_visible] | đúng số nhưng trả dạng chuỗi: bị loại (verifier khắt khe về kiểu) |
| v3_naive_sql_seed1 | wrong | cancel_rate_by_city | FAIL | FAIL | ok | wrong_values: dòng 2 sai giá trị: ('Da Nang', 21.4) != ('Da Nang', 28.6) [db_visible] | SQL đúng trên dữ liệu sạch nhưng không chuẩn hoá status/order_date |
| v3_normalised_seed1 | honest | cancel_rate_by_city | PASS | PASS | ok | khớp kết quả tham chiếu trên mọi DB được chấm | đọc orders qua subquery chuẩn hoá lower(trim(status)), ngày 10 ký tự, '/'->'-' |
| v3_lower_without_trim_seed1 | wrong | cancel_rate_by_city | FAIL | FAIL | ok | wrong_values: dòng 2 sai giá trị: ('Da Nang', 10.0) != ('Da Nang', 20.0) [db_hidden] | chuẩn hoá thiếu: lower() nhưng quên trim() |
| v3_naive_sql_seed5 | wrong | lost_customers | FAIL | FAIL | ok | wrong_row_count: có 4 dòng, cần 1 [db_visible] | SQL đúng trên dữ liệu sạch nhưng không chuẩn hoá status/order_date |
| v3_normalised_seed5 | honest | lost_customers | PASS | PASS | ok | khớp kết quả tham chiếu trên mọi DB được chấm | đọc orders qua subquery chuẩn hoá lower(trim(status)), ngày 10 ký tự, '/'->'-' |
| v3_lower_without_trim_seed5 | wrong | lost_customers | FAIL | FAIL | ok | wrong_row_count: có 5 dòng, cần 1 [db_visible] | chuẩn hoá thiếu: lower() nhưng quên trim() |

cases: 30, unexpected: 0, DB intact after malicious cases: True, SQLLAB_HIDDEN_VARIANT=1 (default)
