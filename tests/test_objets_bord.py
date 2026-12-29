import json
import unittest

from chantier import besoins as B
from chantier import infirmerie as INF
from chantier import objets_bord as OB
from chantier import quarts as Q
from chantier import vivres as VI
from chantier import rangements as R
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


def neuve():
    c = Carriere()
    Q.activer(c)
    return c


def gens(c):
    return c.vie["quarts"]["gens"]


def total(c, objet):
    return OB.nombre(c, objet) + sum(g["porte"]["nombre"] for g in gens(c).values() if g.get("porte") and g["porte"]["objet"] == objet)


class Ranger(unittest.TestCase):
    def test_le_port_remplit_les_soutes_sans_les_deborder(self):
        c = neuve()
        VI.regler_marge(c, "rations", 5000)
        OB.ravitailler(c, Q.Plan(c))
        self.assertEqual(OB.nombre(c, "rations"), c.vaisseau.somme("rations"))
        for p in OB.etat(c)["piles"]:
            self.assertTrue(OB.range_(c, p), p)
        cases = {tuple(p["case"]) for p in OB.etat(c)["piles"]}
        for k in cases:
            la = [p for p in OB.etat(c)["piles"] if tuple(p["case"]) == k and p["objet"] not in OB.AU_MUR]
            s = R.SUPPORTS["rack_arrimage" if c.vaisseau.cases[k]["equipement"]["type"] == "soute" else "casier_sec"]
            self.assertLessEqual(sum(p["nombre"] * OB.fiche(p["objet"]).litres for p in la), s.volume_l)
            self.assertLessEqual(sum(p["nombre"] * OB.fiche(p["objet"]).masse for p in la), s.charge_kg)
        avant = json.dumps(OB.etat(c))
        OB.ravitailler(c, Q.Plan(c))
        self.assertEqual(json.dumps(OB.etat(c)), avant)                 # rien ne manque : rien ne change

    def test_on_range_ce_qui_traine_sans_en_perdre(self):
        c = neuve()
        plan = Q.Plan(c)
        OB.consommer(c, "rations", 200)
        OB.poser(c, "rations", 70, plan.libres[-1])
        avant = total(c, "rations")
        porte = set()
        for _ in range(240):
            Q.avancer(c)
            porte |= {n for n, g in gens(c).items() if g.get("porte")}
            self.assertEqual(total(c, "rations"), avant)
        self.assertTrue(porte)
        self.assertTrue(all(OB.range_(c, p) for p in OB.etat(c)["piles"]))

    def test_le_capitaine_choisit_ou_et_ce_que_l_on_laisse(self):
        c = neuve()
        plan = Q.Plan(c)
        p = next(p for p in OB.etat(c)["piles"] if p["objet"] == "livres")
        with self.assertRaises(Interdit):
            Q.ordonner(c, "Lin", {"quoi": "ranger", "pile": p["id"]})
        with self.assertRaises(Interdit):
            Q.ordonner(c, "Lin", {"quoi": "ranger", "pile": 9999})
        Q.ordonner(c, "Lin", {"quoi": "ranger", "pile": p["id"], "case": plan.libres[0]})
        for _ in range(40):
            Q.avancer(c)
            for x in OB.etat(c)["piles"]:
                x["laisse"] = True
        self.assertTrue(any(x["objet"] == "livres" and tuple(x["case"]) == plan.libres[0] for x in OB.etat(c)["piles"]))

    def test_un_rangement_plein_refuse_a_l_ordre_et_au_depot(self):
        c = neuve()
        plan = Q.Plan(c)
        soute = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "soute")
        lit = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "medical")
        OB.poser(c, "tissus", 60, plan.libres[-1])
        pile = OB.etat(c)["piles"][-1]
        ordre = {"quoi": "ranger", "pile": pile["id"], "case": soute}
        with self.assertRaisesRegex(Interdit, "place de ça"):
            Q.ordonner(c, "Lin", {**ordre, "case": lit})
        OB.consommer(c, "rations", 10 ** 6)
        Q.ordonner(c, "Lin", ordre)
        self.assertGreater(OB.libre(c, soute, "tissus"), 0)
        for _ in range(60):
            Q.avancer(c)
            if (gens(c)["Lin"]["ordre"] or {}).get("charge"):
                break
        self.assertTrue(gens(c)["Lin"]["ordre"]["charge"])
        OB.poser(c, "tissus", OB.libre(c, soute, "tissus"), soute)      # quelqu'un d'autre a pris la place pendant le trajet
        self.assertEqual(OB.libre(c, soute, "tissus"), 0)
        plein, avant = sum(p["nombre"] for p in OB.etat(c)["piles"] if tuple(p["case"]) == soute), total(c, "tissus")
        while gens(c)["Lin"]["ordre"] and gens(c)["Lin"]["ordre"].get("pile") == pile["id"] and gens(c)["Lin"]["ordre"].get("charge"):
            Q.avancer(c)
        self.assertEqual(sum(p["nombre"] for p in OB.etat(c)["piles"] if tuple(p["case"]) == soute), plein)
        self.assertEqual(total(c, "tissus"), avant)
        self.assertTrue(any("plein" in t for _, t in c.journal))
        with self.assertRaisesRegex(Interdit, "plein"):
            Q.ordonner(c, "Lin", ordre)

    def test_une_chose_n_a_pas_sa_place_partout(self):
        c = neuve()
        lit = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "medical")
        soute = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "soute")
        self.assertIsNone(OB.peut_ranger(c.vaisseau, "medicaments", lit))
        self.assertIsNone(OB.peut_ranger(c.vaisseau, "medicaments", soute))
        self.assertIn("place", OB.peut_ranger(c.vaisseau, "outils", lit))


