"""Page graphique locale. Le moteur reste en Python ; la page affiche et envoie des commandes."""

import json
import secrets
import webbrowser
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

from .combat import Combat, executer_combat
from .interface import executer, simplifier
from .moteur import OrdreInvalide, Partie
from .vue import options_combat, plan, vue_combat, vue_vaisseau

DOSSIER = Path(__file__).parent
EXEMPLE = DOSSIER / "exemples" / "la-parole.json"
TAILLE_MAX = 4096


class Session:
    """Une partie et, au besoin, un exercice de combat sur une copie du vaisseau."""

    def __init__(self, graine=None):
        self.verrou = Lock()
        self.partie = Partie(graine or secrets.token_hex(3))
        self.combat = None

    def etat(self, texte="", erreur=False):
        return {"texte": texte, "erreur": erreur, "vaisseau": vue_vaisseau(self.partie),
                "combat": vue_combat(self.combat) if self.combat else None}

    def commander(self, ligne):
        mots = simplifier(ligne).split()
        try:
            if mots and mots[0] == "nouvelle":
                self.partie, self.combat = Partie(mots[1] if len(mots) > 1 else secrets.token_hex(3)), None
                return self.etat("Nouvelle partie.")
            if mots and mots[0] == "combat":
                if not self.partie.vivants():
                    raise OrdreInvalide("Il n'y a plus personne pour combattre.")
                self.combat = Combat(deepcopy(self.partie), *mots[1:3])
                return self.etat("Exercice de combat : il se joue sur une copie de votre vaisseau.")
            if mots and mots[0] == "retour":
                self.combat = None
                return self.etat("Retour au vaisseau. L'exercice n'a rien changé.")
            if self.combat:
                return self.etat(executer_combat(self.combat, mots))
            return self.etat(executer(self.partie, ligne)[0].strip())
        except OrdreInvalide as erreur:
            return self.etat(f"Impossible : {erreur} Rien n'a changé.", True)


class PlanIllisible(ValueError):
    """Le fichier n'est pas un vaisseau construit au chantier."""


def lire_plan(fichier):
    """Lit un vaisseau exporté, seul ou dans une sauvegarde du chantier, et vérifie ce que la page en dessine."""
    try:
        d = json.loads(Path(fichier).read_text(encoding="utf-8"))
        v = d.get("vaisseau", d)
        if v["version"] != 1:
            raise PlanIllisible(f"Version de vaisseau inconnue : {v['version']}.")
        largeur, hauteur, pieces = v["largeur"], v["hauteur"], v["compartiments"]
        if not (0 < largeur <= 1000 and 0 < hauteur <= 1000):
            raise PlanIllisible("Dimensions du vaisseau impossibles.")
        for i, c in enumerate(pieces):
            if c["cle"] != i or not isinstance(c["nom"], str) or not isinstance(c["modules"], list):
                raise PlanIllisible(f"Compartiment {i} illisible.")
        for t in v["tuiles"]:
            c = t["compartiment"]
            if not (isinstance(t["x"], int) and isinstance(t["y"], int) and 0 <= t["x"] < largeur and 0 <= t["y"] < hauteur
                    and t["couche"] in ("structure", "equipement") and (c is None or 0 <= c < len(pieces))
                    and 0 <= t["etat"] <= 1000 and all(isinstance(t[k], str) for k in ("type", "nom", "materiau"))):
                raise PlanIllisible(f"Tuile illisible en {t['x']}, {t['y']}.")
        postes = {nom: poste for poste, nom in d.get("postes", {}).items()}
        equipage = [{"nom": n, "grade": str(q.get("grade", "")), "specialite": str(q.get("specialite", "")), "poste": postes.get(n, "")}
                    for n, q in d.get("equipage", {}).items()]
    except OSError as e:
        raise PlanIllisible(f"Impossible de lire {fichier} : {e.strerror}.") from e
    except PlanIllisible:
        raise
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise PlanIllisible(f"{fichier} n'est pas un vaisseau du chantier.") from e
    return {"plan": v, "equipage": equipage, "nom": str(d.get("nom") or Path(fichier).stem)}


def creer_serveur(port=0, graine=None, fichier=None):
    """Sert la partie, ou le plan contenu dans un fichier."""
    session = None if fichier else Session(graine)
    pages = {"/": ("plan.html" if fichier else "page.html", "text/html"), "/rendu.js": ("rendu.js", "text/javascript")}

    class Requete(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _local(self):
            """Refuse les autres sites ouverts dans le navigateur."""
            port_reel = self.server.server_address[1]
            hotes = {f"127.0.0.1:{port_reel}", f"localhost:{port_reel}"}
            origine = self.headers.get("Origin")
            return self.headers.get("Host") in hotes and (origine is None or origine.removeprefix("http://") in hotes)

        def _repondre(self, code, corps, nature="application/json"):
            donnees = corps if isinstance(corps, bytes) else json.dumps(corps, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", nature + "; charset=utf-8")
            self.send_header("Content-Length", str(len(donnees)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(donnees)

        def do_GET(self):
            if not self._local():
                return self._repondre(403, {"erreur": "accès local seulement"})
            if self.path in pages:
                nom, nature = pages[self.path]
                return self._repondre(200, (DOSSIER / nom).read_bytes(), nature)
            if fichier and self.path == "/plan":
                try:  # relu à chaque demande : la page suit les sauvegardes du chantier
                    return self._repondre(200, lire_plan(fichier))
                except PlanIllisible as erreur:
                    return self._repondre(422, {"erreur": str(erreur)})
            if session and self.path == "/etat":
                with session.verrou:
                    return self._repondre(200, {**session.etat(), "plan": plan(), "options": options_combat()})
            return self._repondre(404, {"erreur": "inconnu"})

        def do_POST(self):
            if not self._local() or not session or self.path != "/commande":
                return self._repondre(403, {"erreur": "refusé"})
            try:
                taille = int(self.headers.get("Content-Length", 0))
                if not 0 < taille <= TAILLE_MAX:
                    raise ValueError
                ligne = json.loads(self.rfile.read(taille))["ligne"]
                if not isinstance(ligne, str):
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                return self._repondre(400, {"erreur": "commande illisible"})
            with session.verrou:
                return self._repondre(200, session.commander(ligne))

    serveur = ThreadingHTTPServer(("127.0.0.1", port), Requete)
    serveur.daemon_threads = True
    return serveur


def lancer(graine=None, port=0, ouvrir=True, fichier=None):
    serveur = creer_serveur(port, graine, fichier)
    adresse = f"http://127.0.0.1:{serveur.server_address[1]}/"
    print(f"Le vaisseau est ouvert sur {adresse}\nCtrl+C pour quitter.", flush=True)
    if ouvrir:
        webbrowser.open(adresse)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        serveur.server_close()
