from typing import List, Optional
from datetime import timedelta
from utils.database import get_db
from model.deadline import Deadline


class DeadlineRepository:
    """Couche d'accès aux données pour la table deadline."""

    def create(self, deadline: Deadline, createur_id: int) -> Deadline:
        sql = """
            INSERT INTO deadline (titre, description, categorie_id, temps_estime,
                                  createur_id, date_echeance)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING deadline_id
        """
        with get_db() as (conn, cur):
            cur.execute(sql, (
                deadline.get_titre(),
                deadline.get_description(),
                deadline.get_categorie().get_categorie_id() if deadline.get_categorie() else None,
                self._timedelta_to_interval(deadline.get_temps_estime()),
                createur_id,
                deadline.get_date_echeance(),
            ))
            row = cur.fetchone()
        deadline._deadline_id = row["deadline_id"]
        return deadline

    def find_by_id(self, deadline_id: int) -> Optional[Deadline]:
        sql = "SELECT * FROM deadline WHERE deadline_id = %s"
        with get_db() as (conn, cur):
            cur.execute(sql, (deadline_id,))
            row = cur.fetchone()
        if row is None:
            return None
        return self._map(row)

    def find_createur_id(self, deadline_id: int) -> Optional[int]:
        """
        Récupère UNIQUEMENT le createur_id d'une deadline.

        Pourquoi une méthode séparée ?
        → Pour vérifier la propriété d'une deadline, on n'a pas besoin
          de charger tout l'objet Deadline. On veut juste savoir :
          "qui a créé cette deadline ?"

        Retourne None si la deadline n'existe pas.
        """
        sql = "SELECT createur_id FROM deadline WHERE deadline_id = %s"
        with get_db() as (conn, cur):
            cur.execute(sql, (deadline_id,))
            row = cur.fetchone()
        if row is None:
            return None
        return row["createur_id"]

    def find_by_createur(self, createur_id: int) -> List[Deadline]:
        sql = "SELECT * FROM deadline WHERE createur_id = %s ORDER BY date_echeance"
        with get_db() as (conn, cur):
            cur.execute(sql, (createur_id,))
            rows = cur.fetchall()
        return [self._map(r) for r in rows]

    def find_by_createur_and_periode(self, createur_id: int, debut, fin) -> List[Deadline]:
        sql = """
            SELECT * FROM deadline
            WHERE createur_id = %s AND date_echeance BETWEEN %s AND %s
            ORDER BY date_echeance
        """
        with get_db() as (conn, cur):
            cur.execute(sql, (createur_id, debut, fin))
            rows = cur.fetchall()
        return [self._map(r) for r in rows]

    def find_by_createur_and_categorie(self, createur_id: int, categorie_id: int) -> List[Deadline]:
        sql = """
            SELECT * FROM deadline
            WHERE createur_id = %s AND categorie_id = %s
            ORDER BY date_echeance
        """
        with get_db() as (conn, cur):
            cur.execute(sql, (createur_id, categorie_id))
            rows = cur.fetchall()
        return [self._map(r) for r in rows]

    def update(self, deadline: Deadline) -> Deadline:
        sql = """
            UPDATE deadline
            SET titre=%s, description=%s, categorie_id=%s, temps_estime=%s, date_echeance=%s
            WHERE deadline_id=%s
        """
        with get_db() as (conn, cur):
            cur.execute(sql, (
                deadline.get_titre(),
                deadline.get_description(),
                deadline.get_categorie().get_categorie_id() if deadline.get_categorie() else None,
                self._timedelta_to_interval(deadline.get_temps_estime()),
                deadline.get_date_echeance(),
                deadline.get_deadline_id(),
            ))
        return deadline

    def delete(self, deadline_id: int) -> bool:
        sql = "DELETE FROM deadline WHERE deadline_id = %s"
        with get_db() as (conn, cur):
            cur.execute(sql, (deadline_id,))
            return cur.rowcount > 0


    # ── Helpers ───────────────────────────────────────────────
    @staticmethod
    def _timedelta_to_interval(td: Optional[timedelta]) -> Optional[str]:
        if td is None:
            return None
        total_seconds = int(td.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes = remainder // 60
        return f"{hours} hours {minutes} minutes"

    @staticmethod
    def _map(row: dict) -> Deadline:
        """
        Convertit une ligne de la base de données (dictionnaire) en objet Deadline.

        NOUVEAU : on stocke aussi createur_id, categorie_id et created_at
        directement sur l'objet Deadline comme attributs "extra".

        Pourquoi ?
        → Le modèle Deadline original stocke le créateur comme un objet Etudiant
          (self._createur), mais ici on a juste l'ID (un nombre). Plutôt que de
          charger tout l'objet Etudiant à chaque fois (coûteux en requêtes SQL),
          on stocke simplement l'ID en attribut supplémentaire.
        → Le contrôleur pourra ensuite inclure ces infos dans la réponse JSON.

        Note technique : en Python, on peut ajouter des attributs à un objet
        après sa création avec "objet.nouvel_attribut = valeur". C'est flexible
        mais à utiliser avec parcimonie (préférer les définir dans __init__).
        """
        temps = None
        if row.get("temps_estime"):
            # psycopg2 retourne un objet timedelta pour les colonnes INTERVAL
            temps = row["temps_estime"] if isinstance(row["temps_estime"], timedelta) else None

        dl = Deadline(
            deadline_id=row["deadline_id"],
            titre=row["titre"],
            description=row.get("description"),
            categorie=None,   # chargé séparément si nécessaire
            temps_estime=temps,
            createur=None,    # chargé séparément si nécessaire
            date_echeance=row["date_echeance"],
        )

        # --- NOUVEAU : on attache les infos supplémentaires à l'objet ---
        # Ces attributs ne font pas partie du __init__ de Deadline,
        # mais Python permet de les ajouter dynamiquement.
        dl._createur_id = row.get("createur_id")       # ID du créateur (int)
        dl._categorie_id = row.get("categorie_id")     # ID de la catégorie (int ou None)
        dl._created_at = row.get("created_at")          # Date de création (datetime)

        return dl
