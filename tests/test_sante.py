import json
import unittest

from chantier import sante as S


class Partie:
    def __init__(self, graine="sante-test"):
        self.graine = graine
        self.vie = {}


class Base(unittest.TestCase):
    def setUp(self):
        self.c = Partie()
        self.p = S.initialiser(self.c, "A")


class Traumatismes(Base):
    def test_contondant_et_tranchant_a_atteinte_osseuse_egale(self):
        ferme = S.traumatisme(self.c, "A", "bras_gauche", "contondant", 600, "os", 0)
        ouvert = S.traumatisme(self.c, "A", "bras_droit", "tranchant", 600, "os", 0)
        self.assertFalse(ferme["ouvert"])
        self.assertEqual(ferme["hemorragie_externe"], 0)
        self.assertGreater(ferme["hemorragie_interne"], 0)
        self.assertEqual(ferme["contamination"], 0)
        self.assertTrue(ouvert["ouvert"])
        self.assertGreater(ouvert["hemorragie_externe"], 0)
        self.assertGreater(ouvert["contamination"], 0)
        total = lambda l: l["tissus"]["os"]["vivant"] + l["tissus"]["os"]["necrose"]
        self.assertEqual(total(ferme), total(ouvert))
        self.assertNotEqual(ferme["tissus"]["os"]["necrose"], ouvert["tissus"]["os"]["necrose"])

    def test_un_contondant_peut_aussi_produire_une_fracture_ouverte(self):
        ferme = S.traumatisme(self.c, "A", "bras_droit", "contondant", 700, "os", 0)
        l = S.traumatisme(self.c, "A", "bras_gauche", "contondant", 700, "os", 0,
                          ouvert=True)
        self.assertTrue(l["ouvert"])
        self.assertGreater(l["hemorragie_externe"], 0)
        self.assertGreater(l["hemorragie_interne"], 0)
        self.assertGreater(l["contamination"], 0)
        self.assertEqual(l["tissus"], ferme["tissus"])

    def test_le_tranchant_atteint_tout_le_trajet_jusqua_a_los(self):
        l = S.traumatisme(self.c, "A", "bras_gauche", "tranchant", 500, "os", 0)
        self.assertEqual(set(l["tissus"]), {"epiderme", "derme", "hypoderme", "muscle", "os"})
        self.assertNotIn("organe", l["tissus"])

    def test_le_perforant_privilegie_la_cible_profonde_sans_etre_contondant(self):
        l = S.traumatisme(self.c, "A", "thorax", "perforant", 700, "organe", 0)
        peau = l["tissus"]["epiderme"]
        organe = l["tissus"]["organe"]
        self.assertLess(peau["vivant"] + peau["necrose"], organe["vivant"] + organe["necrose"])
        self.assertTrue(l["ouvert"])
        self.assertGreater(l["hemorragie_interne"], 0)

    def test_brulure_profonde_cree_une_necrose_sans_hemorragie_externe_initiale(self):
        l = S.traumatisme(self.c, "A", "bras_gauche", "brulure", 800, "muscle", 0)
        self.assertGreater(sum(t["necrose"] for t in l["tissus"].values()), 0)
        self.assertEqual(l["hemorragie_externe"], 0)

    def test_profondeur_valide_selon_anatomie(self):
        with self.assertRaises(ValueError):
            S.traumatisme(self.c, "A", "abdomen", "tranchant", 500, "os", 0)
        with self.assertRaises(ValueError):
            S.traumatisme(self.c, "A", "bras_gauche", "laser", 500, "os", 0)


class Traitements(Base):
    def test_compression_externe_ne_ferme_pas_une_hemorragie_interne(self):
        l = S.traumatisme(self.c, "A", "jambe_gauche", "perforant", 800, "os", 0)
        avant = S.debit_sanguin(self.c, "A")
        r = S.traiter(self.c, "A", l["id"], "compression", 0, effet=900)
        apres = S.debit_sanguin(self.c, "A")
        self.assertTrue(r["applique"])
        self.assertLess(apres["externe"], avant["externe"])
        self.assertAlmostEqual(apres["interne"], avant["interne"])
        self.assertEqual(r["nature"], "symptomatique")

    def test_garrot_sur_membre_ne_touche_pas_le_flux_interne(self):
        l = S.traumatisme(self.c, "A", "jambe_gauche", "tranchant", 700, "os", 0)
        avant = S.debit_sanguin(self.c, "A")
        r = S.traiter(self.c, "A", l["id"], "garrot", 0, effet=1000)
        apres = S.debit_sanguin(self.c, "A")
        self.assertTrue(r["applique"])
        self.assertLess(apres["externe"], avant["externe"])
        self.assertAlmostEqual(apres["interne"], avant["interne"])

    def test_chirurgie_controle_le_saignement_sans_reparer_les_tissus(self):
        l = S.traumatisme(self.c, "A", "thorax", "perforant", 800, "organe", 0)
        avant = json.loads(json.dumps(l["tissus"]))
        r = S.traiter(self.c, "A", l["id"], "chirurgie", 0)
        self.assertTrue(r["applique"])
        self.assertEqual(r["nature"], "etiologique")
        self.assertEqual(S.debit_sanguin(self.c, "A"), {"externe": 0.0, "interne": 0.0})
        self.assertEqual(l["tissus"], avant)

    def test_analgesie_diminue_la_douleur_sans_modifier_la_lesion(self):
        l = S.traumatisme(self.c, "A", "bras_gauche", "contondant", 700, "os", 0)
        avant = json.loads(json.dumps(l))
        douleur = S.signes(self.c, "A")["douleur"]
        r = S.traiter(self.c, "A", None, "analgesie", 0, duree=300, effet=900)
        self.assertTrue(r["applique"])
        self.assertEqual(r["nature"], "symptomatique")
        self.assertLess(S.signes(self.c, "A")["douleur"], douleur)
        self.assertEqual(l, avant)

    def test_suture_reduce_le_flux_mais_ne_repare_ni_os_ni_contamination(self):
        l = S.traumatisme(self.c, "A", "bras_gauche", "tranchant", 600, "os", 0)
        avant_tissus = json.loads(json.dumps(l["tissus"]))
        contamination = l["contamination"]
        debit = S.debit_sanguin(self.c, "A")["externe"]
        r = S.traiter(self.c, "A", l["id"], "suture", 0)
        self.assertTrue(r["applique"])
        self.assertLess(S.debit_sanguin(self.c, "A")["externe"], debit)
        self.assertEqual(l["tissus"], avant_tissus)
        self.assertEqual(l["contamination"], contamination)

    def test_debridement_retire_le_tissu_mort_sans_restaurer_la_fonction(self):
        l = S.traumatisme(self.c, "A", "bras_gauche", "brulure", 900, "muscle", 0)
        necrose = {t: e["necrose"] for t, e in l["tissus"].items()}
        contamination = l["contamination"]
        r = S.traiter(self.c, "A", l["id"], "debridement", 0)
        self.assertTrue(r["applique"])
        self.assertLess(l["contamination"], contamination)
        self.assertEqual({t: e["necrose"] for t, e in l["tissus"].items()}, necrose)
        self.assertTrue(all(e["necrotique"] == 0 for e in l["tissus"].values()))

    def test_immobilisation_accelere_la_consolidation_sans_effet_instantane(self):
        a = S.traumatisme(self.c, "A", "bras_gauche", "contondant", 400, "os", 0)
        S.initialiser(self.c, "B")
        b = S.traumatisme(self.c, "B", "bras_gauche", "contondant", 400, "os", 0)
        initial = a["tissus"]["os"]["vivant"]
        S.traiter(self.c, "B", b["id"], "immobilisation", 0)
        self.assertEqual(b["tissus"]["os"]["vivant"], initial)
        S.avancer(self.c, 2 * S.JOUR)
        self.assertLess(b["tissus"]["os"]["vivant"], a["tissus"]["os"]["vivant"])
        self.assertGreater(a["tissus"]["os"]["vivant"], 0)


