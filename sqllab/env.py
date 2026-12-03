"""SQL environment: reset(seed) -> task, step(answer) -> verdict.

One episode = one question. The model sees the schema and the question
(not the data), writes one SELECT query, and the verifier grades it.
Task sets: v1 (easy), v2 (harder questions), v3 (v2 questions on a dirty
DB; the prompt says so and shows a few dirty rows).
"""
import functools
import random
import re

from db import SCHEMA
from tasks import DIRTY_SETS, TASK_SETS
from verifier import DBS, DIRTY_DBS, run_query, verify

PROMPT = """Bạn là chuyên gia SQL. Cơ sở dữ liệu SQLite có schema sau:

{schema}

{dirty_note}Câu hỏi: {question}

Viết MỘT câu truy vấn SQLite (chỉ SELECT hoặc WITH ... SELECT) để trả lời.
Đặt câu truy vấn trong đúng một khối ```sql ... ```."""


DIRTY_NOTE = """Lưu ý: dữ liệu chưa được làm sạch. Giá trị trong cột status và định dạng của cột
order_date không nhất quán giữa các dòng. Một số dòng mẫu của bảng orders:

{samples}

Hãy trả lời như thể dữ liệu đã được chuẩn hoá: status là 'paid' | 'pending' | 'cancelled',
ngày là ngày dương lịch của order_date.

"""


# orders as it would look after cleaning: used by the v3 reference solution
CLEAN_ORDERS = ("(SELECT id, customer_id, replace(substr(trim(order_date), 1, 10), '/', '-') "
                "AS order_date, lower(trim(status)) AS status FROM orders)")


@functools.lru_cache(maxsize=1)
def _dirty_samples() -> str:
    """Rows of the visible dirty DB, picked so that every kind of dirt shows."""
    rows = DIRTY_DBS[0].execute(
        "SELECT id, customer_id, order_date, status FROM orders ORDER BY id").fetchall()
    checks = [lambda r: r[3] == r[3].strip().lower() and len(r[2]) == 10 and "-" in r[2],
              lambda r: r[3].isupper(), lambda r: r[3][:1].isupper() and r[3][1:].islower(),
              lambda r: r[3] != r[3].strip(), lambda r: "/" in r[2], lambda r: ":" in r[2]]
    picked = []
    for check in checks:
        row = next(r for r in rows if check(r) and r not in picked)
        picked.append(row)
    picked.sort()
    lines = ["id | customer_id | order_date | status"]
    lines += [f"{a} | {b} | {c!r} | {d!r}" for a, b, c, d in picked]
    return "\n".join(lines)


def make_task(seed: int, task_set: str = "v2") -> dict:
    """Same seed -> same task. Re-draws parameters until the reference
    answer is non-trivial (not empty, not 0/NULL) on the visible DB.
    Only the visible DB is used here, so tasks do not depend on the
    hidden variant."""
    rng = random.Random(seed)
    templates = TASK_SETS[task_set]
    names = sorted(templates)
    template = names[seed % len(names)]  # balanced across templates
    for _ in range(50):
        question, ref_sql, ordered = templates[template](rng)
        r = run_query(DBS[0], ref_sql)
        if r and r[0][0] not in (0, None):
            break
    else:
        raise RuntimeError(f"seed {seed}: no non-trivial task for {template}")
    dirty = task_set in DIRTY_SETS
    note = DIRTY_NOTE.format(samples=_dirty_samples()) if dirty else ""
    return {"seed": seed, "task_set": task_set, "template": template, "question": question,
            "ref_sql": " ".join(ref_sql.split()), "ordered": ordered, "dirty": dirty,
            "prompt": PROMPT.format(schema=SCHEMA, question=question, dirty_note=note)}


class SQLEnv:
    def __init__(self, task_set: str = "v2"):
        self.task_set = task_set
        self.task = None
        self.done = True

    def reset(self, seed: int) -> str:
        self.task = make_task(seed, self.task_set)
        self.done = False
        return self.task["prompt"]

    def step(self, answer: str):
        """action = the model's full text answer. Returns (reward, done, info)."""
        assert not self.done, "call reset() first"
        info = verify(answer, self.task["ref_sql"], self.task["ordered"],
                      dirty=self.task["dirty"])
        self.done = True
        return (1.0 if info["verdict"] == "PASS" else 0.0), True, info

    def reference_answer(self) -> str:
        """A known-good answer for this environment (proves the task is
        solvable). For dirty tasks the clean reference query is rewritten to
        read a normalised copy of orders."""
        sql = self.task["ref_sql"]
        if self.task["dirty"]:
            sql = re.sub(r"\b(FROM|JOIN)\s+orders\b",
                         lambda m: f"{m.group(1)} {CLEAN_ORDERS}", sql)
        return f"```sql\n{sql}\n```"
