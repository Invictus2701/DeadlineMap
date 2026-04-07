from model.etudiant import Etudiant
from repositories.etudiant_repository import EtudiantRepository
from utils.password_utils import hash_password, verifier_password
# NOUVEAU : on importe notre fonction de validation d'email (voir utils/auth.py)
from utils.auth import valider_email


class EtudiantService:
    """
    Logique métier pour la gestion des étudiants.
    Gère l'inscription, la connexion et la mise à jour du profil.
    """

    def __init__(self):
        self._repo = EtudiantRepository()

    def inscrire(self, nom: str, prenom: str, email: str, mot_de_passe: str) -> Etudiant:
        """Crée un nouvel étudiant après vérification de l'unicité de l'email."""
        # --- NOUVEAU : validation du format de l'email ---
        # Avant de vérifier si l'email existe en base, on vérifie d'abord
        # qu'il a un format valide (quelque_chose@domaine.extension).
        # Ça évite d'envoyer des requêtes inutiles à la base de données
        # et ça donne un meilleur message d'erreur à l'utilisateur.
        if not valider_email(email):
            raise ValueError("Le format de l'email est invalide (ex: nom@domaine.be).")
        existing = self._repo.find_by_email(email)
        if existing:
            raise ValueError(f"Un compte existe déjà pour l'email '{email}'.")
        if len(mot_de_passe) < 8:
            raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
        etudiant = Etudiant(nom=nom, prenom=prenom, email=email, mot_de_passe="")
        mdp_hash = hash_password(mot_de_passe)
        return self._repo.create(etudiant, mdp_hash)

    def connecter(self, email: str, mot_de_passe: str) -> Etudiant:
        """Authentifie l'étudiant et retourne son objet si les identifiants sont corrects."""
        row = self._repo.find_by_email(email)
        if row is None:
            raise ValueError("Email ou mot de passe incorrect.")
        if not verifier_password(mot_de_passe, row["mot_de_passe"]):
            raise ValueError("Email ou mot de passe incorrect.")
        return self._repo.find_by_id(row["etudiant_id"])

    def get_etudiant(self, etudiant_id: int) -> Etudiant:
        etudiant = self._repo.find_by_id(etudiant_id)
        if etudiant is None:
            raise ValueError(f"Étudiant {etudiant_id} introuvable.")
        return etudiant

    def modifier_profil(self, etudiant_id: int, nom: str = None, prenom: str = None, email: str = None) -> Etudiant:
        etudiant = self.get_etudiant(etudiant_id)
        if nom:
            etudiant.set_nom(nom)
        if prenom:
            etudiant.set_prenom(prenom)
        if email:
            # --- NOUVEAU : on valide aussi le format lors de la modification ---
            if not valider_email(email):
                raise ValueError("Le format de l'email est invalide (ex: nom@domaine.be).")
            existing = self._repo.find_by_email(email)
            if existing and existing["etudiant_id"] != etudiant_id:
                raise ValueError(f"L'email '{email}' est déjà utilisé.")
            etudiant.set_email(email)
        return self._repo.update(etudiant)

    def changer_mot_de_passe(self, etudiant_id: int, ancien_mdp: str, nouveau_mdp: str):
        row = self._repo.find_by_email(self.get_etudiant(etudiant_id).get_email())
        if not verifier_password(ancien_mdp, row["mot_de_passe"]):
            raise ValueError("Ancien mot de passe incorrect.")
        if len(nouveau_mdp) < 8:
            raise ValueError("Le nouveau mot de passe doit contenir au moins 8 caractères.")
        etudiant = self.get_etudiant(etudiant_id)
        self._repo.create(etudiant, hash_password(nouveau_mdp))

    def supprimer_compte(self, etudiant_id: int) -> bool:
        return self._repo.delete(etudiant_id)
