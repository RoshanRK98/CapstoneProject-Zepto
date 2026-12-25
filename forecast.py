import pandas as pd
import numpy as np
import os

def load_data():
    demand = pd.read_csv('data/weekly_demand.csv')
    calendar = pd.read_csv('data/calendar.csv')
    sku_master = pd.read_csv('data/sku_master.csv')
    return demand, calendar, sku_master

def get_baseline(demand, sku_id, origin_week):
    """R2: Mean weekly_units of non-festive weeks among weeks W-12 to W-1."""
    sub_df = demand[(demand['sku_id'] == sku_id) & 
                    (demand['week_no'] >= origin_week - 12) & 
                    (demand['week_no'] <= origin_week - 1)]
    non_festive = sub_df[sub_df['is_festive_week'] == 0]
    
    if len(non_festive) >= 4:
        return non_festive['weekly_units'].mean()
    else:
        return None

def get_festive_multipliers(demand, sku_master, origin_week):
    """R4: Mean R3 ratio over all qualifying SKUs of that category and festive weeks <= origin."""
    # 1. Qualify SKUs and calculate baseline for every festive week <= origin_week
    records = []
    for sku_id in demand['sku_id'].unique():
        sku_weeks = demand[(demand['sku_id'] == sku_id) & (demand['week_no'] <= origin_week)]
        for idx, row in sku_weeks[sku_weeks['is_festive_week'] == 1].iterrows():
            w = row['week_no']
            baseline = get_baseline(demand, sku_id, w)
            if baseline is not None and baseline > 0:
                r3 = row['weekly_units'] / baseline
                records.append({
                    'sku_id': sku_id,
                    'week_no': w,
                    'festival_label': row['festival_label'],
                    'r3': r3
                })
    
    if not records:
        return pd.DataFrame()
        
    df_r3 = pd.DataFrame(records)
    df_r3 = df_r3.merge(sku_master, on='sku_id', how='left')
    
    # Calculate mean R3 per (category, festival_label) pair
    multipliers = df_r3.groupby(['category', 'festival_label'])['r3'].mean().reset_index()
    multipliers.rename(columns={'r3': 'multiplier'}, inplace=True)
    return multipliers

def make_forecast(origin):
    demand, calendar, sku_master = load_data()
    
    # Determine qualifying SKUs at origin
    qualifying_skus = []
    cold_start_skus = []
    for sku_id in demand['sku_id'].unique():
        baseline = get_baseline(demand, sku_id, origin + 1)
        if baseline is not None:
            qualifying_skus.append((sku_id, baseline))
        else:
            cold_start_skus.append(sku_id)
            
    multipliers = get_festive_multipliers(demand, sku_master, origin)
    
    # Forecast next 4 weeks: origin + 1 to origin + 4
    forecast_weeks = calendar[(calendar['week_no'] >= origin + 1) & (calendar['week_no'] <= origin + 4)].copy()
    forecast_weeks = forecast_weeks.drop_duplicates(subset=['week_no'])
    
    results = []
    for sku_id, baseline in qualifying_skus:
        cat = sku_master[sku_master['sku_id'] == sku_id]['category'].values[0]
        price = demand[demand['sku_id'] == sku_id]['price_inr'].dropna().iloc[-1] # use latest price
        
        for idx, w_row in forecast_weeks.iterrows():
            w_no = w_row['week_no']
            w_start = w_row['week_start']
            label = w_row['festival_label']
            is_festive = w_row['is_festive_week']
            
            mult = 1.0
            if is_festive == 1 and pd.notna(label):
                match = multipliers[(multipliers['category'] == cat) & (multipliers['festival_label'] == label)]
                if not match.empty:
                    mult = match['multiplier'].values[0]
            
            forecast_units = baseline * mult
            value_inr = forecast_units * price
            
            results.append({
                'sku_id': sku_id,
                'week_no': w_no,
                'week_start': w_start,
                'festival_label': label if pd.notna(label) else '',
                'baseline_units': baseline,
                'multiplier': mult,
                'forecast_units': forecast_units,
                'price_inr': price,
                'value_inr': value_inr
            })
            
    return pd.DataFrame(results), cold_start_skus

if __name__ == '__main__':
    os.makedirs('outputs', exist_ok=True)
    fc_df, cold_skus = make_forecast(144)
    fc_df.to_csv('outputs/forecast_next4w.csv', index=False)
    print(f"Forecast generated. Row count: {len(fc_df)}")
    print("Cold-start SKUs left out:", cold_skus)
