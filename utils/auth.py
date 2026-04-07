"""
utils/auth.py — Gestion de l'authentification et de la protection des routes.

CONCEPT CLÉ : les "décorateurs" en Python.
─────────────────────────────────────────
Un décorateur est une fonction qui "enveloppe" une autre fonction
pour lui ajouter un comportement AVANT ou APRÈS son exécution.

Ici, on crée le décorateur @login_requis :
  → AVANT d'exécuter la route, il vérifie que l'utilisateur est connecté.
  → Si oui  : la route s'exécute normalement.
  → Si non  : on renvoie une erreur 401 (Non autorisé) sans exécuter la route.

Exemple d'utilisation dans app.py :

    @app.route("/etudiants/<int:id>", methods=["GET"])
    @login_requis                      # ← cette ligne protège la route
    def get_profil(id):
        ...

CONCEPT CLÉ : les "sessions" Flask.
────────────────────────────────────
Une session est un petit espace de stockage côté serveur, lié à un
cookie dans le navigateur de l'utilisateur. Flask signe ce cookie
avec une clé secrète (app.secret_key) pour qu'il ne puisse pas
être falsifié.

Quand l'utilisateur se connecte, on stocke son ID dans la session :
    session["etudiant_id"] = 42

À chaque requête suivante, Flask lit automatiquement le cookie
et reconstruit l'objet `session`. On peut donc vérifier :
    if "etudiant_id" not in session:
        → l'utilisateur n'est pas connecté !
"""

import re
from functools import wraps
from flask import session, jsonify, request


def login_requis(f):
    """
    Décorateur qui protège une route Flask.

    Fonctionnement pas à pas :
    1. Quand quelqu'un appelle la route, Python exécute d'abord CE code.
    2. On regarde si "etudiant_id" existe dans la session (= est-il connecté ?).
    3. Si NON → on renvoie immédiatement une erreur 401 et la route ne s'exécute PAS.
    4. Si OUI → on appelle la vraie fonction de la route avec `f(*args, **kwargs)`.

    Le @wraps(f) sert à conserver le nom original de la fonction,
    ce qui évite des conflits quand Flask enregistre les routes.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # --- Vérification : y a-t-il un etudiant_id dans la session ? ---
        if "etudiant_id" not in session:
            # Pas connecté → on bloque l'accès
            return jsonify({
                "erreur": "Vous devez être connecté pour accéder à cette ressource."
            }), 401

        # Connecté → on laisse passer vers la vraie route
        return f(*args, **kwargs)

    return decorated_function


def get_etudiant_connecte_id() -> int:
    """
    Raccourci pour récupérer l'ID de l'utilisateur connecté
    depuis la session Flask.

    Renvoie None si personne n'est connecté
    (mais en principe, on passe toujours par @login_requis avant).
    """
    return session.get("etudiant_id")


def est_proprietaire(etudiant_id_url: int) -> bool:
    """
    Vérifie que l'utilisateur connecté est bien celui
    désigné par l'ID dans l'URL.

    Exemple :
      PUT /etudiants/5  → etudiant_id_url = 5
      Si la session contient etudiant_id = 5 → True (c'est bien lui)
      Si la session contient etudiant_id = 3 → False (ce n'est pas son compte !)

    Cela empêche un utilisateur de modifier le profil d'un autre.
    """
    return get_etudiant_connecte_id() == etudiant_id_url


def valider_email(email: str) -> bool:
    """
    Vérifie que l'email a un format valide avec une expression régulière (regex).

    La regex vérifie :
      - Au moins un caractère avant le @        → [^@]+
      - Un symbole @                            → @
      - Au moins un caractère après le @        → [^@]+
      - Un point                                → \\.
      - Au moins un caractère pour l'extension  → [^@]+

    Exemples :
      "alice@univ.be"      → True  ✓
      "alice"              → False ✗ (pas de @)
      "alice@"             → False ✗ (rien après le @)
      "@univ.be"           → False ✗ (rien avant le @)
    """
    # re.match() essaie de faire correspondre la chaîne au motif (pattern)
    pattern = r"^[^@]+@[^@]+\.[^@]+$"
    return re.match(pattern, email) is not None
