"""Modul des Studiengangkatalogs."""

from domaene.fehler import ValidierungsFehler
from domaene.pruefungsleistung import Pruefungsleistung


class Modul:
    """Katalogeintrag eines Moduls ohne persönliche Daten.

    UML: Teil der Komposition Studiengang ◆ 1..* Modul {kuerzel eindeutig}; besitzt selbst genau
    eine Pruefungsleistung (Komposition Modul ◆ 1 Pruefungsleistung). Die Pflichtbeziehung wird
    im Konstruktor geprüft, weil Type Hints zur Laufzeit nichts erzwingen.
    """

    def __init__(
        self, kuerzel: str, titel: str, ects: int, pruefungsleistung: Pruefungsleistung
    ) -> None:
        """Erzeugt ein Modul.

        Args:
            kuerzel: Eindeutiges Modulkürzel im Studiengang.
            titel: Modultitel.
            ects: Leistungspunkte, größer als 0.
            pruefungsleistung: Die einzige Prüfungsleistung des Moduls; das Modul wird ihr
                Eigentümer.

        Raises:
            ValidierungsFehler: Bei leerem Kürzel oder Titel, ECTS ≤ 0 oder fehlender
                Prüfungsleistung.
        """
        if not isinstance(kuerzel, str) or not kuerzel.strip():
            raise ValidierungsFehler("Ein Modul braucht ein Kürzel.")
        if not isinstance(titel, str) or not titel.strip():
            raise ValidierungsFehler("Ein Modul braucht einen Titel.")
        if isinstance(ects, bool) or not isinstance(ects, int) or ects <= 0:
            raise ValidierungsFehler("Die ECTS eines Moduls müssen eine positive ganze Zahl sein.")
        if not isinstance(pruefungsleistung, Pruefungsleistung):
            raise ValidierungsFehler("Ein Modul hat genau eine Prüfungsleistung.")
        self._kuerzel = kuerzel.strip()
        self._titel = titel.strip()
        self._ects = ects
        self._pruefungsleistung = pruefungsleistung

    @property
    def kuerzel(self) -> str:
        """Eindeutiges Modulkürzel."""
        return self._kuerzel

    @property
    def titel(self) -> str:
        """Modultitel."""
        return self._titel

    @property
    def ects(self) -> int:
        """Leistungspunkte des Moduls."""
        return self._ects

    @property
    def pruefungsleistung(self) -> Pruefungsleistung:
        """Die Prüfungsleistung des Moduls."""
        return self._pruefungsleistung

    def __repr__(self) -> str:
        """Kurzdarstellung für Fehlersuche und Testausgaben."""
        return f"Modul({self._kuerzel!r}, {self._titel!r}, {self._ects} ECTS)"
