from datetime import datetime, timedelta
from typing import List

from model.deadline import Deadline
from repositories.deadline_repository import DeadlineRepository
from repositories.categorie_deadline_repository import CategorieDeadlineRepository
# NOUVEAU : on importe nos helpers de timezone (voir utils/datetime_utils.py)
# - maintenant_utc() : renvoie l'heure actuelle en UTC (toujours "aware")
# - assurer_utc()    : convertit n'importe quel datetime en UTC
from utils.datetime_utils import maintenant_utc, assurer_utc


class DeadlineService:
    """
    Logique métier pour la gestion des deadlines, sous-deadlines,
    rappels et ressources associées.
    """

    def __init__(self):
        self._repo = DeadlineRepository()
        self._cat_repo = CategorieDeadlineRepository()

    # ── CRUD Deadline ─────────────────────────────────────────
    def creer_deadline(
        self,
        etudiant_id: int,
        titre: str,
        description: str,
        categorie_id: int,
        temps_estime_heures: float,
        date_echeance: datetime,
    ) -> Deadline:
        # --- CORRIGÉ : gestion propre des timezones ---
        #
        # AVANT (bugué) :
        #   date_echeance <= datetime.now(tz=date_echeance.tzinfo)
        #   → Si date_echeance est "naive" (pas de timezone), tzinfo vaut None,
        #     et datetime.now(tz=None) renvoie aussi un naive. Ça marche par chance.
        #   → Mais si la date arrive "aware" (avec timezone), et qu'on la compare
        #     avec une valeur de la DB qui est "aware" en UTC, ça peut donner
        #     des résultats incohérents.
        #
        # APRÈS (corrigé) :
        #   On normalise la date en UTC avec assurer_utc(), puis on compare
        #   avec maintenant_utc(). Les deux sont "aware" en UTC → pas d'erreur.
        date_echeance = assurer_utc(date_echeance)
        if date_echeance <= maintenant_utc():
            raise ValueError("La date d'échéance doit être dans le futur.")

        categorie = self._cat_repo.find_by_id(categorie_id) if categorie_id else None
        temps_estime = timedelta(hours=temps_estime_heures) if temps_estime_heures else None
        deadline = Deadline(
            titre=titre,
            description=description,
            categorie=categorie,
            temps_estime=temps_estime,
            createur=None,
            date_echeance=date_echeance,
        )
        return self._repo.create(deadline, etudiant_id)

    def get_deadline(self, deadline_id: int) -> Deadline:
        dl = self._repo.find_by_id(deadline_id)
        if dl is None:
            raise ValueError(f"Deadline {deadline_id} introuvable.")
        return dl

    def get_deadlines_etudiant(self, etudiant_id: int) -> List[Deadline]:
        return self._repo.find_by_createur(etudiant_id)

    def filtrer_par_periode(self, etudiant_id: int, debut: datetime, fin: datetime) -> List[Deadline]:
        # --- NOUVEAU : on normalise les dates de filtre en UTC ---
        # Même logique que pour la création : on s'assure que les dates
        # envoyées par le frontend sont en UTC avant de les passer à PostgreSQL.
        # Sinon, la requête SQL pourrait comparer des dates dans des fuseaux différents.
        debut = assurer_utc(debut)
        fin = assurer_utc(fin)
        if debut >= fin:
            raise ValueError("La date de début doit être antérieure à la date de fin.")
        return self._repo.find_by_createur_and_periode(etudiant_id, debut, fin)

    def filtrer_par_categorie(self, etudiant_id: int, categorie_id: int) -> List[Deadline]:
        return self._repo.find_by_createur_and_categorie(etudiant_id, categorie_id)

    def modifier_deadline(
        self,
        deadline_id: int,
        titre: str = None,
        description: str = None,
        categorie_id: int = None,
        temps_estime_heures: float = None,
        date_echeance: datetime = None,
    ) -> Deadline:
        dl = self.get_deadline(deadline_id)
        if titre:
            dl.set_titre(titre)
        if description is not None:
            dl.set_description(description)
        if categorie_id is not None:
            dl.set_categorie(self._cat_repo.find_by_id(categorie_id))
        if temps_estime_heures is not None:
            dl.set_temps_estime(timedelta(hours=temps_estime_heures))
        if date_echeance is not None:
            # --- NOUVEAU : normalisation en UTC avant la modification ---
            dl.set_date_echeance(assurer_utc(date_echeance))
        return self._repo.update(dl)

    def est_proprietaire_deadline(self, deadline_id: int, etudiant_id: int) -> bool:
        """
        Vérifie que la deadline appartient bien à l'étudiant.

        Pourquoi cette méthode ?
        → Quand on accède à une deadline via /deadlines/<id>, l'URL ne
          contient pas l'etudiant_id. On doit donc aller vérifier en base
          de données qui a créé cette deadline.

        Retourne True si l'étudiant est le créateur, False sinon.
        """
        createur_id = self._repo.find_createur_id(deadline_id)
        # Si la deadline n'existe pas, ou si le créateur n'est pas le bon → False
        return createur_id is not None and createur_id == etudiant_id

    def supprimer_deadline(self, deadline_id: int) -> bool:
        return self._repo.delete(deadline_id)

