"""Les versions par composants : nombreuses, bornées par la physique, et montées sur un vrai vaisseau."""
import json
import unittest

from chantier import contenu as C
from chantier import interface as I
from chantier import machines as M
from chantier import modeles_moteurs as MM
from chantier import procedes as PCD
from chantier import versions as V
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit, Vaisseau
from technologies.catalogue import TECHNOS

from tests.aide import module_parole_a_fission

PAROLE = {"combustible": "helium3", "conversion": "directe", "aimants": "haute_temperature"}
RELAIS = {"plateau_impulsion"}    # ses versions sont ses charges, voir docs/moteurs.md


def bord(type_, n=1):
    c = Carriere(1)
    for i in range(n):
        c.vaisseau.placer((50 + 2 * i, 50), type_, "titane")
    c._actualiser()
    return c


def une_a_une(tuile, procede):
    """La version de base, puis chaque option seule, puis la dernière de chaque axe."""
    axes = V.axes(tuile, procede)
    yield {}
    for a, options in axes.items():
        for o in options:
            yield {a: o}
    yield {a: list(o)[-1] for a, o in axes.items()}

setUpModule = module_parole_a_fission   # un vaisseau de série : aucune version livrée


class Catalogue(unittest.TestCase):
    def test_des_dizaines_pour_chaque_moteur(self):
        for tuile in (set(MM.PROCEDES) | set(V.REACTEURS)) - RELAIS:
            self.assertGreaterEqual(V.nombre(tuile), 24, tuile)

    def test_chaque_option_existe_et_sert(self):
        for tuile, axes in V.AXES.items():
            for a, x in axes.items():
                options = list(x["options"].values())
                self.assertIsNone(options[0].techno, f"{tuile} {a} : la plus basse version doit être à la portée de tous")
                self.assertFalse(options[0].nombres or options[0].autres)
                self.assertLessEqual(set(x["pour"]), set(MM.PROCEDES.get(tuile, {})))
                for o in options[1:]:
                    self.assertTrue(o.techno is None or o.techno in TECHNOS, o.techno)
                    self.assertTrue(o.nombres or o.autres, f"{tuile} {a} {o.id} ne change rien")
                    for k, _ in o.autres:
                        self.assertTrue(C.TUILES[tuile].get(k), f"{tuile} {a} {o.id} : personne ne lit {k}")

    def test_chaque_nombre_est_lu_par_un_modele(self):
        for tuile, axes in V.AXES.items():
            for a, x in axes.items():
                connus = [set(V._nombres(p)) for id_, p in MM.PROCEDES[tuile].items() if not x["pour"] or id_ in x["pour"]] if tuile in MM.PROCEDES else [set(V.REACTEURS[tuile])]
                for o in x["options"].values():
                    for k, signe, _ in o.nombres:
                        self.assertTrue(all(k in s for s in connus) if signe == "=" else any(k in s for s in connus), f"{tuile} {a} {o.id} : {k}")

    def test_la_documentation_suit(self):
        with open("docs/moteurs.md", encoding="utf-8") as f:
            self.assertIn(PCD.tableau_versions(), f.read(), "python3 -m chantier.procedes l'imprime")

    def test_sans_choix_rien_ne_change(self):
        for tuile, tous in MM.PROCEDES.items():
            for id_, p in tous.items():
                m = max(MM.REFERENCE.get(tuile, 1), PCD.pieces_mini(p)) * PCD.masse(tuile)
                self.assertEqual(V.regimes(tuile, id_, None, m), tuple(p.regimes(m)))


