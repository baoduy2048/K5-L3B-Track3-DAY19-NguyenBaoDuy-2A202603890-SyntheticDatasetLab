# Stats (python filter.py --runs results/runs_v3.jsonl)

- runs logged: 180 (model: gemini-3.5-flash-lite)
- API errors (not graded, not counted): 0
- graded runs: 180
- PASS -> dataset/v3/kept.jsonl: 134 (74.4%)
- FAIL -> dataset/v3/rejected.jsonl: 46
- kept rows with a distinct (question, sql) pair: 84
- stored verdict != re-graded verdict: 0
- distinct tasks (seeds): 45; distinct question texts: 27
- tasks all PASS: 24, all FAIL: 2, mixed PASS+FAIL: 19

| template | PASS | FAIL | pass rate |
|---|--:|--:|--:|
| best_month | 9 | 11 | 45% |
| cancel_rate_by_city | 19 | 1 | 95% |
| city_quarter_incl_zero | 14 | 6 | 70% |
| cumulative_revenue | 11 | 9 | 55% |
| first_order_year | 17 | 3 | 85% |
| lost_customers | 20 | 0 | 100% |
| repeat_product_buyers | 20 | 0 | 100% |
| top_product_per_category | 17 | 3 | 85% |
| two_categories | 7 | 13 | 35% |

| reject reason | count |
|---|--:|
| wrong_row_count | 17 |
| wrong_values | 14 |
| sql_error | 14 |
| multiple_blocks | 1 |
