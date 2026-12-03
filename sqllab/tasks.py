"""Task templates. Each template turns an RNG into a question (Vietnamese)
plus a reference SQL query. The reference query is the ground truth: the
verifier compares the model's result with the reference result.

ordered=True means the question fixes the row order, so order is checked.
"""
from db import CATEGORIES, CITIES, YEARS

REVENUE = "SUM(oi.quantity * oi.unit_price)"


def t_count_orders(rng):
    city, year, status = rng.choice(CITIES), rng.choice(YEARS), rng.choice(
        ["paid", "pending", "cancelled"])
    q = (f"Có bao nhiêu đơn hàng có trạng thái '{status}' được đặt trong năm {year} "
         f"bởi khách hàng ở thành phố '{city}'? Trả về một số.")
    sql = f"""
        SELECT COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id
        WHERE c.city = '{city}' AND o.status = '{status}'
          AND substr(o.order_date, 1, 4) = '{year}'"""
    return q, sql, False


def t_category_revenue(rng):
    cat, year = rng.choice(CATEGORIES), rng.choice(YEARS)
    q = (f"Tổng doanh thu của danh mục '{cat}' trong năm {year}, chỉ tính đơn 'paid'. "
         f"Doanh thu = quantity * unit_price của từng dòng order_items. "
         f"Trả về một số, làm tròn 2 chữ số thập phân.")
    sql = f"""
        SELECT ROUND({REVENUE}, 2) FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        JOIN products p ON p.id = oi.product_id
        WHERE p.category = '{cat}' AND o.status = 'paid'
          AND substr(o.order_date, 1, 4) = '{year}'"""
    return q, sql, False


def t_top_products(rng):
    n = rng.choice([3, 5])
    q = (f"Liệt kê {n} sản phẩm có tổng số lượng bán ra (quantity) lớn nhất, chỉ tính đơn 'paid'. "
         f"Trả về 2 cột: tên sản phẩm, tổng số lượng. Sắp xếp theo tổng số lượng giảm dần, "
         f"nếu bằng nhau thì theo tên sản phẩm tăng dần.")
    sql = f"""
        SELECT p.name, SUM(oi.quantity) AS qty FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        JOIN products p ON p.id = oi.product_id
        WHERE o.status = 'paid'
        GROUP BY p.id ORDER BY qty DESC, p.name ASC LIMIT {n}"""
    return q, sql, True


def t_never_ordered(rng):
    city = rng.choice(CITIES + ["*"])
    where = "" if city == "*" else f" AND c.city = '{city}'"
    scope = "" if city == "*" else f" ở thành phố '{city}'"
    q = (f"Liệt kê tên các khách hàng{scope} chưa từng đặt bất kỳ đơn hàng nào "
         f"(kể cả đơn pending hay cancelled). Trả về 1 cột: tên khách hàng.")
    sql = f"""
        SELECT c.name FROM customers c
        WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id){where}"""
    return q, sql, False


def t_big_spenders(rng):
    threshold = rng.choice([1500, 2000, 2500, 3000])
    q = (f"Liệt kê các khách hàng có tổng chi tiêu (tổng quantity * unit_price trên các đơn 'paid') "
         f"lớn hơn {threshold}. Trả về 2 cột: tên khách hàng, tổng chi tiêu làm tròn 2 chữ số.")
    sql = f"""
        SELECT c.name, ROUND({REVENUE}, 2) AS total FROM customers c
        JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'
        JOIN order_items oi ON oi.order_id = o.id
        GROUP BY c.id HAVING {REVENUE} > {threshold}"""
    return q, sql, False


def t_monthly_orders(rng):
    year = rng.choice(YEARS)
    q = (f"Với mỗi tháng của năm {year} có ít nhất một đơn hàng (mọi trạng thái), cho biết số đơn. "
         f"Trả về 2 cột: tháng dạng 'YYYY-MM', số đơn. Sắp xếp theo tháng tăng dần.")
    sql = f"""
        SELECT substr(order_date, 1, 7) AS m, COUNT(*) FROM orders
        WHERE substr(order_date, 1, 4) = '{year}'
        GROUP BY m ORDER BY m"""
    return q, sql, True


def t_avg_order_by_city(rng):
    k = rng.choice([3, 5, 8])
    q = (f"Với mỗi thành phố có ít nhất {k} đơn 'paid', tính giá trị trung bình của một đơn 'paid' "
         f"(giá trị đơn = tổng quantity * unit_price của các dòng trong đơn). "
         f"Trả về 2 cột: thành phố, giá trị trung bình làm tròn 2 chữ số.")
    sql = f"""
        WITH ov AS (
            SELECT o.id, c.city, {REVENUE} AS v FROM orders o
            JOIN customers c ON c.id = o.customer_id
            JOIN order_items oi ON oi.order_id = o.id
            WHERE o.status = 'paid' GROUP BY o.id)
        SELECT city, ROUND(AVG(v), 2) FROM ov GROUP BY city HAVING COUNT(*) >= {k}"""
    return q, sql, False


