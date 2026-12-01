"""Kennzahlen für die drei Studienziele als reine Funktionen.

Jede Funktion bekommt alle Daten als Argumente, verändert nichts und liefert ein neues Ergebnis.
Dadurch sind die Rechenregeln ohne Datenbank und Oberfläche testbar (Phase 2, t07).

Gemeinsame Regeln:
    * Noten sind `Decimal`, nie `float`.
    * Nicht berechenbare Werte sind `None`, nie 0; daran erkennt ein Ziel den GRAU-Fall.
    * Es gibt kein `date.today()`: Der Stichtag wird immer übergeben. Gezählt werden nur
      Ergebnisse, deren Prüfungstermin am oder vor dem Stichtag liegt (Entscheidung E11).
    * Monate sind volle Kalendermonate (Entscheidung E16).
"""

import calendar
import math
from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal

from domaene.belegung import Belegung
from domaene.enums import ModulStatus
from domaene.modul import Modul
from domaene.verlauf import Verlaufspunkt

#: Durchschnittliche Tage je Monat (365,25 ÷ 12), um Prognosemonate in Tage umzurechnen.
TAGE_JE_MONAT = Decimal("30.44")

#: Länge des Zeitfensters für das ECTS-Tempo in Monaten.
TEMPO_FENSTER_MONATE = 12


def monate_zwischen(von: date, bis: date) -> int:
    """Zählt die vollen Kalendermonate zwischen zwei Daten.

    Ein Monat ist voll, wenn im Zielmonat mindestens der Tag des Startdatums erreicht ist
    (01.03. → 31.03. = 0, 01.03. → 01.04. = 1).

    Args:
        von: Startdatum.
        bis: Enddatum.

    Returns:
        Anzahl voller Monate, mindestens 0.
    """
    monate = (bis.year - von.year) * 12 + bis.month - von.month
    if bis.day < von.day:
        monate -= 1
    return max(monate, 0)


def monate_addieren(datum: date, monate: int) -> date:
    """Verschiebt ein Datum um ganze Kalendermonate.

    Gibt es den Tag im Zielmonat nicht, wird auf das Monatsende gekappt (31.01. + 1 = 28./29.02.).

    Args:
        datum: Ausgangsdatum.
        monate: Anzahl Monate, auch negativ.

    Returns:
        Das verschobene Datum.
    """
    index = datum.year * 12 + datum.month - 1 + monate
    jahr, monat = divmod(index, 12)
    letzter_tag = calendar.monthrange(jahr, monat + 1)[1]
    return date(jahr, monat + 1, min(datum.day, letzter_tag))


def erreichte_ects(belegungen: Iterable[Belegung], stichtag: date | None = None) -> int:
    """Summiert die ECTS aller bis zum Stichtag bestandenen Module.

    Unbenotete bestandene Module zählen mit.

    Args:
        belegungen: Belegungen des Studenten.
        stichtag: Stichtag oder `None` für alle Ergebnisse.

    Returns:
        Erreichte ECTS.
    """
    return sum(b.modul.ects for b in belegungen if b.bestanden_am(stichtag) is not None)


def _noten_und_ects(
    belegungen: Iterable[Belegung], stichtag: date | None
) -> list[tuple[date, Decimal, int]]:
    """Sammelt (Bestehensdatum, gültige Note, ECTS) der bestandenen benoteten Module."""
    werte = []
    for belegung in belegungen:
        note = belegung.gueltige_note_ermitteln(stichtag)
        datum = belegung.bestanden_am(stichtag)
        if note is not None and datum is not None:
            werte.append((datum, note, belegung.modul.ects))
    return sorted(werte, key=lambda wert: wert[0])


def _gewichteter_schnitt(werte: Iterable[tuple[date, Decimal, int]]) -> Decimal | None:
    """Berechnet Σ(Note × ECTS) ÷ Σ ECTS oder `None` ohne Werte."""
    summe_ects = 0
    summe_gewichtet = Decimal(0)
    for _, note, ects in werte:
        summe_ects += ects
        summe_gewichtet += note * ects
    if summe_ects == 0:
        return None
    return summe_gewichtet / summe_ects


