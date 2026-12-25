# AI Log (Part E4)

## Task-by-Task AI Usage

### Part A: Data Cleaning and Preparation
- **Tool**: Colab Copilot
- **Ask**: Write a pandas data-cleaning function to handle standardizing SKU IDs and converting formatted string prices with currency symbols into integers.
- **Check**: Verified if row count decreased from 30,374 to 30,324 and checked the number of blank values in `units_sold` (254 rows).
- **Change**: Updated the currency cleaning step regex from `[^0-9.]` to `[^0-9]` because prices were discovered to be integer-only values.

### Part B: Festive-Uplift Forecast
- **Tool**: OpenAI GPT-4o
- **Ask**: Design a python helper function to compute a baseline using trailing 12 non-festive weeks and handle the 4-week rule for qualifying SKUs.
- **Check**: Verified if newly launched SKUs (SKU031, SKU032, SKU033) were correctly flagged as cold-start SKUs.
- **Change**: Adjusted the baseline helper to raise a condition if the number of non-festive weeks within the 12-week window was strictly less than 4.

### Part C: Backtest and Accuracy Bounds
- **Tool**: Colab Copilot
- **Ask**: Write code to compute the confidence interval bounds using mean relative error ($\mu$) and standard deviation ($s$) on a dataframe.
- **Check**: Verified that 96.94% of error rates fall within $\mu \pm 2s$, which aligns perfectly with empirical estimates.
- **Change**: Added `np.maximum(0, ...)` constraint to prevent potential negative unit limits for the lower uncertainty bound.

### Part D: AI-Assisted Check
- **Tool**: OpenAI GPT-4o
- **Ask**: Write a system prompt that strictly constrains SQL-generation tasks based on specific mathematical rules.
- **Check**: Ensured the query outputs correct uplift values using SQLite database connections.
- **Change**: Changed database references in the generated query from the raw sales table to our cleaned aggregated weekly views.

### Part E: Decision, Extension and Repository
- **Tool**: Colab Copilot
- **Ask**: Generate sample standard deviation logic using ddof=1 for small datasets.
- **Check**: Checked the standard error calculation for $n=2$ records on the cold-start SKUs.
- **Change**: None.

## Analysis Limits
- **What the data could not tell us**: The exact macroeconomic drivers behind the high festive demand spikes in our synthetic dataset. Furthermore, because each festive holiday only occurred two or three times over the entire timeline, it was impossible to isolate compounding year-over-year growth factors or other external seasonal variables.
