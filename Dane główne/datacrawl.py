import requests
import pandas as pd
import time
import os

def fetch_gus_data():
    # Konfiguracja
    input_file = 'zmienne.txt'
    output_xlsx = 'wynik_gus.xlsx'
    output_json = 'wynik_gus.json'
    api_key = '819e2f83-a621-465d-04de-08deac9a4231'
    
    if not os.path.exists(input_file):
        print(f"Błąd: Nie znaleziono pliku {input_file}. Utwórz go i umieść w nim ID zmiennych (każda w nowej linii).")
        return

    # Wczytanie ID zmiennych z zachowaniem kolejności
    with open(input_file, 'r', encoding='utf-8') as f:
        var_ids = [line.strip() for line in f if line.strip()]
    
    if not var_ids:
        print("Błąd: Plik zmienne.txt jest pusty.")
        return

    headers = {'X-ClientId': api_key}
    years = [str(y) for y in range(2014, 2025)]
    year_params = "&".join([f"year={y}" for y in years])
    
    # Słownik do agregacji danych: (kod_gminy, rok) -> {zmienna_id: wartosc}
    aggregated_data = {}
    
    print(f"Rozpoczynam pobieranie danych dla {len(var_ids)} zmiennych z lat 2014-2024...")
    
    for var_id in var_ids:
        print(f"Pobieranie zmiennej ID: {var_id}...")
        page = 0
        
        while True:
            # unit-level=6 pobiera poziom gmin
            url = f"https://bdl.stat.gov.pl/api/v1/data/by-variable/{var_id}?unit-level=6&page-size=100&page={page}&{year_params}"
            
            try:
                response = requests.get(url, headers=headers, timeout=30)
                if response.status_code == 429:
                    print("Przekroczono limit zapytań (429). Odczekanie 5 sekund...")
                    time.sleep(5)
                    continue
                elif response.status_code != 200:
                    print(f"Błąd API dla zmiennej {var_id} (Status {response.status_code}). Pomijam stronę.")
                    break
                    
                data = response.json()
                results = data.get('results', [])
                
                if not results:
                    break
                    
                for unit in results:
                    unit_id = unit.get('id')
                    for v in unit.get('values', []):
                        year = v.get('year')
                        val = v.get('val')
                        
                        key = (unit_id, year)
                        if key not in aggregated_data:
                            aggregated_data[key] = {
                                'id_gminy': unit_id,
                                'rok': year
                            }
                        # Zapisujemy wartość pod kluczem ID zmiennej
                        aggregated_data[key][var_id] = val
                        
                # Sprawdzenie paginacji
                if 'next' not in data.get('links', {}):
                    break
                    
                page += 1
                time.sleep(0.3) # Bezpieczny odstęp czasowy dla konta z kluczem API
                
            except Exception as e:
                print(f"Wystąpił błąd podczas pobierania zmiennej {var_id}: {e}")
                time.sleep(2)
                break

    if not aggregated_data:
        print("Nie pobrano żadnych danych. Pliki wyjściowe nie zostały utworzone.")
        return

    # Tworzenie DataFrame
    df = pd.DataFrame(list(aggregated_data.values()))
    
    # Definiowanie dokładnej kolejności kolumn (id_gminy, rok + zmienne w kolejności z pliku)
    columns_order = ['id_gminy', 'rok'] + var_ids
    
    # Upewnienie się, że wszystkie kolumny istnieją w df (nawet jeśli dla jakiejś zmiennej nie było danych)
    for col in columns_order:
        if col not in df.columns:
            df[col] = None
            
    df = df[columns_order]
    
    # Sortowanie dla czytelności (najpierw kod gminy, potem chronologicznie lata)
    df = df.sort_values(by=['id_gminy', 'rok']).reset_index(drop=True)
    
    # Zapis do XLS (Excel .xlsx)
    df.to_excel(output_xlsx, index=False)
    print(f"Zapisano dane do pliku: {output_xlsx}")
    
    # Zapis do JSON
    df.to_json(output_json, orient='records', indent=4, force_ascii=False)
    print(f"Zapisano dane do pliku: {output_json}")
    
    print("Proces zakończony pomyślnie!")

if __name__ == '__main__':
    fetch_gus_data()