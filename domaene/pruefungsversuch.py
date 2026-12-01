"""Prüfungsversuch als unveränderliches Wertobjekt und die zulässigen IU-Notenstufen."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Self

from domaene.fehler import ValidierungsFehler

#: Zulässige Notenstufen der IU. `Decimal` statt `float`, damit Grenzvergleiche exakt sind
#: (Phase 2, t07: 2.3 - 0.2 ergibt mit float 2.0999999999999996).
NOTENSTUFEN: tuple[Decimal, ...] = tuple(
    Decimal(n)
    for n in ("1.0", "1.3", "1.7", "2.0", "2.3", "2.7", "3.0", "3.3", "3.7", "4.0", "5.0")
)

#: Schlechteste Note, mit der eine Prüfung bestanden ist.
BESTEHENSGRENZE = Decimal("4.0")


@dataclass(frozen=True, slots=True)
class Pruefungsversuch:
    """Ein Versuch einer Prüfung mit optionalem Ergebnis.

    UML: «dataclass, frozen»; Teil der Komposition Belegung ◆ 0..3 Pruefungsversuch {ordered}.
    Erzeugt wird ein Versuch über die Fabrikmethoden `benotet()` oder `unbenotet()`, die die
    Regeln für das Ergebnis kennen. Weil die Instanz unveränderlich ist, entsteht beim
    Nachtragen eines Ergebnisses ein neues Objekt.

    Zulässige Zustände:
        * offen: `note is None and bestanden is None`
        * benotet mit Ergebnis: Note gesetzt, `bestanden == (note <= BESTEHENSGRENZE)`
        * unbenotet mit Ergebnis: keine Note, `bestanden` ist `True` oder `False`

    Attributes:
        versuch_nr: Laufende Nummer des Versuchs ab 1.
        pruefungsdatum: Prüfungstermin, beim Portfolio das Abgabedatum.
        note: Note als IU-Notenstufe oder `None`.
        bestanden: Ergebnis oder `None`, solange kein Ergebnis vorliegt.
    """

    versuch_nr: int
    pruefungsdatum: date
    note: Decimal | None = None
    bestanden: bool | None = None

    def __post_init__(self) -> None:
        """Verhindert widersprüchliche oder ungültige Kombinationen.

        Raises:
            ValidierungsFehler: Bei ungültiger Nummer, ungültigem Datum, unzulässiger Note oder
                wenn `bestanden` nicht zur Note passt.
        """
        if isinstance(self.versuch_nr, bool) or not isinstance(self.versuch_nr, int):
            raise ValidierungsFehler("Die Versuchsnummer muss eine ganze Zahl sein.")
        if self.versuch_nr < 1:
            raise ValidierungsFehler("Die Versuchsnummer beginnt bei 1.")
        if not isinstance(self.pruefungsdatum, date):
            raise ValidierungsFehler("Der Prüfungstermin muss ein Datum sein.")
        if self.bestanden is not None and not isinstance(self.bestanden, bool):
            raise ValidierungsFehler("„bestanden“ muss wahr, falsch oder leer sein.")
        if self.note is None:
            return
        if not isinstance(self.note, Decimal) or self.note not in NOTENSTUFEN:
            raise ValidierungsFehler(
                f"Unzulässige Note {self.note}; erlaubt sind die IU-Notenstufen 1,0 bis 5,0."
            )
        if self.bestanden is not (self.note <= BESTEHENSGRENZE):
            raise ValidierungsFehler(
                "„bestanden“ muss sich bei benoteten Versuchen aus der Note ergeben."
            )

    @classmethod
    def benotet(cls, versuch_nr: int, pruefungsdatum: date, note: Decimal | None = None) -> Self:
        """Erzeugt einen Versuch eines benoteten Moduls.

        Args:
            versuch_nr: Laufende Nummer des Versuchs.
            pruefungsdatum: Prüfungstermin bzw. Abgabedatum.
            note: Note oder `None`, solange kein Ergebnis vorliegt.

        Returns:
            Den Versuch; `bestanden` folgt aus der Note (Note ≤ 4,0).

        Raises:
            ValidierungsFehler: Bei unzulässiger Note oder Nummer.
        """
        bestanden = None if note is None else note <= BESTEHENSGRENZE
        return cls(versuch_nr, pruefungsdatum, note, bestanden)

    @classmethod
    def unbenotet(
        cls, versuch_nr: int, pruefungsdatum: date, bestanden: bool | None = None
    ) -> Self:
        """Erzeugt einen Versuch eines unbenoteten Moduls (nur bestanden / nicht bestanden).

        Args:
            versuch_nr: Laufende Nummer des Versuchs.
            pruefungsdatum: Prüfungstermin bzw. Abgabedatum.
            bestanden: Ergebnis oder `None`, solange kein Ergebnis vorliegt.

        Returns:
            Den Versuch ohne Note.

        Raises:
            ValidierungsFehler: Bei ungültigen Angaben.
        """
        return cls(versuch_nr, pruefungsdatum, None, bestanden)

    def ist_offen(self) -> bool:
        """Gibt an, ob für den Versuch noch kein Ergebnis eingetragen ist.

        Returns:
            `True`, wenn weder Note noch `bestanden` gesetzt sind.
        """
        return self.bestanden is None
