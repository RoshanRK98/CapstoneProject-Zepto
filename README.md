# Zepto SKU-Level Demand-Forecasting Model

**Program:** Applied AI & Data Intelligence · Vishlesan i-hub - IIT Patna  
**Batch:** WE-DA-EN-II-2608  
**Branch:** `main`  
**Scenario:** Synthetic demand for one Mumbai dark-store cluster; this is not Zepto production data.

## Run order

Use Python 3 with `pandas` and `numpy`. SQLite is included with Python. Run every command from the repository root, in this order:

```bash
python generate_data.py
python clean_data.py
python run_sql.py sql/01_weekly_demand.sql data/weekly_demand.csv
python backtest.py
python forecast.py
python run_sql.py sql/02_rank_forecast.sql outputs/category_rank.csv
python run_sql.py sql/03_cold_start.sql outputs/cold_start_eligibility.csv
```

`generate_data.py` and `run_sql.py` are the supplied scripts and are unchanged. `backtest.py` is run before `forecast.py` because the forecast file includes the C3 accuracy band calculated from the backtest. The scripts use relative paths and can run in Google Colab after the repository is cloned or its files are uploaded. The assignment deliverable is the repository files and CSV/Markdown outputs, not a hosted notebook or dashboard.

### Currency columns

Numeric columns such as `price_inr` and `value_inr` remain numeric so pandas and SQLite can calculate correctly. To show currency in CSV previews, derived CSVs also include text columns such as `price_display`, `value_display`, and `four_week_value_display`, each prefixed with `₹`. All amounts are INR. No dollar amounts are used.

## Part A — Data cleaning and weekly table

### A1. Data-quality log

| Rule | Rows affected | Row count after rule | Distinct SKU IDs after rule | Check proving the fix |
|---|---:|---:|---:|---|
| Drop exact duplicate rows | 50 | 30,324 | 96 | No exact duplicate rows remain (`duplicated().sum() = 0`). |
| Strip SKU spaces and uppercase | 0 rows removed; 63 ID variants merged | 30,324 | 33 | All IDs match `SKU` followed by three digits; expected 33 IDs. |
| Parse `selling_price` into whole-number `price_inr` | 0 unparsed prices | 30,324 | 33 | `price_inr` is numeric and has no null values. |
| Blank `units_sold` above 1,000 | 12 values blanked | 30,324 | 33 | No remaining non-blank `units_sold` value exceeds 1,000. |
| Preserve every other blank `units_sold` | 242 original blanks retained | 30,324 | 33 | 254 blanks remain in total: 242 original missing values plus 12 entry errors. |

**Do I need `units_sold`?** Yes. It is the daily demand measure used to build weekly demand. A blank means the sale was unrecorded or invalid, not that zero units sold. Replacing a blank with zero would invent a sale observation and lower the calculated average, so blanks remain missing and `AVG()` ignores them.

### A2. Weekly table

`sql/01_weekly_demand.sql` joins `clean_daily_sales` to `calendar` by date and applies R1: `weekly_units = 7 × AVG(non-blank daily units_sold)`. The saved `data/weekly_demand.csv` has **4,332 rows**. SKU031–SKU033 each have four weekly rows, weeks 141–144.

## Part B — Forecast at origin 144

### B2. Cluster forecast

The main forecast includes the 30 qualifying core SKUs and excludes cold-start SKUs SKU031, SKU032 and SKU033. Week ranges are Monday to Sunday.

| Week | Dates | Festival label | Forecast units | Forecast value |
|---:|---|---|---:|---:|
| 145 | 6–12 Oct 2025 | Non-festive | 17,603.73 | ₹6,908,890.52 |
| 146 | 13–19 Oct 2025 | Diwali run-up | 23,751.02 | ₹9,592,994.66 |
| 147 | 20–26 Oct 2025 | Diwali | 29,851.68 | ₹12,222,899.36 |
| 148 | 27 Oct–2 Nov 2025 | Post-Diwali | 16,500.80 | ₹6,245,978.77 |
| **Total** | **4 weeks** |  | **87,707.23** | **₹34,970,763.31** |

### B3. Top three SKUs by category

Four-week value is summed per SKU; share is that SKU's value divided by its category's four-week value.

