import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime

# Import DB and models
from location_analyzer.data.database import Base
from location_analyzer.data.models import BranchMaturity

DB_PATH = 'sqlite:///data/uk_data/uk_master.db'
CSV_PATH = 'data/processed/PHASE 3/v3_master_combined.csv'

print(f"Connecting to database at {DB_PATH}...")
engine = create_engine(DB_PATH)

# Drop existing table to ensure schema is strictly correctly rebuilt
BranchMaturity.__table__.drop(engine, checkfirst=True)

# Ensure the new BranchMaturity table is created physically in the database
Base.metadata.create_all(engine)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
session = SessionLocal()

print(f"Loading master dataset from {CSV_PATH}...")
df = pd.read_csv(CSV_PATH, low_memory=False)

# Clean dates and ensure Days_Since_Open exists
df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
df = df.dropna(subset=['Date', 'Branch Name', 'postcode', 'Days_Since_Open'])

# To find maturity, we need the MAXIMUM Date observed for each branch
# and its corresponding Days_Since_Open at that exact maximum date.
print("Calculating maximum maturity anchors for known branches...")

# Sort by Date descending so the first row per group is the latest
df_sorted = df.sort_values(by='Date', ascending=False)
latest_records = df_sorted.drop_duplicates(subset=['Branch Name', 'postcode'], keep='first')

records_added = 0
records_updated = 0

for _, row in latest_records.iterrows():
    b_name = str(row['Branch Name']).strip()
    p_code = str(row['postcode']).strip().upper()
    anchor_date = row['Date'].to_pydatetime()
    base_days = int(row['Days_Since_Open'])

    # Check if branch exists
    existing = session.query(BranchMaturity).filter_by(branch_name=b_name, postcode=p_code).first()

    if existing:
        # Update if the dataset has a newer date
        if anchor_date > existing.last_known_date:
            existing.last_known_date = anchor_date
            existing.base_days_since_open = base_days
            records_updated += 1
    else:
        new_maturity = BranchMaturity(
            branch_name=b_name,
            postcode=p_code,
            last_known_date=anchor_date,
            base_days_since_open=base_days
        )
        session.add(new_maturity)
        records_added += 1

print("Committing to uk_master.db...")
try:
    session.commit()
    print(f"✅ SUCCESSFULLY INGESTED MATAURITY:")
    print(f"   - Added: {records_added}")
    print(f"   - Updated: {records_updated}")
except Exception as e:
    session.rollback()
    print(f"🚨 FAILED TO COMMIT: {e}")
finally:
    session.close()
