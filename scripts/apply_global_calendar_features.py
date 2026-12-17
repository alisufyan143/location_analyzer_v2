import pandas as pd
import numpy as np
import os
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_global_features.csv'

def apply_global_calendar_features():
    print("=== PHASE 1: GLOBAL CALENDAR FEATURES ===")
    
    if not os.path.exists(MASTER_CSV):
        print(f"Error: {MASTER_CSV} not found.")
        return

    # 1. Backup
    print("Step 1: Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    print(f"  Backup created: {BACKUP_CSV}")

    # 2. Load
    print("Step 2: Loading Master Dataset...")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    df['Date'] = pd.to_datetime(df['Date'])
    initial_rows = len(df)

    # 3. Implement Updated Logic
    print("Step 3: Calculating Temporal Features...")
    
    # Day_of_Week
    df['Day_of_Week'] = df['Date'].dt.day_name()
    
    # is_weekend: Friday, Saturday, Sunday
    df['is_weekend'] = df['Day_of_Week'].isin(['Friday', 'Saturday', 'Sunday']).astype(int)
    
    # is_payday_window: Day >= 25
    df['is_payday_window'] = (df['Date'].dt.day >= 25).astype(int)
    
    # is_month_start: Day <= 3
    df['is_month_start'] = (df['Date'].dt.day <= 3).astype(int)
    
    # Holidays
    df['is_Christmas'] = ((df['Date'].dt.month == 12) & (df['Date'].dt.day == 25)).astype(int)
    df['is_Boxing_Day'] = ((df['Date'].dt.month == 12) & (df['Date'].dt.day == 26)).astype(int)
    df['is_NYE'] = ((df['Date'].dt.month == 12) & (df['Date'].dt.day == 31)).astype(int)
    df['is_NYD'] = ((df['Date'].dt.month == 1) & (df['Date'].dt.day == 1)).astype(int)
    
    # is_covid_lockdown (Nov 2020 & Jan-Apr 2021)
    lockdown_mask = (
        ((df['Date'].dt.year == 2020) & (df['Date'].dt.month == 11)) |
        ((df['Date'].dt.year == 2021) & (df['Date'].dt.month.isin([1, 2, 3, 4])))
    )
    df['is_covid_lockdown'] = lockdown_mask.astype(int)

    # 4. Save
    print("Step 4: Saving updated Master Dataset...")
    df.to_csv(MASTER_CSV, index=False)
    print(f"  Successfully updated {initial_rows} rows.")

    # 5. Critical Verification (Sample check)
    print("\n--- CRITICAL VERIFICATION (PHASE 1) ---")
    
    # Test a Friday (Oct 4, 2024 per user prompt example)
    test_date = pd.to_datetime('2024-10-04')
    sample = df[df['Date'] == test_date].iloc[0]
    print(f"Testing 2024-10-04 (Friday):")
    print(f"  Day_of_Week: {sample['Day_of_Week']} (Expected: Friday)")
    print(f"  is_weekend: {sample['is_weekend']} (Expected: 1)")
    
    # Test a 25th
    payday_date = pd.to_datetime('2024-10-25')
    sample_p = df[df['Date'] == payday_date].iloc[0]
    print(f"Testing 2024-10-25:")
    print(f"  is_payday_window: {sample_p['is_payday_window']} (Expected: 1)")
    
    # Test Christmas
    sample_c = df[df['Date'] == pd.to_datetime('2024-12-25')].iloc[0]
    print(f"Testing 2024-12-25:")
    print(f"  is_Christmas: {sample_c['is_Christmas']} (Expected: 1)")
    print(f"  is_Boxing_Day: {sample_c['is_Boxing_Day']} (Expected: 0)")
    
    # Test Boxing Day
    sample_b = df[df['Date'] == pd.to_datetime('2024-12-26')].iloc[0]
    print(f"Testing 2024-12-26:")
    print(f"  is_Boxing_Day: {sample_b['is_Boxing_Day']} (Expected: 1)")

if __name__ == "__main__":
    apply_global_calendar_features()
