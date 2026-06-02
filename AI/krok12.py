import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from sklearn.ensemble import IsolationForest

# ==========================================
# KROK 1: WCZYTANIE I PODZIAŁ DANYCH
# ==========================================
print("--- KROK 1: Wczytywanie danych panelowych ---")

# Zakładamy, że plik z Power Query zapisałeś pod tą nazwą i ma zakładkę 'CZYSTE'
file_path = 'GUS_CZYSTE.xlsx'
df = pd.read_excel(file_path, sheet_name='CZYSTE')

# Wymuszenie poprawnego typu tekstowego z wiodącymi zerami dla ID gminy
df['id_gminy'] = df['id_gminy'].astype(str).str.zfill(12)

# 1.1 Definiujemy cechy do Isolation Forest (Struktura wydatków majątkowych)
features_if = [
    'Realne_Majatkowe_na_Mieszkanca', 'Realne_Dzial_600_na_Mieszkanca', 
    'Realne_Dzial_700_na_Mieszkanca', 'Realne_Dzial_750_na_Mieszkanca', 
    'Realne_Dzial_754_na_Mieszkanca', 'Realne_Dzial_801_na_Mieszkanca', 
    'Realne_Dzial_851_na_Mieszkanca', 'Realne_Dzial_852_na_Mieszkanca', 
    'Realne_Dzial_853_na_Mieszkanca', 'Realne_Dzial_900_na_Mieszkanca', 
    'Realne_Dzial_921_na_Mieszkanca', 'Realne_Dzial_926_na_Mieszkanca'
]

# 1.2 Definiujemy cechy do sieci LSTM (Stabilność fiskalna i kontekst)
features_lstm = [
    'Samodzielnosc_Finansowa', 'Uzaleznienie_od_Subwencji', 
    'Obciazenie_Obsluga_Dlugu', 'Realne_Dochody_na_Mieszkanca', 
    'Presja_Klesk_Zywiolowych', 
    '1645341', '60567', '60566', '60565', '79214', '79133', '79130', '79127', '362'
]
# Zmienne objaśniane (nasz wskaźnik kryzysowy / stresu społecznego)
targets_lstm = ['10094', '10095']

print(f"Pomyślnie wczytano {df['id_gminy'].nunique()} gmin w horyzoncie {df['rok'].nunique()} lat.")


# ==========================================
# KROK 2: MODELOWANIE ISOLATION FOREST
# ==========================================
print("\n--- KROK 2: Detekcja anomalii inwestycyjnych (Isolation Forest) ---")

# Pobieramy macierz cech inwestycyjnych i uzupełniamy ewentualne techniczne NaN zerami
X_if = df[features_if].fillna(0)

# Skalowanie danych (Isolation Forest radzi sobie bez niego, ale ułatwi to interpretację odchyleń)
scaler_if = MinMaxScaler()
X_if_scaled = scaler_if.fit_transform(X_if)

# Inicjalizacja i trenowanie modelu Isolation Forest
# contamination=0.05 oznacza, że zakładamy iż około 5% obserwacji w skali kraju to anomalie budżetowe
model_if = IsolationForest(n_estimators=200, contamination=0.05, random_state=42)
model_if.fit(X_if_scaled)

# Predykcja: 1 = norma, -1 = anomalia
df['is_anomaly'] = model_if.predict(X_if_scaled)
# Obliczenie tzw. anomaly score (im wyższy, tym bliżej anomalii)
df['anomaly_score'] = model_if.score_samples(X_if_scaled)

# Wyciągamy anomalie do osobnego podglądu
anomalie = df[df['is_anomaly'] == -1]

print(f"Detekcja zakończona. Wykryto {len(anomalie)} anomalii czasowo-przestrzennych (wierszy).")

# Zapisujemy wyniki detekcji do nowego pliku, żebyś mógł je przeanalizować w Excelu
df.to_excel('WYNIK_12.xlsx', index=False)
print("Wyniki detekcji zapisano do pliku: WYNIK_12.xlsx")