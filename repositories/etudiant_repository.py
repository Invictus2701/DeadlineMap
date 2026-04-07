from typing import Optional
from utils.database import get_db
from model.etudiant import Etudiant


class EtudiantRepository:
    """Couche d'accès aux données pour la table etudiant."""

    def create(self, etudiant: Etudiant, mot_de_passe_hash: str) -> Etudiant:
        sql = """
            INSERT INTO etudiant (nom, prenom, email, mot_de_passe)
            VALUES (%s, %s, %s, %s)
            RETURNING etudiant_id
        """
        with get_db() as (conn, cur):
            cur.execute(sql, (
                etudiant.get_nom(),
                etudiant.get_prenom(),
                etudiant.get_email(),
                mot_de_passe_hash,
            ))
            row = cur.fetchone()
        etudiant._etudiant_id = row["etudiant_id"]
        return etudiant

    def find_by_id(self, etudiant_id: int) -> Optional[Etudiant]:
        sql = "SELECT * FROM etudiant WHERE etudiant_id = %s"
        with get_db() as (conn, cur):
            cur.execute(sql, (etudiant_id,))
            row = cur.fetchone()
        if row is None:
            return None
        return self._map(row)

    def find_by_email(self, email: str) -> Optional[dict]:
        """Retourne le dict brut (avec mot_de_passe) pour la vérification."""
        sql = "SELECT * FROM etudiant WHERE email = %s"
        with get_db() as (conn, cur):
            cur.execute(sql, (email,))
            return cur.fetchone()

    def update(self, etudiant: Etudiant) -> Etudiant:
        sql = """
            UPDATE etudiant SET nom=%s, prenom=%s, email=%s
            WHERE etudiant_id=%s
        """
        with get_db() as (conn, cur):
            cur.execute(sql, (
                etudiant.get_nom(),
                etudiant.get_prenom(),
                etudiant.get_email(),
                etudiant.get_etudiant_id(),
            ))
        return etudiant

    def delete(self, etudiant_id: int) -> bool:
        sql = "DELETE FROM etudiant WHERE etudiant_id = %s"
        with get_db() as (conn, cur):
            cur.execute(sql, (etudiant_id,))
            return cur.rowcount > 0

    @staticmethod
    def _map(row: dict) -> Etudiant:
        return Etudiant(
            etudiant_id=row["etudiant_id"],
            nom=row["nom"],
            prenom=row["prenom"],
            email=row["email"],
            mot_de_passe="",  # on ne retourne jamais le hash
        )
