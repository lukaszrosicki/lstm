import pandas as pd

input_file = 'wynik_gus_z_nazwami.xlsx'  # Podaj swoją nazwę pliku
output_file = 'wynik_gus_kompletne.xlsx'

print("Wczytywanie danych...")
df = pd.read_excel(input_file)

# Filtrowanie: zostawiamy tylko te gminy, które mają dokładnie 11 unikalnych lat
df_kompletne = df.groupby('id_gminy').filter(lambda x: x['rok'].nunique() == 11)

# Zapis do nowego pliku
df_kompletne.to_excel(output_file, index=False)

gminy_przed = df['id_gminy'].nunique()
gminy_po = df_kompletne['id_gminy'].nunique()

print(f"Gotowe! Liczba gmin przed: {gminy_przed}, po filtrowaniu: {gminy_po}")
print(f"Usunięto {gminy_przed - gminy_po} niekompletnych jednostek.")