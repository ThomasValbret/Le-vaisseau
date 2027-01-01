"""L'arbre des technologies : python3 -m unittest"""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from technologies.calendrier import ANNEE_DE_DEPART
from technologies.conditions import CADRES, CONDITIONS, LOIS, remplies
from technologies.bord import APERCU_DEPART, COMPRISE, UTILISEE, Bord, Refus
from technologies.catalogue import DOMAINES, INSTALLATIONS, MONDE, SPECIFIQUES, TECHNOS, VAISSEAU, favorable, libelle_effet
from technologies.generiques import AGENCEMENTS, MOTEURS, PALIER_HORIZON, generer
from technologies.monde import PAS_AVANT, Monde
from technologies.page import ecrire
from technologies.principes import CONFLIT, PRINCIPES, accepte, chance_conflit, conflictuelles, heurts, objets_refuses
from technologies.partie import AJOUTS_GENERIQUES, BRANCHES_DEPART, FILIERES, ORDRE, REVELATIONS, Arbre

GRAINES = range(30)


def partie(graine=0, mois=0):
    m = Monde(Arbre(graine))
    m.avancer(mois)
    return m, Bord(m)


def comprendre(bord, id_):
    """Raccourci de test : le bord comprend, sans passer par la file."""
    bord._savoir(id_, COMPRISE, ["Maud"])


class Catalogue(unittest.TestCase):
    def test_catalogue_sans_collision(self):
        from technologies.catalogue import Techno
        generiques = generer(SPECIFIQUES, Techno)
        self.assertFalse(set(SPECIFIQUES) & set(generiques))
        self.assertEqual(set(TECHNOS), set(SPECIFIQUES) | set(generiques))
        self.assertEqual(len({t.nom for t in TECHNOS.values()}), len(TECHNOS))

    def test_ajouter_une_serie_ne_supprime_aucun_autre_rang(self):
        from technologies.catalogue import Techno
        from technologies.generiques import _series

        avant = generer(SPECIFIQUES, Techno)
        noms = [f"Finition de test {n}" for n in range(1, 8)]
        supplement = ("test_acier", "materiaux", "metallurgie", "equipement", "coque",
                      noms, {"acier.resistance": 2}, {}, "Affiner l'acier.", "")
        with patch("technologies.generiques._series", return_value=[supplement, *_series(SPECIFIQUES)]):
            apres = generer(SPECIFIQUES, Techno)
        self.assertEqual({k: apres[k] for k in avant}, avant)
        self.assertEqual(set(apres) - set(avant), {f"gen_test_acier_{n}" for n in range(1, 8)})
        septieme = apres["gen_test_acier_7"]
        self.assertEqual(septieme.requis, (("gen_test_acier_6",),))
        self.assertEqual(septieme.palier, PALIER_HORIZON)

    def test_les_rangs_deja_declares_sont_complets(self):
        from technologies.generiques import _series

        for cle, _, _, _, _, noms, *_ in _series(SPECIFIQUES):
            for rang, nom in enumerate(noms, 1):
                self.assertEqual(TECHNOS[f"gen_{cle}_{rang}"].nom, nom)

    def test_un_identifiant_generique_en_double_est_refuse(self):
        from technologies.catalogue import Techno

        id_ = "gen_acier_resistance_1"
        doublon = Techno(id_, "Doublon", "materiaux", 1)
        with self.assertRaisesRegex(ValueError, id_):
            generer({**SPECIFIQUES, id_: doublon}, Techno)

    def test_references_valides(self):
        for t in TECHNOS.values():
            for x in [x for g in t.requis for x in g] + list(t.exclut):
                self.assertIn(x, TECHNOS, t.id)
            for x in t.exclut:
                self.assertIn(t.id, TECHNOS[x].exclut)
            for g in t.requis:
                for x in g:
                    self.assertLessEqual(TECHNOS[x].palier, t.palier, f"{x} avant {t.id}")

    def test_effets_connus_et_lisibles(self):
        for t in TECHNOS.values():
            self.assertLessEqual(set(t.monde), set(MONDE), t.id)
            self.assertTrue(t.vaisseau or t.monde or t.texte_vaisseau or t.texte_monde, t.id)
            for cle, v in t.vaisseau.items():
                self.assertTrue("." in cle or cle in VAISSEAU, t.id)
                self.assertTrue(libelle_effet(cle, v))

    def test_tout_effet_de_bord_demande_une_installation(self):
        for t in TECHNOS.values():
            self.assertIn(t.installation, INSTALLATIONS)
            if t.generique:
                self.assertTrue(not t.vaisseau or t.installation != "monde", t.id)

    def test_identifiants_partages_avec_le_chantier(self):
        for x in "titane serre antimissile composite bouclier plasma ergols_optimises membranes_air sorties_entrainees fluide_caloporteur coque_alveolee".split():
            self.assertIn(x, SPECIFIQUES)

    def test_une_frontiere_ne_fait_pas_la_meme_chose_a_bord_et_dans_le_monde(self):
        for t in SPECIFIQUES.values():
            if t.palier >= 4 and t.texte_vaisseau and t.texte_monde:
                self.assertNotEqual(t.texte_vaisseau, t.texte_monde, t.id)

    def test_chaque_moteur_progresse_par_plusieurs_voies(self):
        for tuile, (_, ouverture, lignes) in MOTEURS.items():
            siennes = [t for t in TECHNOS.values() if t.id.startswith("gen_meca_") and t.id[9:].rsplit("_", 2)[0] == tuile]
            self.assertEqual(len(siennes), sum(len(liees) for *_, liees in lignes), tuile)
            premiers = [t for t in siennes if (ouverture,) in t.requis]
            self.assertEqual(len(premiers), len(lignes))
            if not tuile.startswith(("reservoir", "tuyeres")):
                self.assertGreaterEqual(len({k for t in premiers for k in t.vaisseau}), 2, tuile)
            for t in siennes:
                self.assertEqual(len(t.requis), 2, t.id)   # le rang d'avant, et une technologie liée
                for k, v in t.vaisseau.items():
                    self.assertEqual((v % 2, favorable(k, v)), (0, True), t.id)

    def test_des_technologies_propres_agissent_aussi_sur_les_moteurs(self):
        for champ in ("poussee", "ejection", "duree", "allumage", "lateral", "tonnes"):
            propres = [t for t in SPECIFIQUES.values() if any(k.endswith("." + champ) for k in t.vaisseau)]
            self.assertGreaterEqual(len(propres), 3, champ)

    def test_chaque_agencement_a_sa_technologie(self):
        for k, texte in AGENCEMENTS.items():
            t, = [t for t in SPECIFIQUES.values() if f"agencement.{k}" in t.vaisseau]
            self.assertEqual(libelle_effet(f"agencement.{k}", t.vaisseau[f"agencement.{k}"]), "permet de " + texte)
            self.assertNotEqual(t.installation, "monde")


