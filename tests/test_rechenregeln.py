"""Rechenregeln aus `domaene.kennzahlen`: Durchschnitt, ECTS, Tempo, Prognose, Soll."""

from datetime import date
from decimal import Decimal

from domaene import kennzahlen
from tests.conftest import STUDIENBEGINN, eintragen

STICHTAG = date(2025, 7, 1)


def test_notendurchschnitt_ist_ects_gewichtet(student):
    eintragen(student, "M1", (date(2025, 3, 1), "4.0"))  # 5 ECTS
    eintragen(student, "M2", (date(2025, 3, 1), "1.0"))  # 10 ECTS
    # (4,0 × 5 + 1,0 × 10) ÷ 15 = 2,0; ungewichtet wäre es 2,5.
    assert kennzahlen.notendurchschnitt(student.belegungen) == Decimal("2.0")


def test_unbenotetes_modul_zaehlt_zu_ects_aber_nicht_zum_schnitt(student):
    eintragen(student, "M1", (date(2025, 3, 1), "2.0"))
    eintragen(student, "M3", (date(2025, 3, 1), True))  # unbenotet, 5 ECTS
    assert kennzahlen.erreichte_ects(student.belegungen) == 10
    assert kennzahlen.notendurchschnitt(student.belegungen) == Decimal("2.0")


def test_ergebnisse_nach_dem_stichtag_zaehlen_nicht(student):
    eintragen(student, "M1", (date(2025, 8, 1), "1.0"))
    assert kennzahlen.erreichte_ects(student.belegungen, STICHTAG) == 0
    assert kennzahlen.notendurchschnitt(student.belegungen, STICHTAG) is None


def test_monate_sind_volle_kalendermonate():
    assert kennzahlen.monate_zwischen(date(2025, 3, 1), date(2025, 3, 31)) == 0
    assert kennzahlen.monate_zwischen(date(2025, 3, 1), date(2025, 4, 1)) == 1
    assert kennzahlen.monate_addieren(date(2025, 1, 31), 1) == date(2025, 2, 28)


def test_ects_tempo_im_ersten_studienjahr(student):
    eintragen(student, "M1", (date(2025, 3, 1), "2.0"))
    eintragen(student, "M2", (date(2025, 5, 1), "2.0"))
    # 15 ECTS in 6 Monaten seit Studienbeginn.
    assert kennzahlen.ects_tempo(student.belegungen, STUDIENBEGINN, STICHTAG) == Decimal("2.5")


def test_prognose_rundet_auf_ganze_tage_auf():
    # 15 ECTS ÷ 2,5 = 6 Monate × 30,44 = 182,64 → 183 Tage.
    assert kennzahlen.prognose_abschluss(15, Decimal("2.5"), STICHTAG) == date(2025, 12, 31)
    assert kennzahlen.prognose_abschluss(15, Decimal(0), STICHTAG) is None


def test_soll_ects_werden_abgerundet():
    # 30 ECTS × 5 Monate ÷ 11 Monate = 13,6 → 13.
    assert kennzahlen.soll_ects(30, STUDIENBEGINN, date(2025, 12, 1), date(2025, 6, 1)) == 13


def test_benoetigter_schnitt_in_offenen_modulen(student):
    eintragen(student, "M1", (date(2025, 3, 1), "3.0"))  # 5 ECTS
    # (2,0 × (5 + 20) − 3,0 × 5) ÷ 20 = 1,75
    benoetigt = kennzahlen.benoetigter_schnitt(Decimal("2.0"), student.belegungen, 20)
    assert benoetigt == Decimal("1.75")
