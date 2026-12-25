-- Part E3(a): Identify cold-start SKUs
-- SKUs with fewer than 4 non-festive weeks in weeks 133 to 144
SELECT
    sku_id,
    COUNT(CASE WHEN is_festive_week = 0 THEN 1 END) AS n_weeks
FROM
    weekly_demand
WHERE
    week_no BETWEEN 133 AND 144
GROUP BY
    sku_id
HAVING
    n_weeks < 4
ORDER BY
    sku_id;
