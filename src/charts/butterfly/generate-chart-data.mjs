// Generiert alle Chart-Datendateien automatisch aus der rohen Umfrage-CSV
// in src/data/. Läuft automatisch vor "npm run dev" und "npm run build"
// (siehe "predev" / "prebuild" in package.json).
//
// Erzeugt:
//   - src/charts/scatterchart/wehrpflicht-scatter-data.json
//   - src/charts/butterfly/butterfly-data.json
//
// Gemeinsamer Ablauf für alle Charts:
// 1. Feste CSV-Datei src/data/Umfrage_GenerationsfrageDefense.csv laden
// 2. Auf Gen-Z-Altersgruppen filtern: unter 18, 18-21, 22-25, 26-29 Jahre
// 3. Pro Chart die benötigten Spalten auswerten und als JSON schreiben

import { readFileSync, writeFileSync, existsSync } from "fs";
import { parse } from "csv-parse/sync";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const dataDir = path.join(__dirname, "..", "..", "data");
const chartsDir = path.join(__dirname, "..");

const AGE_GROUPS = ["unter 18 Jahre", "18-21 Jahre", "22-25 Jahre", "26-29 Jahre"];

const LIKERT_MAP = {
  "sehr gering": 1,
  "eher gering": 2,
  "Neutral/ unentschieden": 3,
  "eher hoch": 4,
  "sehr hoch": 5,
  "Stimme gar nicht zu": 1,
  "Stimme eher nicht zu": 2,
  "Neutral": 3,
  "Stimme eher zu ": 4,
  "Stimme voll zu": 5
};

const GENDER_MAP = {
  "Frau": "w",
  "Mann": "m",
  "Divers": "d",
  "keine Angabe": "k"
};

function findColumn(columns, prefix) {
  return columns.find((c) => c.startsWith(prefix));
}

function loadCsv(filePath) {
  const raw = readFileSync(filePath, "utf-8").replace(/^\uFEFF+/, "");
  return parse(raw, { delimiter: ";", columns: true, relax_column_count: true });
}

// ─── Feste CSV-Datei laden ───

const CSV_FILE = "Umfrage_GenerationsfrageDefense.csv";
const csvPath = path.join(dataDir, CSV_FILE);

if (!existsSync(csvPath)) {
  console.error(`✗ Datei "${CSV_FILE}" wurde nicht in ${dataDir} gefunden.`);
  process.exit(1);
}

const bestFile = CSV_FILE;
const allRecords = loadCsv(csvPath);
const columns = Object.keys(allRecords[0]);

const cGender = findColumn(columns, "Frage 1 -");
const cAge = findColumn(columns, "Frage 2 -");

if (!cGender || !cAge) {
  console.error("✗ Konnte Geschlechts- oder Altersspalte nicht in der CSV finden.");
  process.exit(1);
}

// Einmal zentral auf Gen-Z filtern, alle Charts arbeiten mit denselben Zeilen
const records = allRecords.filter((row) => AGE_GROUPS.includes(row[cAge]));

console.log(`→ Quelle: "${bestFile}" (${allRecords.length} Zeilen gesamt, ${records.length} nach Gen-Z-Filter)`);
// ==========================================================
// BUTTERFLY: Frage 6 (wirtschaftliche Zukunft) vs. Frage 9 (politische Wahrnehmung)
// Prozentuale Verteilung je Antwortstufe (1-5), aufgeschlüsselt nach Geschlecht
// ==========================================================

function generateButterflyData() {
  const c6 = findColumn(columns, "Frage 6 -");
  const c9 = findColumn(columns, "Frage 9 -");

  if (!c6 || !c9) {
    console.error("✗ Butterfly: Konnte Frage 6 / Frage 9 nicht finden. Übersprungen.");
    return;
  }

  const validRows = records.filter(
    (row) => LIKERT_MAP[row[c6]] !== undefined && LIKERT_MAP[row[c9]] !== undefined
  );

  function pctDist(rows, col) {
    const n = rows.length;
    const counts = { 5: 0, 4: 0, 3: 0, 2: 0, 1: 0 };
    rows.forEach((row) => {
      const score = LIKERT_MAP[row[col]];
      counts[score] += 1;
    });
    const dist = {};
    for (const s of [5, 4, 3, 2, 1]) {
      dist[s] = n > 0 ? Math.round((counts[s] / n) * 1000) / 10 : 0;
    }
    return dist;
  }

  const groups = {
    alle: validRows,
    Mann: validRows.filter((r) => r[cGender] === "Mann"),
    Frau: validRows.filter((r) => r[cGender] === "Frau"),
    Divers: validRows.filter((r) => r[cGender] === "Divers"),
    // Nur für die n-Anzeige im Footnote, kein Filter-Button in der UI
    keineAngabe: validRows.filter((r) => r[cGender] === "keine Angabe")
  };

  const result = {};
  for (const [name, rows] of Object.entries(groups)) {
    result[name] = {
      q6: pctDist(rows, c6),
      q9: pctDist(rows, c9),
      n: rows.length
    };
  }

  const outputPath = path.join(chartsDir, "butterfly", "butterfly-data.json");
  writeFileSync(outputPath, JSON.stringify(result, null, 2));
  console.log(`✓ Butterfly: n=${result.alle.n} → src/charts/butterfly/butterfly-data.json`);
}
