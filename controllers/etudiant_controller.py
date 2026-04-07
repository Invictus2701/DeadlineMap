from services.etudiant_service import EtudiantService


class EtudiantController:
    """
    Couche présentation pour les opérations liées aux étudiants.
    Reçoit des données brutes (dict), délègue au service, renvoie des dicts JSON-sérialisables.
    """

    def __init__(self):
        self._service = EtudiantService()

    def inscrire(self, data: dict) -> dict:
        """POST /etudiants/inscription"""
        print("Données reçues pour inscription:", data)
        try:
            champs = ["nom", "prenom", "email", "mot_de_passe"]
            for c in champs:
                if not data.get(c):
                    return {"erreur": f"Le champ '{c}' est requis."}, 400
            etudiant = self._service.inscrire(
                nom=data["nom"],
                prenom=data["prenom"],
                email=data["email"],
                mot_de_passe=data["mot_de_passe"],
            )
            return {"message": "Inscription réussie.", "etudiant_id": etudiant.get_etudiant_id()}, 201
        except ValueError as e:
            return {"erreur": str(e)}, 400

    def connecter(self, data: dict) -> dict:
        """POST /etudiants/connexion"""
        try:
            etudiant = self._service.connecter(
                email=data.get("email", ""),
                mot_de_passe=data.get("mot_de_passe", ""),
            )
            return {
                "message": "Connexion réussie.",
                "etudiant": self._serialiser(etudiant),
            }, 200
        except ValueError as e:
            return {"erreur": str(e)}, 401

    def get_profil(self, etudiant_id: int) -> dict:
        """GET /etudiants/<id>"""
        try:
            etudiant = self._service.get_etudiant(etudiant_id)
            return {"etudiant": self._serialiser(etudiant)}, 200
        except ValueError as e:
            return {"erreur": str(e)}, 404

    def modifier_profil(self, etudiant_id: int, data: dict) -> dict:
        """PUT /etudiants/<id>"""
        try:
            etudiant = self._service.modifier_profil(
                etudiant_id=etudiant_id,
                nom=data.get("nom"),
                prenom=data.get("prenom"),
                email=data.get("email"),
            )
            return {"message": "Profil mis à jour.", "etudiant": self._serialiser(etudiant)}, 200
        except ValueError as e:
            return {"erreur": str(e)}, 400

    def supprimer_compte(self, etudiant_id: int) -> dict:
        """DELETE /etudiants/<id>"""
        supprime = self._service.supprimer_compte(etudiant_id)
        if supprime:
            return {"message": "Compte supprimé."}, 200
        return {"erreur": "Compte introuvable."}, 404

    @staticmethod
    def _serialiser(etudiant) -> dict:
        return {
            "etudiant_id": etudiant.get_etudiant_id(),
            "nom": etudiant.get_nom(),
            "prenom": etudiant.get_prenom(),
            "email": etudiant.get_email(),
        }
