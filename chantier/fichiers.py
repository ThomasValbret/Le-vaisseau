"""Écrire un fichier sans jamais perdre celui d'avant."""

import os
import secrets
from pathlib import Path


def ecrire(fichier, texte, *, creation=False):
    """Publie un fichier complet. En création, un nom pris, même par un lien, reste intact."""
    but = Path(fichier) if creation else Path(os.path.realpath(fichier))
    brouillon = but.with_name(f".vaisseau-{secrets.token_hex(12)}.tmp")
    flux = open(brouillon, "x", encoding="utf-8")
    try:
        with flux as f:
            f.write(texte)
            f.flush()
            os.fsync(f.fileno())                 # sur le disque avant de remplacer, même si le courant se coupe
        if creation:
            # La publication elle-même vérifie la disponibilité du nom, sans fenêtre de remplacement.
            os.link(brouillon, but)
            return
        if but.exists():
            os.chmod(brouillon, but.stat().st_mode & 0o7777)
        os.replace(brouillon, but)
    finally:
        brouillon.unlink(missing_ok=True)
