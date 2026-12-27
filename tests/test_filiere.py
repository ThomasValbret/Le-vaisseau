"""La filière de propulsion, l'allègement du vaisseau et les vivres serrés."""
import json
import unittest

from chantier import objets_bord as OB
from chantier import parois as PA
from chantier import quarts as Q
from chantier import vivres as VI
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from technologies import filiere as F
from technologies.bord import UTILISEE
from technologies.catalogue import DONNEES, TECHNOS

LEVIERS_QUI_COUTENT = ("entretien", "couts_pieces", "heures", "chaleur", "fatigue")


def a_quai():
    c = Carriere("trace")
    Q.activer(c)
    return c


def poser(c, **effets):
    """Comme si les technologies installées donnaient ces effets."""
    c.vaisseau.effets = {**c.vaisseau.effets, **{k.replace("__", "."): n for k, n in effets.items()}}


class Filiere(unittest.TestCase):
    def test_chaque_moteur_descend_d_un_moteur_deja_su(self):
        for m in F.MODES.values():
            for groupe in m.parents:
                for p in groupe:
                    with self.subTest(mode=m.id, parent=p):
                        self.assertIn(p, F.MODES)
                        self.assertIn(p, F.amont(m.id))

    def test_les_modes_theoriques_remontent_a_ce_qui_a_vraiment_tourne(self):
        for m in F.MODES.values():
            with self.subTest(mode=m.id):
                if m.etat in ("vole", "essaye"):
                    continue
                self.assertTrue(m.parents)
                self.assertTrue(any(F.MODES[a].etat in ("vole", "essaye") for a in F.ancetres(m.id)))

    def test_aucun_jet_ne_depasse_la_lumiere(self):
        for m in F.MODES.values():
            if m.jet:
                self.assertLess(0, m.jet[0])
                self.assertLessEqual(m.jet[0], m.jet[1])
                self.assertLessEqual(m.jet[1], F.LUMIERE + 1)

    def test_un_chiffre_a_toujours_sa_source_dans_la_documentation(self):
        doc = (DONNEES.parents[1] / "docs" / "filiere-propulsion.md").read_text(encoding="utf-8")
        for m in F.MODES.values():
            with self.subTest(mode=m.id):
                if m.jet:
                    self.assertNotEqual(m.source, "-")
                if m.source != "-":
                    self.assertIn(f"`{m.source}`", doc)

    def test_l_arbre_compte_des_centaines_de_technologies_liees(self):
        liees = [t for t in F.liees() if not TECHNOS[t].generique]
        self.assertGreater(len(liees), 250)
        self.assertGreater(len({TECHNOS[t].domaine for t in liees}), 12)

    def test_alleger_a_toujours_un_prix(self):
        for t in F.allegent():
            if TECHNOS[t].generique or not TECHNOS[t].palier or t in GRATUITES or all(k.startswith("vivres.") for k in TECHNOS[t].vaisseau):
                continue                # des vivres serrés se paient à table : voir VivresSerres
            v = TECHNOS[t].vaisseau
            prix = [k for k, n in v.items() if k in LEVIERS_QUI_COUTENT and n > 0 or k.endswith(".chaleur") and n > 0
                    or not k.endswith((".masse", ".densite")) and k not in ("masse", *LEVIERS_QUI_COUTENT) and n < 0]
            with self.subTest(techno=t):
                self.assertTrue(prix, v)

    def test_l_ecran_nomme_l_origine_de_chaque_moteur(self):
        c = a_quai()
        texte = executer(c, "filiere")[1]
        self.assertIn("Fusée photonique : vient de", texte)
        self.assertIn("a déjà volé", texte)


# Déjà dans l'arbre avant la filière : on ne les paie qu'en les découvrant et en les installant.
GRATUITES = {"titane", "films_minces", "aimants_terres_rares", "coque_alveolee", "reservoirs_tresses", "plantes_basse_pression", "biosphere_portable", "fusion_p_bore"}


