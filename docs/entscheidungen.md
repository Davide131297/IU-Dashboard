# Entscheidungsprotokoll

Grundlage für das Abstract (Phase 3). Jeder Eintrag nennt Entscheidung, verworfene
Alternativen, Begründung und den Bezug zu Phase 1/2. Maßstab ist das Gesamt-UML aus Phase 2
(Abbildung 1). Einträge mit **UML** begründen einzelne Klassen, Methoden oder Attribute des
Gesamt-UML; eine Übersicht steht am Ende. Die Docstrings im Code verweisen mit
„Entscheidung Exx“ auf die Einträge.

## A. Übernommene Entscheidungen aus Phase 2 und dem Tutor-Feedback

### E01 · Belegung trennt Katalog und persönlichen Verlauf
- **Entscheidung:** `Studiengang`, `Semester`, `Modul` und `Pruefungsleistung` beschreiben nur den
  Studiengang. Versuche, Noten und Status hängen an der Klasse `Belegung`
  (Student ◆ 0..* Belegung, Belegung → genau 1 Modul, Belegung ◆ 0..3 Pruefungsversuch {ordered}).
- **Alternativen:** Versuche direkt an `Pruefungsleistung`.
- **Begründung:** Der Katalog bleibt frei von personenbezogenen Daten; die Multiplizitäten passen
  zum Ein-Benutzer-Konzept.
- **Bezug:** Phase 1, Abschnitt 3 (Katalog und persönlicher Studienverlauf). UML-konform.

### E02 · Belegen nur eigener Module, je Modul einmal
- **Entscheidung:** `Student.belegen(modul)` erzeugt die Belegung selbst und wirft
  `ValidierungsFehler`, wenn das Modul nicht zum eigenen Studiengang gehört oder schon belegt ist.
  Intern liegen die Belegungen in einem `dict` mit dem Modulkürzel als Schlüssel, nach außen nur
  als Tupel. `finde_belegung(modul)` sucht nur und legt nie an.
- **Alternativen:** Liste mit `append` ohne Prüfung; `belegen()`, das
  eine vorhandene Belegung zurückgibt.
- **Begründung:** Tutor-Feedback zu Phase 2; setzt die Einschränkung {kuerzel eindeutig} zur
  Laufzeit durch und trennt Anlegen von Suchen.
- **Bezug:** Phase 1, Abschnitt 3 (Belegung und Pruefungsversuch); Phase 2, t03. UML-konform.

### E03 · Ampelstatus mit GRAU, Ampel nie nur als Farbe
- **Entscheidung:** Enum `Ampelstatus` mit `GRUEN`, `GELB`, `ROT`, `GRAU`. GRAU heißt „nicht
  bewertbar“ (es fehlen Daten). Im UI erscheint die Ampel immer mit Text.
- **Alternativen:** `istErreicht(): Boolean`; fehlende Daten als ROT werten.
- **Begründung:** Fehlende Daten sind keine Zielverfehlung. Text neben der Farbe macht die Ampel
  auch ohne Farbwahrnehmung lesbar.
- **Bezug:** Phase 1, Abschnitt 1 (nicht berechenbare Kennzahlen). UML-konform.

### E04 · Noten als `Decimal`, nur IU-Notenstufen
- **Entscheidung:** Noten sind `decimal.Decimal`, zulässig sind 1,0; 1,3; 1,7; 2,0; 2,3; 2,7; 3,0;
  3,3; 3,7; 4,0; 5,0. Bestanden heißt Note ≤ `BESTEHENSGRENZE = Decimal("4.0")`. In SQLite werden
  Noten als `TEXT` gespeichert.
- **Alternativen:** `float`; Noten als ganze Zahlen (×10).
- **Begründung:** t07 zeigt `2.3 - 0.2 == 2.0999999999999996` mit `float`; Grenzvergleiche der
  Ampel wären falsch. `Decimal` rechnet exakt und bleibt lesbar.
- **Bezug:** Phase 2, t07 und Abschnitt 2 (Änderung 1). UML-konform.

### E05 · Regeln für Versuche und Ergebnisse
- **Entscheidung:**
  - Benoteter Versuch: nur die Note wird übergeben, `bestanden` folgt daraus
    (`Pruefungsversuch.benotet()`); unbenoteter Versuch: nur `bestanden`, keine Note
    (`Pruefungsversuch.unbenotet()`). Widersprüchliche Angaben verhindert `__post_init__`.
  - Ohne Ergebnis sind `note` und `bestanden` beide `None` (`ist_offen()`); ein offener Versuch
    bleibt von einem nicht bestandenen (`bestanden is False`) unterscheidbar.
  - `Belegung.versuch_eintragen()` wählt die Fabrikmethode nach `pruefungsleistung.benotet`. Ein
    neuer Versuch setzt voraus, dass das Modul nicht bestanden ist und der vorige Versuch ein
    Ergebnis hat; der Prüfungstermin darf nicht vor dem vorigen liegen; ein 4. Versuch wirft
    `VersuchslimitErreicht` (`MAX_VERSUCHE = 3`).
  - `ergebnis_nachtragen()` ergänzt immer den letzten Versuch und nur, wenn dieser offen ist; wegen
    `frozen=True` über eine neue Instanz.
  - Der Modulstatus wird nie gespeichert, sondern aus den Versuchen abgeleitet.
- **Alternativen:** Note und `bestanden` frei kombinierbar; Versuchsnummer als Parameter von
  `ergebnis_nachtragen()`; gespeicherter Status.
