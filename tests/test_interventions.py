"""Changer une pièce du bord : bidouillage, copie douteuse, remplacement, et le génie que l'on ne se connaissait pas."""
import json
import unittest
from unittest import mock

from chantier import bord3d as B3
from chantier import contenu as C
from chantier import interface as I
from chantier import interventions as IV
from chantier import pieces as PI
from chantier import quarts as Q
from chantier import savoir as S
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit, Vaisseau
from fiches.fiche import modification
from technologies.catalogue import TECHNOS
from vaisseau import sauvegarde as SV


def machine(c, type_):
    return next((k, d["equipement"]) for k, d in c.vaisseau.cases.items() if d["equipement"] and d["equipement"]["type"] == type_)


def reussir(oui=True):
    return mock.patch.object(IV, "chance", lambda *_: 100 if oui else 0)


def en_route(c):
    """Assez d'une mission pour que le bord soit loin de tout quai."""
    c.mission = {"jours": 1, "duree": 100, "contenu": {"etapes": []}, "etape": 0}
    return c


class Bidouillage(unittest.TestCase):
    def test_une_reussite_change_cette_machine_et_pas_les_autres(self):
        c = Carriere()
        case, t = machine(c, "radiateur")
        avant, froid = c.vaisseau.bilan()["evacuation"], c.vaisseau.serie("radiateur", "evacue")
        with reussir():
            IV.finir(c, "Maud", "bidouiller", case)
        autre = next(x for _, x in c.vaisseau.tuiles() if x["type"] == "radiateur" and x is not t)
        self.assertGreater(PI.exemplaire(t).evacue, PI.exemplaire(autre).evacue)
        self.assertGreater(c.vaisseau.bilan()["evacuation"], avant)
        self.assertEqual(c.vaisseau.serie("radiateur", "evacue"), froid)
        self.assertEqual(PI.version(t), 2)

    def test_une_machine_allegee_allege_le_vaisseau_mais_pas_son_blindage(self):
        c = Carriere()
        case, t = machine(c, "recycleur")
        seule, total = c.vaisseau.masse_tuile(t) - PI.tonnes_blindage(t), c.vaisseau.masse()
        c.vaisseau.retoucher(case, modification("bidouillage", {"masse": -20}))
        self.assertAlmostEqual(total - c.vaisseau.masse(), seule * .2 * c.vaisseau.facteur(None, "masse"))

    def test_un_echec_fragilise_jusqu_au_remplacement(self):
        c = Carriere()
        case, t = machine(c, "recycleur")
        neuf = PI.exemplaire(t).tenue
        with reussir(False):
            texte = IV.finir(c, "Maud", "bidouiller", case)
        self.assertIn("échoué", texte)
        self.assertLess(t["etat"], 1000)
        self.assertLess(PI.exemplaire(t).tenue, neuf)
        self.assertGreater(PI.part(t, "usure"), 1)
        t["etat"] = 1000   # la réparer ne lui rend pas sa solidité
        self.assertLess(PI.exemplaire(t).tenue, neuf)
        c.credits = 10**6
        c.lieu = "Terre"
        c.remplacer(case)
        while c.travaux:
            c.passer(1)
        self.assertNotIn("modifs", c.vaisseau.cases[case]["equipement"])
        self.assertEqual(PI.exemplaire(c.vaisseau.cases[case]["equipement"]).tenue, neuf)

    def test_un_choc_fait_plus_mal_a_une_piece_fragile(self):
        c = Carriere()
        case, t = machine(c, "recycleur")
        saine = c.vaisseau.copie()
        c.vaisseau.retoucher(case, modification("bidouillage", IV.RATE, "Maud", 0))
        self.assertLess(c.vaisseau.frapper(case, 400)["etat"], saine.frapper(case, 400)["etat"])

    def test_une_technique_comprise_donne_la_moitie_puis_s_efface_devant_la_vraie(self):
        c = Carriere()
        case, t = machine(c, "moteur_magnetoplasma")
        k = "gen_meca_moteur_magnetoplasma_1_1"
        plein = c.bord.arbre.technos[k].vaisseau["moteur_magnetoplasma.ejection"]
        c.bord.etats[k] = C.COMPRIS
        projet = IV.idee(c, t)
        self.assertEqual((projet["techno"], projet["effets"]["ejection"]), (k, plein / 2))
        with reussir():
            IV.finir(c, "Maud", "bidouiller", case)
        self.assertGreater(c.vaisseau.facteur("moteur_magnetoplasma", "ejection"), 1)
        c.bord.installees.add(k)
        IV.installee(c, k)
        c._actualiser()
        self.assertEqual(PI.version(t), 1)
        self.assertAlmostEqual(c.vaisseau.facteur("moteur_magnetoplasma", "ejection"), 1 + plein / 100)

    def test_trois_essais_au_plus_et_jamais_deux_fois_le_meme(self):
        c = Carriere()
        case, t = machine(c, "radiateur")
        with reussir():
            IV.finir(c, "Maud", "bidouiller", case)
        self.assertIsNone(IV.idee(c, t))
        self.assertIn("renonce", IV.finir(c, "Maud", "bidouiller", case))
        with self.assertRaises(Interdit):
            IV.commande(c, "bidouiller", case)

    def test_les_plus_capables_reussissent_plus_souvent(self):
        c = Carriere()
        _, t = machine(c, "radiateur")
        p = IV.idee(c, t)
        self.assertGreater(IV.chance(c, "Maud", t, p), IV.chance(c, "Awa", t, p))

    def test_la_simulation_suit_et_la_sauvegarde_garde_l_histoire(self):
        c = Carriere()
        Q.activer(c)
        B3.ouvrir(c)
        B3.synchroniser(c)
        case, t = machine(c, "reacteur")
        def fournie():
            return next(m.fiche["energie"] for m in c.bord3d.machines.values() if c.cases_chantier.get(tuple(m.case)) == case and m.objet.type == t["type"])
        avant, ailleurs = fournie(), c.bord3d
        with reussir():
            IV.finir(c, "Maud", "bidouiller", case)
        self.assertAlmostEqual(fournie(), avant * 1.06)
        self.assertIs(c.bord3d, ailleurs)     # le vol n'est pas recommencé
        v = Vaisseau.importer(json.loads(json.dumps(c.vaisseau.exporter())))
        self.assertEqual(v.bilan(), c.vaisseau.bilan())

    def test_l_ordre_prend_des_heures_et_se_dit(self):
        c = Carriere()
        Q.activer(c)
        case, t = machine(c, "recycleur")
        with reussir():
            Q.ordonner(c, "Maud", {"quoi": "bidouiller", "case": list(case)})
            Q.avancer(c, 60)
            self.assertNotIn("modifs", t)
            dits = [e["texte"] for _ in range(8) for e in Q.avancer(c, 60)]
        self.assertEqual(PI.version(t), 2)
        self.assertTrue(any("Maud a réussi" in x for x in dits), dits)
        self.assertIn("Maud", I.ecran_fiche(c, case))


