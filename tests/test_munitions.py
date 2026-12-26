"""L'armement du vaisseau de départ : ce qu'il porte, qui le commande, et des munitions que l'on tire pour de bon."""
import json
import unittest

from chantier import bord3d as B3
from chantier import contenu as C
from chantier import flotte as F
from chantier import munitions as MU
from chantier import quarts as Q
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit, Vaisseau
from vaisseau.campagne import appliquer, engager
from vaisseau.combat3d import Combat3D
from vaisseau.espace import armes_du_bord
from vaisseau.partie_hybride import PartieHybride
from vaisseau.sauvegarde import equiper

from .aide import ancien_vaisseau, officiers


def abimer(v, *types, etat=0):
    for _, t in v.tuiles():
        if t["type"] in types:
            t["etat"] = etat


class Plan(unittest.TestCase):
    def test_le_depart_porte_ses_armes_et_leurs_postes(self):
        v = Vaisseau.depart()
        n = {k: v.nombre(k) for k in ("lance_missiles", "arme", "lance_leurres", "magasin_munitions", "hangar", "poste_tir", "poste_drones")}
        self.assertEqual(n, {"lance_missiles": 2, "arme": 1, "lance_leurres": 1, "magasin_munitions": 1, "hangar": 1, "poste_tir": 2, "poste_drones": 1})
        bord = armes_du_bord(Carriere(3).exporter())
        self.assertEqual((bord["tubes"], bord["montures"]), (6, ["canon_court"]))

    def test_les_autres_vaisseaux_armes_ont_de_quoi_viser(self):
        for modele in ("fregate", "porte_drones"):
            v = F.composer(modele)
            self.assertEqual(MU.pointage(t for _, t in v.tuiles()), 1000, modele)
            self.assertEqual(MU.guidage(t for _, t in v.tuiles()), 1000, modele)


class Commander(unittest.TestCase):
    def test_la_passerelle_prend_le_relais_en_visant_moins_bien(self):
        c = Carriere(3)
        plein = engager(c, "chasseur")
        abimer(c.vaisseau, "poste_tir", "poste_drones")
        relais = engager(c, "chasseur")
        self.assertEqual((relais.pointage, relais.guidage), (MU.PASSERELLE, MU.PASSERELLE))
        for k in ("missile", "antimissile", "laser"):
            self.assertLess(relais.chances()[k], plein.chances()[k])
        self.assertLess(relais.chasse(), plein.chasse())
        self.assertEqual(armes_du_bord(c.exporter())["tubes"], 6)
        abimer(c.vaisseau, "pilotage", "commandement")
        self.assertEqual(engager(c, "chasseur").pointage, 0)
        self.assertEqual(armes_du_bord(c.exporter())["tubes"], 0)

    def test_en_vol_un_poste_detruit_se_sent_aussitot(self):
        c = officiers(Carriere("a"))
        Q.activer(c)
        c.partir()
        while c.etape():
            c.choisir(0)
        B3.ouvrir(c)
        b = Combat3D(PartieHybride(c), "chasseur")
        self.assertEqual((b.pointage, len(b.tubes), len(b.montures), b.drones, b.stocks["leurres"]), (1000, 6, 1, 2, 4))
        for m in b.sim.machines.values():
            if m.objet.type == "poste_tir":
                m.objet.etat = 0
        b.sim.reconcilier()
        b.sim.alimenter()
        b._relire()
        self.assertEqual(b.pointage, MU.PASSERELLE)
        b.ordres["drones"] = "eclairage"
        for _ in range(60):
            b._voler_drones()
        self.assertGreater(b.escadrille.distance(b.nous), 0)        # les drones de série volent aussi


class Reserve(unittest.TestCase):
    def test_au_depart_les_tubes_sont_pleins_et_la_soute_attend(self):
        v = {g["cle"]: (g["reste"], g["places"]) for g in MU.vue(Carriere(3))["genres"]}
        self.assertEqual(v, {"missiles": (24, 36), "antimissiles": (12, 12), "leurres": (4, 8)})

    def test_ce_qui_est_tire_manque_puis_se_rachete(self):
        c = Carriere(3)
        b = engager(c, "corsaire")
        b.stocks.update(missiles=10, antimissiles=3, leurres=1)
        b.rendre()
        appliquer(c, b)
        c.credits = 1000
        c = Carriere.importer(json.loads(json.dumps(c.exporter())))
        suivant = engager(c, "corsaire")
        self.assertEqual({k: suivant.stocks[k] for k in MU.GENRES}, {"missiles": 10, "antimissiles": 3, "leurres": 1})
        self.assertIn("6 missiles", executer(c, "munitions missiles 6")[1])
        self.assertEqual((c.credits, equiper(c.exporter())[1]["missiles"]), (1000 - 6 * MU.prix(c, "missiles"), 16))
        c.credits = 10
        with self.assertRaisesRegex(Interdit, "crédits"):
            MU.acheter(c)
        c.credits = 5000
        MU.acheter(c)
        self.assertEqual(MU.vue(c)["plein"], 0)
        with self.assertRaisesRegex(Interdit, "pleins"):
            MU.acheter(c)

    def test_on_ne_charge_qu_a_quai_et_dans_la_place(self):
        c = officiers(Carriere("a"))
        with self.assertRaisesRegex(Interdit, "places"):
            MU.acheter(c, "missiles", 13)
        c.partir()
        with self.assertRaisesRegex(Interdit, "quai"):
            MU.acheter(c)

    def test_un_lanceur_detruit_emporte_ses_missiles(self):
        c = Carriere(3)
        c.credits = 5000
        MU.acheter(c)
        abimer(c.vaisseau, "lance_missiles")
        self.assertEqual(equiper(c.exporter())[1]["missiles"], C.TUILES["magasin_munitions"]["missiles"])

    def test_un_ancien_vaisseau_garde_ses_caisses_et_ses_deux_tubes(self):
        ancien_vaisseau(self)
        c = Carriere(3)
        o = equiper(c.exporter())[1]
        n = c.vaisseau.nombre("lance_missiles")
        self.assertEqual((o["missiles"], o["antimissiles"], o["leurres"]), (12 + 12 * n, 12, 4))
        self.assertEqual(armes_du_bord(c.exporter())["tubes"], 2 + 3 * n)


if __name__ == "__main__":
    unittest.main()
