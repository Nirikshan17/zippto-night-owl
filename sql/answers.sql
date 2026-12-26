
-- =========================================================
-- ZIPPT0 NIGHT OWL - M3 BUSINESS QUESTIONS
-- SQL Engine: DuckDB
-- Run from the project root folder
-- =========================================================

-- ---------------------------------------------------------
-- SETUP: LOAD THE PROJECT DATA
-- ---------------------------------------------------------

CREATE OR REPLACE VIEW orders AS
SELECT *
FROM read_csv_auto('data/processed/orders_cleaned.csv');

CREATE OR REPLACE VIEW raw_orders AS
SELECT *
FROM read_csv_auto('data/raw/orders.csv');

CREATE OR REPLACE VIEW stores AS
SELECT *
FROM read_csv_auto('data/raw/stores.csv');

CREATE OR REPLACE VIEW rider_costs AS
SELECT *
FROM read_csv_auto('data/raw/cost_rider_by_hour.csv');

CREATE OR REPLACE VIEW assignments AS
SELECT *
FROM read_csv_auto('data/raw/experiment_assignment.csv');

-- Business definitions:
-- Launch date: 28 September 2026
-- Night: 00:00 to before 04:00 IST
-- Gross margin on goods: 22%
-- Packaging: ₹7 per delivered order
-- Night store cost: ₹2,300 per enabled store per night


-- =========================================================
-- Q1. HOW MANY DELIVERED ORDERS AFTER CLEANING?
-- All 16 weeks
-- =========================================================

SELECT
    COUNT(*) AS delivered_orders
FROM orders
WHERE status = 'DELIVERED';


-- =========================================================
-- Q2. NET GMV BY CITY SINCE LAUNCH
-- Net GMV = Delivered GMV + Negative Refund GMV
-- =========================================================

WITH delivered AS (
    SELECT
        order_id,
        city,
        gmv
    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS original_order_id,
        gmv
    FROM orders
    WHERE status = 'REFUNDED'
)

SELECT
    d.city,
    SUM(d.gmv) + COALESCE(SUM(r.gmv), 0) AS net_gmv,
    RANK() OVER (
        ORDER BY SUM(d.gmv) + COALESCE(SUM(r.gmv), 0) DESC
    ) AS city_rank
FROM delivered d
LEFT JOIN refunds r
    ON d.order_id = r.original_order_id
GROUP BY d.city
ORDER BY net_gmv DESC;


-- =========================================================
-- Q3. SHARE OF DELIVERED ORDERS THAT ARE NIGHT ORDERS
-- =========================================================

WITH base AS (
    SELECT
        EXTRACT(
            HOUR FROM (
                CAST(created_at_ist AS TIMESTAMPTZ)
                AT TIME ZONE 'Asia/Kolkata'
            )
        ) AS order_hour
    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
)

SELECT
    COUNT(*) FILTER (
        WHERE order_hour < 4
    ) AS night_orders,

    COUNT(*) AS total_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE order_hour < 4
        ) / COUNT(*),
        2
    ) AS night_order_share_percent
FROM base;


-- =========================================================
-- Q4. AVERAGE ORDER VALUE: NIGHT VS DAY
-- AOV = Delivered GMV / Delivered Orders
-- =========================================================

WITH base AS (
    SELECT
        gmv,
        CASE
            WHEN EXTRACT(
                HOUR FROM (
                    CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                )
            ) < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_period
    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
)

SELECT
    time_period,
    COUNT(*) AS delivered_orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM base
GROUP BY time_period
ORDER BY time_period;


-- =========================================================
-- Q5. ON-TIME DELIVERY PERCENTAGE: NIGHT VS DAY
-- On-time = Delivered minutes <= Promised minutes
-- =========================================================

WITH base AS (
    SELECT
        CASE
            WHEN EXTRACT(
                HOUR FROM (
                    CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                )
            ) < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_period,

        CASE
            WHEN delivered_minutes <= promised_minutes
            THEN 1
            ELSE 0
        END AS on_time
    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
)

SELECT
    time_period,
    COUNT(*) AS delivered_orders,
    SUM(on_time) AS on_time_orders,
    ROUND(100.0 * AVG(on_time), 2) AS on_time_percent
FROM base
GROUP BY time_period
ORDER BY time_period;


-- =========================================================
-- Q6. CONTRIBUTION MARGIN PER ORDER: NIGHT VS DAY
--
-- Net revenue = 22% * (GMV - discount) + delivery fee
-- Variable cost = Rider cost + Packaging
-- Refund revenue is linked to original delivered orders.
-- Night fixed cost includes every enabled store-night,
-- including nights with zero orders.
-- =========================================================

