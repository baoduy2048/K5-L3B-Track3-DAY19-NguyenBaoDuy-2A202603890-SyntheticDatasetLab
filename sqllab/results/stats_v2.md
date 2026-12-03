# Stats (python filter.py --runs results/runs_v2.jsonl)

- runs logged: 54 (model: gemini-3.5-flash-lite)
- API errors (not graded, not counted): 0
- graded runs: 54
- PASS -> dataset/v2/kept.jsonl: 52 (96.3%)
- FAIL -> dataset/v2/rejected.jsonl: 2
- kept rows with a distinct (question, sql) pair: 31
- stored verdict != re-graded verdict: 0
- distinct tasks (seeds): 18; distinct question texts: 15
- tasks all PASS: 17, all FAIL: 0, mixed PASS+FAIL: 1

| template | PASS | FAIL | pass rate |
|---|--:|--:|--:|
| best_month | 6 | 0 | 100% |
| cancel_rate_by_city | 6 | 0 | 100% |
| city_quarter_incl_zero | 6 | 0 | 100% |
| cumulative_revenue | 6 | 0 | 100% |
| first_order_year | 6 | 0 | 100% |
| lost_customers | 6 | 0 | 100% |
| repeat_product_buyers | 6 | 0 | 100% |
| top_product_per_category | 6 | 0 | 100% |
| two_categories | 4 | 2 | 67% |

| reject reason | count |
|---|--:|
| wrong_row_count | 2 |