class Tirage(unittest.TestCase):
    def test_les_extensions_preservent_les_tirages_existants(self):
        historique = {k: t for k, t in TECHNOS.items() if k not in AJOUTS_GENERIQUES}
        graine = "compatibilite-s6"
        avec = Arbre(graine)
        with patch.multiple("technologies.partie", TECHNOS=historique, AJOUTS_GENERIQUES=set(),
                            ORDRE=[k for k in ORDRE if k in historique]):
            avant = Arbre(graine)

        self.assertEqual(avec.connues_2155, avant.connues_2155)
        self.assertEqual(avec.revelations, avant.revelations)
        self.assertEqual(avec.fermees & historique.keys(), avant.fermees)
        self.assertEqual(avec.impasses & historique.keys(), avant.impasses)
        for nom in ("requis", "aides", "heures", "technos"):
            etendu = getattr(avec, nom)
            self.assertEqual({k: etendu[k] for k in historique}, getattr(avant, nom))

    def test_un_rang_nouveau_peut_etre_decouvert_en_jeu(self):
        m = Monde(Arbre("compatibilite-s6"))
        nouveau = "gen_acier_resistance_2"
        self.assertFalse(m.connue(nouveau))
        self.assertGreater(m.chance(nouveau), 0)
        m.decouvrir(nouveau, "Mars")
        self.assertEqual(m.connues[nouveau], (0, "Mars"))

    def test_meme_graine_meme_partie(self):
        a, b, c = Arbre(5), Arbre(5), Arbre(6)
        self.assertEqual((a.requis, a.heures, a.impasses, a.connues_2155), (b.requis, b.heures, b.impasses, b.connues_2155))
        self.assertNotEqual(a.requis, c.requis)

    def test_prerequis_toujours_respectes(self):
        rang = {t: i for i, t in enumerate(ORDRE)}
        for g in GRAINES:
            a = Arbre(g)
            for id_, requis in a.requis.items():
                self.assertTrue(all(rang[x] < rang[id_] for x in requis))
                for groupe in TECHNOS[id_].requis:
                    self.assertTrue(set(groupe) & set(requis), id_)
                if id_ not in a.fermees:
                    self.assertFalse(set(requis) & (a.impasses | a.fermees), id_)
            for id_ in a.connues_2155:
                self.assertLessEqual(set(a.requis[id_]), a.connues_2155)

    def test_aucune_chaine_ne_reunit_deux_ennemies(self):
        for g in GRAINES:
            a = Arbre(g)
            for id_ in TECHNOS:
                if id_ not in a.fermees:
                    chaine = a.ancetres(id_) | {id_}
                    for x in chaine:
                        self.assertFalse(set(TECHNOS[x].exclut) & chaine, f"{g} {id_} {x}")

    def test_une_seule_filiere(self):
        for g in GRAINES:
            a = Arbre(g)
            self.assertEqual({f for f in FILIERES if f not in a.fermees}, {a.filiere})
            self.assertLess(sum(not TECHNOS[t].generique for t in a.impasses | a.fermees), 75)  # une piste morte emporte les améliorations de son moteur