- **Begründung:** Tutor-Feedback zu Phase 2. Weil ein neuer Versuch ein Ergebnis des vorigen
  voraussetzt, gibt es höchstens einen offenen Versuch; eine Versuchsnummer ist überflüssig.
- **Bezug:** Phase 1, Abschnitt 3 (Belegung und Pruefungsversuch); Phase 2, t05 und Abschnitt 2
  (Änderungen 2 und 4). UML-konform.

### E06 · ECTS zählen zum Prüfungstermin
- **Entscheidung:** Die ECTS eines Moduls zählen zum `pruefungsdatum` des bestandenen Versuchs
  (Portfolio: Abgabedatum), aber erst, wenn das Ergebnis eingetragen ist. `bestanden_am()` liefert
  dieses Datum.
- **Alternativen:** Zusätzliches Ergebnisdatum speichern; Datum der Eintragung verwenden.
- **Begründung:** Der Prüfungstermin ist fachlich maßgeblich und ohnehin erfasst; ein weiteres
  Datumsfeld brächte keinen Nutzen für Z1.
- **Bezug:** Phase 1, Abschnitt 3 (abgeleitete Werte). UML-konform.

### E07 · Demodaten nur bei leerer Datenbank
- **Entscheidung:** `ErfassungService.demo_daten_anlegen_falls_leer() -> bool` legt das
  Beispielstudium nur an, wenn `repository.ist_leer()` wahr ist, und meldet, ob es angelegt hat.
  `DashboardApp` ruft die Methode vor dem ersten Dashboard-Aufruf auf, ohne Rückfrage im UI.
- **Alternativen:** Schaltfläche „Demodaten laden“; Rückfrage beim Start; Demodaten bei jedem
  Start neu anlegen.
- **Begründung:** Tutor-Feedback zu Phase 2. Die Tutorin oder der Tutor sieht nach der Installation
  sofort Daten; vorhandene Studiendaten werden nie überschrieben.
- **Bezug:** Phase 2, Abschnitt 3 (DemoDaten). UML-konform.

### E08 · Repository-Schnittstelle in `anwendung`
- **Entscheidung:** `StudiumRepository` ist eine abstrakte Klasse (ABC) in `anwendung` mit
  `laden()`, `speichern()`, `ist_leer()`; `SqliteStudiumRepository` in `persistenz` realisiert sie.
  Der Student wird mit Katalog als Ganzes geladen und gespeichert.
- **Alternativen:** `typing.Protocol`; Schnittstelle im Paket `persistenz`; Einzelabfragen je
  Anwendungsfall.
- **Begründung:** Dependency Inversion: Domäne und Anwendung sind ohne `sqlite3` testbar. Nur die
  ABC erzwingt, dass eine Unterklasse alle Methoden umsetzt (t06). Bei einem Benutzer und rund
  40 Modulen ist Laden als Ganzes einfacher als Einzelabfragen.
- **Bezug:** Phase 2, t06 und Abschnitt 3. UML-konform.

## B. Entscheidungen aus Phase 3

### E09 · Python 3.14.10 und exakt gepinnte Versionen
- **Entscheidung:** Entwicklung mit Python 3.14.10 (aktueller Patch). `requirements.txt`:
  streamlit 1.67.0, plotly 7.1.0, pytest 9.2.0, ruff 0.17.6 (per `pip index versions` geprüft).
- **Alternativen:** plotly 7.2.0 (neuer, aber außerhalb der in Phase 1 gewählten Linie 7.1);
  Versionsspannen (`~=`).
- **Begründung:** Exakte Versionen machen die Installation bei der Tutorin oder dem Tutor
  reproduzierbar. Jeweils der neueste Patch der in Phase 1 geprüften Linie.
- **Bezug:** Phase 1, Werkzeugauswahl.

### E10 · Ruff-Regelsatz mit Google-Docstrings
- **Entscheidung:** Ruff-Regeln E, F, I, B, UP, D, N; Docstring-Konvention Google. In `tests/`
  entfällt die Docstring-Pflicht für einzelne Testfunktionen und -klassen, nicht für das Modul.
  N818 (Suffix „Error“ für Ausnahmen) ist abgeschaltet, weil die Fehlerklassen laut Gesamt-UML
  deutsche Namen tragen (`DomaenenFehler`).
- **Alternativen:** Nur Ruff-Standardregeln; zusätzlich `RUF` (meldet deutsche Typografie wie
  Gedankenstriche als mehrdeutige Zeichen).
- **Begründung:** Docstrings sind Teil der integrierten Dokumentation und Bewertungskriterium;
  `D` erzwingt sie. Testnamen beschreiben den geprüften Fall bereits.
- **Bezug:** Phase 1, Qualitätssicherung.

### E11 · Stichtag überall, auch für Z3 · **UML**
- **Entscheidung:** Alle abgeleiteten Werte hängen vom Stichtag ab.
  - `Belegung.gueltige_note_ermitteln()`, `status_ermitteln()`, `bestanden_am()`,
    `naechster_versuch()` und `Student.modulstatus_ermitteln()` erhalten
    `stichtag: date | None = None` und berücksichtigen nur Versuche mit
    `pruefungsdatum <= stichtag`. `None` bedeutet „alle Versuche“, nicht „heute“.
  - `Student.erreichte_ects()`, `Student.notendurchschnitt_berechnen()` und alle Funktionen in
    `kennzahlen` erhalten einen Stichtag.
  - Die Erfassungsvalidierung (`versuch_eintragen()`, `ergebnis_nachtragen()`) arbeitet ohne
    Stichtag auf allen Versuchen.
  - Neue öffentliche Methode `Belegung.versuche_bis(stichtag)` filtert die Versuche einmal
    zentral; alle abgeleiteten Methoden und `kennzahlen.erstversuch_quote()` nutzen sie.
  - Einschränkung: Eine Belegung hat kein Datum. In der Was-wäre-wenn-Ansicht gilt ein Modul
    deshalb auch vor seinem ersten Versuch als belegt („in Bearbeitung“).
