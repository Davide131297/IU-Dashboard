"""Composition Root: erzeugt Repository, Services und Seiten und verbindet sie."""

from datetime import date
from pathlib import Path

import streamlit as st

from anwendung.dashboard_service import DashboardService
from anwendung.erfassung_service import ErfassungService
from persistenz.sqlite_repository import SqliteStudiumRepository
from ui.dashboard_seite import DashboardSeite
from ui.erfassung_seite import ErfassungSeite

#: Speicherort der Datenbank im Projektordner; der Ordner `daten/` wird automatisch angelegt.
STANDARD_DB_PFAD = Path(__file__).resolve().parent.parent / "daten" / "studium.db"


@st.cache_resource
def _services_erzeugen(db_pfad: str) -> tuple[DashboardService, ErfassungService]:
    """Erzeugt Repository und Services einmal je Datenbank.

    Streamlit führt das Skript bei jeder Interaktion neu aus; `st.cache_resource` verhindert,
    dass dabei jedes Mal neue Objekte entstehen.
    """
    repository = SqliteStudiumRepository(Path(db_pfad))
    return DashboardService(repository), ErfassungService(repository)


class DashboardApp:
    """Einstiegspunkt der Oberfläche (Dependency Injection von Hand).

    UML: Komposition ◆ 1 DashboardSeite und ◆ 1 ErfassungSeite; «create» für
    SqliteStudiumRepository, DashboardService und ErfassungService. Nur hier kennt die
    Oberfläche die konkrete Persistenz; alle anderen Klassen sehen nur `StudiumRepository`.
    """

    def __init__(self, db_pfad: Path = STANDARD_DB_PFAD) -> None:
        """Merkt sich den Speicherort der Datenbank.

        Args:
            db_pfad: Pfad der SQLite-Datei; Tests übergeben eine temporäre Datei.
        """
        self._db_pfad = Path(db_pfad)

    def starten(self) -> None:
        """Baut die App auf, legt bei leerer Datenbank Demodaten an und zeigt die gewählte Seite."""
        st.set_page_config(page_title="Studien-Dashboard", page_icon="🎓", layout="wide")
        dashboard_service, erfassung_service = _services_erzeugen(str(self._db_pfad))
        # Vor dem ersten Dashboard-Aufruf; legt nur in einer leeren Datenbank etwas an.
        if erfassung_service.demo_daten_anlegen_falls_leer():
            st.toast("Beispielstudium angelegt, damit das Dashboard sofort Daten zeigt.")
        self._dashboard_seite = DashboardSeite(dashboard_service)
        self._erfassung_seite = ErfassungSeite(erfassung_service)
        navigation = st.navigation(
            [
                st.Page(
                    self._dashboard_anzeigen,
                    title="Dashboard",
                    icon=":material/dashboard:",
                    url_path="dashboard",
                    default=True,
                ),
                st.Page(
                    self._erfassung_seite.anzeigen,
                    title="Erfassung",
                    icon=":material/edit_note:",
                    url_path="erfassung",
                ),
            ]
        )
        navigation.run()

    def _dashboard_anzeigen(self) -> None:
        """Zeigt das Dashboard zum Stand-Datum aus der Seitenleiste (Standard: heute)."""
        # Nur die Oberfläche setzt „heute“ als Standard; Domäne und Anwendung bekommen den Tag.
        stichtag = st.sidebar.date_input(
            "Stand-Datum",
            value=date.today(),
            format="DD.MM.YYYY",
            help="Was-wäre-wenn: Ergebnisse nach diesem Tag bleiben unberücksichtigt.",
        )
        self._dashboard_seite.anzeigen(stichtag)
