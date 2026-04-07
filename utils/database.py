import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from contextlib import contextmanager

load_dotenv()


def _get_connection():
    """Ouvre une connexion PostgreSQL.

    Fonctionne de deux façons :
    1. Si DATABASE_URL existe (Render), on l'utilise directement
    2. Sinon, on utilise les variables séparées (développement local)
    """
    database_url = os.getenv("DATABASE_URL")

    if database_url:
        # Render fournit une URL complète
        # Exemple : postgres://user:pass@host:5432/dbname
        return psycopg2.connect(database_url)
    else:
        # Développement local : variables séparées
        return psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", 5432),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
        )


@contextmanager
def get_db():
    """
    Context manager — usage :

        with get_db() as (conn, cursor):
            cursor.execute("SELECT ...")
            rows = cursor.fetchall()

    Commit automatique si pas d'exception, rollback sinon.
    La connexion est toujours fermée en sortie.
    """
    conn = _get_connection()
    try:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        yield conn, cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()