WITH delivered AS (
    SELECT
        order_id,
        city,
        gmv,
        discount,
        delivery_fee,
        CASE
            WHEN EXTRACT(
                HOUR FROM (
                    CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                )
            ) < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_period,

        CAST(
            EXTRACT(
                HOUR FROM (
                    CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                )
            ) AS INTEGER
        ) AS order_hour

    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS original_order_id,
        gmv,
        discount,
        delivery_fee
    FROM orders
    WHERE status = 'REFUNDED'
),

order_finance AS (
    SELECT
        d.order_id,
        d.time_period,

        0.22 * (d.gmv - d.discount)
            + d.delivery_fee AS revenue,

        rc.rider_cost_per_order + 7 AS variable_cost

    FROM delivered d
    JOIN rider_costs rc
        ON d.order_hour = rc.hour
),

refund_finance AS (
    SELECT
        d.time_period,

        0.22 * (r.gmv - r.discount)
            + r.delivery_fee AS refund_revenue

    FROM delivered d
    JOIN refunds r
        ON d.order_id = r.original_order_id
),

period_finance AS (
    SELECT
        time_period,
        COUNT(*) AS delivered_orders,
        SUM(revenue) AS net_revenue,
        SUM(variable_cost) AS variable_cost
    FROM order_finance
    GROUP BY time_period
),

refund_summary AS (
    SELECT
        d.time_period,
        SUM(
            0.22 * (r.gmv - r.discount)
            + r.delivery_fee
        ) AS refund_revenue
    FROM delivered d
    JOIN refunds r
        ON d.order_id = r.original_order_id
    GROUP BY d.time_period
),

night_store_fixed_cost AS (
    SELECT
        COUNT(*) * 57 * 2300 AS fixed_cost
    FROM stores
    WHERE night_enabled = TRUE
)

SELECT
    p.time_period,
    p.delivered_orders,
    ROUND(
        p.net_revenue + COALESCE(r.refund_revenue, 0),
        2
    ) AS net_revenue,

    p.variable_cost,

    CASE
        WHEN p.time_period = 'Night'
        THEN f.fixed_cost
        ELSE 0
    END AS fixed_cost,

    ROUND(
        p.net_revenue
        + COALESCE(r.refund_revenue, 0)
        - p.variable_cost
        - CASE
            WHEN p.time_period = 'Night'
            THEN f.fixed_cost
            ELSE 0
          END,
        2
    ) AS contribution_margin,

    ROUND(
        (
            p.net_revenue
            + COALESCE(r.refund_revenue, 0)
            - p.variable_cost
            - CASE
                WHEN p.time_period = 'Night'
                THEN f.fixed_cost
                ELSE 0
              END
        ) / p.delivered_orders,
        2
    ) AS contribution_margin_per_order

FROM period_finance p
LEFT JOIN refund_summary r
    ON p.time_period = r.time_period
CROSS JOIN night_store_fixed_cost f
ORDER BY p.time_period;


-- =========================================================
-- Q7. CITY WITH MOST NEGATIVE NIGHT CONTRIBUTION PER ORDER
-- =========================================================

WITH night_orders AS (
    SELECT
        order_id,
        city,
        gmv,
        discount,
        delivery_fee,

        CAST(
            EXTRACT(
                HOUR FROM (
                    CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                )
            ) AS INTEGER
        ) AS order_hour

    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
      AND EXTRACT(
            HOUR FROM (
                CAST(created_at_ist AS TIMESTAMPTZ)
                AT TIME ZONE 'Asia/Kolkata'
            )
          ) < 4
),

refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS original_order_id,
        gmv,
        discount,
        delivery_fee
    FROM orders
    WHERE status = 'REFUNDED'
),

city_margin AS (
    SELECT
        n.city,
        COUNT(*) AS night_orders,

        SUM(
            0.22 * (n.gmv - n.discount)
            + n.delivery_fee
            + COALESCE(
                0.22 * (r.gmv - r.discount)
                + r.delivery_fee,
                0
            )
            - rc.rider_cost_per_order
            - 7
        ) AS variable_contribution

    FROM night_orders n
    JOIN rider_costs rc
        ON n.order_hour = rc.hour
    LEFT JOIN refunds r
        ON n.order_id = r.original_order_id
    GROUP BY n.city
),

city_fixed AS (
    SELECT
        city,
        COUNT(*) * 57 * 2300 AS fixed_cost
    FROM stores
    WHERE night_enabled = TRUE
    GROUP BY city
)

