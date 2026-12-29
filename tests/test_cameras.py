import json
import unittest

from chantier import cameras as K
from chantier import objets_bord as OB
from chantier import quarts as Q
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu


def neuve():
    c = Carriere("cameras")
    Q.activer(c)
    return c


def cacher(c, nom):
    """Met quelqu'un là où rien ne le montre."""
    vues, formes, _ = K.regard(c)
    case = next(k for k in sorted(Q.Plan(c).sol) if k not in vues and k not in formes)
    c.vie["quarts"]["gens"][nom]["case"] = list(case)
    return case


class Cameras(unittest.TestCase):
    def test_le_constructeur_ne_filme_pas_ou_l_on_vit(self):
        c = neuve()
        self.assertTrue(K.de(c.vaisseau))
        self.assertFalse(any(e["intime"] for e in K.regard(c)[2]))

    def test_un_mur_arrete_le_regard(self):
        c = neuve()
        k = K.de(c.vaisseau)[0]
        case, piece, murs, bord = tuple(k["case"]), Q.Plan(c).piece, K._murs(c.vaisseau), K._bord(c.vaisseau)
        self.assertEqual({piece[x] for x in K.champ(case, 9, 360, 0, murs, bord) if x in piece}, {piece[case]})
        self.assertGreater(len({piece[x] for x in K.champ(case, 9, 360, 0, murs, bord, 1) if x in piece}), 1)

    def test_hors_de_vue_on_garde_la_derniere_image(self):
        c = neuve()
        K.suivre(c)
        nom = next(iter(c.equipage))
        avant = c.vie["vues"][nom]["case"]
        case = cacher(c, nom)
        vu = K.suivre(c)
        self.assertEqual(vu["gens"][nom]["case"], avant)
        K.retenir(c, nom)
        self.assertEqual(K.suivre(c)["gens"][nom]["case"], list(case))

    def test_le_thermique_voit_sans_reconnaitre(self):
        c = neuve()
        K.suivre(c)
        nom = next(iter(c.equipage))
        case = cacher(c, nom)
        c.vaisseau.cameras = [{"case": list(case), "type": "cam_incendie", "vers": 0, "coupee": False}]
        vu = K.suivre(c)
        self.assertIn(list(case), vu["chaleurs"])
        self.assertIsNotNone(vu["gens"][nom])

    def test_un_lieu_collectif_filme_ne_gene_que_les_civils(self):
        c = neuve()
        v = c.vaisseau
        ponts = sorted(k for k, d in v.cases.items() if d["structure"] and d["structure"]["type"] == "pont")
        carre, prive = (next(k for k in ponts if K._lieu(v, k) == x) for x in ("commun", "prive"))
        k, p = ({"type": K.SERIE, "case": list(x), "vers": 0, "coupee": False} for x in (carre, prive))
        self.assertEqual((K._malvenue(c, k), K._malvenue(c, p)), (0, 1))
        self.assertEqual(K._gener(c, k, True), "")
        v.cameras = [k]
        avant = {n: q["confiance"] for n, q in c.equipage.items()}
        c.allegeance["statut"] = "corsaire"
        self.assertEqual((K._malvenue(c, k), K._malvenue(c, p)), (K.MOINDRE, 1))
        K.changer_d_equipage(c, "onu")
        self.assertTrue(all(q["confiance"] < avant[n] for n, q in c.equipage.items()))
        perdu = {n: q["confiance"] for n, q in c.equipage.items()}
        c.allegeance["statut"] = "pirate"
        K.changer_d_equipage(c, "corsaire")
        self.assertEqual(perdu, {n: q["confiance"] for n, q in c.equipage.items()})

    def test_sans_courant_plus_d_images(self):
        c = neuve()
        avant = len(K.regard(c)[0])
        for _, t in c.vaisseau.tuiles():
            if t["type"] in K.COURANT:
                t["etat"] = 0
        vues, _, etats = K.regard(c)
        self.assertLess(len(vues), avant)
        self.assertTrue(all(e["panne"] for e in etats))

    def test_filmer_les_couchettes_coute_la_confiance(self):
        c = neuve()
        type_ = K.SERIE
        lit = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "couchette")
        nom = next(iter(c.equipage))
        avant, credits = c.equipage[nom]["confiance"], c.credits
        K.poser(c, type_, lit)
        self.assertLess(c.equipage[nom]["confiance"], avant)
        self.assertLess(c.credits, credits)
        n = len(K.de(c.vaisseau)) - 1
        with self.assertRaises(Interdit):
            K.poser(c, type_, lit)
        K.couper(c, n)
        self.assertEqual(K.regard(c)[2][n]["panne"], "coupée sur votre ordre")

    def test_la_camera_a_volet_ne_gene_pas(self):
        c = neuve()
        lit = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "couchette")
        nom = next(iter(c.equipage))
        avant = c.equipage[nom]["confiance"]
        K.poser(c, "cam_volet", lit)
        self.assertEqual(c.equipage[nom]["confiance"], avant)

    def test_le_casque_suit_son_porteur(self):
        c = neuve()
        K.suivre(c)
        nom = next(iter(c.equipage))
        case = cacher(c, nom)
        c.vaisseau.cameras.append({"type": "cam_casque", "porteur": nom, "vers": 0, "coupee": False})
        self.assertIsNone(K.suivre(c)["gens"][nom])
        self.assertIn(case, K.regard(c)[0])

    def test_le_feu_cache_ne_declenche_pas_un_detecteur_invente(self):
        c = neuve()
        K.suivre(c)
        c.vaisseau.cameras = []
        vues, _, _ = K.regard(c)
        case = next(k for k in sorted(Q.Plan(c).piece) if k not in vues)
        OB.etat(c)["feux"] = [[*case, 200]]
        vu = K.suivre(c)
        self.assertEqual(vu["feux"], [])
        self.assertEqual(vu["alarmes"], [])
        c.vie["quarts"]["gens"][c.capitaine["nom"]]["case"] = list(case)
        self.assertIn(Q.Plan(c).piece[case], K.suivre(c)["alarmes"])

    def test_la_page_ne_recoit_pas_la_vraie_place(self):
        j = Jeu(graine="cameras")
        j.etat()
        nom = next(iter(j.c.equipage))
        case = cacher(j.c, nom)
        g = next(g for g in j.etat()["gens"] if g["nom"] == nom)
        self.assertTrue(g["vu"])
        self.assertNotEqual(tuple(g["case"]), case)
        self.assertEqual(g["trace"], [])
        e = j.agir({"type": "homme", "action": "appeler", "nom": nom})
        self.assertIsNone(e["refus"])
        self.assertEqual(tuple(next(g for g in e["gens"] if g["nom"] == nom)["case"]), case)

    def test_se_sauvegarde(self):
        c = neuve()
        K.suivre(c)
        K.couper(c, 0)
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(d.vaisseau.cameras, c.vaisseau.cameras)
        self.assertEqual(d.vie["vues"], c.vie["vues"])


if __name__ == "__main__":
    unittest.main()