def notendurchschnitt(
    belegungen: Iterable[Belegung], stichtag: date | None = None
) -> Decimal | None:
    """Berechnet den ECTS-gewichteten Notendurchschnitt.

    Ø = Σ(Note × ECTS) ÷ Σ ECTS über alle bestandenen benoteten Module.

    Args:
        belegungen: Belegungen des Studenten.
        stichtag: Stichtag oder `None` für alle Ergebnisse.

    Returns:
        Den exakten Durchschnitt oder `None`, wenn noch keine benotete Prüfung bestanden ist.
    """
    return _gewichteter_schnitt(_noten_und_ects(belegungen, stichtag))


def ects_tempo(belegungen: Iterable[Belegung], studienbeginn: date, stichtag: date) -> Decimal:
    """Berechnet das ECTS-Tempo in ECTS je Monat.

    Regel: ECTS der Module mit `bestanden_am()` in den letzten 12 Monaten vor dem Stichtag ÷ 12.
    Liegt der Studienbeginn weniger als 12 Monate zurück: bestandene ECTS ÷ Monate seit
    Studienbeginn (mindestens 1).

    Args:
        belegungen: Belegungen des Studenten.
        studienbeginn: Beginn des Studiums.
        stichtag: Stichtag der Auswertung.

    Returns:
        Tempo als `Decimal`, 0 bei fehlendem Fortschritt.
    """
    belegungen = tuple(belegungen)
    monate_seit_beginn = monate_zwischen(studienbeginn, stichtag)
    if monate_seit_beginn < TEMPO_FENSTER_MONATE:
        return Decimal(erreichte_ects(belegungen, stichtag)) / max(monate_seit_beginn, 1)
    fenster_beginn = monate_addieren(stichtag, -TEMPO_FENSTER_MONATE)
    ects_im_fenster = 0
    for belegung in belegungen:
        datum = belegung.bestanden_am(stichtag)
        if datum is not None and fenster_beginn < datum:
            ects_im_fenster += belegung.modul.ects
    return Decimal(ects_im_fenster) / TEMPO_FENSTER_MONATE


def prognose_abschluss(offene_ects: int, tempo: Decimal, stichtag: date) -> date | None:
    """Prognostiziert das Abschlussdatum.

    Prognose = Stichtag + offene ECTS ÷ Tempo Monate; Monate × 30,44 Tage, aufgerundet auf ganze
    Tage (vorsichtige Schätzung, Entscheidung E16).

    Args:
        offene_ects: Noch fehlende ECTS.
        tempo: ECTS-Tempo je Monat.
        stichtag: Stichtag der Auswertung.

    Returns:
        Das Prognosedatum, den Stichtag bei 0 offenen ECTS oder `None` bei Tempo 0.
    """
    if offene_ects <= 0:
        return stichtag
    if tempo <= 0:
        return None
    tage = math.ceil(Decimal(offene_ects) / tempo * TAGE_JE_MONAT)
    # Kappen statt OverflowError: Bei winzigem Tempo läge die Prognose sonst nach dem Jahr 9999.
    return stichtag + timedelta(days=min(tage, (date.max - stichtag).days))


def letztes_bestanden_am(belegungen: Iterable[Belegung], stichtag: date) -> date | None:
    """Liefert das späteste Bestehensdatum bis zum Stichtag.

    Sind alle ECTS erreicht, ist das der tatsächliche Abschluss (Entscheidung E17).

    Args:
        belegungen: Belegungen des Studenten.
        stichtag: Stichtag der Auswertung.

    Returns:
        Das Datum oder `None`, wenn noch nichts bestanden ist.
    """
    daten = [d for b in belegungen if (d := b.bestanden_am(stichtag)) is not None]
    return max(daten, default=None)


