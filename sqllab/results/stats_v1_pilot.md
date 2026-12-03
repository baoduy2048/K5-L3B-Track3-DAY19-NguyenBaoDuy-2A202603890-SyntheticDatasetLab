# Stats (python filter.py --runs results/runs_v1_pilot.jsonl)

- runs logged: 54 (model: gemini-3.5-flash-lite)
- API errors (not graded, not counted): 0
- graded runs: 54
- PASS -> dataset/v1_pilot/kept.jsonl: 48 (88.9%)
- FAIL -> dataset/v1_pilot/rejected.jsonl: 6
- kept rows with a distinct (question, sql) pair: 24
- stored verdict != re-graded verdict: 0
- distinct tasks (seeds): 18; distinct question texts: 16
- tasks all PASS: 15, all FAIL: 1, mixed PASS+FAIL: 2

| template | PASS | FAIL | pass rate |
|---|--:|--:|--:|
| avg_order_by_city | 5 | 1 | 83% |
| big_spenders | 6 | 0 | 100% |
| category_revenue | 6 | 0 | 100% |
| count_orders | 6 | 0 | 100% |
| monthly_orders | 6 | 0 | 100% |
| never_ordered | 6 | 0 | 100% |
| top_products | 6 | 0 | 100% |
| two_categories | 1 | 5 | 17% |
| unsold_products | 6 | 0 | 100% |

| reject reason | count |
|---|--:|
| wrong_row_count | 2 |
| multiple_blocks | 2 |
| sql_error | 2 |
