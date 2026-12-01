"""Eigene Ausnahmen der Domäne.

Die Oberfläche fängt die Basisklasse `DomaenenFehler` ab und zeigt deren Text als Meldung,
nie als Traceback. Unterklassen unterscheiden die Fehlerarten für Tests und Aufrufer.
"""


class DomaenenFehler(Exception):
    """Basisklasse aller fachlichen Fehler; der Text ist für die Anzeige im UI formuliert."""


class ValidierungsFehler(DomaenenFehler):
    """Eine Eingabe oder Zustandsänderung verletzt eine fachliche Regel oder Multiplizität."""


class VersuchslimitErreicht(DomaenenFehler):
    """Für eine Belegung soll ein Versuch über `Belegung.MAX_VERSUCHE` hinaus eingetragen werden."""
