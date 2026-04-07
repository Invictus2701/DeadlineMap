from datetime import datetime, timedelta
from typing import List, Optional


class Deadline:
    """
    Représente une deadline avec ses sous-deadlines, rappels et ressources associées.

    Corrections apportées :
    - ajouter_sous_deadline : prenait self au lieu de l'objet à ajouter
    - modifier_sous_deadline : corps vide → implémenté
    - supprimer_rappel : récursion infinie → suppression réelle
    - Ajout des getters/setters manquants
    - Ajout de ajouter_rappel / supprimer_ressource
    """

    def __init__(
        self,
        titre: str,
        description: str,
        categorie,
        temps_estime: timedelta,
        createur,
        date_echeance: datetime,
        ressources: Optional[List] = None,
        rappels: Optional[List] = None,
        sous_deadlines: Optional[List] = None,
        deadline_id: int = None,
    ):
        self._deadline_id = deadline_id
        self._titre = titre
        self._description = description
        self._categorie = categorie
        self._temps_estime = temps_estime
        self._createur = createur
        self._date_echeance = date_echeance
        self._ressources: List = ressources if ressources is not None else []
        self._rappels: List = rappels if rappels is not None else []
        self._sous_deadlines: List["Deadline"] = sous_deadlines if sous_deadlines is not None else []

    # ── Getters ──────────────────────────────────────────────
    def get_deadline_id(self) -> int:
        return self._deadline_id

    def get_titre(self) -> str:
        return self._titre

    def get_description(self) -> str:
        return self._description

    def get_categorie(self):
        return self._categorie

    def get_temps_estime(self) -> timedelta:
        return self._temps_estime

    def get_createur(self):
        return self._createur

    def get_date_echeance(self) -> datetime:
        return self._date_echeance

    def get_ressources(self) -> List:
        return list(self._ressources)

    def get_rappels(self) -> List:
        return list(self._rappels)

    def get_sous_deadlines(self) -> List["Deadline"]:
        return list(self._sous_deadlines)

    # ── Setters ──────────────────────────────────────────────
    def set_titre(self, titre: str):
        self._titre = titre

    def set_description(self, description: str):
        self._description = description

    def set_categorie(self, categorie):
        self._categorie = categorie

    def set_temps_estime(self, temps_estime: timedelta):
        self._temps_estime = temps_estime

    def set_date_echeance(self, date_echeance: datetime):
        self._date_echeance = date_echeance

    # ── Gestion des sous-deadlines ────────────────────────────
    def ajouter_sous_deadline(self, sous_deadline: "Deadline"):
        """Ajoute une sous-deadline à la liste (corrigé : était self au lieu de l'argument)."""
        if sous_deadline is self:
            raise ValueError("Une deadline ne peut pas être sa propre sous-deadline.")
        self._sous_deadlines.append(sous_deadline)

    def supprimer_sous_deadline(self, sous_deadline: "Deadline"):
        """Supprime une sous-deadline de la liste."""
        self._sous_deadlines.remove(sous_deadline)

    def modifier_sous_deadline(self, ancienne: "Deadline", nouvelle: "Deadline"):
        """
        Remplace ancienne sous-deadline par nouvelle dans la liste.
        (corrigé : corps vide dans l'original)
        """
        for i, sdl in enumerate(self._sous_deadlines):
            if sdl is ancienne or sdl.get_deadline_id() == ancienne.get_deadline_id():
                self._sous_deadlines[i] = nouvelle
                return
        raise ValueError("Sous-deadline non trouvée.")

    # ── Gestion des rappels ───────────────────────────────────
    def ajouter_rappel(self, rappel):
        self._rappels.append(rappel)

    def supprimer_rappel(self, rappel):
        """Supprime un rappel précis (corrigé : était une récursion infinie)."""
        self._rappels.remove(rappel)

    def modifier_rappel(self, new_date, new_message: str, rappel):
        """Délègue la modification au Rappel concerné."""
        rappel.modifier(date=new_date, message=new_message)

    # ── Gestion des ressources ────────────────────────────────
    def ajouter_ressource(self, ressource):
        self._ressources.append(ressource)

    def supprimer_ressource(self, ressource):
        self._ressources.remove(ressource)

    # ── Modification globale ──────────────────────────────────
    def modifier_deadline(self, deadline: "Deadline"):
        """Met à jour tous les champs de cette deadline à partir d'une autre."""
        self._titre = deadline.get_titre()
        self._description = deadline.get_description()
        self._categorie = deadline.get_categorie()
        self._temps_estime = deadline.get_temps_estime()
        self._date_echeance = deadline.get_date_echeance()

    def __repr__(self):
        return f"Deadline(id={self._deadline_id}, titre='{self._titre}', échéance={self._date_echeance})"
