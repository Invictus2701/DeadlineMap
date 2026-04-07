"""
controllers/deadline_controller.py — Couche présentation pour les deadlines.

RÔLE DU CONTRÔLEUR :
  - Recevoir les données HTTP (JSON, paramètres d'URL)
  - Valider les champs obligatoires
  - Déléguer la logique métier au service
  - Renvoyer la réponse JSON au client

NOUVEAU en Priorité 2 :
  - Les méthodes modifier_deadline() et supprimer_deadline() reçoivent
    maintenant un paramètre `etudiant_connecte_id` pour vérifier que
    l'utilisateur connecté est bien le propriétaire de la deadline.
"""

from datetime import datetime
from services.deadline_service import DeadlineService
from model.ressource import Ressource
from model.categorie_ressource import CategorieRessource
# NOUVEAU : on importe parser_date_iso pour convertir les dates du frontend
# en objets datetime UTC (voir utils/datetime_utils.py pour les explications).
# Cela remplace les appels directs à datetime.fromisoformat() qui ne géraient
# pas les timezones.
from utils.datetime_utils import parser_date_iso


class DeadlineController:
    """
    Couche présentation pour la gestion des deadlines.
    """

    def __init__(self):
        self._service = DeadlineService()

    # ── CRUD Deadline ─────────────────────────────────────────

    def creer_deadline(self, etudiant_id: int, data: dict) -> dict:
        """POST /etudiants/<id>/deadlines"""
        try:
            # --- Validation des champs obligatoires ---
            # On vérifie que "titre" et "date_echeance" sont présents et non vides.
            # Sans ces champs, impossible de créer une deadline valide.
            required = ["titre", "date_echeance"]
            for c in required:
                if not data.get(c):
                    return {"erreur": f"Le champ '{c}' est requis."}, 400

            # --- Conversion de la date ---
            # Le frontend envoie la date sous forme de texte (ex: "2026-05-01T23:59:00").
            # fromisoformat() la convertit en objet datetime que Python peut manipuler.
            # --- CORRIGÉ : on utilise parser_date_iso au lieu de fromisoformat ---
            # parser_date_iso fait deux choses :
            #   1. Convertit le texte "2026-05-01T23:59:00" en objet datetime
            #   2. S'assure que le résultat est en UTC (fuseau horaire universel)
            # Avant, fromisoformat() créait un datetime "naive" (sans timezone),
            # ce qui pouvait causer des erreurs lors des comparaisons.
            date_echeance = parser_date_iso(data["date_echeance"])

            dl = self._service.creer_deadline(
                etudiant_id=etudiant_id,
                titre=data["titre"],
                description=data.get("description", ""),
                categorie_id=data.get("categorie_id"),
                temps_estime_heures=float(data["temps_estime"]) if data.get("temps_estime") else None,
                date_echeance=date_echeance,
            )
            return {"message": "Deadline créée.", "deadline": self._serialiser(dl)}, 201
        except ValueError as e:
            return {"erreur": str(e)}, 400

    def get_deadlines(self, etudiant_id: int, params: dict = None) -> dict:
        """GET /etudiants/<id>/deadlines"""
        try:
            params = params or {}

            # --- Filtrage conditionnel ---
            # Si le frontend envoie des paramètres "debut" et "fin",
            # on filtre les deadlines par période.
            # Sinon, si "categorie_id" est fourni, on filtre par catégorie.
            # Sinon, on renvoie toutes les deadlines de l'étudiant.
            if params.get("debut") and params.get("fin"):
                # --- CORRIGÉ : les dates de filtre passent aussi par parser_date_iso ---
                deadlines = self._service.filtrer_par_periode(
                    etudiant_id,
                    parser_date_iso(params["debut"]),
                    parser_date_iso(params["fin"]),
                )
            elif params.get("categorie_id"):
                deadlines = self._service.filtrer_par_categorie(
                    etudiant_id, int(params["categorie_id"])
                )
            else:
                deadlines = self._service.get_deadlines_etudiant(etudiant_id)

            return {"deadlines": [self._serialiser(dl) for dl in deadlines]}, 200
        except ValueError as e:
            return {"erreur": str(e)}, 400

    def get_deadline(self, deadline_id: int) -> dict:
        """GET /deadlines/<id>"""
        try:
            dl = self._service.get_deadline(deadline_id)
            return {"deadline": self._serialiser(dl)}, 200
        except ValueError as e:
            return {"erreur": str(e)}, 404

    def modifier_deadline(self, deadline_id: int, data: dict,
                          etudiant_connecte_id: int) -> dict:
        """
        PUT /deadlines/<id>

        NOUVEAU : le paramètre `etudiant_connecte_id` est l'ID de
        l'utilisateur actuellement connecté (lu depuis la session Flask
        dans app.py). On l'utilise pour vérifier que c'est bien LE
        PROPRIÉTAIRE de cette deadline qui essaie de la modifier.

        Sans cette vérification, n'importe quel utilisateur connecté
        pourrait modifier les deadlines des autres !
        """
        try:
            # --- NOUVEAU : vérification de propriété ---
            # On demande au service : "est-ce que cette deadline appartient
            # à l'utilisateur connecté ?"
            if not self._service.est_proprietaire_deadline(deadline_id, etudiant_connecte_id):
                return {
                    "erreur": "Accès interdit : cette deadline ne vous appartient pas."
                }, 403

            # --- CORRIGÉ : même chose pour la modification ---
            date_echeance = (parser_date_iso(data["date_echeance"])
                            if data.get("date_echeance") else None)

            dl = self._service.modifier_deadline(
                deadline_id=deadline_id,
                titre=data.get("titre"),
                description=data.get("description"),
                categorie_id=data.get("categorie_id"),
                temps_estime_heures=float(data["temps_estime"]) if data.get("temps_estime") else None,
                date_echeance=date_echeance,
            )
            return {"message": "Deadline modifiée.", "deadline": self._serialiser(dl)}, 200
        except ValueError as e:
            return {"erreur": str(e)}, 400

    def supprimer_deadline(self, deadline_id: int,
                           etudiant_connecte_id: int) -> dict:
        """
        DELETE /deadlines/<id>

        NOUVEAU : même logique que modifier_deadline.
        On vérifie d'abord que l'utilisateur connecté est le créateur
        de la deadline avant de la supprimer.
        """
        # --- NOUVEAU : vérification de propriété ---
        if not self._service.est_proprietaire_deadline(deadline_id, etudiant_connecte_id):
            return {
                "erreur": "Accès interdit : cette deadline ne vous appartient pas."
            }, 403

        supprime = self._service.supprimer_deadline(deadline_id)
        if supprime:
            return {"message": "Deadline supprimée."}, 200
        return {"erreur": "Deadline introuvable."}, 404

    # ── Sérialiseurs ──────────────────────────────────────────

    @staticmethod
    def _serialiser(dl) -> dict:
        """
        Convertit un objet Deadline en dictionnaire JSON-sérialisable.

        C'est nécessaire car Flask ne sait pas automatiquement transformer
        nos objets Python en JSON. On doit lui donner un dictionnaire
        avec des types simples (str, int, float, None).

        ENRICHI : on ajoute createur_id, categorie_id et created_at
        pour que le frontend ait toutes les informations nécessaires.

        getattr(dl, "_createur_id", None) est une façon sécurisée de lire
        un attribut : si l'attribut n'existe pas (ex: deadline créée à la main
        sans passer par le repository), ça renvoie None au lieu de crasher.
        """
        return {
            # --- Champs existants (inchangés) ---
            "deadline_id": dl.get_deadline_id(),
            "titre": dl.get_titre(),
            "description": dl.get_description(),
            "date_echeance": dl.get_date_echeance().isoformat() if dl.get_date_echeance() else None,
            "temps_estime_h": dl.get_temps_estime().total_seconds() / 3600 if dl.get_temps_estime() else None,

            # --- NOUVEAUX champs ---
            # createur_id : l'ID de l'étudiant qui a créé cette deadline.
            # Utile pour le frontend si on veut afficher "créé par ..."
            "createur_id": getattr(dl, "_createur_id", None),

            # categorie_id : l'ID de la catégorie de deadline (peut être None).
            # Utile pour les filtres et les badges de priorité dans le frontend.
            "categorie_id": getattr(dl, "_categorie_id", None),

            # created_at : la date à laquelle la deadline a été créée.
            # .isoformat() convertit le datetime en texte lisible par JavaScript.
            "created_at": getattr(dl, "_created_at", None).isoformat()
                          if getattr(dl, "_created_at", None) else None,
        }
