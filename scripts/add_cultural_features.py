import pandas as pd
import shutil
import numpy as np

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
MUSLIM_PROXY_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\percent_muslim_data.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_cultural.csv'

def inject_cultural_features():
    print("=== INJECTING CULTURAL & RELIGIOUS FEATURES ===\n")
    
    # 1. Load Data
    print("Step 1: Loading Datasets...")
    master_df = pd.read_csv(MASTER_CSV, low_memory=False)
    proxy_df = pd.read_csv(MUSLIM_PROXY_CSV)

    # 2. Clean Proxy Data
    print("\nStep 2: Cleaning the Muslim Proxy Data...")
    def clean_pct(val):
        if pd.isna(val):
            return 0.0
        # Remove '%' and convert to a float fraction (e.g., "1.80%" -> 0.018)
        val_str = str(val).replace('%', '').strip()
        try:
            return float(val_str) / 100.0
        except ValueError:
            return 0.0
            
    proxy_df['percent_muslim_clean'] = proxy_df['percent_muslim'].apply(clean_pct)
    
    # Check sample
    print(proxy_df[['postcode', 'percent_muslim', 'percent_muslim_clean']].head())

    # 3. Create Backup
    print("\nStep 3: Creating Safety Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup saved to: {BACKUP_CSV}")

    # 4. Map Proxy to Master
    print("\nStep 4: Mapping 'percent_muslim' to Master Dataset...")
    proxy_map = dict(zip(proxy_df['postcode'], proxy_df['percent_muslim_clean']))
    
    # Initialize column with 0.0
    master_df['percent_muslim'] = 0.0
    
    master_df['percent_muslim'] = master_df['postcode'].map(proxy_map)
    # Fill any postcodes that weren't in the proxy list with 0.0 or a safe fallback
    master_df['percent_muslim'] = master_df['percent_muslim'].fillna(0.0)
    
    patched_rows = (master_df['percent_muslim'] > 0).sum()
    print(f"  Successfully patched {patched_rows} rows with Muslim demographic proxies.")

    # 5. Execute the Cultural Date Flags (Ramadan/Eid)
    print("\nStep 5: Generating Cultural Date Flags...")
    
    # Ensure Date is datetime
    master_df['Date_calc'] = pd.to_datetime(master_df['Date'], dayfirst=False, errors='coerce')
    
    ramadan_periods = [('2016-06-06', '2016-07-05'), ('2017-05-26', '2017-06-24'), ('2018-05-16', '2018-06-14'), ('2019-05-05', '2019-06-03'), ('2020-04-23', '2020-05-23'), ('2021-04-12', '2021-05-12'), ('2022-04-02', '2022-05-01'), ('2023-03-22', '2023-04-20'), ('2024-03-10', '2024-04-09'), ('2025-02-28', '2025-03-29'), ('2026-02-18', '2026-03-19')]
    eid_fitr_periods = [('2016-07-06', '2016-07-08'), ('2017-06-25', '2017-06-27'), ('2018-06-15', '2018-06-17'), ('2019-06-04', '2019-06-06'), ('2020-05-24', '2020-05-26'), ('2021-05-13', '2021-05-15'), ('2022-05-02', '2022-05-04'), ('2023-04-21', '2023-04-23'), ('2024-04-10', '2024-04-12'), ('2025-03-30', '2025-04-01'), ('2026-03-20', '2026-03-22')]
    eid_adha_periods = [('2016-09-11', '2016-09-15'), ('2017-08-31', '2017-09-04'), ('2018-08-21', '2018-08-25'), ('2019-08-11', '2019-08-15'), ('2020-07-30', '2020-08-03'), ('2021-07-19', '2021-07-23'), ('2022-07-09', '2022-07-13'), ('2023-06-28', '2023-07-02'), ('2024-06-16', '2024-06-20'), ('2025-06-06', '2025-06-10')]

    def is_in_periods(date_series, periods):
        mask = pd.Series(False, index=date_series.index)
        for start, end in periods:
            mask |= (date_series >= pd.to_datetime(start)) & (date_series <= pd.to_datetime(end))
        return mask.astype(int)

    master_df['is_ramadan'] = is_in_periods(master_df['Date_calc'], ramadan_periods)
    master_df['is_eid_al_fitr'] = is_in_periods(master_df['Date_calc'], eid_fitr_periods)
    master_df['is_eid_al_adha'] = is_in_periods(master_df['Date_calc'], eid_adha_periods)
    
    print(f"  Ramadan days flagged: {master_df['is_ramadan'].sum()}")
    print(f"  Eid al-Fitr days flagged: {master_df['is_eid_al_fitr'].sum()}")
    print(f"  Eid al-Adha days flagged: {master_df['is_eid_al_adha'].sum()}")
    
    # 6. Drop temporary calculations and Save
    master_df.drop(columns=['Date_calc'], inplace=True)
    
    print(f"\nFinalizing update to: {MASTER_CSV}")
    master_df.to_csv(MASTER_CSV, index=False)
    print("Cultural Feature Engineering Complete.")

if __name__ == "__main__":
    inject_cultural_features()
