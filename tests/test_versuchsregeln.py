"""Versuchsregeln: Notenstufen, Bestehensgrenze, Reihenfolge und Höchstzahl der Versuche."""

from datetime import date
from decimal import Decimal

import pytest

from domaene.enums import ModulStatus
from domaene.fehler import ValidierungsFehler, VersuchslimitErreicht
from tests.conftest import eintragen

TAG = date(2025, 3, 1)


@pytest.mark.parametrize(("note", "bestanden"), [("4.0", True), ("5.0", False)])
def test_bestehensgrenze_ist_4_0(student, note, bestanden):
    belegung = eintragen(student, "M1", (TAG, note))
    assert belegung.versuche[0].bestanden is bestanden


def test_nur_iu_notenstufen_erlaubt(student):
    with pytest.raises(ValidierungsFehler):
        eintragen(student, "M1", (TAG, "4.3"))


def test_hoechstens_drei_versuche(student):
    belegung = eintragen(student, "M1", (TAG, "5.0"), (TAG, "5.0"), (TAG, "5.0"))
    assert belegung.status_ermitteln() is ModulStatus.NICHT_BESTANDEN
    assert belegung.naechster_versuch() is None
    with pytest.raises(VersuchslimitErreicht):
        belegung.versuch_eintragen(TAG, note=Decimal("1.0"))


def test_kein_neuer_versuch_nach_bestehen(student):
    belegung = eintragen(student, "M1", (TAG, "2.0"))
    with pytest.raises(ValidierungsFehler):
        belegung.versuch_eintragen(TAG, note=Decimal("1.0"))


def test_kein_neuer_versuch_solange_der_vorige_offen_ist(student):
    belegung = eintragen(student, "M1")
    belegung.versuch_eintragen(TAG)
    with pytest.raises(ValidierungsFehler):
        belegung.versuch_eintragen(TAG, note=Decimal("1.0"))


def test_termin_nicht_vor_dem_vorigen_versuch(student):
    belegung = eintragen(student, "M1", (TAG, "5.0"))
    with pytest.raises(ValidierungsFehler):
        belegung.versuch_eintragen(date(2025, 2, 1), note=Decimal("1.0"))


def test_gueltig_ist_die_note_des_bestandenen_versuchs(student):
    belegung = eintragen(student, "M1", (TAG, "5.0"), (date(2025, 6, 1), "2.3"))
    assert belegung.gueltige_note_ermitteln() == Decimal("2.3")
    assert belegung.bestanden_am() == date(2025, 6, 1)


def test_ergebnis_passt_zur_pruefungsleistung(student):
    with pytest.raises(ValidierungsFehler):
        eintragen(student, "M1", (TAG, True))  # benotet: nur Note
    with pytest.raises(ValidierungsFehler):
        eintragen(student, "M3", (TAG, "2.0"))  # unbenotet: nur bestanden
