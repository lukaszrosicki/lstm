import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
import torch
import torch.nn as nn
import torch.optim as optim
import matplotlib.pyplot as plt
from torch.utils.data import DataLoader, TensorDataset

# ==========================================
# KROK 3: WCZYTANIE I TRANSFORMCJA 3D
# ==========================================
print("--- KROK 3: Przygotowanie trójwymiarowych macierzy (3D) pod LSTM ---")

file_path = 'GUS_CZYSTE.xlsx'
df = pd.read_excel(file_path, sheet_name='CZYSTE')
df['id_gminy'] = df['id_gminy'].astype(str).str.zfill(12)

features_lstm = [
    'Samodzielnosc_Finansowa', 'Uzaleznienie_od_Subwencji', 
    'Obciazenie_Obsluga_Dlugu', 'Realne_Dochody_na_Mieszkanca', 
    'Presja_Klesk_Zywiolowych', 
    '1645341', '60567', '60566', '60565', '79214', '79133', '79130', '79127', '362'
]
targets_lstm = ['10094', '10095']

# Skalowanie
scaler_X = MinMaxScaler()
scaler_y = MinMaxScaler()
df[features_lstm] = scaler_X.fit_transform(df[features_lstm].fillna(0))
df[targets_lstm] = scaler_y.fit_transform(df[targets_lstm].fillna(0))

df = df.sort_values(by=['id_gminy', 'rok'])
gminy_ids = df['id_gminy'].unique()
Lata, Cechy, Targety = 11, len(features_lstm), len(targets_lstm)

X_lstm = np.zeros((len(gminy_ids), Lata, Cechy))
y_lstm = np.zeros((len(gminy_ids), Lata, Targety))

for i, g_id in enumerate(gminy_ids):
    gmina_data = df[df['id_gminy'] == g_id]
    X_lstm[i, :, :] = gmina_data[features_lstm].values
    y_lstm[i, :, :] = gmina_data[targets_lstm].values

# Konwersja na tensory PyTorch
X_tensor = torch.tensor(X_lstm, dtype=torch.float32)
y_tensor = torch.tensor(y_lstm, dtype=torch.float32)

# Podział na zbiór treningowy i walidacyjny (80% / 20%)
val_size = int(0.2 * len(gminy_ids))
train_size = len(gminy_ids) - val_size

train_dataset = TensorDataset(X_tensor[:train_size], y_tensor[:train_size])
val_dataset = TensorDataset(X_tensor[train_size:], y_tensor[train_size:])

train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
val_loader = DataLoader(val_dataset, batch_size=32, shuffle=False)

print(f"Dane gotowe. Kształt macierzy 3D: {X_tensor.shape}")

# ==========================================
# KROK 4: BUDOWA I TRENOWANIE SIECI LSTM (PyTorch)
# ==========================================
print("\n--- KROK 4: Budowa i trenowanie sieci LSTM ---")

class LSTMModel(nn.Module):
    def __init__(self, input_dim, hidden_dim, output_dim):
        super(LSTMModel, self).__init__()
        # Pierwsza warstwa LSTM
        self.lstm1 = nn.LSTM(input_dim, 64, batch_first=True)
        self.dropout = nn.Dropout(0.2)
        # Druga warstwa LSTM
        self.lstm2 = nn.LSTM(64, hidden_dim, batch_first=True)
        # Warstwa wyjściowa regresji liniowej
        self.fc = nn.Linear(hidden_dim, output_dim)
        
    def forward(self, x):
        out, _ = self.lstm1(x)
        out = self.dropout(out)
        out, _ = self.lstm2(out)
        out = self.dropout(out)
        out = self.fc(out)
        return out

model = LSTMModel(Cechy, 32, Targety)
criterion = nn.MSELoss()
optimizer = optim.Adam(model.parameters(), lr=0.001)

# Pętla uczenia
epochs = 50
print("\nUruchamianie procesu uczenia sieci...")

for epoch in range(epochs):
    model.train()
    train_loss = 0.0
    for batch_X, batch_y in train_loader:
        optimizer.zero_grad()
        predictions = model(batch_X)
        loss = criterion(predictions, batch_y)
        loss.backward()
        optimizer.step()
        train_loss += loss.item() * batch_X.size(0)
        
    # Walidacja
    model.eval()
    val_loss = 0.0
    with torch.no_grad():
        for batch_X, batch_y in val_loader:
            predictions = model(batch_X)
            loss = criterion(predictions, batch_y)
            val_loss += loss.item() * batch_X.size(0)
            
    train_loss /= train_size
    val_loss /= val_size
    
    if (epoch + 1) % 5 == 0 or epoch == 0:
        print(f"Epoka [{epoch+1}/{epochs}] | Loss Treningowy: {train_loss:.6f} | Loss Walidacyjny: {val_loss:.6f}")

print("\n[Sukces] Sieć LSTM w PyTorch została pomyślnie wytrenowana!")

# ... (tutaj kończy się Twoja dotychczasowa pętla z epokami)

# ==========================================
# KROK 5: GENEROWANIE PROGNOZ I RAPORTU
# ==========================================
print("\n--- KROK 5: Generowanie prognoz stabilności dla wszystkich gmin ---")

# Przełączamy model w tryb ewaluacji (wyłącza dropout)
model.eval()
with torch.no_grad():
    predictions_scaled = model(X_tensor).numpy()

# Wyciągamy prognozę na ostatni rok (2024) i odwracamy skalowanie do realnych liczb
preds_2024_scaled = predictions_scaled[:, -1, :]
preds_2024_real = scaler_y.inverse_transform(preds_2024_scaled)

# Tworzymy tabelę z wynikami
raport_gminy = pd.DataFrame({
    'id_gminy': gminy_ids,
    'Prognozowane_Eksmisje_Ogolem': preds_2024_real[:, 0],
    'Prognozowane_Eksmisje_Zaleglosci': preds_2024_real[:, 1]
})

# Pobieramy nazwy gmin z roku 2024, żeby raport był czytelny
df_2024_names = df[df['rok'] == 2024][['id_gminy', 'wojewodztwo', 'powiat', 'nazwa_gminy']].drop_duplicates()
raport_koncowy = pd.merge(df_2024_names, raport_gminy, on='id_gminy')

# Sortujemy od najbardziej zagrożonych gmin i zapisujemy
raport_koncowy = raport_koncowy.sort_values(by='Prognozowane_Eksmisje_Ogolem', ascending=False)
raport_koncowy.to_excel('prognozy_stabilnosci_lstm.xlsx', index=False)

print("Sukces! Gotowy plik z prognozami znajdziesz w folderze jako: prognozy_stabilnosci_lstm.xlsx")