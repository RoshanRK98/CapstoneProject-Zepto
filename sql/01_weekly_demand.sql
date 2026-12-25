-- Part A2: Weekly table in SQL
-- R1 Weekly demand: weekly_units = 7 * the average of the non-blank daily units_sold of a SKU in a week.
-- Joined clean daily table to calendar, grouped by SKU and week.
WITH raw_weekly AS (
    SELECT
        s.sku_id,
        c.week_no,
        c.week_start,
        c.is_festive_week,
        c.festival_label,
        AVG(s.units_sold) AS avg_daily_units,
        MAX(s.price_inr) AS price_inr
    FROM
        clean_daily_sales s
    JOIN
        calendar c
    ON
        s.sale_date = c.date
    GROUP BY
        s.sku_id,
        c.week_no,
        c.week_start,
        c.is_festive_week,
        c.festival_label
)
SELECT
    sku_id,
    week_no,
    week_start,
    is_festive_week,
    festival_label,
    (7.0 * avg_daily_units) AS weekly_units,
    price_inr
FROM
    raw_weekly
ORDER BY
    sku_id,
    week_no;
