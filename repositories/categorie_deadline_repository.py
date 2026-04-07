from typing import Optional, List
from utils.database import get_db
from model.categorie_deadline import CategorieDeadline
from model.priorite import Priorite


class CategorieDeadlineRepository:
    """Couche d'accès aux données pour la table categorie_deadline."""

    def find_by_id(self, categorie_id: int) -> Optional[CategorieDeadline]:
        sql = "SELECT * FROM categorie_deadline WHERE id = %s"
        with get_db() as (conn, cur):
            cur.execute(sql, (categorie_id,))
            row = cur.fetchone()
        if row is None:
            return None
        return self._map(row)

    def find_all(self) -> List[CategorieDeadline]:
        sql = "SELECT * FROM categorie_deadline ORDER BY id"
        with get_db() as (conn, cur):
            cur.execute(sql)
            rows = cur.fetchall()
        return [self._map(r) for r in rows]

    @staticmethod
    def _map(row: dict) -> CategorieDeadline:
        return CategorieDeadline(
            categorie_id=row["id"],
            libelle=row["priorite"],      # la table n'a pas de colonne libelle,
            priorite=Priorite(row["priorite"]),  # on utilise la priorité comme libellé
        )
