"""Pilote de recette de la vraie passerelle, sans horloge ni commande de jeu propre."""
import json
import os
from time import monotonic, sleep
from unittest import SkipTest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtCore import QEvent
    from PySide6.QtWebEngineCore import QWebEngineProfile
    from PySide6.QtWidgets import QApplication
except ModuleNotFoundError as e:
    if e.name != "PySide6":
        raise
    raise SkipTest("Installer requirements-qt.txt pour jouer les parcours du bureau") from e

from vaisseau.bureau_qt import Passerelle, Service
from vaisseau.serveur import creer_serveur


class Fenetre:
    def __init__(self, jeu):
        self.app = QApplication.instance() or QApplication(["Recette"])
        self.jeu = jeu
        self.service = Service(creer_serveur(jeu=jeu))
        self.service.start()
        self.profil = QWebEngineProfile()
        self.vue = Passerelle(self.service, self.profil)
        self.vue.show()
        try:
            self.attendre("typeof etat === 'object' && !!etat && !occupe")
        except Exception:
            self.close()
            raise

    def close(self):
        self.service.serveur.shutdown()
        self.service.wait()
        self.service.serveur.server_close()
        self.vue.hide()
        self.vue.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.profil.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def js(self, expression):
        reponses = []
        self.vue.page().runJavaScript(
            "(() => {try {return JSON.stringify({v:(" + expression +
            ")})} catch(e){return JSON.stringify({erreur:String(e)})}})()", reponses.append)
        fin = monotonic() + 30
        while not reponses:
            if monotonic() > fin:
                raise TimeoutError(expression)
            self.app.processEvents()
            sleep(.002)
        if not reponses[0]:
            return None  # navigation en cours
        resultat = json.loads(reponses[0])
        if "erreur" in resultat:
            raise AssertionError(resultat["erreur"] + " dans " + expression)
        return resultat.get("v")

    def attendre(self, condition):
        fin = monotonic() + 100
        while not self.js(condition):
            if monotonic() > fin:
                raise TimeoutError(condition)
            sleep(.01)

    def action(self, expression):
        self.js("(window.finRecette = false, " + expression +
                ", requete.then(ok => window.finRecette = ok === false ? 'erreur' : 'ok'), null)")
        self.attendre("window.finRecette && !occupe")
        if self.js("window.finRecette") != "ok":
            raise AssertionError("Requête en échec pour " + expression)

    def agir(self, action):
        self.action("demander(" + json.dumps(action) + (", true" if action["type"] == "temps" else "") + ")")

    def pas(self, n):
        self.agir(dict(type="temps", secondes=n))

    def voir_tactique(self):
        self.js("!tactiqueSeule && $('agrandir-tactique').click()")

    def voir_interieur(self):
        self.js("$('vue2d').click()")

    @property
    def genre(self):
        return self.js("$('combat').hidden === $('bord').hidden ? null : $('bord').hidden ? 'bataille' : 'bord'")

    @property
    def e(self):
        return self.js("({refus:etat.refus, mode:etat.mode, instant:etat.instant})")

    def onglet(self, nom):
        self.action("ouvrirOnglet(" + json.dumps(nom) + ")")
        self.attendre("onglet === " + json.dumps(nom))

    def bouton(self, texte, parent="#panneau", indice=0):
        self.action(f"""(() => {{
            const boutons = document.querySelectorAll({json.dumps(parent)} + " button");
            const b = [...boutons].filter(b => b.textContent.trim() === {json.dumps(texte)})[{indice}];
            if (!b || b.disabled) throw Error({json.dumps(texte)});
            b.click();
        }})()""")
        if self.e["refus"]:
            raise AssertionError(self.e["refus"])

    def actualiser(self):
        self.action("demander(controleTemps('prendre'))")

    def panneau(self):
        return self.js("$('panneau').innerText")

    def image(self, nom):
        # Le canevas doit être visible, peint et non uniforme.
        self.attendre(f"""(() => {{
            const c = $({json.dumps(nom)});
            if (!c.getClientRects().length || c.width < 100 || c.height < 50) return false;
            const pixels = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
            const couleurs = new Set();
            for (let i=0; i<pixels.length; i+=68) {{
                couleurs.add(pixels[i]*65536 + pixels[i+1]*256 + pixels[i+2]);
                if (couleurs.size > 4) return true;
            }}
            return false;
        }})()""")
        return self.js(f"$({json.dumps(nom)}).toDataURL()")
