import sqlite3

db = r'd:\Location-Analyzer-Prediction-\data\location_analyzer.db'
c = sqlite3.connect(db)

# Check BT postcodes in main table
bt_postcodes = c.execute("SELECT COUNT(*) FROM postcodes WHERE postcode LIKE 'BT%'").fetchone()[0]
print(f"BT postcodes in 'postcodes' table: {bt_postcodes}")

# Check demographics table columns
cols = [d[1] for d in c.execute("PRAGMA table_info(postcode_area_demographics)").fetchall()]
print(f"Demographics columns: {cols}")

# Check existing BT demographics
bt_demo = c.execute("SELECT COUNT(*) FROM postcode_area_demographics WHERE postcode LIKE 'BT%'").fetchone()[0]
print(f"BT postcodes in 'demographics' table: {bt_demo}")

# Sample if any exist
if bt_demo > 0:
    sample = c.execute("SELECT * FROM postcode_area_demographics WHERE postcode LIKE 'BT%' LIMIT 2").fetchall()
    print(f"Sample: {sample}")

# Check total demographics
total_demo = c.execute("SELECT COUNT(*) FROM postcode_area_demographics").fetchone()[0]
print(f"Total demographics records: {total_demo}")

c.close()
