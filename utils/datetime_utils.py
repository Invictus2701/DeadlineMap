"""
utils/datetime_utils.py — Outils pour gérer les dates et fuseaux horaires.

PROBLÈME RÉSOLU :
─────────────────
En Python, il existe deux types de dates (datetime) :

  1. "naive"  → datetime(2026, 5, 1, 23, 59)
     → Ne sait PAS dans quel fuseau horaire il est.
     → C'est ce que crée fromisoformat("2026-05-01T23:59:00").

  2. "aware"  → datetime(2026, 5, 1, 23, 59, tzinfo=timezone.utc)
     → SAIT qu'il est en UTC (ou un autre fuseau).
     → C'est ce que PostgreSQL renvoie pour les colonnes "timestamp with time zone".

Le problème : Python INTERDIT de comparer un naive avec un aware.
  naive <= aware  →  TypeError: can't compare offset-naive and offset-aware datetimes

SOLUTION :
──────────
On normalise TOUT en UTC (le fuseau horaire de référence mondial).
  - Si une date arrive "naive" → on la considère comme UTC et on ajoute l'info timezone.
  - Si une date arrive "aware" → on la convertit en UTC.
Comme ça, toutes les comparaisons sont possibles.
"""

from datetime import datetime, timezone


def assurer_utc(dt: datetime) -> datetime:
    """
    Garantit qu'un datetime est en UTC.

    Cas 1 : dt est "naive" (pas de timezone)
      → On ASSUME que c'est déjà de l'UTC, et on ajoute l'info timezone.
      Exemple : datetime(2026, 5, 1, 23, 59)
             → datetime(2026, 5, 1, 23, 59, tzinfo=UTC)

    Cas 2 : dt est "aware" (a déjà une timezone)
      → On le convertit en UTC.
      Exemple : datetime(2026, 5, 1, 23, 59, tzinfo=+02:00)  (heure belge été)
             → datetime(2026, 5, 1, 21, 59, tzinfo=UTC)       (2h de moins)

    Pourquoi UTC ?
    → C'est le standard universel. La base de données stocke en UTC,
      le serveur travaille en UTC, et le frontend convertit en heure locale
      pour l'affichage. Tout le monde parle la même langue.
    """
    if dt.tzinfo is None:
        # Cas 1 : datetime naive → on ajoute UTC
        # .replace() crée une COPIE avec la timezone ajoutée (ne modifie pas l'original)
        return dt.replace(tzinfo=timezone.utc)
    else:
        # Cas 2 : datetime aware → on convertit vers UTC
        # .astimezone() calcule l'heure équivalente en UTC
        return dt.astimezone(timezone.utc)


def maintenant_utc() -> datetime:
    """
    Retourne la date et l'heure actuelles en UTC.

    Pourquoi ne pas utiliser datetime.now() directement ?
    → datetime.now() sans argument renvoie un datetime NAIVE (sans timezone).
    → datetime.now(timezone.utc) renvoie un datetime AWARE en UTC.

    C'est important pour les comparaisons :
      "La date d'échéance est-elle dans le futur ?"
      → il faut comparer deux datetimes du même type (tous les deux aware/UTC).
    """
    return datetime.now(timezone.utc)


def parser_date_iso(date_str: str) -> datetime:
    """
    Parse une chaîne de date ISO 8601 et garantit qu'elle est en UTC.

    Le frontend envoie des dates sous forme de texte :
      "2026-05-01T23:59:00"       → naive, pas de timezone
      "2026-05-01T23:59:00+02:00" → aware, fuseau belge (été)

    Cette fonction :
    1. Convertit le texte en objet datetime avec fromisoformat()
    2. Normalise en UTC avec assurer_utc()

    Si le texte n'est pas une date valide, fromisoformat() lève une ValueError
    qui sera attrapée par le try/except du contrôleur.
    """
    dt = datetime.fromisoformat(date_str)
    return assurer_utc(dt)
