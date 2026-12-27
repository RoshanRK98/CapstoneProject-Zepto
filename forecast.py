"""R2/R4/R5 festive uplift forecast and E3 cold-start extension."""
from __future__ import annotations
from pathlib import Path
import argparse
import numpy as np
import pandas as pd

DATA_DIR = Path("data")
OUTPUT_DIR = Path("outputs")


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load the weekly demand, SKU master and calendar tables."""
    weekly = pd.read_csv(DATA_DIR / "weekly_demand.csv")
    sku_master = pd.read_csv(DATA_DIR / "sku_master.csv")
    calendar = pd.read_csv(DATA_DIR / "calendar.csv")
    weekly["festival_label"] = weekly["festival_label"].fillna("")
    calendar["festival_label"] = calendar["festival_label"].fillna("")
    return weekly, sku_master, calendar


def baseline(weekly: pd.DataFrame, sku_id: str, week_no: int) -> tuple[float | None, int]:
    """Return R2 mean and count for non-festive weeks W-12 through W-1.

    A baseline is returned only when at least four non-festive weekly rows exist.
    """
    history = weekly.loc[
        weekly["sku_id"].eq(sku_id)
        & weekly["week_no"].between(week_no - 12, week_no - 1)
        & weekly["is_festive_week"].eq(0),
        "weekly_units",
    ].dropna()
    n_weeks = int(history.shape[0])
    if n_weeks < 4:
        return None, n_weeks
    return float(history.mean()), n_weeks


def festive_multipliers(
    origin: int,
    weekly: pd.DataFrame | None = None,
    sku_master: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Calculate R4 category/festival multipliers using only data up to origin."""
    if weekly is None or sku_master is None:
        loaded_weekly, loaded_skus, _ = load_inputs()
        weekly = loaded_weekly if weekly is None else weekly
        sku_master = loaded_skus if sku_master is None else sku_master

    joined = weekly.merge(sku_master[["sku_id", "category"]], on="sku_id", how="left")
    ratios: list[dict[str, object]] = []
    historic_festive = joined.loc[
        joined["week_no"].le(origin) & joined["is_festive_week"].eq(1)
    ]
    for row in historic_festive.itertuples(index=False):
        base, n_weeks = baseline(weekly, row.sku_id, int(row.week_no))
        if base is None or base == 0:
            continue
        ratios.append({
            "category": row.category,
            "festival_label": row.festival_label,
            "sku_id": row.sku_id,
            "week_no": int(row.week_no),
            "festive_ratio": float(row.weekly_units) / base,
            "baseline_n_weeks": n_weeks,
        })
    ratio_frame = pd.DataFrame(ratios)
    if ratio_frame.empty:
        return pd.DataFrame(columns=["category", "festival_label", "multiplier", "n_ratios"])
    return (
        ratio_frame.groupby(["category", "festival_label"], as_index=False)
        .agg(multiplier=("festive_ratio", "mean"), n_ratios=("festive_ratio", "size"))
    )


def _inr_label(value: float | int) -> str:
    """Format a numeric INR value for display without changing its numeric field."""
    return f"₹{float(value):,.2f}"