class Infections(Base):
    def test_un_antibiotique_ne_soigne_pas_un_virus(self):
        i = S.infecter(self.c, "A", "virus", 300, 0)
        r = S.traiter(self.c, "A", i["id"], "antibiotique", 0)
        self.assertFalse(r["applique"])
        self.assertIsNone(i["traitement"])
        self.assertEqual(i["charge"], 300)

    def test_un_antiviral_ne_soigne_pas_une_bacterie(self):
        i = S.infecter(self.c, "A", "bacterie", 300, 0)
        r = S.traiter(self.c, "A", i["id"], "antiviral", 0)
        self.assertFalse(r["applique"])
        self.assertEqual(i["charge"], 300)

    def test_antibiotique_adapte_fait_baisser_la_charge_bacterienne(self):
        i = S.infecter(self.c, "A", "bacterie", 300, 0)
        r = S.traiter(self.c, "A", i["id"], "antibiotique", 0, duree=720, effet=900)
        self.assertTrue(r["applique"])
        self.assertEqual(r["nature"], "etiologique")
        S.avancer(self.c, 240)
        self.assertLess(i["charge"], 300)

    def test_antifongique_adapte_agit_sur_un_champignon(self):
        i = S.infecter(self.c, "A", "champignon", 300, 0)
        self.assertTrue(S.traiter(self.c, "A", i["id"], "antifongique", 0)["applique"])
        S.avancer(self.c, 240)
        self.assertLess(i["charge"], 300)

    def test_infection_non_traitee_evolue_selon_son_agent(self):
        b = S.infecter(self.c, "A", "bacterie", 100, 0)
        S.initialiser(self.c, "B")
        v = S.infecter(self.c, "B", "virus", 100, 0)
        S.avancer(self.c, 120)
        self.assertGreater(b["charge"], 100)
        self.assertGreater(v["charge"], 100)
        self.assertNotEqual(b["charge"], v["charge"])


class Cerveau(Base):
    def test_ischemie_progresse_puis_reperfusion_fige_la_progression(self):
        n = S.neurologique(self.c, "A", "ischemie", 0, region="prefrontal", gravite=900)
        S.avancer(self.c, 60)
        necrose = self.p["cerveau"]["regions"]["prefrontal"]
        self.assertGreater(necrose, 0)
        r = S.traiter(self.c, "A", n["id"], "reperfusion", 60)
        self.assertTrue(r["applique"])
        self.assertEqual(r["nature"], "etiologique")
        S.avancer(self.c, 60)
        self.assertAlmostEqual(self.p["cerveau"]["regions"]["prefrontal"], necrose)

    def test_reperfusion_ne_resuscite_pas_une_necrose_preexistante(self):
        S.neurologique(self.c, "A", "necrose", 0, region="memoire", gravite=300)
        n = S.neurologique(self.c, "A", "ischemie", 0, region="memoire", gravite=800)
        S.traiter(self.c, "A", n["id"], "reperfusion", 0)
        S.avancer(self.c, 120)
        self.assertEqual(self.p["cerveau"]["regions"]["memoire"], 300)

    def test_deconnexion_isole_des_aires_sans_les_necroser(self):
        n = S.neurologique(self.c, "A", "deconnexion", 0,
                           connexion=("thalamus", "prefrontal"), gravite=1000)
        self.assertEqual(n["mecanisme"], "deconnexion")
        cap = S.capacites(self.c, "A")
        self.assertEqual(cap["cognition"], 0)
        self.assertEqual(cap["communication"], 0)
        self.assertEqual(cap["memoire"], 0)
        self.assertTrue(all(v == 0 for v in self.p["cerveau"]["regions"].values()))
        self.assertEqual(cap["mobilite"], 1000)

    def test_lesion_motrice_regionale_a_un_effet_lateralise(self):
        S.neurologique(self.c, "A", "necrose", 0, region="moteur_gauche", gravite=1000)
        cap = S.capacites(self.c, "A")
        self.assertEqual(cap["prehension_droite"], 0)
        self.assertEqual(cap["prehension_gauche"], 1000)

    def test_atteinte_axonale_diffuse_deconnecte_sans_necrose_regionale(self):
        S.neurologique(self.c, "A", "axonale_diffuse", 0, gravite=800)
        self.assertLess(S.capacites(self.c, "A")["cognition"], 300)
        self.assertTrue(all(v == 0 for v in self.p["cerveau"]["regions"].values()))


