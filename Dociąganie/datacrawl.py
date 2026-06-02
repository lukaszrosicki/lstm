import requests
import pandas as pd
import time
import os

def fetch_gus_data():
    input_file = 'zmienne.txt'
    output_xlsx = 'wynik_gus.xlsx'
    output_json = 'wynik_gus.json'
    api_key = '819e2f83-a621-465d-04de-08deac9a4231'
    
    if not os.path.exists(input_file):
        print(f"Błąd: Nie znaleziono pliku {input_file}.")
        return

    with open(input_file, 'r', encoding='utf-8') as f:
        var_ids = [line.strip() for line in f if line.strip()]
    
    if not var_ids:
        print("Błąd: Plik zmienne.txt jest pusty.")
        return

    headers = {'X-ClientId': api_key}
    years = [str(y) for y in range(2014, 2025)]
    year_params = "&".join([f"year={y}" for y in years])
    
    aggregated_data = {}
    
    # Odpytujemy oba poziomy: 6 (gminy) oraz 5 (powiaty - dla miast na prawach powiatu)
    levels = [6, 5]
    
    print(f"Rozpoczynam pobieranie danych dla {len(var_ids)} zmiennych...")
    
    for var_id in var_ids:
        for level in levels:
            print(f"Pobieranie zmiennej ID: {var_id} (Poziom terytorialny: {level})...")
            page = 0
            
            while True:
                url = f"https://bdl.stat.gov.pl/api/v1/data/by-variable/{var_id}?unit-level={level}&page-size=100&page={page}&{year_params}"
                
                try:
                    response = requests.get(url, headers=headers, timeout=30)
                    if response.status_code == 429:
                        print("Limit zapytań. Pauza 5 sekund...")
                        time.sleep(5)
                        continue
                    elif response.status_code != 200:
                        break
                        
                    data = response.json()
                    results = data.get('results', [])
                    
                    if not results:
                        break
                        
                    for unit in results:
                        unit_id = unit.get('id')
                        
                        # Dla poziomu 5 interesują nas TYLKO miasta na prawach powiatu.
                        # Kod terytorialny miast na prawach powiatu jako powiatów ma specyficzną strukturę,
                        # ale najbezpieczniej sprawdzić, czy jednostka ma w ogóle wartości.
                        for v in unit.get('values', []):
                            year = v.get('year')
                            val = v.get('val')
                            
                            key = (unit_id, year)
                            if key not in aggregated_data:
                                aggregated_data[key] = {
                                    'id_gminy': unit_id,
                                    'rok': year
                                }
                            aggregated_data[key][var_id] = val
                            
                    if 'next' not in data.get('links', {}):
                        break
                        
                    page += 1
                    time.sleep(0.2)
                    
                except Exception as e:
                    print(f"Błąd przy zmiennej {var_id}: {e}")
                    break

    if not aggregated_data:
        print("Brak danych do zapisu.")
        return

    df = pd.DataFrame(list(aggregated_data.values()))
    columns_order = ['id_gminy', 'rok'] + var_ids
    
    for col in columns_order:
        if col not in df.columns:
            df[col] = None
            
    df = df[columns_order]
    df = df.sort_values(by=['id_gminy', 'rok']).reset_index(drop=True)
    
    df.to_excel(output_xlsx, index=False)
    df.to_json(output_json, orient='records', indent=4, force_ascii=False)
    print(f"Sukces! Zapisano {output_xlsx} oraz {output_json}")

if __name__ == '__main__':
    fetch_gus_data()