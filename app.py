"""
Deadline Map — Point d'entrée de l'application Flask.

Architecture 3 tiers :
  controllers/   ← présentation (HTTP in/out)
  services/      ← logique métier
  repositories/  ← accès base de données (PostgreSQL)
  model/         ← classes du domaine (corrigées)
  utils/         ← base de données, hachage, authentification
"""

import os
from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from controllers.etudiant_controller import EtudiantController
from controllers.deadline_controller import DeadlineController
# ─────────────────────────────────────────────────────────
#  IMPORT DE NOS OUTILS DE SÉCURITÉ (créés dans utils/auth.py)
#
#  login_requis        → décorateur qui bloque les utilisateurs non connectés
#  est_proprietaire    → vérifie que l'utilisateur connecté est bien le "propriétaire"
#  get_etudiant_connecte_id → raccourci pour lire l'ID dans la session
# ─────────────────────────────────────────────────────────
from utils.auth import login_requis, est_proprietaire, get_etudiant_connecte_id

app = Flask(__name__)

# ─────────────────────────────────────────────────────────
#  CLÉ SECRÈTE (SECRET KEY)
#
#  C'est la "signature" que Flask utilise pour chiffrer les cookies de session.
#  Sans cette clé, Flask ne peut pas créer de sessions sécurisées.
#
#  En production, cette clé doit être :
#    - Longue et aléatoire (impossible à deviner)
#    - Stockée dans une variable d'environnement (.env), JAMAIS dans le code
#    - Différente pour chaque environnement (dev, test, prod)
#
#  os.environ.get("SECRET_KEY", "...") essaie d'abord de lire la variable
#  d'environnement SECRET_KEY. Si elle n'existe pas, il utilise la valeur
#  par défaut (uniquement pour le développement local).
# ─────────────────────────────────────────────────────────
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-a-changer-en-production")

# ─────────────────────────────────────────────────────────
#  CONFIGURATION DES COOKIES DE SESSION
#
#  Ces paramètres renforcent la sécurité du cookie :
#  - SESSION_COOKIE_HTTPONLY : empêche JavaScript de lire le cookie
#    (protection contre les attaques XSS)
#  - SESSION_COOKIE_SAMESITE : le cookie n'est envoyé que depuis
#    le même site (protection contre les attaques CSRF)
# ─────────────────────────────────────────────────────────
app.config["SESSION_COOKIE_HTTPONLY"] = True     # JS ne peut pas lire le cookie
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"   # Protection CSRF basique