class Physiologie(Base):
    def test_hypoxie_fait_chuter_oxygenation_puis_conscience_et_peut_tuer(self):
        S.regler_oxygene(self.c, "A", 0, 0)
        S.avancer(self.c, 5)
        self.assertLess(self.p["oxygenation"], 1000)
        self.assertLess(S.capacites(self.c, "A")["conscience"], 1000)
        S.avancer(self.c, 80)
        self.assertTrue(self.p["decede"])
        self.assertIn("anoxie", self.p["cause"])

    def test_hemorragie_non_controlee_peut_causer_un_deces_physiologique(self):
        S.traumatisme(self.c, "A", "thorax", "tranchant", 1000, "organe", 0)
        S.avancer(self.c, 180)
        self.assertTrue(self.p["decede"])
        self.assertLess(self.p["sang_ml"], self.p["sang_total_ml"])
        self.assertNotIn("points_de_vie", self.p)

    def test_volume_sanguin_initial_depend_de_la_masse(self):
        S.initialiser(self.c, "B", masse_kg=80)
        self.assertEqual(self.p["sang_total_ml"], 4900)
        self.assertEqual(self.c.vie["sante"]["gens"]["B"]["sang_total_ml"], 5600)

    def test_garrot_prolonge_ajoute_une_necrose_distale(self):
        l = S.traumatisme(self.c, "A", "jambe_gauche", "tranchant", 600, "muscle", 0)
        S.traiter(self.c, "A", l["id"], "garrot", 0, duree=240, effet=1000)
        avant = l["tissus"]["muscle"]["necrose"]
        S.avancer(self.c, 180)
        self.assertGreater(l["tissus"]["muscle"]["necrose"], avant)


class InformationEtTemps(Base):
    def test_resume_ne_revele_rien_de_cache_avant_diagnostic(self):
        t = S.traumatisme(self.c, "A", "thorax", "perforant", 700, "organe", 0)
        i = S.infecter(self.c, "A", "bacterie", 300, 0)
        n = S.neurologique(self.c, "A", "ischemie", 0, region="prefrontal", gravite=700)
        public = json.dumps(S.resume(self.c, "A"), ensure_ascii=False)
        for secret in ("perforant", "bacterie", "prefrontal", "organe", "ischemie"):
            self.assertNotIn(secret, public)
        for cible in (t["id"], i["id"], n["id"]):
            self.assertTrue(S.diagnostiquer(self.c, "A", cible, 0, competence=1000, materiel=1000))
        public = json.dumps(S.resume(self.c, "A", canal="medical"), ensure_ascii=False)
        for revele in ("perforant", "bacterie", "prefrontal", "ischemie"):
            self.assertIn(revele, public)

    def test_un_bloc_et_des_minutes_isolees_donnent_exactement_le_meme_etat(self):
        autre = Partie()
        for c in (self.c, autre):
            S.initialiser(c, "A")
            S.traumatisme(c, "A", "bras_gauche", "tranchant", 650, "os", 0)
            S.neurologique(c, "A", "ischemie", 0, region="memoire", gravite=650)
        S.journee(self.c)
        for _ in range(S.JOUR):
            S.avancer(autre, 1)
        self.assertEqual(S.exporter(self.c), S.exporter(autre))

    def test_une_journee_et_des_blocs_avec_meme_graine_sont_deterministes(self):
        autre = Partie()
        for c in (self.c, autre):
            S.initialiser(c, "A")
            S.traumatisme(c, "A", "thorax", "perforant", 600, "organe", 0)
        S.journee(self.c)
        for _ in range(24):
            S.avancer(autre, 60)
        self.assertEqual(S.exporter(self.c), S.exporter(autre))

    def test_export_import_json_puis_meme_suite(self):
        S.traumatisme(self.c, "A", "jambe_droite", "ecrasement", 700, "os", 0)
        S.infecter(self.c, "A", "champignon", 200, 0)
        clone = Partie()
        clone.vie["sante"] = S.exporter(self.c)
        json.dumps(clone.vie)
        self.assertEqual(S.avancer(self.c, 300), S.avancer(clone, 300))
        self.assertEqual(S.exporter(self.c), S.exporter(clone))

    def test_le_temps_absolu_ne_recule_pas(self):
        S.avancer(self.c, 10)
        with self.assertRaises(ValueError):
            S.traumatisme(self.c, "A", "bras_gauche", "contondant", 300, "os", 9)


