-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg(night::INT),2) AS night_share_pct FROM orders WHERE post;
-- Q4
SELECT night, round(avg(gmv),2) AS aov FROM orders WHERE post GROUP BY 1 ORDER BY 1;
-- Q5
SELECT night, round(100.0*avg((delivered<=promised)::INT),2) AS on_time_pct FROM orders WHERE post GROUP BY 1 ORDER BY 1;
-- Q6
WITH a AS (SELECT night, count(*) n, sum(net_rev-rider-pack) cm FROM econ WHERE post GROUP BY 1),
s AS (SELECT sum(store_cost) c FROM nights)
SELECT night, round((cm - CASE WHEN night THEN c ELSE 0 END)/n,2) AS cm_per_order FROM a, s ORDER BY 1;
-- Q7
WITH a AS (SELECT city, count(*) n, sum(net_rev-rider-pack) cm FROM econ WHERE post AND night GROUP BY 1),
s AS (SELECT city, sum(store_cost) c FROM nights GROUP BY 1)
SELECT city, round((cm-c)/n,2) AS night_cm_per_order FROM a JOIN s USING(city) ORDER BY 2;
-- Q8
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE post AND night GROUP BY 1)
SELECT round(100.0*avg((n>=2)::INT),2) AS repeat_pct FROM c;
-- Q9
SELECT night, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE post GROUP BY 1 ORDER BY 1;
-- Q10
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) AS duplicates_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/experiment_assignment.csv') GROUP BY 1),
o AS (SELECT grp, count(*) n FROM orders WHERE post AND night GROUP BY 1),
x AS (SELECT grp, users, n, n*1.0/users AS per_user FROM u JOIN o USING(grp))
SELECT *, round(100*(per_user/(SELECT per_user FROM x WHERE grp='control')-1),2) AS lift_pct FROM x ORDER BY grp;
