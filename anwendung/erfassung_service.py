"""Anwendungsfälle der Erfassung: belegen, Versuche und Ergebnisse, Ziele, Demodaten."""

from datetime import date
from decimal import Decimal

from anwendung.demo_daten import DemoDaten
from anwendung.repository import StudiumRepository
from anwendung.view_models import Erfassungsdaten, ModulAuswahl
from domaene.belegung import Belegung
from domaene.fehler import ValidierungsFehler
from domaene.modul import Modul
from domaene.student import Student
from domaene.studienziel import Studienziel


class ErfassungService:
    """Führt Erfassungen über die Domänenmethoden aus und speichert über das Repository.

    UML: Assoziation → 1 StudiumRepository, «use» Student und DemoDaten. Jeder Anwendungsfall
    lädt den aktuellen Stand, ändert ihn über die Domäne und speichert ihn. Verletzt eine Eingabe
    eine Regel, wirft die Domäne einen `DomaenenFehler`, und es wird nichts gespeichert.
    """

    def __init__(self, repository: StudiumRepository) -> None:
        """Erzeugt den Service.

        Args:
            repository: Zugriff auf das gespeicherte Studium.
        """
        self._repository = repository

    def modul_belegen(self, kuerzel: str) -> None:
        """Belegt ein Modul des Studiengangs.

        Args:
            kuerzel: Modulkürzel.

        Raises:
            ValidierungsFehler: Bei unbekanntem oder bereits belegtem Modul.
        """
        student = self._student_laden()
        student.belegen(student.studiengang.modul(kuerzel))
        self._repository.speichern(student)

    def versuch_eintragen(
        self,
        kuerzel: str,
        pruefungsdatum: date,
        note: Decimal | None = None,
        bestanden: bool | None = None,
    ) -> None:
        """Meldet einen Prüfungsversuch an, mit oder ohne Ergebnis.

        Args:
            kuerzel: Kürzel eines belegten Moduls.
            pruefungsdatum: Prüfungstermin bzw. Abgabedatum.
            note: Note bei benoteten Modulen.
            bestanden: Ergebnis bei unbenoteten Modulen.

        Raises:
            ValidierungsFehler: Wenn das Modul nicht belegt ist oder eine Versuchsregel verletzt
                wird.
            VersuchslimitErreicht: Beim vierten Versuch.
        """
        student = self._student_laden()
        self._belegung(student, kuerzel).versuch_eintragen(pruefungsdatum, note, bestanden)
        self._repository.speichern(student)

    def ergebnis_nachtragen(
        self, kuerzel: str, note: Decimal | None = None, bestanden: bool | None = None
    ) -> None:
        """Trägt das Ergebnis des offenen Versuchs eines Moduls nach.

        Args:
            kuerzel: Kürzel eines belegten Moduls.
            note: Note bei benoteten Modulen.
            bestanden: Ergebnis bei unbenoteten Modulen.

        Raises:
            ValidierungsFehler: Wenn das Modul nicht belegt ist oder keinen offenen Versuch hat.
        """
        student = self._student_laden()
        self._belegung(student, kuerzel).ergebnis_nachtragen(note, bestanden)
        self._repository.speichern(student)

    def ziel_aendern(self, ziel: Studienziel) -> None:
        """Ersetzt das Ziel derselben Art.

        Args:
            ziel: Das neue Ziel, z. B. `Notenziel(Decimal("1.8"))`.

        Raises:
            ValidierungsFehler: Wenn kein Studienziel übergeben wird.
        """
        student = self._student_laden()
        student.ziel_setzen(ziel)
        self._repository.speichern(student)

    def demo_daten_anlegen_falls_leer(self) -> bool:
        """Legt das Beispielstudium an, aber nur in einer leeren Datenbank.

        Vorhandene Studiendaten werden nie überschrieben (Tutor-Feedback, Entscheidung E07).

        Returns:
            `True`, wenn Demodaten angelegt wurden, sonst `False`.
        """
        if not self._repository.ist_leer():
            return False
        self._repository.speichern(DemoDaten.erzeugen())
        return True

    def erfassungsdaten(self) -> Erfassungsdaten:
        """Liefert die Auswahllisten für die Formulare (Ergänzung, Entscheidung E25).

        Returns:
            Belegbare Module, Module für einen neuen Versuch und Module mit offenem Ergebnis.
        """
        student = self._student_laden()
        belegbar, versuch_moeglich, ergebnis_offen = [], [], []
        for modul in student.studiengang.module:
            belegung = student.finde_belegung(modul)
            if belegung is None:
                belegbar.append(self._auswahl(modul, 1))
                continue
            naechster = belegung.naechster_versuch()
            versuche = belegung.versuche
            if versuche and versuche[-1].ist_offen():
                ergebnis_offen.append(self._auswahl(modul, naechster))
            elif naechster is not None:
                versuch_moeglich.append(self._auswahl(modul, naechster))
        return Erfassungsdaten(tuple(belegbar), tuple(versuch_moeglich), tuple(ergebnis_offen))

    def ziel[Z: Studienziel](self, zielart: type[Z]) -> Z | None:
        """Liefert das aktuelle Ziel einer Zielart, um ein Formular vorzubelegen (E24).

        Args:
            zielart: Klasse des Ziels, z. B. `Zeitziel`.

        Returns:
            Das Ziel oder `None`.
        """
        return self._student_laden().ziel(zielart)

    def _student_laden(self) -> Student:
        """Lädt den Studenten oder meldet fehlende Daten."""
        student = self._repository.laden()
        if student is None:
            raise ValidierungsFehler("Es sind noch keine Studiendaten vorhanden.")
        return student

    @staticmethod
    def _belegung(student: Student, kuerzel: str) -> Belegung:
        """Sucht die Belegung eines Moduls oder meldet, dass es nicht belegt ist."""
        belegung = student.finde_belegung(student.studiengang.modul(kuerzel))
        if belegung is None:
            raise ValidierungsFehler(f"{kuerzel} ist nicht belegt. Bitte zuerst belegen.")
        return belegung

    @staticmethod
    def _auswahl(modul: Modul, naechster_versuch: int | None) -> ModulAuswahl:
        """Baut einen Eintrag für eine Auswahlliste."""
        return ModulAuswahl(
            modul.kuerzel, modul.titel, modul.pruefungsleistung.benotet, naechster_versuch
        )