- **Alternativen:** Stichtag nur für Z1/Z2, Z3 immer mit aktuellem Stand (als Einschränkung
  dokumentiert); Stand-Datum im UI auf Tage ab heute begrenzen.
- **Begründung:** Die Was-wäre-wenn-Ansicht ist nur dann stimmig, wenn alle drei Ziele denselben
  Datenstand sehen. `None` statt „heute“ hält `date.today()` aus Domäne und Anwendung heraus.
- **Bezug:** Phase 1, Abschnitt 2 (Stand-Datum für Rückblick und Vorschau). Im Gesamt-UML
  enthalten.

### E12 · `Zielauswertung` mit `abweichung` und `details` · **UML**
- **Entscheidung:** Die frozen Dataclass `Zielauswertung` erhält zusätzlich
  `abweichung: str | None` (z. B. „+12 Tage über Ziel“, „0,3 besser als Ziel“) und
  `details: tuple[str, ...]` für Zusatzkennzahlen der Kachel (Z1: Ist- und Soll-ECTS, Z2:
  benötigter Ø, Z3: Erstversuch-Quote).
- **Alternativen:** Alles in den Freitext `hinweis` schreiben; eine Unterklasse der Auswertung je
  Ziel.
- **Begründung:** Die Kacheln A–C der Skizze zeigen Kennzahl, Zielwert, Abweichung und
  Zusatzwerte; laut Phase 1 bleiben Ist- und Soll-ECTS auch im GRAU-Fall sichtbar.
  Eigene Felder halten die Kachel ohne Textzerlegung im UI darstellbar.
- **Bezug:** Phase 1, Abschnitt 2 (Kacheln A–C). Im Gesamt-UML enthalten.

### E13 · Weitere Kennzahl-Funktionen · **UML**
- **Entscheidung:** `kennzahlen` erhält zusätzlich, alle mit Stichtag:
  - `monate_zwischen(von, bis) -> int` und `monate_addieren(datum, monate) -> date`
    (volle Kalendermonate, siehe E16),
  - `letztes_bestanden_am(belegungen, stichtag)` (Z1, E17) und
    `offene_benotete_ects(module, belegungen, stichtag)` (Z2),
  - `module_vor_versuch(belegungen, versuch_nr, stichtag) -> int` (Z3),
  - `endgueltig_nicht_bestanden(belegungen, stichtag) -> int` (Z3),
  - `erstversuch_quote(belegungen, stichtag) -> Decimal | None` (Z3),
  - `ects_verlauf()`, `noten_einzelwerte()`, `schnitt_verlauf()` für die Diagramme D und E
    (siehe E22).
- **Alternativen:** Berechnungen für Z3 und die Diagramme im `DashboardService` oder in den
  Zielklassen.
- **Begründung:** Alle Kennzahlen bleiben reine Funktionen in `kennzahlen.py` und damit ohne
  Datenbank und Oberfläche testbar. Der Parameter `offene_benotete_ects` von
  `benoetigter_schnitt()` entspricht der Formel, die nur benotete offene ECTS verwendet.
- **Bezug:** Phase 2, t07 (reine Funktionen). Im Gesamt-UML enthalten.

### E14 · Komposition: Eigentum statt Erzeugung
- **Entscheidung:** `Studiengang.modul_aufnehmen(modul)`, der Konstruktor von `Modul` (erhält
  seine `Pruefungsleistung`) und `Student.ziel_setzen(ziel)` übernehmen fertig erzeugte Teile.
- **Alternativen:** Fabrikmethoden im Ganzen, z. B. `studiengang.modul_anlegen(...)`.
- **Begründung:** Eigentum statt Erzeugung. Die UML-Komposition legt exklusives Eigentum und einen
  gekoppelten Lebenszyklus fest, nicht, wer den Konstruktor aufruft. Das Ganze wird bei der
  Übergabe alleiniger Eigentümer, prüft dabei seine Zusicherungen (z. B. eindeutiges Kürzel),
  hält das Teil privat und gibt nach außen nur Tupel heraus; mit dem Ganzen verschwinden die Teile
  (in SQLite über `ON DELETE CASCADE`). Bei `Pruefungsleistung` und `Studienziel` kommt hinzu,
  dass ihre Unterklassen unterschiedliche Konstruktoren haben; eine Fabrikmethode im Ganzen müsste
  alle Parameter aller Unterklassen kennen. `Belegung` und `Pruefungsversuch` werden weiterhin im
  Ganzen erzeugt (`belegen()`, `versuch_eintragen()`).
- **Bezug:** Phase 2, t03. UML-konform (Methoden stehen so im Gesamt-UML).

### E15 · Semester-Zuordnung über den Studiengang · **UML**
- **Entscheidung:** Neue Methode `Studiengang.modul_zuordnen(kuerzel, semester_nummer)`. Sie prüft,
  dass das Modul zum Studiengang gehört, das Semester existiert und das Modul noch keinem Semester
  zugeordnet ist (Multiplizität 0..1), und ruft dann `Semester.modul_zuordnen(modul)` auf.
- **Alternativen:** Nur `Semester.modul_zuordnen()`; Rückverweis vom Modul auf sein Semester.
- **Begründung:** Ein Semester kennt die anderen Semester nicht und kann 0..1 allein nicht prüfen.
  Der Studiengang besitzt Semester und Module und kann beides prüfen; ein Rückverweis würde eine
  zweite, synchron zu haltende Richtung einführen (Phase 2, t04).
