"""SQLite-Umsetzung der Repository-Schnittstelle, ohne ORM.

Die Abbildung Objekt ↔ Tabelle ist hier bewusst von Hand programmiert:

* Fremdschlüssel mit `ON DELETE CASCADE` genau bei den Kompositionen des UML
  (Studiengang ◆ Semester, Studiengang ◆ Modul, Modul ◆ Pruefungsleistung,
  Student ◆ Studienziel, Student ◆ Belegung, Belegung ◆ Pruefungsversuch).
* Die Aggregation Semester ◇ Modul nutzt `ON DELETE SET NULL`: Das Modul überlebt das Semester.
* Die Assoziationen Student → Studiengang und Belegung → Modul löschen nichts mit.
* Prüfungsleistungen und Studienziele liegen je in einer Tabelle mit Typspalte
  (Single-Table-Inheritance).
* Noten stehen als `TEXT` in der Datenbank, damit `Decimal` exakt bleibt; `bestanden` ist
  `INTEGER` mit `NULL` für „noch kein Ergebnis“.
"""

import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path

from anwendung.repository import StudiumRepository
from domaene.modul import Modul
from domaene.pruefungsleistung import (
    Hausarbeit,
    Klausur,
    Portfolio,
    Praesentation,
    Pruefungsleistung,
)
from domaene.student import Student
from domaene.studiengang import Studiengang
from domaene.studienziel import Notenziel, Studienziel, Versuchsziel, Zeitziel

#: Feste Schlüssel: Die Anwendung verwaltet genau einen Studenten und einen Studiengang.
STUDENT_ID = 1
STUDIENGANG_ID = 1

