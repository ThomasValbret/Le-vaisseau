"""La famille Orion : ce que donnent la charge, la part récupérée et le nombre de charges, et où l'on n'a pas le droit de s'en servir."""
import unittest
from collections import Counter
from math import log

from chantier import interface as I
from chantier import modeles_moteurs as MM
from chantier import procedes as PCD
from chantier import propulsions as PR
from chantier import versions as V
from chantier.carriere import Carriere
from societe import sillages as SI

PLATEAU = "plateau_impulsion"


def jet(tonnes=94.0, id_="plaque", **choix):
    return V.regimes(PLATEAU, id_, choix, tonnes)


def orion(charges=0, **choix):
    c = Carriere(1)
    for i in range(4):
        c.vaisseau.placer((50 + 2 * i, 50), PLATEAU, "titane")
    for i in range(charges):
        c.vaisseau.placer((50 + i, 52), "soute_charges", "titane")
    c.vaisseau.versions[PLATEAU] = choix
    c._actualiser()
    return c


def titre(c, regime="nucleaire"):
    c.societe["armes"]["detenteurs"].setdefault(regime, {})["Parole"] = {"voie": "autorisation", "aupres": None, "depuis": 0, "secret": False}


class Physique(unittest.TestCase):
    def test_les_etudes(self):
        for id_, tonnes, kn, kms in (("plaque", 91, 3500, 18.1), ("champ", 199.6, 642, 93), ("meduse", 92, 2000, 500)):
            r = jet(tonnes, id_)[0]
            self.assertLess(abs(r.poussee / kn - 1), 0.02, id_)
            self.assertLess(abs(r.ejection / kms - 1), 0.02, id_)

    def test_jamais_plus_que_la_part_recuperee(self):
        """L'énergie du jet, comptée comme la relativité la compte, ne dépasse jamais 90 % de l'explosion."""
        for charge in V.axes(PLATEAU)["charge"]:
            for recup in V.axes(PLATEAU)["recuperation"]:
                for r in jet(charge=charge, recuperation=recup):
                    c, p = MM.LUMIERE * 1000, r.impulsions["kg"] * r.ejection * 1000
                    energie = r.impulsions["kt"] * 4.184e12
                    reste = r.impulsions["kg"] * c - energie / c
                    cinetique = p * p / ((p * p + reste * reste) ** 0.5 + reste) * c      # sans soustraire deux nombres presque égaux
                    self.assertLessEqual(cinetique, 0.9001 * energie, f"{charge} {recup} {r}")

    def test_la_poudre_ne_bat_pas_un_moteur_chimique(self):
        self.assertLess(jet(charge="chimique", recuperation="bulle")[0].ejection, 3.5)
        self.assertGreater(jet(charge="metallique", recuperation="bulle")[0].ejection, jet()[0].ejection)

    def test_chaque_charge_va_plus_vite_que_la_precedente(self):
        ordre = ("chimique", "metallique", "origine", "fission_legere", "thermonucleaire", "microfusion", "antiprotons", "annihilation")
        vitesses = [jet(charge=k, recuperation="bulle")[0].ejection for k in ordre]
        self.assertEqual(vitesses, sorted(vitesses))
        self.assertTrue(500 < vitesses[3] < 700)
        self.assertTrue(0.35 < vitesses[-1] / MM.LUMIERE < 0.5)

    def test_plus_de_charges_vont_plus_loin(self):
        ecart = lambda c: PR.caracteristiques(c, "explosions")["ejection"] * log(1 + c.vaisseau.carburants()[PLATEAU] / c.vaisseau.masse())
        sans, avec = (ecart(orion(n, charge="fission_legere", recuperation="miroir")) for n in (0, 10))
        self.assertGreater(avec, 2 * sans)

    def test_une_charge_lestee_pousse_plus_fort(self):
        a, b = jet(charge="annihilation", recuperation="bulle")[:2]
        self.assertGreater(b.poussee, 2 * a.poussee)
        self.assertLess(b.ejection, a.ejection / 2)