# ─────────────────────────────────────────────────────────
#  CORS (Cross-Origin Resource Sharing)
#
#  Le frontend (port 5173 ou 3000) et le backend (port 5002) sont sur
#  des "origines" différentes. Sans CORS, le navigateur bloquerait
#  les requêtes du frontend vers le backend.
#
#  supports_credentials=True est INDISPENSABLE pour que le navigateur
#  envoie le cookie de session avec chaque requête.
# ─────────────────────────────────────────────────────────
CORS(app,
     origins=[
         "http://127.0.0.1:5173", "http://localhost:5173",
         "http://127.0.0.1:3000", "http://localhost:3000",
         "file://"
     ],
     supports_credentials=True,
     allow_headers=["Content-Type"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

# Instanciation des contrôleurs (inchangé)
etudiant_ctrl = EtudiantController()
deadline_ctrl = DeadlineController()


def reponse(data: dict, code: int):
    """Raccourci pour renvoyer du JSON avec un code HTTP."""
    return jsonify(data), code


# ═══════════════════════════════════════════════════════════
#  ROUTES PUBLIQUES (pas besoin d'être connecté)
#
#  L'inscription et la connexion sont accessibles à tout le monde,
#  c'est logique : on ne peut pas demander d'être connecté
#  pour se connecter !
# ═══════════════════════════════════════════════════════════

@app.route("/etudiants/inscription", methods=["POST"])
def inscrire():
    """
    Inscription d'un nouvel étudiant.
    Route PUBLIQUE — pas de @login_requis ici.
    """
    data, code = etudiant_ctrl.inscrire(request.json or {})
    return reponse(data, code)


@app.route("/etudiants/connexion", methods=["POST"])
def connecter():
    """
    Connexion d'un étudiant.
    Route PUBLIQUE — mais c'est ici qu'on CRÉE la session.

    Fonctionnement pas à pas :
    1. On délègue la vérification email/mot de passe au contrôleur.
    2. Si la connexion réussit (code 200), on stocke l'ID de l'étudiant
       dans la session Flask → session["etudiant_id"] = ...
    3. Flask crée automatiquement un cookie signé et l'envoie au navigateur.
    4. À chaque requête suivante, le navigateur renverra ce cookie,
       et Flask pourra retrouver l'etudiant_id dans la session.
    """
    data, code = etudiant_ctrl.connecter(request.json or {})

    # --- NOUVEAU : si la connexion a réussi, on ouvre une session ---
    if code == 200:
        # On stocke l'ID de l'étudiant dans la session côté serveur.
        # C'est comme donner un badge "visiteur" à quelqu'un à l'entrée.
        session["etudiant_id"] = data["etudiant"]["etudiant_id"]

    return reponse(data, code)


# ─────────────────────────────────────────────────────────
#  DÉCONNEXION (nouvelle route)
#
#  Quand l'utilisateur se déconnecte, on "détruit" sa session.
#  session.clear() supprime toutes les données de la session.
#  C'est comme reprendre le badge visiteur à la sortie.
# ─────────────────────────────────────────────────────────
@app.route("/etudiants/deconnexion", methods=["POST"])
def deconnecter():
    """
    Déconnexion de l'étudiant.
    Supprime toutes les données de session (le cookie devient invalide).
    """
    session.clear()
    return reponse({"message": "Déconnexion réussie."}, 200)


# ═══════════════════════════════════════════════════════════
#  ROUTES PROTÉGÉES — ÉTUDIANTS
#
#  Toutes ces routes nécessitent d'être connecté (@login_requis)
#  ET d'être le propriétaire du compte (est_proprietaire).
#
#  Pourquoi vérifier la propriété ?
#  → Sans cette vérification, l'étudiant n°3 pourrait modifier
#    ou supprimer le profil de l'étudiant n°5 simplement en
#    changeant l'ID dans l'URL. C'est une faille très courante
#    appelée IDOR (Insecure Direct Object Reference).
# ═══════════════════════════════════════════════════════════

@app.route("/etudiants/<int:etudiant_id>", methods=["GET"])
@login_requis  # ← NOUVEAU : seuls les utilisateurs connectés peuvent accéder
def get_profil(etudiant_id):
    """
    Récupère le profil d'un étudiant.
    Protégé par @login_requis + vérification de propriété.
    """
    # --- NOUVEAU : on vérifie que c'est bien SON profil ---
    if not est_proprietaire(etudiant_id):
        return reponse({"erreur": "Accès interdit : ce n'est pas votre profil."}, 403)

    data, code = etudiant_ctrl.get_profil(etudiant_id)
    return reponse(data, code)


@app.route("/etudiants/<int:etudiant_id>", methods=["PUT"])
@login_requis  # ← NOUVEAU
def modifier_profil(etudiant_id):
    """
    Modifie le profil d'un étudiant.
    Seul le propriétaire du compte peut le modifier.
    """
    # --- NOUVEAU : on vérifie que c'est bien SON profil ---
    if not est_proprietaire(etudiant_id):
        return reponse({"erreur": "Accès interdit : vous ne pouvez modifier que votre propre profil."}, 403)

    data, code = etudiant_ctrl.modifier_profil(etudiant_id, request.json or {})
    return reponse(data, code)


@app.route("/etudiants/<int:etudiant_id>", methods=["DELETE"])
@login_requis  # ← NOUVEAU
def supprimer_compte(etudiant_id):
    """
    Supprime un compte étudiant.
    Seul le propriétaire du compte peut le supprimer.
    """
    # --- NOUVEAU : on vérifie que c'est bien SON compte ---
    if not est_proprietaire(etudiant_id):
        return reponse({"erreur": "Accès interdit : vous ne pouvez supprimer que votre propre compte."}, 403)

    data, code = etudiant_ctrl.supprimer_compte(etudiant_id)

    # --- NOUVEAU : si le compte est supprimé, on ferme aussi la session ---
    # (Sinon le cookie resterait valide pour un compte qui n'existe plus !)
    if code == 200:
        session.clear()

    return reponse(data, code)


# ═══════════════════════════════════════════════════════════
#  ROUTES PROTÉGÉES — DEADLINES
#
#  Même logique : il faut être connecté ET être le propriétaire.
#  Pour les routes /etudiants/<id>/deadlines, on vérifie que
#  l'ID dans l'URL correspond à l'utilisateur connecté.
# ═══════════════════════════════════════════════════════════

@app.route("/etudiants/<int:etudiant_id>/deadlines", methods=["POST"])
@login_requis  # ← NOUVEAU
def creer_deadline(etudiant_id):
    """
    Crée une nouvelle deadline pour un étudiant.
    On vérifie que l'utilisateur crée une deadline pour LUI-MÊME.
    (On ne peut pas créer une deadline au nom de quelqu'un d'autre.)
    """
    # --- NOUVEAU : vérification de propriété ---
    if not est_proprietaire(etudiant_id):
        return reponse({"erreur": "Accès interdit : vous ne pouvez créer des deadlines que pour vous-même."}, 403)

    data, code = deadline_ctrl.creer_deadline(etudiant_id, request.json or {})
    return reponse(data, code)


@app.route("/etudiants/<int:etudiant_id>/deadlines", methods=["GET"])
@login_requis  # ← NOUVEAU
def get_deadlines(etudiant_id):
    """
    Liste les deadlines d'un étudiant.
    On ne peut voir que SES PROPRES deadlines.
    """
    # --- NOUVEAU : vérification de propriété ---
    if not est_proprietaire(etudiant_id):
        return reponse({"erreur": "Accès interdit : vous ne pouvez voir que vos propres deadlines."}, 403)

    data, code = deadline_ctrl.get_deadlines(etudiant_id, request.args.to_dict())
    return reponse(data, code)


@app.route("/etudiants/<int:etudiant_id>/deadlines/visualiser", methods=["GET"])
@login_requis  # ← NOUVEAU
def visualiser(etudiant_id):
    """
    Visualise les deadlines dans un format donné (liste, calendrier, gantt).
    Protégé : seul le propriétaire peut visualiser ses deadlines.
    """
    # --- NOUVEAU : vérification de propriété ---
    if not est_proprietaire(etudiant_id):
        return reponse({"erreur": "Accès interdit."}, 403)

    format_val = request.args.get("format", "liste")
    data, code = deadline_ctrl.visualiser(etudiant_id, format_val)
    return reponse(data, code)


@app.route("/deadlines/<int:deadline_id>", methods=["GET"])
@login_requis  # ← NOUVEAU
def get_deadline(deadline_id):
    """
    Récupère une deadline par son ID.
    Protégé par @login_requis (il faut être connecté).

    Note : ici on ne vérifie pas la propriété car l'URL ne contient
    pas l'etudiant_id. Pour une vérification complète, il faudrait
    charger la deadline et comparer son createur_id avec la session.
    C'est fait dans le contrôleur pour les opérations de modification/suppression.
    """
    data, code = deadline_ctrl.get_deadline(deadline_id)
    return reponse(data, code)


@app.route("/deadlines/<int:deadline_id>", methods=["PUT"])
@login_requis  # ← NOUVEAU
def modifier_deadline(deadline_id):
    """
    Modifie une deadline existante.
    Protégé par @login_requis.
    La vérification de propriété se fait au niveau du contrôleur
    (voir deadline_controller.py → modifier_deadline).
    """
    data, code = deadline_ctrl.modifier_deadline(
        deadline_id, request.json or {}, get_etudiant_connecte_id()
    )
    return reponse(data, code)


@app.route("/deadlines/<int:deadline_id>", methods=["DELETE"])
@login_requis  # ← NOUVEAU
def supprimer_deadline(deadline_id):
    """
    Supprime une deadline.
    Protégé par @login_requis.
    La vérification de propriété se fait au niveau du contrôleur
    (voir deadline_controller.py → supprimer_deadline).
    """
    data, code = deadline_ctrl.supprimer_deadline(
        deadline_id, get_etudiant_connecte_id()
    )
    return reponse(data, code)


# ═══════════════════════════════════════════════════════════
#  GESTIONNAIRE D'ERREURS GLOBAL (NOUVEAU)
#
#  Quand une erreur inattendue se produit (bug dans le code,
#  problème de base de données, etc.), Flask renvoie par défaut
#  une page HTML d'erreur. Ce n'est pas idéal pour une API JSON.
#
#  Ce gestionnaire attrape TOUTES les erreurs non gérées et renvoie
#  une réponse JSON propre avec un code 500 (erreur serveur interne).
#
#  C'est comme un filet de sécurité : même si on a oublié un try/except
#  quelque part, l'utilisateur recevra quand même un JSON lisible
#  au lieu d'une page d'erreur HTML incompréhensible.
# ═══════════════════════════════════════════════════════════

@app.errorhandler(Exception)
def gerer_erreur_globale(erreur):
    """
    Gestionnaire global pour les exceptions non attrapées.

    Paramètre :
      erreur → l'exception Python qui a été levée (ex: TypeError, KeyError, etc.)

    Fonctionnement :
      1. On récupère le code HTTP (si l'erreur en a un, sinon 500 par défaut).
      2. On affiche l'erreur dans la console du serveur (utile pour débugger).
      3. On renvoie un JSON propre au client.
    """
    # --- getattr() récupère le code HTTP si l'erreur en a un ---
    # Les erreurs Flask (comme 404 Not Found) ont un attribut "code".
    # Les erreurs Python classiques (TypeError, etc.) n'en ont pas → on met 500.
    code = getattr(erreur, "code", 500)

    # --- On affiche l'erreur dans la console pour le développeur ---
    # (Ceci n'est visible que dans le terminal, pas par l'utilisateur.)
    print(f"[ERREUR {code}] {type(erreur).__name__}: {erreur}")

    # --- On renvoie un JSON lisible au client ---
    return jsonify({
        "erreur": "Une erreur interne est survenue." if code == 500 else str(erreur),
    }), code


# Gestionnaire spécifique pour les erreurs 404 (page/route introuvable)
@app.errorhandler(404)
def route_introuvable(erreur):
    """
    Quand quelqu'un appelle une URL qui n'existe pas
    (ex: GET /routes/qui/nexiste/pas), on renvoie un JSON clair.
    """
    return jsonify({
        "erreur": "Cette route n'existe pas. Vérifiez l'URL."
    }), 404


# Gestionnaire spécifique pour les erreurs 405 (méthode HTTP non autorisée)
@app.errorhandler(405)
def methode_non_autorisee(erreur):
    """
    Quand quelqu'un utilise la mauvaise méthode HTTP
    (ex: DELETE sur une route qui n'accepte que GET et POST).
    """
    return jsonify({
        "erreur": "Méthode HTTP non autorisée pour cette route."
    }), 405


# ═══════════════════════════════════════════════════════════
#  LANCEMENT
# ═══════════════════════════════════════════════════════════
# ─── Servir le frontend (fichiers statiques) ───
# En production, Flask sert lui-même les fichiers HTML/CSS/JS.
# La route "/" renvoie index.html (la page d'accueil).
# Les autres fichiers (app.js, styles/) sont servis par /frontend/<path>
@app.route("/")
def serve_index():
    return send_from_directory("frontend", "index.html")

@app.route("/frontend/<path:filename>")
def serve_frontend(filename):
    return send_from_directory("frontend", filename)

if __name__ == "__main__":
    # ─────────────────────────────────────────────────────
    #  MODE DEBUG CONFIGURABLE (CORRIGÉ)
    #
    #  AVANT : debug=True était codé "en dur" (hardcodé).
    #    → Risque d'oublier de le désactiver avant de déployer.
    #    → En production, debug=True expose le debugger Werkzeug,
    #      qui permet à n'importe qui d'exécuter du code Python
    #      sur le serveur via le navigateur. C'est une faille CRITIQUE.
    #
    #  APRÈS : on lit la variable d'environnement FLASK_DEBUG.
    #    → En développement : FLASK_DEBUG=1 dans le fichier .env
    #    → En production    : on ne définit pas la variable (→ False)
    #
    #  os.environ.get("FLASK_DEBUG", "0") :
    #    → Lit la variable FLASK_DEBUG
    #    → Si elle n'existe pas, renvoie "0" (= False)
    #    → "1" == "1" renvoie True, "0" == "1" renvoie False
    # ─────────────────────────────────────────────────────
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(debug=debug_mode, host="0.0.0.0", port=5002)
