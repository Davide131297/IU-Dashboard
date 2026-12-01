"""Erfassungsseite: Modul belegen, Versuch anmelden, Ergebnis nachtragen, Ziele ändern."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal

import streamlit as st

from anwendung.erfassung_service import ErfassungService
from anwendung.view_models import ModulAuswahl
from domaene.fehler import DomaenenFehler
from domaene.pruefungsversuch import NOTENSTUFEN
from domaene.studienziel import Notenziel, Versuchsziel, Zeitziel

#: Schlüssel im Session State für die Erfolgsmeldung nach dem Neuladen der Seite.
MELDUNG = "erfassung_meldung"

KEIN_ERGEBNIS = "noch kein Ergebnis"
BESTANDEN = "bestanden"
NICHT_BESTANDEN = "nicht bestanden"


def _note_text(note: Decimal) -> str:
    """Formatiert eine Notenstufe mit Dezimalkomma, z. B. „1,3“."""
    return f"{note:f}".replace(".", ",")


class ErfassungSeite:
    """Formulare der Erfassung; enthält keine Fachlogik.

    UML: Assoziation → 1 ErfassungService. Fehler der Domäne erscheinen als `st.error`, nie als
    Traceback. Bei benoteten Modulen gibt es nur ein Notenfeld, bei unbenoteten nur „bestanden /
    nicht bestanden“.
    """

    def __init__(self, service: ErfassungService) -> None:
        """Erzeugt die Seite.

        Args:
            service: Führt die Erfassungen aus.
        """
        self._service = service

    def anzeigen(self) -> None:
        """Rendert die vier Formulare in Reitern."""
        st.title("Erfassung")
        meldung = st.session_state.pop(MELDUNG, None)
        if meldung:
            st.success(meldung)
        try:
            daten = self._service.erfassungsdaten()
        except DomaenenFehler as fehler:
            st.error(str(fehler))
            return
        belegen, versuch, ergebnis, ziele = st.tabs(
            ["Modul belegen", "Versuch anmelden", "Ergebnis nachtragen", "Ziele ändern"]
        )
        with belegen:
            self._modul_belegen(daten.belegbar)
        with versuch:
            self._versuch_anmelden(daten.versuch_moeglich)
        with ergebnis:
            self._ergebnis_nachtragen(daten.ergebnis_offen)
        with ziele:
            self._ziele_aendern()

    def _modul_belegen(self, module: tuple[ModulAuswahl, ...]) -> None:
        """Formular „Modul belegen“ für noch nicht belegte Module."""
        if not module:
            st.info("Alle Module des Studiengangs sind bereits belegt.")
            return
        with st.form("form_belegen"):
            modul = st.selectbox("Modul", module, format_func=lambda m: m.anzeige)
            if st.form_submit_button("Modul belegen", key="knopf_belegen"):
                self._ausfuehren(
                    lambda: self._service.modul_belegen(modul.kuerzel),
                    f"{modul.kuerzel} ist jetzt belegt.",
                )

    def _versuch_anmelden(self, module: tuple[ModulAuswahl, ...]) -> None:
        """Formular „Versuch anmelden“, wahlweise gleich mit Ergebnis."""
        if not module:
            st.info("Kein belegtes Modul erlaubt gerade einen neuen Versuch.")
            return
        # Die Auswahl steht außerhalb des Formulars: Sie entscheidet, welches Ergebnisfeld folgt.
        modul = st.selectbox(
            "Modul",
            module,
            format_func=lambda m: f"{m.anzeige} ({m.naechster_versuch}. Versuch)",
            key="auswahl_versuch",
        )
        with st.form("form_versuch"):
            termin = st.date_input(
                "Prüfungstermin bzw. Abgabedatum", format="DD.MM.YYYY", key="termin_versuch"
            )
            note, bestanden = self._ergebnisfeld(modul, mit_offen=True, key="ergebnis_versuch")
            if st.form_submit_button("Versuch eintragen", key="knopf_versuch"):
                self._ausfuehren(
                    lambda: self._service.versuch_eintragen(modul.kuerzel, termin, note, bestanden),
                    f"{modul.naechster_versuch}. Versuch für {modul.kuerzel} eingetragen.",
                )

    def _ergebnis_nachtragen(self, module: tuple[ModulAuswahl, ...]) -> None:
        """Formular „Ergebnis nachtragen“ für den offenen Versuch eines Moduls."""
        if not module:
            st.info("Es gibt keinen angemeldeten Versuch ohne Ergebnis.")
            return
        modul = st.selectbox(
            "Modul mit offenem Versuch",
            module,
            format_func=lambda m: f"{m.anzeige} ({m.naechster_versuch}. Versuch)",
            key="auswahl_ergebnis",
        )
        with st.form("form_ergebnis"):
            note, bestanden = self._ergebnisfeld(modul, mit_offen=False, key="ergebnis_nachtrag")
            if st.form_submit_button("Ergebnis speichern", key="knopf_ergebnis"):
                self._ausfuehren(
                    lambda: self._service.ergebnis_nachtragen(modul.kuerzel, note, bestanden),
                    f"Ergebnis für {modul.kuerzel} gespeichert.",
                )

    def _ziele_aendern(self) -> None:
        """Je ein Formular für Z1–Z3, vorbelegt mit den aktuellen Zielwerten."""
        zeitziel = self._service.ziel(Zeitziel)
        notenziel = self._service.ziel(Notenziel)
        versuchsziel = self._service.ziel(Versuchsziel)
        with st.form("form_zeitziel"):
            ziel_datum = st.date_input(
                "Z1: geplanter Abschluss",
                value=zeitziel.ziel_datum if zeitziel else date.today(),
                format="DD.MM.YYYY",
                key="ziel_datum",
            )
            if st.form_submit_button("Zeitziel speichern", key="knopf_zeitziel"):
                self._ausfuehren(
                    lambda: self._service.ziel_aendern(Zeitziel(ziel_datum)),
                    "Zeitziel gespeichert.",
                )
        with st.form("form_notenziel"):
            ziel_note = st.number_input(
                "Z2: angestrebter Notendurchschnitt",
                min_value=1.0,
                max_value=4.0,
                step=0.1,
                format="%.1f",
                value=float(notenziel.ziel_note) if notenziel else 2.0,
                key="ziel_note",
            )
            if st.form_submit_button("Notenziel speichern", key="knopf_notenziel"):
                # Über den formatierten Text, damit aus dem float-Widget ein exakter Decimal wird.
                self._ausfuehren(
                    lambda: self._service.ziel_aendern(Notenziel(Decimal(f"{ziel_note:.1f}"))),
                    "Notenziel gespeichert.",
                )
        with st.form("form_versuchsziel"):
            optionen = (1, 2, 3)
            aktuell = versuchsziel.max_versuche_je_modul if versuchsziel else 2
            max_versuche = st.selectbox(
                "Z3: höchstens benötigte Versuche je Modul",
                optionen,
                index=optionen.index(aktuell),
                key="ziel_versuche",
            )
            if st.form_submit_button("Versuchsziel speichern", key="knopf_versuchsziel"):
                self._ausfuehren(
                    lambda: self._service.ziel_aendern(Versuchsziel(max_versuche)),
                    "Versuchsziel gespeichert.",
                )

    @staticmethod
    def _ergebnisfeld(
        modul: ModulAuswahl, mit_offen: bool, key: str
    ) -> tuple[Decimal | None, bool | None]:
        """Zeigt ein Notenfeld (benotet) oder bestanden/nicht bestanden (unbenotet).

        Returns:
            (Note, bestanden); nicht zutreffende oder leere Angaben sind `None`.
        """
        offen = [KEIN_ERGEBNIS] if mit_offen else []
        if modul.benotet:
            optionen = [*offen, *(_note_text(n) for n in NOTENSTUFEN)]
            auswahl = st.selectbox("Note", optionen, key=f"{key}_note_{modul.kuerzel}")
            note = None if auswahl == KEIN_ERGEBNIS else Decimal(auswahl.replace(",", "."))
            return note, None
        optionen = [*offen, BESTANDEN, NICHT_BESTANDEN]
        auswahl = st.radio(
            "Ergebnis", optionen, horizontal=True, key=f"{key}_bestanden_{modul.kuerzel}"
        )
        bestanden = None if auswahl == KEIN_ERGEBNIS else auswahl == BESTANDEN
        return None, bestanden

    @staticmethod
    def _ausfuehren(aktion: Callable[[], None], erfolg: str) -> None:
        """Führt eine Erfassung aus; Domänenfehler werden als Meldung angezeigt."""
        try:
            aktion()
        except DomaenenFehler as fehler:
            st.error(str(fehler))
            return
        st.session_state[MELDUNG] = erfolg
        st.rerun()
