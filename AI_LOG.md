# AI Use Log (E4)

| Task | Tool | What was asked | What was checked | What was changed |
|---|---|---|---|---|
| A1–A2 implementation | ChatGPT (GPT-6) | Draft pandas cleaning code and weekly-demand SQL from the supplied task rules. | Verified row counts, distinct SKU counts, missing-value counts, price parsing and 4,332 weekly rows against the acceptance criteria. | Kept `price_inr` numeric and added `price_display` with `₹` for readable CSV output. |
| B1–B3 forecast | ChatGPT (GPT-6) | Implement R2/R4/R5, forecast output and SQL ranking. | Checked 120 main-forecast rows, weeks 145–148, week 147 label, cold-start exclusions and category ranking sums. | Kept numeric INR fields for computation and added display fields. |
| C1–C3 backtest | ChatGPT (GPT-6) | Build three-origin backtest, MAPE comparisons and empirical error band. | Verified 360 backtest rows, no-uplift comparison and recalculated μ, s, error shares and coverage from the saved CSV. | Added `lower_units` and `upper_units` to the main forecast using backtest calibration. |
| D1–D3 AI check | ChatGPT (GPT-6) | Draft an R2/R3/R4 prompt and audit the supplied SQL query. | Executed the supplied query on raw tables, checked calendar week labels and compared it with the cleaned SKU-level R3 calculation. | Corrected the event week/window, excluded festive baseline weeks and normalized data before aggregation. |
| E1–E3 decision and cold start | ChatGPT (GPT-6) | Draft the decision memo, model card and cold-start extension. | Reconciled memo totals to forecast CSVs and checked two-observation cold-start calculations and Navratri APE rows. | Kept cold-start INR value separate; labelled its intervals as optimistic and the Navratri check as in-sample. |

## Analysis limits

The exercise data is synthetic and cannot establish real Zepto demand. It does not contain inventory on hand, lost sales, stockouts, shelf life, promotions, substitutions, local competitor activity, supplier constraints, delivery lead times or actual store-level execution. Fixed prices prevent price-response analysis. The category multipliers are estimated from only two or three historical occurrences per festival. SKU031–SKU033 have only two recent non-festive observations, so their forecasts and intervals are much less reliable than those for the 30 core SKUs. Cause unknown for any pattern that the supplied fields cannot explain.
