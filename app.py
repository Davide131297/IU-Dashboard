"""Einstiegspunkt des Studien-Dashboards: `python app.py` (oder `streamlit run app.py`)."""

import os
import sys
from pathlib import Path

from streamlit.runtime.scriptrunner import get_script_run_ctx
from streamlit.web import cli

from ui.dashboard_app import DashboardApp

if __name__ == "__main__" and get_script_run_ctx(suppress_warning=True) is None:
    # Direkt mit `python app.py` aufgerufen: Streamlit-Server starten, der diese Datei ausführt.
    # Der Projektordner wird Arbeitsverzeichnis, damit `.streamlit/config.toml` immer gilt.
    projektordner = Path(__file__).resolve().parent
    os.chdir(projektordner)
    sys.argv = ["streamlit", "run", str(projektordner / "app.py")]
    sys.exit(cli.main())

DashboardApp().starten()
