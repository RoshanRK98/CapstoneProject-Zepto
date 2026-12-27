"""C1-C3 rolling-origin backtest, accuracy tables and empirical error band."""
from pathlib import Path
import pandas as pd
from forecast import load_inputs, make_forecast

OUTPUT_DIR = Path("outputs")
ORIGINS = (94, 113, 134)


def ape(actual, forecast):
    """Absolute percentage error, in percent."""
    return abs(actual - forecast) / actual * 100


def main() -> None:
    """Run three four-week backtests and write C1-C3 accuracy outputs."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    weekly, sku_master, calendar = load_inputs()
    all_rows = []
    for origin in ORIGINS:
        predicted = make_forecast(origin, weekly, sku_master, calendar)
        actual = weekly[["sku_id", "week_no", "weekly_units", "is_festive_week"]].rename(
            columns={"weekly_units": "actual_units"}
        )
        merged = predicted.merge(actual, on=["sku_id", "week_no"], how="inner")
        merged["origin_week"] = origin
        merged["model_ape_pct"] = merged.apply(lambda r: ape(r.actual_units, r.forecast_units), axis=1)
        merged["no_uplift_forecast_units"] = merged["baseline_units"]
        merged["no_uplift_ape_pct"] = merged.apply(
            lambda r: ape(r.actual_units, r.no_uplift_forecast_units), axis=1
        )
        merged["relative_error"] = (
            merged["actual_units"] - merged["forecast_units"]
        ) / merged["forecast_units"]
        all_rows.append(merged)

    backtest = pd.concat(all_rows, ignore_index=True)
    backtest.to_csv(OUTPUT_DIR / "backtest.csv", index=False)

    overall = pd.DataFrame([{
        "segment": "Overall",
        "n_rows": len(backtest),
        "model_mape_pct": backtest["model_ape_pct"].mean(),
        "no_uplift_mape_pct": backtest["no_uplift_ape_pct"].mean(),
    }])
    festive = (
        backtest.assign(segment=backtest["is_festive_week"].map({0: "Non-festive", 1: "Festive"}))
        .groupby("segment", as_index=False)
        .agg(n_rows=("model_ape_pct", "size"),
             model_mape_pct=("model_ape_pct", "mean"),
             no_uplift_mape_pct=("no_uplift_ape_pct", "mean"))
    )
    category = (
        backtest.groupby("category", as_index=False)
        .agg(n_rows=("model_ape_pct", "size"),
             model_mape_pct=("model_ape_pct", "mean"),
             no_uplift_mape_pct=("no_uplift_ape_pct", "mean"))
        .sort_values("category")
    )
    overall.to_csv(OUTPUT_DIR / "accuracy_overall.csv", index=False)
    festive.to_csv(OUTPUT_DIR / "accuracy_by_festive.csv", index=False)
    category.to_csv(OUTPUT_DIR / "accuracy_by_category.csv", index=False)

    e = backtest["relative_error"].dropna()
    mu = float(e.mean())
    std = float(e.std(ddof=1))
    within_1 = float(((e >= mu - std) & (e <= mu + std)).mean() * 100)
    within_2 = float(((e >= mu - 2 * std) & (e <= mu + 2 * std)).mean() * 100)
    lower = backtest["forecast_units"] * (1 + mu - 1.96 * std)
    upper = backtest["forecast_units"] * (1 + mu + 1.96 * std)
    inside_band = float(((backtest["actual_units"] >= lower) & (backtest["actual_units"] <= upper)).mean() * 100)
    summary = pd.DataFrame([
        {"metric": "relative_error_mean_mu", "value": mu},
        {"metric": "relative_error_sample_std_s", "value": std},
        {"metric": "share_within_mu_plusminus_1s_pct", "value": within_1},
        {"metric": "share_within_mu_plusminus_2s_pct", "value": within_2},
        {"metric": "backtest_actuals_inside_95pct_band_pct", "value": inside_band},
        {"metric": "band_lower_factor", "value": 1 + mu - 1.96 * std},
        {"metric": "band_upper_factor", "value": 1 + mu + 1.96 * std},
    ])
    summary.to_csv(OUTPUT_DIR / "accuracy_band.csv", index=False)

    print(f"C1 backtest rows: {len(backtest)} (expected 360)")
    print("C2 overall:")
    print(overall.to_string(index=False))
    print("C2 festive split:")
    print(festive.to_string(index=False))
    print("C2 category:")
    print(category.to_string(index=False))
    print("C3 accuracy band:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
