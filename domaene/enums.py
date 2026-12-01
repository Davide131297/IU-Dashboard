"""Aufzählungstypen der Domäne.

Die Werte sind zugleich die Anzeigetexte, damit das UI keine eigene Zuordnung pflegen muss.
"""

from enum import Enum


class ModulStatus(Enum):
    """Status eines Moduls aus Sicht des Studenten; wird nie gespeichert, sondern abgeleitet.

    UML: Enum `ModulStatus`. `OFFEN` heißt „nicht belegt“, die übrigen Werte leitet
    `Belegung.status_ermitteln()` aus den Prüfungsversuchen ab.
    """

    OFFEN = "offen"
    IN_BEARBEITUNG = "in Bearbeitung"
    BESTANDEN = "bestanden"
    NICHT_BESTANDEN = "nicht bestanden"


class Ampelstatus(Enum):
    """Bewertung eines Studienziels.

    UML: Enum `Ampelstatus`. `GRAU` bedeutet „nicht bewertbar“, weil Daten fehlen; das ist
    bewusst keine Zielverfehlung.
    """

    GRUEN = "im Ziel"
    GELB = "knapp"
    ROT = "gefährdet"
    GRAU = "nicht bewertbar"