def soll_ects(gesamt_ects: int, studienbeginn: date, zieldatum: date, stichtag: date) -> int:
    """Berechnet die am Stichtag planmäßig erreichten ECTS.

    Soll = ⌊Gesamt-ECTS × Monate seit Beginn ÷ Monate von Beginn bis Zieldatum⌋, höchstens
    Gesamt-ECTS (Entscheidung E16).

    Args:
        gesamt_ects: ECTS für den Abschluss.
        studienbeginn: Beginn des Studiums.
        zieldatum: Geplanter Abschluss.
        stichtag: Stichtag der Auswertung.

    Returns:
        Soll-ECTS als ganze Zahl.
    """
    monate_gesamt = monate_zwischen(studienbeginn, zieldatum)
    if monate_gesamt <= 0:
        return gesamt_ects
    monate_seit_beginn = monate_zwischen(studienbeginn, stichtag)
    return min(gesamt_ects, gesamt_ects * monate_seit_beginn // monate_gesamt)


def offene_benotete_ects(
    module: Iterable[Modul], belegungen: Iterable[Belegung], stichtag: date | None = None
) -> int:
    """Summiert die ECTS der benoteten Module, die am Stichtag noch nicht bestanden sind.

    Berücksichtigt auch nicht belegte Module des Katalogs.

    Args:
        module: Alle Module des Studiengangs.
        belegungen: Belegungen des Studenten.
        stichtag: Stichtag oder `None` für alle Ergebnisse.

    Returns:
        Offene benotete ECTS.
    """
    bestanden = {b.modul.kuerzel for b in belegungen if b.bestanden_am(stichtag) is not None}
    return sum(m.ects for m in module if m.pruefungsleistung.benotet and m.kuerzel not in bestanden)


def benoetigter_schnitt(
    ziel_note: Decimal,
    belegungen: Iterable[Belegung],
    offene_benotete_ects: int,
    stichtag: date | None = None,
) -> Decimal | None:
    """Berechnet den Durchschnitt, der in den offenen benoteten Modulen noch nötig ist.

    Benötigter Ø = (Ziel × (ECTS benotet bestanden + ECTS benotet offen) − Σ(Note × ECTS))
    ÷ ECTS benotet offen.

    Args:
        ziel_note: Angestrebter Gesamtdurchschnitt.
        belegungen: Belegungen des Studenten.
        offene_benotete_ects: ECTS der noch offenen benoteten Module.
        stichtag: Stichtag oder `None` für alle Ergebnisse.

    Returns:
        Den benötigten Durchschnitt oder `None`, wenn keine benoteten ECTS mehr offen sind.
    """
    if offene_benotete_ects <= 0:
        return None
    werte = _noten_und_ects(belegungen, stichtag)
    ects_bestanden = sum(ects for _, _, ects in werte)
    summe_gewichtet = sum((note * ects for _, note, ects in werte), Decimal(0))
    gesamt = ziel_note * (ects_bestanden + offene_benotete_ects)
    return (gesamt - summe_gewichtet) / offene_benotete_ects


def module_vor_versuch(belegungen: Iterable[Belegung], versuch_nr: int, stichtag: date) -> int:
    """Zählt die Module, deren nächster (oder laufender) Versuch `versuch_nr` ist.

    Args:
        belegungen: Belegungen des Studenten.
        versuch_nr: Gesuchte Versuchsnummer, z. B. 2 oder 3.
        stichtag: Stichtag der Auswertung.

    Returns:
        Anzahl der Module.
    """
    return sum(1 for b in belegungen if b.naechster_versuch(stichtag) == versuch_nr)


def endgueltig_nicht_bestanden(belegungen: Iterable[Belegung], stichtag: date) -> int:
    """Zählt die Module, deren letzter möglicher Versuch nicht bestanden ist.

    Args:
        belegungen: Belegungen des Studenten.
        stichtag: Stichtag der Auswertung.

    Returns:
        Anzahl der endgültig nicht bestandenen Module.
    """
    return sum(
        1
        for b in belegungen
        if b.status_ermitteln(stichtag) is ModulStatus.NICHT_BESTANDEN
        and b.naechster_versuch(stichtag) is None
    )


def erstversuch_quote(belegungen: Iterable[Belegung], stichtag: date) -> Decimal | None:
    """Berechnet den Anteil der im ersten Versuch bestandenen Module.

    Grundlage sind alle Module, deren erster Versuch bis zum Stichtag ein Ergebnis hat.

    Args:
        belegungen: Belegungen des Studenten.
        stichtag: Stichtag der Auswertung.

    Returns:
        Anteil zwischen 0 und 1 oder `None`, wenn noch kein Versuch abgelegt ist.
    """
    abgelegt = 0
    bestanden = 0
    for belegung in belegungen:
        versuche = belegung.versuche_bis(stichtag)
        if versuche and not versuche[0].ist_offen():
            abgelegt += 1
            bestanden += 1 if versuche[0].bestanden else 0
    if abgelegt == 0:
        return None
    return Decimal(bestanden) / abgelegt


def ects_verlauf(
    belegungen: Iterable[Belegung], studienbeginn: date, stichtag: date
) -> tuple[Verlaufspunkt, ...]:
    """Liefert die kumulierten ECTS je Bestehensdatum (Reihe „Ist“ in Diagramm D).

    Der Verlauf beginnt mit 0 ECTS am Studienbeginn und endet am Stichtag.

    Args:
        belegungen: Belegungen des Studenten.
        studienbeginn: Beginn des Studiums.
        stichtag: Stichtag der Auswertung.

    Returns:
        Punkte in zeitlicher Reihenfolge.
    """
    ects_je_datum: dict[date, int] = {}
    for belegung in belegungen:
        datum = belegung.bestanden_am(stichtag)
        if datum is not None:
            ects_je_datum[datum] = ects_je_datum.get(datum, 0) + belegung.modul.ects
    punkte = [Verlaufspunkt(studienbeginn, Decimal(0))]
    summe = 0
    for datum in sorted(ects_je_datum):
        summe += ects_je_datum[datum]
        punkte.append(Verlaufspunkt(datum, Decimal(summe)))
    if stichtag > punkte[-1].datum:
        punkte.append(Verlaufspunkt(stichtag, Decimal(summe)))
    return tuple(punkte)


def noten_einzelwerte(belegungen: Iterable[Belegung], stichtag: date) -> tuple[Verlaufspunkt, ...]:
    """Liefert jede gültige Note zu ihrem Bestehensdatum (Punkte in Diagramm E).

    Args:
        belegungen: Belegungen des Studenten.
        stichtag: Stichtag der Auswertung.

    Returns:
        Punkte in zeitlicher Reihenfolge.
    """
    return tuple(
        Verlaufspunkt(datum, note) for datum, note, _ in _noten_und_ects(belegungen, stichtag)
    )


def schnitt_verlauf(belegungen: Iterable[Belegung], stichtag: date) -> tuple[Verlaufspunkt, ...]:
    """Liefert den kumulierten Notendurchschnitt nach jedem Bestehensdatum (Linie in Diagramm E).

    Args:
        belegungen: Belegungen des Studenten.
        stichtag: Stichtag der Auswertung.

    Returns:
        Punkte in zeitlicher Reihenfolge, je Datum einer.
    """
    werte = _noten_und_ects(belegungen, stichtag)
    punkte: list[Verlaufspunkt] = []
    for index, (datum, _, _) in enumerate(werte):
        ist_letzter_des_tages = index + 1 == len(werte) or werte[index + 1][0] != datum
        if ist_letzter_des_tages:
            schnitt = _gewichteter_schnitt(werte[: index + 1])
            if schnitt is not None:
                punkte.append(Verlaufspunkt(datum, schnitt))
    return tuple(punkte)