def make_forecast(
    origin: int,
    weekly: pd.DataFrame | None = None,
    sku_master: pd.DataFrame | None = None,
    calendar: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Apply R5 for four weeks after origin; no observations after origin are used."""
    if weekly is None or sku_master is None or calendar is None:
        loaded_weekly, loaded_skus, loaded_calendar = load_inputs()
        weekly = loaded_weekly if weekly is None else weekly
        sku_master = loaded_skus if sku_master is None else sku_master
        calendar = loaded_calendar if calendar is None else calendar

    multipliers = festive_multipliers(origin, weekly, sku_master)
    multiplier_lookup = {
        (row.category, row.festival_label): float(row.multiplier)
        for row in multipliers.itertuples(index=False)
    }
    future = (
        calendar.loc[calendar["week_no"].between(origin + 1, origin + 4),
                     ["week_no", "week_start", "festival_label"]]
        .drop_duplicates()
        .sort_values("week_no")
    )
    sku_prices = (
        weekly.loc[weekly["week_no"].le(origin)]
        .groupby("sku_id", as_index=False)["price_inr"].median()
    )
    sku_info = sku_master.merge(sku_prices, on="sku_id", how="left")
    rows: list[dict[str, object]] = []
    for sku in sku_info.itertuples(index=False):
        base, n_weeks = baseline(weekly, sku.sku_id, origin + 1)
        if base is None:
            continue
        for target in future.itertuples(index=False):
            label = target.festival_label or ""
            multiplier = 1.0 if not label else multiplier_lookup.get((sku.category, label), 1.0)
            forecast_units = base * multiplier
            price = int(round(float(sku.price_inr)))
            value = forecast_units * price
            rows.append({
                "sku_id": sku.sku_id,
                "category": sku.category,
                "week_no": int(target.week_no),
                "week_start": target.week_start,
                "festival_label": label,
                "baseline_units": base,
                "multiplier": multiplier,
                "forecast_units": forecast_units,
                "price_inr": price,
                "value_inr": value,
                "price_display": _inr_label(price),
                "value_display": _inr_label(value),
                "baseline_n_weeks": n_weeks,
            })
    return pd.DataFrame(rows)


def make_cold_start_forecast(
    origin: int,
    weekly: pd.DataFrame,
    sku_master: pd.DataFrame,
    calendar: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build E3 cold-start forecasts and the two-week Navratri reality check."""
    recent = weekly.loc[weekly["week_no"].between(origin - 11, origin)]
    non_festive_counts = (
        recent.loc[recent["is_festive_week"].eq(0)]
        .groupby("sku_id").size()
    )
    cold_ids = [sku for sku, count in non_festive_counts.items() if count < 4]
    sku_rows = sku_master.loc[sku_master["sku_id"].isin(cold_ids)].merge(
        weekly.groupby("sku_id", as_index=False)["price_inr"].median(), on="sku_id", how="left"
    )
    multipliers = festive_multipliers(origin, weekly, sku_master)
    multiplier_lookup = {
        (row.category, row.festival_label): float(row.multiplier)
        for row in multipliers.itertuples(index=False)
    }
    future = calendar.loc[calendar["week_no"].between(origin + 1, origin + 4),
                           ["week_no", "week_start", "festival_label"]].drop_duplicates()
    output_rows: list[dict[str, object]] = []
    reality_rows: list[dict[str, object]] = []

    for sku in sku_rows.itertuples(index=False):
        own_hist = recent.loc[
            recent["sku_id"].eq(sku.sku_id) & recent["is_festive_week"].eq(0), "weekly_units"
        ].dropna()
        n_weeks = int(own_hist.shape[0])
        own_base = float(own_hist.mean()) if n_weeks else np.nan
        sample_sd = float(own_hist.std(ddof=1)) if n_weeks > 1 else np.nan
        margin = 1.96 * sample_sd / np.sqrt(n_weeks) if n_weeks > 1 else np.nan
        ci_low = own_base - margin if np.isfinite(margin) else np.nan
        ci_high = own_base + margin if np.isfinite(margin) else np.nan
        for target in future.itertuples(index=False):
            label = target.festival_label or ""
            multiplier = 1.0 if not label else multiplier_lookup.get((sku.category, label), 1.0)
            units = own_base * multiplier
            price = int(round(float(sku.price_inr)))
            value = units * price
            output_rows.append({
                "sku_id": sku.sku_id,
                "week_no": int(target.week_no),
                "festival_label": label,
                "n_weeks": n_weeks,
                "baseline_units": own_base,
                "baseline_ci_lower_units": ci_low,
                "baseline_ci_upper_units": ci_high,
                "multiplier": multiplier,
                "forecast_units": units,
                "price_inr": price,
                "value_inr": value,
                "price_display": _inr_label(price),
                "value_display": _inr_label(value),
            })

        # Historical Navratri validation uses the R2 window for each target week.
        for target_week in (143, 144):
            actual_row = weekly.loc[
                weekly["sku_id"].eq(sku.sku_id) & weekly["week_no"].eq(target_week)
            ]
            if actual_row.empty:
                continue
            # Cold-start validation uses every available prior non-festive week,
            # even though n=2 is below the four-week production qualification rule.
            target_hist = weekly.loc[
                weekly["sku_id"].eq(sku.sku_id)
                & weekly["week_no"].between(target_week - 12, target_week - 1)
                & weekly["is_festive_week"].eq(0),
                "weekly_units",
            ].dropna()
            target_n = int(target_hist.shape[0])
            target_base = float(target_hist.mean()) if target_n else None
            nav_multiplier = multiplier_lookup.get((sku.category, "Navratri"), 1.0)
            predicted = (target_base * nav_multiplier) if target_base is not None else np.nan
            actual = float(actual_row.iloc[0]["weekly_units"])
            error = abs(actual - predicted) / actual * 100 if np.isfinite(predicted) and actual else np.nan
            reality_rows.append({
                "sku_id": sku.sku_id,
                "category": sku.category,
                "week_no": target_week,
                "festival_label": "Navratri",
                "baseline_units": target_base,
                "baseline_n_weeks": target_n,
                "multiplier": nav_multiplier,
                "predicted_units": predicted,
                "actual_units": actual,
                "ape_pct": error,
                "note": "Category multiplier includes weeks 143 and 144 for qualifying main SKUs.",
            })

    return pd.DataFrame(output_rows), pd.DataFrame(reality_rows)


def _add_accuracy_band(forecast: pd.DataFrame) -> pd.DataFrame:
    """Add C3 calibrated lower/upper forecast bounds from the 360-row backtest."""
    backtest_path = OUTPUT_DIR / "backtest.csv"
    if not backtest_path.exists():
        raise FileNotFoundError("Run python backtest.py before python forecast.py to create C3 bounds.")
    backtest = pd.read_csv(backtest_path)
    errors = ((backtest["actual_units"] - backtest["forecast_units"]) / backtest["forecast_units"]).dropna()
    mu = float(errors.mean())
    std = float(errors.std(ddof=1))
    lower_factor = 1 + mu - 1.96 * std
    upper_factor = 1 + mu + 1.96 * std
    forecast["lower_units"] = forecast["forecast_units"] * lower_factor
    forecast["upper_units"] = forecast["forecast_units"] * upper_factor
    forecast["lower_value_inr"] = forecast["lower_units"] * forecast["price_inr"]
    forecast["upper_value_inr"] = forecast["upper_units"] * forecast["price_inr"]
    forecast["lower_value_display"] = forecast["lower_value_inr"].map(_inr_label)
    forecast["upper_value_display"] = forecast["upper_value_inr"].map(_inr_label)
    return forecast


def main() -> None:
    """Create the four-week forecast and cold-start outputs at origin 144."""
    parser = argparse.ArgumentParser(description="Create Zepto SKU-level forecasts.")
    parser.add_argument("--origin", type=int, default=144)
    args = parser.parse_args()
    OUTPUT_DIR.mkdir(exist_ok=True)
    weekly, sku_master, calendar = load_inputs()

    forecast = make_forecast(args.origin, weekly, sku_master, calendar)
    forecast = _add_accuracy_band(forecast)
    forecast.to_csv(OUTPUT_DIR / "forecast_next4w.csv", index=False)
    print("B2 forecast at origin", args.origin)
    for week, group in forecast.groupby("week_no", sort=True):
        print(f"week {week}: {group['forecast_units'].sum():,.2f} units; INR {group['value_inr'].sum():,.2f}")
    all_ids = set(sku_master["sku_id"])
    included = set(forecast["sku_id"])
    print("Cold-start SKUs left out:", ", ".join(sorted(all_ids - included)))
    print(f"Saved {OUTPUT_DIR / 'forecast_next4w.csv'} ({len(forecast)} rows)")

    cold, reality = make_cold_start_forecast(args.origin, weekly, sku_master, calendar)
    cold.to_csv(OUTPUT_DIR / "forecast_cold_start.csv", index=False)
    reality.to_csv(OUTPUT_DIR / "cold_start_reality_check.csv", index=False)
    print(f"E3 cold-start output: {len(cold)} rows; reality-check rows: {len(reality)}")
    print(f"Cold-start four-week value: INR {cold['value_inr'].sum():,.2f}")


if __name__ == "__main__":
    main()
