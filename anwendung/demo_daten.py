"""Beispielstudium, damit das Dashboard nach der Installation sofort Daten zeigt.

Die Modulkürzel sind frei erfunden; die Titel orientieren sich an typischen Modulen eines
Bachelorstudiengangs Softwareentwicklung. Studienbeginn und Prüfungstermine sind so gewählt, dass
das Dashboard Ende 2026 alle drei Ampelfarben-Arten zeigt: Z1 knapp (GELB), Z2 im Ziel (GRÜN),
Z3 mit einem offenen Fehlversuch (GELB).
"""

from datetime import date
from decimal import Decimal

from domaene.modul import Modul
from domaene.pruefungsleistung import Hausarbeit, Klausur, Portfolio, Pruefungsleistung
from domaene.student import Student
from domaene.studiengang import Studiengang
from domaene.studienziel import Notenziel, Versuchsziel, Zeitziel

#: Je Semester sechs Module à 5 ECTS: (Titel, Prüfungsform, formspezifischer Wert, benotet).
#: Die Prüfungsleistungen werden erst in `erzeugen()` instanziiert: Jedes Modul besitzt seine
#: eigene Prüfungsleistung (Komposition), auch wenn `erzeugen()` mehrfach aufgerufen wird.
MODULPLAN: tuple[tuple[tuple[str, type[Pruefungsleistung], int, bool], ...], ...] = (
    (
        ("Einführung in die Programmierung mit Python", Klausur, 90, True),
        ("Einführung in das wissenschaftliche Arbeiten", Hausarbeit, 10, False),
        ("Mathematik Grundlagen I", Klausur, 90, True),
        ("Technische Grundlagen der Informatik", Klausur, 90, True),
        ("Kollaboratives Arbeiten", Portfolio, 2, True),
        ("Betriebssysteme und Rechnernetze", Klausur, 90, True),
    ),
    (
        ("Objektorientierte Programmierung mit Java", Klausur, 120, True),
        ("Mathematik Grundlagen II", Klausur, 90, True),
        ("Algorithmen und Datenstrukturen", Klausur, 90, True),
        ("Datenmodellierung und Datenbanksysteme", Klausur, 90, True),
        ("Requirements Engineering", Hausarbeit, 15, True),
        ("Projekt: Java und Web-Entwicklung", Portfolio, 3, True),
    ),
    (
        ("Software Engineering", Klausur, 90, True),
        ("Statistik", Klausur, 90, True),
        ("Web-Programmierung", Portfolio, 3, True),
        ("Projekt: Software Engineering", Portfolio, 3, True),
        ("Datenschutz und IT-Sicherheit", Klausur, 90, True),
        ("Mobile Software Engineering", Hausarbeit, 15, True),
    ),
    (
        ("Softwarearchitektur", Hausarbeit, 15, True),
        ("Qualitätssicherung im Softwareprozess", Klausur, 90, True),
        ("Cloud Computing", Klausur, 90, True),
        ("Agiles Projektmanagement", Portfolio, 3, True),
        ("Projekt: Agile Softwareentwicklung", Portfolio, 3, True),
        ("User Experience", Hausarbeit, 12, True),
    ),
    (
        ("DevOps und Continuous Delivery", Portfolio, 3, True),
        ("Einführung in die Künstliche Intelligenz", Klausur, 90, True),
        ("Big-Data-Technologien", Klausur, 90, True),
        ("IT-Recht", Klausur, 60, True),
        ("Seminar: Aktuelle Themen der Softwareentwicklung", Hausarbeit, 15, True),
        ("Projekt: Cloud-native Anwendungen", Portfolio, 3, True),
    ),
    (
        ("Theoretische Informatik und formale Sprachen", Klausur, 120, True),
        ("Objektorientierte und funktionale Programmierung mit Python", Portfolio, 3, True),
        ("IT-Service-Management", Klausur, 90, True),
        ("Usability Engineering", Hausarbeit, 15, True),
        ("Seminar: Softwaretechnik", Hausarbeit, 15, True),
        ("Projekt: Softwareentwicklung im Team", Portfolio, 3, True),
    ),
)

