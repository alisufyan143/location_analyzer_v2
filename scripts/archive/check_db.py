import sqlite3
conn = sqlite3.connect('data/uk_data/uk_master.db')
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
print([r[0] for r in cur.fetchall()])
cur.execute("SELECT postcode_clean, oa21, lsoa21, latitude, longitude FROM postcode_index LIMIT 3")
for r in cur.fetchall():
    print(r)
conn.close()
