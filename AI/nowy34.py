import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

# ==========================================
# KROK 3: WCZYTANIE I TRANSFORMCJA 3D (OKNA)
# ==========================================
print("--- KROK 3: Przygotowanie macierzy 3D pod wieloletni model LSTM ---")

file_path = 'GUS_CZYSTE.xlsx'
df = pd.read_excel(file_path, sheet_name='CZYSTE')
df['id_gminy'] = df['id_gminy'].astype(str).str.zfill(12)

features_lstm = [
    'Samodzielnosc_Finansowa', 'Uzaleznienie_od_Subwencji', 
    'Obciazenie_Obsluga_Dlugu', 'Realne_Dochody_na_Mieszkanca', 
    'Presja_Klesk_Zywiolowych', 
    '1645341', '60567', '60566', '60565', '79214', '79133', '79130', '79127', '362'
]
targets_lstm = ['Obciazenie_Obsluga_Dlugu', 'Realne_Majatkowe_na_Mieszkanca', 'Samodzielnosc_Finansowa']

# Skalowanie cech i targetów
scaler_X = MinMaxScaler()
scaler_y = MinMaxScaler()
df[features_lstm] = scaler_X.fit_transform(df[features_lstm].fillna(0))
df[targets_lstm] = scaler_y.fit_transform(df[targets_lstm].fillna(0))

df = df.sort_values(by=['id_gminy', 'rok'])
gminy_ids = df['id_gminy'].unique()

In_Lata = 8   # Okno wejściowe (np. 2014-2021)
Out_Lata = 3  # Horyzont prognozy (3 lata w przód)
Cechy = len(features_lstm)
Targety = len(targets_lstm)

X_train_list, y_train_list, X_inf_list = [], [], []
valid_gminy = []

for g_id in gminy_ids:
    gmina_data = df[df['id_gminy'] == g_id]
    if len(gmina_data) == 11:  # Tylko pełne szeregi czasowe
        valid_gminy.append(g_id)
        # Trening: wejście 2014-2021 -> wyjście 2022-2024
        X_train_list.append(gmina_data[features_lstm].iloc[:In_Lata].values)
        y_train_list.append(gmina_data[targets_lstm].iloc[In_Lata:].values)
        # Prognoza w przód: wejście 2017-2024 -> wyjście na lata 2025-2027
        X_inf_list.append(gmina_data[features_lstm].iloc[3:].values)

X_train = np.array(X_train_list)
y_train = np.array(y_train_list)
X_inf = np.array(X_inf_list)

X_tensor = torch.tensor(X_train, dtype=torch.float32)
y_tensor = torch.tensor(y_train, dtype=torch.float32)
X_inf_tensor = torch.tensor(X_inf, dtype=torch.float32)

# Podział na zbiór treningowy i walidacyjny
val_size = int(0.2 * len(valid_gminy))
train_size = len(valid_gminy) - val_size

train_dataset = TensorDataset(X_tensor[:train_size], y_tensor[:train_size])
val_dataset = TensorDataset(X_tensor[train_size:], y_tensor[train_size:])

train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
val_loader = DataLoader(val_dataset, batch_size=32, shuffle=False)

print(f"Dane treningowe gotowe. Kształt X: {X_tensor.shape}, Kształt y: {y_tensor.shape}")

# ==========================================
# KROK 4: BUDOWA I TRENOWANIE SIECI LSTM
# ==========================================
print("\n--- KROK 4: Budowa i trenowanie sieci LSTM ---")

class LSTMMultiStepPredictor(nn.Module):
    def __init__(self, input_dim, hidden_dim, output_dim, future_steps):
        super(LSTMMultiStepPredictor, self).__init__()
        self.lstm = nn.LSTM(input_dim, hidden_dim, batch_first=True, num_layers=2)
        self.dropout = nn.Dropout(0.2)
        self.fc = nn.Linear(hidden_dim, output_dim * future_steps)
        self.future_steps = future_steps
        self.output_dim = output_dim
        
    def forward(self, x):
        _, (h_n, _) = self.lstm(x)
        out = self.dropout(h_n[-1])
        out = self.fc(out)
        return out.view(-1, self.future_steps, self.output_dim)

model = LSTMMultiStepPredictor(Cechy, 64, Targety, Out_Lata)
criterion = nn.MSELoss()
optimizer = optim.Adam(model.parameters(), lr=0.001)

epochs = 50
print("Uruchamianie procesu uczenia sieci...")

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

print("\n[Sukces] Sieć LSTM została pomyślnie wytrenowana!")

# ==========================================
# KROK 5: GENEROWANIE PROGNOZ I Z-SCORE
# ==========================================
print("\n--- KROK 5: Generowanie prognoz 2025-2027 i kalkulacja Z-Score ---")

model.eval()
with torch.no_grad():
    preds_scaled = model(X_inf_tensor).numpy()

# Odwracanie skalowania dla całej trójwymiarowej kostki wynikowej
preds_2d = preds_scaled.reshape(-1, Targety)
preds_real_2d = scaler_y.inverse_transform(preds_2d)
preds_real = preds_real_2d.reshape(-1, Out_Lata, Targety)

# Tworzenie zbiorczego raportu wynikowego
raport_gminy = pd.DataFrame({'id_gminy': valid_gminy})

# Mapowanie lat prognozy: indeks 0=2025, 1=2026, 2=2027
lata_prognozy = [2025, 2026, 2027]
for idx_lata, rok in enumerate(lata_prognozy):
    raport_gminy[f'Dlug_{rok}'] = preds_real[:, idx_lata, 0]
    raport_gminy[f'Inwestycje_{rok}'] = preds_real[:, idx_lata, 1]
    raport_gminy[f'Samodzielnosc_{rok}'] = preds_real[:, idx_lata, 2]

# Kalkulacja relatywnego wskaźnika Z-Score odporności finansowej na rok 2027 (skala 0-100)
# Formuła: 40% Samodzielność + 30% Inwestycje + 30% (1 - Obciążenie długiem)
mm = MinMaxScaler()
s_norm = mm.fit_transform(raport_gminy[['Samodzielnosc_2027']].fillna(0))
i_norm = mm.fit_transform(raport_gminy[['Inwestycje_2027']].fillna(0))
d_norm = mm.fit_transform(raport_gminy[['Dlug_2027']].fillna(0))

raport_gminy['Z_Score_2027'] = (s_norm * 0.4 + i_norm * 0.3 + (1 - d_norm) * 0.3) * 100

# Dołączenie nazw jednostek samorządu terytorialnego
df_names = df[df['rok'] == 2024][['id_gminy', 'wojewodztwo', 'powiat', 'nazwa_gminy']].drop_duplicates()
raport_koncowy = pd.merge(df_names, raport_gminy, on='id_gminy')

# Sortowanie: od najwyższej odporności finansowej do najniższej
raport_koncowy = raport_koncowy.sort_values(by='Z_Score_2027', ascending=False)
raport_koncowy.to_excel('PROGNOZY.xlsx', index=False)

print("Sukces! Wyniki prognoz finansowych oraz Z-Score zapisano w pliku: PROGNOZY.xlsx")