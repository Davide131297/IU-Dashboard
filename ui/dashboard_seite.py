"""Dashboard-Seite mit den Bereichen A–G der Skizze aus Phase 1."""

import html
from datetime import date
from itertools import batched

import streamlit as st

from anwendung.dashboard_service import DashboardService
from anwendung.view_models import DashboardViewModel, ModulZeile
from domaene.enums import Ampelstatus, ModulStatus
from domaene.fehler import DomaenenFehler
from domaene.studienziel import Zielauswertung
from ui.diagramm_fabrik import DiagrammFabrik

#: Ampel als Badge: Farbe, Symbol und Text, damit sie nie nur über die Farbe lesbar ist.
AMPEL_BADGES: dict[Ampelstatus, tuple[str, str, str]] = {
    Ampelstatus.GRUEN: ("green", ":material/check_circle:", "Grün"),
    Ampelstatus.GELB: ("orange", ":material/warning:", "Gelb"),
    Ampelstatus.ROT: ("red", ":material/error:", "Rot"),
    Ampelstatus.GRAU: ("gray", ":material/help:", "Grau"),
}

#: Modulstatus in der Semesterübersicht: Balkenfarbe und Symbol.
STATUS_STILE: dict[ModulStatus, tuple[str, str]] = {
    ModulStatus.BESTANDEN: ("#0ca30c", "✓"),
    ModulStatus.IN_BEARBEITUNG: ("#fab219", "◐"),
    ModulStatus.NICHT_BESTANDEN: ("#d03b3b", "✗"),
    ModulStatus.OFFEN: ("#9a9a94", "○"),
}

#: Bereichsbuchstaben der Diagramme in der Reihenfolge der Ziele (D: Z1, E: Z2).
DIAGRAMM_BEREICHE = "DEFGH"

#: Höchstzahl der Semesterspalten je Zeile in Bereich F; schmalere Spalten wären nicht lesbar.
SEMESTER_JE_ZEILE = 4


