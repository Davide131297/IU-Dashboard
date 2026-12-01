# Studien-Dashboard

Prototypisches Dashboard für das eigene Studium (B.Sc. Softwareentwicklung, IU). Es überwacht drei
persönliche Studienziele mit einer Ampel, die immer mit erklärendem Text erscheint:

- **Z1 Studiendauer:** prognostiziertes Abschlussdatum aus dem ECTS-Tempo der letzten 12 Monate
  (im ersten Studienjahr seit Studienbeginn), dazu Ist- und Soll-ECTS
- **Z2 Notendurchschnitt:** ECTS-gewichteter Durchschnitt und der in den offenen Modulen noch
  nötige Durchschnitt
- **Z3 Prüfungsversuche:** Module vor dem 2. oder 3. Versuch, endgültig nicht bestandene Module,
  Erstversuch-Quote

Entstanden im Kurs „Objektorientierte und funktionale Programmierung mit Python“
(DLBDSOOFPP01_D), Portfolio Phase 3. Umgesetzt nach dem Gesamt-UML-Klassendiagramm aus Phase 2.

## Funktionsumfang

- **Dashboard** nach der Skizze aus Phase 1: Kopfzeile, Zielkacheln A–C mit Kennzahl, Zielwert,
  Abweichung und Ampel (GRÜN, GELB, ROT, GRAU = nicht bewertbar), Diagramm D (ECTS Ist/Soll mit
  Prognose), Diagramm E (Einzelnoten, kumulierter Ø, Ziellinie), Semesterübersicht F und Tabelle G
  der aktuellen Module mit Versuchsnummer.
- **Stand-Datum** in der Seitenleiste für Was-wäre-wenn-Ansichten: Alle Kennzahlen berücksichtigen
  nur Ergebnisse bis zu diesem Tag.
- **Erfassung:** Modul belegen, Prüfungsversuch anmelden (mit oder ohne Ergebnis), Ergebnis
  nachtragen, Ziele ändern. Benotete Module zeigen nur ein Notenfeld (IU-Notenstufen), unbenotete
  nur „bestanden / nicht bestanden“. Regelverstöße erscheinen als Meldung, nie als Traceback.
- **Speicherung** in SQLite (`daten/studium.db`), Daten bleiben nach einem Neustart erhalten. Beim
  ersten Start wird ein Beispielstudium angelegt, aber nur, wenn die Datenbank leer ist.

## Architektur

Vier Pakete in Schichten; Abhängigkeiten zeigen nur nach innen:

```
ui  ──►  anwendung  ──►  domaene
              ▲
         persistenz   (realisiert StudiumRepository aus anwendung)
```

- `domaene`: Entity-Klassen (`Student`, `Studiengang`, `Semester`, `Modul`, `Pruefungsleistung`
  mit `Klausur`/`Portfolio`/`Hausarbeit`/`Praesentation`, `Belegung`, `Pruefungsversuch`),
  Studienziele mit Ampellogik, Fehlerklassen und die reinen Kennzahl-Funktionen in
  `kennzahlen.py`. Noten sind `Decimal`; die Domäne kennt weder Streamlit noch SQLite.
- `anwendung`: `DashboardService` (wertet jedes Ziel polymorph aus), `ErfassungService`,
  unveränderliche ViewModels, `StudiumRepository` (ABC) und `DemoDaten`.
- `persistenz`: `SqliteStudiumRepository` mit `sqlite3`, ohne ORM; `ON DELETE CASCADE` genau bei
  den Kompositionen, eine Transaktion je Speichervorgang.
- `ui`: `DashboardApp` als Composition Root, `DashboardSeite`, `ErfassungSeite`, `DiagrammFabrik`.

Alle Entwurfsentscheidungen mit verworfenen Alternativen und Begründung stehen im
[Entscheidungsprotokoll](docs/entscheidungen.md) (E01–E39). Die Docstrings verweisen darauf
(„Entscheidung E22“); am Ende des Protokolls steht eine Übersicht der Einträge, die
Elemente des Gesamt-UML begründen.

UML-Klassendiagramm (Ist-Stand des Codes):

![UML des implementierten Stands](docs/uml_implementiert.png)

Datenbankschema (SQLite; `ON DELETE CASCADE` bei den Kompositionen, `SET NULL` bei der
Aggregation Semester ◇ Modul):

![Datenbankschema](docs/db_schema.png)

## Installation

Voraussetzung: Python 3.14. Unter Windows am einfachsten über den „Python install manager“
(Microsoft Store oder `winget install 9NQ7512CXL7T`) und danach `py install 3.14`; alternativ
der Installer von python.org mit „Add python.exe to PATH“. Prüfen mit `py -3.14 --version`.

