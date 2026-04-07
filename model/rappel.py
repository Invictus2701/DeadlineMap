from datetime import datetime


class Rappel:
    """
    Représente un rappel associé à une deadline.
    """

    def __init__(self, date: datetime, message: str, est_envoyee: bool = False, rappel_id: int = None):
        self._rappel_id = rappel_id
        self._date = date
        self._message = message
        self._est_envoyee = est_envoyee

    # ── Getters ──────────────────────────────────────────────
    def get_rappel_id(self) -> int:
        return self._rappel_id

    def get_date(self) -> datetime:
        return self._date

    def get_message(self) -> str:
        return self._message

    def est_envoyee(self) -> bool:
        return self._est_envoyee

    # ── Setters ──────────────────────────────────────────────
    def set_date(self, date: datetime):
        self._date = date

    def set_message(self, message: str):
        self._message = message

    def set_est_envoyee(self, valeur: bool):
        self._est_envoyee = valeur

    # ── Méthodes métier ──────────────────────────────────────
    def envoyer_rappel(self) -> bool:
        """Marque le rappel comme envoyé si ce n'est pas encore le cas."""
        if not self._est_envoyee:
            self._est_envoyee = True
        return self._est_envoyee

    def modifier(self, date: datetime = None, message: str = None):
        """Met à jour les champs fournis."""
        if date is not None:
            self._date = date
        if message is not None:
            self._message = message

    def __repr__(self):
        return f"Rappel(id={self._rappel_id}, date={self._date}, envoyé={self._est_envoyee})"
