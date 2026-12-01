"""Belegung: persönlicher Studienverlauf eines Studenten in einem Modul."""

from datetime import date
from decimal import Decimal
from typing import ClassVar

from domaene.enums import ModulStatus
from domaene.fehler import ValidierungsFehler, VersuchslimitErreicht
from domaene.modul import Modul
from domaene.pruefungsversuch import Pruefungsversuch


class Belegung:
    """Belegung eines Moduls durch den Studenten mit bis zu drei Prüfungsversuchen.

    UML: Komposition Student ◆ 0..* Belegung: Belegungen entstehen ausschließlich über
    `Student.belegen()`. Assoziation Belegung → genau 1 Modul. Komposition
    Belegung ◆ 0..3 Pruefungsversuch {ordered}: Versuche entstehen nur über
    `versuch_eintragen()` und liegen in einer Liste, deren Reihenfolge die zeitliche ist.

    Status, gültige Note und Bestehensdatum werden nie gespeichert, sondern aus den Versuchen
    abgeleitet. Die abgeleiteten Methoden nehmen einen optionalen Stichtag und berücksichtigen dann
    nur Versuche mit `pruefungsdatum <= stichtag`; `None` heißt „alle Versuche“ (Entscheidung E11).
    Die Erfassungsmethoden prüfen dagegen immer den vollständigen Verlauf.
    """

    #: Höchstzahl der Prüfungsversuche je Modul laut Prüfungsordnung.
    MAX_VERSUCHE: ClassVar[int] = 3

    def __init__(self, modul: Modul) -> None:
        """Erzeugt eine Belegung ohne Versuche; vorgesehen ist `Student.belegen()`.

        Args:
            modul: Das belegte Modul (Pflichtbeziehung).

        Raises:
            ValidierungsFehler: Wenn kein Modul übergeben wird.
        """
        if not isinstance(modul, Modul):
            raise ValidierungsFehler("Eine Belegung betrifft genau ein Modul.")
        self._modul = modul
        self._versuche: list[Pruefungsversuch] = []

    @property
    def modul(self) -> Modul:
        """Das belegte Modul."""
        return self._modul

    @property
    def versuche(self) -> tuple[Pruefungsversuch, ...]:
        """Alle Prüfungsversuche in zeitlicher Reihenfolge (Kopie)."""
        return tuple(self._versuche)

    def versuche_bis(self, stichtag: date | None = None) -> tuple[Pruefungsversuch, ...]:
        """Liefert die Versuche, die am Stichtag bereits stattgefunden haben.

        Args:
            stichtag: Stichtag oder `None` für alle Versuche.

        Returns:
            Versuche mit `pruefungsdatum <= stichtag` in zeitlicher Reihenfolge.
        """
        if stichtag is None:
            return tuple(self._versuche)
        return tuple(v for v in self._versuche if v.pruefungsdatum <= stichtag)

    def versuch_eintragen(
        self, pruefungsdatum: date, note: Decimal | None = None, bestanden: bool | None = None
    ) -> Pruefungsversuch:
        """Trägt einen neuen Prüfungsversuch ein, mit oder ohne Ergebnis.

        Die passende Fabrikmethode wählt die Prüfungsleistung des Moduls: benotete Module
        erhalten nur eine Note, unbenotete nur `bestanden`.

        Args:
            pruefungsdatum: Prüfungstermin, beim Portfolio das Abgabedatum.
            note: Note bei benoteten Modulen, sonst `None`.
            bestanden: Ergebnis bei unbenoteten Modulen, sonst `None`.

        Returns:
            Den eingetragenen Versuch.

        Raises:
            ValidierungsFehler: Wenn das Modul bereits bestanden ist, der vorige Versuch noch
                kein Ergebnis hat, der Termin vor dem vorigen liegt oder das Ergebnis nicht zur
                Prüfungsleistung passt.
            VersuchslimitErreicht: Wenn bereits `MAX_VERSUCHE` Versuche eingetragen sind.
        """
        if not isinstance(pruefungsdatum, date):
            raise ValidierungsFehler("Der Prüfungstermin muss ein Datum sein.")
        if self.status_ermitteln() is ModulStatus.BESTANDEN:
            raise ValidierungsFehler(f"{self._modul.kuerzel} ist bereits bestanden.")
        if self._versuche and self._versuche[-1].ist_offen():
            raise ValidierungsFehler(
                f"Für {self._modul.kuerzel} fehlt noch das Ergebnis des "
                f"{self._versuche[-1].versuch_nr}. Versuchs."
            )
        if len(self._versuche) >= self.MAX_VERSUCHE:
            raise VersuchslimitErreicht(
                f"Für {self._modul.kuerzel} sind höchstens {self.MAX_VERSUCHE} Versuche erlaubt."
            )
        if self._versuche and pruefungsdatum < self._versuche[-1].pruefungsdatum:
            raise ValidierungsFehler(
                "Der Prüfungstermin darf nicht vor dem Termin des vorigen Versuchs liegen."
            )
        versuch = self._versuch_erzeugen(len(self._versuche) + 1, pruefungsdatum, note, bestanden)
        self._versuche.append(versuch)
        return versuch

    def ergebnis_nachtragen(
        self, note: Decimal | None = None, bestanden: bool | None = None
    ) -> None:
        """Trägt das Ergebnis des letzten, noch offenen Versuchs nach.

        Weil ein neuer Versuch das Ergebnis des vorigen voraussetzt, gibt es höchstens einen
        offenen Versuch; eine Versuchsnummer ist deshalb nicht nötig. Der Versuch ist
        unveränderlich und wird durch eine neue Instanz ersetzt.

        Args:
            note: Note bei benoteten Modulen.
            bestanden: Ergebnis bei unbenoteten Modulen.

        Raises:
            ValidierungsFehler: Wenn der letzte Versuch nicht offen ist, kein Ergebnis angegeben
                wird oder es nicht zur Prüfungsleistung passt.
        """
        if not self._versuche or not self._versuche[-1].ist_offen():
            raise ValidierungsFehler(f"Für {self._modul.kuerzel} gibt es keinen offenen Versuch.")
        if note is None and bestanden is None:
            raise ValidierungsFehler("Bitte ein Ergebnis angeben.")
        letzter = self._versuche[-1]
        self._versuche[-1] = self._versuch_erzeugen(
            letzter.versuch_nr, letzter.pruefungsdatum, note, bestanden
        )

    def gueltige_note_ermitteln(self, stichtag: date | None = None) -> Decimal | None:
        """Ermittelt die Note des bestandenen benoteten Versuchs.

        Args:
            stichtag: Nur Versuche bis zu diesem Tag berücksichtigen; `None` für alle.

        Returns:
            Die gültige Note oder `None`, wenn es keinen bestandenen benoteten Versuch gibt.
        """
        for versuch in self.versuche_bis(stichtag):
            if versuch.bestanden and versuch.note is not None:
                return versuch.note
        return None

    def status_ermitteln(self, stichtag: date | None = None) -> ModulStatus:
        """Leitet den Modulstatus aus den Versuchen ab.

        Args:
            stichtag: Nur Versuche bis zu diesem Tag berücksichtigen; `None` für alle.

        Returns:
            `BESTANDEN`, wenn ein Versuch bestanden ist; `NICHT_BESTANDEN`, wenn der letzte
            Versuch nicht bestanden ist; sonst (kein oder offener Versuch) `IN_BEARBEITUNG`.
        """
        versuche = self.versuche_bis(stichtag)
        if any(v.bestanden for v in versuche):
            return ModulStatus.BESTANDEN
        if versuche and versuche[-1].bestanden is False:
            return ModulStatus.NICHT_BESTANDEN
        return ModulStatus.IN_BEARBEITUNG

    def bestanden_am(self, stichtag: date | None = None) -> date | None:
        """Liefert den Prüfungstermin des bestandenen Versuchs.

        Zu diesem Datum werden die ECTS des Moduls gezählt (Entscheidung E06).

        Args:
            stichtag: Nur Versuche bis zu diesem Tag berücksichtigen; `None` für alle.

        Returns:
            Das Datum oder `None`, wenn das Modul (noch) nicht bestanden ist.
        """
        for versuch in self.versuche_bis(stichtag):
            if versuch.bestanden:
                return versuch.pruefungsdatum
        return None

    def naechster_versuch(self, stichtag: date | None = None) -> int | None:
        """Ermittelt die Nummer des nächsten (oder laufenden) Versuchs.

        Args:
            stichtag: Nur Versuche bis zu diesem Tag berücksichtigen; `None` für alle.

        Returns:
            `None`, wenn bestanden oder alle Versuche verbraucht; bei offenem Versuch dessen
            Nummer; sonst Anzahl der Versuche + 1.
        """
        versuche = self.versuche_bis(stichtag)
        if any(v.bestanden for v in versuche):
            return None
        if versuche and versuche[-1].ist_offen():
            return versuche[-1].versuch_nr
        if len(versuche) >= self.MAX_VERSUCHE:
            return None
        return len(versuche) + 1

    def _versuch_erzeugen(
        self, versuch_nr: int, pruefungsdatum: date, note: Decimal | None, bestanden: bool | None
    ) -> Pruefungsversuch:
        """Wählt anhand der Prüfungsleistung die passende Fabrikmethode."""
        if self._modul.pruefungsleistung.benotet:
            if bestanden is not None:
                raise ValidierungsFehler(
                    f"{self._modul.kuerzel} ist benotet: Bitte nur die Note angeben, "
                    "„bestanden“ ergibt sich daraus."
                )
            return Pruefungsversuch.benotet(versuch_nr, pruefungsdatum, note)
        if note is not None:
            raise ValidierungsFehler(
                f"{self._modul.kuerzel} ist unbenotet: Bitte nur „bestanden“ oder "
                "„nicht bestanden“ angeben."
            )
        return Pruefungsversuch.unbenotet(versuch_nr, pruefungsdatum, bestanden)

    def __repr__(self) -> str:
        """Kurzdarstellung für Fehlersuche und Testausgaben."""
        return f"Belegung({self._modul.kuerzel!r}, {len(self._versuche)} Versuche)"
