# D2 — Audit of the supplied AI SQL draft

## Draft run and defects

The supplied SQL was run against `raw_daily_sales`, `sku_master` and `calendar`. Its output is reproduced below. The `week_no = 95` row is not the 2024 Diwali week: in the supplied calendar, week 95 starts 21 October 2024 and is **Diwali run-up**; week 96 starts 28 October 2024 and is **Diwali**.

| Category | Draft week 95 units | Draft base (weeks 83–94) | Draft uplift |
|---|---:|---:|---:|
| Beverages | 3,415 | 3,036 | 1.12 |
| Diyas & Decor | 1,905 | 1,280 | 1.49 |
| Dry Fruits | 1,953 | 1,192 | 1.64 |
| Snacks | 4,829 | 3,545 | 1.36 |
| Staples | 4,112 | 4,034 | 1.02 |
| Sweets | 2,362 | 1,600 | 1.48 |

At least six defects are evidenced:

1. **Wrong event week.** The draft filters `week_no = 95`. The calendar query returns week 95 = `Diwali run-up` (week start 2024-10-21) and week 96 = `Diwali` (week start 2024-10-28). Fix: select `week_no = 96` and verify `festival_label = 'Diwali'`.
2. **Wrong R2 window for the actual event.** For Diwali week 96, the 12 previous weeks are 84–95, not 83–94. Fix: use `week_no BETWEEN 84 AND 95` for the week-96 baseline.
3. **Festive weeks are in the draft baseline.** The calendar contains four festive weeks inside weeks 83–94. R2 explicitly excludes festive weeks. Fix: add `is_festive_week = 0` to the baseline filter.
4. **Wrong aggregation grain and metric.** The draft sums raw daily units to category/week and averages category totals. R1 requires seven times the mean of non-blank daily units at SKU/week, and R3 is a ratio for each SKU before R4 averages those ratios. Fix: use the cleaned `weekly_demand` table and divide each SKU's Diwali weekly_units by that SKU's R2 baseline, then average the SKU ratios by category.
5. **Unclean SKU identifiers lose rows in the join.** The raw join matched 28,225 of 30,374 rows; 2,149 rows did not match because raw `sku_id` values include lower-case and trailing-space variants. Fix: use `clean_daily_sales` after trimming and uppercasing, then use `weekly_demand` for this analysis.
6. **Raw duplicate and error rows remain.** The raw source has 50 exact duplicate rows and 12 injected `units_sold` values above 1,000, plus missing values. Fix: run A1 first; exact duplicates are removed and invalid high sales values are blanked, not treated as demand.

## Corrected query on the cleaned weekly table

This query calculates the 2024 Diwali R3 ratio separately for every eligible SKU, then averages ratios within category. It uses week 96 and the prior 12 weeks (84–95), with the R2 non-festive filter and four-observation qualification rule.

```sql
WITH diwali_week AS (
    SELECT s.category, w.sku_id, w.weekly_units AS diwali_units
    FROM weekly_demand AS w
    JOIN sku_master AS s ON w.sku_id = s.sku_id
    WHERE w.week_no = 96
      AND w.is_festive_week = 1
      AND w.festival_label = 'Diwali'
),
sku_baseline AS (
    SELECT s.category, w.sku_id,
           AVG(w.weekly_units) AS baseline_units,
           COUNT(w.weekly_units) AS n_non_festive_weeks
    FROM weekly_demand AS w
    JOIN sku_master AS s ON w.sku_id = s.sku_id
    WHERE w.week_no BETWEEN 84 AND 95
      AND w.is_festive_week = 0
    GROUP BY s.category, w.sku_id
    HAVING COUNT(w.weekly_units) >= 4
),
ratios AS (
    SELECT d.category, d.sku_id, d.diwali_units, b.baseline_units,
           d.diwali_units / b.baseline_units AS r3_ratio
    FROM diwali_week AS d
    JOIN sku_baseline AS b
      ON d.sku_id = b.sku_id AND d.category = b.category
)
SELECT category, COUNT(*) AS n_skus,
       ROUND(AVG(r3_ratio), 4) AS corrected_r3_uplift
FROM ratios
GROUP BY category
ORDER BY category;
```

## Before and after by category

| Category | Draft uplift (week 95) | Corrected 2024 Diwali R3 (week 96) | Eligible core SKUs |
|---|---:|---:|---:|
| Beverages | 1.12 | 1.1636 | 5 |
| Diyas & Decor | 1.49 | 3.1683 | 5 |
| Dry Fruits | 1.64 | 2.2919 | 5 |
| Snacks | 1.36 | 1.8689 | 5 |
| Staples | 1.02 | 1.2561 | 5 |
| Sweets | 1.48 | 2.3962 | 5 |

The corrected values differ because the draft measures a different week, includes festive weeks in its base, loses malformed SKU IDs, and compares category-level raw sums. The corrected calculation uses clean SKU-week demand, each SKU's non-festive baseline and the per-SKU ratio required by R3 before category averaging. The figures are exercise outputs from synthetic data.
