"""Studienziele Z1–Z3 mit ihrer Ampellogik und das Wertobjekt `Zielauswertung`.

Die Regeln der Ampel liegen hier in den Zielklassen, nicht im Service und nicht im UI. Jedes
Ziel wertet sich selbst aus (Polymorphie); der Aufrufer kennt den konkreten Zieltyp nicht.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING

from domaene import kennzahlen
from domaene.belegung import Belegung
from domaene.enums import Ampelstatus
from domaene.fehler import ValidierungsFehler
from domaene.pruefungsversuch import BESTEHENSGRENZE
from domaene.verlauf import Reihenart, Verlauf, Verlaufspunkt, Verlaufsreihe

if TYPE_CHECKING:
    from domaene.student import Student

#: Abstand zum Zielwert, ab dem Z2 GRÜN statt GELB ist.
NOTEN_PUFFER = Decimal("0.2")

#: Untere Grenze für den benötigten Durchschnitt; darunter ist Z2 nicht mehr erreichbar.
BESTE_NOTE = Decimal("1.0")

#: Toleranz für Z1: bis zu so vielen Monaten nach dem Zieldatum ist die Ampel GELB.
TOLERANZ_MONATE = 3

#: Anzeigeformat für Kalenderdaten.
DATUMSFORMAT = "%d.%m.%Y"


def _dezimal(wert: Decimal, stellen: int = 2, rundung: str = ROUND_CEILING) -> str:
    """Formatiert eine Zahl mit deutschem Dezimalkomma.

    Der Durchschnitt wird aufgerundet angezeigt, der benötigte Durchschnitt abgerundet. So passt
    die Anzeige immer zur Ampel: Ein Ø knapp über 2,0 erscheint nie als „2,00“.
    """
    gerundet = wert.quantize(Decimal(1).scaleb(-stellen), rounding=rundung)
    return f"{gerundet:f}".replace(".", ",")


def _anzahl(anzahl: int, einzahl: str, mehrzahl: str) -> str:
    """Formatiert eine Anzahl mit passendem Substantiv („1 Modul“, „2 Module“)."""
    return f"{anzahl} {einzahl if anzahl == 1 else mehrzahl}"


@dataclass(frozen=True, slots=True)
class Zielauswertung:
    """Ergebnis der Auswertung eines Ziels für eine Kachel des Dashboards.

    UML: «dataclass, frozen»; ergänzt um `abweichung`, `details` (Entscheidung E12) und
    `verlauf` (Entscheidung E22).

    Attributes:
        titel: Titel der Kachel, z. B. „Z1 Studiendauer“.
        kennzahl: Große Kennzahl als Text, „–“ wenn nicht berechenbar.
        zielwert: Zielwert als Text.
        abweichung: Abstand zum Ziel als Text oder `None`.
        hinweis: Erklärung zur Kennzahl oder zum Ampelzustand.
        details: Zusatzkennzahlen der Kachel.
        ampel: Ampelzustand.
        verlauf: Diagrammreihen des Ziels oder `None`, wenn das Ziel kein Diagramm hat.
    """

    titel: str
    kennzahl: str
    zielwert: str
    abweichung: str | None
    hinweis: str | None
    details: tuple[str, ...]
    ampel: Ampelstatus
    verlauf: Verlauf | None = None


class Studienziel(ABC):
    """Abstraktes Studienziel.

    UML: abstrakte Klasse, Teil der Komposition Student ◆ 1..* Studienziel; «create» für
    `Zielauswertung`, «use» für `kennzahlen`. Ein neues Ziel bedeutet nur eine neue Unterklasse.
    """

    @abstractmethod
    def auswerten(self, student: Student, stichtag: date) -> Zielauswertung:
        """Wertet das Ziel für einen Studenten zum Stichtag aus.

        Args:
            student: Der Student mit Katalog und Belegungen.
            stichtag: Stand-Datum der Auswertung.

        Returns:
            Kennzahl, Zielwert, Abweichung, Hinweis, Details, Ampel und Diagrammreihen.
        """


class Zeitziel(Studienziel):
    """Z1 Studiendauer: Abschluss bis zum Zieldatum.

    Kennzahl ist das prognostizierte Abschlussdatum aus dem ECTS-Tempo. Ampel: GRÜN bei
    Prognose ≤ Zieldatum, GELB bis 3 Monate darüber, sonst ROT. Ohne Tempo gibt es keine
    Prognose: GRAU im ersten Studienjahr vor der ersten bestandenen Prüfung, sonst ROT.
    """

    TITEL = "Z1 Studiendauer"

    def __init__(self, ziel_datum: date) -> None:
        """Erzeugt das Zeitziel.

        Args:
            ziel_datum: Geplanter Abschluss.

        Raises:
            ValidierungsFehler: Wenn kein Datum übergeben wird.
        """
        if not isinstance(ziel_datum, date):
            raise ValidierungsFehler("Das Zieldatum muss ein Datum sein.")
        self._ziel_datum = ziel_datum

    @property
    def ziel_datum(self) -> date:
        """Geplanter Abschluss."""
        return self._ziel_datum

    def auswerten(self, student: Student, stichtag: date) -> Zielauswertung:
        """Wertet Z1 aus (siehe Klassenbeschreibung)."""
        belegungen = student.belegungen
        gesamt = student.studiengang.gesamt_ects
        ist = kennzahlen.erreichte_ects(belegungen, stichtag)
        soll = kennzahlen.soll_ects(gesamt, student.studienbeginn, self._ziel_datum, stichtag)
        offen = max(gesamt - ist, 0)
        tempo = kennzahlen.ects_tempo(belegungen, student.studienbeginn, stichtag)
        details = (
            f"Ist: {ist} von {gesamt} ECTS",
            f"Soll am Stand-Datum: {soll} ECTS",
            f"Tempo: {_dezimal(tempo)} ECTS/Monat",
        )
        if offen == 0:
            prognose = kennzahlen.letztes_bestanden_am(belegungen, stichtag)
            hinweis = "Alle ECTS erreicht; Datum der letzten bestandenen Prüfung"
        else:
            prognose = kennzahlen.prognose_abschluss(offen, tempo, stichtag)
            hinweis = f"Prognostizierter Abschluss bei {_dezimal(tempo)} ECTS/Monat"
        verlauf = self._verlauf(student, stichtag, ist, prognose if offen else None)
        if prognose is None:
            return self._ohne_prognose(student, stichtag, ist, details, verlauf)
        return Zielauswertung(
            titel=self.TITEL,
            kennzahl=prognose.strftime(DATUMSFORMAT),
            zielwert=f"Abschluss bis {self._ziel_datum.strftime(DATUMSFORMAT)}",
            abweichung=self._abweichung(prognose),
            hinweis=hinweis,
            details=details,
            ampel=self._ampel(prognose),
            verlauf=verlauf,
        )

    def _ohne_prognose(
        self,
        student: Student,
        stichtag: date,
        ist: int,
        details: tuple[str, ...],
        verlauf: Verlauf,
    ) -> Zielauswertung:
        """Auswertung bei ECTS-Tempo 0: GRAU im ersten Studienjahr ohne Ergebnis, sonst ROT."""
        erstes_jahr = (
            kennzahlen.monate_zwischen(student.studienbeginn, stichtag)
            < kennzahlen.TEMPO_FENSTER_MONATE
        )
        if ist == 0 and erstes_jahr:
            ampel, hinweis = Ampelstatus.GRAU, "Prognose ab der ersten bestandenen Prüfung"
        else:
            ampel, hinweis = (
                Ampelstatus.ROT,
                "Keine Prognose: kein Fortschritt in den letzten 12 Monaten",
            )
        return Zielauswertung(
            titel=self.TITEL,
            kennzahl="–",
            zielwert=f"Abschluss bis {self._ziel_datum.strftime(DATUMSFORMAT)}",
            abweichung=None,
            hinweis=hinweis,
            details=details,
            ampel=ampel,
            verlauf=verlauf,
        )

    def _ampel(self, prognose: date) -> Ampelstatus:
        """GRÜN bis zum Zieldatum, GELB bis 3 Monate darüber, sonst ROT."""
        if prognose <= self._ziel_datum:
            return Ampelstatus.GRUEN
        if prognose <= kennzahlen.monate_addieren(self._ziel_datum, TOLERANZ_MONATE):
            return Ampelstatus.GELB
        return Ampelstatus.ROT

    def _abweichung(self, prognose: date) -> str:
        """Abstand der Prognose zum Zieldatum in Tagen."""
        tage = (prognose - self._ziel_datum).days
        if tage > 0:
            return f"{_anzahl(tage, 'Tag', 'Tage')} nach dem Zieldatum"
        if tage < 0:
            return f"{_anzahl(-tage, 'Tag', 'Tage')} Puffer"
        return "genau am Zieldatum"

    def _verlauf(
        self, student: Student, stichtag: date, ist: int, prognose: date | None
    ) -> Verlauf:
        """Reihen für Diagramm D: Ist-ECTS, Soll-Gerade und Prognoselinie."""
        gesamt = Decimal(student.studiengang.gesamt_ects)
        reihen = [
            Verlaufsreihe(
                Reihenart.IST,
                "Ist-ECTS",
                kennzahlen.ects_verlauf(student.belegungen, student.studienbeginn, stichtag),
            ),
            Verlaufsreihe(
                Reihenart.SOLL,
                "Soll-ECTS",
                (
                    Verlaufspunkt(student.studienbeginn, Decimal(0)),
                    Verlaufspunkt(self._ziel_datum, gesamt),
                ),
            ),
        ]
        if prognose is not None:
            reihen.append(
                Verlaufsreihe(
                    Reihenart.PROGNOSE,
                    "Prognose",
                    (Verlaufspunkt(stichtag, Decimal(ist)), Verlaufspunkt(prognose, gesamt)),
                )
            )
        return Verlauf("ECTS", tuple(reihen))


class Notenziel(Studienziel):
    """Z2 Notendurchschnitt: Abschluss mit einem Ø höchstens gleich der Zielnote.

    Ampel: GRÜN bei Ø ≤ Ziel − 0,2, GELB bei Ø ≤ Ziel, sonst ROT. GRAU vor der ersten benoteten
    bestandenen Prüfung. ROT, wenn der benötigte Ø in den offenen Modulen unter 1,0 liegt.
    """

    TITEL = "Z2 Notendurchschnitt"

    def __init__(self, ziel_note: Decimal) -> None:
        """Erzeugt das Notenziel.

        Args:
            ziel_note: Angestrebter Durchschnitt zwischen 1,0 und 4,0 mit einer Nachkommastelle.

        Raises:
            ValidierungsFehler: Bei anderem Typ als `Decimal` oder unzulässigem Wert.
        """
        if not isinstance(ziel_note, Decimal):
            raise ValidierungsFehler("Die Zielnote muss als Decimal angegeben werden.")
        if not Decimal("1.0") <= ziel_note <= Decimal("4.0"):
            raise ValidierungsFehler("Die Zielnote muss zwischen 1,0 und 4,0 liegen.")
        # Eine Nachkommastelle hält die Ampelgrenzen mit der zweistelligen Anzeige im Einklang.
        if ziel_note != ziel_note.quantize(Decimal("0.1")):
            raise ValidierungsFehler("Die Zielnote darf höchstens eine Nachkommastelle haben.")
        self._ziel_note = ziel_note

    @property
    def ziel_note(self) -> Decimal:
        """Angestrebter Durchschnitt."""
        return self._ziel_note

    def auswerten(self, student: Student, stichtag: date) -> Zielauswertung:
        """Wertet Z2 aus (siehe Klassenbeschreibung)."""
        belegungen = student.belegungen
        schnitt = kennzahlen.notendurchschnitt(belegungen, stichtag)
        offen = kennzahlen.offene_benotete_ects(student.studiengang.module, belegungen, stichtag)
        benoetigt = kennzahlen.benoetigter_schnitt(self._ziel_note, belegungen, offen, stichtag)
        details = (self._benoetigt_text(benoetigt), f"Offene benotete ECTS: {offen}")
        zielwert = f"Ø ≤ {_dezimal(self._ziel_note, 1)}"
        verlauf = self._verlauf(student, stichtag)
        if schnitt is None:
            return Zielauswertung(
                titel=self.TITEL,
                kennzahl="Ø –",
                zielwert=zielwert,
                abweichung=None,
                hinweis="noch keine Note",
                details=details,
                ampel=Ampelstatus.GRAU,
                verlauf=verlauf,
            )
        angezeigt = schnitt.quantize(Decimal("0.01"), rounding=ROUND_CEILING)
        if benoetigt is not None and benoetigt < BESTE_NOTE:
            ampel, hinweis = Ampelstatus.ROT, "Ziel rechnerisch nicht mehr erreichbar"
        else:
            ampel = self._ampel(schnitt)
            hinweis = "ECTS-gewichteter Ø der bestandenen benoteten Module"
        return Zielauswertung(
            titel=self.TITEL,
            kennzahl=f"Ø {_dezimal(schnitt)}",
            zielwert=zielwert,
            abweichung=self._abweichung(angezeigt),
            hinweis=hinweis,
            details=details,
            ampel=ampel,
            verlauf=verlauf,
        )

    def _ampel(self, schnitt: Decimal) -> Ampelstatus:
        """GRÜN bei Ø ≤ Ziel − 0,2, GELB bei Ø ≤ Ziel, sonst ROT."""
        if schnitt <= self._ziel_note - NOTEN_PUFFER:
            return Ampelstatus.GRUEN
        if schnitt <= self._ziel_note:
            return Ampelstatus.GELB
        return Ampelstatus.ROT

    def _abweichung(self, angezeigt: Decimal) -> str:
        """Abstand des angezeigten Ø zur Zielnote."""
        differenz = self._ziel_note - angezeigt
        if differenz > 0:
            return f"{_dezimal(differenz)} besser als das Ziel"
        if differenz < 0:
            return f"{_dezimal(-differenz)} schlechter als das Ziel"
        return "genau auf dem Ziel"

    def _benoetigt_text(self, benoetigt: Decimal | None) -> str:
        """Text für den benötigten Ø in den offenen benoteten Modulen."""
        if benoetigt is None:
            return "Benötigter Ø: entfällt (keine offenen benoteten Module)"
        text = f"Benötigter Ø in offenen Modulen: {_dezimal(benoetigt, rundung=ROUND_FLOOR)}"
        if benoetigt > BESTEHENSGRENZE:
            return f"{text} (jede bestandene Note genügt)"
        return text

    def _verlauf(self, student: Student, stichtag: date) -> Verlauf:
        """Reihen für Diagramm E: Einzelnoten, kumulierter Ø und Ziellinie."""
        einzelnoten = kennzahlen.noten_einzelwerte(student.belegungen, stichtag)
        reihen = [
            Verlaufsreihe(Reihenart.EINZELWERT, "Einzelnote", einzelnoten),
            Verlaufsreihe(
                Reihenart.IST,
                "kumulierter Ø",
                kennzahlen.schnitt_verlauf(student.belegungen, stichtag),
            ),
        ]
        beginn = einzelnoten[0].datum if einzelnoten else student.studienbeginn
        if stichtag > beginn:
            reihen.append(
                Verlaufsreihe(
                    Reihenart.ZIEL,
                    f"Ziel Ø {_dezimal(self._ziel_note, 1)}",
                    (
                        Verlaufspunkt(beginn, self._ziel_note),
                        Verlaufspunkt(stichtag, self._ziel_note),
                    ),
                )
            )
        return Verlauf("Note", tuple(reihen))


class Versuchsziel(Studienziel):
    """Z3 Prüfungsversuche: kein Modul braucht mehr als `max_versuche_je_modul` Versuche.

    Ampel (Entscheidung E18): ROT, wenn ein Modul endgültig nicht bestanden ist oder sein
    nächster Versuch über `max_versuche_je_modul` liegt; GELB bei einem offenen Fehlversuch
    (nächster Versuch ≥ 2); sonst GRÜN. Mit dem Standardwert 2 heißt das: GELB vor dem 2.,
    ROT vor dem 3. Versuch.

    Die Kennzahl zählt die Module, die die Ampel auslösen, und nennt die Stufe (Entscheidung
    E36): „1 kritisch“ bei ROT, „1 gefährdet“ bei GELB (offener Fehlversuch), „0 gefährdet“ bei
    GRÜN. So passen Zahl und Ampelfarbe immer zusammen, und der Wert bleibt so kurz, dass
    `st.metric` ihn nicht abschneidet.
    """

    TITEL = "Z3 Prüfungsversuche"

    def __init__(self, max_versuche_je_modul: int = 2) -> None:
        """Erzeugt das Versuchsziel.

        Args:
            max_versuche_je_modul: Höchstens gewünschte Versuche je Modul, 1 bis 3.

        Raises:
            ValidierungsFehler: Bei Werten außerhalb von 1 bis `Belegung.MAX_VERSUCHE`.
        """
        if (
            isinstance(max_versuche_je_modul, bool)
            or not isinstance(max_versuche_je_modul, int)
            or not 1 <= max_versuche_je_modul <= Belegung.MAX_VERSUCHE
        ):
            raise ValidierungsFehler(
                f"Die Versuche je Modul müssen zwischen 1 und {Belegung.MAX_VERSUCHE} liegen."
            )
        self._max_versuche_je_modul = max_versuche_je_modul

    @property
    def max_versuche_je_modul(self) -> int:
        """Höchstens gewünschte Versuche je Modul."""
        return self._max_versuche_je_modul

    def auswerten(self, student: Student, stichtag: date) -> Zielauswertung:
        """Wertet Z3 aus (siehe Klassenbeschreibung)."""
        belegungen = student.belegungen
        vor_versuch = {
            nr: kennzahlen.module_vor_versuch(belegungen, nr, stichtag)
            for nr in range(2, Belegung.MAX_VERSUCHE + 1)
        }
        endgueltig = kennzahlen.endgueltig_nicht_bestanden(belegungen, stichtag)
        ueber_ziel = sum(n for nr, n in vor_versuch.items() if nr > self._max_versuche_je_modul)
        kritisch = ueber_ziel + endgueltig
        mit_fehlversuch = sum(vor_versuch.values())
        quote = kennzahlen.erstversuch_quote(belegungen, stichtag)
        quote_text = "–" if quote is None else f"{_dezimal(quote * 100, 0, ROUND_HALF_UP)} %"
        details = (
            *(f"Vor dem {nr}. Versuch: {n}" for nr, n in vor_versuch.items()),
            f"Endgültig nicht bestanden: {endgueltig}",
            f"Erstversuch-Quote: {quote_text}",
        )
        module_text = _anzahl(kritisch, "Modul", "Module")
        if kritisch:
            ampel = Ampelstatus.ROT
            kennzahl = f"{kritisch} kritisch"
            hinweis = f"{module_text} über dem Ziel oder endgültig nicht bestanden"
        elif mit_fehlversuch:
            ampel = Ampelstatus.GELB
            kennzahl = f"{mit_fehlversuch} gefährdet"
            hinweis = f"{_anzahl(mit_fehlversuch, 'Modul', 'Module')} mit offenem Fehlversuch"
        else:
            ampel = Ampelstatus.GRUEN
            kennzahl = "0 gefährdet"
            hinweis = "Noch kein Versuch abgelegt" if quote is None else "Kein offener Fehlversuch"
        return Zielauswertung(
            titel=self.TITEL,
            kennzahl=kennzahl,
            zielwert=(
                f"höchstens {_anzahl(self._max_versuche_je_modul, 'Versuch', 'Versuche')} je Modul"
            ),
            abweichung=f"{module_text} über dem Ziel" if kritisch else None,
            hinweis=hinweis,
            details=details,
            ampel=ampel,
        )
