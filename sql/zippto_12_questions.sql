-- Q1
SELECT COUNT(*) AS cleaned_delivered_orders
FROM delivered;

-- Q2
SELECT city,
       ROUND(SUM(net_gmv), 2) AS net_gmv_inr,
       RANK() OVER (
           ORDER BY SUM(net_gmv) DESC
       ) AS city_rank
FROM delivered
WHERE since_launch = 1
GROUP BY city
ORDER BY city_rank;

-- Q3
SELECT ROUND(
    100.0 * SUM(
        CASE WHEN hour_band = 'Night'
        THEN 1 ELSE 0 END
    ) / COUNT(*), 4
) AS night_share_pct
FROM delivered
WHERE since_launch = 1;

-- Q4
SELECT hour_band,
       ROUND(AVG(gmv), 2) AS aov_inr
FROM delivered
WHERE since_launch = 1
GROUP BY hour_band
ORDER BY hour_band DESC;

-- Q5
SELECT hour_band,
       ROUND(
           100.0 * AVG(
               CASE WHEN delivered_minutes <= promised_minutes
               THEN 1.0 ELSE 0.0 END
           ), 4
       ) AS on_time_pct
FROM delivered
WHERE since_launch = 1
GROUP BY hour_band
ORDER BY hour_band DESC;

-- Q6
SELECT hour_band,
       SUM(orders) AS orders,
       ROUND(
           SUM(contribution_margin) / SUM(orders), 2
       ) AS margin_per_order_inr
FROM city_band_economics
GROUP BY hour_band
ORDER BY hour_band DESC;

-- Q7
SELECT city,
       ROUND(
           contribution_margin / orders, 2
       ) AS night_margin_per_order_inr
FROM city_band_economics
WHERE hour_band = 'Night'
AND orders > 0
ORDER BY contribution_margin / orders
LIMIT 1;

-- Q8
WITH counts AS (
    SELECT customer_id,
           COUNT(*) AS night_orders
    FROM delivered
    WHERE since_launch = 1
    AND hour_band = 'Night'
    GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers,
       SUM(
           CASE WHEN night_orders >= 2
           THEN 1 ELSE 0 END
       ) AS repeat_customers,
       ROUND(
           100.0 * AVG(
               CASE WHEN night_orders >= 2
               THEN 1.0 ELSE 0.0 END
           ), 4
       ) AS night_repeat_rate_pct
FROM counts;

-- Q9
SELECT hour_band,
       ROUND(
           100.0 * SUM(refund_amount) / SUM(gmv), 4
       ) AS refund_rate_pct
FROM delivered
WHERE since_launch = 1
GROUP BY hour_band
ORDER BY hour_band DESC;

-- Q10
SELECT COUNT(*) - COUNT(DISTINCT order_id)
       AS duplicate_rows_removed
FROM raw_orders;

-- Q11
SELECT COUNT(*) AS raw_utc_rows
FROM raw_orders
WHERE created_at LIKE '%Z';

-- Q12
WITH counts AS (
    SELECT customer_id,
           COUNT(*) AS night_orders
    FROM delivered
    WHERE since_launch = 1
    AND hour_band = 'Night'
    GROUP BY customer_id
),
rates AS (
    SELECT a.experiment_group,
           COUNT(*) AS assigned_users,
           SUM(
               COALESCE(c.night_orders, 0)
           ) AS night_orders,
           AVG(
               COALESCE(c.night_orders, 0)
           ) AS night_orders_per_user
    FROM experiment_assignment a
    LEFT JOIN counts c USING(customer_id)
    GROUP BY a.experiment_group
),
lift AS (
    SELECT 100.0 * (
        MAX(
            CASE WHEN experiment_group = 'free_delivery'
            THEN night_orders_per_user END
        ) /
        MAX(
            CASE WHEN experiment_group = 'control'
            THEN night_orders_per_user END
        ) - 1
    ) AS lift_pct
    FROM rates
)
SELECT experiment_group,
       assigned_users,
       night_orders,
       ROUND(
           night_orders_per_user, 6
       ) AS night_orders_per_user,
       CASE WHEN experiment_group = 'free_delivery'
       THEN ROUND(lift_pct, 4)
       END AS lift_pct
FROM rates
CROSS JOIN lift
ORDER BY experiment_group DESC;