class Alleger(unittest.TestCase):
    def test_une_piece_allegee_accelere_tout_le_vaisseau(self):
        """Aucun bonus de poussée : même force, moins de tonnes."""
        c = a_quai()
        avant = PA.masse_seche_carriere_t(c)
        poids = sum(c.vaisseau.masse_tuile(t) for _, t in c.vaisseau.tuiles() if t["type"] == "coque")
        poser(c, coque__masse=-20)
        gagne = avant - PA.masse_seche_carriere_t(c)
        self.assertAlmostEqual(gagne, 0.2 * poids, delta=0.01 * poids)

    def test_le_voyage_raccourcit_quand_la_coque_maigrit(self):
        def jours(effet):
            c = a_quai()
            if effet:
                poser(c, coque__masse=effet)
            p = c.plan(c.mission_suivante())
            return p["jours"], sum(p["tonnes"].values())   # la durée est arrondie au jour, le gaz non
        self.assertLess(jours(-40), jours(0))

    def test_les_vivres_pesent_dans_la_charge(self):
        c = a_quai()
        avant = c.charge()
        OB.consommer(c, "rations", 150)
        self.assertLess(c.charge(), avant)


class VivresSerres(unittest.TestCase):
    def setUp(self):
        self.c = a_quai()
        for t in ("lyophilisation", "barres_completes", "pate_nutritive"):
            self.c.bord.etats.setdefault(t, UTILISEE)

    def test_la_place_baisse_plus_vite_que_le_poids(self):
        for nom, x in list(VI.TYPES.items())[1:]:
            with self.subTest(nom=nom):
                self.assertLess(x[3], x[2])
                self.assertLess(x[2], 1)

    def test_plus_c_est_serre_plus_on_s_en_lasse(self):
        degouts = [x[4] for x in VI.TYPES.values()]
        self.assertEqual(degouts, sorted(degouts))

    def test_la_soute_en_porte_davantage(self):
        avant = self.c.vaisseau.somme("rations")
        VI.choisir_type(self.c, "barres")
        self.assertGreater(self.c.vaisseau.somme("rations"), 1.8 * avant)

    def test_un_chargement_de_barres_pese_moins(self):
        avant, n = OB.poids(self.c), VI.reel(self.c)
        VI.choisir_type(self.c, "barres")
        self.assertEqual(VI.reel(self.c), n)
        self.assertLess(OB.poids(self.c), avant)

    def test_revenir_a_l_ordinaire_ne_laisse_pas_deborder(self):
        VI.choisir_type(self.c, "pate")
        max(OB.etat(self.c)["piles"], key=lambda p: p["objet"] == "rations")["nombre"] += 1500
        VI.choisir_type(self.c, "ordinaire")
        self.assertLessEqual(VI.reel(self.c), self.c.vaisseau.somme("rations"))

    def test_on_ne_change_pas_en_route_ni_sans_vendeur(self):
        with self.assertRaises(Interdit):
            VI.choisir_type(a_quai(), "pate")
        self.c.partir()
        with self.assertRaises(Interdit):
            VI.choisir_type(self.c, "barres")

    def test_a_la_longue_on_perd_confiance_et_l_on_saute_des_repas(self):
        c = self.c
        VI.choisir_type(c, "pate")
        c.partir()
        c.mission["jours"] = 0
        self.assertEqual(VI.lassitude(c), 0)
        c.mission["jours"] = 60
        self.assertGreater(VI.lassitude(c), 0.15)
        sautes = sum(VI.saute(c, n, j, "midi") for n in c.equipage for j in range(50))
        self.assertTrue(0.15 < sautes / (50 * len(c.equipage)) < 0.35)

    def test_l_ordinaire_ne_change_rien(self):
        c = a_quai()
        c.partir()
        self.assertEqual((VI.effets(c), VI.lassitude(c)), ({}, 0))

    def test_le_choix_se_garde(self):
        VI.choisir_type(self.c, "barres")
        self.assertEqual(json.loads(json.dumps(self.c.vie["vivres"]))["type"], "barres")
        self.assertIn("barres complètes", executer(self.c, "vivres")[1])


if __name__ == "__main__":
    unittest.main()
