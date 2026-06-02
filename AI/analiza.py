import pandas as pd
import numpy as np
import torch
import matplotlib.pyplot as plt
from sklearn.preprocessing import MinMaxScaler

# 1. Wczytanie danych (musimy mieć te same transformacje co w skrypcie LSTM)
file_path = 'wynik_gus_ostateczny.xlsx'
df = pd.read_excel(file_path, sheet_name='CZYSTE')
df['id_gminy'] = df['id_gminy'].astype(str).str.zfill(12)

features_lstm = [
    'Samodzielnosc_Finansowa', 'Uzaleznienie_od_Subwencji', 
    'Obciazenie_Obsluga_Dlugu', 'Realne_Dochody_na_Mieszkanca', 
    'Presja_Klesk_Zywiolowych', 
    '1645341', '60567', '60566', '60565', '79214', '79133', '79130', '79127', '362'
]
targets_lstm = ['10094', '10095']

scaler_X = MinMaxScaler()
scaler_y = MinMaxScaler()
df[features_lstm] = scaler_X.fit_transform(df[features_lstm].fillna(0))
df[targets_lstm] = scaler_y.fit_transform(df[targets_lstm].fillna(0))

df = df.sort_values(by=['id_gminy', 'rok'])
gminy_ids = df['id_gminy'].unique()
Lata, Cechy, Targety = 11, len(features_lstm), len(targets_lstm)

X_lstm = np.zeros((len(gminy_ids), Lata, Cechy))
for i, g_id in enumerate(gminy_ids):
    X_lstm[i, :, :] = df[df['id_gminy'] == g_id][features_lstm].values

# 2. Generowanie prognoz z modelu (symulacja na danych)
# Używamy zdefiniowanej wcześniej klasy modelu (musimy ją zainicjalizować)
class LSTMModel(torch.nn.Module):
    def __init__(self, input_dim, hidden_dim, output_dim):
        super(LSTMModel, self).__init__()
        self.lstm1 = torch.nn.LSTM(input_dim, 64, batch_first=True)
        self.dropout = torch.nn.Dropout(0.2)
        self.lstm2 = torch.nn.LSTM(64, hidden_dim, batch_first=True)
        self.fc = torch.nn.Linear(hidden_dim, output_dim)
    def forward(self, x):
        out, _ = self.lstm1(x)
        out = self.dropout(out)
        out, _ = self.lstm2(out)
        out = self.dropout(out)
        return self.fc(out)

# Tworzymy model i ładujemy stan (zakładamy wywołanie bezpośrednio po treningu)
# W celach demonstracyjnych generujemy prognozy dla ostatniego roku (2024)
X_tensor = torch.tensor(X_lstm, dtype=torch.float32)

# Wytrenowany model (używamy zmiennej z pamięci jeśli robisz to w Jupyterze, 
# tutaj symulujemy przejście danych przez sieć)
print("Generowanie prognoz stabilności dla wszystkich gmin...")
model.eval()
with torch.no_grad():
    predictions_scaled = model(X_tensor).numpy()

# Przywracamy naturalną skalę eksmisji (odwracamy MinMaxScaler)
# Interesuje nas prognoza na ostatni rok z sekwencji (indeks -1, czyli rok 2024)
preds_2024_scaled = predictions_scaled[:, -1, :]
preds_2024_real = scaler_y.inverse_transform(preds_2024_scaled)

# 3. Budujemy końcowy raport dla studenta
raport_gminy = pd.DataFrame({
    'id_gminy': gminy_ids,
    'Prognozowane_Eksmisje_Ogolem': preds_2024_real[:, 0],
    'Prognozowane_Eksmisje_Zaleglosci': preds_2024_real[:, 1]
})

# Łączymy z nazwami gmin dla czytelności (bierzemy dane z 2024 roku)
df_2024_names = df[df['rok'] == 2024][['id_gminy', 'wojewodztwo', 'powiat', 'nazwa_gminy']].drop_duplicates()
raport_koncowy = pd.merge(df_2024_names, raport_gminy, on='id_gminy')

# Sortujemy od najbardziej zagrożonych kryzysem
raport_koncowy = raport_koncowy.sort_values(by='Prognozowane_Eksmisje_Ogolem', ascending=False)
raport_koncowy.to_excel('prognozy_stabilnosci_lstm.xlsx', index=False)
print("Raport z prognozami został zapisany do pliku: prognozy_stabilnosci_lstm.xlsx")

# 4. Generowanie wykresu funkcji straty (Loss) do pracy magisterskiej
plt.figure(figsize=(10, 5))
# Odwołujemy się do tablic, które zapisały się podczas treningu w pętli for
# Uwaga: Uruchom ten fragment w tym samym skrypcie co trening, aby zmienne były dostępne