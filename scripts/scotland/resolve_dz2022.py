import requests
import sys

def get_dz2022(postcode):
    """
    Resolve a Scottish postcode to its 2022 Data Zone code using live SPARQL.
    """
    # Query statistics.gov.scot for the 2022 Data Zone code
    query = f'''
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?dz_code WHERE {{
      ?pc_uri rdfs:label "{postcode}" .
      ?pc_uri <http://publishmydata.com/def/ontology/foi/memberOf> ?dz_uri .
      ?dz_uri <http://publishmydata.com/def/ontology/foi/memberOf> <http://statistics.gov.scot/def/concept/folders/geography/data-zone-2022> .
      ?dz_uri <http://publishmydata.com/def/ontology/foi/code> ?dz_code .
    }}
    LIMIT 1
    '''
    
    url = 'https://statistics.gov.scot/sparql'
    params = {'query': query, 'format': 'json'}
    
    try:
        resp = requests.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            bindings = data.get('results', {}).get('bindings', [])
            if bindings:
                return bindings[0]['dz_code']['value']
    except Exception as e:
        print(f"Error querying SPARQL: {e}")
    return None

if __name__ == "__main__":
    pc = sys.argv[1] if len(sys.argv) > 1 else "G1 1XW"
    print(f"Resolving 2022 Data Zone for: {pc}")
    dz = get_dz2022(pc)
    if dz:
        print(f"SUCCESS: {pc} -> 2022 Data Zone: {dz}")
    else:
        print(f"FAILED to resolve 2022 Data Zone for {pc}")
