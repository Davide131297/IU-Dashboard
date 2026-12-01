"""Student: Wurzel des persönlichen Studienverlaufs."""

from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from domaene import kennzahlen
from domaene.belegung import Belegung
from domaene.enums import ModulStatus
from domaene.fehler import ValidierungsFehler
from domaene.modul import Modul
from domaene.studiengang import Studiengang
from domaene.studienziel import Studienziel


class Student:
    """Student mit Studiengang, Zielen und Belegungen (Ein-Benutzer-Konzept).

    UML:
        * Assoziation Student 0..1 → 1 Studiengang (gerichtet; Pflicht im Konstruktor).
        * Komposition Student ◆ 1..* Studienziel: mindestens ein Ziel im Konstruktor; Ziele werden
          übergeben und gehen in das Eigentum des Studenten über (Entscheidung E14).
        * Komposition Student ◆ 0..* Belegung {kuerzel eindeutig}: Belegungen entstehen
          ausschließlich über `belegen()`; intern ein `dict` nach Modulkürzel, nach außen Tupel.
    """

    def __init__(
        self,
        name: str,
        matrikelnummer: str,
        studienbeginn: date,
        studiengang: Studiengang,
        ziele: Iterable[Studienziel],
    ) -> None:
        """Erzeugt einen Studenten ohne Belegungen.

        Args:
            name: Vollständiger Name.
            matrikelnummer: Matrikelnummer als Text.
            studienbeginn: Beginn des Studiums.
            studiengang: Der vollständig angelegte Studiengang.
            ziele: Mindestens ein Studienziel, je Zielart höchstens eines.

        Raises:
            ValidierungsFehler: Bei leeren Angaben, unvollständigem Katalog, fehlenden oder
                doppelten Zielarten.
        """
        if not isinstance(name, str) or not name.strip():
            raise ValidierungsFehler("Der Name darf nicht leer sein.")
        if not isinstance(matrikelnummer, str) or not matrikelnummer.strip():
            raise ValidierungsFehler("Die Matrikelnummer darf nicht leer sein.")
        if not isinstance(studienbeginn, date):
            raise ValidierungsFehler("Der Studienbeginn muss ein Datum sein.")
        self._katalog_pruefen(studiengang)
        self._name = name.strip()
        self._matrikelnummer = matrikelnummer.strip()
        self._studienbeginn = studienbeginn
        self._studiengang = studiengang
        self._ziele: list[Studienziel] = []
        for ziel in ziele:
            if any(type(z) is type(ziel) for z in self._ziele):
                raise ValidierungsFehler("Je Zielart ist nur ein Studienziel möglich.")
            self.ziel_setzen(ziel)
        if not self._ziele:
            raise ValidierungsFehler("Ein Student verfolgt mindestens ein Studienziel.")
        self._belegungen: dict[str, Belegung] = {}

    @staticmethod
    def _katalog_pruefen(studiengang: Studiengang) -> None:
        """Prüft die Untergrenzen 1..* des Katalogs, sobald er einem Studenten dient (E23).

        Der Katalog wird schrittweise aufgebaut (`modul_aufnehmen()`, `semester_anlegen()`); seine
        Mindestmultiplizitäten können daher erst geprüft werden, wenn er vollständig sein muss.
        """
        if not isinstance(studiengang, Studiengang):
            raise ValidierungsFehler("Ein Student studiert genau einen Studiengang.")
        if not studiengang.module:
            raise ValidierungsFehler("Der Studiengang braucht mindestens ein Modul.")
        if not studiengang.semester:
            raise ValidierungsFehler("Der Studiengang braucht mindestens ein Semester.")
        for semester in studiengang.semester:
            if not semester.module:
                raise ValidierungsFehler(
                    f"Semester {semester.nummer} braucht mindestens ein Modul."
                )

    @property
    def name(self) -> str:
        """Vollständiger Name."""
        return self._name

    @property
    def matrikelnummer(self) -> str:
        """Matrikelnummer."""
        return self._matrikelnummer

    @property
    def studienbeginn(self) -> date:
        """Beginn des Studiums."""
        return self._studienbeginn

    @property
    def studiengang(self) -> Studiengang:
        """Der studierte Studiengang."""
        return self._studiengang

    @property
    def ziele(self) -> tuple[Studienziel, ...]:
        """Studienziele in fester Reihenfolge (Kopie)."""
        return tuple(self._ziele)

    @property
    def belegungen(self) -> tuple[Belegung, ...]:
        """Belegungen in Reihenfolge des Belegens (Kopie)."""
        return tuple(self._belegungen.values())

    def belegen(self, modul: Modul) -> Belegung:
        """Belegt ein Modul des eigenen Studiengangs (Komposition: Erzeugung im Ganzen).

        Args:
            modul: Ein Modul aus dem Katalog des eigenen Studiengangs.

        Returns:
            Die neue Belegung.

        Raises:
            ValidierungsFehler: Wenn das Modul nicht zum Studiengang gehört oder schon belegt ist.
        """
        if not isinstance(modul, Modul) or not self._gehoert_zum_studiengang(modul):
            raise ValidierungsFehler("Es können nur Module des eigenen Studiengangs belegt werden.")
        if modul.kuerzel in self._belegungen:
            raise ValidierungsFehler(f"{modul.kuerzel} ist bereits belegt.")
        belegung = Belegung(modul)
        self._belegungen[modul.kuerzel] = belegung
        return belegung

    def finde_belegung(self, modul: Modul) -> Belegung | None:
        """Sucht die Belegung eines Moduls, ohne eine anzulegen.

        Args:
            modul: Das gesuchte Modul.

        Returns:
            Die Belegung oder `None`, wenn das Modul nicht belegt ist.
        """
        belegung = self._belegungen.get(modul.kuerzel)
        if belegung is None or belegung.modul is not modul:
            return None
        return belegung

    def modulstatus_ermitteln(self, modul: Modul, stichtag: date | None = None) -> ModulStatus:
        """Ermittelt den Status eines Moduls.

        Args:
            modul: Das Modul.
            stichtag: Nur Versuche bis zu diesem Tag berücksichtigen; `None` für alle.

        Returns:
            `OFFEN` ohne Belegung, sonst den Status der Belegung.
        """
        belegung = self.finde_belegung(modul)
        if belegung is None:
            return ModulStatus.OFFEN
        return belegung.status_ermitteln(stichtag)

    def notendurchschnitt_berechnen(self, stichtag: date | None = None) -> Decimal | None:
        """Berechnet den ECTS-gewichteten Notendurchschnitt.

        Args:
            stichtag: Stichtag oder `None` für alle Ergebnisse.

        Returns:
            Den Durchschnitt oder `None` ohne bestandene benotete Prüfung.
        """
        return kennzahlen.notendurchschnitt(self.belegungen, stichtag)

    def erreichte_ects(self, stichtag: date | None = None) -> int:
        """Summiert die ECTS der bestandenen Module.

        Args:
            stichtag: Stichtag oder `None` für alle Ergebnisse.

        Returns:
            Erreichte ECTS.
        """
        return kennzahlen.erreichte_ects(self.belegungen, stichtag)

    def ziel_setzen(self, ziel: Studienziel) -> None:
        """Setzt ein Studienziel; ein vorhandenes Ziel derselben Art wird ersetzt (E19).

        Die Position des ersetzten Ziels bleibt erhalten, damit die Kacheln ihre Reihenfolge
        behalten.

        Args:
            ziel: Das neue Ziel.

        Raises:
            ValidierungsFehler: Wenn kein Studienziel übergeben wird.
        """
        if not isinstance(ziel, Studienziel):
            raise ValidierungsFehler("Es können nur Studienziele gesetzt werden.")
        for index, vorhandenes in enumerate(self._ziele):
            if type(vorhandenes) is type(ziel):
                self._ziele[index] = ziel
                return
        self._ziele.append(ziel)

    def ziel[Z: Studienziel](self, zielart: type[Z]) -> Z | None:
        """Liefert das Ziel einer Zielart, z. B. zum Vorbelegen eines Formulars (E24).

        Args:
            zielart: Die Klasse des gesuchten Ziels, z. B. `Zeitziel`.

        Returns:
            Das Ziel oder `None`, wenn der Student kein Ziel dieser Art verfolgt.
        """
        for ziel in self._ziele:
            if type(ziel) is zielart:
                return ziel
        return None

    def _gehoert_zum_studiengang(self, modul: Modul) -> bool:
        """Prüft, ob genau dieses Modulobjekt im Katalog des eigenen Studiengangs steht."""
        return any(m is modul for m in self._studiengang.module)

    def __repr__(self) -> str:
        """Kurzdarstellung für Fehlersuche und Testausgaben."""
        return f"Student({self._name!r}, {len(self._belegungen)} Belegungen)"
