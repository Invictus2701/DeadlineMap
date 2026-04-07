from typing import List, Optional
from model.categorie_source import CategorieSource


class Source:
    """
    Représente un calendrier/agenda externe auquel un étudiant peut s'abonner.

    Corrections :
    - s_abonner / se_desabonner : récursions infinies → logique réelle
    - Ajout d'une liste d'événements et de getters/setters
    """

    def __init__(
        self,
        nom: str,
        categorie: CategorieSource,
        url: str,
        etat: bool = True,
        event_list: Optional[List] = None,
        source_id: int = None,
    ):
        self._source_id = source_id
        self._nom = nom
        self._categorie = categorie
        self._url = url
        self._etat = etat  # True = abonné
        self._event_list: List = event_list if event_list is not None else []

    # ── Getters ──────────────────────────────────────────────
    def get_source_id(self) -> int:
        return self._source_id

    def get_nom(self) -> str:
        return self._nom

    def get_categorie(self) -> CategorieSource:
        return self._categorie

    def get_url(self) -> str:
        return self._url

    def get_etat(self) -> bool:
        return self._etat

    def get_event_list(self) -> List:
        return list(self._event_list)

    # ── Setters ──────────────────────────────────────────────
    def set_nom(self, nom: str):
        self._nom = nom

    def set_categorie(self, categorie: CategorieSource):
        self._categorie = categorie

    def set_url(self, url: str):
        self._url = url

    # ── Méthodes métier ──────────────────────────────────────
    def s_abonner(self):
        """Active l'abonnement à cette source (corrigé : était récursif)."""
        self._etat = True

    def se_desabonner(self):
        """Désactive l'abonnement à cette source (corrigé : était récursif)."""
        self._etat = False

    def est_abonne(self) -> bool:
        return self._etat

    def ajouter_evenement(self, evenement):
        self._event_list.append(evenement)

    def __repr__(self):
        return f"Source(id={self._source_id}, nom='{self._nom}', abonné={self._etat})"
