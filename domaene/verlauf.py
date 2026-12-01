"""Diagrammreihen, die jedes Studienziel polymorph zu seiner Auswertung liefert (Entscheidung E22).

Die Typen beschreiben, was eine Reihe bedeutet, nicht wie sie aussieht; die Darstellung legt
erst die `DiagrammFabrik` im UI fest. Werte bleiben `Decimal`, damit die Domäne nie mit `float`
rechnet.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


class Reihenart(Enum):
    """Fachliche Bedeutung einer Verlaufsreihe."""

    IST = "Ist"
    SOLL = "Soll"
    PROGNOSE = "Prognose"
    EINZELWERT = "Einzelwert"
    ZIEL = "Ziel"


@dataclass(frozen=True, slots=True)
class Verlaufspunkt:
    """Ein Wert zu einem Datum.

    Attributes:
        datum: Datum des Werts.
        wert: Exakter Wert, z. B. kumulierte ECTS oder eine Note.
    """

    datum: date
    wert: Decimal


@dataclass(frozen=True, slots=True)
class Verlaufsreihe:
    """Eine benannte Reihe von Verlaufspunkten.

    Attributes:
        art: Fachliche Bedeutung der Reihe.
        bezeichnung: Legendentext, z. B. „Ist-ECTS“.
        punkte: Punkte in zeitlicher Reihenfolge.
    """

    art: Reihenart
    bezeichnung: str
    punkte: tuple[Verlaufspunkt, ...]


@dataclass(frozen=True, slots=True)
class Verlauf:
    """Alle Reihen eines Zieldiagramms.

    Attributes:
        einheit: Beschriftung der Werteachse, z. B. „ECTS“ oder „Note“.
        reihen: Die Reihen des Diagramms.
    """

    einheit: str
    reihen: tuple[Verlaufsreihe, ...]
