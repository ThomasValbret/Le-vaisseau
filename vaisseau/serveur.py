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
from .sauvegarde import SauvegardeIllisible, armer, lire_plan
from .vue import options_combat, plan, vue_combat, vue_vaisseau

DOSSIER = Path(__file__).parent
DEPART = object()      # au lieu d'un fichier : le vaisseau de départ, tel qu'il est aujourd'hui
TAILLE_MAX = 16384


class Session:
    """Une partie et, au besoin, un exercice de combat sur une copie du vaisseau."""

    def __init__(self, graine=None, bord=None):
        self.verrou = Lock()
        self.partie = Partie(graine or secrets.token_hex(3))
        self.combat, self.bord = None, bord   # bord : sauvegarde du chantier à emmener à l'exercice

    def etat(self, texte="", erreur=False):
        return {"texte": texte, "erreur": erreur, "vaisseau": vue_vaisseau(self.partie),
                "combat": vue_combat(self.combat) if self.combat else None}

    def decrire_bord(self):
        try:
            return armer(self.bord)[2] if self.bord else None
        except SauvegardeIllisible as erreur:
            return {"nom": Path(self.bord).stem, "resume": str(erreur)}

    def commander(self, ligne):
        mots = simplifier(ligne).split()
        try:
            if mots and mots[0] == "nouvelle":
                self.partie, self.combat = Partie(mots[1] if len(mots) > 1 else secrets.token_hex(3)), None
                return self.etat("Nouvelle partie.")
            if mots and mots[0] == "combat":
                if not self.partie.vivants():
                    raise OrdreInvalide("Il n'y a plus personne pour combattre.")
                if self.bord:
                    partie, options, vaisseau = armer(self.bord)
                    self.combat = Combat(partie, *mots[1:4], **options)
                    return self.etat(f"Exercice avec {vaisseau['nom']} : {vaisseau['resume']}.")
                self.combat = Combat(deepcopy(self.partie), *mots[1:5])
                return self.etat("Exercice de combat : il se joue sur une copie de votre vaisseau.")
            if mots and mots[0] == "retour":
                self.combat = None
                return self.etat("Retour au vaisseau. L'exercice n'a rien changé.")
            if self.combat:
                return self.etat(executer_combat(self.combat, mots))
            return self.etat(executer(self.partie, ligne)[0].strip())
        except (OrdreInvalide, SauvegardeIllisible) as erreur:
            return self.etat(f"Impossible : {erreur} Rien n'a changé.", True)


