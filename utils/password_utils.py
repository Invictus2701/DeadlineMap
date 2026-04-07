import hashlib
import os
import hmac


def hash_password(password: str) -> str:
    """Génère un hash sécurisé du mot de passe avec un sel aléatoire."""
    sel = os.urandom(32)
    cle = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sel, 100_000)
    return sel.hex() + ":" + cle.hex()


def verifier_password(password: str, hash_stocke: str) -> bool:
    """Vérifie qu'un mot de passe correspond au hash stocké."""
    try:
        sel_hex, cle_hex = hash_stocke.split(":")
        sel = bytes.fromhex(sel_hex)
        cle_attendue = bytes.fromhex(cle_hex)
        cle_calculee = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sel, 100_000)
        return hmac.compare_digest(cle_attendue, cle_calculee)
    except Exception:
        return False
