import json
import unittest

from chantier import cameras as CAM
from chantier import infirmerie as INF
from chantier import quarts as Q
from chantier import sante as SA
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu

from .aide import module_ancien_vaisseau

setUpModule = module_ancien_vaisseau   # ces essais visent des cases précises


def blesser(c, **jours):
    for nom, j in jours.items():
        INF.marquer(c, nom, j)


def neuve(lits=1, **jours):
    c = Carriere()
    Q.activer(c)
    Q.accepter(c)
    reste = lits
    for _, t in c.vaisseau.tuiles():
        if t["type"] == "medical":
            t["etat"] = 1000 if reste > 0 else 100
            reste -= 1
    blesser(c, **jours)
    return c


def gens(c):
    return c.vie["quarts"]["gens"]


class Lits(unittest.TestCase):
    def test_un_lit_un_patient_le_plus_atteint_d_abord(self):
        c = neuve(1, Tomas=4, Lin=12)
        r = Q.avancer(c)
        self.assertEqual((gens(c)["Lin"]["soin"]["ou"], gens(c)["Tomas"]["soin"]["ou"]), ("lit", "couchette"))
        self.assertTrue(any(e["type"] == "lits" and e["pause"] for e in r))
        self.assertFalse(any(e["type"] == "lits" for e in Q.avancer(c, 5)))      # on ne le dit qu'une fois

    def test_le_capitaine_choisit_qui_garde_le_lit(self):
        c = neuve(1, Tomas=4, Lin=12)
        Q.avancer(c)
        with self.assertRaises(Interdit):
            Q.aliter(c, "Tomas")
        with self.assertRaises(Interdit):
            Q.aliter(c, "Maud")
        Q.aliter(c, "Tomas", a_la_place="Lin")
        Q.avancer(c, 30)
        self.assertEqual((gens(c)["Tomas"]["soin"]["ou"], gens(c)["Lin"]["soin"]["ou"]), ("lit", "couchette"))

    def test_un_lit_sans_air_ne_sert_plus(self):
        c = neuve(9, Tomas=4)
        plan = Q.Plan(c)
        self.assertTrue(INF.lits(plan))
        plan.air = set()
        self.assertEqual(INF.lits(plan), [])

    def test_sans_couchette_on_guerit_par_terre(self):
        c = neuve(0, Tomas=4)
        for _, t in c.vaisseau.tuiles():
            if t["type"] in INF.COUCHAGES:
                t["etat"] = 0
        Q.avancer(c)
        self.assertEqual(gens(c)["Tomas"]["soin"]["ou"], "pont")

    def test_deux_patients_ne_partagent_jamais_un_lit(self):
        c = neuve(9, **{n: 5 for n in Carriere().equipage})
        Q.avancer(c)
        lits = [tuple(g["soin"]["case"]) for g in gens(c).values() if g.get("soin") and g["soin"]["ou"] == "lit"]
        self.assertEqual(len(lits), len(set(lits)))


class Porter(unittest.TestCase):
    def test_on_porte_qui_ne_peut_pas_marcher(self):
        c = neuve(1)
        gens(c)["Lin"]["case"] = list(max(Q.Plan(c).sol))
        blesser(c, Lin=12)
        faits = set()
        for _ in range(60):
            Q.avancer(c)
            faits |= {g["fait"] for g in gens(c).values()}
        self.assertIn("porte Lin", faits)
        self.assertEqual(gens(c)["Lin"]["case"], gens(c)["Lin"]["soin"]["case"])
        self.assertFalse(any(g["ordre"] and g["ordre"]["quoi"] == "porter" for g in gens(c).values()))

    def test_seul_a_bord_on_se_traine(self):
        c = neuve(1)
        gens(c)["Lin"]["case"] = list(max(Q.Plan(c).sol))
        blesser(c, **{n: 12 for n in c.equipage})
        for _ in range(60):
            Q.avancer(c)
        self.assertEqual(gens(c)["Lin"]["case"], gens(c)["Lin"]["soin"]["case"])


class Guerir(unittest.TestCase):
    def reste(self, c, nom, jours, chaque=lambda c: None):
        for _ in range(jours):
            Q.activer(c)
            INF.placer(c, Q.Plan(c))
            chaque(c)
            hier = c.jour
            c.jour += 1
            INF.nuit(c, hier)
        return INF.jours(c, nom)

    def test_le_lit_et_le_soin_font_gagner_des_jours(self):
        seul = self.reste(neuve(0, Tomas=20), "Tomas", 5)
        lit = self.reste(neuve(1, Tomas=20), "Tomas", 5)

        def visite(c):
            for n in c.equipage:
                if c.equipage[n]["specialite"] == "medecine":
                    INF.soigner(c, n, "Tomas")
        soigne = self.reste(neuve(1, Tomas=20), "Tomas", 5, visite)
        self.assertLess(soigne, lit)
        self.assertLess(lit, seul)

    def test_une_petite_blessure_se_passe_d_infirmerie(self):
        self.assertEqual(self.reste(neuve(0, Tomas=2), "Tomas", 2), 0)

    def test_une_infection_oubliee_tue_et_soignee_recule(self):
        c = neuve(0, Tomas=20)
        INF.placer(c, Q.Plan(c))
        gens(c)["Tomas"]["soin"]["infection"] = 250
        for _ in range(4):
            hier = c.jour
            c.jour += 1
            INF.nuit(c, hier)
        self.assertNotIn("Tomas", c.equipage)
        c = neuve(1, Tomas=20)
        INF.placer(c, Q.Plan(c))
        gens(c)["Tomas"]["soin"].update(infection=250, jour=c.jour, qualite=700)
        c.jour += 1
        INF.nuit(c, c.jour - 1)
        self.assertLess(gens(c)["Tomas"]["soin"]["infection"], 250)

    def test_le_medecin_fait_sa_tournee_seul(self):
        c = neuve(1, Tomas=8)
        for _ in range(40):
            if gens(c)["Tomas"].get("soin", {}).get("jour"):
                break
            Q.avancer(c, 30)
        self.assertGreater(gens(c)["Tomas"]["soin"]["qualite"], 200)