- **Bezug:** Phase 1, Abschnitt 3 (Aggregation Semester – Modul); Phase 2, t04. Im Gesamt-UML
  enthalten.

### E16 · Monats- und Datumsrechnung für Z1
- **Entscheidung:**
  - Monate zählen als volle Kalendermonate (`monate_zwischen()`), sowohl für das ECTS-Tempo als
    auch für die Soll-ECTS.
  - Soll-ECTS = ⌊Gesamt-ECTS × Monate seit Beginn ÷ Monate von Beginn bis Zieldatum⌋, höchstens
    Gesamt-ECTS.
  - Prognose = Stichtag + (offene ECTS ÷ Tempo) Monate × 30,44 Tage, aufgerundet auf ganze Tage.
  - GELB-Grenze: Prognose ≤ Zieldatum + 3 Kalendermonate (am Monatsende gekappt).
- **Alternativen:** Anteilige Monate (Tage ÷ 30,44); kaufmännisches Runden der Soll-ECTS;
  Prognose über Kalendermonate.
- **Begründung:** Die Vorgaben legten Rundung und Monatsbegriff nicht fest. Volle Monate und
  Abrunden sind leicht nachvollziehbar und testbar; Aufrunden der Prognose ist die vorsichtigere
  Schätzung.
- **Bezug:** Phase 1, Ziel Z1.

### E17 · Z1, wenn alle ECTS erreicht sind
- **Entscheidung:** Sind am Stichtag keine ECTS mehr offen, ist die Prognose das späteste
  `bestanden_am()` bis zum Stichtag; die Ampel folgt der normalen Regel.
- **Alternativen:** Prognose = Stichtag; Ampel fest GRÜN.
- **Begründung:** Das tatsächliche Abschlussdatum ist dann bekannt und mit dem Zieldatum
  vergleichbar.
- **Bezug:** Phase 1, Ziel Z1.

### E18 · Z3 mit `max_versuche_je_modul` verallgemeinert
- **Entscheidung:** `max_versuche_je_modul` darf nur 1–3 sein (sonst `ValidierungsFehler`).
  Ampel: ROT, wenn ein Modul endgültig nicht bestanden ist oder sein nächster Versuch über
  `max_versuche_je_modul` liegt; GELB, wenn ein Modul einen offenen Fehlversuch hat (nächster
  Versuch ≥ 2); sonst GRÜN. Mit dem Standardwert 2 ergibt das genau die Vorgabe (GELB vor dem
  2. Versuch, ROT vor dem 3. Versuch).
- **Alternativen:** Feste Grenzen 2 und 3, Parameter nur als Anzeige.
- **Begründung:** Ein änderbares Ziel muss die Ampel auch beeinflussen. Werte über 3 wären wegen
  `MAX_VERSUCHE = 3` sinnlos.
- **Bezug:** Phase 1, Ziel Z3.

### E19 · Ziele setzen und ersetzen
- **Entscheidung:** Der Konstruktor von `Student` verlangt mindestens ein Studienziel
  (Multiplizität 1..*). `ziel_setzen(ziel)` ersetzt ein vorhandenes Ziel derselben Klasse
  (`type(ziel)`), sonst wird es ergänzt. Die Reihenfolge der Ziele bleibt erhalten.
- **Alternativen:** Ziele über einen Schlüssel oder eine Bezeichnung identifizieren (Attribut
  `bezeichnung` entfiel in Phase 2).
- **Begründung:** Je Zielart gibt es ein Ziel; die Klasse ist der Zieltyp (Phase 1, Abschnitt 3).
  Der Typvergleich gehört zur Verwaltung der Ziele im Studenten, nicht zur Auswertung, die
  polymorph bleibt.
- **Bezug:** Phase 1, Abschnitt 3 (Studienziel als abstrakte Oberklasse).

### E20 · Unbekanntes Modulkürzel
- **Entscheidung:** `Studiengang.modul(kuerzel)` wirft `ValidierungsFehler`, wenn es das Kürzel
  nicht gibt.
- **Alternativen:** Rückgabe `None`.
- **Begründung:** Die Signatur verspricht ein `Modul`; ein unbekanntes Kürzel ist ein Eingabefehler,
  den das UI als Meldung zeigt.
- **Bezug:** UML-konform.

### E21 · Inhalt von Bereich G und F
- **Entscheidung:** G („Aktuelle Module“) zeigt alle belegten Module, die am Stichtag nicht
  bestanden sind, einschließlich endgültig nicht bestandener Module. F erhält für Module ohne
  Semester eine eigene Spalte „ohne Semester“.
- **Alternativen:** G nur mit Status IN_BEARBEITUNG; Module ohne Semester in F weglassen.
- **Begründung:** G soll Versuchsrisiken zeigen, ein endgültig nicht bestandenes Modul ist das
  größte. Die Multiplizität 0..1 erlaubt Module ohne Semester; sie dürfen in F nicht fehlen.
- **Bezug:** Phase 1, Abschnitt 2 (Bereiche F und G).

