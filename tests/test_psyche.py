import copy
import json
import unittest
from unittest.mock import patch

from chantier import equite as EQ
from chantier import personnes as PE
from chantier import psyche as PSY
from chantier import quarts as Q
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from tests.aide import officiers
from vaisseau import passerelle


def bord(graine="esprit", route=True):
    c = Carriere(graine)
    Q.activer(c)
    officiers(c)
    if route:
        c.partir()
    return c


def sain(c):
    """Personne n'est malade, et rien ne se déclare tout seul."""
    for f in c.equipage.values():
        f["sante"] = []
        f["esprit"] = {"equilibre": 80.0, "mal": {}, "chocs": 0, "attente": [], "effets": {}}
    return c


def vivre(c, jours):
    for _ in range(jours):
        c.jour += 1
        if c.mission:
            c.mission["jours"] += 1
        PSY.journee(c)


def malade(c, nom, mal, phase, graine=None):
    e = PSY._esprit(c, nom)
    e["mal"][mal] = {"debut": c.jour, "rang": 0, "phase": phase, "fin": c.jour + 60, "vues": []}
    return e


class Equilibre(unittest.TestCase):
    def setUp(self):
        self.sans_age = patch.object(PSY, "_densite", return_value=0.0)
        self.sans_age.start()
        self.addCleanup(self.sans_age.stop)

    def moyenne(self, loin, jours=200, prepare=lambda c: None):
        c = sain(bord())
        prepare(c)
        with patch.object(PSY, "eloignement", return_value=loin):
            vivre(c, jours)
        return sum(PSY.equilibre(c, n) for n in c.equipage) / len(c.equipage)

    def test_l_eloignement_use(self):
        self.assertGreater(self.moyenne(0), self.moyenne(1) + 8)

    def test_les_messages_des_proches_soutiennent(self):
        self.assertGreater(self.moyenne(0, prepare=lambda c: PSY.regler_courrier(c, "jour")), self.moyenne(0, prepare=lambda c: PSY.regler_courrier(c, "aucun")) + 2)

    def test_l_equipement_repare(self):
        with patch.object(PSY, "_lieux", return_value=0.37):
            avec = self.moyenne(1)
        with patch.object(PSY, "_lieux", return_value=0.0):
            self.assertGreater(avec, self.moyenne(1) + 8)

    def test_de_mauvais_officiers_usent(self):
        c = sain(bord())
        nom = next(iter(c.equipage))
        self.assertGreater(PSY.usure(c, nom, {"chefs": 100}, 0), PSY.usure(c, nom, {}, 0))

    def test_les_quarts_trop_longs_usent(self):
        c = sain(bord())
        nom = next(iter(c.equipage))
        with patch.object(PSY.SE, "heures", return_value=8):
            court = PSY.usure(c, nom, {}, 0)
        with patch.object(PSY.SE, "heures", return_value=16):
            self.assertGreater(PSY.usure(c, nom, {}, 0), court)

    def test_chacun_s_use_a_son_rythme(self):
        c = sain(bord())
        with patch.object(PSY, "eloignement", return_value=1):
            vivre(c, 120)
        self.assertGreater(len({round(PSY.equilibre(c, n)) for n in c.equipage}), 3)

    def test_ce_n_est_pas_le_moral(self):
        c = sain(bord())
        for f in c.equipage.values():
            f["confiance"] = 1000
        with patch.object(PSY, "eloignement", return_value=1):
            vivre(c, 150)
        self.assertTrue(any(PSY.equilibre(c, n) < 60 < PSY.moral(c, n) for n in c.equipage))

    def test_a_quai_on_se_remet(self):
        c = sain(bord(route=False))
        nom = next(iter(c.equipage))
        PSY._esprit(c, nom)["equilibre"] = 10.0
        vivre(c, 40)
        self.assertGreater(PSY.equilibre(c, nom), 45)

    def test_au_bout_l_isolement_rend_fou_et_cela_passe(self):
        c = sain(bord())
        nom = next(iter(c.equipage))
        vu = False
        with patch.object(PSY, "eloignement", return_value=1):
            for _ in range(400):
                PSY._esprit(c, nom)["equilibre"] = min(3.0, PSY.equilibre(c, nom))
                vivre(c, 1)
                vu = vu or "bouffee" in PSY._esprit(c, nom)["mal"]
        self.assertTrue(vu)
        PSY._esprit(c, nom)["equilibre"] = 80.0
        c.mission = None
        vivre(c, 30)
        self.assertNotIn("bouffee", PSY._esprit(c, nom)["mal"])


