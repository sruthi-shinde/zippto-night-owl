-- 1. Load raw
CREATE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true, all_varchar=true);
-- 2. One timezone (legacy_pos is UTC, app is IST), one city spelling, refunds linked to parent
CREATE TABLE std AS SELECT
  regexp_replace(order_id,'-R$','') AS order_id, customer_id, store_id, status,
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z'
    THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
    ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts,
  gmv::DOUBLE gmv, discount::DOUBLE discount, delivery_fee::DOUBLE fee,
  promised_minutes::INT promised, delivered_minutes::DOUBLE delivered,
  lower(is_test)='true' AS is_test
FROM raw;
-- 3. Remove duplicate rows (same order and status)
CREATE TABLE dedup AS SELECT * FROM std
  QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY ts)=1;
-- 4. Delivered, non-test orders; refunds totalled per order BEFORE joining
CREATE TABLE orders AS
WITH r AS (SELECT order_id, -sum(gmv) refund FROM dedup WHERE status='REFUNDED' GROUP BY 1)
SELECT d.*, coalesce(r.refund,0) refund,
  hour(ts) hr, hour(ts)<4 AS night, ts>=TIMESTAMP '2026-09-28' AS post,
  datediff('day',DATE '2026-08-03',ts::DATE)//7+1 AS week, e.experiment_group grp
FROM dedup d LEFT JOIN r USING(order_id)
LEFT JOIN read_csv('data/experiment_assignment.csv') e USING(customer_id)
WHERE d.status='DELIVERED' AND NOT d.is_test;
-- 5. Costs. Night store cost: every night-enabled store x every night since launch
CREATE TABLE nights AS
SELECT s.store_id, s.city, n.d::DATE AS night_date, 2300.0::DOUBLE AS store_cost
FROM read_csv('data/stores.csv') s,
  range(TIMESTAMP '2026-09-28', (SELECT max(ts)::DATE+1 FROM orders)::TIMESTAMP, INTERVAL 1 DAY) n(d)
WHERE s.night_enabled;
CREATE TABLE econ AS
SELECT o.*, 0.22*(gmv-discount)+fee AS net_rev, c.rider_cost_per_order AS rider, 7.0::DOUBLE AS pack,
  CASE WHEN night AND post THEN 2300.0/count(*) OVER (PARTITION BY store_id, ts::DATE, night) ELSE 0 END::DOUBLE AS store_share
FROM orders o JOIN read_csv('data/cost_rider_by_hour.csv') c ON c.hour=o.hr;