### E22 · Diagrammreihen polymorph aus den Zielen · **UML**
- **Entscheidung:** Jedes Ziel liefert seine Diagrammreihen selbst in `Zielauswertung.verlauf`.
  Neue frozen Dataclasses in `domaene/verlauf.py`: `Verlauf` (einheit, reihen),
  `Verlaufsreihe` (art, bezeichnung, punkte), `Verlaufspunkt` (datum, wert: `Decimal`) und das
  Enum `Reihenart` (IST, SOLL, PROGNOSE, EINZELWERT, ZIEL). `Zeitziel` liefert Ist-ECTS,
  Soll-Gerade und Prognose (D), `Notenziel` Einzelnoten, kumulierten Ø und Ziellinie (E),
  `Versuchsziel` keinen Verlauf. `DashboardViewModel` braucht dadurch keine eigenen Felder für
  die Diagramme; `DiagrammFabrik` hat nur die Methode `verlauf(titel, verlauf)` und legt das
  Aussehen je `Reihenart` fest.
- **Alternativen:** Eigene Felder `ects_verlauf` und `notenverlauf` im ViewModel und ein Feld
  `ziel_note`, das der Service über eine Typabfrage ermittelt; `Verlaufspunkt` mit Attribut
  `reihe: str` in `anwendung`.
- **Begründung:** Die Ziellinie in E braucht die Zielnote. Ohne `isinstance` kann nur das Ziel
  selbst sie liefern. Damit bleibt die Auswertung vollständig polymorph; ein neues Ziel mit
  Diagramm braucht keine Änderung an Service, ViewModel oder UI. Die Domäne beschreibt nur die
  Bedeutung einer Reihe, die Darstellung bleibt im UI; `Decimal` wird erst dort zu `float`.
- **Bezug:** Phase 2, Abschnitt 3 (polymorpher Ablauf ohne Typabfragen). Im Gesamt-UML enthalten.

### E23 · Untergrenzen des Katalogs im Konstruktor von `Student`
- **Entscheidung:** Die Multiplizitäten Studiengang ◆ 1..* Semester, ◆ 1..* Modul und
  Semester ◇ 1..* Modul prüft der Konstruktor von `Student`.
- **Alternativen:** Prüfung im Konstruktor von `Studiengang` bzw. `Semester`.
- **Begründung:** Der Katalog wird schrittweise über `modul_aufnehmen()` und `semester_anlegen()`
  aufgebaut und ist dabei zwangsläufig kurz unvollständig. Vollständig sein muss er, sobald ein
  Student ihn nutzt. Obergrenzen und Eindeutigkeit prüfen weiterhin die jeweiligen Methoden.
- **Bezug:** Phase 2, t04 (Multiplizitäten zur Laufzeit prüfen). UML-konform.

### E24 · Ziel einer Zielart lesen · **UML**
- **Entscheidung:** Neue generische Methode `Student.ziel(zielart: type[Z]) -> Z | None`
  (PEP-695-Syntax) und `ErfassungService.ziel(zielart)`, die sie weiterreicht.
- **Alternativen:** Formulare ohne Vorbelegung; Typabfragen in der Erfassungsseite.
- **Begründung:** Das Formular „Ziele ändern“ soll die aktuellen Werte zeigen. Die Suche über die
  Klasse passt zu `ziel_setzen()`, das ebenfalls je Zielart ersetzt (E19), und bleibt typsicher.
- **Bezug:** Im Gesamt-UML enthalten.

### E25 · Auswahllisten der Erfassung aus dem Service · **UML**
- **Entscheidung:** Neue Methode `ErfassungService.erfassungsdaten() -> Erfassungsdaten` mit den
  frozen Dataclasses `Erfassungsdaten` (belegbar, versuch_moeglich, ergebnis_offen) und
  `ModulAuswahl` (kuerzel, titel, benotet, naechster_versuch) in `anwendung/view_models.py`.
- **Alternativen:** Die Erfassungsseite lädt den Studenten und filtert selbst.
- **Begründung:** Welche Module belegbar sind, welche einen neuen Versuch erlauben und ob ein
  Notenfeld oder „bestanden / nicht bestanden“ erscheint, ist Fachwissen und gehört nicht ins UI.
- **Bezug:** Im Gesamt-UML enthalten.

### E26 · Spalte „ohne Semester“ im ViewModel · **UML**
- **Entscheidung:** `SemesterSpalte.nummer` ist `int | None`; `None` steht für Module ohne
  Semester. Die Property `bezeichnung` liefert „Semester n“ bzw. „ohne Semester“.
- **Alternativen:** Nummer 0 als Sonderwert.
- **Begründung:** Umsetzung von E21 ohne magische Zahl.
- **Bezug:** Phase 1, Bereich F. Im Gesamt-UML enthalten.

### E27 · Zielnote und Anzeige des Durchschnitts
- **Entscheidung:** Die Zielnote liegt zwischen 1,0 und 4,0 und hat höchstens eine
  Nachkommastelle. Der Ø wird mit zwei Nachkommastellen **aufgerundet** angezeigt, der benötigte
  Ø **abgerundet**. Liegt der benötigte Ø über 4,0, erscheint „jede bestandene Note genügt“.
- **Alternativen:** Kaufmännisch runden; nach IU-Praxis auf eine Stelle abschneiden.
- **Begründung:** So passt die Anzeige immer zur Ampel: Ein Ø knapp über dem Ziel (z. B. 2,004)
  erscheint als 2,01 und nicht als „2,00“ neben einer roten Ampel; ein benötigter Ø knapp unter
  1,0 erscheint nie als „1,00“ neben „nicht mehr erreichbar“. Gerechnet wird immer exakt.
- **Bezug:** Phase 2, t07 (exakte Grenzvergleiche).

