import unittest

from chantier.carriere import Carriere
from vaisseau.approche import ARGUMENTS, CARACTERES, COTES, Approche, Pourparlers, approcher, parlementer, parole
from vaisseau.assaut import mener
from vaisseau.moteur import OrdreInvalide
from vaisseau.sauvegarde import equiper

D = Carriere("t").exporter()


def approche(force=0, graine="t", **options):
    return Approche(D, force, graine, **options)


class Parler(unittest.TestCase):
    def test_une_seule_regle_pour_toutes_les_voix(self):
        q = {"competence": 700, "specialite": "navigation", "grade": "officier"}
        self.assertEqual(parole(q), parole(dict(q)))
        self.assertLess(parole(q), parole({**q, "specialite": "transmissions"}))
        self.assertLess(parole({**q, "specialite": "transmissions"}), parole({**q, "specialite": "negociation"}))

    def test_on_choisit_sa_voix_avant_de_parler(self):
        p = Pourparlers(D)
        self.assertEqual(p.porte_parole, "Tomas")  # le meilleur, faute de négociateur
        p.designer("capitaine")
        self.assertEqual(p.porte_parole, D["capitaine"]["nom"])
        p.dire("promettre")
        with self.assertRaises(OrdreInvalide):
            p.designer("Tomas")
        self.assertEqual(Pourparlers({**D, "postes": {"negociateur": "Jun"}}).porte_parole, "Jun")

    def test_le_bon_argument_vaut_mieux(self):
        def bilan(cle):
            fins = []
            for i in range(60):
                p = Pourparlers(D, 0, str(i))
                while not p.fin:
                    p.dire(CARACTERES[p.caractere][cle] if not p.tours else next(a for a in ARGUMENTS if a not in p.dits))
                fins.append(p.fin)
            return fins.count("rendue"), fins.count("rompus")
        juste, faux = bilan("touche"), bilan("heurte")
        self.assertGreaterEqual(juste[0], faux[0])
        repete = Pourparlers(D, 3)
        for _ in range(3):
            repete.dire(CARACTERES[repete.caractere]["heurte"])
        self.assertEqual(repete.fin, "rompus")

    def test_se_taire_rompt(self):
        def muet(_):
            raise EOFError
        self.assertEqual(parlementer(Pourparlers(D), muet, lambda _: None).fin, "rompus")
        self.assertEqual(approcher(approche(), muet, lambda _: None).fin, "renonce")


class Approcher(unittest.TestCase):
    def avancer(self, a):
        while not a.fin:
            a.avancer() if a.palier > 1 else a.amarrer()
        return a

    def test_l_angle_mort_evite_tout(self):
        for i in range(20):
            a = approche(1, str(i))
            a.tourner(next(c for c in COTES if c not in a.batteries))
            self.assertEqual((self.avancer(a).fin, a.impacts), ("amarre", 0))

    def test_encaisser_coute_des_impacts(self):
        self.assertGreater(sum(self.avancer(approche(0, str(i))).impacts for i in range(20)), 20)
        self.assertLess(sum(self.avancer(approche(0, str(i), tourelles=4)).impacts for i in range(20)), sum(self.avancer(approche(0, str(i))).impacts for i in range(20)))

    def test_detruire_demande_des_missiles(self):
        a = approche(0, missiles=40)
        while a.cote in a.actives() and not a.fin:
            a.tirer()
        self.assertFalse(a.actives())
        self.assertLess(a.missiles, 40)
        with self.assertRaises(OrdreInvalide):
            a.tirer()
        with self.assertRaises(OrdreInvalide):
            approche(0, missiles=3).tirer()

    def test_aveugler_demande_un_hacker(self):
        with self.assertRaises(OrdreInvalide):
            approche().brouiller()
        muettes = 0
        for i in range(20):
            a = approche(0, str(i), cyber="equipe_rouge")
            a.brouiller()
            muettes += a.cote in a.muettes
            a.avancer()
            self.assertFalse(a.muettes and a.impacts)
        self.assertGreater(muettes, 8)

    def test_tourner_autour_renforce_la_garnison(self):
        a = approche(0)
        for _ in range(4):
            a.tourner(COTES[(COTES.index(a.cote) + 2) % 4])
        self.assertEqual(a.alerte, 2)

    def test_erreurs(self):
        a = approche()
        for essai in (a.amarrer, lambda: a.tourner("haut"), lambda: a.tourner(a.cote)):
            with self.assertRaises(OrdreInvalide):
                essai()

    def test_un_assaut_entier_au_clavier(self):
        for otages in (False, True):
            saisies = iter(["aide", "voix cap", "voix capitaine", "chanter", "menacer", "rompre", *["avancer"] * 3 * (not otages), *["amarrer"] * (not otages), *["fin 9"] * 20])
            ecrans = []
            fin, civils, impacts, a = mener(D, equiper(D)[1], 0, "z", otages, None, lambda _: next(saisies), ecrans.append)
            self.assertIn(fin, ("prise", "rendue", "repoussee"))
            self.assertEqual("APPROCHE" in "\n".join(ecrans), not otages)
            self.assertIn("ASSAUT", "\n".join(ecrans))


if __name__ == "__main__":
    unittest.main()
