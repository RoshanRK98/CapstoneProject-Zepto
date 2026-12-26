import pandas as pd
import numpy as np
import os
from forecast import get_baseline, get_multipliers, make_forecast, load_data

def ape(actual, forecast):
    """Absolute percentage error, in percent."""
    if actual == 0:
        return 0.0
    return abs(actual - forecast) / actual * 100

def run_backtest():
    cal, sku, wd = load_data()
    origins = [94, 113, 134]
    backtest_records = []
    
    for origin in origins:
        # Generate the forecast from this historical point
        fc_df = make_forecast(origin, cal, sku, wd)
        
        for idx, row in fc_df.iterrows():
            sku_id = row['sku_id']
            w_no = row['week_no']
            
            # Match actual units sold
            act_row = wd[(wd['sku_id'] == sku_id) & (wd['week_no'] == w_no)]
            if act_row.empty:
                continue
                
            act_units = act_row['weekly_units'].iloc[0]
            fc_units = row['forecast_units']
            base_units = row['baseline_units']
            
            model_ape = ape(act_units, fc_units)
            baseline_ape = ape(act_units, base_units)
            
            # Append the evaluation details
            backtest_records.append({
                'origin': origin,
                'sku_id': sku_id,
                'week_no': w_no,
                'actual_units': act_units,
                'forecast_units': fc_units,
                'baseline_units': base_units,
                'model_ape': model_ape,
                'baseline_ape': baseline_ape,
                'relative_error': (act_units - fc_units) / fc_units if fc_units > 0 else 0.0
            })
            
    bt_df = pd.DataFrame(backtest_records)
    os.makedirs('outputs', exist_ok=True)
    bt_df.to_csv('outputs/backtest.csv', index=False)
    print(f"Backtest table successfully written with {len(bt_df)} rows.")
    return bt_df

if __name__ == '__main__':
    bt_df = run_backtest()
    
    # Calculate error aggregates (MAPE)
    print(f"Overall Model MAPE: {bt_df['model_ape'].mean():.2f}%")
    print(f"Overall Baseline MAPE: {bt_df['baseline_ape'].mean():.2f}%")
    
    # Calculate μ and s of relative errors for accuracy bands
    mu = bt_df['relative_error'].mean()
    std = bt_df['relative_error'].std()
    print(f"Mean Relative Error (mu): {mu:.4f}")
    print(f"Standard Deviation (s): {std:.4f}")
    
    # Apply accuracy bounds to original forecast_next4w.csv
    forecast_path = 'outputs/forecast_next4w.csv'
    if os.path.exists(forecast_path):
        f_df = pd.read_csv(forecast_path)
        # Calculate lower and upper units based on the formula
        f_df['lower_units'] = f_df['forecast_units'] * (1 + mu - 1.96 * std)
        # Ensure lower units do not go negative
        f_df['lower_units'] = f_df['lower_units'].apply(lambda x: max(0.0, x))
        f_df['upper_units'] = f_df['forecast_units'] * (1 + mu + 1.96 * std)
        
        f_df.to_csv(forecast_path, index=False)
        print("Successfully appended lower_units and upper_units to outputs/forecast_next4w.csv.")
