"""Page graphique locale. Le moteur reste en Python ; la page affiche et envoie des commandes."""

import json
import secrets
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import lancement
from .sauvegarde import SauvegardeIllisible, lire_plan

DOSSIER = Path(__file__).parent
DEPART = object()      # au lieu d'un fichier : le vaisseau de départ, tel qu'il est aujourd'hui
TAILLE_MAX = 16384


def creer_serveur(port=0, *, fichier=None, jeu=None):
    """Sert la partie, ou le plan contenu dans un fichier ; DEPART : celui du vaisseau de départ."""
    if (jeu is None) == (fichier is None):
        raise ValueError("Il faut une carrière ou un plan de diagnostic, exclusivement.")
    depart = lire_plan(None) if fichier is DEPART else None
    pages = {"/": ("plan.html" if fichier else "jeu.html", "text/html"), "/rendu.js": ("rendu.js", "text/javascript"), "/jeu.js": ("jeu.js", "text/javascript"), "/organisation.js": ("organisation.js", "text/javascript"), "/personnages.js": ("personnages.js", "text/javascript"), "/carte.js": ("carte.js", "text/javascript"), "/alentours.js": ("alentours.js", "text/javascript"), "/quai.js": ("quai.js", "text/javascript"), "/cameras.js": ("cameras.js", "text/javascript"), "/route.js": ("route.js", "text/javascript"), "/ondes.js": ("ondes.js", "text/javascript"), "/passerelle.js": ("passerelle.js", "text/javascript"), "/atelier.js": ("atelier.js", "text/javascript")}
    if jeu:
        pages["/pupitre.css"] = ("pupitre.css", "text/css")
        for module in ("musique", "accueil", "pupitre", "cadence", "etude_vol"):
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

    revision = 0

    titulaire, mandat = None, None
    dernier_recu = None

    def projeter(etat, recu, pris):
        nonlocal titulaire, mandat
        # Identifiant opaque pour invalider un ordre encore en file lors
        # d'une relève, y compris entre homonymes. Aucun nom ni secret en trace.
        personne = jeu.c.capitaine.get("personne_id") if jeu.c and not jeu.accueil else None
        if personne != titulaire:
            titulaire, mandat = personne, secrets.token_urlsafe(12)
        mesure = {"attente_ms": (pris - recu) / 1e6,
                  "traitement_ms": (time.perf_counter_ns() - pris) / 1e6,
                  "publication_ms": time.time_ns() // 1_000_000}
        # Métadonnées de l'hôte. Elles ne sont jamais sauvegardées dans la carrière.
        if jeu.accueil:
            etat = {**etat, "ouverture": lancement.preference()}
        return {**etat, "session_temps": session_temps, "revision": revision,
                "mandat": mandat, "mesure": mesure}

    def commande_carriere(demande):
        """Le serveur change d'arbitre et consomme les tickets sous le verrou du jeu."""
        nonlocal fenetre_temps, ticket_temps, session_temps, revision
        fenetre = demande.get("fenetre")
        # Les fenêtres de la passerelle renvoient la révision qu'elles affichent.
        duree = jeu.duree_demandee(demande)
        if (type(demande.get("revision")) is not int or demande["revision"] != revision
                or demande.get("session_temps") != session_temps):
            etat = jeu.etat(None, "Le jeu a changé dans une autre fenêtre. Vérifiez la situation avant de redonner l’ordre.")
            if duree is not None:
                etat["avance"] = {"demandees": duree, "jouees": 0, "restantes": duree}
            return {**etat, "ticket_temps": None, "perimee": True}

        if demande.get("type") == "controle_temps":
            if not isinstance(fenetre, str) or not 1 <= len(fenetre) <= 80:
                return jeu.etat(demande.get("plan"), "Fenêtre de contrôle inconnue.")
            if demande.get("faire") == "prendre":
                fenetre_temps, ticket_temps = fenetre, secrets.token_urlsafe(16)
            elif demande.get("faire") == "rendre" and fenetre == fenetre_temps:
                fenetre_temps, ticket_temps = None, None
            return {**jeu.etat(demande.get("plan")), "ticket_temps": ticket_temps if fenetre == fenetre_temps else None}

        if duree is not None:
            if ticket_temps is None or fenetre != fenetre_temps or demande.get("ticket_temps") != ticket_temps:
                etat = jeu.etat(demande.get("plan"), "Durée non engagée. Reprenez le contrôle du temps pour la jouer.")
                return {**etat, "ticket_temps": None,
                        "avance": {"demandees": duree, "jouees": 0, "restantes": duree}}
            ticket_temps = secrets.token_urlsafe(16)

        carriere, accueil = jeu.c, jeu.accueil
        etat = jeu.agir(demande)
        revision += 1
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
            if jeu and self.path == "/etat":
                recu = time.perf_counter_ns()
                with jeu.verrou:
                    pris = time.perf_counter_ns()
                    etat = projeter(jeu.etat(), recu, pris)
                    # Relecture passive après actualisation. Aucun ticket,
                    # ordre, rapport ou contenu de l'ancienne réponse.
                    cle = self.headers.get("X-Recu-Avance")
                    if dernier_recu and dernier_recu[:3] == (cle, session_temps, revision):
                        etat["avance"], etat["avance_refusee"] = dernier_recu[3:]
                    return self._repondre(200, etat)
            return self._repondre(404, {"erreur": "inconnu"})

        def do_POST(self):
            nonlocal dernier_recu
            if self.path == "/ouverture" and jeu and self._local():
                with jeu.verrou:
                    if not jeu.accueil or self.headers.get("X-Session-Jeu") != session_temps:
                        return self._repondre(403, {"erreur": "Retournez à l’accueil."})
                    hote = self.headers.get("X-Ouverture")
                    if hote not in (*lancement.HOTES, "choisir"):
                        return self._repondre(400, {"erreur": "Mode d’ouverture inconnu."})
                    try:
                        lancement.memoriser(None if hote == "choisir" else hote)
                    except OSError:
                        return self._repondre(500, {"erreur": "Écriture des préférences impossible."})
                    return self._repondre(200, {"ouverture": lancement.preference()})
            if self.path == "/quitter" and jeu and self._local():
                with jeu.verrou:
                    if not jeu.accueil or self.headers.get("X-Session-Jeu") != session_temps:
                        return self._repondre(403, {"erreur": "Retournez à l’accueil avant de quitter."})
                    self._repondre(200, {"quitte": True})
                self.server.shutdown()
                return
            if not self._local() or not jeu or self.path != "/commande":
                return self._repondre(403, {"erreur": "refusé"})
            try:
                taille = int(self.headers.get("Content-Length", 0))
                if not 0 < taille <= TAILLE_MAX:
                    raise ValueError
                demande = json.loads(self.rfile.read(taille))
                if not isinstance(demande, dict):
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                return self._repondre(400, {"erreur": "commande illisible"})
            recu = time.perf_counter_ns()
            with jeu.verrou:
                pris = time.perf_counter_ns()
                etat = projeter(commande_carriere(demande), recu, pris)
                cle = demande.get("recu_avance")
                if ("avance" in etat and not etat.get("perimee")
                        and isinstance(cle, str) and 1 <= len(cle) <= 80):
                    dernier_recu = (cle, session_temps, revision, dict(etat["avance"]),
                                     bool(etat.get("refus")))
                return self._repondre(200, etat)

    serveur = ThreadingHTTPServer(("127.0.0.1", port), Requete)
    serveur.daemon_threads = True
    return serveur


def lancer(port=0, ouvrir=True, *, fichier=None, jeu=None):
    with creer_serveur(port, fichier=fichier, jeu=jeu) as serveur:
        adresse = f"http://127.0.0.1:{serveur.server_address[1]}/"
        print(f"Le vaisseau est ouvert sur {adresse}\nCtrl+C pour quitter.", flush=True)
        try:
            if ouvrir:
                webbrowser.open(adresse)
            serveur.serve_forever()
        except KeyboardInterrupt:
            pass