class Decouverte(unittest.TestCase):
    def test_presque_tout_est_cache_au_depart(self):
        for g in GRAINES:
            _, b = partie(g)
            self.assertEqual(b.branches, set(BRANCHES_DEPART))
            self.assertEqual(set(DOMAINES) - b.branches, set(REVELATIONS))
            nouvelles = [t for t in b.visibles() if t not in b.etats]
            self.assertEqual(len(nouvelles), APERCU_DEPART)

    def test_chaque_branche_peut_se_reveler_par_la_recherche(self):
        for g in GRAINES:
            a = Arbre(g)
            su, ouvertes = set(), set(BRANCHES_DEPART)
            while True:
                avant = len(su) + len(ouvertes)
                su |= {t for t in ORDRE if TECHNOS[t].domaine in ouvertes and t not in a.fermees | a.impasses}
                su |= {x for t in su for x in a.ancetres(t)}
                ouvertes |= {b for b, cles in a.revelations.items() if set(cles) & su}
                if len(su) + len(ouvertes) == avant:
                    break
            self.assertEqual(ouvertes, set(DOMAINES), g)
            self.assertEqual(su, set(TECHNOS) - a.fermees - a.impasses)

    def test_un_evenement_revele(self):
        _, b = partie()
        self.assertEqual(set(b.evenement("attaque")), {"defense", "armement", "guerre_electronique"})
        self.assertEqual(b.evenement("attaque"), [])

    def test_escale_apprend_des_noms(self):
        _, b = partie()
        avant = set(b.visibles())
        nouvelles = b.escale("Mars")
        self.assertTrue(nouvelles)
        self.assertEqual(set(b.visibles()) - avant, set(nouvelles))

    def test_on_n_etudie_pas_ce_dont_on_ignore_l_existence(self):
        _, b = partie()
        with self.assertRaises(Refus):
            b.ajouter("nef_quasi_lumiere" if "nef_quasi_lumiere" in TECHNOS else "nef_demi_lumiere")


