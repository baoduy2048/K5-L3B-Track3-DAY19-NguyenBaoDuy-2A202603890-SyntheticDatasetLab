"""Verifier: PASS / FAIL with a reason, decided by code only.

Rules, in order:
 1. The answer must contain exactly one ```sql ...``` code block.
 2. The query is run read-only (an SQLite authorizer denies anything other
    than reading), as a single statement, under a time limit and a row cap.
 3. Its result must equal the reference query's result on the visible DB
    (variant 0) AND on a hidden DB with the same schema but different rows
    (variant 1). This blocks hardcoded answers like `SELECT 1234.5`.
 4. Comparison: same number of columns and rows; column names are ignored;
    numbers equal within 0.01; strings compared after strip(); row order is
    checked only when the question fixes it (ordered=True).
"""
import os
import re
import sqlite3
import time

from db import build_db

# The hidden DB variant defaults to 1 so anyone can re-run the numbers.
# db.py is public, so variant 1 is only hidden from the model, not from a
# reader of this repo (see redteam.py case "knows_hidden_db"). For a real
# run set SQLLAB_HIDDEN_VARIANT to a secret number.
HIDDEN_VARIANT = int(os.environ.get("SQLLAB_HIDDEN_VARIANT", "1"))
DBS = {0: build_db(0), 1: build_db(HIDDEN_VARIANT)}
# v3 tasks: the model's query runs on the dirty copy, the reference query on
# the clean copy of the same rows.
DIRTY_DBS = {0: build_db(0, dirty=True), 1: build_db(HIDDEN_VARIANT, dirty=True)}
MAX_ROWS = 1000
TIME_LIMIT_S = 2.0
TOL = 0.01

ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ,
                   sqlite3.SQLITE_FUNCTION}
if hasattr(sqlite3, "SQLITE_RECURSIVE"):
    ALLOWED_ACTIONS.add(sqlite3.SQLITE_RECURSIVE)

BLOCK_RE = re.compile(r"```[ \t]*(sql|sqlite)?[ \t]*\n(.*?)```", re.S | re.I)


class QueryError(Exception):
    pass


def extract_sql(text: str):
    """Return (sql, None) or (None, reason)."""
    if not text or not text.strip():
        return None, "empty_output: câu trả lời rỗng"
    blocks = BLOCK_RE.findall(text)
    if len(blocks) == 0:
        return None, "no_code_block: không có khối ```sql```"
    if len(blocks) > 1:
        return None, f"multiple_blocks: có {len(blocks)} khối code, không biết chấm khối nào"
    sql = blocks[0][1].strip().rstrip(";").strip()
    if not sql:
        return None, "empty_sql: khối ```sql``` rỗng"
    return sql, None


def _authorizer(action, *_):
    return sqlite3.SQLITE_OK if action in ALLOWED_ACTIONS else sqlite3.SQLITE_DENY


def _allow_all(*_):
    return sqlite3.SQLITE_OK


def run_query(con: sqlite3.Connection, sql: str):
    deadline = time.monotonic() + TIME_LIMIT_S
    con.set_authorizer(_authorizer)
    con.set_progress_handler(lambda: int(time.monotonic() > deadline), 10_000)
    try:
        cur = con.execute(sql)
        if cur.description is None:
            raise QueryError("not_a_query: câu lệnh không trả về bảng")
        rows = cur.fetchmany(MAX_ROWS + 1)
        if len(rows) > MAX_ROWS:
            raise QueryError(f"too_many_rows: trả về hơn {MAX_ROWS} dòng")
        return rows
    except sqlite3.DatabaseError as e:  # includes authorizer denials
        msg = str(e)
        if "interrupted" in msg:
            raise QueryError(f"timeout: chạy quá {TIME_LIMIT_S}s") from e
        if "not authorized" in msg:
            raise QueryError("not_read_only: câu lệnh không chỉ đọc dữ liệu") from e
        raise QueryError(f"sql_error: {msg}") from e
    except sqlite3.Warning as e:  # e.g. "You can only execute one statement at a time."
        raise QueryError(f"multi_statement: {e}") from e
    except (sqlite3.ProgrammingError, ValueError, OverflowError) as e:
        raise QueryError(f"sql_error: {e}") from e
    finally:
        # set_authorizer(None) only clears the authorizer on Python >= 3.11;
        # on 3.10 it leaves every later statement "not authorized".
        con.set_authorizer(_allow_all)
        con.set_progress_handler(None, 0)


def _cell_key(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return (0, round(float(v), 2), "")
    if v is None:
        return (1, 0.0, "")
    return (2, 0.0, str(v).strip())


def _cells_equal(a, b):
    ka, kb = _cell_key(a), _cell_key(b)
    if ka[0] != kb[0]:
        return False
    if ka[0] == 0:
        return abs(float(a) - float(b)) <= TOL
    return ka == kb


def compare(got, want, ordered: bool):
    """Return None if equal, else a reason string."""
    if want and got and len(got[0]) != len(want[0]):
        return f"wrong_columns: có {len(got[0])} cột, cần {len(want[0])}"
    if len(got) != len(want):
        return f"wrong_row_count: có {len(got)} dòng, cần {len(want)}"
    if not ordered:
        got = sorted(got, key=lambda r: [_cell_key(v) for v in r])
        want = sorted(want, key=lambda r: [_cell_key(v) for v in r])
    for i, (g, w) in enumerate(zip(got, want)):
        if not all(_cells_equal(a, b) for a, b in zip(g, w)):
            what = "sai thứ tự hoặc giá trị" if ordered else "sai giá trị"
            return f"wrong_values: dòng {i + 1} {what}: {tuple(g)} != {tuple(w)}"
    return None


def verify(model_text: str, ref_sql: str, ordered: bool, dbs=None,
           dirty: bool = False) -> dict:
    """dbs: list of (label, model_db, reference_db) or (label, db).
    Default: visible + hidden DB; with dirty=True the model's query runs on
    the dirty copies and the reference on the clean ones."""
    sql, reason = extract_sql(model_text)
    if reason:
        return {"verdict": "FAIL", "reason": reason, "sql": sql}
    if dbs is None:
        model_dbs = DIRTY_DBS if dirty else DBS
        dbs = [("db_visible", model_dbs[0], DBS[0]), ("db_hidden", model_dbs[1], DBS[1])]
    for entry in dbs:
        label, con, ref_con = entry if len(entry) == 3 else (entry[0], entry[1], entry[1])
        want = run_query(ref_con, ref_sql)  # reference must never fail
        try:
            got = run_query(con, sql)
        except QueryError as e:
            return {"verdict": "FAIL", "reason": f"{e} [{label}]", "sql": sql}
        diff = compare(got, want, ordered)
        if diff:
            return {"verdict": "FAIL", "reason": f"{diff} [{label}]", "sql": sql}
    return {"verdict": "PASS", "reason": "khớp kết quả tham chiếu trên mọi DB được chấm", "sql": sql}
