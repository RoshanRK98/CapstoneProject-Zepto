-- Part B3: Top 3 SKUs of each category by 4-week forecast value
WITH forecast_data AS (
    -- We load from outputs/forecast_next4w.csv registered to database
    SELECT 
        f.sku_id,
        s.category,
        SUM(CAST(f.value_inr AS REAL)) AS total_val
    FROM 
        forecast_next4w f
    JOIN
        sku_master s ON f.sku_id = s.sku_id
    GROUP BY 
        f.sku_id,
        s.category
),
ranked_forecast AS (
    SELECT
        category,
        sku_id,
        total_val,
        SUM(total_val) OVER(PARTITION BY category) AS cat_total,
        ROW_NUMBER() OVER(PARTITION BY category ORDER BY total_val DESC) as rank
    FROM
        forecast_data
)
SELECT
    category,
    sku_id,
    total_val,
    (total_val / cat_total) AS value_share
FROM
    ranked_forecast
WHERE
    rank <= 3
ORDER BY
    category,
    rank;
