"""Katalog des Studiengangs: Studiengang und Semester des Musterstudienplans."""

from domaene.fehler import ValidierungsFehler
from domaene.modul import Modul


def _text(wert: str, bezeichnung: str) -> str:
    """Prüft, dass `wert` ein nicht leerer Text ist, und gibt ihn bereinigt zurück."""
    if not isinstance(wert, str) or not wert.strip():
        raise ValidierungsFehler(f"{bezeichnung} darf nicht leer sein.")
    return wert.strip()


def _positiv(wert: int, bezeichnung: str) -> int:
    """Prüft, dass `wert` eine positive ganze Zahl ist, und gibt ihn zurück."""
    if isinstance(wert, bool) or not isinstance(wert, int) or wert <= 0:
        raise ValidierungsFehler(f"{bezeichnung} muss eine positive ganze Zahl sein.")
    return wert


class Semester:
    """Semester des Musterstudienplans.

    UML: Teil der Komposition Studiengang ◆ 1..* Semester; Aggregation Semester ◇ 1..* Modul.
    Das Semester ordnet Module nur zu, es besitzt sie nicht: Die Module gehören dem Studiengang
    und überleben eine Umplanung. Die Regel „ein Modul gehört 0..1 Semestern an“ prüft
    `Studiengang.modul_zuordnen()`, weil ein Semester die anderen Semester nicht kennt.
    """

    def __init__(self, nummer: int) -> None:
        """Erzeugt ein leeres Semester; vorgesehen ist `Studiengang.semester_anlegen()`.

        Args:
            nummer: Nummer im Musterstudienplan ab 1.

        Raises:
            ValidierungsFehler: Bei Nummer < 1.
        """
        self._nummer = _positiv(nummer, "Die Semesternummer")
        self._module: list[Modul] = []

    @property
    def nummer(self) -> int:
        """Nummer im Musterstudienplan."""
        return self._nummer

    @property
    def module(self) -> tuple[Modul, ...]:
        """Zugeordnete Module in Zuordnungsreihenfolge (Kopie)."""
        return tuple(self._module)

    def modul_zuordnen(self, modul: Modul) -> None:
        """Ordnet dem Semester ein Modul zu (Aggregation: das Modul wird nur referenziert).

        Args:
            modul: Das zuzuordnende Modul.

        Raises:
            ValidierungsFehler: Wenn das Modul diesem Semester schon zugeordnet ist.
        """
        if not isinstance(modul, Modul):
            raise ValidierungsFehler("Einem Semester können nur Module zugeordnet werden.")
        if any(m is modul for m in self._module):
            raise ValidierungsFehler(
                f"{modul.kuerzel} ist Semester {self._nummer} schon zugeordnet."
            )
        self._module.append(modul)


