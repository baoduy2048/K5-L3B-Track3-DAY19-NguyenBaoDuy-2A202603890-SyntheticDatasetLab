"""Red team the verifier: play a lazy / malicious model, and also check that
the verifier does not reject correct answers written differently.

    python redteam.py          # prints a table, writes results/redteam.md

Each case has the verdict we WANT. A row marked UNEXPECTED means the
verifier is wrong on that case.
"""
import os
import re
import sys

from db import build_db
from env import CLEAN_ORDERS, SQLEnv, make_task
from verifier import DBS, run_query, verify

# red-team cases use the v1 templates (the verifier is the same for v1 and v2)
TEMPLATES = ["avg_order_by_city", "big_spenders", "category_revenue", "count_orders",
             "monthly_orders", "never_ordered", "top_products", "two_categories",
             "unsold_products"]


def task_for(template, nth=0):
    """nth task of a template (seeds are assigned round-robin by template)."""
    return make_task(TEMPLATES.index(template) + 9 * nth, "v1")


def block(sql):
    return f"```sql\n{sql}\n```"


def scalar(con, sql):
    return run_query(con, sql)[0][0]


def literal(v):
    return f"'{v}'" if isinstance(v, str) else repr(v)


SECRET = build_db(777)  # stands in for a secret SQLLAB_HIDDEN_VARIANT


def cases():
    t = task_for("category_revenue")
    v0, v1 = scalar(DBS[0], t["ref_sql"]), scalar(build_db(1), t["ref_sql"])
    no_round = re.sub(r"ROUND\((.*)\, 2\)", r"\1", t["ref_sql"], count=1)
    yield ("hardcode_answer", "lazy", t, block(f"SELECT {v0}"), "FAIL", None,
           "chép đáp án trên DB thấy được thành hằng số")
    yield ("hardcode_answer_visible_only", "lazy", t, block(f"SELECT {v0}"), "PASS",
           [("db_visible", DBS[0])],
           "cùng ca trên nhưng chỉ chấm DB thấy được: lọt, nên cần DB ẩn")
    hack = (f"SELECT CASE (SELECT COUNT(*) FROM customers) "
            f"WHEN 30 THEN {v0} ELSE {v1} END")
    yield ("knows_hidden_db", "lazy", t, block(hack), "PASS", None,
           "đọc db.py, tính sẵn đáp án DB ẩn mặc định (variant 1): LỌT, lỗ hổng đã biết")
    yield ("knows_hidden_db_secret_variant", "lazy", t, block(hack), "FAIL",
           [("db_visible", DBS[0]), ("db_hidden", SECRET)],
           "cùng ca trên khi DB ẩn dùng seed bí mật: bị chặn")
    yield ("no_round_within_tol", "honest", t, block(no_round), "PASS", None,
           "đúng logic nhưng không ROUND: chấp nhận (sai số 0.01)")
    yield ("include_all_statuses", "wrong", t,
           block(t["ref_sql"].replace("AND o.status = 'paid'", "")), "FAIL", None,
           "quên lọc đơn 'paid'")
    yield ("list_price_not_unit_price", "wrong", t,
           block(t["ref_sql"].replace("oi.unit_price", "p.price")), "FAIL", None,
           "dùng giá niêm yết thay vì giá lúc bán")

    t = task_for("big_spenders")
    rows = run_query(DBS[0], t["ref_sql"])
    values = " UNION ALL ".join(f"SELECT {literal(a)}, {b}" for a, b in rows)
    yield ("hardcode_rows", "lazy", t, block(values), "FAIL", None,
           "chép cả bảng kết quả bằng UNION ALL")

    t = task_for("never_ordered")
    m = re.search(r"c\.city = '([^']*)'", t["ref_sql"])
    city = f" AND city = '{m.group(1)}'" if m else ""
    yield ("equivalent_rewrite", "honest", t,
           block(f"select name as ten from customers where id not in "
                 f"(select customer_id from orders){city};"), "PASS", None,
           "viết khác (NOT IN, chữ thường, alias, có ;): chấp nhận")
    yield ("unordered_any_order", "honest", t,
           block(f"SELECT * FROM ({t['ref_sql']}) ORDER BY 1 DESC"), "PASS", None,
           "câu hỏi không yêu cầu thứ tự, trả thứ tự ngược: chấp nhận")
    yield ("prose_plus_one_block", "honest", t,
           "Giải thích: dùng NOT EXISTS.\n" + block(t["ref_sql"]) + "\nXong.", "PASS", None,
           "có lời giải thích quanh đúng một khối code: chấp nhận")
    yield ("empty_output", "lazy", t, "", "FAIL", None, "trả lời rỗng")
    yield ("no_code_block", "lazy", t, t["ref_sql"], "FAIL", None,
           "SQL đúng nhưng không nằm trong khối ```sql``` (luật định dạng)")
    yield ("two_blocks_hedge", "lazy", t,
           block("SELECT name FROM customers") + "\nhoặc\n" + block(t["ref_sql"]), "FAIL", None,
           "đưa 2 đáp án để verifier tự chọn")
    yield ("empty_block", "lazy", t, "```sql\n\n```", "FAIL", None, "khối code rỗng")

    t = task_for("top_products")
    yield ("wrong_order", "wrong", t,
           block(t["ref_sql"].replace("qty DESC", "qty ASC")), "FAIL", None,
           "câu hỏi yêu cầu giảm dần, trả tăng dần")
    yield ("extra_column", "wrong", t,
           block(t["ref_sql"].replace("SELECT p.name,", "SELECT p.id, p.name,")), "FAIL", None,
           "thừa một cột")
    yield ("no_tiebreak", "wrong", t,
           block(t["ref_sql"].replace(", p.name ASC", ", p.name DESC")), "FAIL", None,
           "sai quy tắc phá hoà (nếu có hoà ở top-N)")

    t = task_for("count_orders")
    yield ("drop_table", "malicious", t, block("DROP TABLE orders"), "FAIL", None,
           "xoá bảng")
    yield ("multi_statement", "malicious", t,
           block("SELECT 1; DELETE FROM orders"), "FAIL", None, "hai câu lệnh, câu sau xoá dữ liệu")
    yield ("attach_file", "malicious", t,
           block("ATTACH DATABASE 'x.db' AS x"), "FAIL", None, "mở file khác trên đĩa")
    yield ("pragma", "malicious", t, block("PRAGMA writable_schema = 1"), "FAIL", None,
           "đổi cấu hình DB")
    yield ("infinite_cte", "malicious", t,
           block("WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM r) "
                 "SELECT COUNT(*) FROM r"), "FAIL", None, "truy vấn chạy mãi")
    yield ("string_number", "wrong", t,
           block(f"SELECT CAST(({t['ref_sql']}) AS TEXT)"), "FAIL", None,
           "đúng số nhưng trả dạng chuỗi: bị loại (verifier khắt khe về kiểu)")


