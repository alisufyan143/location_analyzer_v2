import sqlite3
import os

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"

def verify_transport():
    if not os.path.exists(DB_PATH):
        print(f"Error: DB not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    test_pcs = ["M11AF", "SW1A1AA", "EH11BB"]
    
    print(f"{'Postcode':<10} | {'Nearest Transport Node':<30} | {'Type':<6} | {'Lat':<8} | {'Long'}")
    print("-" * 80)
    
    for pc in test_pcs:
        # Get coordinates for the postcode first
        cursor.execute("SELECT latitude, longitude FROM postcode_index WHERE postcode_clean = ?", (pc,))
        geo = cursor.fetchone()
        
        if geo:
            lat, lon = geo['latitude'], geo['longitude']
            
            # Simple Euclidean distance squared for verification (fastest)
            # Find closest transport node
            query = """
                SELECT 
                    common_name, 
                    stop_type, 
                    latitude, 
                    longitude,
                    ((latitude - ?) * (latitude - ?) + (longitude - ?) * (longitude - ?)) as dist_sq
                FROM transport_nodes
                ORDER BY dist_sq ASC
                LIMIT 1
            """
            cursor.execute(query, (lat, lat, lon, lon))
            node = cursor.fetchone()
            
            if node:
                name = node['common_name'][:30]
                print(f"{pc:<10} | {name:<30} | {node['stop_type']:<6} | {node['latitude']:>8.4f} | {node['longitude']:>8.4f}")
            else:
                print(f"{pc:<10} | No transport nodes found.")
        else:
            print(f"{pc:<10} | Postcode coordinates NOT FOUND.")
    
    conn.close()

if __name__ == "__main__":
    verify_transport()