class Droit(unittest.TestCase):
    def test_les_charges_chimiques_ne_demandent_rien(self):
        c = orion(charge="chimique")
        self.assertIsNone(PR.titre_exige(c, PR.PROPULSIONS["explosions"]))
        self.assertIn("explosions", PR.appoints(c))
        self.assertEqual(PR.infraction(c, {"de": "Terre", "vers": "Mars"}, "explosions"), [])
        self.assertNotIn("explosions", PR.appoints(orion()))

    def test_l_antimatiere_a_son_propre_titre(self):
        c = orion(charge="annihilation")
        titre(c)
        self.assertNotIn("explosions", PR.appoints(c))
        titre(c, "antimatiere")
        self.assertIn("explosions", PR.appoints(c))

    def test_la_graine_decide(self):
        vus = Counter()
        for graine in range(200):
            x = SI.etat({"graine": graine, "pouvoir": {}, "orgs": {}})
            vus["tout"] += len(x["interdit"]) == 4
            vus["derogation"] += x["derogation"] is not None
            vus[x["interdit"].get("Terre", {}).get("depuis")] += 1
            if x["derogation"] is not None:
                self.assertIn("Mars", x["interdit"])
            if SI.ENTRE in x["interdit"]:
                self.assertGreaterEqual(len(x["interdit"]), 3)
        self.assertTrue(110 < vus["tout"] < 190, vus)
        self.assertTrue(20 < vus["derogation"] < 110, vus)
        self.assertGreater(len(vus), 20)
        self.assertEqual(*(SI.etat({"graine": 7, "pouvoir": {}, "orgs": {}}) for _ in range(2)))

    def test_zones_et_derogation(self):
        s = {"sillages": {"interdit": {z: {"depuis": 2100, "cause": None} for z in (*SI.MONDES, SI.ENTRE)}, "derogation": 2130}}
        self.assertEqual(SI.proscrites(s, ("Terre", "Mars")), ["Terre", "Mars", SI.ENTRE])
        self.assertEqual(SI.proscrites(s, ("Vénus", "Ceinture")), [])
        self.assertEqual(SI.proscrites(s, ("Mars", "Ceinture"), armee_martienne=True), [])
        self.assertEqual(SI.proscrites(s, ("Terre", "Mars"), armee_martienne=True), ["Terre", SI.ENTRE])

    def test_une_route_par_etapes(self):
        c = Carriere(1)
        s = c.societe
        place = lambda l, jour: tuple(x * SI.UA for x in SI.O.position(s, l, SI.O.mois_du_jour(s, jour)))
        large = (3 * SI.UA, 0.0, 0.0)
        self.assertEqual(SI.zones_du_trajet(s, [(1, place("Lune", 1)), (50, large)]), ["Lune"])
        self.assertEqual(SI.zones_du_trajet(s, [(1, place("Terre", 1)), (50, large), (300, place("Mars", 300))]), ["Terre", "Mars", SI.ENTRE])
        self.assertEqual(SI.zones_du_trajet(s, [(1, place("Vénus", 1)), (50, large)]), [])

    def test_on_peut_passer_outre_et_on_le_paie_une_fois(self):
        c = orion()
        c.societe["sillages"] = {"interdit": {z: {"depuis": 2100, "cause": None} for z in (*SI.MONDES, SI.ENTRE)}, "derogation": None}
        c.mission = {"contenu": {"de": "Terre", "vers": "Lune"}}
        avant = dict(c.relations)
        for _ in range(2):
            PR._enfreindre(c, {"moteur": "explosions"})
        self.assertEqual({f: avant[f] - c.relations[f] for f in avant if avant[f] != c.relations[f]}, {"ONU": PR.PROSCRIT, "Lune": PR.PROSCRIT})
        self.assertIn("proscrit", c.journal[-1][1])

    def test_ecran_et_mois(self):
        c = Carriere(1)
        self.assertIn("Entre ces mondes", I.executer(c, "sillages")[1])
        for _ in range(24):
            SI.avancer(c.societe, c.monde)


if __name__ == "__main__":
    unittest.main()
