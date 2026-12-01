"""Gemeinsame Testdaten: ein kleiner Katalog (30 ECTS) und ein Student ohne Belegungen."""

from datetime import date
from decimal import Decimal

import pytest

from domaene.belegung import Belegung
from domaene.modul import Modul
from domaene.pruefungsleistung import Hausarbeit, Klausur, Portfolio
from domaene.student import Student
from domaene.studiengang import Studiengang
from domaene.studienziel import Notenziel, Versuchsziel, Zeitziel

STUDIENBEGINN = date(2025, 1, 1)


def katalog_erzeugen() -> Studiengang:
    """M1 (5, Klausur), M2 (10, Portfolio), M3 (5, Hausarbeit unbenotet), M4 (10, Klausur)."""
    studiengang = Studiengang("Testinformatik", "B.Sc.", 30, 12)
    studiengang.modul_aufnehmen(Modul("M1", "Mathematik", 5, Klausur(90)))
    studiengang.modul_aufnehmen(Modul("M2", "Programmierung", 10, Portfolio(3)))
    studiengang.modul_aufnehmen(Modul("M3", "Wiss. Arbeiten", 5, Hausarbeit(10, benotet=False)))
    studiengang.modul_aufnehmen(Modul("M4", "Datenbanken", 10, Klausur(120)))
    studiengang.semester_anlegen(1)
    for kuerzel in ("M1", "M2", "M3", "M4"):
        studiengang.modul_zuordnen(kuerzel, 1)
    return studiengang


def student_erzeugen(*ziele) -> Student:
    """Student mit Studienbeginn 01.01.2025; ohne Angabe Zeit-, Noten- und Versuchsziel."""
    ziele = ziele or (Zeitziel(date(2025, 12, 31)), Notenziel(Decimal("2.0")), Versuchsziel(2))
    return Student("Erika Muster", "12345678", STUDIENBEGINN, katalog_erzeugen(), ziele)


def eintragen(student: Student, kuerzel: str, *versuche: tuple) -> Belegung:
    """Belegt ein Modul (falls nötig) und trägt Versuche als (Datum, Note | bestanden) ein."""
    modul = student.studiengang.modul(kuerzel)
    belegung = student.finde_belegung(modul) or student.belegen(modul)
    for datum, ergebnis in versuche:
        if isinstance(ergebnis, bool):
            belegung.versuch_eintragen(datum, bestanden=ergebnis)
        else:
            belegung.versuch_eintragen(datum, note=Decimal(ergebnis))
    return belegung


@pytest.fixture
def student() -> Student:
    return student_erzeugen()
