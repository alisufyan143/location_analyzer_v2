import sqlite3
import os

DB_PATH = r"d:\Location-Analyzer-Prediction-\data\uk_data\uk_master.db"

def verify_step2():
    if not os.path.exists(DB_PATH):
        print(f"Error: DB not found at {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Join the postcode_index with census_data and imd_data
    # Postcode -> OA (Census)
    # Postcode -> LSOA (IMD)
    test_pcs = ["M11AF", "SW1A1AA", "B11AA", "EH11BB"]
    
    print(f"{'Postcode':<10} | {'Pop':<6} | {'%White':<8} | {'%Muslim':<8} | {'Unemp%':<8} | {'IMD'} ")
    print("-" * 75)
    
    for pc in test_pcs:
        try:
            query = """
                SELECT 
                    p.postcode_clean,
                    c.population,
                    c.white_count,
                    c.total_eth,
                    c.muslim_count,
                    c.total_rel,
                    c.unemployed_count,
                    c.total_eco,
                    i.income_score
                FROM postcode_index p
                LEFT JOIN census_data c ON p.oa21 = c.oa_code
                LEFT JOIN imd_data i ON p.lsoa21 = i.lsoa_code
                WHERE p.postcode_clean = ?
            """
            cursor.execute(query, (pc,))
            row = cursor.fetchone()
            
            if row and row['population'] is not None:
                p = row['population']
                w_pct = (row['white_count'] / row['total_eth'] * 100) if row['total_eth'] else 0
                m_pct = (row['muslim_count'] / row['total_rel'] * 100) if row['total_rel'] else 0
                u_pct = (row['unemployed_count'] / row['total_eco'] * 100) if row['total_eco'] else 0
                imd = row['income_score'] if row['income_score'] else 'N/A'
                
                print(f"{pc:<10} | {p:<6} | {w_pct:>6.1f}% | {m_pct:>7.1f}% | {u_pct:>7.1f}% | {imd}")
            else:
                extra = " (No demographic data or not in England/Wales)"
                print(f"{pc:<10} | NOT FOUND{extra}")
        except Exception as e:
            print(f"{pc:<10} | ERROR: {e}")
    
    conn.close()

if __name__ == "__main__":
    verify_step2()
