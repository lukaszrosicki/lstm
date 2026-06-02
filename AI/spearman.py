import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

print("--- KROK SPEARMAN: Generowanie macierzy korelacji ---")

# 1. Wczytanie danych
file_path = 'GUS_CZYSTE.xlsx'
df = pd.read_excel(file_path, sheet_name='CZYSTE')

# Nazwy naszych kolumn (zarówno tekstowe jak i cyfrowe ID z GUS)
kolumny_do_analizy = [
    'Samodzielnosc_Finansowa', 'Uzaleznienie_od_Subwencji', 
    'Obciazenie_Obsluga_Dlugu', 'Realne_Dochody_na_Mieszkanca', 
    'Presja_Klesk_Zywiolowych', '1645341', '60567', '60566'
]

# Konwersja wskazanych kolumn na typ numeryczny (jeśli były obiektami/tekstem)
df_num = df[kolumny_do_analizy].apply(pd.to_numeric, errors='coerce')

# Uzupełnienie ewentualnych pojedynczych braków zerami pod korelację
df_num = df_num.fillna(0)

# 2. Obliczanie macierzy korelacji Spearmana z wymuszeniem analizy tylko liczb
macierz_spearmana = df_num.corr(method='spearman', numeric_only=True)

# Sprawdzenie w terminalu czy macierz nie jest pusta
if macierz_spearmana.empty or macierz_spearmana.isna().all().all():
    print("Błąd: Macierz korelacji nadal jest pusta. Sprawdź czy nazwy kolumn w arkuszu są identyczne.")
else:
    print("Macierz obliczona pomyślnie. Rysowanie wykresu...")

# 3. Generowanie mapy ciepła
plt.figure(figsize=(10, 8))
sns.heatmap(
    macierz_spearmana, 
    annot=True,          # Wyświetla wartości liczbowe w kratkach
    cmap='coolwarm',     # Kolorystyka od niebieskiego (ujemna) do czerwonego (dodatnia)
    fmt=".2f",           # Zaokrąglenie do 2 miejsc po przecinku
    vmin=-1, vmax=1      # Sztywna skala korelacji
)

plt.title('Macierz Korelacji Rang Spearmana dla Wskaźników JST', fontsize=14, pad=15)
plt.tight_layout()

# Zapis do pliku graficznego
plt.savefig('heatmap_spearman.png', dpi=300)
print("Sukces! Wykres korelacji został zapisany jako plik: heatmap_spearman.png")