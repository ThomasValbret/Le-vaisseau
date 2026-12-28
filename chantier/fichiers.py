"""Écrire un fichier sans jamais perdre celui d'avant."""

import os
from pathlib import Path


def ecrire(fichier, texte):
    """Écrit à côté, puis met à la place d'un seul geste : si l'écriture échoue en route, l'ancien fichier reste entier."""
    but = Path(os.path.realpath(fichier))        # un lien reste un lien
    brouillon = but.with_name(f"{but.name}.{os.getpid()}.tmp")
    try:
        with open(brouillon, "w", encoding="utf-8") as f:
            f.write(texte)
            f.flush()
            os.fsync(f.fileno())                 # sur le disque avant de remplacer, même si le courant se coupe
        if but.exists():
            os.chmod(brouillon, but.stat().st_mode & 0o7777)
        os.replace(brouillon, but)
    except BaseException:
        brouillon.unlink(missing_ok=True)
        raise