class File(unittest.TestCase):
    def test_la_file_met_les_prerequis_avant(self):
        for g in GRAINES:
            _, b = partie(g)
            id_ = next(t for t in ORDRE if TECHNOS[t].palier == 3 and t not in b.arbre.fermees | b.arbre.impasses and not TECHNOS[t].generique)
            b.apercues.add(id_)
            ajoutees = b.ajouter(id_)
            self.assertEqual(ajoutees[-1], id_)
            su = {t for t, e in b.etats.items() if e >= COMPRISE}
            for x in ajoutees:
                self.assertLessEqual(set(b.arbre.requis[x]), su)
                su.add(x)

    def test_etudier_jusqu_au_bout(self):
        _, b = partie()
        id_ = b.propositions()[0]
        b.ajouter(id_)
        nouvelles = b.etudier(100_000, "Maud")
        self.assertEqual(b.file, [])
        self.assertTrue({("comprise", id_), ("impasse", id_)} & set(nouvelles))

    def test_le_travail_en_plusieurs_fois_compte_autant(self):
        _, b = partie()
        id_ = b.ajouter(b.propositions()[0])[0]
        total = b.heures(id_)
        for _ in range(total - 1):
            self.assertEqual(b.etudier(1, "Maud"), [])
        self.assertTrue(b.etudier(1, "Maud"))

    def test_retirer_enleve_ce_qui_en_dependait(self):
        _, b = partie()
        id_ = next(t for t in ORDRE if TECHNOS[t].palier == 3 and t not in b.arbre.fermees)
        b.apercues.add(id_)
        ajoutees = b.ajouter(id_)
        b.retirer(ajoutees[0])
        self.assertNotIn(ajoutees[0], b.file)
        self.assertFalse([x for x in b.file if ajoutees[0] in b.arbre.ancetres(x)])

    def test_une_impasse_se_paie_et_eclaire_une_autre_piste(self):
        _, b = partie()
        id_ = sorted(b.arbre.impasses)[0]
        for x in b.arbre.ancetres(id_):
            comprendre(b, x)
        b.apercues.add(id_)
        b.ajouter(id_)
        self.assertEqual(b.etudier(1, "Maud"), [])
        self.assertIn(("impasse", id_), b.etudier(100_000, "Maud"))
        self.assertTrue(b.pistes)
        with self.assertRaises(Refus):
            b.ajouter(id_)

    def test_deux_technologies_ennemies(self):
        _, b = partie()
        x = next(t for t in TECHNOS.values() if t.exclut)
        comprendre(b, x.exclut[0])
        b.apercues.add(x.id)
        with self.assertRaises(Refus):
            b.ajouter(x.id)

    def test_propositions_courtes_et_variees(self):
        for g in GRAINES:
            _, b = partie(g)
            p = b.propositions()
            self.assertEqual(len(p), 5)
            self.assertLessEqual(sum(TECHNOS[t].generique for t in p), 2)


class Savoir(unittest.TestCase):
    def test_six_ameliorations_installees_sur_deux_proprietes_d_un_materiau(self):
        _, b = partie()
        proprietes = ("resistance", "conduction")
        ajouts = {f"gen_acier_{champ}_{rang}" for champ in proprietes for rang in range(1, 4)}
        avant = b.effets()
        for id_ in sorted(ajouts):
            comprendre(b, id_)
        self.assertEqual(b.effets(), avant)

        for id_ in sorted(ajouts):
            b.installer(id_, a_quai=True)
        self.assertLessEqual(ajouts, b.installees)
        attendu = dict(avant)
        for champ in proprietes:
            cle = f"acier.{champ}"
            attendu[cle] = avant.get(cle, 0) + sum(b.arbre.technos[x].vaisseau.get(cle, 0) for x in ajouts)
        self.assertEqual(b.effets(), attendu)

    def test_le_savoir_part_avec_la_personne(self):
        _, b = partie()
        comprendre(b, "titane")
        self.assertIn("titane", b.perdre("Maud"))
        self.assertEqual(b.etats["titane"], UTILISEE)

    def test_enseigner_sauve_le_savoir(self):
        _, b = partie()
        comprendre(b, "titane")
        with self.assertRaises(Refus):
            b.enseigner("titane", "Ilan")
        b.pratiquer("titane")
        b.enseigner("titane", "Ilan")
        self.assertNotIn("titane", b.perdre("Maud"))

    def test_rien_sans_installation(self):
        _, b = partie()
        t = next(t for t in SPECIFIQUES.values() if t.installation == "equipement" and t.vaisseau and t.palier and t.id not in b.installees)
        comprendre(b, t.id)
        self.assertEqual(b.effets(), Bord(b.monde).effets())
        with self.assertRaises(Refus):
            b.installer(t.id, a_quai=False)
        self.assertEqual(b.installer(t.id, a_quai=True)["type"], "equipement")
        self.assertNotEqual(b.effets(), Bord(b.monde).effets())

    def test_logiciel_en_voyage_si_quelqu_un_comprend(self):
        t = next(t for t in SPECIFIQUES.values() if t.installation == "logiciel" and t.palier)
        _, b = partie()
        b.etats[t.id] = UTILISEE
        with self.assertRaises(Refus):
            b.installer(t.id, a_quai=False)
        comprendre(b, t.id)
        self.assertGreater(b.installer(t.id, a_quai=False)["heures"], 0)

    def test_remplacer_les_humains_coute_leur_autorite(self):
        couts = [t for t in SPECIFIQUES.values() if t.vaisseau.get("autorite", 0) < 0]
        self.assertGreaterEqual(len(couts), 3)
        self.assertTrue({t.domaine for t in couts} & {"ia", "robotique", "drones"})