### E28 · Persistenz baut das Modell über die Domäne auf
- **Entscheidung:** `laden()` erzeugt die Objekte über die öffentlichen Domänenmethoden
  (`modul_aufnehmen()`, `modul_zuordnen()`, `belegen()`, `versuch_eintragen()`), nicht über
  private Attribute. `speichern()` löscht den alten Stand und schreibt den neuen in einer einzigen
  Transaktion (explizit BEGIN/COMMIT/ROLLBACK, `autocommit=True`, damit `PRAGMA foreign_keys`
  wirkt). Reihenfolgen halten Spalten `position` fest. Prüfungsleistungen und Ziele werden mit
  `match` auf die Typspalte abgebildet (Single-Table-Inheritance); das ist die einzige
  Typunterscheidung außerhalb der Domäne. Neu ist dafür `_zeile_zu_studienziel()`.
- **Alternativen:** Attribute direkt setzen; Einzelupdates je Änderung; ORM.
- **Begründung:** Gespeicherte Daten durchlaufen dieselben Prüfungen wie Eingaben; eine
  manipulierte Datenbank führt zu einer Fehlermeldung statt zu inkonsistenten Objekten. Bei einem
  Benutzer und rund 40 Modulen ist Ersetzen als Ganzes einfach und schnell genug.
- **Bezug:** Phase 1, t1; Phase 2, Abschnitt 3. Im Gesamt-UML enthalten (private Methode).

### E29 · Demodaten
- **Entscheidung:** Erfundene Kürzel `SWE101`–`SWE606`, Titel typischer Module, Studienbeginn
  01.03.2024, Ziele 28.02.2027 / Ø 2,0 / 2 Versuche. 32 Module bestanden (eines im
  2. Versuch, eines unbenotet), ein Fehlversuch mit angemeldetem offenem 2. Versuch, ein belegtes
  Portfolio ohne Versuch, zwei offene Module. Die Prüfungsleistungen entstehen bei jedem Aufruf
  neu.
- **Alternativen:** Echte IU-Modulkürzel; Studienbeginn so, dass alles GRÜN ist.
- **Begründung:** Mit Stichtag Ende November 2026 zeigt das Dashboard GELB (Z1, Prognose
  08.03.2027), GRÜN (Z2, Ø 1,70) und GELB (Z3); Z1 bleibt bis Ende Januar 2027 GELB. Echte Kürzel
  hätten nicht überprüft werden können. Eigene Prüfungsleistungen je Aufruf wahren die
  Komposition Modul ◆ Pruefungsleistung.
- **Bezug:** Tutor-Feedback (Demodaten), Phase 1 (Ziele).

### E30 · Darstellung im UI
- **Entscheidung:** Ampel als `st.badge` mit Farbe, Symbol und Text („Gelb: knapp“). Diagramme
  mit einer auf Farbfehlsichtigkeit geprüften Palette, zusätzlich unterschiedlichen Linienstilen
  und immer mit Legende; die Ziellinie ist rot. In F trägt jeder Modulbalken Farbe **und**
  Symbol (✓ ◐ ✗ ○) mit Legende. Das Stand-Datum steht nur auf der Dashboard-Seite.
- **Alternativen:** Farbige Kreise ohne Text; Plotly-Gauges (Phase 1, t4).
- **Begründung:** Vorgabe „Ampel nie nur als Farbe“; Barrierefreiheit.
- **Bezug:** Phase 1, Abschnitt 2 (Skizze).

### E31 · Qualitätssicherung
- **Entscheidung:** 36 automatisierte Tests in vier Dateien. `test_ampel.py` (14) prüft die
  Grenzwerte der Ampeln von Z1–Z3 einschließlich GRAU, `test_rechenregeln.py` (8) die Formeln
  aus `kennzahlen` (gewichteter Ø, ECTS, Stichtag, Monate, Tempo, Prognose, Soll, benötigter Ø),
  `test_versuchsregeln.py` (9) Notenstufen, Bestehensgrenze, Reihenfolge und Höchstzahl der
  Versuche. `test_architektur.py` (5) prüft, dass Importe nur nach innen zeigen (je ein Fall für
  `domaene`, `anwendung`, `persistenz`), dass Domäne und Anwendung kein `date.today()` verwenden
  und dass der `DashboardService` ohne `isinstance` auskommt. Stil und Docstrings prüft Ruff.
- **Alternativen:** Zusätzliche Tests für Persistenz, Services und Oberfläche (Streamlit
  `AppTest`); Abdeckungsmessung mit `pytest-cov`; nur manuelles Ausprobieren.
- **Begründung:** Die Aufgabenstellung verlangt keine automatisierten Tests. „Test“ meint dort die
  kleinen Testprogramme der Phasen 1 (Machbarkeit) und 2 (OO-Untersuchung) sowie das Ausprobieren
  der App durch die Tutorin oder den Tutor über Installationsanleitung und Demodaten. Automatisiert
  geprüft wird, was mit wenig Code den Kern belegt: die fachlichen Regeln, auf denen die Ampeln
  beruhen, und die Schichtentrennung und Polymorphie aus dem Gesamt-UML. Persistenz und Oberfläche
  habe ich über die Demodaten und Erfassungen von Hand geprüft.
- **Bezug:** Phase 1, Qualitätssicherung.

### E32 · UML des implementierten Stands im Repository
- **Entscheidung:** `docs/uml_implementiert.*` (PNG, SVG) zeigt den Stand des Codes in der
  Notation von Phase 2; es entspricht Abbildung 1 des Phase-2-Dokuments. Die Begründungen einzelner
  Elemente stehen in diesem Protokoll (Übersicht am Ende), nicht im Diagramm.
- **Alternativen:** Begründete Elemente im Diagramm farbig hervorheben; Diagramm aus dem Code
  generieren (z. B. pyreverse).