class CausaliteEtMaladies(Base):
    def test_avc_etiologie_ischemie_mecanisme_et_hemiplegie_manifestation(self):
        n = S.avc_ischemique(self.c, "A", "moteur_gauche", 900, 0)
        chaine = S.chaine_causale(self.c, "A", n["id"])
        self.assertEqual(chaine["etiologie"], "avc_ischemique:thrombose")
        self.assertEqual(chaine["mecanisme"], "ischemie")
        self.assertIn("hemiplegie_droite", chaine["manifestations"])
        self.assertNotEqual(chaine["etiologie"], chaine["mecanisme"])

    def test_comorbidite_cardio_renale_aggrave_les_deux_fonctions(self):
        S.maladie(self.c, "A", "insuffisance_cardiaque", 700, 0)
        S.initialiser(self.c, "B")
        S.maladie(self.c, "B", "insuffisance_cardiaque", 700, 0)
        S.maladie(self.c, "B", "insuffisance_renale", 700, 0)
        self.assertIn("interaction_cardio_renale", S.interactions(self.c, "B"))
        self.assertLess(S.capacites(self.c, "B")["circulation"],
                        S.capacites(self.c, "A")["circulation"])

    def test_diabete_et_infection_ont_une_interaction_propre(self):
        S.maladie(self.c, "A", "diabete", 700, 0)
        S.infecter(self.c, "A", "bacterie", 300, 0)
        self.assertIn("diabete_infection", S.interactions(self.c, "A"))

    def test_classe_des_agents_generiques_n_est_pas_forcee_a_bacterie(self):
        self.assertEqual(S.AGENTS["virus"]["classe"], "virus")
        self.assertEqual(S.AGENTS["champignon"]["classe"], "champignon")

    def test_traumatisme_conserve_evenement_causal_et_mecanisme_distincts(self):
        l = S.traumatisme(self.c, "A", "bras_gauche", "tranchant", 500, "os", 0,
                          etiologie="collision_outil")
        chaine = S.chaine_causale(self.c, "A", l["id"])
        self.assertEqual(chaine["etiologie"], "collision_outil")
        self.assertEqual(chaine["mecanisme"], "tranchant")

    def test_infection_identifie_agent_comme_cause_pas_comme_simple_signe(self):
        i = S.infecter(self.c, "A", "salmonella", 300, 0, source="alimentation")
        chaine = S.chaine_causale(self.c, "A", i["id"])
        self.assertEqual(chaine["etiologie"], "infection:salmonella")
        self.assertEqual(chaine["origine"], "alimentation")
        self.assertEqual(chaine["mecanisme"], "proliferation_et_reaction_infectieuse")


