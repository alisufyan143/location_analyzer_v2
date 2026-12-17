import requests

def check_country(postcode):
    clean_pc = postcode.replace(" ", "").upper()
    resp = requests.get(f"https://api.postcodes.io/postcodes/{clean_pc}")
    
    if resp.status_code == 200:
        res = resp.json()["result"]
        country = res.get("country")
        dz = res.get("codes", {}).get("admin_district", "N/A")
        
        print(f"Postcode: {postcode}")
        print(f"Country:  {country}")
        if country == "Scotland":
            print("Status:   🏴󠁧󠁢󠁳󠁣󠁴󠁿 USES SCOTLAND PIPELINE")
        else:
            print("Status:   🇬🇧 USES UK/ENGLAND PIPELINE")
    else:
        print(f"Error: Postcode {postcode} not found.")

# Example usage
check_country("G1 1XW")   # Scottish
check_country("EH1 1RE")  # Scottish
check_country("M1 1AE")   # English