class Copies(unittest.TestCase):
    def installer_copie(self, piegee):
        c = Carriere()
        c.credits = 10**5
        k = next(k for k, t in TECHNOS.items() if t.installation == "logiciel" and t.palier and t.cible == "capteur" and not c.technos[k] and c.bord.monde.disponible(k, c.lieu))
        c.bord.apercues.add(k)
        IV.acheter_copie(c, k)
        with mock.patch.object(IV, "PIEGEES", 100 if piegee else 0):
            c.installer(k)
            while c.travaux:
                c.passer(1)
        return c, k, *machine(c, "capteur")

    def test_une_copie_coute_moins_et_laisse_sa_trace(self):
        c, k, _, t = self.installer_copie(True)
        self.assertLess(10**5 - c.credits, S.prix_licence(k) + 10**4)
        self.assertIn(k, c.bord.installees)
        trace = next(m for _, x in c.vaisseau.tuiles() for m in x.get("modifs", ()))
        self.assertEqual((trace["techno"], trace["effets"]), (k, {}))
        self.assertNotIn("piege", json.dumps(trace))    # rien ne le dit avant l'inspection

    def test_une_porte_affaiblit_en_combat_et_use_en_route(self):
        c, *_ = self.installer_copie(True)
        d = json.loads(json.dumps(c.exporter()))
        with mock.patch.object(IV, "PIEGEES", 100):
            self.assertEqual(SV.equiper(d)[1]["effets"].get("piratage", 0), c.vaisseau.effets.get("piratage", 0) - IV.EXPOSE)
            touchee = next(x for _, x in c.vaisseau.tuiles() if x.get("modifs"))
            en_route(c)
            with mock.patch.object(IV, "ENTREE", 1000):
                IV.journee(c)
            self.assertLess(touchee["etat"], 1000)
        with mock.patch.object(IV, "PIEGEES", 0):
            self.assertEqual(SV.equiper(d)[1]["effets"].get("piratage", 0), c.vaisseau.effets.get("piratage", 0))

    def test_inspecter_ferme_la_porte(self):
        c, *_ = self.installer_copie(True)
        case, t = next((k, x) for k, x in c.vaisseau.tuiles() if x.get("modifs"))
        with mock.patch.object(IV, "PIEGEES", 100), mock.patch.object(IV.PE, "aptitude", lambda *_: 1.0):
            self.assertEqual(IV.portes(c.graine, [t]), 1)
            self.assertIn("fermé une porte", IV.finir(c, "Tomas", "inspecter", case))
            self.assertEqual(IV.portes(c.graine, [t]), 0)

    def test_seul_un_logiciel_se_copie(self):
        c = Carriere()
        with self.assertRaises(Interdit):
            IV.acheter_copie(c, "gen_meca_moteur_magnetoplasma_1_1")