class Chocs(unittest.TestCase):
    def touches(self, equilibre, confiance):
        total = 0
        for graine in range(40):
            c = sain(bord(str(graine), route=False))
            for f in c.equipage.values():
                f["confiance"], f["esprit"]["equilibre"] = confiance, equilibre
            PSY.choc(c, list(c.equipage), 10, "combat")
            total += sum(bool(f["esprit"]["attente"]) for f in c.equipage.values())
        return total

    def test_l_equilibre_et_le_moral_decident(self):
        solides, uses = self.touches(90.0, 900), self.touches(10.0, 100)
        self.assertGreater(uses, 2 * solides)
        self.assertLess(uses, 40 * 9 // 2)          # même au plus bas, la plupart s'en remettent

    def test_le_traumatisme_vient_plus_tard(self):
        c = sain(bord(route=False))
        nom = next(iter(c.equipage))
        with patch.object(PSY, "_t", return_value=0):
            PSY.choc(c, [nom], 10, "combat")
        self.assertEqual(PSY._esprit(c, nom)["mal"], {})
        vivre(c, 31)
        self.assertIn("traumatisme", PSY._esprit(c, nom)["mal"])

    def test_une_mort_pese_sur_tous(self):
        c = sain(bord(route=False))
        noms = list(c.equipage)
        c.mourir(noms[0], "d'une chute")
        self.assertTrue(all(PSY.equilibre(c, n) < 80 for n in noms[1:]))


class Troubles(unittest.TestCase):
    def test_les_ages_suivent_l_etude(self):
        for k, x in PSY.TROUBLES.items():
            if "age" in x:
                with self.subTest(mal=k):
                    self.assertAlmostEqual(PSY._deja(x["age"], x["age"][1]), 0.5, delta=0.05)
                    self.assertAlmostEqual(PSY._deja(x["age"], 100), 1, delta=0.05)

    def test_personne_n_a_forcement_tous_les_signes(self):
        c = sain(bord(route=False))
        profils = {tuple(PSY.signes(c, f"Matelot {i}", "traumatisme", "reviviscences")) for i in range(60)}
        self.assertGreater(len(profils), 15)

    def test_rien_n_est_contagieux(self):
        c = sain(bord())
        malade(c, "Maud", "schizophrenie", "crise")
        with patch.object(PSY, "_densite", return_value=0.0):
            vivre(c, 40)
        self.assertEqual({n for n in c.equipage if PSY._esprit(c, n)["mal"]}, {"Maud"})

    def test_l_exaltation_travaille_plus_puis_derape(self):
        c = sain(bord())
        avant = PE.ardeur(PE.de(c, "Maud"))
        malade(c, "Maud", "bipolarite", "exaltation")
        vivre(c, 1)
        self.assertGreater(PE.ardeur(PE.de(c, "Maud")), avant)
        self.assertGreater(PSY._esprit(c, "Maud")["effets"]["ecart"], 0)

    def test_le_creux_bipolaire_passe_pour_une_depression(self):
        for graine in range(30):
            c = sain(bord(str(graine)))
            malade(c, "Maud", "bipolarite", "creux")
            if PSY.signes(c, "Maud", "bipolarite", "creux"):
                self.assertIn(PSY.examiner(c, "Maud")["mal"], PSY.CONFOND["bipolarite"])

    def test_mal_soigne_le_creux_bascule(self):
        c = sain(bord())
        e = malade(c, "Maud", "bipolarite", "creux")
        e.update(suivi=True, avis={"mal": "depression", "par": "Awa", "jour": c.jour})
        PSY._suite(c, "Maud", "bipolarite", e["mal"]["bipolarite"], e, PE.de(c, "Maud"))
        self.assertEqual(e["mal"]["bipolarite"]["phase"], "exaltation")

    def test_les_deux_sens_de_l_appetit(self):
        c = sain(bord())
        sens = set()
        for n in c.equipage:
            malade(c, n, "alimentaire", "crises")
            sens |= {EQ.appetit(c, n, j, "soir") for j in range(30)}
        self.assertEqual(sens, {-1, 0, 1})


class Leviers(unittest.TestCase):
    def test_suivre_demande_un_soignant(self):
        c = sain(bord())
        for n in [n for n, f in c.equipage.items() if f["specialite"] == "medecine"]:
            c.equipage[n]["repos"] = c.jour + 10
        with self.assertRaises(Interdit):
            PSY.suivre(c, "Maud")

    def test_les_places_sont_comptees(self):
        c = sain(bord())
        noms = [n for n, f in c.equipage.items() if f["specialite"] != "medecine"]
        places = PSY.SUIVIS * sum(f["specialite"] == "medecine" for f in c.equipage.values())
        for n in noms[:places]:
            PSY.suivre(c, n)
        with self.assertRaises(Interdit):
            PSY.suivre(c, noms[places])

    def test_mi_service_soulage_et_coute(self):
        c = sain(bord())
        avant = PE.ardeur(PE.de(c, "Maud"))
        passerelle.agir(c, {"faire": "menager", "nom": "Maud"})
        vivre(c, 1)
        self.assertLess(PE.ardeur(PE.de(c, "Maud")), avant - 0.3)

    def test_reglage_inconnu(self):
        with self.assertRaises(Interdit):
            passerelle.agir(sain(bord()), {"faire": "courrier", "combien": "toujours"})

    def test_la_page_ne_dit_ni_le_nom_du_mal_ni_un_chiffre(self):
        c = sain(bord())
        malade(c, "Maud", "schizophrenie", "crise")
        vivre(c, 40)
        vu = json.dumps(passerelle.personne(c, "Maud")["esprit"], ensure_ascii=False)
        self.assertNotIn("equilibre", vu)
        self.assertNotIn("schizophr", vu)

    def test_regarder_ne_change_rien(self):
        c = bord()
        avant = copy.deepcopy(c.equipage)
        for n in c.equipage:
            PSY.etat(c, n)
        self.assertEqual(avant, c.equipage)


if __name__ == "__main__":
    unittest.main()