class Etoiles(unittest.TestCase):
    def test_premiere_nef(self):
        for g in GRAINES:
            n = Monde(Arbre(g)).nefs[0]
            self.assertGreaterEqual(n["vitesse"], 0.10)
            self.assertTrue(0 <= n["depart"] - ANNEE_DE_DEPART < 1)
            self.assertTrue(24 < n["arrivee"] - ANNEE_DE_DEPART < 48, n)
            self.assertEqual(n["but"], "Alpha du Centaure")

    def test_les_suivantes_attendent_et_accelerent(self):
        for g in GRAINES:
            m = Monde(Arbre(g))
            m.avancer(1200)
            vitesses = [n["vitesse"] for n in m.nefs]
            self.assertEqual(vitesses, sorted(set(vitesses)))
            self.assertLessEqual(vitesses[-1], 0.99)
            vers_centaure = [n["arrivee"] for n in m.nefs if n["but"] == "Alpha du Centaure"]
            self.assertEqual(vers_centaure, sorted(vers_centaure), "une nef en double une autre")
            for n in m.nefs[1:]:
                self.assertGreaterEqual(n["arrivee"], m.nefs[0]["arrivee"])
                if n["vitesse"] >= 0.5:
                    self.assertGreater(n["depart"], m.nouvelle_arrivee())

    def test_la_fin_de_l_arbre_atteint_99_pour_cent(self):
        fin = max(TECHNOS.values(), key=lambda t: t.monde.get("croisiere", 0))
        self.assertEqual((fin.monde["croisiere"], fin.palier), (99, 5))
        for g in GRAINES:
            a = Arbre(g)
            self.assertNotIn(fin.id, a.fermees | a.impasses)
            self.assertGreater(len(a.ancetres(fin.id)), 20)


class Civilisation(unittest.TestCase):
    def test_le_monde_change_et_partage_ses_camps(self):
        m, _ = partie(1)
        self.assertEqual(m.effets(), {})
        m.avancer(240)
        self.assertGreater(len(m.effets()), 10)
        self.assertGreater(len({round(v) for v in m.camps().values()}), 2)

    def test_la_societe_presse_ou_freine_la_recherche(self):
        m, _ = partie(1)
        id_, bloquee = m._eligibles[0], next(t for t in ORDRE if t not in m.connues and t not in m._eligibles)
        c = m.chance(id_)
        m.elan = lambda t: 3
        self.assertAlmostEqual(m.chance(id_), min(1, 3 * c))
        self.assertEqual(m.chance(bloquee), 0, "aucun élan ne remplace un prérequis")
        m.berceau = lambda t, r: "Vénus"
        m.decouvrir(id_)
        self.assertEqual(m.connues[id_][1], "Vénus")

    def test_les_propulsions_theoriques_attendent_leur_siecle(self):
        for id_, annee in PAS_AVANT.items():
            m, _ = partie(1)
            m.elan = lambda t: 5
            m.connues |= {x: (0, "Terre") for x in m.arbre.requis[id_]}
            self.assertEqual(m.chance(id_), 0)
            m.mois = round((annee - ANNEE_DE_DEPART) * 12)
            self.assertGreater(m.chance(id_), 0)

    def test_adoption_progressive(self):
        m, _ = partie(1)
        id_ = next(t for t in m._eligibles if TECHNOS[t].monde and "croisiere" not in TECHNOS[t].monde and t not in m.arbre.impasses)
        m.decouvrir(id_, "Mars")
        self.assertFalse(any(m.effets().values()))
        m.mois += 36
        self.assertTrue(any(m.effets().values()))

    def test_une_decouverte_se_vend_d_abord_chez_elle(self):
        m, _ = partie(1)
        id_ = next(t for t in m._eligibles if TECHNOS[t].palier == 3 and t not in m.arbre.impasses)
        m.decouvrir(id_, "Mars")
        self.assertTrue(m.disponible(id_, "Mars"))
        self.assertFalse(m.disponible(id_, "Lune"))
        m.mois += 18
        self.assertTrue(m.disponible(id_, "Lune"))


