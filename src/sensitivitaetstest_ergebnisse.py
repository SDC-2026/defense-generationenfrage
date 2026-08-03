import os
import pandas as pd

# ==============================================================================
# 1. PFADE DYNAMISCH FESTLEGEN (Skript in 'src/', Daten in 'src/data/')
# ==============================================================================
script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else '.'
data_dir = os.path.join(script_dir, "data")

uni_path = os.path.join(data_dir, "studierende_th_nuernberg.csv")
sample_path = os.path.join(data_dir, "Umfrage_GenerationsfragDefense.csv")

# Fallback-Prüfung für direkte Ausführung
if not os.path.exists(uni_path):
    uni_path = "studierende_th_nuernberg.csv"
if not os.path.exists(sample_path):
    sample_path = "Umfrage_GenerationsfragDefense.csv"

# ==============================================================================
# 2. DYNAMISCHE GEWICHTUNGSBERECHNUNG (INKL. JOURNALISMUS-ANPASSUNG)
# ==============================================================================

# Hochschuldaten laden (WS 2025/26)
df_uni = pd.read_csv(uni_path, sep=None, engine='python')
df_2025 = df_uni[df_uni['WS'] == 2025].copy()
total_uni = df_2025[df_2025['Bezeichnung'] == 'Studierende gesamt']['gesamt'].values[0]

faculties_2025 = df_2025[df_2025['Kategorie'] == 'Fakultät'].set_index('Bezeichnung')['gesamt'].to_dict()

# Zuordnung Uni-Fakultäten zu den Umfrage-Kategorien
mapping_uni = {
    'Wirtschaftswissenschaften (Betriebswirtschaft, International Business, Wirtschaftsinformatik)': 
        faculties_2025['Betriebswirtschaft'] + faculties_2025['OHM Professional School'],
    'Ingenieurwesen & Technik (Maschinenbau, Elektrotechnik, Mechatronik)': 
        faculties_2025['Elektrotechnik Feinwerktechnik Informationstechnik'] + faculties_2025['Maschinenbau und Versorgungstechnik'] + faculties_2025['Verfahrenstechnik'] + faculties_2025['Werkstofftechnik'],
    'Sozial- & Verhaltenswissenschaften (Soziale Arbeit, Erziehung und Bildung)': 
        faculties_2025['Sozialwissenschaften'] + faculties_2025['School of Health'],
    'Medien, Design & Kommunikation (Design, Media-Marketing)': 
        faculties_2025['Design'],
    'Angewandte Naturwissenschaften (Angewandte Chemie, Werkstofftechnik)': 
        faculties_2025['Angewandte Chemie'],
    'Architektur & Bauwesen (Architektur, Bauingenieurwesen)': 
        faculties_2025['Architektur'] + faculties_2025['Bauingenieurwesen'],
    'Informatik & IT-Sicherheit (Informatik, Wirtschaftsinformatik)': 
        faculties_2025['Informatik'],
    'Mathematik & Statistik': 
        faculties_2025['Angewandte Mathematik, Physik und Allgemeinwissenschaften']
}

# Stichprobe laden (N = 218)
df_sample = pd.read_csv(sample_path, sep=';', encoding='utf-8-sig')
col_major = 'Frage 5 - Welcher Studienrichtung lässt sich dein Studiengang am besten zuordnen?'

# SDC & Mathematik zusammenführen
df_sample['Fachbereich_clean'] = df_sample[col_major].replace({
    'Social Data Science and Communication': 'Mathematik & Statistik',
    'Mathematik & Statistik (Angewandte Mathematik und Physik)': 'Mathematik & Statistik'
})

# Journalismus-Person aus 'Sonstiges' zu Mathematik & Statistik ergänzen
sonstiges_idx = df_sample[df_sample['Fachbereich_clean'] == 'Sonstiges'].index
if len(sonstiges_idx) > 0:
    df_sample.loc[sonstiges_idx[0], 'Fachbereich_clean'] = 'Mathematik & Statistik'

# Fallzahlen & Prozentanteile ermitteln
sample_counts = df_sample['Fachbereich_clean'].value_counts()
valid_sample_n = len(df_sample[df_sample['Fachbereich_clean'] != 'Sonstiges'])

# Gewichte dynamisch berechnen
dynamic_weights = {}
for full_cat, uni_n in mapping_uni.items():
    uni_pct = (uni_n / total_uni) * 100
    samp_n = sample_counts.get(full_cat, 0)
    samp_pct = (samp_n / valid_sample_n) * 100
    weight = uni_pct / samp_pct if samp_pct > 0 else 1.0
    dynamic_weights[full_cat] = weight

# Gewichte der Haupttabelle zuweisen
df_sample['Gewicht'] = df_sample['Fachbereich_clean'].map(dynamic_weights).fillna(1.0)

# ==============================================================================
# 3. SENSITIVITÄTSANALYSE (ROBUSTHEITSPRÜFUNG)
# ==============================================================================

def analysiere_frage(df_data, spalten_name, titel):
    unw = df_data[spalten_name].value_counts(normalize=True) * 100
    w = (df_data.groupby(spalten_name)['Gewicht'].sum() / df_data['Gewicht'].sum()) * 100
    
    res = pd.DataFrame({'Ungewichtet (%)': unw, 'Gewichtet (%)': w})
    res['Veränderung (%-Punkte)'] = res['Gewichtet (%)'] - res['Ungewichtet (%)']
    
    print(f"\n=================================================================")
    print(f"  {titel}")
    print(f"=================================================================")
    print(res.round(2).to_string())
    print("-" * 65)

# A) Bereitschaft zum Wehrdienst (Frage 10)
col_wehr = [c for c in df_sample.columns if 'Frage 10' in c][0]
analysiere_frage(df_sample, col_wehr, "1. BEREITSCHAFT ZUM WEHRDIENST (FRAGE 10)")

# B) Wirtschaftliche Zukunftsperspektiven (Frage 6)
col_q6 = [c for c in df_sample.columns if 'Frage 6' in c][0]
analysiere_frage(df_sample, col_q6, "2. WIRTSCHAFTLICHE ZUKUNFTSPERSPEKTIVEN (FRAGE 6)")

# C) Vertrauen in staatliche Institutionen (Frage 14)
col_q14 = [c for c in df_sample.columns if 'Frage 14' in c][0]
analysiere_frage(df_sample, col_q14, "3. VERTRAUEN IN STAATLICHE INSTITUTIONEN (FRAGE 14)")