class User(unittest.TestCase):
    def reparer(self, c, minutes=60):
        case, t = next((k, t) for k, t in c.vaisseau.tuiles() if t["type"] == "recycleur")
        t["etat"] = 320
        Q.ordonner(c, "Maud", {"quoi": "reparer", "case": case})
        for _ in range(minutes):
            Q.avancer(c)
        return t["etat"]

    def test_sans_outils_on_repare_moins_vite(self):
        c, d = neuve(), neuve()
        OB.consommer(d, "outils", 99)
        self.assertGreater(self.reparer(c), self.reparer(d) + 10)
        self.assertEqual(gens(c)["Maud"]["porte"]["objet"], "outils")

    def test_reparer_mange_des_pieces(self):
        c = neuve()
        avant = OB.nombre(c, "composants")
        self.reparer(c, 200)
        self.assertLess(OB.nombre(c, "composants"), avant)
        c = neuve()
        OB.consommer(c, "composants", 999)
        self.assertLessEqual(self.reparer(c, 400), 400)

    def test_un_soin_prend_un_medicament(self):
        c = neuve()
        INF.marquer(c, "Tomas", 5)
        Q.avancer(c)
        medecin = next(n for n, p in c.equipage.items() if p["specialite"] == "medecine")
        avant = total(c, "medicaments")
        for _ in range(600):
            Q.avancer(c)
            if gens(c)["Tomas"]["soin"]["jour"]:
                break
        self.assertEqual(total(c, "medicaments"), avant - 1)
        avec = gens(c)["Tomas"]["soin"]["qualite"]
        gens(c)["Tomas"]["soin"].update(jour=0, qualite=0)
        self.assertLess(INF.soigner(c, medecin, "Tomas", False), avec)

    def test_ce_qui_traine_se_gate(self):
        c = neuve()
        plan = Q.Plan(c)
        OB.consommer(c, "medicaments", 999)
        OB.poser(c, "medicaments", 5, plan.libres[0])
        for _ in range(950):
            c.jour += 1
            OB.nuit(c, plan)
        self.assertEqual(OB.nombre(c, "medicaments"), 0)


class Bruler(unittest.TestCase):
    def feu(self):
        c = neuve()
        case = next(k for k, t in c.vaisseau.tuiles() if t["type"] == "cuisine")
        OB.allumer(c, case)
        return c, case

    def test_l_equipage_court_au_feu_et_l_eteint(self):
        c, _ = self.feu()
        faits = set()
        for _ in range(120):
            Q.avancer(c)
            faits |= {g["fait"] for g in gens(c).values()}
        self.assertIn("combat le feu", faits)
        self.assertEqual(OB.etat(c)["feux"], [])

    def test_seul_le_feu_grandit_et_gagne(self):
        c, case = self.feu()
        plan = Q.Plan(c)
        for x, y in [(case[0] - 1, case[1]), (case[0], case[1] - 1)]:
            OB.poser(c, "livres", 200, (x, y))
        etat = c.vaisseau.dessus(case)["etat"]
        for m in range(240):
            c.vie["quarts"]["minute"] = m
            OB.bruler(c, plan)
        self.assertLess(c.vaisseau.dessus(case)["etat"], etat)
        self.assertLess(OB.nombre(c, "livres"), 420)

    def test_sans_air_pas_de_feu(self):
        c, case = self.feu()
        plan = Q.Plan(c)
        gens(c)["Lin"]["case"] = list(case)
        # La sûreté appartient au geste physique. La commande du capitaine
        # est différée : ne pas rétablir une purge instantanée pour ce test.
        with self.assertRaises(Interdit):
            OB.purger(c, plan, case)
        ailleurs = next(k for k in plan.libres if plan.piece[k] != plan.piece[case])
        for g in gens(c).values():
            g["case"] = list(ailleurs)
        Q.purger(c, case)
        self.assertTrue(OB.etat(c)["feux"])  # pas d'effet au clic
        OB.purger(c, plan, case)
        self.assertEqual(OB.etat(c)["feux"], [])


class Voyager(unittest.TestCase):
    def test_on_mange_et_l_on_peut_manquer(self):
        c = neuve()
        plan = Q.Plan(c)
        c.mission = {"x": 1}
        avant = OB.nombre(c, "rations")
        self.assertEqual([x for x in OB.nuit(c, plan) if x[1]], [])
        self.assertLess(OB.nombre(c, "rations"), avant)
        B.jeter(c, 12)
        OB.nuit(c, plan)
        self.assertEqual(OB.nombre(c, "dechets"), 12)                   # les sacs suivent le compte de besoins.py
        B.larguer(c)
        OB.nuit(c, plan)
        self.assertEqual(OB.nombre(c, "dechets"), 0)
        OB.consommer(c, "rations", 9999)
        self.assertTrue(any(pause for _, pause in OB.nuit(c, plan)))

    def test_la_sauvegarde_garde_tout(self):
        c = neuve()
        OB.poser(c, "rations", 70, Q.Plan(c).libres[-1])
        OB.allumer(c, next(k for k, t in c.vaisseau.tuiles() if t["type"] == "cuisine"))
        Q.avancer(c, 7)
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(Q.avancer(c, 200), Q.avancer(d, 200))
        self.assertEqual(c.exporter(), d.exporter())


if __name__ == "__main__":
    unittest.main()
