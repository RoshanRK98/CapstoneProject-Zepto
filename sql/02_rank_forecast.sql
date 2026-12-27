-- B3: Rank each category's SKUs by total four-week INR forecast value.
WITH sku_value AS (
    SELECT
        s.category,
        f.sku_id,
        s.sku_name,
        SUM(f.value_inr) AS four_week_value_inr
    FROM forecast_next4w AS f
    INNER JOIN sku_master AS s
        ON f.sku_id = s.sku_id
    GROUP BY s.category, f.sku_id, s.sku_name
),
ranked AS (
    SELECT
        category,
        sku_id,
        sku_name,
        four_week_value_inr,
        100.0 * four_week_value_inr
            / SUM(four_week_value_inr) OVER (PARTITION BY category) AS category_value_share_pct,
        ROW_NUMBER() OVER (
            PARTITION BY category
            ORDER BY four_week_value_inr DESC, sku_id
        ) AS category_rank
    FROM sku_value
)
SELECT
    category,
    category_rank,
    sku_id,
    sku_name,
    ROUND(four_week_value_inr, 2) AS four_week_value_inr,
    '₹' || printf('%.2f', four_week_value_inr) AS four_week_value_display,
    ROUND(category_value_share_pct, 2) AS category_value_share_pct
FROM ranked
WHERE category_rank <= 3
ORDER BY category, category_rank;