SELECT
    m.city,
    m.night_orders,
    COALESCE(f.fixed_cost, 0) AS fixed_cost,

    ROUND(
        (
            m.variable_contribution
            - COALESCE(f.fixed_cost, 0)
        ) / m.night_orders,
        2
    ) AS contribution_margin_per_night_order

FROM city_margin m
LEFT JOIN city_fixed f
    ON m.city = f.city
ORDER BY contribution_margin_per_night_order ASC
LIMIT 1;


-- =========================================================
-- Q8. NIGHT REPEAT RATE
-- Customers with 2+ night orders / Customers with 1+ night order
-- =========================================================

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
      AND EXTRACT(
            HOUR FROM (
                CAST(created_at_ist AS TIMESTAMPTZ)
                AT TIME ZONE 'Asia/Kolkata'
            )
          ) < 4
    GROUP BY customer_id
)

SELECT
    COUNT(*) AS night_customers,

    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_night_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / COUNT(*),
        2
    ) AS night_repeat_rate_percent

FROM customer_night_orders;


-- =========================================================
-- Q9. REFUND RATE: NIGHT VS DAY
-- Refund rate = Absolute refunded GMV / Delivered GMV
-- Refunds attributed to original order's time period.
-- =========================================================

WITH delivered AS (
    SELECT
        order_id,
        gmv,

        CASE
            WHEN EXTRACT(
                HOUR FROM (
                    CAST(created_at_ist AS TIMESTAMPTZ)
                    AT TIME ZONE 'Asia/Kolkata'
                )
            ) < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_period

    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
),

refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS original_order_id,
        gmv
    FROM orders
    WHERE status = 'REFUNDED'
),

period_summary AS (
    SELECT
        d.time_period,
        SUM(d.gmv) AS delivered_gmv,
        SUM(ABS(r.gmv)) AS refunded_gmv
    FROM delivered d
    LEFT JOIN refunds r
        ON d.order_id = r.original_order_id
    GROUP BY d.time_period
)

SELECT
    time_period,
    delivered_gmv,
    COALESCE(refunded_gmv, 0) AS refunded_gmv,

    ROUND(
        100.0 * COALESCE(refunded_gmv, 0)
        / delivered_gmv,
        2
    ) AS refund_rate_percent

FROM period_summary
ORDER BY time_period;


-- =========================================================
-- Q10. HOW MANY DUPLICATE ORDER ROWS WERE REMOVED?
-- =========================================================

SELECT
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id)
        AS duplicate_rows_removed
FROM raw_orders;


-- =========================================================
-- Q11. HOW MANY RAW ROWS HAVE UTC TIMESTAMPS?
-- Legacy POS timestamps are UTC in this dataset.
-- =========================================================

SELECT
    COUNT(*) AS raw_utc_timestamp_rows
FROM raw_orders
WHERE source_system = 'legacy_pos';


-- =========================================================
-- Q12. FREE DELIVERY EXPERIMENT
-- Night orders per assigned user and percentage lift.
-- All assigned users are included in the denominator,
-- including users who placed zero night orders.
-- =========================================================

WITH night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders
    WHERE status = 'DELIVERED'
      AND CAST(created_at_ist AS TIMESTAMPTZ)
          >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
      AND EXTRACT(
            HOUR FROM (
                CAST(created_at_ist AS TIMESTAMPTZ)
                AT TIME ZONE 'Asia/Kolkata'
            )
          ) < 4
    GROUP BY customer_id
),

user_summary AS (
    SELECT
        a.experiment_group,
        COUNT(*) AS assigned_users,

        SUM(
            COALESCE(n.night_orders, 0)
        ) AS total_night_orders

    FROM assignments a
    LEFT JOIN night_orders n
        ON a.customer_id = n.customer_id
    GROUP BY a.experiment_group
),

rates AS (
    SELECT
        experiment_group,
        assigned_users,
        total_night_orders,

       1.0 * total_night_orders / assigned_users
           AS night_orders_per_assigned_user

    FROM user_summary
)

SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(night_orders_per_assigned_user, 4)
        AS night_orders_per_assigned_user,

    ROUND(
        100.0 * (
            MAX(
                CASE
                    WHEN experiment_group = 'free_delivery'
                    THEN night_orders_per_assigned_user
                END
            ) OVER ()
            /
            MAX(
                CASE
                    WHEN experiment_group = 'control'
                    THEN night_orders_per_assigned_user
                END
            ) OVER ()
            - 1
        ),
        2
    ) AS lift_percent

FROM rates
ORDER BY experiment_group;