#: Tabelle der Prüfungsleistungen; `dauer_minuten` gilt für Klausur und Präsentation. Als Vorlage,
#: weil ältere Datenbanken sie beim Öffnen neu aufbauen (`_pruefungsformen_nachruesten`).
PRUEFUNGSLEISTUNG_TABELLE = """CREATE TABLE IF NOT EXISTS {name} (
    modul_kuerzel  TEXT    PRIMARY KEY REFERENCES modul (kuerzel) ON DELETE CASCADE,
    pruefungsform  TEXT    NOT NULL
                   CHECK (pruefungsform IN ('klausur', 'portfolio', 'hausarbeit', 'praesentation')),
    benotet        INTEGER NOT NULL CHECK (benotet IN (0, 1)),
    dauer_minuten  INTEGER,
    anzahl_phasen  INTEGER,
    seitenumfang   INTEGER
);"""

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS studiengang (
    id                      INTEGER PRIMARY KEY CHECK (id = 1),
    bezeichnung             TEXT    NOT NULL,
    abschluss               TEXT    NOT NULL,
    gesamt_ects             INTEGER NOT NULL CHECK (gesamt_ects > 0),
    regelstudienzeit_monate INTEGER NOT NULL CHECK (regelstudienzeit_monate > 0)
);
CREATE TABLE IF NOT EXISTS semester (
    id             INTEGER PRIMARY KEY,
    studiengang_id INTEGER NOT NULL REFERENCES studiengang (id) ON DELETE CASCADE,
    nummer         INTEGER NOT NULL CHECK (nummer > 0),
    UNIQUE (studiengang_id, nummer)
);
CREATE TABLE IF NOT EXISTS modul (
    kuerzel        TEXT    PRIMARY KEY,
    studiengang_id INTEGER NOT NULL REFERENCES studiengang (id) ON DELETE CASCADE,
    semester_id    INTEGER REFERENCES semester (id) ON DELETE SET NULL,
    position       INTEGER NOT NULL,
    titel          TEXT    NOT NULL,
    ects           INTEGER NOT NULL CHECK (ects > 0)
);
{PRUEFUNGSLEISTUNG_TABELLE.format(name="pruefungsleistung")}
CREATE TABLE IF NOT EXISTS student (
    id             INTEGER PRIMARY KEY CHECK (id = 1),
    studiengang_id INTEGER NOT NULL REFERENCES studiengang (id),
    name           TEXT    NOT NULL,
    matrikelnummer TEXT    NOT NULL,
    studienbeginn  TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS studienziel (
    student_id            INTEGER NOT NULL REFERENCES student (id) ON DELETE CASCADE,
    position              INTEGER NOT NULL,
    zielart               TEXT    NOT NULL
                          CHECK (zielart IN ('zeitziel', 'notenziel', 'versuchsziel')),
    ziel_datum            TEXT,
    ziel_note             TEXT,
    max_versuche_je_modul INTEGER,
    PRIMARY KEY (student_id, position)
);
CREATE TABLE IF NOT EXISTS belegung (
    student_id    INTEGER NOT NULL REFERENCES student (id) ON DELETE CASCADE,
    modul_kuerzel TEXT    NOT NULL REFERENCES modul (kuerzel),
    position      INTEGER NOT NULL,
    PRIMARY KEY (student_id, modul_kuerzel)
);
CREATE TABLE IF NOT EXISTS pruefungsversuch (
    student_id     INTEGER NOT NULL,
    modul_kuerzel  TEXT    NOT NULL,
    versuch_nr     INTEGER NOT NULL CHECK (versuch_nr BETWEEN 1 AND 3),
    pruefungsdatum TEXT    NOT NULL,
    note           TEXT,
    bestanden      INTEGER CHECK (bestanden IN (0, 1)),
    PRIMARY KEY (student_id, modul_kuerzel, versuch_nr),
    FOREIGN KEY (student_id, modul_kuerzel)
        REFERENCES belegung (student_id, modul_kuerzel) ON DELETE CASCADE
);
"""


class SqliteStudiumRepository(StudiumRepository):
    """Speichert das Studium in einer SQLite-Datei.

    UML: realisiert «interface» `StudiumRepository`. Beim Laden wird das Objektmodell über die
    öffentlichen Domänenmethoden wieder aufgebaut (`modul_aufnehmen()`, `belegen()`,
    `versuch_eintragen()` …). So prüft die Domäne auch gespeicherte Daten erneut, und es gibt
    keine Hintertür an den Regeln vorbei.
    """

    def __init__(self, db_pfad: Path) -> None:
        """Legt bei Bedarf Ordner, Datei und Schema an.

        Args:
            db_pfad: Pfad der SQLite-Datei, z. B. `daten/studium.db`.
        """
        self._db_pfad = Path(db_pfad)
        self._db_pfad.parent.mkdir(parents=True, exist_ok=True)
        self._schema_anlegen()

    @property
    def db_pfad(self) -> Path:
        """Pfad der SQLite-Datei."""
        return self._db_pfad

    def laden(self) -> Student | None:
        """Lädt den Studenten mit Katalog, Zielen, Belegungen und Versuchen.

        Returns:
            Den Studenten oder `None`, wenn die Datenbank leer ist.

        Raises:
            ValidierungsFehler: Wenn gespeicherte Daten eine Domänenregel verletzen.
        """
        with closing(self._verbinden()) as verbindung:
            zeile = verbindung.execute(
                "SELECT * FROM student WHERE id = ?", (STUDENT_ID,)
            ).fetchone()
            if zeile is None:
                return None
            studiengang = self._studiengang_laden(verbindung, zeile["studiengang_id"])
            ziele = [
                self._zeile_zu_studienziel(z)
                for z in verbindung.execute(
                    "SELECT * FROM studienziel WHERE student_id = ? ORDER BY position",
                    (STUDENT_ID,),
                )
            ]
            student = Student(
                zeile["name"],
                zeile["matrikelnummer"],
                date.fromisoformat(zeile["studienbeginn"]),
                studiengang,
                ziele,
            )
            self._belegungen_laden(verbindung, student)
            return student

    def speichern(self, student: Student) -> None:
        """Ersetzt den gespeicherten Stand in einer einzigen Transaktion.

        Bei einem Fehler wird die Transaktion zurückgerollt; halb geschriebene Daten entstehen nie.

        Args:
            student: Der zu speichernde Student.
        """
        with closing(self._verbinden()) as verbindung:
            verbindung.execute("BEGIN")
            try:
                # Löschen in Abhängigkeitsreihenfolge; die Kaskaden entfernen die Teile.
                verbindung.execute("DELETE FROM student")
                verbindung.execute("DELETE FROM studiengang")
                self._studiengang_schreiben(verbindung, student.studiengang)
                self._student_schreiben(verbindung, student)
                verbindung.execute("COMMIT")
            except BaseException:
                verbindung.execute("ROLLBACK")
                raise

    def ist_leer(self) -> bool:
        """Gibt an, ob noch kein Student gespeichert ist.

        Returns:
            `True` ohne gespeicherten Studenten.
        """
        with closing(self._verbinden()) as verbindung:
            return verbindung.execute("SELECT COUNT(*) FROM student").fetchone()[0] == 0

    def _verbinden(self) -> sqlite3.Connection:
        """Öffnet eine Verbindung mit aktivierten Fremdschlüsseln.

        `autocommit=True`, weil `PRAGMA foreign_keys` innerhalb einer Transaktion wirkungslos
        wäre; Transaktionen werden in `speichern()` ausdrücklich mit BEGIN/COMMIT geführt.
        """
        verbindung = sqlite3.connect(self._db_pfad, autocommit=True)
        verbindung.row_factory = sqlite3.Row
        verbindung.execute("PRAGMA foreign_keys = ON")
        return verbindung

    def _schema_anlegen(self) -> None:
        """Legt alle Tabellen an, falls sie noch nicht existieren."""
        with closing(self._verbinden()) as verbindung:
            verbindung.executescript(SCHEMA)
            self._pruefungsformen_nachruesten(verbindung)

    @staticmethod
    def _pruefungsformen_nachruesten(verbindung: sqlite3.Connection) -> None:
        """Baut die Tabelle `pruefungsleistung` neu auf, wenn sie `praesentation` noch nicht kennt.

        Datenbanken von vor E34 haben eine CHECK-Bedingung mit nur drei Formen. SQLite kann
        CHECK-Bedingungen nicht ändern, daher: neue Tabelle anlegen, Daten kopieren, alte ersetzen.
        """
        sql = verbindung.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'pruefungsleistung'"
        ).fetchone()[0]
        if "'praesentation'" in sql:
            return
        verbindung.executescript(
            "BEGIN;"
            + PRUEFUNGSLEISTUNG_TABELLE.format(name="pruefungsleistung_neu")
            + """
            INSERT INTO pruefungsleistung_neu SELECT * FROM pruefungsleistung;
            DROP TABLE pruefungsleistung;
            ALTER TABLE pruefungsleistung_neu RENAME TO pruefungsleistung;
            COMMIT;
            """
        )

    # ------------------------------------------------------------------ Schreiben

    @staticmethod
    def _studiengang_schreiben(verbindung: sqlite3.Connection, studiengang: Studiengang) -> None:
        """Schreibt Studiengang, Semester, Module und Prüfungsleistungen."""
        verbindung.execute(
            "INSERT INTO studiengang VALUES (?, ?, ?, ?, ?)",
            (
                STUDIENGANG_ID,
                studiengang.bezeichnung,
                studiengang.abschluss,
                studiengang.gesamt_ects,
                studiengang.regelstudienzeit_monate,
            ),
        )
        semester_id_je_kuerzel: dict[str, int] = {}
        for semester in studiengang.semester:
            cursor = verbindung.execute(
                "INSERT INTO semester (studiengang_id, nummer) VALUES (?, ?)",
                (STUDIENGANG_ID, semester.nummer),
            )
            for modul in semester.module:
                semester_id_je_kuerzel[modul.kuerzel] = cursor.lastrowid
        for position, modul in enumerate(studiengang.module):
            verbindung.execute(
                "INSERT INTO modul VALUES (?, ?, ?, ?, ?, ?)",
                (
                    modul.kuerzel,
                    STUDIENGANG_ID,
                    semester_id_je_kuerzel.get(modul.kuerzel),
                    position,
                    modul.titel,
                    modul.ects,
                ),
            )
            verbindung.execute(
                "INSERT INTO pruefungsleistung VALUES (?, ?, ?, ?, ?, ?)",
                (
                    modul.kuerzel,
                    *SqliteStudiumRepository._pruefungsleistung_zu_werten(modul.pruefungsleistung),
                ),
            )

    @staticmethod
    def _student_schreiben(verbindung: sqlite3.Connection, student: Student) -> None:
        """Schreibt Student, Ziele, Belegungen und Prüfungsversuche."""
        verbindung.execute(
            "INSERT INTO student VALUES (?, ?, ?, ?, ?)",
            (
                STUDENT_ID,
                STUDIENGANG_ID,
                student.name,
                student.matrikelnummer,
                student.studienbeginn.isoformat(),
            ),
        )
        for position, ziel in enumerate(student.ziele):
            verbindung.execute(
                "INSERT INTO studienziel VALUES (?, ?, ?, ?, ?, ?)",
                (STUDENT_ID, position, *SqliteStudiumRepository._studienziel_zu_werten(ziel)),
            )
        for position, belegung in enumerate(student.belegungen):
            kuerzel = belegung.modul.kuerzel
            verbindung.execute(
                "INSERT INTO belegung VALUES (?, ?, ?)", (STUDENT_ID, kuerzel, position)
            )
            for versuch in belegung.versuche:
                verbindung.execute(
                    "INSERT INTO pruefungsversuch VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        STUDENT_ID,
                        kuerzel,
                        versuch.versuch_nr,
                        versuch.pruefungsdatum.isoformat(),
                        None if versuch.note is None else str(versuch.note),
                        None if versuch.bestanden is None else int(versuch.bestanden),
                    ),
                )

    @staticmethod
    def _pruefungsleistung_zu_werten(
        leistung: Pruefungsleistung,
    ) -> tuple[str, int, int | None, int | None, int | None]:
        """Bildet eine Prüfungsleistung auf (Form, benotet, Dauer, Phasen, Seiten) ab."""
        # Die Typunterscheidung gehört hierher: Single-Table-Inheritance braucht eine Typspalte.
        match leistung:
            case Klausur():
                return ("klausur", int(leistung.benotet), leistung.dauer_minuten, None, None)
            case Portfolio():
                return ("portfolio", int(leistung.benotet), None, leistung.anzahl_phasen, None)
            case Hausarbeit():
                return ("hausarbeit", int(leistung.benotet), None, None, leistung.seitenumfang)
            case Praesentation():
                return ("praesentation", int(leistung.benotet), leistung.dauer_minuten, None, None)
        raise TypeError(f"Unbekannte Prüfungsleistung: {type(leistung).__name__}")

    @staticmethod
    def _studienziel_zu_werten(ziel: Studienziel) -> tuple[str, str | None, str | None, int | None]:
        """Bildet ein Studienziel auf (Zielart, Datum, Note, Versuche) ab."""
        match ziel:
            case Zeitziel():
                return ("zeitziel", ziel.ziel_datum.isoformat(), None, None)
            case Notenziel():
                return ("notenziel", None, str(ziel.ziel_note), None)
            case Versuchsziel():
                return ("versuchsziel", None, None, ziel.max_versuche_je_modul)
        raise TypeError(f"Unbekanntes Studienziel: {type(ziel).__name__}")

    # ------------------------------------------------------------------ Lesen

    def _studiengang_laden(
        self, verbindung: sqlite3.Connection, studiengang_id: int
    ) -> Studiengang:
        """Baut den Katalog über die Domänenmethoden wieder auf."""
        zeile = verbindung.execute(
            "SELECT * FROM studiengang WHERE id = ?", (studiengang_id,)
        ).fetchone()
        studiengang = Studiengang(
            zeile["bezeichnung"],
            zeile["abschluss"],
            zeile["gesamt_ects"],
            zeile["regelstudienzeit_monate"],
        )
        for semester in verbindung.execute(
            "SELECT nummer FROM semester WHERE studiengang_id = ? ORDER BY nummer",
            (studiengang_id,),
        ):
            studiengang.semester_anlegen(semester["nummer"])
        module = verbindung.execute(
            """
            SELECT m.kuerzel, m.titel, m.ects, s.nummer AS semester_nummer, p.*
            FROM modul m
            JOIN pruefungsleistung p ON p.modul_kuerzel = m.kuerzel
            LEFT JOIN semester s ON s.id = m.semester_id
            WHERE m.studiengang_id = ?
            ORDER BY m.position
            """,
            (studiengang_id,),
        ).fetchall()
        for zeile in module:
            leistung = self._zeile_zu_pruefungsleistung(zeile)
            studiengang.modul_aufnehmen(
                Modul(zeile["kuerzel"], zeile["titel"], zeile["ects"], leistung)
            )
            if zeile["semester_nummer"] is not None:
                studiengang.modul_zuordnen(zeile["kuerzel"], zeile["semester_nummer"])
        return studiengang

    @staticmethod
    def _zeile_zu_pruefungsleistung(zeile: sqlite3.Row) -> Pruefungsleistung:
        """Wandelt eine Zeile der Tabelle `pruefungsleistung` in die passende Unterklasse um.

        Args:
            zeile: Zeile mit `pruefungsform`, `benotet` und den formspezifischen Spalten.

        Returns:
            Klausur, Portfolio, Hausarbeit oder Präsentation.

        Raises:
            ValueError: Bei unbekannter Prüfungsform.
        """
        benotet = bool(zeile["benotet"])
        match zeile["pruefungsform"]:
            case "klausur":
                return Klausur(zeile["dauer_minuten"], benotet)
            case "portfolio":
                return Portfolio(zeile["anzahl_phasen"], benotet)
            case "hausarbeit":
                return Hausarbeit(zeile["seitenumfang"], benotet)
            case "praesentation":
                return Praesentation(zeile["dauer_minuten"], benotet)
        raise ValueError(f"Unbekannte Prüfungsform: {zeile['pruefungsform']}")

    @staticmethod
    def _zeile_zu_studienziel(zeile: sqlite3.Row) -> Studienziel:
        """Wandelt eine Zeile der Tabelle `studienziel` in die passende Unterklasse um."""
        match zeile["zielart"]:
            case "zeitziel":
                return Zeitziel(date.fromisoformat(zeile["ziel_datum"]))
            case "notenziel":
                return Notenziel(Decimal(zeile["ziel_note"]))
            case "versuchsziel":
                return Versuchsziel(zeile["max_versuche_je_modul"])
        raise ValueError(f"Unbekannte Zielart: {zeile['zielart']}")

    @staticmethod
    def _belegungen_laden(verbindung: sqlite3.Connection, student: Student) -> None:
        """Belegt die gespeicherten Module erneut und trägt die Versuche der Reihe nach ein."""
        studiengang = student.studiengang
        for belegung_zeile in verbindung.execute(
            "SELECT modul_kuerzel FROM belegung WHERE student_id = ? ORDER BY position",
            (STUDENT_ID,),
        ).fetchall():
            belegung = student.belegen(studiengang.modul(belegung_zeile["modul_kuerzel"]))
            for versuch in verbindung.execute(
                "SELECT * FROM pruefungsversuch WHERE student_id = ? AND modul_kuerzel = ? "
                "ORDER BY versuch_nr",
                (STUDENT_ID, belegung_zeile["modul_kuerzel"]),
            ):
                pruefungsdatum = date.fromisoformat(versuch["pruefungsdatum"])
                if versuch["note"] is not None:
                    belegung.versuch_eintragen(pruefungsdatum, note=Decimal(versuch["note"]))
                else:
                    bestanden = None if versuch["bestanden"] is None else bool(versuch["bestanden"])
                    belegung.versuch_eintragen(pruefungsdatum, bestanden=bestanden)