**Windows (Eingabeaufforderung oder PowerShell):**

```
git clone https://github.com/Davide131297/IU-Dashboard.git
cd IU-Dashboard
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Alle Befehle rufen das Python der virtuellen Umgebung direkt auf (`.venv\Scripts\python`). Ein
Aktivieren ist nicht nötig, und es läuft sicher Python 3.14, auch wenn weitere Versionen
installiert sind. In der PowerShell aktiviert `.venv\Scripts\activate.bat` die Umgebung nicht;
`python` wäre dann ein anderes, systemweites Python (gefunden beim Windows-Test).

Ohne Git: auf GitHub „Code → Download ZIP“, entpacken und im Ordner `IU-Dashboard-main` ab
`py -3.14 -m venv .venv` weitermachen.

**macOS / Linux:**

```
git clone https://github.com/Davide131297/IU-Dashboard.git
cd IU-Dashboard
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Start

```
.venv\Scripts\python app.py      # Windows
.venv/bin/python app.py          # macOS / Linux
```

Der Browser öffnet <http://localhost:8501>; beenden mit Strg+C. `app.py` startet dazu selbst den
Streamlit-Server (gleichwertig: `.venv\Scripts\python -m streamlit run app.py` aus dem
Projektordner). Die Einstellungen in `.streamlit/config.toml` gelten dabei automatisch: keine
Frage nach einer E-Mail-Adresse beim ersten Start, keine Nutzungsstatistik, Werkzeugleiste ohne
Entwickleroptionen. Zum Zurücksetzen auf das Beispielstudium die Datei `daten/studium.db` löschen.

**Fehlerbild:** `NameError` beim Start oder „No module named streamlit“ bedeutet, dass ein anderes
Python als 3.14 läuft. Dann die Befehle wie oben mit `.venv\Scripts\python` (Windows) bzw.
`.venv/bin/python` (macOS / Linux) statt nur `python` ausführen.

## Tests und Qualität

```
.venv\Scripts\python -m pytest              # 36 Tests: Ampel, Rechen-, Versuchsregeln, Architektur
.venv\Scripts\python -m ruff check .        # Linting inkl. Google-Docstrings
.venv\Scripts\python -m ruff format --check .
```

Unter macOS / Linux jeweils `.venv/bin/python` statt `.venv\Scripts\python`.

Die Tests prüfen die Regeln der Domäne ohne Datenbank und Oberfläche:

- `test_ampel.py` (14): Grenzwerte der Ampeln von Z1–Z3, einschließlich GRAU.
- `test_rechenregeln.py` (8): gewichteter Notendurchschnitt, ECTS, Stichtag, volle
  Kalendermonate, Tempo, Prognose, Soll-ECTS, benötigter Durchschnitt.
- `test_versuchsregeln.py` (9): Notenstufen, Bestehensgrenze 4,0, höchstens drei Versuche,
  Reihenfolge der Versuche, gültige Note.
- `test_architektur.py` (5): Abhängigkeiten zeigen nur nach innen (`ui` → `anwendung` →
  `domaene`), Domäne und Anwendung verwenden kein `date.today()`, der `DashboardService` kommt
  ohne `isinstance` aus.

## Projektstruktur

```
app.py                 Einstiegspunkt
ui/                    DashboardApp, DashboardSeite, ErfassungSeite, DiagrammFabrik
anwendung/             Services, ViewModels, Repository-Schnittstelle, Demodaten
domaene/               Entities, Studienziele, Verlaufstypen, Fehler, kennzahlen.py
persistenz/            SqliteStudiumRepository
tests/                 pytest-Tests (Ampel, Rechen-, Versuchsregeln, Architektur)
requirements.txt       exakt gepinnte Abhängigkeiten
README.md              diese Datei
pyproject.toml         Ruff- und pytest-Konfiguration
.streamlit/config.toml Streamlit-Einstellungen (E-Mail-Abfrage, Statistik, Werkzeugleiste)
docs/
  entscheidungen.md    Entscheidungsprotokoll E01–E39
  uml_implementiert.*  UML des implementierten Stands (PNG, SVG)
  db_schema.*          Datenbankschema (PNG, SVG)
.gitignore             hält .venv, daten/ und *.db aus dem Repository
daten/                 SQLite-Datei (wird zur Laufzeit angelegt, nicht versioniert)
```

## Technik

Python 3.14 · Streamlit 1.67.0 · Plotly 7.1.0 · SQLite über `sqlite3` · pytest 9.2.0 · Ruff 0.17.6
