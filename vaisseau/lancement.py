"""Choix de fenêtre avant la création d'une carrière. Aucune donnée de jeu ici."""
from contextlib import contextmanager
import os
from pathlib import Path
import sys
import tempfile

HOTES = ("web", "bureau")


def dossier():
    if os.name == "nt":
        racine = Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")
    elif sys.platform == "darwin":
        racine = Path.home() / "Library/Application Support"
    else:
        racine = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return racine / "Le Vaisseau"


def preference():
    try:
        valeur = (dossier() / "ouverture").read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return None
    return valeur if valeur in HOTES else None


def memoriser(hote):
    if hote not in (*HOTES, None):
        raise ValueError("Mode d’ouverture inconnu.")
    fichier = dossier() / "ouverture"
    if hote is None:
        fichier.unlink(missing_ok=True)
        return
    fichier.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=fichier.parent, delete=False) as t:
        provisoire = Path(t.name)
        try:
            t.write(hote.encode())
            t.close()
            provisoire.replace(fichier)
        finally:
            provisoire.unlink(missing_ok=True)


@contextmanager
def session():
    """Un serveur à la fois par dossier de parties. Le système libère le verrou même sur panne."""
    fichier = Path.cwd() / ".le-vaisseau.lock"
    with fichier.open("a+b") as verrou:
        try:
            if os.name == "nt":
                import msvcrt
                verrou.seek(0)
                msvcrt.locking(verrou.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(verrou.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as erreur:
            raise OSError("Ce dossier de parties est déjà ouvert. Dans l’autre fenêtre, "
                          "sauvegardez puis utilisez Accueil → Quitter.") from erreur
        yield


def _dialogue(tk, fenetre):
    """Sélecteur technique commun, y compris avant toute installation de Qt."""
    fenetre.title("Le Vaisseau")
    fenetre.resizable(False, False)
    fond, texte, accent = "#10191e", "#eef4f3", "#9be1d2"
    fenetre.configure(bg=fond, padx=32, pady=26)
    cadre = tk.Frame(fenetre, bg=fond)
    cadre.grid(sticky="ew")
    tk.Label(cadre, text="LE VAISSEAU", fg=accent, bg=fond,
             font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
    tk.Label(cadre, text="Où voulez-vous jouer ?", fg=texte, bg=fond,
             font=("TkDefaultFont", 19, "bold")).pack(anchor="w", pady=(6, 12))
    choix = []
    retenir = tk.BooleanVar(fenetre, value=False)

    def ouvrir(mode):
        choix.append((mode, retenir.get()))
        fenetre.destroy()

    for mode, titre in zip(HOTES, ("Jouer dans le navigateur", "Jouer sur le bureau · Qt")):
        b = tk.Button(cadre, text=titre, anchor="w", padx=14, pady=9,
                      font=("TkDefaultFont", 12, "bold"), bg="#203943", fg=texte,
                      activeforeground=fond, activebackground=accent, highlightcolor=accent,
                      relief="flat", command=lambda m=mode: ouvrir(m))
        b.pack(fill="x", pady=4)
        b.bind("<Return>", lambda e: e.widget.invoke())
        if mode == "web":
            b.focus_set()
    tk.Checkbutton(cadre, text="Mémoriser mon choix", variable=retenir, fg=texte, bg=fond,
                   selectcolor=fond, activeforeground=accent, activebackground=fond).pack(anchor="w", pady=(14, 4))
    tk.Label(cadre, text="Même jeu et mêmes sauvegardes.\nModifiable dans Accueil → Paramètres.",
             fg="#bcd0d3", bg=fond, justify="left").pack(anchor="w")
    fenetre.bind("<Escape>", lambda _: fenetre.destroy())
    fenetre.mainloop()
    return choix[0] if choix else (None, False)


def demander():
    try:
        import tkinter as tk
    except ImportError:
        tk = None
    if tk is not None:
        try:
            fenetre = tk.Tk()
        except tk.TclError:
            pass
        else:
            return _dialogue(tk, fenetre)
    # Certains Python minimaux ne fournissent pas Tk. Seul le choix est textuel.
    try:
        valeur = input("Le Vaisseau — 1. Navigateur   2. Bureau Qt   Entrée pour annuler : ").strip()
        if valeur in ("1", "2"):
            return HOTES[int(valeur)-1], input("Mémoriser ce choix ? [o/N] ").lower() in ("o", "oui")
    except (EOFError, KeyboardInterrupt):
        pass
    return None, False


def choisir(forcer=False):
    if not forcer and (hote := preference()):
        return hote
    hote, retenir = demander()
    if hote:
        try:
            memoriser(hote if retenir else None)
        except OSError as erreur:
            print(f"Impossible d’enregistrer cette préférence. {erreur}", file=sys.stderr)
    return hote
