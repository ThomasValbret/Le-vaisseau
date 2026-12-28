"""La vue tactique hors combat, et le premier coup de feu quand c'est nous qui le tirons."""
import unittest
from unittest.mock import patch

from chantier import alentours as AL
from chantier import allegeance as A
from chantier import escortes as EC
from chantier import fautes
from chantier import motifs as MO
from chantier import quarts
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from societe import coques as Q
from societe import navires as N
from societe import orbites as R
from societe import trafic as TR
from societe.catalogue import org
from tests.aide import officiers
from vaisseau import campagne as K
from vaisseau import espace as E
from vaisseau.batiments import ECHELLE


class Lire:
    """Le combat se joue tout seul, tel que les officiers le mènent."""
    def __init__(self):
        self.vus, self.vues = [], []

    def bataille(self, b):
        self.vus.append(b)
        self.vues.append([x.confiance for x in b.batiments])
        E.derouler(b)


class Alentours(unittest.TestCase):
    def setUp(self):
        self.c = c = officiers(Carriere("a"))
        self.onu = next(o for o in sorted(c.societe["orgs"]) if org(c.societe, o).genre == "onu")
        c.courriers = 1
        c.mission = {"jours": 0, "duree": 90, "etape": -1, "contenu": {"de": c.lieu, "vers": "Mars", "client": self.onu, "escorte": 2, "etapes": (None,), "niveau": 0}}
        quarts.activer(c)
        c.vie["quarts"]["voyage"] = None

    def partir(self):
        EC.partir(self.c)
        return EC.compagnons(self.c)

    def passant(self, genre="cargo", **plus):
        """Quelqu'un qui n'a rien demandé, à côté de nous."""
        c = self.c
        ici = R.mois_du_jour(c.societe, c.jour)
        o = next(o for o in sorted(c.societe["orgs"]) if org(c.societe, o).genre not in ("onu", "reseau"))
        q = Q.nouvelle(c.societe, c.monde, "Patiente 4", o, genre, c.lieu, c.monde["mois"])
        q["lieu"] = None
        n = {"id": "n9001", "nom": q["nom"], "genre": genre, "proprio": o, "de": c.lieu, "vers": "Mars", "depart": ici, "arrivee": ici + 3, "charge": None, "clandestin": False, "coque": q["id"], **plus}
        c.societe["navires"].append(n)
        return n, q

    def test_l_escorte_s_y_voit_en_kilometres_sans_aucun_combat(self):
        ceux = self.partir()
        x = {n["nom"]: n for n in AL.contacts(self.c)}
        for q in ceux:
            self.assertEqual(x[q["nom"]]["avis"], "ami")
            self.assertLess(x[q["nom"]]["distance"], 5000)
            self.assertTrue(x[q["nom"]]["a_vue"])
        self.assertIn(ceux[0]["nom"], executer(self.c, "alentours")[1])

    def test_on_n_en_sait_pas_plus_que_sur_la_carte(self):
        n, q = self.passant("patrouille")
        x = next(x for x in AL.contacts(self.c) if x["id"] == n["id"])
        self.assertEqual(x["avis"], "inconnu")
        self.assertNotIn("Patiente", x["nom"])

    def test_on_ne_tire_ni_d_un_quai_ni_de_trop_loin(self):
        c = self.c
        n, _ = self.passant()
        with patch.object(AL, "A_VUE", -1.0), self.assertRaisesRegex(Interdit, "trop loin"):
            AL.cible(c, n["id"])
        with self.assertRaisesRegex(Interdit, "Personne de ce nom"):
            AL.cible(c, "n123456")
        c.mission = None
        with self.assertRaisesRegex(Interdit, "quai"):
            AL.cible(c, n["id"])

    def test_tirer_sur_l_un_des_notres(self):
        c, lire, dit = self.c, Lire(), []
        a, b = self.partir()
        K.tour(c, f"attaquer {a['nom']}", lire, dit.append)
        combat, = lire.vus
        self.assertEqual({x.gabarit["coque"] for x in combat.batiments}, {a["id"], b["id"]}, "le second est au même propriétaire : il prend sa défense")
        self.assertTrue(all(x.camp == "eux" for x in combat.batiments))
        self.assertTrue(all(x >= ECHELLE for x in lire.vues[0]), "nous savions sur qui nous tirions")
        self.assertEqual(EC.compagnons(c), [])
        f = fautes.etat(c)["fautes"][-1]
        self.assertEqual((f["sorte"], f["envers"]), ("tir_ami", a["proprio"]))
        self.assertIn("ouvert le feu", c.journal[-1][1])

    def test_l_escorte_ne_tire_pas_sur_un_passant(self):
        c, lire = self.c, Lire()
        ceux, (n, q) = self.partir(), self.passant()
        with patch.object(A, "hostile", lambda c, q: False):
            K.ouvrir_le_feu(c, n["id"], lire, lambda _: None)
        self.assertEqual([x.gabarit["coque"] for x in lire.vus[0].batiments], [q["id"]])
        self.assertEqual(EC.compagnons(c), [])
        self.assertTrue(all(N.voyage(c.societe, k["id"]) for k in ceux), "ils suivent leur route")
        self.assertEqual(fautes.etat(c)["fautes"][-1]["sorte"], "tir_neutre")
        fautes.etat(c)["fautes"][-1]["sue"] = c.jour
        self.assertEqual(MO.raison(c, q)[0], "riposte")

    def test_l_escorte_d_un_convoi_defend_son_convoi(self):
        c, lire = self.c, Lire()
        c.mission["contenu"].pop("escorte")
        n, q = self.passant()
        g, garde = self.passant("patrouille", id="n9002", avec=n["id"])
        self.assertIn(garde, AL.camps(c, n)[0])
        K.ouvrir_le_feu(c, n["id"], lire, lambda _: None)
        self.assertEqual({x.gabarit["coque"] for x in lire.vus[0].batiments}, {q["id"], garde["id"]})

    def test_tirer_le_premier_sur_un_ennemi_n_est_pas_une_faute(self):
        c, lire = self.c, Lire()
        ceux, (n, q) = self.partir(), self.passant("rodeur")
        with patch.object(A, "hostile", lambda c, k: k is q):
            avant = len(fautes.etat(c)["fautes"])
            K.ouvrir_le_feu(c, n["id"], lire, lambda _: None)
        self.assertEqual(len(fautes.etat(c)["fautes"]), avant)
        self.assertEqual({x.gabarit["coque"] for x in lire.vus[0].batiments if x.origine == "nous"}, {k["id"] for k in ceux}, "l'escorte se bat avec nous")

    def test_une_ligne_courte_entre_au_registre_quand_on_lui_tire_dessus(self):
        c = self.c
        ici = R.mois_du_jour(c.societe, c.jour)
        n = next(n for n in TR.en_route(c.societe, c.monde, ici) if not any(x["id"] == n["id"] for x in c.societe["navires"]))
        with patch.object(AL, "contacts", lambda *_: [{"id": n["id"], "nom": n["nom"], "a_vue": True, "distance": 900}]):
            AL.cible(c, n["id"])
        self.assertIsNotNone(Q.coque(c.societe, n))


if __name__ == "__main__":
    unittest.main()
