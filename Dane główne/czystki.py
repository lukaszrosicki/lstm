import pandas as pd

# Wczytaj swój plik po crawlach
df = pd.read_excel('wynik_gus_z_kompletny.xlsx')

# Upewniamy się, że ID gminy to tekst o długości 12 znaków
df['id_gminy'] = df['id_gminy'].astype(str).str.zfill(12)

# GUS koduje typy jednostek na 5. i 6. pozycji od końca (w strukturze kodu BDL)
# Najbezpieczniejsza metoda w BDL: 
# Gminy miejskie, wiejskie i CAŁE miejsko-wiejskie mają specyficzne układy.
# Wycinamy tylko te wiersze, które reprezentują pełne jednostki.

def wyklucz_obszary(id_jednostki):
    # W kodzie NTS/BDL:
    # końcówki '04' i '05' to odpowiednio "miasto w gminie" i "obszar wiejski w gminie"
    # Chcemy ich UNIKNĄĆ. Interesują nas tylko pełne gminy ('01', '02', '03')
    typ = id_jednostki[7:9]
    return typ not in ['04', '05']

# Filtrowanie
df_czysty = df[df['id_gminy'].apply(wyklucz_obszary)]

# Zapisz wynik
df_czysty.to_excel('wynik_gus_ostateczny.xlsx', index=False)

print(f"Liczba wierszy przed: {len(df)}")
print(f"Liczba wierszy po odrzuceniu duplikatów obszarowych: {len(df_czysty)}")
print(f"Liczba unikalnych gmin w bazie: {df_czysty['id_gminy'].nunique()}")