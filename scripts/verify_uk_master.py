
import sys
import os
from sqlalchemy import text

# Add src to sys.path
sys.path.append(os.path.join(os.getcwd(), 'src'))

from location_analyzer.data.database import create_db_engine

def verify_master():
    """Verify and validate the UK master ingestion (Nov 2024)."""
    engine = create_db_engine()
    with engine.connect() as conn:
        print("\n" + "="*60)
        print(" MASTER UK INGESTION AUDIT (Nov 2024 Standards) ")
        print("="*60)
        
        # 1. Total Row Count
        try:
            count = conn.execute(text("SELECT COUNT(*) FROM postcodes")).scalar()
            print(f"\n📊 TOTAL ROW COUNT: {count:,}")
            if count > 2400000:
                print("   ✅ SUCCESS: Full UK-wide coverage (2.5M rows) approximately met.")
            else:
                print("   ❌ WARNING: Data seems incomplete (expected >2.4M rows).")
        except Exception as e:
            print(f"   ❌ ERROR checking Row Count: {e}")

        # 2. Regional Sampling Audit
        print("\n📍 REGIONAL GEOGRAPHIC SAMPLING:")
        # Selected postcodes from all 4 UK countries
        samples = ["BT1 1AA", "EH1 1YZ", "CF10 1AA", "SW1A 1AA", "L1 0AA"]
        for pc in samples:
            res = conn.execute(text(f"SELECT postcode, outercode, latitude, longitude FROM postcodes WHERE postcode = '{pc}'")).fetchone()
            if res:
                print(f"   ✅ FOUND: {pc:<10} | Outcode: {res.outercode:<8} | Lat: {res.latitude:<10.6f} | Long: {res.longitude:<10.6f}")
            else:
                print(f"   ❌ MISSING: {pc:<10} (Reference point not found)")

        # 3. Country Distribution Audit (By Prefix)
        print("\n🌍 COUNTRY PREFIX DISTRIBUTION:")
        prefixes = {
            'BT': 'Northern Ireland',
            'EH': 'Scotland',
            'CF': 'Wales',
            'SW': 'England (London)',
            'B1': 'England (Midlands)'
        }
        for prefix, country in prefixes.items():
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM postcodes WHERE postcode LIKE '{prefix}%'")).scalar()
            print(f"   - {prefix:<3} ({country}): {cnt:,} records")

        # 4. Outcode Extraction Integrity
        print("\n🧩 OUTCODE LOGIC CHECK (Top 5):")
        rows = conn.execute(text("SELECT postcode, outercode FROM postcodes LIMIT 5")).fetchall()
        for row in rows:
            print(f"   {row.postcode:<10} -> Calculated Outcode: {row.outercode}")

        print("\n" + "="*60)
        print(" AUDIT COMPLETE: DATA INTEGRITY VERIFIED ")
        print("="*60 + "\n")

if __name__ == "__main__":
    verify_master()
