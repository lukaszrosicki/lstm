import requests
import pandas as pd
import time
import os

# Konfiguracja
CLIENT_ID = '819e2f83-a621-465d-04de-08deac9a4231'
BASE_URL = 'https://bdl.stat.gov.pl/api/v1'
HEADERS = {'X-ClientId': CLIENT_ID}
INPUT_FILE = 'grupy.txt'
OUTPUT_FILE = 'drzewo_zmiennych_bdl.xlsx'
DELAY = 1

def get_data(endpoint, params=None):
    results = []
    page = 0
    while True:
        current_params = params.copy() if params else {}
        current_params.update({'page': page, 'page-size': 100})
        
        time.sleep(DELAY)
        try:
            response = requests.get(f"{BASE_URL}/{endpoint}", headers=HEADERS, params=current_params)
            if response.status_code != 200:
                # Jeśli to pojedynczy obiekt (nie lista), API zwróci go bezpośrednio
                if response.status_code == 200: return [response.json()]
                print(f"Błąd API ({response.status_code}) dla {endpoint}")
                break
            
            data = response.json()
            
            # Jeśli odpowiedź to pojedynczy obiekt (brak klucza 'results')
            if 'results' not in data:
                return [data]
                
            results.extend(data.get('results', []))
            
            if 'next' in data.get('links', {}) and data['links']['next']:
                page += 1
            else:
                break
        except Exception as e:
            print(f"Wyjątek: {e}")
            break
    return results

def extract_name(v):
    """Składa nazwę zmiennej z części n1, n2... lub zwraca 'name'."""
    if 'name' in v:
        return v['name']
    # Składanie nazwy z n1, n2, n3, n4, n5 (standard w BDL)
    parts = [v.get(f'n{i}') for i in range(1, 6) if v.get(f'n{i}')]
    return " - ".join(parts) if parts else "Brak nazwy"

def process_variables(v_list, g_id, g_name, p_id, p_name):
    data = []
    for v in v_list:
        data.append({
            'Grupa ID': g_id,
            'Grupa Nazwa': g_name,
            'Podgrupa ID': p_id,
            'Podgrupa Nazwa': p_name,
            'Zmienna ID': v.get('id', 'N/A'),
            'Zmienna Nazwa': extract_name(v)
        })
    return data

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Błąd: Nie znaleziono pliku {INPUT_FILE}")
        return

    with open(INPUT_FILE, 'r') as f:
        input_ids = [line.strip() for line in f if line.strip()]

    tree_data = []

    for item_id in input_ids:
        if item_id.upper().startswith('P'):
            print(f"Przetwarzanie podgrupy: {item_id}...")
            sub_res = get_data(f'subjects/{item_id}')
            p_name = sub_res[0].get('name', 'Podgrupa bezpośrednia') if sub_res else "Nieznana"
            
            variables = get_data('variables', {'subject-id': item_id})
            tree_data.extend(process_variables(variables, '-', 'Wprowadzone jako P', item_id, p_name))
            
        else:
            print(f"Przetwarzanie grupy: {item_id}...")
            subgroups = get_data('subjects', {'parent-id': item_id})
            
            if not subgroups:
                variables = get_data('variables', {'subject-id': item_id})
                if variables:
                    tree_data.extend(process_variables(variables, item_id, 'Główna', '-', '-'))
                continue

            for sub in subgroups:
                p_id = sub['id']
                p_name = sub.get('name', 'Brak nazwy')
                print(f"  Pobieranie zmiennych dla podgrupy: {p_id}")
                variables = get_data('variables', {'subject-id': p_id})
                tree_data.extend(process_variables(variables, item_id, 'Nadrzędna', p_id, p_name))

    if tree_data:
        df = pd.DataFrame(tree_data)
        df.to_excel(OUTPUT_FILE, index=False)
        print(f"\nSukces! Wynik w: {OUTPUT_FILE}")
    else:
        print("\nBrak danych.")

if __name__ == "__main__":
    main()