import requests
import pandas as pd
import time

def enrich_gus_file():
    input_file = 'wynik_gus.xlsx'
    output_file = 'wynik_gus_z_nazwami.xlsx'
    api_key = '819e2f83-a621-465d-04de-08deac9a4231'
    headers = {'X-ClientId': api_key}
    
    print("Wczytywanie danych z pliku Excel...")
    df = pd.read_excel(input_file)
    
    # Zabezpieczenie przed gubieniem wiodących zer przez Excela
    df['id_gminy'] = df['id_gminy'].astype(str).str.split('.').str[0].str.zfill(12)
    
    # 1. Statyczny słownik województw (kod wyciągamy bezpośrednio z pozycji 3 i 4 kodu BDL)
    wojewodztwa_map = {
        '02': 'Dolnośląskie', '04': 'Kujawsko-pomorskie', '06': 'Lubelskie',
        '08': 'Lubuskie', '10': 'Łódzkie', '12': 'Małopolskie',
        '14': 'Mazowieckie', '16': 'Opolskie', '18': 'Podkarpackie',
        '20': 'Podlaskie', '22': 'Pomorskie', '24': 'Śląskie',
        '26': 'Świętokrzyskie', '28': 'Warmińsko-mazurskie',
        '30': 'Wielkopolskie', '32': 'Zachodniopomorskie'
    }
    
    # 2. Pobieranie słownika Powiatów (poziom 5) z API
    print("Pobieranie słownika powiatów z API GUS...")
    powiaty_dict = {}
    page = 0
    while True:
        url = f"https://bdl.stat.gov.pl/api/v1/units?level=5&page-size=100&page={page}"
        res = requests.get(url, headers=headers).json()
        results = res.get('results', [])
        if not results:
            break
        for r in results:
            powiaty_dict[r['id']] = r['name']
        if 'next' not in res.get('links', {}):
            break
        page += 1
        time.sleep(0.2)

    # 3. Pobieranie słownika Gmin (poziom 6) z API
    print("Pobieranie słownika gmin z API GUS...")
    gminy_dict = {}
    page = 0
    while True:
        url = f"https://bdl.stat.gov.pl/api/v1/units?level=6&page-size=100&page={page}"
        res = requests.get(url, headers=headers).json()
        results = res.get('results', [])
        if not results:
            break
        for r in results:
            gminy_dict[r['id']] = {
                'nazwa_gminy': r['name'],
                'parent_id': r.get('parentId')
            }
        if 'next' not in res.get('links', {}):
            break
        page += 1
        time.sleep(0.2)

    # 4. Mapowanie danych do głównego DataFrame
    print("Mapowanie nazw i podziału administracyjnego...")
    
    def get_geo_info(id_gminy):
        # Województwo
        kod_woj = id_gminy[2:4]
        woj = wojewodztwa_map.get(kod_woj, "Nieznane")
        
        # Gmina i Powiat
        gmina_info = gminy_dict.get(id_gminy)
        if gmina_info:
            nazwa_gminy = gmina_info['nazwa_gminy']
            parent_id = gmina_info['parent_id']
            nazwa_powiatu = powiaty_dict.get(parent_id, "Miasto na prawach powiatu / Inne")
        else:
            nazwa_gminy = "Nieznana"
            nazwa_powiatu = "Nieznany"
            
        return pd.Series([woj, nazwa_powiatu, nazwa_gminy])

    # Dodanie nowych kolumn na początku tabeli
    df[['wojewodztwo', 'powiat', 'nazwa_gminy']] = df['id_gminy'].apply(get_geo_info)
    
    # Przebudowa kolejności kolumn, żeby ID i nazwy były na początku
    cols = ['id_gminy', 'wojewodztwo', 'powiat', 'nazwa_gminy', 'rok'] + [c for c in df.columns if c not in ['id_gminy', 'wojewodztwo', 'powiat', 'nazwa_gminy', 'rok']]
    df = df[cols]
    
    # Zapis do nowego pliku Excel
    df.to_excel(output_file, index=False)
    print(f"Sukces! Gotowy plik zapisano jako: {output_file}")

if __name__ == '__main__':
    enrich_gus_file()