class Studiengang:
    """Studiengang als Katalog aus Semestern und Modulen, ohne persönliche Daten.

    UML: Komposition Studiengang ◆ 1..* Semester und ◆ 1..* Modul {kuerzel eindeutig}.
    Semester entstehen im Ganzen (`semester_anlegen()`); Module werden fertig übergeben und gehen
    in das alleinige Eigentum des Studiengangs über (`modul_aufnehmen()`, „Eigentum statt
    Erzeugung“, Entscheidung E14). Nach außen gibt es nur Tupel.
    """

    def __init__(
        self, bezeichnung: str, abschluss: str, gesamt_ects: int, regelstudienzeit_monate: int
    ) -> None:
        """Erzeugt einen leeren Studiengang.

        Args:
            bezeichnung: Name des Studiengangs.
            abschluss: Abschluss, z. B. „B.Sc.“.
            gesamt_ects: Für den Abschluss nötige ECTS.
            regelstudienzeit_monate: Regelstudienzeit in Monaten.

        Raises:
            ValidierungsFehler: Bei leeren Texten oder nicht positiven Zahlen.
        """
        self._bezeichnung = _text(bezeichnung, "Die Bezeichnung des Studiengangs")
        self._abschluss = _text(abschluss, "Der Abschluss")
        self._gesamt_ects = _positiv(gesamt_ects, "Die Gesamt-ECTS")
        self._regelstudienzeit_monate = _positiv(regelstudienzeit_monate, "Die Regelstudienzeit")
        # dict sichert {kuerzel eindeutig} und erhält die Einfügereihenfolge des Katalogs.
        self._module: dict[str, Modul] = {}
        self._semester: dict[int, Semester] = {}

    @property
    def bezeichnung(self) -> str:
        """Name des Studiengangs."""
        return self._bezeichnung

    @property
    def abschluss(self) -> str:
        """Abschluss, z. B. „B.Sc.“."""
        return self._abschluss

    @property
    def gesamt_ects(self) -> int:
        """Für den Abschluss nötige ECTS."""
        return self._gesamt_ects

    @property
    def regelstudienzeit_monate(self) -> int:
        """Regelstudienzeit in Monaten."""
        return self._regelstudienzeit_monate

    @property
    def module(self) -> tuple[Modul, ...]:
        """Alle Module in Katalogreihenfolge (Kopie)."""
        return tuple(self._module.values())

    @property
    def semester(self) -> tuple[Semester, ...]:
        """Alle Semester aufsteigend nach Nummer (Kopie)."""
        return tuple(self._semester[n] for n in sorted(self._semester))

    def modul_aufnehmen(self, modul: Modul) -> None:
        """Nimmt ein Modul in den Katalog auf; der Studiengang wird sein Eigentümer.

        Args:
            modul: Das aufzunehmende Modul.

        Raises:
            ValidierungsFehler: Wenn das Kürzel bereits vergeben ist.
        """
        if not isinstance(modul, Modul):
            raise ValidierungsFehler("In den Katalog können nur Module aufgenommen werden.")
        if modul.kuerzel in self._module:
            raise ValidierungsFehler(f"Das Modulkürzel {modul.kuerzel} ist bereits vergeben.")
        self._module[modul.kuerzel] = modul

    def semester_anlegen(self, nummer: int) -> Semester:
        """Legt ein Semester im Studiengang an (Komposition: Erzeugung im Ganzen).

        Args:
            nummer: Semesternummer ab 1, eindeutig im Studiengang.

        Returns:
            Das neue Semester.

        Raises:
            ValidierungsFehler: Wenn es die Nummer schon gibt oder sie ungültig ist.
        """
        semester = Semester(nummer)
        if nummer in self._semester:
            raise ValidierungsFehler(f"Semester {nummer} existiert bereits.")
        self._semester[nummer] = semester
        return semester

    def modul(self, kuerzel: str) -> Modul:
        """Sucht ein Modul des Katalogs über sein Kürzel.

        Args:
            kuerzel: Modulkürzel.

        Returns:
            Das Modul.

        Raises:
            ValidierungsFehler: Wenn es kein Modul mit diesem Kürzel gibt (Entscheidung E20).
        """
        try:
            return self._module[kuerzel]
        except KeyError:
            raise ValidierungsFehler(f"Im Studiengang gibt es kein Modul {kuerzel}.") from None

    def modul_zuordnen(self, kuerzel: str, semester_nummer: int) -> None:
        """Ordnet ein Modul des Katalogs einem Semester des Musterstudienplans zu.

        Ergänzung gegenüber dem Gesamt-UML (Entscheidung E15): Nur der Studiengang kennt alle
        Semester und kann deshalb die Multiplizität 0..1 auf der Semesterseite prüfen.

        Args:
            kuerzel: Kürzel eines Moduls dieses Studiengangs.
            semester_nummer: Nummer eines vorhandenen Semesters.

        Raises:
            ValidierungsFehler: Wenn Modul oder Semester nicht existieren oder das Modul schon
                einem Semester zugeordnet ist.
        """
        modul = self.modul(kuerzel)
        if semester_nummer not in self._semester:
            raise ValidierungsFehler(f"Semester {semester_nummer} existiert nicht.")
        for semester in self._semester.values():
            if any(m is modul for m in semester.module):
                raise ValidierungsFehler(
                    f"{kuerzel} ist bereits Semester {semester.nummer} zugeordnet."
                )
        self._semester[semester_nummer].modul_zuordnen(modul)

    def __repr__(self) -> str:
        """Kurzdarstellung für Fehlersuche und Testausgaben."""
        return f"Studiengang({self._abschluss} {self._bezeichnung}, {len(self._module)} Module)"
