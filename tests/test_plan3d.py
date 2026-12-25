import importlib.util
import unittest

from chantier import contenu as C
from chantier import flotte as F
from chantier import modeles as M
from chantier import pesanteur as PS
from chantier import plan3d as P3
from chantier.interface import executer
from chantier.carriere import Carriere

MOTEUR = importlib.util.find_spec("chantier.spatial3d")


def plans():
    for k in M.MODELES:
        v = F.composer(k)
        for tours in ((0, 4) if v.tambours else (None,)):
            yield k, tours, v, P3.convertir(v, tours=tours)


class Conversion(unittest.TestCase):
    def test_tous_les_modeles(self):
        for k, tours, v, (plan, jets) in plans():
            with self.subTest(k=k, tours=tours):
                places = [tuple(x["case"]) for x in plan["cases"]]
                self.assertEqual(len(places), len(set(places)))
                objets = sum(len(x["objets"]) for x in plan["cases"])
                self.assertEqual(objets, sum(1 for _, d in v.cases.items() if d["equipement"]))
                self.assertTrue(jets)
                self.assertEqual(plan["tambour"] is not None, bool(tours))
                axes = {tuple(o.get("capacites", {}).get("axe", ())) for x in plan["cases"] for o in x["objets"] if o.get("capacites", {}).get("axe")}
                self.assertTrue(axes)
                self.assertTrue(all(tuple(j["axe"]) in axes for j in jets))

    def test_une_tour_pousse_vers_la_proue(self):
        plan, jets = P3.convertir(F.composer("croiseur"), tours=0)
        self.assertIn((-1, 0, 0), [x["axe"] for x in jets])
        ponts = [x for x in plan["cases"] if x["type"] == "pont" and x["objets"]]
        self.assertTrue(all(any(s["normale"] == (-1, 0, 0) for s in x["surfaces"]) for x in ponts))

    @unittest.skipUnless(MOTEUR, "le moteur 3D n'est pas dans cette branche")
    def test_le_moteur_lit_tout_et_l_on_va_partout(self):
        from chantier.spatial3d import AXES, G, Plan3D, Vol3D, pesanteur
        for k, tours, v, (plan, _) in plans():
            with self.subTest(k=k, tours=tours):
                p = Plan3D.importer(plan)
                depart = next(c for c, x in sorted(p.cases.items()) if x.accessible)
                atteintes, file = {depart}, [depart]
                for c in file:
                    for d in AXES:
                        q = tuple(a + b for a, b in zip(c, d))
                        if q not in atteintes and p.libre(c, q):
                            atteintes.add(q)
                            file.append(q)
                lits = [c for c, x in p.cases.items() if x.accessible and any(o.type in ("couchette", "dortoir", "cabine") for o in x.objets)]
                self.assertTrue(set(lits) <= atteintes)
                for c, cell in p.cases.items():
                    if not cell.accessible:
                        continue
                    for d in AXES:
                        q = tuple(a + b for a, b in zip(c, d))
                        voisin = p.cases.get(q)
                        if voisin is None or voisin.type == "exterieur":
                            s = cell.surface(tuple(-n for n in d))
                            self.assertTrue(s and s.ferme, f"{k} : ouverture vers le vide en {c} {d}")
                if tours:
                    vol = Vol3D(1e6)
                    tournent = [c for c in lits if p.tambour.contient(p.position(c))]
                    self.assertTrue(tournent)
                    for c in tournent:
                        g = pesanteur(vol, p.position(c), p.tambour)
                        sols = [s for s in p.cases[c].surfaces if p.appui_naturel(c, s.normale, g)]
                        self.assertTrue(sols, f"pas de sol en {c}, {max(abs(a) for a in g) / G:.2f} g")


class Bottes(unittest.TestCase):
    def test_prise_selon_le_sol(self):
        self.assertEqual(PS.prise({"type": "pont", "materiau": "magnetique"}), 1.0)
        self.assertEqual(PS.prise({"type": "porte", "materiau": "titane"}), PS.PRISE_ORDINAIRE)
        self.assertEqual(PS.prise({"type": "pont", "materiau": "composite"}), 0.0)

    def test_sans_la_technique_on_flotte(self):
        c = Carriere()
        c.bord.etats.pop("bottes_magnetiques", None)
        PS.equiper(c)
        self.assertFalse(PS.bottes(c))
        self.assertIn("découvrir", executer(c, "gravite bottes oui")[1])
        c.bord.etats["bottes_magnetiques"] = 2
        PS.equiper(c)
        self.assertFalse(PS.bottes(c))
        PS.fabriquer_bottes(c, 1)
        c.vie.setdefault("gravite", {})["bottes"] = True
        self.assertTrue(PS.bottes(c))


if __name__ == "__main__":
    unittest.main()
