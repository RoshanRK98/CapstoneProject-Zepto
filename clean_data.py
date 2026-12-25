import pandas as pd
import numpy as np

def clean_data():
    # Load original raw data
    df = pd.read_csv('data/raw_daily_sales.csv')
    print(f"Initial raw rows: {len(df)}, Distinct SKUs: {df['sku_id'].nunique()}")
    
    # Rule 1: drop exact duplicate rows
    df = df.drop_duplicates()
    print(f"After Rule 1 (drop duplicates): Rows: {len(df)}, Distinct SKUs: {df['sku_id'].nunique()}")
    
    # Rule 2: strip spaces from sku_id and make it uppercase
    df['sku_id'] = df['sku_id'].astype(str).str.strip().str.upper()
    print(f"After Rule 2 (standardize sku_id): Rows: {len(df)}, Distinct SKUs: {df['sku_id'].nunique()}")
    
    # Rule 3: turn selling_price text into a whole number column price_inr
    # Extracts digits ignoring symbols like ₹ or Rs.
    df['price_inr'] = df['selling_price'].astype(str).str.replace(r'[^0-9]', '', regex=True).astype(int)
    
    # Rule 4: units_sold above 1,000 is an entry error: set it blank
    # Ensure units_sold is numeric first
    df['units_sold'] = pd.to_numeric(df['units_sold'], errors='coerce')
    rule4_affected = len(df[df['units_sold'] > 1000])
    df.loc[df['units_sold'] > 1000, 'units_sold'] = np.nan
    
    blank_count = df['units_sold'].isna().sum()
    print(f"After Rule 4 (set >1000 to blank): Rows: {len(df)}, Distinct SKUs: {df['sku_id'].nunique()}")
    print(f"Values blanked by Rule 4: {rule4_affected}")
    print(f"Total blank units_sold: {blank_count}")
    
    # Save result
    out_df = df[['sale_date', 'sku_id', 'units_sold', 'price_inr']]
    out_df.to_csv('data/clean_daily_sales.csv', index=False)
    print("Saved data/clean_daily_sales.csv successfully.")

if __name__ == '__main__':
    clean_data()
