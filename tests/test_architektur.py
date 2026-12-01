"""Architekturtests: Abhängigkeiten zeigen nur nach innen (ui → anwendung → domaene)."""

import ast
from pathlib import Path

import pytest

PROJEKT = Path(__file__).resolve().parent.parent

#: Paket → Module, die es nicht importieren darf.
VERBOTEN = {
    "domaene": {"streamlit", "plotly", "sqlite3", "anwendung", "persistenz", "ui"},
    "anwendung": {"streamlit", "plotly", "sqlite3", "persistenz", "ui"},
    "persistenz": {"streamlit", "plotly", "ui"},
}


def _importe(datei: Path) -> set[str]:
    """Oberste Paketnamen aller Importe einer Datei."""
    baum = ast.parse(datei.read_text(encoding="utf-8"))
    namen = set()
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Import):
            namen.update(alias.name.split(".")[0] for alias in knoten.names)
        elif isinstance(knoten, ast.ImportFrom) and knoten.module:
            namen.add(knoten.module.split(".")[0])
    return namen


@pytest.mark.parametrize("paket", sorted(VERBOTEN))
def test_abhaengigkeiten_nur_nach_innen(paket):
    for datei in (PROJEKT / paket).glob("*.py"):
        unerlaubt = _importe(datei) & VERBOTEN[paket]
        assert not unerlaubt, f"{datei.name} importiert {unerlaubt}"


def _aufgerufene_namen(datei: Path) -> set[str]:
    """Namen aller aufgerufenen Funktionen und Methoden einer Datei (ohne Docstrings)."""
    namen = set()
    for knoten in ast.walk(ast.parse(datei.read_text(encoding="utf-8"))):
        if isinstance(knoten, ast.Call):
            funktion = knoten.func
            namen.add(
                funktion.attr
                if isinstance(funktion, ast.Attribute)
                else getattr(funktion, "id", "")
            )
    return namen


def test_kein_date_today_in_domaene_und_anwendung():
    for paket in ("domaene", "anwendung"):
        for datei in (PROJEKT / paket).glob("*.py"):
            assert "today" not in _aufgerufene_namen(datei), datei.name


def test_kein_isinstance_im_dashboard_service():
    datei = PROJEKT / "anwendung" / "dashboard_service.py"
    assert "isinstance" not in _aufgerufene_namen(datei)
