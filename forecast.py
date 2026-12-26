import pandas as pd
import numpy as np
import os

def load_data():
    # Read datasets and parse prices
    cal = pd.read_csv('data/calendar.csv')
    sku = pd.read_csv('data/sku_master.csv')
    wd = pd.read_csv('data/weekly_demand.csv')
    return cal, sku, wd

def get_baseline(sku_id, origin_week, wd):
    # R2 Baseline: Mean of non-festive weeks among weeks [W-12, W-1]
    sub = wd[(wd['sku_id'] == sku_id) & (wd['week_no'] >= origin_week - 12) & (wd['week_no'] < origin_week)]
    sub_non_festive = sub[sub['is_festive_week'] == 0]
    # Must have at least 4 such weeks to qualify
    if len(sub_non_festive) >= 4:
        return sub_non_festive['weekly_units'].mean()
    return None

def get_multipliers(origin_week, wd, sku_master):
    # R3 Festive ratio: weekly_units / baseline
    # R4 Category Multiplier: Mean of ratios over qualifying SKUs in the category up to origin_week
    records = []
    for idx, row in sku_master.iterrows():
        s_id = row['sku_id']
        s_cat = row['category']
        # Find festive weeks up to origin_week
        s_wd = wd[(wd['sku_id'] == s_id) & (wd['week_no'] <= origin_week) & (wd['is_festive_week'] == 1)].copy()
        for i, f_row in s_wd.iterrows():
            w_no = f_row['week_no']
            f_label = f_row['festival_label']
            # Calculate baseline at that specific festive week W
            base = get_baseline(s_id, w_no, wd)
            if base is not None and base > 0:
                ratio = f_row['weekly_units'] / base
                records.append({'category': s_cat, 'festival_label': f_label, 'ratio': ratio})
    
    if not records:
        return pd.DataFrame(columns=['category', 'festival_label', 'multiplier'])
    
    r_df = pd.DataFrame(records)
    mult_df = r_df.groupby(['category', 'festival_label'])['ratio'].mean().reset_index()
    mult_df.rename(columns={'ratio': 'multiplier'}, inplace=True)
    return mult_df

def make_forecast(origin, cal, sku_master, wd):
    # Baseline is determined at week origin + 1 (the next week context)
    multipliers = get_multipliers(origin, wd, sku_master)
    
    forecast_records = []
    for idx, row in sku_master.iterrows():
        s_id = row['sku_id']
        s_cat = row['category']
        
        # Baseline context is looking at W-12 to W-1 from W = origin + 1
        base = get_baseline(s_id, origin + 1, wd)
        if base is None:
            # Cold-start SKU
            continue
        
        # Extract raw price representation from weekly_demand
        price_val = wd[wd['sku_id'] == s_id]['price_inr'].iloc[0]
        price_num = int(price_val.replace('₹', ''))
        
        # Forecast horizon of 4 weeks: origin + 1 to origin + 4
        for step in range(1, 5):
            w_no = origin + step
            cal_w = cal[cal['week_no'] == w_no].iloc[0]
            w_start = cal_w['week_start']
            f_label = cal_w['festival_label'] if pd.notna(cal_w['festival_label']) and cal_w['festival_label'] != '' else None
            
            m = 1.0
            if f_label:
                sub_m = multipliers[(multipliers['category'] == s_cat) & (multipliers['festival_label'] == f_label)]
                if not sub_m.empty:
                    m = sub_m['multiplier'].iloc[0]
            
            f_units = base * m
            val_inr = f_units * price_num
            
            forecast_records.append({
                'sku_id': s_id,
                'week_no': w_no,
                'week_start': w_start,
                'festival_label': f_label,
                'baseline_units': base,
                'multiplier': m,
                'forecast_units': f_units,
                'price_inr': price_val,
                'value_inr': f'₹{round(val_inr, 2)}'
            })
            
    return pd.DataFrame(forecast_records)

if __name__ == '__main__':
    cal, sku, wd = load_data()
    forecast_df = make_forecast(144, cal, sku, wd)
    os.makedirs('outputs', exist_ok=True)
    forecast_df.to_csv('outputs/forecast_next4w.csv', index=False)
    print("Forecast table successfully generated and saved to outputs/forecast_next4w.csv.")
