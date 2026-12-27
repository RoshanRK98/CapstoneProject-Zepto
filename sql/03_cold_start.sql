-- E3(a): Count non-festive weekly observations in the recent 12-week window.
SELECT
    sku_id,
    COUNT(*) AS n_non_festive_weeks
FROM weekly_demand
WHERE week_no BETWEEN 133 AND 144
  AND is_festive_week = 0
GROUP BY sku_id
HAVING COUNT(*) < 4
ORDER BY sku_id;
