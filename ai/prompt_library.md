# AI Prompt Library

## D1 — R2/R3/R4 festive-multiplier prompt

**Task**  
Calculate the SKU-level festive ratios (R3) and category/festival multipliers (R4), using the R2 baseline exactly as defined below.

**Context**  
This is the synthetic Zepto-like SKU demand exercise. The forecast origin is `{origin_week}`. The result will be used in a four-week SKU-level forecast. The only allowed input tables and columns are:

- `weekly_demand`: `sku_id TEXT`, `week_no INTEGER`, `week_start TEXT`, `is_festive_week INTEGER`, `festival_label TEXT/NULL`, `weekly_units REAL`, `price_inr INTEGER`.
- `sku_master`: `sku_id TEXT`, `sku_name TEXT`, `category TEXT`, `launch_date TEXT`.

**Constraints**  
1. Use only the columns listed above. Do not infer missing values or introduce other tables or fields.
2. For a target week W, R2 baseline is the mean `weekly_units` for that SKU in weeks W-12 through W-1 where `is_festive_week = 0`.
3. A SKU qualifies for that target week only when at least four such non-festive weekly observations exist. Otherwise exclude it from R3/R4 and list it as not qualified.
4. For a qualifying SKU and festive week W, R3 = `weekly_units(W) / baseline(W)`.
5. For each (`category`, `festival_label`) pair, R4 is the arithmetic mean of all qualifying SKU-week R3 ratios with `week_no <= {origin_week}`. Include only festive weeks (`is_festive_week = 1`).
6. Do not use any row with `week_no > {origin_week}`. Do not substitute a category-level total for a SKU-level ratio. Keep the category and festival label as separate grouping keys.
7. If a category/festival pair has no eligible ratios, report it as unavailable; do not guess a multiplier. List assumptions instead of guessing.

**Format**  
Return (a) an R3 table with `sku_id`, `category`, `week_no`, `festival_label`, `baseline_units`, `n_non_festive_weeks`, `weekly_units`, `festive_ratio`; (b) an R4 table with `category`, `festival_label`, `n_ratios`, `multiplier`; (c) a list of excluded SKU-week combinations and their observation counts; and (d) a concise list of assumptions. Include the origin week in the result heading.

## D3 — Reusable prompt entry

**Name:** Audit-safe SKU festive uplift multiplier  
**Use When:** Building or reviewing historical festive uplift ratios and category/festival multipliers for a weekly demand forecast.  
**Inputs:** `{origin_week}`, `{weekly_demand_table}`, `{sku_master_table}`, `{required_columns}`, `{baseline_window}`, `{minimum_non_festive_weeks}`.  
**Prompt:** Use only `{required_columns}` from `{weekly_demand_table}` and `{sku_master_table}`. For each target festive week W, calculate the SKU baseline as the mean weekly_units in weeks W-12 through W-1 where is_festive_week=0. Require at least `{minimum_non_festive_weeks}` non-festive observations. Calculate each eligible SKU's R3 ratio as weekly_units divided by that baseline. Calculate R4 as the arithmetic mean of those SKU-week ratios per category and festival_label, using only festive weeks with week_no <= `{origin_week}`. Never use future rows, aggregate raw daily units at category level, or replace missing values with zero. Return the requested R3 table, R4 table, excluded records and assumptions. List assumptions instead of guessing.  
**Check Before Sending:** Confirm (1) the event week number matches `festival_label`; (2) the baseline is exactly the previous 12 weeks; (3) only `is_festive_week=0` rows enter the baseline; (4) at least four observations are required; (5) the calculation is SKU-level before category averaging; (6) source rows are cleaned and SKU IDs are normalized; (7) no week after the origin is used.  
**Last Updated:** 2026-12-27