| Category | Rank | SKU | Product | Four-week value | Category share |
|---|---:|---|---|---:|---:|
| Beverages | 1 | SKU025 | Rose Sharbat 750ml | ₹1,009,204.85 | 30.52% |
| Beverages | 2 | SKU024 | Coconut Water 200ml | ₹860,388.74 | 26.02% |
| Beverages | 3 | SKU022 | Filter Coffee 250g | ₹760,680.77 | 23.00% |
| Diyas & Decor | 1 | SKU012 | Rangoli Colour Set | ₹1,070,670.31 | 37.12% |
| Diyas & Decor | 2 | SKU011 | Clay Diya Pack of 12 | ₹878,182.87 | 30.45% |
| Diyas & Decor | 3 | SKU015 | Torana Door Hanging | ₹363,876.34 | 12.62% |
| Dry Fruits | 1 | SKU006 | Almonds 500g | ₹1,938,768.07 | 24.49% |
| Dry Fruits | 2 | SKU007 | Cashews 500g | ₹1,894,293.36 | 23.93% |
| Dry Fruits | 3 | SKU008 | Raisins 500g | ₹1,609,152.36 | 20.33% |
| Snacks | 1 | SKU016 | Namkeen Mix 400g | ₹1,119,986.19 | 36.65% |
| Snacks | 2 | SKU020 | Masala Peanuts 200g | ₹591,581.14 | 19.36% |
| Snacks | 3 | SKU018 | Chakli 250g | ₹475,725.03 | 15.57% |
| Staples | 1 | SKU029 | Sugar 1kg | ₹3,449,487.31 | 28.42% |
| Staples | 2 | SKU026 | Sunflower Oil 1L | ₹2,982,037.91 | 24.57% |
| Staples | 3 | SKU030 | Ghee 500ml | ₹2,794,611.32 | 23.03% |
| Sweets | 1 | SKU005 | Rasgulla Tin 1kg | ₹1,582,578.83 | 27.90% |
| Sweets | 2 | SKU004 | Motichoor Ladoo 500g | ₹1,273,620.09 | 22.46% |
| Sweets | 3 | SKU002 | Soan Papdi 500g | ₹1,254,076.05 | 22.11% |

## Part C — Backtest and accuracy

### C1. Backtest setup

`outputs/backtest.csv` contains **360 rows**: three origins (94, 113 and 134), 30 qualifying SKUs and four forecast weeks per origin. Each origin uses only history up to itself. The no-uplift comparison is the baseline alone.

### C2. Mean absolute percentage error (MAPE)

| Segment | Rows | Model MAPE | No-uplift MAPE |
|---|---:|---:|---:|
| Overall | 360 | 8.81% | 16.22% |
| Festive | 150 | 10.39% | 28.17% |
| Non-festive | 210 | 7.69% | 7.69% |

The uplift model lowers overall MAPE versus the baseline-only forecast. The largest improvement is in festive weeks, where the no-uplift baseline misses the event lift. In non-festive weeks both forecasts are identical by definition because their multiplier is 1.

| Category | Rows | Model MAPE | No-uplift MAPE |
|---|---:|---:|---:|
| Beverages | 60 | 7.93% | 11.05% |
| Diyas & Decor | 60 | 10.07% | 20.11% |
| Dry Fruits | 60 | 10.10% | 18.59% |
| Snacks | 60 | 8.70% | 16.27% |
| Staples | 60 | 8.17% | 9.21% |
| Sweets | 60 | 7.92% | 22.10% |

By category, the model improves MAPE in every category; the largest difference from the baseline-only result is in Sweets. Diyas & Decor and Dry Fruits have the highest model MAPE among the six categories.

### C3. Accuracy band

Relative error is `e = (actual − forecast) ÷ forecast` across all 360 backtest rows. Using the sample standard deviation:

| Measure | Result |
|---|---:|
| Mean relative error, μ | 0.019203 (1.92%) |
| Sample standard deviation, s | 0.111495 (11.15%) |
| Share within μ ± 1s | 66.94% (empirical rule reference: 68%) |
| Share within μ ± 2s | 96.94% (empirical rule reference: 95%) |
| Backtest actuals inside μ ± 1.96s forecast band | 96.67% |
| Lower/upper multipliers applied to forecast | 0.800672 / 1.237734 |