def t_unsold_products(rng):
    cat, city, year = rng.choice(CATEGORIES), rng.choice(CITIES), rng.choice(YEARS)
    q = (f"Liệt kê tên các sản phẩm thuộc danh mục '{cat}' chưa từng được khách hàng ở thành phố "
         f"'{city}' mua trong một đơn 'paid' của năm {year}. Trả về 1 cột: tên sản phẩm.")
    sql = f"""
        SELECT p.name FROM products p WHERE p.category = '{cat}' AND p.id NOT IN (
            SELECT oi.product_id FROM order_items oi JOIN orders o ON o.id = oi.order_id
            JOIN customers c ON c.id = o.customer_id
            WHERE o.status = 'paid' AND c.city = '{city}'
              AND substr(o.order_date, 1, 4) = '{year}')"""
    return q, sql, False


def t_two_categories(rng):
    a, b = rng.sample(CATEGORIES, 2)
    q = (f"Có bao nhiêu khách hàng khác nhau đã mua cả sản phẩm danh mục '{a}' và sản phẩm danh mục "
         f"'{b}' (có thể ở các đơn khác nhau), chỉ tính đơn 'paid'? Trả về một số.")
    sql = f"""
        SELECT COUNT(*) FROM customers c WHERE
          EXISTS (SELECT 1 FROM orders o JOIN order_items oi ON oi.order_id = o.id
                  JOIN products p ON p.id = oi.product_id
                  WHERE o.customer_id = c.id AND o.status = 'paid' AND p.category = '{a}')
          AND
          EXISTS (SELECT 1 FROM orders o JOIN order_items oi ON oi.order_id = o.id
                  JOIN products p ON p.id = oi.product_id
                  WHERE o.customer_id = c.id AND o.status = 'paid' AND p.category = '{b}')"""
    return q, sql, False


# ---- v2: harder templates (v1 pilot: 89% PASS, too easy) ----------------

def t_cancel_rate_by_city(rng):
    year = rng.choice(YEARS)
    q = (f"Với mỗi thành phố (thành phố của khách hàng) có ít nhất một đơn trong năm {year}, tính tỉ lệ "
         f"phần trăm số đơn 'cancelled' trên tổng số đơn (mọi trạng thái) của năm đó. "
         f"Trả về 2 cột: thành phố, tỉ lệ phần trăm làm tròn 1 chữ số thập phân (ví dụ 12.5).")
    sql = f"""
        SELECT c.city, ROUND(100.0 * SUM(o.status = 'cancelled') / COUNT(*), 1)
        FROM orders o JOIN customers c ON c.id = o.customer_id
        WHERE substr(o.order_date, 1, 4) = '{year}' GROUP BY c.city"""
    return q, sql, False


def t_city_quarter_incl_zero(rng):
    year, qtr = rng.choice(YEARS), rng.randint(1, 4)
    m1, m2 = 3 * qtr - 2, 3 * qtr
    q = (f"Với MỖI thành phố xuất hiện trong bảng customers, đếm số đơn 'paid' được đặt trong quý {qtr} "
         f"năm {year} (tháng {m1} đến tháng {m2}) bởi khách hàng của thành phố đó. Thành phố không có đơn "
         f"nào vẫn phải xuất hiện với số 0. Trả về 2 cột: thành phố, số đơn.")
    sql = f"""
        SELECT c.city, COUNT(o.id) FROM customers c
        LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'
          AND o.order_date BETWEEN '{year}-{m1:02d}-01' AND '{year}-{m2:02d}-31'
        GROUP BY c.city"""
    return q, sql, False


def t_lost_customers(rng):
    year = rng.choice(YEARS[:-1])
    q = (f"Liệt kê tên các khách hàng có ít nhất một đơn 'paid' trong năm {year} nhưng KHÔNG có đơn "
         f"'paid' nào trong năm {year + 1}. Trả về 1 cột: tên khách hàng, mỗi người một dòng.")
    sql = f"""
        SELECT c.name FROM customers c
        WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id AND o.status = 'paid'
                      AND substr(o.order_date, 1, 4) = '{year}')
          AND NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id AND o.status = 'paid'
                      AND substr(o.order_date, 1, 4) = '{year + 1}')"""
    return q, sql, False