class Principes(unittest.TestCase):
    def test_chaque_principe_a_ses_conflits(self):
        for p in PRINCIPES:
            self.assertTrue([t for t in conflictuelles() if heurts(t).get(p) == CONFLIT], p)
        self.assertTrue(40 < len(conflictuelles()) < 120)

    def test_le_conflit_est_presque_certain_la_ou_quelqu_un_y_tient(self):
        self.assertGreaterEqual(chance_conflit("selection_embryons", {"naissance"}), 90)
        self.assertEqual(chance_conflit("selection_embryons", {"partage"}), 0)
        self.assertEqual(chance_conflit("titane", set(PRINCIPES)), 0)

    def test_une_communaute_non_violente_n_a_pas_d_armes(self):
        refus = objets_refuses({"non_violence"})
        self.assertIn("laser_leger", refus)
        self.assertIn("missile_leger", refus)
        self.assertNotIn("tuile:serre", refus)
        self.assertTrue(accepte({"non_violence"}, "antimissile"), "se protéger reste permis")


class Page(unittest.TestCase):
    def test_la_page_s_ecrit(self):
        with tempfile.TemporaryDirectory() as d:
            ecrire(d, graines=(1, 2))
            donnees = (Path(d) / "donnees.js").read_text(encoding="utf-8")
            self.assertIn("const TECHNOS", donnees)
            self.assertGreater(donnees.count("\n"), 3600)
            self.assertIn("donnees.js", (Path(d) / "index.html").read_text(encoding="utf-8"))


class Acceleration(unittest.TestCase):
    ACTUELLES = ("combinaison_anti_g", "siege_moule", "masque_pression", "pharmacie_poussee", "vasopresseurs", "contraction_g", "fixations_certifiees")

    def test_le_materiel_actuel_est_connu_au_depart(self):
        m, b = partie(3)
        for k in self.ACTUELLES:
            self.assertEqual(TECHNOS[k].palier, 0, k)
            self.assertIn(k, m.connues, k)
            self.assertTrue(k in b.installees and b.etats[k] == COMPRISE, k)

    def test_chaque_grandeur_a_plusieurs_niveaux(self):
        for champ in ("endurance_g", "conscience_g", "souffle_g", "vaisseaux_g", "tenue_g"):
            paliers = {t.palier for t in TECHNOS.values() if dict(t.vaisseau).get(champ, 0) > 0}
            self.assertGreaterEqual(len(paliers), 3, champ)

    def test_les_deux_medicaments_s_opposent(self):
        a, b = dict(TECHNOS["pharmacie_poussee"].vaisseau), dict(TECHNOS["vasopresseurs"].vaisseau)
        self.assertTrue(a["vaisseaux_g"] > 0 > a["conscience_g"] and b["conscience_g"] > 0 > b["vaisseaux_g"])


class Conditions(unittest.TestCase):
    def test_toutes_les_combinaisons_et_chacune_possible_quelque_part(self):
        genres = {frozenset("res" if c not in LOIS else c for c, _ in x) for x in CONDITIONS.values()}
        self.assertEqual(len(genres), 15)
        for id_ in CONDITIONS:
            self.assertTrue(any(remplies(id_, c) for c in CADRES.values()), id_)
            self.assertGreaterEqual(TECHNOS[id_].palier, 2)

    def test_une_loi_stricte_empeche_la_decouverte_mais_pas_l_usage(self):
        m = Monde(Arbre(1))
        id_ = "banques_organes_clones"
        m.connues |= {x: (0, "Terre") for x in m.arbre.requis[id_]}
        m.connues.pop(id_, None)
        m.arbre.impasses.discard(id_)
        self.assertGreater(m.chance(id_), 0)
        m.cadre = lambda lieu: {"bio": 3, "techno": 3, "ia": 3, "res": {}}
        self.assertEqual(m.chance(id_), 0)
        m.decouvrir(id_, "Mars")
        m.avancer(600)
        self.assertTrue(m.disponible(id_, "Terre"))

if __name__ == "__main__":
    unittest.main()