#: Prüfungsverlauf je Kürzel: Versuche als (Termin, Note | bestanden | None für offen).
#: 32 Module bestanden, davon 15 in den zwölf Monaten vor Ende November 2026.
VERLAUF: dict[str, tuple[tuple[date, str | bool | None], ...]] = {
    "SWE101": ((date(2024, 5, 15), "1.7"),),
    "SWE102": ((date(2024, 6, 5), True),),
    "SWE103": ((date(2024, 6, 20), "2.3"),),
    "SWE104": ((date(2024, 7, 10), "1.7"),),
    "SWE105": ((date(2024, 7, 25), "1.3"),),
    "SWE106": ((date(2024, 8, 20), "2.0"),),
    "SWE201": ((date(2024, 10, 15), "1.7"),),
    # Wiederholungsversuch: im zweiten Versuch bestanden.
    "SWE202": ((date(2025, 1, 21), "5.0"), (date(2025, 4, 15), "2.7")),
    "SWE203": ((date(2024, 11, 12), "1.3"),),
    "SWE204": ((date(2024, 12, 10), "2.0"),),
    "SWE205": ((date(2025, 2, 18), "1.7"),),
    "SWE206": ((date(2025, 2, 25), "1.0"),),
    "SWE301": ((date(2025, 5, 15), "2.3"),),
    "SWE302": ((date(2025, 6, 12), "1.7"),),
    "SWE303": ((date(2025, 7, 10), "1.3"),),
    "SWE304": ((date(2025, 8, 7), "2.0"),),
    "SWE305": ((date(2025, 10, 16), "1.7"),),
    "SWE306": ((date(2025, 12, 11), "1.3"),),
    "SWE401": ((date(2026, 1, 15), "1.7"),),
    "SWE402": ((date(2026, 2, 12), "2.0"),),
    "SWE403": ((date(2026, 3, 12), "1.3"),),
    "SWE404": ((date(2026, 4, 16), "1.7"),),
    "SWE405": ((date(2026, 5, 14), "1.0"),),
    "SWE406": ((date(2026, 6, 11), "2.3"),),
    "SWE501": ((date(2026, 6, 25), "1.7"),),
    "SWE502": ((date(2026, 7, 9), "1.3"),),
    "SWE503": ((date(2026, 8, 13), "2.0"),),
    "SWE504": ((date(2026, 9, 10), "1.7"),),
    "SWE505": ((date(2026, 10, 8), "1.3"),),
    "SWE506": ((date(2026, 10, 29), "1.7"),),
    "SWE603": ((date(2026, 11, 5), "2.0"),),
    "SWE604": ((date(2026, 11, 19), "1.3"),),
    # Fehlversuch und angemeldeter, noch offener zweiter Versuch.
    "SWE601": ((date(2026, 10, 22), "5.0"), (date(2027, 1, 14), None)),
    # Belegt, Portfolio in Arbeit, noch kein Versuch.
    "SWE602": (),
}


class DemoDaten:
    """Erzeugt ein realistisches Beispielstudium (B.Sc. Softwareentwicklung, 180 ECTS).

    UML: Klasse mit statischer Methode `erzeugen()`; genutzt von
    `ErfassungService.demo_daten_anlegen_falls_leer()`.
    """

    @staticmethod
    def erzeugen() -> Student:
        """Baut Katalog, Ziele, Belegungen und Prüfungsversuche über die Domänenmethoden auf.

        Returns:
            Einen Studenten mit 6 Semestern à 6 Modulen, gemischten Prüfungsformen, einem
            unbenoteten Modul, einem Wiederholungsversuch und einem offenen Versuch.
        """
        studiengang = Studiengang("Softwareentwicklung", "B.Sc.", 180, 36)
        for semester_nummer, module in enumerate(MODULPLAN, start=1):
            studiengang.semester_anlegen(semester_nummer)
            for position, (titel, form, wert, benotet) in enumerate(module, start=1):
                kuerzel = f"SWE{semester_nummer}{position:02d}"
                studiengang.modul_aufnehmen(Modul(kuerzel, titel, 5, form(wert, benotet)))
                studiengang.modul_zuordnen(kuerzel, semester_nummer)
        student = Student(
            "Davide Chiffi",
            "32204560",
            date(2024, 3, 1),
            studiengang,
            [Zeitziel(date(2027, 2, 28)), Notenziel(Decimal("2.0")), Versuchsziel(2)],
        )
        for kuerzel, versuche in VERLAUF.items():
            belegung = student.belegen(studiengang.modul(kuerzel))
            for termin, ergebnis in versuche:
                if isinstance(ergebnis, str):
                    belegung.versuch_eintragen(termin, note=Decimal(ergebnis))
                else:
                    belegung.versuch_eintragen(termin, bestanden=ergebnis)
        return student
