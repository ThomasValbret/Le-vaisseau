import importlib.util
import unittest

from chantier import contenu as C
from chantier import flotte as F
from chantier import modeles as M
from chantier import pesanteur as PS
from chantier import plan3d as P3
from chantier.interface import executer
from chantier.carriere import Carriere
from chantier import parois as PA
from chantier.vaisseau import recette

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

    def test_un_moteur_a_jet_devient_un_propulseur(self):
        from copy import deepcopy
        v = deepcopy(F.composer("aviso"))
        case = next(c for c, d in v.cases.items() if d.get("equipement") and d["equipement"]["type"] == "moteur")
        v.cases[case]["equipement"]["type"] = "moteur_chimique"
        _, jets = P3.convertir(v, tours=0)
        chimiques = [j for j in jets if j["source"] == "moteur_chimique"]
        self.assertEqual(len(chimiques), 1)
        self.assertAlmostEqual(chimiques[0]["poussee"], C.TUILES["moteur_chimique"]["jet"] * 1000)
        self.assertEqual(chimiques[0]["carburant"], "liquide")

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


class Parois(unittest.TestCase):
    def test_la_conversion_nomme_coque_cloison_et_pont(self):
        plan, _ = P3.convertir(Carriere().vaisseau)
        sortes = {s.get("sorte") for case in plan["cases"] for s in case["surfaces"]}
        self.assertIn("coque", sortes)
        self.assertTrue(sortes <= {"coque", "cloison", "pont"})
        if MOTEUR:
            from chantier.spatial3d import Plan3D
            p = Plan3D.importer(plan)
            self.assertTrue(all(s.sorte in PA.SORTES for cell in p.cases.values() for s in cell.surfaces))

    def test_une_paroi_partagee_ne_compte_qu_une_fois(self):
        from chantier.spatial3d import Cellule, Plan3D, Surface
        p = Plan3D()
        p.cases[(0, 0, 0)] = Cellule(surfaces=[Surface((-1, 0, 0), sorte="cloison")])
        p.cases[(1, 0, 0)] = Cellule(surfaces=[Surface((1, 0, 0), sorte="cloison")])
        uniques = PA.surfaces_uniques(p)
        self.assertEqual(len(uniques), 1)
        masse = PA.masse_structure_kg(p)
        pont = PA.masse_tuile_kg("pont", "acier")
        cloison = PA.masse_paroi_kg("cloison", "acier")
        self.assertAlmostEqual(masse, 2 * pont + cloison)

    def test_une_face_se_pese_par_surface_et_epaisseur(self):
        face = PA.fiche_face("coque", "acier")
        self.assertAlmostEqual(face["surface_m2"], 4.0)
        self.assertAlmostEqual(face["epaisseur_m"], 0.25)
        self.assertAlmostEqual(face["masse"], 7850.0)
        self.assertAlmostEqual(face["masse"], PA.masse_tuile_kg("coque", "acier"))
        self.assertAlmostEqual(PA.fiche_face("cloison", "acier")["epaisseur_m"], 0.10)
        self.assertAlmostEqual(PA.fiche_face("pont", "acier")["epaisseur_m"], 0.075)

    def test_une_paroi_sans_tuile_est_une_peau_pas_un_blindage(self):
        peau, tuile = PA.fiche_paroi("coque", "acier"), PA.fiche("coque", "acier")
        self.assertAlmostEqual(peau["epaisseur_m"], 0.025)
        self.assertAlmostEqual(peau["masse"], tuile["masse"] / 10)
        self.assertEqual((peau["resistance"], peau["etanche"]), (tuile["resistance"], tuile["etanche"]))

    def test_le_passage_en_volume_ne_double_pas_la_masse(self):
        c = Carriere()
        tuiles = c.vaisseau.masse()
        creees = PA.migrer_materiel(c)["parois_creees_kg"] / 1000
        self.assertGreater(creees, 0)
        self.assertLess(creees, 0.2 * tuiles)

    def test_la_fiche_lit_le_catalogue(self):
        f = PA.fiche("coque", "acier")
        tonnes, composants = recette("coque", "acier")
        self.assertEqual(f["tonnes"], tonnes)
        self.assertEqual(f["composants"], composants)
        self.assertTrue(f["etanche"])
        self.assertEqual(f["resistance"], C.MATERIAUX["acier"]["resistance"])
        self.assertFalse(PA.fiche("pont", "acier")["etanche"])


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
