import json
import unittest
from collections import deque
from http.client import HTTPConnection
from threading import Thread

from tests.strategies import jouer_auto
from vaisseau.moteur import Partie
from vaisseau.plan import GRILLE, SALLES, places
from vaisseau.serveur import Session, creer_serveur
from vaisseau.vue import vue_vaisseau


class Plan(unittest.TestCase):
    def test_toutes_les_places_sont_reliees(self):
        self.assertEqual(len({len(l) for l in GRILLE}), 1)
        vus, file = {(23, 7)}, deque([(23, 7)])
        while file:
            x, y = file.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in vus and GRILLE[n[1]][n[0]] in ".+s":
                    vus.add(n)
                    file.append(n)
        for cle in SALLES:
            self.assertEqual(len(set(places(cle))), 6)
            self.assertLessEqual(set(places(cle)), vus, cle)


class Vue(unittest.TestCase):
    def test_la_page_ne_recoit_pas_la_verite_cachee(self):
        vues = []
        for vrai in (True, False):
            p = Partie("x", "vie", "detresse", vrai)
            p.jouer_quart()
            vues.append(json.dumps(vue_vaisseau(p), ensure_ascii=False))
        self.assertEqual(*vues)

    def test_chaque_choix_propose_est_accepte(self):
        s = Session("choix")
        s.commander("fin")
        for q in s.etat()["vaisseau"]["equipage"]:
            for choix in q["choix"]:
                r = s.commander(choix["commande"])
                self.assertFalse(r["erreur"], choix)
                self.assertEqual(r["vaisseau"]["equipage"][q["uid"] - 1]["ordre"], choix["texte"])
            s.commander(f"{q['uid']} repos")

    def test_vue_en_fin_de_partie(self):
        for politique in ("suivre", "passif"):
            v = vue_vaisseau(jouer_auto(Partie("fin", "reacteur"), politique))
            self.assertTrue(v["epilogue"])

    def test_l_exercice_ne_change_pas_la_partie(self):
        s = Session("ex")
        avant = s.etat()["vaisseau"]
        s.commander("combat reseau aucune")
        for _ in range(12):
            s.commander("fin")
        self.assertTrue(s.etat()["combat"]["fin"])
        self.assertEqual(s.commander("retour")["vaisseau"], avant)
        self.assertTrue(s.commander("combat magie aucune")["erreur"])


class Serveur(unittest.TestCase):
    def setUp(self):
        self.serveur = creer_serveur(0, "web")
        self.port = self.serveur.server_address[1]
        Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def demander(self, methode, chemin, corps=None, **entetes):
        c = HTTPConnection("127.0.0.1", self.port, timeout=5)
        self.addCleanup(c.close)
        c.request(methode, chemin, corps, entetes)
        r = c.getresponse()
        return r.status, r.read().decode()

    def test_page_etat_et_commande(self):
        self.assertIn("<canvas", self.demander("GET", "/")[1])
        self.assertEqual(json.loads(self.demander("GET", "/etat")[1])["vaisseau"]["quart"], 1)
        code, corps = self.demander("POST", "/commande", json.dumps({"ligne": "fin"}))
        self.assertEqual((code, json.loads(corps)["vaisseau"]["quart"]), (200, 2))

    def test_refuse_les_autres_sites_et_les_requetes_illisibles(self):
        fin = json.dumps({"ligne": "fin"})
        self.assertEqual(self.demander("POST", "/commande", fin, Origin="https://exemple.fr")[0], 403)
        self.assertEqual(self.demander("GET", "/etat", Host="exemple.fr")[0], 403)
        for corps in ("", "{", "[]", '{"ligne": 3}', "x" * 5000):
            self.assertEqual(self.demander("POST", "/commande", corps)[0], 400, corps[:20])
        self.assertEqual(json.loads(self.demander("GET", "/etat")[1])["vaisseau"]["quart"], 1)


if __name__ == "__main__":
    unittest.main()
