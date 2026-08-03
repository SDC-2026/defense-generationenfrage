import os
import pandas as pd

# 1. Pfade dynamisch bestimmen (Skript liegt in 'src', Daten in 'src/data')
script_dir = os.path.dirname(os.path.abspath(__file__))
data_dir = os.path.join(script_dir, "data")

raw_filename = "2026-07-04-Rohdaten von Umfrage Generationsfrage-Defense-Wehrpflicht-und-der-sozialer-Gesellschaftsvertrag (alle Teilnehmer).csv"
target_filename = "Umfrage_GenerationsfragDefense.csv"

input_path = os.path.join(data_dir, raw_filename)
output_path = os.path.join(data_dir, target_filename)

# 2. Originale LamaPoll-Rohdatei einlesen
df = pd.read_csv(input_path, sep=';', encoding='utf-8-sig')

# 3. Relevante Spalten definieren
col_abgeschlossen = "abgeschlossen"
col_student = "Frage 3 - C) Bist du aktuell als Student/in eingeschrieben?"
col_age = "Frage 2 - B) Bitte wählen Sie Ihre Altersgruppe aus"

# 4. Dreistufiger Filter:
#    a) Nur vollständig beendete Umfragen (abgeschlossen == 1)
#    b) Nur immatrikulierte Studierende (Frage 3 == 'Ja')
#    c) Nur Generation Z / unter 30-Jährige (Ausschluss von '30-35 Jahre' und 'Über 35 Jahre')
df_genz = df[
    (df[col_abgeschlossen] == 1) & 
    (df[col_student] == 'Ja') & 
    (~df[col_age].isin(['30-35 Jahre', 'Über 35 Jahre']))
].copy()

# 5. Überprüfung der Verteilung in der Konsole
print(f"Gesamte Aufrufe im Rohdatensatz : {len(df)}")
print(f"--> Finales Gen Z Studierenden-Sample : N = {len(df_genz)}")
print("\nAltersverteilung im finalen Sample (N = 218):")
print(df_genz[col_age].value_counts())

# 6. Sauberen Datensatz als CSV in 'src/data' speichern
df_genz.to_csv(output_path, sep=';', index=False, encoding='utf-8-sig')

print(f"\nFile successfully saved as '{target_filename}' in '{data_dir}' with N = {len(df_genz)} rows.")