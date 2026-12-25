import pandas as pd
import numpy as np
from forecast import make_forecast, load_data

def ape(actual, forecast):
    """Absolute percentage error, in percent."""
    if actual == 0:
        return 0.0 if forecast == 0 else 100.0
    return abs(actual - forecast) / actual * 100

def run_backtest():
    demand, calendar, sku_master = load_data()
    origins = [94, 113, 134]
    
    all_backtests = []
    for origin in origins:
        # Generate forecast
        fc, _ = make_forecast(origin)
        
        # Retrieve actuals for the 4 forecasted weeks
        actuals = demand[(demand['week_no'] >= origin + 1) & (demand['week_no'] <= origin + 4)].copy()
        
        # Merge actual units and price into forecast
        merged = fc.merge(
            actuals[['sku_id', 'week_no', 'weekly_units']], 
            on=['sku_id', 'week_no'], 
            how='inner',
            suffixes=('', '_actual')
        )
        
        # Calculate metrics
        merged['actual_units'] = merged['weekly_units']
        merged['no_uplift_units'] = merged['baseline_units']
        
        # Compute errors
        merged['model_ape'] = merged.apply(lambda r: ape(r['actual_units'], r['forecast_units']), axis=1)
        merged['baseline_ape'] = merged.apply(lambda r: ape(r['actual_units'], r['no_uplift_units']), axis=1)
        
        all_backtests.append(merged)
        
    df_backtest = pd.concat(all_backtests, ignore_index=True)
    
    # Ensure 360 rows
    print(f"Backtest rows generated: {len(df_backtest)}")
    df_backtest.to_csv('outputs/backtest.csv', index=False)
    
if __name__ == '__main__':
    run_backtest()
