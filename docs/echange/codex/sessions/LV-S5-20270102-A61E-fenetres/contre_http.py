"""Une page agit sur la carrière et la file d'ordres qu'elle a réellement consultées."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
from threading import Barrier, Thread
import unittest
from urllib.request import Request, urlopen

from vaisseau.jeu import Jeu
from vaisseau.serveur import creer_serveur


class Fenetres(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.fichier = Path(dossier.name) / "bord.json"
        self.jeu = Jeu(self.fichier)
        serveur = creer_serveur(jeu=self.jeu)
        self.base = f"http://127.0.0.1:{serveur.server_port}"
        self.addCleanup(serveur.server_close)
        Thread(target=serveur.serve_forever, daemon=True).start()
        self.addCleanup(serveur.shutdown)
        with urlopen(self.base + "/etat") as reponse:
            self.initial = json.load(reponse)

    def agir(self, etat, fenetre, **commande):
        demande = dict(commande, fenetre=fenetre, session_temps=etat["session_temps"],
                       revision=etat.get("revision"), ticket_temps=etat.get("ticket_temps"))
        with urlopen(Request(self.base + "/commande", json.dumps(demande).encode(),
                             {"Content-Type": "application/json"})) as reponse:
            return json.load(reponse)

    def test_deux_sauvegardes_sur_la_meme_vue(self):
        depart = Barrier(2)

        def sauver(fenetre):
            depart.wait(timeout=30)
            return self.agir(self.initial, fenetre, type="sauver")

        with ThreadPoolExecutor(2) as pool:
            retours = list(pool.map(sauver, ("web", "bureau")))
        self.assertEqual(sum(not e["refus"] for e in retours), 1)
        self.assertEqual(sum(t.startswith("Partie sauvegardée") for t in self.jeu.console), 1)
        self.assertTrue(self.fichier.exists())
        self.assertTrue(all(e["instant"] == self.initial["instant"] for e in retours))
        self.assertEqual(retours[0]["revision"], retours[1]["revision"])
        refuse = next(e for e in retours if e["refus"])
        self.assertTrue(refuse["perimee"])
        self.assertIsNone(self.agir(refuse, "web", type="sauver")["refus"])

    def test_ancienne_fenetre_apres_reprise(self):
        sauvegarde = self.agir(self.initial, "web", type="sauver")
        reprise = self.agir(sauvegarde, "bureau", type="partie", faire="reprendre", fichier=str(self.fichier))
        self.assertIsNone(reprise["refus"])
        self.assertNotEqual(sauvegarde["session_temps"], reprise["session_temps"])
        pilote = self.agir(reprise, "bureau", type="controle_temps", faire="prendre")
        ancienne = self.agir(sauvegarde, "web", type="controle_temps", faire="prendre")
        self.assertTrue(ancienne["refus"])
        self.assertIsNone(ancienne["ticket_temps"])
        autre = self.fichier.with_name("autre.json")
        ancienne = self.agir(sauvegarde, "web", type="sauver", fichier=str(autre))
        self.assertTrue(ancienne["refus"])
        self.assertFalse(autre.exists())
        pas = self.agir(pilote, "bureau", type="temps", secondes=1)
        self.assertEqual(pas["instant"], reprise["instant"] + 1)
        self.assertEqual(pas["avance"], dict(demandees=1, jouees=1, restantes=0))

    def test_ordre_perime_et_duree_non_engagee(self):
        pilote = self.agir(self.initial, "bureau", type="controle_temps", faire="prendre")
        temps = self.agir(pilote, "bureau", type="temps", secondes=2)
        self.assertEqual(temps["instant"], self.initial["instant"] + 2)
        ordre = dict(type="homme", action="ordonner", nom="Maud", ordre={"quoi": "repos"})
        personne = self.jeu.c.vie["quarts"]["gens"]["Maud"]
        avant = personne["ordre"]
        ancien = self.agir(self.initial, "web", **ordre)
        self.assertTrue(ancien["refus"])
        self.assertEqual(personne["ordre"], avant)
        self.assertEqual(ancien["instant"], temps["instant"])
        confirme = self.agir(ancien, "web", **ordre)
        self.assertIsNone(confirme["refus"])
        self.assertEqual(personne["ordre"]["quoi"], "repos")
        perime = self.agir(temps, "bureau", type="temps", secondes=7)
        self.assertTrue(perime["refus"])
        self.assertEqual(perime["avance"], dict(demandees=7, jouees=0, restantes=7))
        self.assertEqual(perime["instant"], temps["instant"])
        reprise = self.agir(perime, "bureau", type="controle_temps", faire="prendre")
        fin = self.agir(reprise, "bureau", type="temps", secondes=7)
        self.assertEqual(fin["instant"], temps["instant"] + 7)
