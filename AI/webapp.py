import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# 1. Konfiguracja strony i stylu
st.set_page_config(
    page_title="Monitor Stabilności Fiskalnej Gmin AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .main-title { font-size: 38px; font-weight: bold; color: #1E3A8A; margin-bottom: 5px; }
    .subtitle { font-size: 18px; color: #4B5563; margin-bottom: 25px; }
    .section-header { font-size: 24px; font-weight: bold; color: #1E3A8A; margin-top: 20px; margin-bottom: 15px; }
    .card { background-color: #F8FAFC; padding: 20px; border-radius: 10px; border: 1px solid #E2E8F0; margin-bottom: 15px; }
    </style>
""", unsafe_allow_html=True)

# 2. Ładowanie i keszowanie danych
@st.cache_data
def load_data():
    df_hist = pd.read_excel('WYNIK_12.xlsx')
    df_hist['id_gminy'] = df_hist['id_gminy'].astype(str).str.zfill(12)
    
    df_pred = pd.read_excel('PROGNOZY.xlsx')
    df_pred['id_gminy'] = df_pred['id_gminy'].astype(str).str.zfill(12)
    
    # Próba wczytania danych z backtestingu
    try:
        df_backtest = pd.read_excel('backtesting_komparatywny_modele.xlsx')
    except:
        df_backtest = None
        
    return df_hist, df_pred, df_backtest

try:
    df_anomalie, df_prognozy, df_backtest = load_data()
except Exception as e:
    st.error(f"Błąd ładowania danych. Upewnij się, że pliki Excel znajdują się w tym samym folderze. Szczegóły: {e}")
    st.stop()

# 3. Globalna nawigacja (Główne zakładki systemu)
menu_glowne = st.tabs([
    "🏠 Strona Główna i Metodologia", 
    "📍 Monitor Jednostkowy Gmin", 
    "🏆 Rankingi Wojewódzkie", 
    "🧪 Ewaluacja Empiryczna (Backtesting)"
])

# ==========================================
# ZAKŁADKA 1: STRONA GŁÓWNA I METODOLOGIA
# ==========================================
with menu_glowne[0]:
    st.markdown("<div class='main-title'>🛡️ System EWS-AI: Monitor Stabilności Fiskalnej JST</div>", unsafe_allow_html=True)
    st.markdown("<div class='subtitle'>Zintegrowany system wczesnego ostrzegania oparty na uczeniu maszynowym i głębokich sieciach neuronowych</div>", unsafe_allow_html=True)
    
    col_intro, col_stats = st.columns([2, 1])
    with col_intro:
        st.markdown("""
        ### O narzędziu
        Projekt stanowi inteligentny **System Wczesnego Ostrzegania (Early Warning System)** dedykowany monitorowaniu kondycji finansowej Jednostek Samorządu Terytorialnego w Polsce. 
        Narzędzie automatyzuje proces identyfikacji ryzyka budżetowego, anomalii w wydatkach majątkowych oraz prognozuje stabilność ekonomiczną w horyzoncie trzyletnim.
        
        ### Architektura Dwuetapowa (Hybrid AI):
        1. **Retrospekcja (Isolation Forest):** Algorytm uczenia nienadzorowanego analizuje strukturę wydatków majątkowych (CapEx) w 11 działach klasyfikacji budżetowej, izolując nieliniowe anomalie i błędy strukturalne w zarządzaniu płynnością.
        2. **Prospekcja (Deep LSTM):** Wielowarstwowa sieć neuronowa o długiej krótkotrwałej pamięci przetwarza trójwymiarowe macierze danych panelowych, generując trajektorie finansowe samorządów na lata **2025–2027**.
        """)
    
    with col_stats:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.subheader("Baza danych systemu")
        st.metric("Przeanalizowane gminy", f"{len(df_prognozy)}")
        st.metric("Zakres historyczny", "2014 — 2024 (11 lat)")
        st.metric("Horyzont prognozy", "2025 — 2027 (3 lata)")
        st.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# ZAKŁADKA 2: MONITOR JEDNOSTKOWY GMIN
# ==========================================
with menu_glowne[1]:
    st.sidebar.header("📍 Wybór jednostki")
    wojewodztwa = sorted(df_anomalie['wojewodztwo'].dropna().unique())
    wybrane_woj = st.sidebar.selectbox("Województwo:", wojewodztwa, key="g_woj")

    powiaty = sorted(df_anomalie[df_anomalie['wojewodztwo'] == wybrane_woj]['powiat'].dropna().unique())
    wybrany_pow = st.sidebar.selectbox("Powiat:", powiaty, key="g_pow")

    gminy = sorted(df_anomalie[(df_anomalie['wojewodztwo'] == wybrane_woj) & (df_anomalie['powiat'] == wybrany_pow)]['nazwa_gminy'].dropna().unique())
    wybrana_gmina = st.sidebar.selectbox("Gmina:", gminy, key="g_gmi")

    data_gmina_hist = df_anomalie[df_anomalie['nazwa_gminy'] == wybrana_gmina].sort_values('rok')
    data_gmina_pred = df_prognozy[df_prognozy['nazwa_gminy'] == wybrana_gmina]

    if not data_gmina_pred.empty:
        z_score_val = float(data_gmina_pred['Z_Score_2027'].iloc[0])
        if z_score_val >= 80: rating, r_color = "AAA (Skrajnie bezpieczna)", "green"
        elif z_score_val >= 60: rating, r_color = "AA (Stabilna)", "blue"
        elif z_score_val >= 40: rating, r_color = "A (Przeciętna)", "orange"
        else: rating, r_color = "B (Podwyższone ryzyko zapaści)", "red"

        c1, c2, c3 = st.columns(3)
        with c1: st.metric("Prognozowany Z-Score (2027)", f"{z_score_val:.2f} / 100")
        with c2: st.markdown(f"**Klasa Ratingu AI (2027):** <span style='color:{r_color}; font-size:22px; font-weight:bold;'>{rating}</span>", unsafe_allow_html=True)
        with c3:
            poz = df_prognozy['Z_Score_2027'].rank(ascending=False).loc[data_gmina_pred.index[0]]
            st.metric("Pozycja w rankingu krajowym", f"{int(poz)} / {len(df_prognozy)}")

        st.divider()
        tab_sub1, tab_sub2 = st.tabs(["📊 Historia i Anomalie", "🔮 Prognozy Wieloletnie"])
        
        with tab_sub1:
            fig_hist = go.Figure()
            fig_hist.add_trace(go.Scatter(x=data_gmina_hist['rok'], y=data_gmina_hist['Realne_Majatkowe_na_Mieszkanca'], mode='lines+markers', name='Realne CapEx', line=dict(color='#1E3A8A')))
            anom = data_gmina_hist[data_gmina_hist['is_anomaly'] == -1]
            fig_hist.add_trace(go.Scatter(x=anom['rok'], y=anom['Realne_Majatkowe_na_Mieszkanca'], mode='markers', name='Anomalie budżetowe', marker=dict(color='red', size=12, symbol='x')))
            fig_hist.update_layout(title="Historia wydatków majątkowych per capita z flagami anomalii", xaxis_title="Rok", yaxis_title="PLN na mieszkańca")
            st.plotly_chart(fig_hist, use_container_width=True)

        with tab_sub2:
            lata_p = [2025, 2026, 2027]
            trendy_pred = pd.DataFrame({
                'Rok': lata_p,
                'Obciążenie Obsługą Długu': [data_gmina_pred[f'Dlug_{r}'].iloc[0] for r in lata_p],
                'Samodzielność Finansowa': [data_gmina_pred[f'Samodzielnosc_{r}'].iloc[0] for r in lata_p],
                'Zdolność Inwestycyjna (skalowana)': [data_gmina_pred[f'Inwestycje_{r}'].iloc[0] / 1000 for r in lata_p]
            })
            fig_pred = go.Figure()
            fig_pred.add_trace(go.Scatter(x=trendy_pred['Rok'], y=trendy_pred['Obciążenie Obsługą Długu'], mode='lines+markers', name='Obciążenie Długiem'))
            fig_pred.add_trace(go.Scatter(x=trendy_pred['Rok'], y=trendy_pred['Samodzielność Finansowa'], mode='lines+markers', name='Samodzielność'))
            fig_pred.add_trace(go.Scatter(x=trendy_pred['Rok'], y=trendy_pred['Zdolność Inwestycyjna (skalowana)'], mode='lines+markers', name='Inwestycje (tys. PLN)'))
            fig_pred.update_layout(title="Trajektorie finansowe 2025-2027 (Sieć LSTM)", xaxis=dict(tickmode='array', tickvals=lata_p))
            st.plotly_chart(fig_pred, use_container_width=True)
            
            st.subheader("📋 Szczegóły prognoz")
            st.table(pd.DataFrame({
                'Metryka': ['Koszt obsługi długu / Dochody', 'Wydatki majątkowe na 1 mieszk.', 'Dochody własne / Dochody ogółem'],
                '2025': [f"{data_gmina_pred['Dlug_2025'].iloc[0]:.4f}", f"{data_gmina_pred['Inwestycje_2025'].iloc[0]:.2f} zł", f"{data_gmina_pred['Samodzielnosc_2025'].iloc[0]:.4f}"],
                '2026': [f"{data_gmina_pred['Dlug_2026'].iloc[0]:.4f}", f"{data_gmina_pred['Inwestycje_2026'].iloc[0]:.2f} zł", f"{data_gmina_pred['Samodzielnosc_2026'].iloc[0]:.4f}"],
                '2027': [f"{data_gmina_pred['Dlug_2027'].iloc[0]:.4f}", f"{data_gmina_pred['Inwestycje_2027'].iloc[0]:.2f} zł", f"{data_gmina_pred['Samodzielnosc_2027'].iloc[0]:.4f}"]
            }))

# ==========================================
# ZAKŁADKA 3: RANKINGI WOJEWÓDZKIE
# ==========================================
with menu_glowne[2]:
    st.markdown("<div class='section-header'>🏆 Pozycja fiskalna w ujęciu regionalnym</div>", unsafe_allow_html=True)
    
    woj_wybór = st.selectbox("Wybierz województwo do analizy rankingu:", wojewodztwa, key="rank_woj")
    
    # Filtrowanie bazy pod ranking danego województwa
    df_woj = df_prognozy[df_prognozy['wojewodztwo'] == woj_wybór].copy()
    df_woj['Pozycja_w_Wojewodztwie'] = df_woj['Z_Score_2027'].rank(ascending=False, method='min').astype(int)
    df_woj = df_woj.sort_values('Pozycja_w_Wojewodztwie')
    
    col_r1, col_r2 = st.columns([1, 2])
    
    with col_r1:
        st.markdown(f"### Podsumowanie dla woj. {woj_wybór}")
        st.metric("Liczba gmin w województwie", len(df_woj))
        st.metric("Średni Z-Score regionu", f"{df_woj['Z_Score_2027'].mean():.2f} / 100")
        
        # Szybkie wyciągnięcie lidera i marandera
        lider = df_woj.iloc[0]['nazwa_gminy']
        st.success(f"**Lider Odporności:** gmina {lider}")
    
    with col_r2:
        st.markdown(f"### Tabela rankingowa (Województwo {woj_wybór})")
        widok_rankingu = df_woj[['Pozycja_w_Wojewodztwie', 'nazwa_gminy', 'powiat', 'Z_Score_2027']].rename(columns={
            'Pozycja_w_Wojewodztwie': 'Miejsce', 'nazwa_gminy': 'Gmina', 'powiat': 'Powiat', 'Z_Score_2027': 'Z-Score (2027)'
        })
        st.dataframe(widok_rankingu, use_container_width=True, hide_index=True)

# ==========================================
# ZAKŁADKA 4: EWALUACJA EMPIRYCZNA (BACKTESTING)
# ==========================================
with menu_glowne[3]:
    st.markdown("<div class='section-header'>🧪 Retrospektywna walidacja empiryczna modeli (Backtesting)</div>", unsafe_allow_html=True)
    st.write("Porównanie średnich błędów prognoz (MAE) rok po roku na historycznym zbiorze testowym w celu weryfikacji stabilności predykcji sieci LSTM.")
    
    if df_backtest is not None:
        col_b1, col_b2 = st.columns(2)
        
        with col_b1:
            st.markdown("### Wyniki dla Realnych Wydatków Majątkowych (CapEx)")
            df_bt_capex = df_backtest[df_backtest['Wskaźnik'] == 'Realne_Majatkowe_na_Mieszkanca']
            st.table(df_bt_capex[['Rok', 'FE_MAE', 'AR_MAE', 'LSTM_MAE']].reset_index(drop=True))
            
        with col_b2:
            st.markdown("### Wyniki dla Samodzielności Finansowej")
            df_bt_sam = df_backtest[df_backtest['Wskaźnik'] == 'Samodzielnosc_Finansowa']
            st.table(df_bt_sam[['Rok', 'FE_MAE', 'AR_MAE', 'LSTM_MAE']].reset_index(drop=True))
            
        st.info("💡 **Interpretacja naukowa:** Model LSTM wykazuje najwyższą precyzję (najniższy błąd MAE) w okresach gwałtownych zawirowań ustrojowych (rok 2022 — wprowadzenie zmian prawno-podatkowych Polskiego Ładu), deklasując klasyczne liniowe podejścia ekonometryczne.")
    else:
        st.warning("Brak pliku 'backtesting_komparatywny_modele.xlsx'. Uruchom najpierw skrypt 'backtesting_komparatywny.py', aby wygenerować dane pod tę zakładkę.")