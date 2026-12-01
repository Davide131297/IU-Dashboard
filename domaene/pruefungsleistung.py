"""Prüfungsleistungen eines Moduls: abstrakte Oberklasse und vier Prüfungsformen."""

from abc import ABC, abstractmethod

from domaene.fehler import ValidierungsFehler


def _positive_ganzzahl(wert: int, bezeichnung: str) -> int:
    """Prüft, dass `wert` eine positive ganze Zahl ist, und gibt ihn zurück."""
    if isinstance(wert, bool) or not isinstance(wert, int) or wert <= 0:
        raise ValidierungsFehler(f"{bezeichnung} muss eine positive ganze Zahl sein.")
    return wert


class Pruefungsleistung(ABC):
    """Abstrakte Prüfungsleistung eines Moduls.

    UML: abstrakte Klasse, Teil der Komposition Modul ◆ 1 Pruefungsleistung. Es gibt keine
    Prüfung „an sich“, nur konkrete Formen; `beschreibung()` ist abstrakt und wird polymorph
    überschrieben. `benotet` entscheidet, ob Versuche eine Note oder nur „bestanden“ tragen.
    """

    def __init__(self, benotet: bool = True) -> None:
        """Legt fest, ob die Prüfungsleistung benotet ist.

        Args:
            benotet: `True` für Notenstufen, `False` für bestanden / nicht bestanden.

        Raises:
            ValidierungsFehler: Wenn `benotet` kein Wahrheitswert ist.
        """
        if not isinstance(benotet, bool):
            raise ValidierungsFehler("„benotet“ muss wahr oder falsch sein.")
        self._benotet = benotet

    @property
    def benotet(self) -> bool:
        """Ob Versuche dieser Prüfungsleistung eine Note erhalten."""
        return self._benotet

    @abstractmethod
    def beschreibung(self) -> str:
        """Liefert eine kurze Beschreibung der Prüfungsform für die Anzeige.

        Returns:
            Text wie „Klausur, 90 Min.“.
        """

    def _mit_bewertungsart(self, text: str) -> str:
        """Ergänzt die Beschreibung um den Hinweis „unbenotet“, falls zutreffend."""
        return text if self._benotet else f"{text}, unbenotet"


class Klausur(Pruefungsleistung):
    """Schriftliche Klausur mit fester Dauer (UML: Unterklasse von Pruefungsleistung)."""

    def __init__(self, dauer_minuten: int, benotet: bool = True) -> None:
        """Erzeugt eine Klausur.

        Args:
            dauer_minuten: Bearbeitungszeit in Minuten.
            benotet: Ob die Klausur benotet ist.

        Raises:
            ValidierungsFehler: Bei nicht positiver Dauer.
        """
        super().__init__(benotet)
        self._dauer_minuten = _positive_ganzzahl(dauer_minuten, "Die Klausurdauer")

    @property
    def dauer_minuten(self) -> int:
        """Bearbeitungszeit in Minuten."""
        return self._dauer_minuten

    def beschreibung(self) -> str:
        """Liefert z. B. „Klausur, 90 Min.“."""
        return self._mit_bewertungsart(f"Klausur, {self._dauer_minuten} Min.")


class Portfolio(Pruefungsleistung):
    """Portfolio in mehreren Phasen (UML: Unterklasse von Pruefungsleistung)."""

    def __init__(self, anzahl_phasen: int, benotet: bool = True) -> None:
        """Erzeugt ein Portfolio.

        Args:
            anzahl_phasen: Anzahl der Phasen.
            benotet: Ob das Portfolio benotet ist.

        Raises:
            ValidierungsFehler: Bei nicht positiver Phasenzahl.
        """
        super().__init__(benotet)
        self._anzahl_phasen = _positive_ganzzahl(anzahl_phasen, "Die Anzahl der Phasen")

    @property
    def anzahl_phasen(self) -> int:
        """Anzahl der Phasen."""
        return self._anzahl_phasen

    def beschreibung(self) -> str:
        """Liefert z. B. „Portfolio, 3 Phasen“."""
        return self._mit_bewertungsart(f"Portfolio, {self._anzahl_phasen} Phasen")


class Hausarbeit(Pruefungsleistung):
    """Schriftliche Hausarbeit mit Seitenumfang (UML: Unterklasse von Pruefungsleistung)."""

    def __init__(self, seitenumfang: int, benotet: bool = True) -> None:
        """Erzeugt eine Hausarbeit.

        Args:
            seitenumfang: Geforderter Umfang in Seiten.
            benotet: Ob die Hausarbeit benotet ist.

        Raises:
            ValidierungsFehler: Bei nicht positivem Umfang.
        """
        super().__init__(benotet)
        self._seitenumfang = _positive_ganzzahl(seitenumfang, "Der Seitenumfang")

    @property
    def seitenumfang(self) -> int:
        """Geforderter Umfang in Seiten."""
        return self._seitenumfang

    def beschreibung(self) -> str:
        """Liefert z. B. „Hausarbeit, 15 Seiten“."""
        return self._mit_bewertungsart(f"Hausarbeit, {self._seitenumfang} Seiten")


class Praesentation(Pruefungsleistung):
    """Mündliche Präsentation mit fester Dauer (Unterklasse von Pruefungsleistung, E34).

    Deckt IU-Prüfungsformen wie Fachpräsentation, Projektpräsentation und Kolloquium ab.
    """

    def __init__(self, dauer_minuten: int, benotet: bool = True) -> None:
        """Erzeugt eine Präsentation.

        Args:
            dauer_minuten: Dauer des Vortrags in Minuten.
            benotet: Ob die Präsentation benotet ist.

        Raises:
            ValidierungsFehler: Bei nicht positiver Dauer.
        """
        super().__init__(benotet)
        self._dauer_minuten = _positive_ganzzahl(dauer_minuten, "Die Präsentationsdauer")

    @property
    def dauer_minuten(self) -> int:
        """Dauer des Vortrags in Minuten."""
        return self._dauer_minuten

    def beschreibung(self) -> str:
        """Liefert z. B. „Präsentation, 20 Min.“."""
        return self._mit_bewertungsart(f"Präsentation, {self._dauer_minuten} Min.")
