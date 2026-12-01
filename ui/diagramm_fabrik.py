"""Plotly-Figuren für die Verlaufsdiagramme D und E.

Die Fabrik hält Plotly aus den Seiten heraus und legt fest, wie jede Reihenart aussieht. Die
Domäne liefert nur die Bedeutung der Reihen (`Reihenart`), nie Farben.
"""

from typing import Any

import plotly.graph_objects as go

from domaene.verlauf import Reihenart, Verlauf, Verlaufsreihe

# Farben aus einer auf Farbfehlsichtigkeit geprüften Palette; Soll bleibt neutral, das Ziel ist
# die geforderte rote Referenzlinie. Linienstile unterscheiden die Reihen zusätzlich zur Farbe.
BLAU = "#2a78d6"
ORANGE = "#eb6834"
AQUA = "#1baf7a"
GRAU = "#8a8984"
ROT = "#d03b3b"

STILE: dict[Reihenart, dict[str, Any]] = {
    Reihenart.IST: {
        "mode": "lines+markers",
        "line": {"color": BLAU, "width": 2, "shape": "hv"},
        "marker": {"size": 8},
    },
    Reihenart.SOLL: {"mode": "lines", "line": {"color": GRAU, "width": 2, "dash": "dash"}},
    Reihenart.PROGNOSE: {"mode": "lines", "line": {"color": ORANGE, "width": 2, "dash": "dot"}},
    Reihenart.EINZELWERT: {
        "mode": "markers",
        "marker": {"color": AQUA, "size": 9, "line": {"width": 1, "color": "white"}},
    },
    Reihenart.ZIEL: {"mode": "lines", "line": {"color": ROT, "width": 2}},
}


class DiagrammFabrik:
    """Erzeugt die Plotly-Diagramme des Dashboards.

    UML: Teil der Komposition DashboardSeite ◆ 1 DiagrammFabrik. Statt je einer Methode für D und
    E gibt es eine Methode für jeden Verlauf, den ein Ziel liefert (Entscheidung E22).
    """

    def verlauf(self, titel: str, verlauf: Verlauf) -> go.Figure:
        """Zeichnet alle Reihen eines Zielverlaufs in ein Liniendiagramm.

        Args:
            titel: Diagrammtitel.
            verlauf: Reihen und Einheit der Werteachse.

        Returns:
            Die Plotly-Figur mit Legende und Hover-Anzeige.
        """
        figur = go.Figure([self._spur(reihe) for reihe in verlauf.reihen])
        figur.update_layout(
            title={"text": titel, "font": {"size": 16}},
            yaxis_title=verlauf.einheit,
            hovermode="x unified",
            separators=",.",
            height=360,
            # Legende unter dem Diagramm: Oben würde sie bei schmalen Spalten den Titel verdecken.
            margin={"l": 10, "r": 10, "t": 50, "b": 80},
            legend={"orientation": "h", "yref": "container", "yanchor": "bottom", "y": 0, "x": 0},
        )
        figur.update_xaxes(showgrid=False, tickformat="%m/%Y")
        figur.update_yaxes(gridcolor="rgba(128, 128, 128, 0.2)", zeroline=False)
        return figur

    @staticmethod
    def _spur(reihe: Verlaufsreihe) -> go.Scatter:
        """Wandelt eine Reihe in eine Plotly-Spur; erst hier wird aus `Decimal` ein `float`."""
        return go.Scatter(
            x=[punkt.datum for punkt in reihe.punkte],
            y=[float(punkt.wert) for punkt in reihe.punkte],
            name=reihe.bezeichnung,
            hovertemplate="%{y:.2~f}",
            **STILE[reihe.art],
        )