- **Begründung:** Das Diagramm beschreibt das abgegebene Produkt, nicht seine Entstehung; die
  Gründe bleiben hier nachvollziehbar. Ein generiertes Diagramm zeigte weder
  Multiplizitäten noch den Unterschied zwischen Komposition und Aggregation.
- **Bezug:** Phase 2, Abbildung 1.

### E33 · Import des eigenen Studiums
- **Entscheidung:** Ein kleines Importwerkzeug (nicht Teil dieses Repositorys) liest das eigene
  Studium aus einer JSON-Datei
  und speichert es über `SqliteStudiumRepository` in `daten/studium.db`; der Aufbau läuft nur über
  die öffentlichen Domänenmethoden. Die echten Daten liegen in `daten/mein_studium.json` und sind
  wie die Datenbank weder versioniert noch Teil des Abgabe-ZIPs; das Beispielstudium bleibt
  unverändert. Eine Datenbank mit Inhalt wird nur mit `--ueberschreiben` ersetzt. Module mit
  zwei Kursen (Wahlpflichtmodule, Bachelorarbeit mit Kolloquium) werden als ein `Modul` je Kurs
  abgebildet, weil das Transkript Note, Datum und ECTS je Kurs führt. Die IU-Prüfungsformen werden
  auf die Prüfungsleistungen des Modells abgebildet (schriftliche Arbeiten → `Hausarbeit`,
  Präsentationen und Kolloquium → `Praesentation`, siehe E34); Dauer und Seitenumfang sind
  Richtwerte für die Anzeige.
- **Alternativen:** Echte Daten als Demodaten im Repository; weitere Unterklassen von
  `Pruefungsleistung`; ein `Modul` mit mehreren Prüfungsleistungen.
- **Begründung:** Persönliche Noten gehören nicht in ein (ggf. öffentliches) Repository. Das
  Werkzeug steht außerhalb der Schichten und nutzt nur die öffentlichen Domänenmethoden; das UML
  bleibt unverändert.
  Neue Prüfungsformen oder Kursmodule wären Erweiterungen des Gesamt-UML ohne Einfluss auf die
  Kennzahlen.
- **Bezug:** E07, E28; Weiterverwendung im eigenen Studium (Phase 1).

### E34 · Prüfungsform Präsentation
- **Entscheidung:** Neue Unterklasse `Praesentation(dauer_minuten, benotet)` von
  `Pruefungsleistung`; `beschreibung()` liefert z. B. „Präsentation, 15 Min.“. Der Import bildet
  Fachpräsentation, Projektpräsentation und Kolloquium darauf ab. In SQLite teilt sie sich die
  Spalte `dauer_minuten` mit der Klausur; die CHECK-Bedingung der Typspalte kennt
  `'praesentation'`. Ältere Datenbanken baut `_pruefungsformen_nachruesten()` beim Öffnen einmal
  neu auf (neue Tabelle, Daten kopieren, alte ersetzen), weil SQLite CHECK-Bedingungen nicht
  ändern kann.
- **Alternativen:** Präsentationen als `Portfolio` führen (Anzeige „Portfolio, 2 Phasen“ wäre
  fachlich falsch); ein freies Textfeld für die Prüfungsform.
- **Begründung:** Im echten Studium gibt es Module, die mit einer Präsentation abschließen. Die
  Erweiterung zeigt das Open-Closed-Prinzip: Domäne, Ziele, Kennzahlen und Oberfläche bleiben
  unverändert, weil sie nur `beschreibung()` und `benotet` nutzen; angepasst werden nur die
  Abbildung in der Persistenz und der Import.
- **Bezug:** Phase 2, Vererbung `Pruefungsleistung`; E28, E33.

### E35 · Abgabestruktur im Root des Repositories
- **Entscheidung:** Das Abgabe-Repository enthält nur das Studien-Dashboard, direkt im Root:
  `app.py`, die vier Pakete, `tests/`, `requirements.txt`, `README.md`, `pyproject.toml`,
  `.gitignore`, `.streamlit/config.toml` und in `docs/` das Entscheidungsprotokoll, das UML des
  implementierten Stands sowie das Datenbankschema (`docs/db_schema.*`, PNG und SVG).
  Hilfsmittel, die für Start und Bewertung nicht nötig sind (UML-Erzeugung, Import des eigenen
  Studiums aus E33), gehören nicht dazu.
- **Alternativen:** Ein gemeinsames Repository mit Unterordnern für die Phasen 1 bis 3; alle
  Hilfsmittel mit ins Repository übernehmen.
- **Begründung:** Wer den Link öffnet, sieht sofort den Code nach Gesamt-UML, die Installation und
  die Begründungen, ohne durch Unterordner zu navigieren.
- **Bezug:** Phase 1, Quellcodeverwaltung; E32, E33.

### E36 · Eindeutige Kennzahl der Kachel Z3
- **Entscheidung:** Die Kennzahl von Z3 zählt die Module, die die Ampel auslösen, und nennt die
  Stufe: „n kritisch“ bei ROT (Module über `max_versuche_je_modul` oder endgültig nicht
  bestanden), „n gefährdet“ bei GELB (Module mit offenem Fehlversuch), „0 gefährdet“ bei GRÜN.
  Der Hinweis darunter erklärt die Stufe in einem ganzen Satz, die Details zeigen alle Zählungen.
- **Alternativen:** Kennzahl „n Module“ (nur die kritischen Module, daher „0 Module“
  neben einer gelben Ampel); „0 Module vor dem 3. Versuch“; Kürzel des auslösenden Moduls.
