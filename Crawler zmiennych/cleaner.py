import pandas as pd

# --- KONFIGURACJA ---
PLIK_WEJSCIOWY = "zmienne.xlsx"  # Nazwa Twojego pliku Excel
PLIK_WYJSCIOWY = "wyczyszczony.xlsx"  # Nazwa nowego, czystego pliku

# Lista słów, które mają powodować usunięcie wiersza (wielkość liter NIE ma znaczenia)
SLOWA_DO_USUNIECIA = ["kobiety", "mężczyźni", "miasta na prawach", "0 - 9", "0-14 - kobiety", "0-14 - mężczyźni", "10 - 20 lat - kobiety", "10 - 20 lat - mężczyźni", "20 - 30 lat - kobiety", "20 - 30 lat - mężczyźni", "30 - 40 lat - kobiety", "30 - 40 lat - mężczyźni", "40 - 50 lat - kobiety", "40 - 50 lat - mężczyźni", "50 - 60 lat - kobiety", "50 - 60 lat - mężczyźni", "60+ lat - kobiety", "60+ lat - mężczyźni"]
# ---------------------

print("Ładowanie pliku Excel...")
# Wczytujemy plik. Konwertujemy kolumny na indeksy (0=A, 1=B, ..., 5=F)
df = pd.read_excel(PLIK_WEJSCIOWY)

# Przygotowanie wyrażenia regularnego (połączenie słów znakiem '|')
regex_pattern = "|".join(SLOWA_DO_USUNIECIA)

print("Filtrowanie danych w kolumnie F...")
# df.columns[5] to kolumna F (indeksowanie od 0)
# na_filter będzie True dla wierszy, które ZAWIERAJĄ którekolwiek słowo
na_filter = (
    df.iloc[:, 5]
    .astype(str)
    .str.contains(regex_pattern, case=False, na=False)
)

# Odwracamy filtr tyldą (~), aby ZOSTWIĆ wiersze, które NIE zawierają słów
df_czysty = df[~na_filter]

# Zapis do nowego pliku
print(f"Zapisywanie czystych danych do: {PLIK_WYJSCIOWY}...")
df_czysty.to_excel(PLIK_WYJSCIOWY, index=False)

ile_usunieto = len(df) - len(df_czysty)
print(f"Gotowe! Usunięto {ile_usunieto} wierszy.")