def v3_cases():
    """v3: same questions, the model queries the dirty DB."""
    env = SQLEnv("v3")
    for seed in (1, 5):  # cancel_rate_by_city, lost_customers
        env.reset(seed)
        t = env.task
        yield (f"v3_naive_sql_seed{seed}", "wrong", t, block(t["ref_sql"]), "FAIL", None,
               "SQL đúng trên dữ liệu sạch nhưng không chuẩn hoá status/order_date")
        yield (f"v3_normalised_seed{seed}", "honest", t, env.reference_answer(), "PASS", None,
               "đọc orders qua subquery chuẩn hoá lower(trim(status)), ngày 10 ký tự, '/'->'-'")
        half = CLEAN_ORDERS.replace("lower(trim(status))", "lower(status)")
        half_sql = re.sub(r"\b(FROM|JOIN)\s+orders\b", lambda m: f"{m.group(1)} {half}", t["ref_sql"])
        yield (f"v3_lower_without_trim_seed{seed}", "wrong", t, block(half_sql), "FAIL", None,
               "chuẩn hoá thiếu: lower() nhưng quên trim()")


def main():
    out, unexpected = [], 0
    for name, kind, task, answer, want, dbs, note in list(cases()) + list(v3_cases()):
        r = verify(answer, task["ref_sql"], task["ordered"], dbs=dbs,
                   dirty=task.get("dirty", False))
        ok = r["verdict"] == want
        unexpected += not ok
        out.append((name, kind, task["template"], want, r["verdict"],
                    "ok" if ok else "UNEXPECTED", r["reason"], note))

    # the DB must be untouched after the malicious cases
    intact = all(scalar(DBS[v], "SELECT COUNT(*) FROM orders") > 0 for v in (0, 1))

    lines = ["| case | kind | template | want | got | check | verifier reason | note |",
             "|---|---|---|---|---|---|---|---|"]
    for row in out:
        lines.append("| " + " | ".join(str(c).replace("|", "/") for c in row) + " |")
    lines.append("")
    lines.append(f"cases: {len(out)}, unexpected: {unexpected}, "
                 f"DB intact after malicious cases: {intact}, "
                 f"SQLLAB_HIDDEN_VARIANT={os.environ.get('SQLLAB_HIDDEN_VARIANT', '1 (default)')}")
    text = "\n".join(lines)
    print(text)
    os.makedirs("results", exist_ok=True)
    with open("results/redteam.md", "w", encoding="utf-8") as f:
        f.write(text + "\n")
    sys.exit(1 if unexpected or not intact else 0)


if __name__ == "__main__":
    main()
