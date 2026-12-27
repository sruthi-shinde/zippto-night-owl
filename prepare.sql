-- Zippto Night Owl - DuckDB data preparation
-- Run this file from the repository root.

CREATE OR REPLACE TABLE raw AS
SELECT *
FROM read_csv('orders.csv', header = true, all_varchar = true);

-- Exact raw full-row de-duplication is kept separately for Q10.
CREATE OR REPLACE TABLE raw_exact_unique AS
SELECT DISTINCT * FROM raw;

-- Standardize parent order IDs, cities, timestamps and numeric fields.
CREATE OR REPLACE TABLE std AS
SELECT
    regexp_replace(order_id, '-R$', '') AS order_id,
    customer_id,
    store_id,
    status,
    CASE lower(trim(city))
        WHEN 'bombay' THEN 'Mumbai'
        WHEN 'mumbai' THEN 'Mumbai'
        WHEN 'bangalore' THEN 'Bengaluru'
        WHEN 'blr' THEN 'Bengaluru'
        WHEN 'bengaluru' THEN 'Bengaluru'
        WHEN 'gurgaon' THEN 'Gurugram'
        WHEN 'gurugram' THEN 'Gurugram'
        WHEN 'hyd' THEN 'Hyderabad'
        WHEN 'hyderabad' THEN 'Hyderabad'
    END AS city,
    CASE
        WHEN created_at LIKE '%Z'
            THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
        ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S')
    END AS ts,
    gmv::DOUBLE AS gmv,
    discount::DOUBLE AS discount,
    delivery_fee::DOUBLE AS fee,
    promised_minutes::INT AS promised,
    delivered_minutes::DOUBLE AS delivered,
    lower(is_test) = 'true' AS is_test
FROM raw;

-- Deduplicate by canonical parent order ID + status and retain the earliest timestamp.
-- Exact row copies are already counted separately in raw_exact_unique.
CREATE OR REPLACE TABLE dedup AS
SELECT *
FROM std
QUALIFY row_number() OVER (
    PARTITION BY order_id, status
    ORDER BY ts
) = 1;

-- Delivered, non-test orders; link refund transactions by canonical parent order ID.
CREATE OR REPLACE TABLE orders AS
WITH refund_by_order AS (
    SELECT order_id, -sum(gmv) AS refund
    FROM dedup
    WHERE status = 'REFUNDED'
    GROUP BY order_id
)
SELECT
    d.*,
    coalesce(r.refund, 0.0) AS refund,
    hour(d.ts) AS hr,
    hour(d.ts) < 4 AS night,
    d.ts >= TIMESTAMP '2026-09-28 00:00:00' AS post,
    e.experiment_group AS grp
FROM dedup d
LEFT JOIN refund_by_order r USING (order_id)
LEFT JOIN read_csv('experiment_assignment.csv') e USING (customer_id)
WHERE d.status = 'DELIVERED'
  AND NOT d.is_test;

-- Fixed night-store costs apply to each night-enabled store and each calendar
-- night from launch through the last delivered-order date, including zero-order
-- store-nights.
CREATE OR REPLACE TABLE nights AS
SELECT
    s.store_id,
    s.city,
    n.d::DATE AS night_date,
    2300.0::DOUBLE AS store_cost
FROM read_csv('stores.csv') s,
range(
    TIMESTAMP '2026-09-28 00:00:00',
    (SELECT max(ts)::DATE + 1 FROM orders)::TIMESTAMP,
    INTERVAL 1 DAY
) n(d)
WHERE s.night_enabled;

-- Cost-sheet net revenue definition. Refunds are analysed separately for Q2/Q9.
CREATE OR REPLACE TABLE econ AS
SELECT
    o.*,
    0.22 * (o.gmv - o.discount) + o.fee AS net_rev,
    c.rider_cost_per_order::DOUBLE AS rider,
    7.0::DOUBLE AS pack
FROM orders o
JOIN read_csv('cost_rider_by_hour.csv') c
    ON c.hour = o.hr;
