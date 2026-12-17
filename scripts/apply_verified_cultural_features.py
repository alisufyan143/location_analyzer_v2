import pandas as pd
import shutil

MASTER_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined.csv'
MUSLIM_PROXY_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\percent_muslim_data.csv'
BACKUP_CSV = r'd:\Location-Analyzer-Prediction-\data\processed\v3_master_combined_pre_ramadan_fix.csv'

# Ground truth provided by user
DATE_DATA = """Year,Ramadan Start,Eid-ul-Fitr,Eid-ul-Adha
2010,Aug 11,Sept 10,Nov 16
2011,Aug 1,Aug 31,Nov 6
2012,July 20,Aug 19,Oct 26
2013,July 9,Aug 8,Oct 15
2014,June 29,July 28,Oct 4
2015,June 18,July 17,Sept 24
2016,June 6,July 6,Sept 12
2017,May 27,June 25,Sept 1
2018,May 17,June 15,Aug 21
2019,May 6,June 4,Aug 11
2020,April 24,May 24,July 31
2021,April 13,May 13,July 20
2022,April 2,May 2,July 9
2023,March 23,April 21,June 28
2024,March 11,April 10,June 16
2025,March 1,March 31,June 6"""

def clean_pct(val):
    if pd.isna(val):
        return 0.0
    val_str = str(val).replace('%', '').strip()
    try:
        return float(val_str) / 100.0
    except ValueError:
        return 0.0

def apply_cultural_features():
    print("=== INJECTING VERIFIED CULTURAL FEATURES ===\n")
    
    # 1. Parse manual dates
    import io
    dates_df = pd.read_csv(io.StringIO(DATE_DATA))
    
    ramadan_periods = []
    eid_fitr_periods = []
    eid_adha_periods = []
    
    for _, row in dates_df.iterrows():
        year = str(row['Year'])
        # Parse start dates
        r_start = pd.to_datetime(f"{row['Ramadan Start'].replace('Sept', 'Sep')} {year}")
        ef_start = pd.to_datetime(f"{row['Eid-ul-Fitr'].replace('Sept', 'Sep')} {year}")
        ea_start = pd.to_datetime(f"{row['Eid-ul-Adha'].replace('Sept', 'Sep')} {year}")
        
        # Ramadan ends the day before Eid-ul-Fitr
        r_end = ef_start - pd.Timedelta(days=1)
        
        # Eid-ul-Fitr is 3 days (start + 2 days)
        ef_end = ef_start + pd.Timedelta(days=2)
        
        # Eid-ul-Adha is 3 days (start + 2 days)
        ea_end = ea_start + pd.Timedelta(days=2)
        
        ramadan_periods.append((r_start, r_end))
        eid_fitr_periods.append((ef_start, ef_end))
        eid_adha_periods.append((ea_start, ea_end))

    # 2. Backup & Load Master
    print("Creating Backup...")
    shutil.copy2(MASTER_CSV, BACKUP_CSV)
    
    print("Loading Master Data...")
    df = pd.read_csv(MASTER_CSV, low_memory=False)
    
    # 3. Add percent_muslim proxy
    print("Injecting percent_muslim demographic proxy...")
    proxy_df = pd.read_csv(MUSLIM_PROXY_CSV)
    proxy_map = dict(zip(proxy_df['postcode'], proxy_df['percent_muslim'].apply(clean_pct)))
    
    df['percent_muslim'] = df['postcode'].map(proxy_map).fillna(0.0)
    print(f"  Rows patched with non-zero muslim percentage: {(df['percent_muslim'] > 0).sum()}")

    # 4. Add Date Flags
    print("Injecting correct Date Flags based on manual UK lunar schedule...")
    df['Date_calc'] = pd.to_datetime(df['Date'], dayfirst=False, errors='coerce')
    
    def is_in_periods(date_series, periods):
        mask = pd.Series(0, index=date_series.index)
        for start, end in periods:
            mask |= (date_series >= pd.to_datetime(start)) & (date_series <= pd.to_datetime(end))
        return mask.astype(int)

    df['is_ramadan'] = is_in_periods(df['Date_calc'], ramadan_periods)
    df['is_eid_al_fitr'] = is_in_periods(df['Date_calc'], eid_fitr_periods)
    df['is_eid_al_adha'] = is_in_periods(df['Date_calc'], eid_adha_periods)
    
    print(f"  Total is_ramadan days: {df['is_ramadan'].sum()}")
    print(f"  Total is_eid_al_fitr days: {df['is_eid_al_fitr'].sum()}")
    print(f"  Total is_eid_al_adha days: {df['is_eid_al_adha'].sum()}")
    
    df.drop(columns=['Date_calc'], inplace=True)
    
    # 5. Save
    print(f"\nSaving {len(df)} rows to {MASTER_CSV}")
    df.to_csv(MASTER_CSV, index=False)
    print("Successfully mapped verified cultural metrics into master dataset.")

if __name__ == "__main__":
    apply_cultural_features()