class ExpositionsDoseEtVoie(Base):
    def test_symptomes_et_depression_respiratoire_dependent_de_la_dose(self):
        S.exposer(self.c, "A", "morphine", 0.2, "intraveineuse", 0)
        S.initialiser(self.c, "B")
        S.exposer(self.c, "B", "morphine", 1.2, "intraveineuse", 0)
        S.avancer(self.c, 5)
        self.assertLess(S.capacites(self.c, "B")["respiration"],
                        S.capacites(self.c, "A")["respiration"])
        self.assertIn("depression_respiratoire", S.signes(self.c, "B")["symptomes"])
        self.assertNotIn("depression_respiratoire", S.signes(self.c, "A")["symptomes"])

    def test_voie_orale_resorbe_plus_lentement_que_intraveineuse(self):
        oral = S.exposer(self.c, "A", "morphine", 1.0, "ingestion", 0)
        S.initialiser(self.c, "B")
        iv = S.exposer(self.c, "B", "morphine", 1.0, "intraveineuse", 0)
        S.avancer(self.c, 10)
        self.assertLess(oral["niveau"], iv["niveau"])
        self.assertLess(oral["dose_absorbee"], iv["dose_absorbee"])
        self.assertGreater(oral["reservoir"], 0)

    def test_inhalation_cumule_concentration_et_duree(self):
        courte = S.exposer(self.c, "A", "monoxyde_carbone", 400, "inhalation", 0, duree=30)
        S.initialiser(self.c, "B")
        longue = S.exposer(self.c, "B", "monoxyde_carbone", 400, "inhalation", 0, duree=60)
        S.avancer(self.c, 60)
        self.assertAlmostEqual(courte["dose_absorbee"], 0.6, places=6)
        self.assertAlmostEqual(longue["dose_absorbee"], 1.2, places=6)
        self.assertAlmostEqual(longue["dose_absorbee"], 2 * courte["dose_absorbee"], places=6)

    def test_decontamination_arrete_lapport_atmospherique_sans_laquer_tout(self):
        e = S.exposer(self.c, "A", "monoxyde_carbone", 400, "inhalation", 0, duree=120)
        S.avancer(self.c, 30)
        avant = e["dose_absorbee"]
        r = S.traiter(self.c, "A", e["id"], "decontamination", 30)
        self.assertTrue(r["applique"])
        S.avancer(self.c, 90)
        self.assertAlmostEqual(e["dose_absorbee"], avant, places=6)
        self.assertGreater(e["pic"], 0)

    def test_inhalation_de_cyanure_n_est_pas_un_bolus_instantane(self):
        e = S.exposer(self.c, "A", "cyanure", 10, "inhalation", 0, duree=10)
        S.avancer(self.c, 1)
        self.assertAlmostEqual(e["dose_absorbee"], 0.01, places=6)
        S.avancer(self.c, 9)
        self.assertAlmostEqual(e["dose_absorbee"], 0.10, places=6)

    def test_unites_et_references_dependent_de_la_voie(self):
        inhale = S.exposer(self.c, "A", "sarin", 10, "inhalation", 0, duree=1)
        S.initialiser(self.c, "B")
        cutane = S.exposer(self.c, "B", "sarin", 1, "cutanee", 0, partie="bras_gauche")
        self.assertEqual(inhale["unite"], "mg/m³")
        self.assertEqual(inhale["unite_reference"], "mg·min/m³")
        self.assertEqual(inhale["reference"], 100)
        self.assertEqual(cutane["unite"], "mg/kg")
        self.assertEqual(cutane["reference"], 1.0)

    def test_voies_et_expositions_invalides_sont_refusees(self):
        with self.assertRaises(ValueError):
            S.exposer(self.c, "A", "morphine", 1, "cutanee", 0)
        with self.assertRaises(ValueError):
            S.exposer(self.c, "A", "morphine", 0, "intraveineuse", 0)
        with self.assertRaises(ValueError):
            S.exposer(self.c, "A", "sarin", 1, "cutanee", 0)
        with self.assertRaises(ValueError):
            S.exposer(self.c, "A", "morphine", 1, "intraveineuse", 0, duree=0)

    def test_charbon_reduit_seulement_le_reservoir_digestif(self):
        e = S.exposer(self.c, "A", "paracetamol", 150, "ingestion", 0)
        avant = e["reservoir"]
        r = S.traiter(self.c, "A", e["id"], "charbon_active", 0, effet=1000)
        self.assertTrue(r["applique"])
        self.assertLess(e["reservoir"], avant)
        self.assertEqual(e["niveau"], 0)
        self.assertEqual(e["dose_absorbee"], 0)

    def test_charbon_tardif_ou_corrosif_est_refuse(self):
        e = S.exposer(self.c, "A", "paracetamol", 100, "ingestion", 0)
        S.avancer(self.c, 121)
        self.assertFalse(S.traiter(self.c, "A", e["id"], "charbon_active", 121)["applique"])
        S.initialiser(self.c, "B")
        c = S.exposer(self.c, "B", "caustique", 1, "ingestion", 121)
        self.assertFalse(S.traiter(self.c, "B", c["id"], "charbon_active", 121)["applique"])

    def test_naloxone_retablit_la_fonction_sans_eliminer_la_morphine(self):
        e = S.exposer(self.c, "A", "morphine", 1.2, "intraveineuse", 0)
        S.avancer(self.c, 5)
        avant_niveau = e["niveau"]
        avant_respiration = S.capacites(self.c, "A")["respiration"]
        r = S.traiter(self.c, "A", e["id"], "naloxone", 5, duree=120, effet=1000)
        self.assertTrue(r["applique"])
        self.assertEqual(r["nature"], "mecanistique")
        self.assertGreater(S.capacites(self.c, "A")["respiration"], avant_respiration)
        self.assertEqual(e["niveau"], avant_niveau)
        self.assertEqual(e["dose_absorbee"], 1.2)

    def test_acetylcysteine_precose_attenue_l_hepatotoxicite_differee(self):
        expositions = {}
        for nom in ("sans", "precoce", "tardive"):
            S.initialiser(self.c, nom)
            expositions[nom] = S.exposer(self.c, nom, "paracetamol", 200, "ingestion", 0)
        S.traiter(self.c, "precoce", expositions["precoce"]["id"], "n_acetylcysteine", 0)
        S.avancer(self.c, 600)
        S.traiter(self.c, "tardive", expositions["tardive"]["id"], "n_acetylcysteine", 600)
        S.avancer(self.c, 120)
        dommages = {}
        for nom in expositions:
            lesion = next(l for l in self.c.vie["sante"]["gens"][nom]["lesions"]
                          if l["partie"] == "foie")
            dommages[nom] = sum(t["vivant"] + t["necrose"] for t in lesion["tissus"].values())
        self.assertLess(dommages["precoce"], dommages["tardive"])
        self.assertAlmostEqual(dommages["sans"], dommages["tardive"])

    def test_fomepizole_protege_les_yeux_du_methanol(self):
        S.exposer(self.c, "A", "methanol", 1.0, "ingestion", 0)
        S.initialiser(self.c, "B")
        e = S.exposer(self.c, "B", "methanol", 1.0, "ingestion", 0)
        S.traiter(self.c, "B", e["id"], "fomepizole", 0, duree=720)
        S.avancer(self.c, 360)
        a = sum(t["vivant"] + t["necrose"] for l in self.p["lesions"] for t in l["tissus"].values())
        b_p = self.c.vie["sante"]["gens"]["B"]
        b = sum(t["vivant"] + t["necrose"] for l in b_p["lesions"] for t in l["tissus"].values())
        self.assertGreater(a, b)
        self.assertEqual({l["partie"] for l in self.p["lesions"]}, {"oeil_gauche", "oeil_droit"})

    def test_ethylene_glycol_cree_une_atteinte_renale_differee(self):
        S.exposer(self.c, "A", "ethylene_glycol", 1.0, "ingestion", 0)
        S.avancer(self.c, 359)
        self.assertEqual(self.p["lesions"], [])
        S.avancer(self.c, 1)
        self.assertEqual({l["partie"] for l in self.p["lesions"]}, {"rein_gauche", "rein_droit"})

    def test_phosgene_provoque_une_lesion_pulmonaire_retardee(self):
        S.exposer(self.c, "A", "phosgene", 30, "inhalation", 0, duree=60)
        S.avancer(self.c, 60)
        self.assertEqual(self.p["lesions"], [])
        S.avancer(self.c, 120)
        self.assertEqual({l["partie"] for l in self.p["lesions"]},
                         {"poumon_gauche", "poumon_droit"})

    def test_lesion_irritante_saggrave_avec_la_dose_cumulee(self):
        S.exposer(self.c, "A", "chlore", 60, "inhalation", 0, duree=60)
        S.avancer(self.c, 30)
        lesion = next(l for l in self.p["lesions"] if l["partie"] == "voies_respiratoires")
        avant = sum(t["vivant"] + t["necrose"] for t in lesion["tissus"].values())
        S.avancer(self.c, 30)
        apres = sum(t["vivant"] + t["necrose"] for t in lesion["tissus"].values())
        self.assertGreater(apres, avant)
        self.assertEqual(len([l for l in self.p["lesions"] if l["partie"] == "voies_respiratoires"]), 1)

    def test_oxygene_100_accelere_elimination_du_monoxyde(self):
        S.exposer(self.c, "A", "monoxyde_carbone", 400, "inhalation", 0, duree=30)
        S.initialiser(self.c, "B")
        e = S.exposer(self.c, "B", "monoxyde_carbone", 400, "inhalation", 0, duree=30)
        S.avancer(self.c, 30)
        self.assertTrue(S.traiter(self.c, "B", e["id"], "oxygene_100", 30, duree=120)["applique"])
        S.avancer(self.c, 60)
        a = self.c.vie["sante"]["gens"]["A"]["expositions"][0]
        self.assertLess(e["niveau"], a["niveau"])

    def test_pralidoxime_reactive_sans_eliminer_atropine_reste_symptomatique(self):
        e = S.exposer(self.c, "A", "sarin", 1, "cutanee", 0, partie="bras_gauche")
        r = S.traiter(self.c, "A", e["id"], "atropine", 0)
        self.assertEqual(r["nature"], "symptomatique")
        r = S.traiter(self.c, "A", e["id"], "pralidoxime", 0, duree=120)
        self.assertEqual(r["nature"], "mecanistique")
        S.initialiser(self.c, "B")
        temoin = S.exposer(self.c, "B", "sarin", 1, "cutanee", 0, partie="bras_gauche")
        S.avancer(self.c, 60)
        self.assertAlmostEqual(e["niveau"], temoin["niveau"])
        self.assertGreater(S.capacites(self.c, "A")["respiration"],
                           S.capacites(self.c, "B")["respiration"])