- **Begründung:** Rückmeldung zum Prototyp: Großzahl und Ampelfarbe dürfen sich nicht scheinbar
  widersprechen. Mit „n gefährdet“ / „n kritisch“ ist die Zahl genau dann 0, wenn die Ampel GRÜN
  ist. `st.metric` kürzt lange Werte mit „…“ ab; längere Formulierungen wie „0 Module vor dem
  3. Versuch“ wären in drei Spalten neben der Seitenleiste abgeschnitten. Ein Modulkürzel
  hätte bei mehreren betroffenen Modulen keine eindeutige Großzahl.
- **Bezug:** E18, E30; Phase 1, Ziel Z3. UML-konform (nur der Inhalt von `kennzahl` ändert sich).

### E37 · Streamlit-Konfiguration im Repository
- **Entscheidung:** `.streamlit/config.toml` gehört zur Abgabe: `server.showEmailPrompt = false`,
  `browser.gatherUsageStats = false`, `client.toolbarMode = "viewer"`.
- **Alternativen:** Startoption `--server.showEmailPrompt=false` im Startbefehl;
  Einstellungen in der globalen Datei `~/.streamlit/config.toml` der Tutorin oder des Tutors.
- **Begründung:** Ohne Startoptionen bleibt der Startbefehl kurz (E38). Die Datei wirkt automatisch,
  wenn die App aus dem Projektordner gestartet wird, sendet keine Nutzungsdaten und blendet die
  Entwickleroptionen der Werkzeugleiste aus, die für die Bewertung nicht gebraucht werden.
  Geprüft mit einem simulierten Erststart (leeres Home-Verzeichnis, ohne Eingabe): Der Server
  startet ohne Abfrage.
- **Bezug:** E09, E38.

### E38 · Start mit `python app.py`
- **Entscheidung:** `app.py` startet den Streamlit-Server selbst, wenn die Datei direkt mit
  `python app.py` aufgerufen wird. Vorher wird der Projektordner zum Arbeitsverzeichnis, damit
  `.streamlit/config.toml` auch beim Aufruf aus einem anderen Ordner gilt. Läuft das Skript
  bereits unter Streamlit (`streamlit run`, `AppTest`), wird nur die Oberfläche aufgebaut.
- **Alternativen:** `python -m streamlit run app.py`; eigenes Startskript (`start.sh`);
  Shell-Alias auf dem eigenen Rechner.
- **Begründung:** Der kürzeste Startbefehl, den jede Python-Installation kennt, ohne zusätzliche
  Datei und unabhängig vom Betriebssystem. Erkennung über `get_script_run_ctx()`: Nur ohne
  laufenden Streamlit-Kontext wird der Server gestartet, sonst entstünde eine Endlosschleife.
  Geprüft: Start aus einem fremden Ordner liefert `ok` am Health-Endpunkt;
  `AppTest.from_file("app.py")` läuft ohne Ausnahme.
- **Bezug:** E35, E37.

### E39 · Keine Netzwerkzugriffe beim Start
- **Entscheidung:** Das Tab-Symbol ist das Emoji „🎓“ statt `:material/school:`.
  `.streamlit/config.toml` setzt zusätzlich `server.address = "localhost"`.
- **Alternativen:** Material-Symbol beibehalten (lädt der Browser von `fonts.gstatic.com`);
  Standardadresse von Streamlit (alle Netzwerkschnittstellen, Suche nach der externen IP-Adresse).
- **Begründung:** Die App soll ohne Internet laufen. Das Material-Symbol schlägt offline nur still
  fehl, ist aber eine externe Anfrage; das Emoji wird lokal erzeugt. Ohne feste Adresse sucht
  Streamlit beim Start die externe IP-Adresse („Did not auto detect external IP“) und lauscht auf
  allen Schnittstellen. Mit `localhost` entfällt die Suche, der Server ist nur auf dem eigenen
  Rechner erreichbar, und unter Windows entfällt voraussichtlich die Firewall-Abfrage „Python
  Zugriff erlauben?“, die auf Firmenrechnern oft Adminrechte braucht. Geprüft: 0 externe Anfragen.
- **Bezug:** E37, E38.

## Übersicht der Einträge mit UML-Bezug

| Eintrag | Element im Gesamt-UML |
|---|---|
| E11 | Stichtag-Parameter an `Belegung`, `Student` und allen `kennzahlen`-Funktionen; neu `Belegung.versuche_bis()` |
| E12 | `Zielauswertung` + `abweichung`, `details` |
| E13 | `kennzahlen` + `monate_zwischen`, `monate_addieren`, `letztes_bestanden_am`, `offene_benotete_ects`, `module_vor_versuch`, `endgueltig_nicht_bestanden`, `erstversuch_quote`, `ects_verlauf`, `noten_einzelwerte`, `schnitt_verlauf` |
| E15 | `Studiengang.modul_zuordnen(kuerzel, semester_nummer)` |
| E22 | `Zielauswertung.verlauf`; Klassen `Verlauf`, `Verlaufsreihe`, `Verlaufspunkt` und `Reihenart` in `domaene`; `DiagrammFabrik.verlauf()` |
| E24 | `Student.ziel(zielart)`, `ErfassungService.ziel(zielart)` |
| E25 | `ErfassungService.erfassungsdaten()`; neue Klassen `Erfassungsdaten`, `ModulAuswahl` |
| E26 | `SemesterSpalte.nummer: int \| None`, Property `bezeichnung` |
| E28 | `SqliteStudiumRepository._zeile_zu_studienziel()` (privat) |
| E34 | neue Klasse `Praesentation` (dauer_minuten) als Unterklasse von `Pruefungsleistung` |
