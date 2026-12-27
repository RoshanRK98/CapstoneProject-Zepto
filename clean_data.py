"""Clean the generated daily sales file using the ordered A1 rules."""
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data")


def _counts(frame: pd.DataFrame) -> tuple[int, int]:
    """Return row count and distinct SKU count."""
    return len(frame), frame["sku_id"].nunique(dropna=True)


def main() -> None:
    """Apply A1 cleaning rules, report each step, and save the clean table."""
    source = DATA_DIR / "raw_daily_sales.csv"
    output = DATA_DIR / "clean_daily_sales.csv"
    df = pd.read_csv(source)

    print("A1 cleaning log")
    print(f"Input: rows={len(df):,}, distinct_sku_id={df['sku_id'].nunique(dropna=True):,}")

    before = _counts(df)
    df = df.drop_duplicates().copy()
    after = _counts(df)
    print(f"Rule 1 - drop exact duplicates: rows {before[0]:,} -> {after[0]:,}; distinct SKU IDs {before[1]} -> {after[1]}; rows affected={before[0]-after[0]:,}")

    before = _counts(df)
    df["sku_id"] = df["sku_id"].astype("string").str.strip().str.upper()
    after = _counts(df)
    print(f"Rule 2 - strip spaces and uppercase SKU IDs: rows {before[0]:,} -> {after[0]:,}; distinct SKU IDs {before[1]} -> {after[1]}; distinct IDs merged={before[1]-after[1]:,}")

    before = _counts(df)
    # Keep only digits from the currency-formatted text; regex=True is required by the brief.
    df["price_inr"] = pd.to_numeric(
        df["selling_price"].astype("string").str.replace(r"[^0-9]", "", regex=True),
        errors="coerce",
    ).astype("Int64")
    df = df.drop(columns=["selling_price"])
    after = _counts(df)
    print(f"Rule 3 - parse selling_price to whole-number price_inr: rows {before[0]:,} -> {after[0]:,}; distinct SKU IDs {before[1]} -> {after[1]}; unparsed prices={int(df['price_inr'].isna().sum())}")

    preexisting_blanks = int(df["units_sold"].isna().sum())
    before = _counts(df)
    bad = df["units_sold"].gt(1000).fillna(False)
    changed = int(bad.sum())
    df.loc[bad, "units_sold"] = pd.NA
    after = _counts(df)
    print(f"Rule 4 - blank units_sold above 1,000: rows {before[0]:,} -> {after[0]:,}; distinct SKU IDs {before[1]} -> {after[1]}; newly blanked={changed}")
    before = _counts(df)
    # Deliberately do not fill the pre-existing missing values with zero.
    after = _counts(df)
    print(f"Rule 5 - preserve every other blank units_sold: rows {before[0]:,} -> {after[0]:,}; distinct SKU IDs {before[1]} -> {after[1]}; pre-existing blanks retained={preexisting_blanks}")

    df["units_sold"] = pd.to_numeric(df["units_sold"], errors="coerce")
    # Keep price_inr numeric for SQL/math and add a user-facing INR label.
    df["price_display"] = df["price_inr"].map(
        lambda value: f"₹{int(value):,}" if pd.notna(value) else ""
    )
    df = df[["sale_date", "sku_id", "units_sold", "price_inr", "price_display"]]
    df.to_csv(output, index=False)
    print(f"Saved {output} ({len(df):,} rows; {df['sku_id'].nunique()} distinct SKUs)")
    print(f"Final blank units_sold={int(df['units_sold'].isna().sum())}")


if __name__ == "__main__":
    main()
