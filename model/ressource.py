from model.categorie_ressource import CategorieRessource


class Ressource:
    """
    Représente une ressource associée à une deadline
    (fichier, lien bibliothèque, lien web…).
    """

    def __init__(
        self,
        nom: str,
        description: str,
        lien: str,
        categorie: CategorieRessource,
        type_ressource: str = None,
        ressource_id: int = None,
    ):
        self._ressource_id = ressource_id
        self._nom = nom
        self._description = description
        self._lien = lien
        self._categorie = categorie
        self._type_ressource = type_ressource  # informations complémentaires libres

    # ── Getters ──────────────────────────────────────────────
    def get_ressource_id(self) -> int:
        return self._ressource_id

    def get_nom(self) -> str:
        return self._nom

    def get_description(self) -> str:
        return self._description

    def get_lien(self) -> str:
        return self._lien

    def get_categorie(self) -> CategorieRessource:
        return self._categorie

    def get_type_ressource(self) -> str:
        return self._type_ressource

    # ── Setters ──────────────────────────────────────────────
    def set_nom(self, nom: str):
        self._nom = nom

    def set_description(self, description: str):
        self._description = description

    def set_lien(self, lien: str):
        self._lien = lien

    def set_categorie(self, categorie: CategorieRessource):
        self._categorie = categorie

    def __repr__(self):
        return f"Ressource(id={self._ressource_id}, nom={self._nom}, catégorie={self._categorie})"
