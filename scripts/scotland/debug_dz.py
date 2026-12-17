import csv

def debug_dz():
    dz = "S01010260"
    path = "data/scottish_data/census_2022_clean.csv"
    print(f"Searching for {dz} in {path}...")
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            if r["Data_Zone"] == dz:
                print(f"ROW FOUND: {r}")
                return
    print("NOT FOUND")

if __name__ == "__main__":
    debug_dz()