class IntoxicationsAlimentaires(Base):
    def test_toxine_preformee_n_est_pas_une_infection(self):
        e = S.exposer_aliment(self.c, "A", "enterotoxine_staphylococcique", 1.0, 0)
        self.assertEqual(e["categorie"], "exposition")
        self.assertEqual(self.p["infections"], [])
        S.avancer(self.c, 30)
        self.assertIn("vomissements", S.signes(self.c, "A")["symptomes"])
        self.assertFalse(S.traiter(self.c, "A", e["id"], "antibiotique", 30)["applique"])

    def test_salmonelle_est_un_agent_vivant_avec_incubation(self):
        i = S.exposer_aliment(self.c, "A", "salmonella", 300, 0)
        self.assertEqual(i["categorie"], "infection")
        self.assertEqual(self.p["expositions"], [])
        S.avancer(self.c, 1)
        self.assertNotIn("diarrhee", S.signes(self.c, "A")["symptomes"])
        S.avancer(self.c, 12 * 60 - 1)
        self.assertIn("diarrhee", S.signes(self.c, "A")["symptomes"])

    def test_stec_refuse_un_antibiotique_automatique(self):
        i = S.exposer_aliment(self.c, "A", "e_coli_stec", 300, 0)
        avant = i["charge"]
        r = S.traiter(self.c, "A", i["id"], "antibiotique", 0)
        self.assertFalse(r["applique"])
        self.assertIn("hémolytique", r["raison"])
        self.assertEqual(i["charge"], avant)
        self.assertIsNone(i["traitement"])

    def test_norovirus_n_a_pas_d_antimicrobien_generique_automatique(self):
        i = S.exposer_aliment(self.c, "A", "norovirus", 300, 0)
        self.assertFalse(S.traiter(self.c, "A", i["id"], "antiviral", 0)["applique"])
        self.assertFalse(S.traiter(self.c, "A", i["id"], "antibiotique", 0)["applique"])

    def test_rehydratation_reduit_le_signe_sans_supprimer_le_cholera(self):
        i = S.exposer_aliment(self.c, "A", "vibrio_cholerae", 400, 0)
        S.avancer(self.c, 12 * 60)
        avant = S.signes(self.c, "A")["symptomes"]["dehydratation"]
        charge = i["charge"]
        S.assistance(self.c, "A", "rehydratation", 12 * 60, duree=360, effet=1000)
        apres = S.signes(self.c, "A")["symptomes"]["dehydratation"]
        self.assertLess(apres, avant)
        self.assertEqual(i["charge"], charge)
        self.assertFalse(i["resolue"])


class InteractionsToxiquesEtMaladies(Base):
    def test_opioide_et_benzodiazepine_creent_une_depression_combinee(self):
        S.exposer(self.c, "A", "morphine", 0.5, "intraveineuse", 0)
        S.exposer(self.c, "A", "diazepam", 0.5, "intraveineuse", 0)
        S.avancer(self.c, 3)
        self.assertIn("synergie_depressants_snc", S.interactions(self.c, "A"))
        signes = S.signes(self.c, "A")
        self.assertIn("depression_respiratoire", signes["symptomes"])
        self.assertNotIn("depression_respiratoire_combinee", signes["symptomes"])

    def test_association_serotoninergique_cree_un_syndrome_nouveau(self):
        S.exposer(self.c, "A", "tramadol", 6, "ingestion", 0)
        S.exposer(self.c, "A", "sertraline", 10, "ingestion", 0)
        S.avancer(self.c, 30)
        self.assertIn("syndrome_serotoninergique_association", S.interactions(self.c, "A"))
        symptomes = S.signes(self.c, "A")["symptomes"]
        self.assertIn("syndrome_serotoninergique", symptomes)
        self.assertIn("clonus", symptomes)
        self.assertIn("hyperthermie", symptomes)

    def test_anticoagulant_et_ains_majorant_le_risque_hemorragique(self):
        S.exposer(self.c, "A", "warfarine", 0.1, "ingestion", 0)
        S.exposer(self.c, "A", "ibuprofene", 10, "ingestion", 0)
        S.avancer(self.c, 30)
        self.assertIn("anticoagulant_ains_ou_isrs", S.interactions(self.c, "A"))

    def test_vitamine_k_a_un_effet_differe_sur_la_warfarine(self):
        a = S.exposer(self.c, "A", "warfarine", 0.2, "ingestion", 0)
        S.initialiser(self.c, "B")
        S.exposer(self.c, "B", "warfarine", 0.2, "ingestion", 0)
        S.avancer(self.c, 30)
        self.assertTrue(S.traiter(self.c, "A", a["id"], "vitamine_k", 30, duree=600)["applique"])
        self.assertEqual(S._effets_contexte(self.p)["coagulation"],
                         S._effets_contexte(self.c.vie["sante"]["gens"]["B"])["coagulation"])
        S.avancer(self.c, 239)
        self.assertEqual(S._effets_contexte(self.p)["coagulation"],
                         S._effets_contexte(self.c.vie["sante"]["gens"]["B"])["coagulation"])
        S.avancer(self.c, 1)
        self.assertGreater(S._effets_contexte(self.p)["coagulation"],
                           S._effets_contexte(self.c.vie["sante"]["gens"]["B"])["coagulation"])

    def test_asthme_et_beta_bloquant_produisent_un_bronchospasme(self):
        S.maladie(self.c, "A", "asthme", 700, 0)
        S.exposer(self.c, "A", "propranolol", 1.0, "intraveineuse", 0)
        S.avancer(self.c, 1)
        self.assertIn("asthme_beta_bloquant", S.interactions(self.c, "A"))
        self.assertIn("bronchospasme", S.signes(self.c, "A")["symptomes"])

    def test_cocaine_et_alcool_interagissent_sans_fuite_etiologique_publique(self):
        S.exposer(self.c, "A", "cocaine", 2.0, "intraveineuse", 0)
        S.exposer(self.c, "A", "ethanol", 1.0, "ingestion", 0)
        S.avancer(self.c, 60)
        self.assertIn("cocaine_ethanol_cocaethylene", S.interactions(self.c, "A"))
        public = json.dumps(S.signes(self.c, "A"), ensure_ascii=False)
        self.assertNotIn("cocaine", public)
        self.assertNotIn("ethanol", public)
        self.assertNotIn("cardiotoxicite", public)

    def test_foie_et_coagulopathie_ont_une_interaction_propre(self):
        S.maladie(self.c, "A", "insuffisance_hepatique", 700, 0)
        S.maladie(self.c, "A", "coagulopathie", 600, 0)
        self.assertIn("coagulopathie_aggravee_par_foie", S.interactions(self.c, "A"))

    def test_ains_sur_insuffisance_renale_est_une_interaction(self):
        S.maladie(self.c, "A", "insuffisance_renale", 700, 0)
        S.exposer(self.c, "A", "ibuprofene", 10, "ingestion", 0)
        S.avancer(self.c, 30)
        self.assertIn("ains_sur_insuffisance_renale", S.interactions(self.c, "A"))

    def test_insuffisance_renale_ralentit_elimination_de_la_morphine(self):
        S.exposer(self.c, "A", "morphine", 1.0, "intraveineuse", 0)
        S.initialiser(self.c, "B")
        S.maladie(self.c, "B", "insuffisance_renale", 900, 0)
        e = S.exposer(self.c, "B", "morphine", 1.0, "intraveineuse", 0)
        S.avancer(self.c, 60)
        temoin = self.c.vie["sante"]["gens"]["A"]["expositions"][0]
        self.assertGreater(e["niveau"], temoin["niveau"])