def t_top_product_per_category(rng):
    year = rng.choice(YEARS)
    q = (f"Với mỗi danh mục, tìm sản phẩm có doanh thu cao nhất trong năm {year} (chỉ đơn 'paid'; doanh thu "
         f"= tổng quantity * unit_price). Chỉ xét sản phẩm có doanh thu trong năm đó. Nếu hoà, chọn sản "
         f"phẩm có tên nhỏ hơn theo thứ tự chữ cái. Trả về 3 cột: danh mục, tên sản phẩm, doanh thu làm "
         f"tròn 2 chữ số. Sắp xếp theo danh mục tăng dần.")
    sql = f"""
        WITH r AS (
            SELECT p.category, p.name, {REVENUE} AS rev FROM order_items oi
            JOIN orders o ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id
            WHERE o.status = 'paid' AND substr(o.order_date, 1, 4) = '{year}'
            GROUP BY p.id),
        k AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY rev DESC, name ASC) AS rn FROM r)
        SELECT category, name, ROUND(rev, 2) FROM k WHERE rn = 1 ORDER BY category"""
    return q, sql, True


def t_best_month(rng):
    year = rng.choice(YEARS)
    q = (f"Tháng nào của năm {year} có doanh thu 'paid' cao nhất (doanh thu = tổng quantity * unit_price)? "
         f"Nếu hoà, lấy tháng sớm hơn. Trả về 1 dòng, 2 cột: tháng dạng 'YYYY-MM', doanh thu làm tròn 2 chữ số.")
    sql = f"""
        SELECT substr(o.order_date, 1, 7) AS m, ROUND({REVENUE}, 2) FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        WHERE o.status = 'paid' AND substr(o.order_date, 1, 4) = '{year}'
        GROUP BY m ORDER BY {REVENUE} DESC, m ASC LIMIT 1"""
    return q, sql, True


def t_first_order_year(rng):
    year = rng.choice(YEARS)
    q = (f"Có bao nhiêu khách hàng có đơn hàng ĐẦU TIÊN của họ (đơn có order_date sớm nhất, tính mọi "
         f"trạng thái) nằm trong năm {year}? Trả về một số.")
    sql = f"""
        SELECT COUNT(*) FROM (SELECT customer_id, MIN(order_date) AS f FROM orders GROUP BY customer_id)
        WHERE substr(f, 1, 4) = '{year}'"""
    return q, sql, False


def t_cumulative_revenue(rng):
    year = rng.choice(YEARS)
    q = (f"Doanh thu 'paid' cộng dồn theo tháng trong năm {year}: với mỗi tháng có doanh thu, trả về tháng "
         f"dạng 'YYYY-MM' và tổng doanh thu từ đầu năm {year} đến hết tháng đó (doanh thu = quantity * "
         f"unit_price), làm tròn 2 chữ số. Sắp xếp theo tháng tăng dần.")
    sql = f"""
        WITH m AS (
            SELECT substr(o.order_date, 1, 7) AS m, {REVENUE} AS rev FROM orders o
            JOIN order_items oi ON oi.order_id = o.id
            WHERE o.status = 'paid' AND substr(o.order_date, 1, 4) = '{year}' GROUP BY m)
        SELECT m, ROUND(SUM(rev) OVER (ORDER BY m), 2) FROM m ORDER BY m"""
    return q, sql, True


def t_repeat_product_buyers(rng):
    k = rng.choice([2, 3])
    q = (f"Liệt kê tên các khách hàng đã mua cùng một sản phẩm trong ít nhất {k} đơn 'paid' khác nhau. "
         f"Trả về 1 cột: tên khách hàng, mỗi khách hàng chỉ một dòng.")
    sql = f"""
        SELECT c.name FROM customers c WHERE c.id IN (
            SELECT o.customer_id FROM orders o JOIN order_items oi ON oi.order_id = o.id
            WHERE o.status = 'paid'
            GROUP BY o.customer_id, oi.product_id HAVING COUNT(DISTINCT o.id) >= {k})"""
    return q, sql, False


TEMPLATES_V1 = {
    "count_orders": t_count_orders,
    "category_revenue": t_category_revenue,
    "top_products": t_top_products,
    "never_ordered": t_never_ordered,
    "big_spenders": t_big_spenders,
    "monthly_orders": t_monthly_orders,
    "avg_order_by_city": t_avg_order_by_city,
    "unsold_products": t_unsold_products,
    "two_categories": t_two_categories,
}

TEMPLATES_V2 = {
    "cancel_rate_by_city": t_cancel_rate_by_city,
    "city_quarter_incl_zero": t_city_quarter_incl_zero,
    "lost_customers": t_lost_customers,
    "top_product_per_category": t_top_product_per_category,
    "best_month": t_best_month,
    "first_order_year": t_first_order_year,
    "cumulative_revenue": t_cumulative_revenue,
    "repeat_product_buyers": t_repeat_product_buyers,
    "two_categories": t_two_categories,  # hardest v1 template (17% in pilot)
}

# v3: same questions as v2, but the model queries a dirty DB (v2 pilot: 96% PASS)
TASK_SETS = {"v1": TEMPLATES_V1, "v2": TEMPLATES_V2, "v3": TEMPLATES_V2}
DIRTY_SETS = {"v3"}
