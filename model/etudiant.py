from typing import List, Optional, Callable


class Etudiant:
    """
    Représente l'utilisateur principal de l'application.

    Corrections :
    - __init__ : deadline/source uniques n'étaient pas bien initialisés
    - modifier_deadline : utilisait dl_id comme attribut direct au lieu d'une méthode
    - filtre_deadline : la lambda était incorrecte
    - Ajout de méthodes de gestion des sources
    """

    def __init__(
        self,
        nom: str,
        prenom: str,
        email: str,
        mot_de_passe: str,
        etudiant_id: int = None,
        deadlines: Optional[List] = None,
        sources: Optional[List] = None,
    ):
        self._etudiant_id = etudiant_id
        self._nom = nom
        self._prenom = prenom
        self._email = email
        self._mot_de_passe = mot_de_passe
        self._deadlines: List = deadlines if deadlines is not None else []
        self._sources: List = sources if sources is not None else []

    # ── Getters ──────────────────────────────────────────────
    def get_etudiant_id(self) -> int:
        return self._etudiant_id

    def get_nom(self) -> str:
        return self._nom

    def get_prenom(self) -> str:
        return self._prenom

    def get_email(self) -> str:
        return self._email

    def get_deadlines(self) -> List:
        return list(self._deadlines)

    def get_sources(self) -> List:
        return list(self._sources)

    # ── Setters ──────────────────────────────────────────────
    def set_nom(self, nom: str):
        self._nom = nom

    def set_prenom(self, prenom: str):
        self._prenom = prenom

    def set_email(self, email: str):
        self._email = email

    def set_mot_de_passe(self, mot_de_passe: str):
        self._mot_de_passe = mot_de_passe

    # ── Gestion des deadlines ─────────────────────────────────
    def ajouter_deadline(self, deadline):
        self._deadlines.append(deadline)

    def supprimer_deadline(self, deadline):
        self._deadlines.remove(deadline)

    def modifier_deadline(self, deadline_modifiee):
        """
        Remplace dans la liste la deadline ayant le même ID
        (corrigé : l'original utilisait des attributs inexistants).
        """
        for i, dl in enumerate(self._deadlines):
            if dl.get_deadline_id() == deadline_modifiee.get_deadline_id():
                self._deadlines[i] = deadline_modifiee
                return
        raise ValueError("Deadline non trouvée.")

    def filtre_deadline(self, key_func: Optional[Callable] = None, reverse: bool = False) -> List:
        """
        Retourne une copie triée des deadlines.
        Par défaut trie par date d'échéance.
        (corrigé : la lambda originale était incorrecte)
        """
        tri = key_func if key_func is not None else lambda d: d.get_date_echeance()
        return sorted(self._deadlines, key=tri, reverse=reverse)

    def visualiser_deadlines(self, format_val: str = "liste") -> List:
        """Retourne les deadlines selon le format demandé (liste, calendrier, gantt)."""
        return self._deadlines

    # ── Gestion des sources ───────────────────────────────────
    def ajouter_source(self, source):
        self._sources.append(source)

    def supprimer_source(self, source):
        self._sources.remove(source)

    def __repr__(self):
        return f"Etudiant(id={self._etudiant_id}, nom='{self._nom}', prenom='{self._prenom}')"
