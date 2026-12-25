
## Model Card

### Model Description
- **Target**: Forecast weekly demand units and sales values for 30 active product SKUs.
- **Weeks**: Weeks 145 to 148 (4-week-ahead festive season horizon).
- **Training Data**: Weekly sales aggregated from daily transactions starting at Week 1 to Week 144.

### Methodology
1. **Baseline Estimation**: Computes the mean demand across the trailing 12 weeks, filtering out festive occurrences to avoid upward bias.
2. **Uplift Calibration**: Calculates a multiplier by dividing historical festive week actual demand by its corresponding non-festive baseline.
3. **Aggregation**: Aggregates ratios across SKUs in each category to compute stable category-level holiday scaling factors.

### Evaluation and Accuracy Bounds
- **Overall Model MAPE**: 8.81% (vs. baseline MAPE of 16.22%).
- **Festive Weeks MAPE**: 10.39% (vs. baseline festive MAPE of 28.17%).
- **Error Statistics**: Average relative error ($\mu$) is 0.0192, and the standard deviation of relative errors ($s$) is 0.1115.
- **Confidence Intervals**: Incorporates a 95% uncertainty band dynamically calculated using $\mu \pm 1.96 \times s$ over the backtest dataset.

### Drift Risks & Thresholds
1. **Systemic Error Drift**: Trigger re-fit if the trailing 4-week average APE exceeds 1.5 times the historical backtest average APE.
2. **Outlier Volume Spikes**: Trigger review if daily transactions exceed 1,000 units on more than 5 distinct days in a quarter.
3. **Product Selection Shift**: Trigger model update if a category's overall sales share shifts by more than 15 percentage points in a month.

### Key Limitations
1. **Synthetic Data**: The historical transactions are synthetically generated, which might lack organic macroeconomic trends.
2. **Sparse Festival Occurrences**: Each major annual festival has only two or three historical instances, restricting long-term temporal pattern identification.
3. **Cold-Start Vulnerability**: New SKUs (e.g., SKU031-SKU033) have insufficient historical non-festive weeks, requiring manual baseline adjustments.
