"""Ampellogik der Studienziele Z1–Z3 an ihren Grenzwerten."""

from datetime import date
from decimal import Decimal

import pytest

from domaene.enums import Ampelstatus
from domaene.studienziel import Notenziel, Versuchsziel, Zeitziel
from tests.conftest import eintragen, student_erzeugen

STICHTAG = date(2025, 7, 1)


# Z1: 15 von 30 ECTS in 6 Monaten → Tempo 2,5 ECTS/Monat → Prognose 31.12.2025.
@pytest.mark.parametrize(
    ("zieldatum", "erwartet"),
    [
        (date(2025, 12, 31), Ampelstatus.GRUEN),  # Prognose genau am Zieldatum
        (date(2025, 12, 30), Ampelstatus.GELB),  # einen Tag darüber, innerhalb von 3 Monaten
        (date(2025, 9, 30), Ampelstatus.ROT),  # mehr als 3 Monate darüber
    ],
)
def test_zeitziel_ampel(zieldatum, erwartet):
    student = student_erzeugen(Zeitziel(zieldatum))
    eintragen(student, "M1", (date(2025, 3, 1), "2.0"))
    eintragen(student, "M2", (date(2025, 5, 1), "2.0"))
    auswertung = student.ziele[0].auswerten(student, STICHTAG)
    assert auswertung.kennzahl == "31.12.2025"
    assert auswertung.ampel is erwartet


def test_zeitziel_grau_im_ersten_jahr_ohne_bestandene_pruefung():
    student = student_erzeugen(Zeitziel(date(2025, 12, 31)))
    assert student.ziele[0].auswerten(student, STICHTAG).ampel is Ampelstatus.GRAU


@pytest.mark.parametrize(
    ("note", "erwartet"),
    [
        ("1.7", Ampelstatus.GRUEN),  # Ø ≤ Ziel − 0,2
        ("2.0", Ampelstatus.GELB),  # Ø ≤ Ziel
        ("2.3", Ampelstatus.ROT),  # Ø > Ziel
    ],
)
def test_notenziel_ampel(note, erwartet):
    student = student_erzeugen(Notenziel(Decimal("2.0")))
    eintragen(student, "M1", (date(2025, 3, 1), note))
    assert student.ziele[0].auswerten(student, STICHTAG).ampel is erwartet


def test_notenziel_grau_ohne_note():
    student = student_erzeugen(Notenziel(Decimal("2.0")))
    assert student.ziele[0].auswerten(student, STICHTAG).ampel is Ampelstatus.GRAU


def test_notenziel_rot_wenn_rechnerisch_nicht_mehr_erreichbar():
    # Ziel 1,0 verlangt nach einer 1,3 einen Ø unter 1,0 in den offenen Modulen.
    student = student_erzeugen(Notenziel(Decimal("1.0")))
    eintragen(student, "M1", (date(2025, 3, 1), "1.3"))
    auswertung = student.ziele[0].auswerten(student, STICHTAG)
    assert auswertung.ampel is Ampelstatus.ROT
    assert auswertung.hinweis == "Ziel rechnerisch nicht mehr erreichbar"


@pytest.mark.parametrize(
    ("noten", "erwartet"),
    [
        ((), Ampelstatus.GRUEN),  # noch kein Versuch
        (("1.0",), Ampelstatus.GRUEN),  # im 1. Versuch bestanden
        (("5.0",), Ampelstatus.GELB),  # vor dem 2. Versuch
        (("5.0", "5.0"), Ampelstatus.ROT),  # vor dem 3. Versuch, über dem Ziel von 2
        (("5.0", "5.0", "5.0"), Ampelstatus.ROT),  # endgültig nicht bestanden
    ],
)
def test_versuchsziel_ampel(noten, erwartet):
    student = student_erzeugen(Versuchsziel(2))
    eintragen(student, "M1", *((date(2025, 2, i + 1), note) for i, note in enumerate(noten)))
    assert student.ziele[0].auswerten(student, STICHTAG).ampel is erwartet