class Physique(unittest.TestCase):
    def test_aucune_version_ne_cree_d_energie(self):
        for tuile in set(MM.PROCEDES) & set(V.AXES):
            for id_, p in MM.PROCEDES[tuile].items():
                m = 1.5 * max(MM.REFERENCE.get(tuile, 1), PCD.pieces_mini(p)) * PCD.masse(tuile)
                for choix in une_a_une(tuile, id_):
                    rs = V.regimes(tuile, id_, choix, m)
                    self.assertTrue(rs, f"{tuile} {id_} {choix}")
                    for r in rs:
                        self.assertLessEqual(r.ejection, MM.LUMIERE)
                        if r.puissance and r.source != "dehors":
                            self.assertLessEqual(r.jet, r.puissance * 1.001, f"{tuile} {id_} {choix} : {r}")

    def test_coeur_solide_ne_fond_pas(self):
        for choix in ({"gaine": "hafnium"}, {"gaine": "zirconium"}):
            for id_ in ("solide", "cermet", "carbure", "particules"):
                self.assertLessEqual(V.monter("moteur_nucleaire", id_, choix).valeurs["T"], V.FONTE_DU_COEUR)

    def test_reacteurs(self):
        for tuile, x in V.REACTEURS.items():
            for choix in une_a_une(tuile, None):
                options = [V.axes(tuile)[a][o] for a, o in V.completer(tuile, None, choix).items()]
                courant, chaleur = V.generateur(1, **V._modifier(x, options))
                self.assertGreater(courant, 0)
                self.assertLess(courant / (courant + chaleur), 0.9, choix)
        # La fiche et le modèle disent la même chose : 100 d'énergie, à 0,05 MW l'unité, pour 15 tonnes.
        courant, _ = V.generateur(PCD.masse("reacteur"), **V.REACTEURS["reacteur"])
        self.assertAlmostEqual(courant / 0.05, C.TUILES["reacteur"]["energie"], delta=2)
        courant, _ = V.generateur(PCD.masse("reacteur_fission"), **V.REACTEURS["reacteur_fission"])
        self.assertAlmostEqual(courant / 0.05, C.TUILES["reacteur_fission"]["energie"], delta=2)

    def test_generateur_de_la_parole(self):
        """Entre 0,3 et 1,5 kW par kilo : la plage publiée pour un moteur à fusion directe (docs/moteurs.md)."""
        courant, chaleur, _ = V.reacteur("reacteur", PAROLE)
        kw_par_kg = 100 * courant * 0.05 / PCD.masse("reacteur")
        self.assertTrue(0.3 < kw_par_kg < 1.5, kw_par_kg)
        self.assertAlmostEqual(100 * courant, 367, delta=1)
        self.assertAlmostEqual(60 * chaleur, 20.8, delta=0.2)

    def test_un_ergol_leger_va_plus_vite_et_pousse_moins(self):
        xenon, krypton = (V.regimes("moteur_ionique", "grilles", {"gaz": g}, 7.0)[0] for g in ("xenon", "krypton"))
        self.assertGreater(krypton.ejection, xenon.ejection)
        self.assertLess(krypton.poussee, xenon.poussee)
        self.assertLess(krypton.jet, xenon.jet)


class ABord(unittest.TestCase):
    def test_le_generateur_nourrit_les_moteurs(self):
        c = bord("reacteur")
        avant = M.energie(c.vaisseau, {"moteur_ionique"})[1]
        c.vaisseau.versions["reacteur"] = dict(PAROLE)
        c._actualiser()
        self.assertAlmostEqual(M.energie(c.vaisseau, {"moteur_ionique"})[1] - avant, 267, delta=1)

    def test_plus_de_courant_se_prend_au_reseau(self):
        c = bord("moteur_magnetoplasma")
        avant = M.energie(c.vaisseau, {"moteur_magnetoplasma"})[0]
        c.vaisseau.versions["moteur_magnetoplasma"] = {"alimentation": "tampon"}
        c._actualiser()
        self.assertAlmostEqual(M.energie(c.vaisseau, {"moteur_magnetoplasma"})[0] / avant, 1.15, places=2)

    def test_changer_un_composant(self):
        c = bord("moteur_magnetoplasma")
        with self.assertRaises(Interdit):
            PCD.changer_version(c, "moteur_magnetoplasma", "aimants", "ambiantes")     # technologie absente
        with self.assertRaises(Interdit):
            PCD.changer_version(c, "moteur_magnetoplasma", "gouvernail", "bois")
        jour, kn = c.jour, PCD.regimes(c.vaisseau, "moteur_magnetoplasma")[0].poussee
        c, texte, _ = I.executer(c, "version moteur_magnetoplasma récupération gaz")
        self.assertEqual(c.vaisseau.versions["moteur_magnetoplasma"], {"recuperation": "gaz"}, texte)
        self.assertEqual(c.jour, jour + PCD.JOURS)
        self.assertGreater(PCD.regimes(c.vaisseau, "moteur_magnetoplasma")[0].poussee, kn)
        with self.assertRaises(Interdit):
            PCD.changer_version(c, "moteur_magnetoplasma", "recuperation", "gaz")

    def test_une_version_livree_n_exige_pas_la_technologie(self):
        c = bord("reacteur")
        c.vaisseau.versions["reacteur"] = dict(PAROLE)
        c._actualiser()
        self.assertEqual({k: PCD.choix(c.vaisseau, "reacteur")[k] for k in PAROLE}, PAROLE)
        self.assertNotIn("fusion_d_he3", c.bord.installees)

    def test_sauvegarde(self):
        v = Vaisseau.depart()
        v.versions["reacteur"] = dict(PAROLE)
        copie = v.copie()
        copie.versions["reacteur"]["aimants"] = "niobium"
        self.assertEqual(v.versions["reacteur"], PAROLE)
        self.assertEqual(Vaisseau.importer(json.loads(json.dumps(v.exporter()))).versions, {"reacteur": PAROLE})
        ancien = v.exporter()
        del ancien["versions"]
        self.assertEqual(Vaisseau.importer(ancien).versions, {})

    def test_ecrans(self):
        c = bord("moteur_magnetoplasma")
        for commande in ("versions", *(f"versions {t}" for t in V.AXES)):
            self.assertIn("versions", I.executer(c, commande)[1])


if __name__ == "__main__":
    unittest.main()
