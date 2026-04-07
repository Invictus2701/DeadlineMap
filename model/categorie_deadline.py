from model.priorite import Priorite


class CategorieDeadline:
    """
    Représente une catégorie de deadline (ex : Examen, Devoir, Projet…)
    avec un niveau de priorité associé.
    """

    def __init__(self, libelle: str, priorite: Priorite, categorie_id: int = None):
        self._categorie_id = categorie_id
        self._libelle = libelle
        self._priorite = priorite

    # ── Getters ──────────────────────────────────────────────
    def get_categorie_id(self) -> int:
        return self._categorie_id

    def get_libelle(self) -> str:
        return self._libelle

    def get_priorite(self) -> Priorite:
        return self._priorite

    # ── Setters ──────────────────────────────────────────────
    def set_libelle(self, libelle: str):
        self._libelle = libelle

    def set_priorite(self, priorite: Priorite):
        self._priorite = priorite

    def __repr__(self):
        return f"CategorieDeadline(id={self._categorie_id}, libelle='{self._libelle}', priorité={self._priorite})"
