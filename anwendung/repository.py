"""Schnittstelle für das Laden und Speichern des Studiums (Dependency Inversion)."""

from abc import ABC, abstractmethod

from domaene.student import Student


class StudiumRepository(ABC):
    """Abstrakte Schnittstelle zum Speichermedium.

    UML: «interface» (ABC) im Paket `anwendung`; `SqliteStudiumRepository` aus `persistenz`
    realisiert sie. Die Anwendung hängt damit nur von dieser Abstraktion ab, nicht von `sqlite3`.
    Eine abstrakte Klasse statt eines `Protocol`, weil nur sie erzwingt, dass eine Unterklasse alle
    Methoden umsetzt (Phase 2, t06). Der Student wird mit Katalog als Ganzes geladen und
    gespeichert.
    """

    @abstractmethod
    def laden(self) -> Student | None:
        """Lädt den Studenten mit Studiengang, Zielen, Belegungen und Versuchen.

        Returns:
            Den Studenten oder `None`, wenn noch keine Daten gespeichert sind.
        """

    @abstractmethod
    def speichern(self, student: Student) -> None:
        """Speichert den Studenten vollständig und ersetzt den bisherigen Stand.

        Args:
            student: Der zu speichernde Student.
        """

    @abstractmethod
    def ist_leer(self) -> bool:
        """Gibt an, ob noch kein Student gespeichert ist.

        Returns:
            `True`, wenn das Speichermedium keine Studiendaten enthält.
        """