class Voir(unittest.TestCase):
    """La page 2D dit ce que l'on voit d'un corps, et l'examen seulement quand il a eu lieu."""

    def _plaie(self, c, nom="Lin"):
        SA.traumatisme(c, nom, "bras_gauche", "tranchant", 700, "muscle", int(SA.corps(c, nom)["minute"]))

    def test_une_plaie_se_voit_sans_dire_plus(self):
        c = neuve(1)
        self.assertEqual(INF.signes(c, "Lin"), [])
        self._plaie(c)
        textes = " ; ".join(s["texte"] for s in INF.signes(c, "Lin"))
        self.assertIn("plaie au bras gauche", textes)
        self.assertNotIn("muscle", textes)
        self.assertEqual(INF.diagnostics(c, "Lin"), [])

    def test_l_examen_nomme_et_le_medecin_peut_se_taire(self):
        c = neuve(1)
        self._plaie(c)
        c.equipage["Awa"]["competence"] = 1000
        for minute in range(20):
            INF.examiner(c, "Awa", "Lin", int(SA.corps(c, "Lin")["minute"]) + minute)
        SA.consentir(c, "Lin", "commandement")
        self.assertEqual(INF.diagnostics(c, "Lin"), ["coupure au bras gauche"])
        SA.consentir(c, "Lin", "commandement", False)
        SA.regler_confidentialite(c, ethique_commandement=1000, ethique_equipage=1000)
        self.assertIsNone(INF.diagnostics(c, "Lin"))

    def test_regarder_ne_change_rien(self):
        c = neuve(1)
        self._plaie(c)
        INF.examiner(c, "Awa", "Lin")
        avant = json.dumps(c.exporter(), sort_keys=True)
        INF.signes(c, "Lin"), INF.diagnostics(c, "Lin")
        self.assertEqual(json.dumps(c.exporter(), sort_keys=True), avant)

    def test_la_page_ne_dit_rien_de_qui_est_hors_de_vue(self):
        j = Jeu(graine="sante")
        nom = next(iter(j.c.equipage))
        SA.traumatisme(j.c, nom, "bras_gauche", "tranchant", 700, "muscle", int(SA.corps(j.c, nom)["minute"]))
        fiche = lambda: next(g for g in j.etat()["gens"] if g["nom"] == nom)
        g = j.c.vie["quarts"]["gens"]
        g[nom]["case"] = list(g[j.c.capitaine["nom"]]["case"])
        self.assertIsNone(fiche()["vu"])
        self.assertTrue(fiche()["signes"])
        j.c.vaisseau.cameras = []
        vues = CAM.regard(j.c)[0]
        g[nom]["case"] = list(next(k for k in sorted(Q.Plan(j.c).piece) if k not in vues))
        self.assertTrue(fiche()["vu"])
        self.assertEqual(fiche()["signes"], [])

    def test_quand_tout_le_bord_est_mort_la_page_repond_encore(self):
        j = Jeu(graine="sante")
        j.agir({"type": "ligne", "ligne": "partir"})
        for nom in [*j.c.equipage, j.c.capitaine["nom"]]:
            SA.declarer_deces(j.c, nom, "essai")
        instant = j.etat()["instant"]
        etat = j.agir({"type": "temps", "n": 10})
        self.assertEqual(etat["gens"], [])
        self.assertFalse(etat["commandement_disponible"])
        self.assertIsNone(etat["refus"])
        self.assertEqual(etat["instant"], instant + 600)
        refus = j.agir({"type": "ligne", "ligne": "branlebas sonner"})
        self.assertIn("indisponible", refus["refus"])
        self.assertEqual(refus["instant"], etat["instant"])


class Flaner(unittest.TestCase):
    def test_les_gens_libres_se_promenent(self):
        c = neuve()
        faits, cases = set(), {}
        for _ in range(96):
            Q.avancer(c, 15)
            for n, g in gens(c).items():
                faits.add(g["fait"].split(" avec ")[0])
                cases.setdefault(n, set()).add(tuple(g["case"]))
        self.assertTrue({"bavarde", "se promène", "dort", "mange"} <= faits, faits)
        self.assertTrue(all(len(x) > 5 for x in cases.values()), {n: len(x) for n, x in cases.items()})

    def test_chacun_sa_couchette(self):
        c = neuve()
        plan = Q.Plan(c)
        places = INF.bannettes(plan)
        pris = [INF.bannette(c, plan, n) for n in gens(c)]
        self.assertTrue(all(pris.count(b) <= places.count(b) for b in pris if b))

    def test_la_suite_est_la_meme_apres_une_sauvegarde(self):
        c = neuve(1, Tomas=4, Lin=12)
        Q.avancer(c, 100)
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(Q.avancer(c, 200), Q.avancer(d, 200))
        self.assertEqual(c.exporter(), d.exporter())


if __name__ == "__main__":
    unittest.main()