class Genie(unittest.TestCase):
    def setUp(self):
        self.c = Carriere()
        p = mock.patch.object(IV, "genie", lambda c, nom: nom == "Jun")
        p.start()
        self.addCleanup(p.stop)

    def casser(self, champ):
        for _, t in self.c.vaisseau.tuiles():
            if IV._valeur(t["type"], champ) > 0:
                t["etat"] = 0

    def test_il_ne_se_montre_que_si_tout_est_perdu(self):
        c = self.c
        self.casser("air")
        self.assertEqual(IV.reveler(c), [])      # à quai, on appelle le chantier
        en_route(c)
        (texte, qui), = IV.reveler(c)
        self.assertEqual(qui, "Jun")
        self.assertIn("bidouiller", texte)
        self.assertEqual(IV.reveler(c), [])      # une fois suffit

    def test_il_releve_une_machine_morte_et_lui_donne_un_peu_d_avance(self):
        c = en_route(self.c)
        self.casser("air")
        case, t = machine(c, "recycleur")
        self.assertIn("hors d'usage", IV.refus(c, "Maud", "bidouiller", case))
        IV.finir(c, "Jun", "bidouiller", case)
        self.assertEqual(t["etat"], IV.RELEVE)
        self.assertGreater(c.vaisseau.somme("air"), 0)
        self.assertGreater(PI.part(t, "air"), 1)
        self.assertLessEqual(PI.part(t, "air"), 1.1)
        k = t["modifs"][-1].get("techno")
        self.assertTrue(k is None or c.technos[k] < C.COMPRIS)   # l'équipage n'a rien appris
        self.assertEqual(IV.perdus(c), [])

    def test_son_montage_part_avec_lui(self):
        c = en_route(self.c)
        self.casser("air")
        case, t = machine(c, "recycleur")
        IV.finir(c, "Jun", "bidouiller", case)
        del c.equipage["Jun"]
        IV.journee(c)
        self.assertEqual(PI.part(t, "air"), 1)

    def test_il_est_rare(self):
        mock.patch.stopall()
        c = Carriere()
        n = sum(IV.tirage(c.graine, "genie", f"X{i}") % IV.GENIES == 0 for i in range(5000))
        self.assertTrue(50 < n < 160, n)


class Quai(unittest.TestCase):
    def test_remplacer_garde_le_modele_et_se_paie(self):
        c = Carriere()
        c.credits, c.lieu = 10**6, "Terre"
        case, t = machine(c, "recycleur")
        r = c.remplacer(case)
        self.assertGreater(r["cout"], 0)
        with self.assertRaises(Interdit):
            c.remplacer(case)
        self.assertEqual(c.prevu().cases[case]["equipement"]["type"], "recycleur")

    def test_les_commandes_ecrites(self):
        c = Carriere()
        case, _ = machine(c, "recycleur")
        ou = ",".join(map(str, case))
        self.assertIn("va tenter sa chance", I.executer(c, f"bidouiller {ou} Maud")[1])
        self.assertIn("À tenter" if IV.idee(c, c.vaisseau.dessus(case)) else "Jour", I.executer(c, f"fiche {ou}")[1])


if __name__ == "__main__":
    unittest.main()
