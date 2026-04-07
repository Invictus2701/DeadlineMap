from datetime import datetime
from typing import Optional


class Evenement:
    """
    Représente un événement iCalendar pouvant être converti en Deadline.

    Correction : transformer_en_deadline() était une récursion infinie.
    La conversion réelle est déléguée au service (EvenementService).
    """

    def __init__(
        self,
        uid: str,
        dt_stamp: datetime,
        dt_debut: datetime,
        dt_fin: datetime,
        titre: str,
        description: str,
        lieux: str,
        sequence: int,
        evenement_id: int = None,
        source_id: int = None,
    ):
        self._evenement_id = evenement_id
        self._uid = uid
        self._dt_stamp = dt_stamp
        self._dt_debut = dt_debut
        self._dt_fin = dt_fin
        self._titre = titre
        self._description = description
        self._lieux = lieux
        self._sequence = sequence
        self._source_id = source_id

    # ── Getters ──────────────────────────────────────────────
    def get_evenement_id(self) -> int:
        return self._evenement_id

    def get_uid(self) -> str:
        return self._uid

    def get_dt_stamp(self) -> datetime:
        return self._dt_stamp

    def get_dt_debut(self) -> datetime:
        return self._dt_debut

    def get_dt_fin(self) -> datetime:
        return self._dt_fin

    def get_titre(self) -> str:
        return self._titre

    def get_description(self) -> str:
        return self._description

    def get_lieux(self) -> str:
        return self._lieux

    def get_sequence(self) -> int:
        return self._sequence

    def get_source_id(self) -> Optional[int]:
        return self._source_id

    def duree(self):
        """Retourne la durée de l'événement (dt_fin - dt_debut)."""
        return self._dt_fin - self._dt_debut

    def __repr__(self):
        return f"Evenement(uid={self._uid}, titre='{self._titre}', début={self._dt_debut})"
