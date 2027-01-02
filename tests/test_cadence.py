"""L'animation ne débite rien. Le calendrier du serveur fait foi pour les deux hôtes."""
import json
from pathlib import Path
import shutil
import subprocess
from threading import Thread
import unittest
from urllib.request import Request, urlopen

from chantier import horloge as H
from vaisseau.jeu import Jeu
from vaisseau.serveur import creer_serveur


class Cadence(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node pour la boucle commune")
    def test_budget_monotone_et_pause(self):
        subprocess.run(["node", str(Path(__file__).with_name("cadence.cjs"))], check=True)

    def test_duree_confirmee_refus_et_revision_perimee(self):
        jeu = Jeu(graine="parole")
        with creer_serveur(jeu=jeu) as serveur:
            Thread(target=serveur.serve_forever, daemon=True).start()
            url = f"http://127.0.0.1:{serveur.server_port}"

            def demander(e, **d):
                corps = dict(d, revision=e["revision"], session_temps=e["session_temps"],
                             fenetre="test", ticket_temps=e.get("ticket_temps"))
                with urlopen(Request(url + "/commande", json.dumps(corps).encode()), timeout=60) as r:
                    reponse = json.load(r)
                self.assertGreaterEqual(reponse["mesure"]["traitement_ms"], 0)
                self.assertGreaterEqual(reponse["mesure"]["attente_ms"], 0)
                self.assertGreater(reponse["mesure"]["publication_ms"], 0)
                return reponse

            try:
                with urlopen(url + "/etat", timeout=60) as r:
                    debut = json.load(r)
                refuse = demander(debut, type="temps", secondes=7, recu_avance="refus")
                requete = Request(url + "/etat", headers={"X-Recu-Avance": "refus"})
                with urlopen(requete, timeout=60) as r:
                    self.assertTrue(json.load(r)["avance_refusee"])
                self.assertTrue(refuse["refus"])
                self.assertEqual(refuse["avance"], dict(demandees=7, jouees=0, restantes=7))
                pret = demander(refuse, type="controle_temps", faire="prendre")
                avance = demander(pret, type="temps", secondes=7, recu_avance="exemplaire")
                for cle in ("autre", "exemplaire"):
                    req = Request(url + "/etat", headers={"X-Recu-Avance": cle})
                    with urlopen(req, timeout=60) as r:
                        relu = json.load(r)
                    self.assertNotIn("ticket_temps", relu)
                    self.assertEqual(relu.get("avance"), avance["avance"] if cle == "exemplaire" else None)
                    self.assertEqual(relu["revision"], avance["revision"])
                self.assertEqual(avance["avance"], dict(demandees=7, jouees=7, restantes=0))
                double = demander(pret, type="temps", secondes=7)
                self.assertTrue(double["perimee"])
                self.assertEqual(double["avance"], refuse["avance"])
                self.assertEqual(H.instant(jeu.c), debut["instant"] + 7)
                self.assertEqual(avance["mandat"], debut["mandat"])
                demander(avance, type="ligne", ligne="etat")
                with urlopen(req, timeout=60) as r:
                    self.assertNotIn("avance", json.load(r))
                self.assertNotIn("mesure", jeu.etat())
                self.assertNotIn("mandat", jeu.c.exporter())
            finally:
                serveur.shutdown()
