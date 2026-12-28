"""Personne ne nous attaque sans une raison que l'état du monde explique."""
import unittest
from unittest.mock import patch

from chantier import fautes as F
from chantier import histoire as H
from chantier import motifs as MO
from chantier.carriere import Carriere
from societe.catalogue import FACTION, org


class Motifs(unittest.TestCase):
    def setUp(self):
        self.c = c = Carriere("a")
        self.s = c.societe
        c.relations = dict.fromkeys(c.relations, 0)
        c.mission = {"jours": 0, "duree": 90, "contenu": {"de": c.lieu, "vers": "Mars", "type": "releves"}}
        for o in self.s["orgs"].values():
            o["caisse"] = 50
        self.patrouille = self.une("patrouille", lambda x: FACTION.get(x.lieu) not in (None, "ONU"))
        self.reseau = self.une("rodeur", lambda x: x.genre == "reseau")

    def une(self, metier, convient):
        return next(q for q in self.s["coques"].values() if q["metier"] == metier and convient(org(self.s, q["proprio"])))

    def test_sans_fait_personne_ne_nous_en_veut(self):
        for q in (self.patrouille, self.reseau):
            self.assertIsNone(MO.raison(self.c, q))

    def test_une_faute_ne_compte_que_sue(self):
        f = F.commettre(self.c, "arme", 50, "avoir tiré sur un cargo", envers=self.patrouille["proprio"])
        self.assertIsNone(MO.raison(self.c, self.patrouille))
        f["sue"] = self.c.jour
        sorte, texte = MO.raison(self.c, self.patrouille)
        self.assertEqual(sorte, "riposte")
        self.assertIn("nous accuse d'avoir tiré sur un cargo", texte)

    def test_un_camp_blesse_dit_lequel_et_depuis_quand(self):
        camp = FACTION[org(self.s, self.patrouille["proprio"]).lieu]
        self.c.relations[camp] = -20
        self.c.monde["faits"].append({"id": 9999, "mois": self.c.monde["mois"], "type": "accusation", "f": camp, "g": "ONU", "causes": [], "secret": False})
        sorte, texte = MO.raison(self.c, self.patrouille)
        self.assertEqual(sorte, "guerre")
        self.assertIn(H.LE[camp], texte)
        self.assertIn("Dernier affront", texte)
        self.c.monde["faits"][-1]["secret"] = True          # ce que personne ne sait ne s'écrit pas
        self.assertNotIn(H.texte(self.c.monde, self.c.monde["faits"][-1]), MO.raison(self.c, self.patrouille)[1])

    def test_un_pillard_veut_quelque_chose(self):
        self.c.mission["contenu"]["type"] = "fret"
        self.assertEqual(MO.raison(self.c, self.reseau), ("proie", "il veut le fret urgent que nous portons"))
        self.assertIsNone(MO.raison(self.c, self.patrouille), "une patrouille ne pille pas")
        self.c.mission["contenu"]["type"] = "releves"
        self.s["orgs"][self.reseau["proprio"]]["caisse"] = 1
        self.assertIn("est vide", MO.raison(self.c, self.reseau)[1])

    def test_nos_clients_ont_des_ennemis(self):
        o = self.patrouille["proprio"]
        client = next(x for x in self.s["orgs"] if x != o)
        self.c.mission["contenu"]["client"] = client
        self.s["ententes"][H.paire(o, client)] = -80
        sorte, texte = MO.raison(self.c, self.patrouille)
        self.assertEqual(sorte, "client")
        self.assertIn(org(self.s, client).nom, texte)

    def test_celui_qui_ne_nous_reconnait_pas_suit_la_politique_des_siens(self):
        for politique, sorte in (("tirer", "peur"), ("ranconner", "rancon"), ("ouvrir", None), ("identifier", None)):
            with patch.object(MO.FA, "inconnu", lambda s, m, f: politique):
                r = MO.raison_inconnu(self.c, self.patrouille)
            self.assertEqual(r and r[0], sorte)
            self.assertTrue(sorte is None or sorte in MO.ENVIE and org(self.s, self.patrouille["proprio"]).nom in r[1])


if __name__ == "__main__":
    unittest.main()