The empirical shares are close to the 68%/95% reference, and 96.67% of backtest actuals fall inside the calculated 95%-style band; this is a backtest calibration check, not a guarantee for future weeks. The band is applied to every row in `outputs/forecast_next4w.csv` as `lower_units` and `upper_units`.

## Part D — AI-assisted check

The prompt, audit evidence, corrected query and reusable prompt entry are in `ai/prompt_library.md` and `ai/draft_audit.md`. The supplied query incorrectly labels week 95 as Diwali; in the supplied calendar week 95 is Diwali run-up and week 96 is Diwali. The audit also checks the raw SKU join, baseline window, festive-week exclusion, aggregation grain and raw-data cleaning.

## Part E — Cold-start extension

`sql/03_cold_start.sql` identifies SKU031, SKU032 and SKU033 with two non-festive observations each in weeks 133–144. `outputs/forecast_cold_start.csv` has 12 rows (three SKUs × four weeks); its four-week INR total is **₹4,043,766.28**, kept separate from the main cluster forecast. `outputs/cold_start_reality_check.csv` contains six Navratri checks for weeks 143 and 144. The category Navratri multiplier was learned from the 30 qualifying SKUs and includes those two weeks; therefore this is an in-sample category-multiplier check, not an independent validation.

## Model card

**Forecast:** Weekly SKU demand for weeks 145–148 (6 October–2 November 2025) at origin 144, for 30 qualifying core SKUs in one synthetic Mumbai cluster.  
**Data:** 144 weeks from 2 January 2023 to 5 October 2025; 30 core SKUs plus three launched on 8 September 2025. Daily demand is synthetic and fixed by the assignment generator.  
**Method (five steps):** (1) Calculate weekly units as seven times the average non-blank daily units. (2) For each SKU/week, average the previous 12 non-festive weeks, requiring at least four. (3) Divide each festive week's units by that SKU's own prior baseline. (4) Average eligible ratios by category and festival label using only events at or before the origin. (5) Multiply the origin's next-week baseline by the relevant category multiplier, or by 1 for non-festive weeks; multiply units by fixed SKU price for INR value.  
**Accuracy:** Overall MAPE 8.81% versus 16.22% for no-uplift; festive 10.39% versus 28.17%; non-festive 7.69% for both. By category, model MAPE ranges from 7.92% (Sweets) to 10.10% (Dry Fruits). C3 has μ=1.92%, s=11.15%; 66.94%/96.94% of errors fall within ±1s/±2s, and 96.67% of backtest actuals fall inside the 1.96s band.  
**Drift risks:** Assumption: re-fit if latest four-week MAPE exceeds 1.5× the 8.81% backtest MAPE; re-check category multipliers if the latest two observed ratios differ from the stored multiplier by more than 25%; re-fit an SKU baseline if its latest four non-festive-week mean differs from its forecast baseline by more than 20%.  
**Limitations:** The data is synthetic, not Zepto sales. Each festival has only two or three historical occurrences, so event estimates are sparse. There is no inventory, stockout, expiry, promotion, competitor or supplier lead-time data; prices are fixed. New SKUs have only two recent non-festive weeks and should be treated separately.

## Script output excerpt

```text
30374 raw rows written
Input: rows=30,374, distinct_sku_id=96
Rule 1: rows 30,374 -> 30,324; distinct SKU IDs 96 -> 96; 50 duplicates removed
Rule 2: rows 30,324 -> 30,324; distinct SKU IDs 96 -> 33
Rule 3: no unparsed prices
Rule 4: 12 high values blanked
Rule 5: 254 blank units_sold values total after retaining 242 original blanks and 12 newly blanked entry errors
Saved data/clean_daily_sales.csv (30,324 rows; 33 distinct SKUs)
C1 backtest rows: 360 (expected 360)
B2 forecast: 120 rows
E3 cold-start output: 12 rows; reality-check rows: 6
```

## Repository contents

See the submitted paths: `generate_data.py`, `run_sql.py`, `clean_data.py`, `forecast.py`, `backtest.py`, `sql/`, `data/`, `outputs/`, `ai/`, `docs/decision_memo.md` and `AI_LOG.md`. Run all commands from the repository root on `main`.