class DashboardSeite:
    """Zeigt das fertige ViewModel an und rechnet selbst nichts.

    UML: Assoziation → 1 DashboardService, Komposition ◆ 1 DiagrammFabrik (wird hier erzeugt),
    «use» DashboardViewModel.
    """

    def __init__(self, service: DashboardService) -> None:
        """Erzeugt die Seite.

        Args:
            service: Liefert das ViewModel zum Stichtag.
        """
        self._service = service
        self._diagramme = DiagrammFabrik()

    def anzeigen(self, stichtag: date) -> None:
        """Rendert Kopfzeile und die Bereiche A–G zum Stichtag.

        Args:
            stichtag: Stand-Datum aus der Seitenleiste.
        """
        try:
            viewmodel = self._service.erstelle_viewmodel(stichtag)
        except DomaenenFehler as fehler:
            st.error(str(fehler))
            return
        self._kopfzeile(viewmodel)
        self._zielkacheln(viewmodel.zielkacheln)
        self._verlaeufe(viewmodel.zielkacheln)
        self._semesteruebersicht(viewmodel)
        self._aktuelle_module(viewmodel.aktuelle_module)

    @staticmethod
    def _kopfzeile(viewmodel: DashboardViewModel) -> None:
        """Kopfzeile: Titel, Name, Studiengang und Stand-Datum."""
        st.title("Studien-Dashboard")
        st.caption(f"{viewmodel.kopfzeile} · Stand: {viewmodel.stichtag:%d.%m.%Y}")

    @staticmethod
    def _zielkacheln(kacheln: tuple[Zielauswertung, ...]) -> None:
        """A–C: je Ziel eine Kachel mit Kennzahl, Zielwert, Abweichung, Ampel und Details."""
        for spalte, kachel in zip(st.columns(len(kacheln)), kacheln, strict=True):
            with spalte, st.container(border=True):
                farbe, symbol, name = AMPEL_BADGES[kachel.ampel]
                st.badge(f"{name}: {kachel.ampel.value}", icon=symbol, color=farbe)
                st.metric(label=kachel.titel, value=kachel.kennzahl)
                st.markdown(f"**Ziel:** {kachel.zielwert}")
                if kachel.abweichung:
                    st.markdown(f"**Abweichung:** {kachel.abweichung}")
                if kachel.hinweis:
                    st.caption(kachel.hinweis)
                if kachel.details:
                    st.markdown("\n".join(f"- {d}" for d in kachel.details))

    def _verlaeufe(self, kacheln: tuple[Zielauswertung, ...]) -> None:
        """D und E: ein Diagramm je Ziel, das einen Verlauf liefert."""
        mit_verlauf = [k for k in kacheln if k.verlauf is not None]
        if not mit_verlauf:
            return
        spalten = st.columns(len(mit_verlauf))
        for bereich, spalte, kachel in zip(DIAGRAMM_BEREICHE, spalten, mit_verlauf, strict=False):
            with spalte:
                figur = self._diagramme.verlauf(
                    f"{bereich} · Verlauf {kachel.titel}", kachel.verlauf
                )
                st.plotly_chart(figur, key=f"verlauf_{bereich}")

    @staticmethod
    def _semesteruebersicht(viewmodel: DashboardViewModel) -> None:
        """F: je Semester eine Spalte, je Modul ein Balken in der Farbe seines Status."""
        st.subheader("F · Semesterübersicht")
        legende = " · ".join(
            f"{symbol} {status.value}" for status, (_, symbol) in STATUS_STILE.items()
        )
        st.caption(f"Legende: {legende}")
        # Teilzeitmodelle haben bis zu 12 Semester: auf Zeilen verteilen, gleichmäßig gefüllt.
        anzahl = len(viewmodel.semesterspalten)
        zeilen = max(1, -(-anzahl // SEMESTER_JE_ZEILE))
        breite = max(1, -(-anzahl // zeilen))
        for zeile in batched(viewmodel.semesterspalten, breite, strict=False):
            for spalte, semester in zip(st.columns(breite), zeile, strict=False):
                with spalte:
                    st.markdown(f"**{semester.bezeichnung}**")
                    st.html("".join(DashboardSeite._modulbalken(m) for m in semester.module))

    @staticmethod
    def _modulbalken(zeile: ModulZeile) -> str:
        """HTML eines Modulbalkens; Farbe plus Symbol und Statustext im Tooltip."""
        farbe, symbol = STATUS_STILE[zeile.status]
        titel = html.escape(f"{zeile.titel} – {zeile.status.value}, Versuch {zeile.versuch}")
        return (
            f'<div lang="de" title="{titel}" style="border-left: 6px solid {farbe}; '
            "background: rgba(128, 128, 128, 0.08); border-radius: 4px; padding: 4px 8px; "
            "margin-bottom: 4px; font-size: 0.8rem; line-height: 1.25; "
            'overflow-wrap: break-word; hyphens: auto;">'
            f"{symbol} <b>{html.escape(zeile.kuerzel)}</b><br>{html.escape(zeile.titel)}</div>"
        )

    @staticmethod
    def _aktuelle_module(zeilen: tuple[ModulZeile, ...]) -> None:
        """G: Tabelle der belegten, nicht bestandenen Module mit Versuchsnummer."""
        st.subheader("G · Aktuelle Module")
        if not zeilen:
            st.info("Zurzeit sind keine Module in Bearbeitung.")
            return
        st.dataframe(
            [
                {
                    "Kürzel": z.kuerzel,
                    "Modul": z.titel,
                    "Prüfungsform": z.pruefungsform,
                    "ECTS": z.ects,
                    "Versuch": z.versuch,
                    "Status": f"{STATUS_STILE[z.status][1]} {z.status.value}",
                }
                for z in zeilen
            ],
            hide_index=True,
        )