class FonctionsAnatomiquesEtSupports(Base):
    def test_audition_depend_des_oreilles_et_de_laire_cerebrale(self):
        S.traumatisme(self.c, "A", "oreille_gauche", "contondant", 1000, "organe", 0)
        self.assertEqual(S.capacites(self.c, "A")["audition"], 500)
        S.traumatisme(self.c, "A", "oreille_droite", "contondant", 1000, "organe", 0)
        self.assertEqual(S.capacites(self.c, "A")["audition"], 0)
        S.initialiser(self.c, "B")
        S.neurologique(self.c, "B", "necrose", 0, region="auditif", gravite=1000)
        self.assertEqual(S.capacites(self.c, "B")["audition"], 0)

    def test_digestion_depend_de_deux_organes_distincts(self):
        S.traumatisme(self.c, "A", "estomac", "contondant", 1000, "organe", 0)
        self.assertEqual(S.capacites(self.c, "A")["digestion"], 500)
        S.traumatisme(self.c, "A", "intestin", "contondant", 1000, "organe", 0)
        self.assertEqual(S.capacites(self.c, "A")["digestion"], 0)

    def test_amputation_des_gonades_supprime_la_capacite_reproductive(self):
        self.assertEqual(S.capacites(self.c, "A")["reproduction"], 1000)
        S.amputer(self.c, "A", "gonades", 0, etiologie="traumatisme")
        self.assertEqual(S.capacites(self.c, "A")["reproduction"], 0)
        self.assertIn("gonades", self.p["amputations"])

    def test_lesion_nerveuse_agit_sans_fracture_ni_dommage_tissulaire(self):
        S.lesion_nerveuse(self.c, "A", "bras_gauche", 1000, 0)
        S.lesion_nerveuse(self.c, "A", "main_gauche", 1000, 0)
        self.assertEqual(S.capacites(self.c, "A")["prehension_gauche"], 0)
        self.assertEqual(S.capacites(self.c, "A")["prehension_droite"], 1000)
        self.assertEqual(self.p["lesions"], [])

    def test_prothese_restaure_une_fonction_sans_effacer_l_amputation(self):
        S.amputer(self.c, "A", "jambe_gauche", 0)
        self.assertEqual(S.capacites(self.c, "A")["mobilite"], 500)
        S.prothese(self.c, "A", "jambe_gauche", 0, efficacite=800)
        self.assertEqual(S.capacites(self.c, "A")["mobilite"], 850)
        self.assertIn("jambe_gauche", self.p["amputations"])

    def test_prothese_exige_une_amputation_et_une_partie_compatible(self):
        with self.assertRaises(ValueError):
            S.prothese(self.c, "A", "jambe_gauche", 0)
        with self.assertRaises(ValueError):
            S.prothese(self.c, "A", "foie", 0)

    def test_microgravite_atrophie_sans_modifier_la_nutrition(self):
        nutrition = self.p["nutrition"]
        S.regler_milieu(self.c, "A", 0, gravite=0)
        S.avancer(self.c, 10 * S.JOUR)
        self.assertGreater(self.p["atrophies"]["jambe_gauche"], 0)
        self.assertLess(S.capacites(self.c, "A")["mobilite"], 1000)
        self.assertEqual(self.p["nutrition"], nutrition)

    def test_confinement_augmente_le_stress_sans_double_peine_alimentaire(self):
        nutrition = self.p["nutrition"]
        S.regler_milieu(self.c, "A", 0, confinement=1000)
        S.avancer(self.c, 2 * S.JOUR)
        self.assertGreater(self.p["stress"], 0)
        self.assertEqual(self.p["nutrition"], nutrition)

    def test_ventilation_supplee_la_commande_sans_guerir_l_ischemie(self):
        n = S.neurologique(self.c, "A", "ischemie", 0, region="tronc_cerebral", gravite=900)
        self.assertEqual(S.capacites(self.c, "A")["respiration"], 100)
        S.assistance(self.c, "A", "respiratoire", 0, effet=900)
        self.assertEqual(S.capacites(self.c, "A")["respiration"], 900)
        self.assertTrue(n["actif"])
        self.assertTrue(S.arreter_assistance(self.c, "A", "respiratoire", 0))
        self.assertEqual(S.capacites(self.c, "A")["respiration"], 100)

    def test_assistance_circulatoire_maintient_temporairement_la_fonction(self):
        S.traumatisme(self.c, "A", "coeur", "contondant", 1000, "organe", 0)
        S.traumatisme(self.c, "A", "coeur", "contondant", 1000, "organe", 0)
        S.assistance(self.c, "A", "circulatoire", 0, duree=60, effet=800)
        S.avancer(self.c, 1)
        self.assertFalse(self.p["decede"])
        self.assertGreater(S.capacites(self.c, "A")["circulation"], 0)
        S.arreter_assistance(self.c, "A", "circulatoire", 1)
        S.avancer(self.c, 1)
        self.assertTrue(self.p["decede"])
        self.assertEqual(self.p["cause"], "destruction cardiaque")

    def test_rehydratation_soutient_la_circulation_sans_arreter_le_saignement(self):
        S.traumatisme(self.c, "A", "thorax", "tranchant", 500, "organe", 0)
        S.avancer(self.c, 10)
        avant_cap = S.capacites(self.c, "A")["circulation"]
        avant_debit = S.debit_sanguin(self.c, "A")
        avant_sang = self.p["sang_ml"]
        S.assistance(self.c, "A", "rehydratation", 10, duree=60, effet=1000)
        self.assertGreater(S.capacites(self.c, "A")["circulation"], avant_cap)
        self.assertEqual(S.debit_sanguin(self.c, "A"), avant_debit)
        self.assertEqual(self.p["sang_ml"], avant_sang)