def creer_serveur(port=0, graine=None, fichier=None, bord=None, jeu=None):
    """Sert la partie, ou le plan contenu dans un fichier ; DEPART : celui du vaisseau de départ."""
    session = jeu or (None if fichier else Session(graine, bord))
    depart = lire_plan(None) if fichier is DEPART else None
    pages = {"/": ("plan.html" if fichier else "jeu.html" if jeu else "page.html", "text/html"), "/rendu.js": ("rendu.js", "text/javascript"), "/jeu.js": ("jeu.js", "text/javascript"), "/organisation.js": ("organisation.js", "text/javascript"), "/personnages.js": ("personnages.js", "text/javascript"), "/carte.js": ("carte.js", "text/javascript"), "/alentours.js": ("alentours.js", "text/javascript"), "/quai.js": ("quai.js", "text/javascript"), "/cameras.js": ("cameras.js", "text/javascript"), "/route.js": ("route.js", "text/javascript"), "/ondes.js": ("ondes.js", "text/javascript"), "/passerelle.js": ("passerelle.js", "text/javascript"), "/atelier.js": ("atelier.js", "text/javascript")}
    if jeu:
        pages["/pupitre.css"] = ("pupitre.css", "text/css")
        for module in ("musique", "accueil", "pupitre"):
            pages[f"/{module}.js"] = (f"{module}.js", "text/javascript")
        for nom in ("orbite", "veille", "alerte"):
            pages[f"/musique/{nom}.mp3"] = (f"musique/{nom}.mp3", "audio/mpeg")
        pages["/illustrations/capitaine.webp"] = ("illustrations/capitaine.webp", "image/webp")
        pages["/illustrations.js"] = ("illustrations.js", "text/javascript")
        pages["/carene.js"] = ("carene.js", "text/javascript")
        for nom in ("carene", "passerelle", "exercices", "equipage", "materiel", "ponts", "rubriques", "services", "quart", "ciel"):
            chemin = f"illustrations/{nom}.webp"
            pages["/" + chemin] = (chemin, "image/webp")

    pages["/volume.js"] = ("volume.js", "text/javascript")
    fenetre_temps, ticket_temps = None, None
    session_temps = secrets.token_urlsafe(16) if jeu else None

    def commande_carriere(demande):
        """Le serveur change d'arbitre et consomme les tickets sous le verrou du jeu."""
        nonlocal fenetre_temps, ticket_temps, session_temps
        fenetre = demande.get("fenetre")
        if demande.get("type") == "controle_temps":
            if not isinstance(fenetre, str) or not 1 <= len(fenetre) <= 80:
                return jeu.etat(demande.get("plan"), "Fenêtre de contrôle inconnue.")
            if demande.get("faire") == "prendre":
                fenetre_temps, ticket_temps = fenetre, secrets.token_urlsafe(16)
            elif demande.get("faire") == "rendre" and fenetre == fenetre_temps:
                fenetre_temps, ticket_temps = None, None
            return {**jeu.etat(demande.get("plan")), "ticket_temps": ticket_temps if fenetre == fenetre_temps else None}

        duree = jeu.duree_demandee(demande)
        if duree is not None:
            if ticket_temps is None or fenetre != fenetre_temps or demande.get("ticket_temps") != ticket_temps:
                etat = jeu.etat(demande.get("plan"), "Durée non engagée. Reprenez le contrôle du temps pour la jouer.")
                return {**etat, "ticket_temps": None,
                        "avance": {"demandees": duree, "jouees": 0, "restantes": duree}}
            ticket_temps = secrets.token_urlsafe(16)

        carriere, accueil = jeu.c, jeu.accueil
        etat = jeu.agir(demande)
        if jeu.c is not carriere or jeu.accueil != accueil:
            fenetre_temps, ticket_temps = None, None
            session_temps = secrets.token_urlsafe(16)
        return {**etat, "ticket_temps": ticket_temps if fenetre == fenetre_temps else None}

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
            autocaracteres = nature.startswith("text/") or nature == "application/json"
            self.send_header("Content-Type", nature + ("; charset=utf-8" if autocaracteres else ""))
            self.send_header("Content-Length", str(len(donnees)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(donnees)
            except (BrokenPipeError, ConnectionResetError):
                # L'onglet a été rechargé ou fermé pendant la réponse.
                pass

        def do_GET(self):
            if not self._local():
                return self._repondre(403, {"erreur": "accès local seulement"})
            if self.path in pages:
                nom, nature = pages[self.path]
                return self._repondre(200, (DOSSIER / nom).read_bytes(), nature)
            if fichier and self.path == "/plan":
                try:  # relu à chaque demande : la page suit les sauvegardes du chantier
                    return self._repondre(200, depart or lire_plan(fichier))
                except SauvegardeIllisible as erreur:
                    return self._repondre(422, {"erreur": str(erreur)})
            if session and self.path == "/etat":
                with session.verrou:
                    if jeu:
                        return self._repondre(200, {**jeu.etat(), "session_temps": session_temps})
                    return self._repondre(200, {**session.etat(), "plan": plan(), "options": options_combat(), "bord": session.decrire_bord()})
            return self._repondre(404, {"erreur": "inconnu"})

        def do_POST(self):
            if self.path == "/quitter" and jeu and self._local():
                with session.verrou:
                    if not jeu.accueil or self.headers.get("X-Session-Jeu") != session_temps:
                        return self._repondre(403, {"erreur": "Retournez à l’accueil avant de quitter."})
                    self._repondre(200, {"quitte": True})
                self.server.shutdown()
                return
            if not self._local() or not session or self.path != "/commande":
                return self._repondre(403, {"erreur": "refusé"})
            try:
                taille = int(self.headers.get("Content-Length", 0))
                if not 0 < taille <= TAILLE_MAX:
                    raise ValueError
                demande = json.loads(self.rfile.read(taille))
                ligne = demande if jeu else demande["ligne"]
                if not isinstance(ligne, dict if jeu else str):
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                return self._repondre(400, {"erreur": "commande illisible"})
            with session.verrou:
                etat = ({**commande_carriere(ligne), "session_temps": session_temps} if jeu
                        else session.commander(ligne))
                return self._repondre(200, etat)

    serveur = ThreadingHTTPServer(("127.0.0.1", port), Requete)
    serveur.daemon_threads = True
    return serveur


def lancer(graine=None, port=0, ouvrir=True, fichier=None, bord=None, jeu=None):
    with creer_serveur(port, graine, fichier, bord, jeu) as serveur:
        adresse = f"http://127.0.0.1:{serveur.server_address[1]}/"
        print(f"Le vaisseau est ouvert sur {adresse}\nCtrl+C pour quitter.", flush=True)
        try:
            if ouvrir:
                (ouvrir if callable(ouvrir) else webbrowser.open)(adresse)
            serveur.serve_forever()
        except KeyboardInterrupt:
            pass
