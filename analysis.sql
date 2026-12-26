-- Zippto Night Owl - the 12 business question queries
-- Requires tables created by prepare.sql.

-- Q1. Cleaned delivered orders across all weeks.
SELECT count(*) AS delivered_orders
FROM orders;

-- Q2. Net GMV by city since launch (refund is the positive refund amount).
SELECT city, round(sum(gmv - refund), 2) AS net_gmv
FROM orders
WHERE post
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3. Share of post-launch delivered orders placed at night.
SELECT round(100.0 * avg(night::INT), 2) AS night_share_pct
FROM orders
WHERE post;

-- Q4. Average order value by night/day.
SELECT night, round(avg(gmv), 2) AS aov
FROM orders
WHERE post
GROUP BY night
ORDER BY night;

-- Q5. On-time delivery rate by night/day.
SELECT
    night,
    round(100.0 * avg((delivered <= promised)::INT), 2) AS on_time_pct
FROM orders
WHERE post
GROUP BY night
ORDER BY night;

-- Q6. Fully loaded contribution per order; nights includes zero-order store-nights.
WITH margin AS (
    SELECT night, count(*) AS order_count,
           sum(net_rev - rider - pack) AS variable_cm
    FROM econ
    WHERE post
    GROUP BY night
),
fixed AS (
    SELECT sum(store_cost) AS store_cost
    FROM nights
)
SELECT
    m.night,
    round(
        (m.variable_cm - CASE WHEN m.night THEN f.store_cost ELSE 0 END)
        / m.order_count,
        2
    ) AS cm_per_order
FROM margin m CROSS JOIN fixed f
ORDER BY m.night;

-- Q7. City with the most negative fully loaded night contribution per order.
WITH margin AS (
    SELECT city, count(*) AS order_count,
           sum(net_rev - rider - pack) AS variable_cm
    FROM econ
    WHERE post AND night
    GROUP BY city
),
fixed AS (
    SELECT city, sum(store_cost) AS store_cost
    FROM nights
    GROUP BY city
)
SELECT
    m.city,
    round((m.variable_cm - f.store_cost) / m.order_count, 2) AS night_cm_per_order
FROM margin m
JOIN fixed f USING (city)
ORDER BY night_cm_per_order;

-- Q8. Night repeat rate among customers with at least one post-launch night order.
WITH customer_nights AS (
    SELECT customer_id, count(*) AS night_order_count
    FROM orders
    WHERE post AND night
    GROUP BY customer_id
)
SELECT round(100.0 * avg((night_order_count >= 2)::INT), 2) AS repeat_pct
FROM customer_nights;

-- Q9. Refunded GMV as a share of GMV by night/day.
SELECT
    night,
    round(100.0 * sum(refund) / sum(gmv), 3) AS refund_rate_pct
FROM orders
WHERE post
GROUP BY night
ORDER BY night;

-- Q10a. Exact full-row duplicates removed (the strict duplicate-row count).
SELECT
    (SELECT count(*) FROM raw)
    - (SELECT count(*) FROM raw_exact_unique) AS exact_duplicate_rows_removed;

-- Q10b. Broader canonical order_id + status records collapsed by the de-duplication.
SELECT
    (SELECT count(*) FROM std)
    - (SELECT count(*) FROM dedup) AS canonical_order_status_rows_collapsed;

-- Q11. Raw timestamps explicitly stamped UTC with a trailing Z.
SELECT count(*) AS utc_rows
FROM raw
WHERE created_at LIKE '%Z';

-- Q12. Night orders per assigned experiment user and relative lift.
WITH assigned AS (
    SELECT experiment_group AS grp, count(DISTINCT customer_id) AS users
    FROM read_csv('experiment_assignment.csv')
    GROUP BY experiment_group
),
night_orders AS (
    SELECT grp, count(*) AS order_count
    FROM orders
    WHERE post AND night
    GROUP BY grp
),
rates AS (
    SELECT
        a.grp,
        a.users,
        n.order_count,
        n.order_count * 1.0 / a.users AS orders_per_user
    FROM assigned a
    JOIN night_orders n USING (grp)
)
SELECT
    grp,
    users,
    order_count,
    round(orders_per_user, 6) AS orders_per_assigned_user,
    round(
        100.0 * (
            orders_per_user /
            (SELECT orders_per_user FROM rates WHERE grp = 'control') - 1
        ),
        2
    ) AS lift_pct
FROM rates
ORDER BY grp;