class ConfidentialiteEtDiagnostic(Base):
    def test_suspicion_medicale_ne_devient_pas_une_confirmation(self):
        l = S.traumatisme(self.c, "A", "thorax", "contondant", 600, "organe", 0)
        self.assertFalse(S.diagnostiquer(self.c, "A", l["id"], 0, competence=0, materiel=0))
        medical = S.resume(self.c, "A", canal="medical")
        self.assertEqual(len(medical["diagnostics"]), 1)
        dossier = medical["diagnostics"][0]
        self.assertFalse(dossier["confirme"])
        self.assertIn("suspicion", dossier)
        self.assertNotIn("details", dossier)
        self.assertEqual(S.resume(self.c, "A")["diagnostics"], [])

    def test_commandement_depend_du_consentement_et_de_l_ethique(self):
        m = S.maladie(self.c, "A", "diabete", 500, 0)
        S.diagnostiquer(self.c, "A", m["id"], 0, competence=1000, materiel=1000)
        self.assertEqual(S.resume(self.c, "A", canal="commandement")["diagnostics"], [])
        S.regler_confidentialite(self.c, ethique_commandement=0, ethique_equipage=0)
        self.assertEqual(len(S.resume(self.c, "A", canal="commandement")["diagnostics"]), 1)
        S.regler_confidentialite(self.c, automatise=True)
        self.assertEqual(S.resume(self.c, "A", canal="commandement")["diagnostics"], [])
        S.consentir(self.c, "A", "commandement")
        self.assertEqual(len(S.resume(self.c, "A", canal="commandement")["diagnostics"]), 1)

    def test_patient_et_public_n_ont_pas_les_memes_droits(self):
        m = S.maladie(self.c, "A", "asthme", 500, 0)
        S.diagnostiquer(self.c, "A", m["id"], 0, competence=1000, materiel=1000)
        self.assertEqual(len(S.resume(self.c, "A", canal="patient")["diagnostics"]), 1)
        self.assertEqual(S.resume(self.c, "A", canal="public")["diagnostics"], [])
        S.consentir(self.c, "A", "public")
        self.assertEqual(len(S.resume(self.c, "A", canal="public")["diagnostics"]), 1)

    def test_cyberattaque_ne_divulgue_que_les_diagnostics_enregistres(self):
        l = S.traumatisme(self.c, "A", "bras_gauche", "tranchant", 600, "os", 0)
        S.infecter(self.c, "A", "bacterie", 300, 0)
        S.diagnostiquer(self.c, "A", l["id"], 0, competence=1000, materiel=1000)
        S.regler_confidentialite(self.c, automatise=True, securite=0)
        self.assertTrue(S.attaque_informatique(self.c, 0, 1000, duree=60))
        fuite = json.dumps(S.resume(self.c, "A", canal="externe"), ensure_ascii=False)
        self.assertIn("tranchant", fuite)
        self.assertNotIn("bacterie", fuite)
        apres = S.resume(self.c, "A", canal="externe", minute=61)
        self.assertEqual(apres["diagnostics"], [])

    def test_cyberattaque_nulle_echoue_et_canal_inconnu_est_refuse(self):
        S.regler_confidentialite(self.c, securite=1000, automatise=False)
        self.assertFalse(S.attaque_informatique(self.c, 0, 0))
        with self.assertRaises(ValueError):
            S.resume(self.c, "A", canal="inconnu")


class PersistanceToxicologique(Base):
    def test_bloc_et_minutes_isolees_restent_identiques_avec_expositions(self):
        autre = Partie()
        for c in (self.c, autre):
            S.initialiser(c, "A")
            S.maladie(c, "A", "insuffisance_renale", 700, 0)
            S.exposer(c, "A", "morphine", 0.8, "intraveineuse", 0)
            S.exposer(c, "A", "paracetamol", 200, "ingestion", 0)
            S.assistance(c, "A", "rehydratation", 0, duree=600)
        S.avancer(self.c, 360)
        for _ in range(360):
            S.avancer(autre, 1)
        self.assertEqual(S.exporter(self.c), S.exporter(autre))

    def test_export_import_poursuit_les_effets_toxiques_retardes(self):
        S.exposer(self.c, "A", "phosgene", 30, "inhalation", 0, duree=60)
        S.avancer(self.c, 60)
        clone = Partie()
        clone.vie["sante"] = S.exporter(self.c)
        json.dumps(clone.vie)
        self.assertEqual(S.avancer(self.c, 120), S.avancer(clone, 120))
        self.assertEqual(S.exporter(self.c), S.exporter(clone))


if __name__ == "__main__":
    unittest.main()
