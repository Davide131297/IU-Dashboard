"""Anwendungsfall „Dashboard anzeigen“: baut das ViewModel zu einem Stichtag."""

from datetime import date

from anwendung.repository import StudiumRepository
from anwendung.view_models import DashboardViewModel, ModulZeile, SemesterSpalte
from domaene.belegung import Belegung
from domaene.enums import ModulStatus
from domaene.fehler import ValidierungsFehler
from domaene.modul import Modul
from domaene.student import Student


class DashboardService:
    """Lädt den Studenten, lässt jedes Ziel polymorph auswerten und baut das ViewModel.

    UML: Assoziation → 1 StudiumRepository, «create» DashboardViewModel, «use» Student. Der
    Service kennt keinen konkreten Zieltyp: Er ruft für jedes Ziel `auswerten()` auf, ohne
    `isinstance`. Der Stichtag wird übergeben, nie `date.today()` verwendet.
    """

    def __init__(self, repository: StudiumRepository) -> None:
        """Erzeugt den Service.

        Args:
            repository: Zugriff auf das gespeicherte Studium.
        """
        self._repository = repository

    def erstelle_viewmodel(self, stichtag: date) -> DashboardViewModel:
        """Berechnet alle Werte für die Bereiche A–G.

        Args:
            stichtag: Stand-Datum der Auswertung.

        Returns:
            Das unveränderliche ViewModel.

        Raises:
            ValidierungsFehler: Wenn noch keine Studiendaten gespeichert sind.
        """
        student = self._repository.laden()
        if student is None:
            raise ValidierungsFehler("Es sind noch keine Studiendaten vorhanden.")
        studiengang = student.studiengang
        return DashboardViewModel(
            kopfzeile=f"{student.name} · {studiengang.abschluss} {studiengang.bezeichnung}",
            stichtag=stichtag,
            zielkacheln=tuple(ziel.auswerten(student, stichtag) for ziel in student.ziele),
            semesterspalten=self._semesterspalten(student, stichtag),
            aktuelle_module=self._aktuelle_module(student, stichtag),
        )

    def _semesterspalten(self, student: Student, stichtag: date) -> tuple[SemesterSpalte, ...]:
        """Je Semester eine Spalte; Module ohne Semester in einer eigenen letzten Spalte."""
        studiengang = student.studiengang
        spalten = [
            SemesterSpalte(
                s.nummer, tuple(self._modulzeile(student, m, stichtag) for m in s.module)
            )
            for s in studiengang.semester
        ]
        zugeordnet = {m.kuerzel for s in studiengang.semester for m in s.module}
        ohne_semester = tuple(
            self._modulzeile(student, m, stichtag)
            for m in studiengang.module
            if m.kuerzel not in zugeordnet
        )
        if ohne_semester:
            spalten.append(SemesterSpalte(None, ohne_semester))
        return tuple(spalten)

    def _aktuelle_module(self, student: Student, stichtag: date) -> tuple[ModulZeile, ...]:
        """Belegte Module, die am Stichtag nicht bestanden sind, in Katalogreihenfolge (E21)."""
        return tuple(
            self._modulzeile(student, modul, stichtag)
            for modul in student.studiengang.module
            if (belegung := student.finde_belegung(modul)) is not None
            and belegung.status_ermitteln(stichtag) is not ModulStatus.BESTANDEN
        )

    @staticmethod
    def _modulzeile(student: Student, modul: Modul, stichtag: date) -> ModulZeile:
        """Baut die Anzeigezeile eines Moduls zum Stichtag."""
        belegung = student.finde_belegung(modul)
        return ModulZeile(
            kuerzel=modul.kuerzel,
            titel=modul.titel,
            pruefungsform=modul.pruefungsleistung.beschreibung(),
            ects=modul.ects,
            versuch=DashboardService._versuch_text(belegung, stichtag),
            status=student.modulstatus_ermitteln(modul, stichtag),
        )

    @staticmethod
    def _versuch_text(belegung: Belegung | None, stichtag: date) -> str:
        """„x/3“ mit dem nächsten bzw. letzten Versuch; „–“ ohne Belegung."""
        if belegung is None:
            return "–"
        nummer = belegung.naechster_versuch(stichtag)
        if nummer is None:
            nummer = len(belegung.versuche_bis(stichtag))
        return f"{nummer}/{Belegung.MAX_VERSUCHE}"
