"""L'aviso de série doit assurer les services du bord même sur sa lancée."""
import json
import unittest
from collections import Counter

from chantier import contenu, flotte, plan3d
from chantier.simulation3d import Simulation3D
from chantier.spatial3d import G, Plan3D, Vol3D, montage_compatible, mul
from chantier.vaisseau import Vaisseau
from objets import configurations


def machines(v):
    plan, _ = plan3d.convertir(v, tours=0)
    sim = Simulation3D(Plan3D.importer(plan), Vol3D(v.masse() * 1000))
    sim.alimenter()
    return [m for m in sim.machines.values() if m.objet.type in ("reacteur", "recycleur")]


class Aviso(unittest.TestCase):
    def test_le_service_en_vol_libre_et_la_tenue_sous_poussee(self):
        v = flotte.composer("aviso")
        utiles = machines(Vaisseau.importer(json.loads(json.dumps(v.exporter()))))
        self.assertEqual(Counter(m.objet.type for m in utiles), {"reacteur": 8, "recycleur": 2})
        for m in utiles:
            self.assertEqual(m.service, 1, m.motif)
            for g in (0, 0.05, 1):
                self.assertTrue(montage_compatible(m.objet, mul(m.objet.face, -g * G)))
            self.assertFalse(montage_compatible(m.objet, mul(m.objet.face, -2 * G)))
            self.assertFalse(montage_compatible(m.objet, mul(m.objet.face, G)))

    def test_la_masse_et_le_cout_du_montage_comptent(self):
        v = flotte.composer("aviso")
        b = v.bilan(personnes=18)
        self.assertGreaterEqual(b["acceleration"], flotte.fiche("aviso")["acceleration"])
        self.assertGreaterEqual(b["ergols"], flotte.fiche("aviso")["jours"])
        self.assertLessEqual(b["energie_utilisee"], b["energie_produite"])
        self.assertLessEqual(b["chaleur"], b["evacuation"])
        masse, prix = v.masse(), flotte.cout(v)
        for _, t in v.tuiles():
            f = contenu.TUILES[t["type"]]
            if f["couche"] == "equipement" and f["lieu"] == "interieur":
                for regime in ("apesanteur", "faible", "poussee"):
                    self.assertTrue(configurations.fonctionne(t["config"], regime))
                del t["config"]
            else:
                self.assertNotIn("config", t)
        self.assertLess(v.masse(), masse)
        self.assertLess(flotte.cout(v), prix)

    def test_un_ancien_plan_fixe_ne_recoit_aucun_montage_gratuit(self):
        m = dict(flotte.fiche("aviso"))
        del m["regimes"]
        ancien = Vaisseau.importer(flotte.batir(m, "ancien").exporter())  # comme composer
        d = json.loads(json.dumps(ancien.exporter()))
        repris = Vaisseau.importer(d)
        self.assertEqual(d, json.loads(json.dumps(repris.exporter())))
        self.assertEqual(ancien.masse(), repris.masse())
        self.assertTrue(all("config" not in t for _, t in repris.tuiles()))
        vitaux = machines(repris)
        self.assertEqual(len(vitaux), 10)
        self.assertTrue(all(m.motif == "orientation / tenue" for m in vitaux))

    def test_un_regime_non_couvert_ne_disparait_pas(self):
        with self.assertRaisesRegex(ValueError, "montage"):
            flotte.batir(dict(flotte.fiche("aviso"), regimes=("forte", "apesanteur")), "essai")
