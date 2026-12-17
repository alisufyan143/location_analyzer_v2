import pandas as pd
import os

def create_template():
    # 1. Load the master dataset to get unique postcodes
    master_path = os.path.join('data', 'processed', 'v3_master_combined.csv')
    df_master = pd.read_csv(master_path)
    unique_postcodes = sorted(df_master['postcode'].unique())
    print(f"Loaded {len(unique_postcodes)} unique postcodes.")

    # 2. Define the new V4 columns
    columns = [
        'postcode',
        'rateable_value',
        'distance_to_nearest_station_mi',
        'distance_to_mcdonalds_kfc_mi',
        'distance_to_mosque_mi',
        'distance_to_university_mi',
        'workplace_to_resident_ratio',
        'ethnic_diversity_index'
    ]

    # 3. Create the template dataframe
    df_template = pd.DataFrame(columns=columns)
    df_template['postcode'] = unique_postcodes
    
    # 4. Fill with placeholder NaN (except postcode)
    for col in columns[1:]:
        df_template[col] = None

    # 5. Define the output path
    output_dir = os.path.join('data', 'processed', 'PHASE 3')
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    output_file = os.path.join(output_dir, 'v4_features_template.csv')
    
    # 6. Save the template
    df_template.to_csv(output_file, index=False)
    print(f"Template CSV created at: {output_file}")

if __name__ == "__main__":
    create_template()
