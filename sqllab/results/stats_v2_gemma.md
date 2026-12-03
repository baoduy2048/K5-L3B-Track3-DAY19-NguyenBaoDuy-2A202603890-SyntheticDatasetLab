# Stats (python filter.py --runs results/runs_v2_gemma.jsonl)

- runs logged: 27 (model: gemma-4-26b-a4b-it)
- API errors (not graded, not counted): 2
- graded runs: 25
- PASS -> dataset/v2_gemma/kept.jsonl: 25 (100.0%)
- FAIL -> dataset/v2_gemma/rejected.jsonl: 0
- kept rows with a distinct (question, sql) pair: 15
- stored verdict != re-graded verdict: 0
- distinct tasks (seeds): 9; distinct question texts: 9
- tasks all PASS: 9, all FAIL: 0, mixed PASS+FAIL: 0

| template | PASS | FAIL | pass rate |
|---|--:|--:|--:|
| best_month | 2 | 0 | 100% |
| cancel_rate_by_city | 3 | 0 | 100% |
| city_quarter_incl_zero | 3 | 0 | 100% |
| cumulative_revenue | 3 | 0 | 100% |
| first_order_year | 2 | 0 | 100% |
| lost_customers | 3 | 0 | 100% |
| repeat_product_buyers | 3 | 0 | 100% |
| top_product_per_category | 3 | 0 | 100% |
| two_categories | 3 | 0 | 100% |

| reject reason | count |
|---|--:|
