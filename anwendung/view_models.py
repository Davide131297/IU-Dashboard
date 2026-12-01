"""Unveränderliche Datencontainer, die die Oberfläche fertig berechnet erhält.

Die Oberfläche rechnet nichts: Alle Werte für die Bereiche A–G und für die Formulare der
Erfassung entstehen in den Services.
"""

from dataclasses import dataclass
from datetime import date

from domaene.enums import ModulStatus
from domaene.studienziel import Zielauswertung


@dataclass(frozen=True, slots=True)
class ModulZeile:
    """Ein Modul in der Semesterübersicht (F) oder der Tabelle der aktuellen Module (G).

    Attributes:
        kuerzel: Modulkürzel.
        titel: Modultitel.
        pruefungsform: Beschreibung der Prüfungsleistung, z. B. „Klausur, 90 Min.“.
        ects: Leistungspunkte.
        versuch: Versuch als Text „x/3“, „–“ wenn nicht belegt.
        status: Modulstatus am Stichtag.
    """

    kuerzel: str
    titel: str
    pruefungsform: str
    ects: int
    versuch: str
    status: ModulStatus


@dataclass(frozen=True, slots=True)
class SemesterSpalte:
    """Eine Spalte der Semesterübersicht (F).

    Attributes:
        nummer: Semesternummer oder `None` für Module ohne Semester (Entscheidung E26).
        module: Module der Spalte in Katalogreihenfolge.
    """

    nummer: int | None
    module: tuple[ModulZeile, ...]

    @property
    def bezeichnung(self) -> str:
        """Spaltenüberschrift, z. B. „Semester 3“ oder „ohne Semester“."""
        return "ohne Semester" if self.nummer is None else f"Semester {self.nummer}"


@dataclass(frozen=True, slots=True)
class DashboardViewModel:
    """Alle Werte des Dashboards zu einem Stichtag.

    UML: «dataclass, frozen»; die Diagrammreihen für D und E stecken in den Zielauswertungen
    (`Zielauswertung.verlauf`, Entscheidung E22) statt in eigenen Feldern.

    Attributes:
        kopfzeile: Name und Studiengang.
        stichtag: Stand-Datum der Auswertung.
        zielkacheln: Eine Auswertung je Studienziel (A–C, Diagramme D und E).
        semesterspalten: Semesterübersicht (F).
        aktuelle_module: Belegte, nicht bestandene Module (G).
    """

    kopfzeile: str
    stichtag: date
    zielkacheln: tuple[Zielauswertung, ...]
    semesterspalten: tuple[SemesterSpalte, ...]
    aktuelle_module: tuple[ModulZeile, ...]


@dataclass(frozen=True, slots=True)
class ModulAuswahl:
    """Ein Modul als Auswahl in einem Erfassungsformular.

    Attributes:
        kuerzel: Modulkürzel.
        titel: Modultitel.
        benotet: Ob das Formular ein Notenfeld (sonst „bestanden / nicht bestanden“) zeigt.
        naechster_versuch: Nummer des nächsten bzw. offenen Versuchs, `None` wenn keiner möglich.
    """

    kuerzel: str
    titel: str
    benotet: bool
    naechster_versuch: int | None

    @property
    def anzeige(self) -> str:
        """Text für Auswahllisten, z. B. „SWE101 – Mathematik“."""
        return f"{self.kuerzel} – {self.titel}"


@dataclass(frozen=True, slots=True)
class Erfassungsdaten:
    """Auswahllisten der Erfassungsformulare (Entscheidung E25).

    Attributes:
        belegbar: Module des Studiengangs, die noch nicht belegt sind.
        versuch_moeglich: Belegte Module, für die ein neuer Versuch eingetragen werden kann.
        ergebnis_offen: Belegte Module, deren letzter Versuch noch kein Ergebnis hat.
    """

    belegbar: tuple[ModulAuswahl, ...]
    versuch_moeglich: tuple[ModulAuswahl, ...]
    ergebnis_offen: tuple[ModulAuswahl, ...]
