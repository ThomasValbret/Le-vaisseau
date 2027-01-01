"""Des preuves aux réactions individuelles, puis à une confidence éventuelle."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from chantier import biographies as BIO, dossiers, histoire, horloge, identifiants as IDS
from chantier import interface, passes as PAS, personnalites as PN, personnel, personnes as PE
from chantier import quarts, temoignages as TEM, vie
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit


def episodes(fiche):
    return [s for _, s in PN.souvenirs(fiche)]


class Biographies(unittest.TestCase):
    def test_deux_lectures_de_la_meme_penurie_sans_implication_inventee(self):
        c = Carriere(10)
        fait = histoire.fait(c.monde, 3)
        self.assertEqual((fait["type"], fait["f"]), ("penurie", "Vénus"))
        lectures = []
        for n in ("Pavel", "Lin"):
            f = c.equipage[n]
            s = next(x for x in episodes(f) if x["source"]["reference"] == "monde:3")
            self.assertEqual(s["genre"], "etudie")
            self.assertEqual(s["source"]["extrait"], histoire.texte(c.monde, fait))
            self.assertEqual((s["source"]["ecole"], s["annee"]), dossiers.promotion(c, n, f))
            self.assertLess(histoire.annee(fait["mois"]), s["annee"])
            self.assertNotIn(s["lecture"], interface.ecran_dossier(c, n))
            lectures.append(s["lecture"])
        self.assertNotEqual(*lectures)
        self.assertNotIn("monde:3", [s["source"]["reference"] for s in episodes(c.equipage["Maud"])])
        self.assertEqual(TEM.documents_prives(c, "confidences"), [])
        self.assertEqual(c.equipage, Carriere(10).equipage)

    def test_aucun_cours_secret_futur_prenatal_ou_apres_la_promotion(self):
        c = Carriere("parole")
        f = c.equipage["Maud"]
        for n in c.monde["faits"]:
            n["secret"] = True
        f[PN.CLE]["influences"].clear()
        for annee in (f["naissance"] - 1, f["naissance"] + 20, c.annee() + 1):
            n = histoire.ajouter(c.monde, "accident", "ONU")
            n["mois"] = histoire.rang(annee)
        c.societe["depart"] = len(c.monde["faits"])
        with patch.object(histoire, "tirage", return_value=0):
            BIO.formation_initiale(c)
        self.assertFalse(episodes(f))
        self.assertFalse(episodes(Carriere.importer(c.exporter()).equipage["Maud"]))

    def test_aucun_plafond_de_cas_et_pas_de_redoublement(self):
        c = Carriere("parole")
        f = c.equipage["Maud"]
        refs = set()
        for i in range(35):
            n = histoire.ajouter(c.monde, "accident", "Mars")
            n["mois"] = i
            refs.add(f"monde:{n['id']}")
        c.societe["depart"] = len(c.monde["faits"])
        with patch.object(histoire, "tirage", return_value=0):
            BIO.formation_initiale(c)
            avant = deepcopy(f)
            BIO.formation_initiale(c)
        self.assertEqual(avant, f)
        self.assertTrue(refs.issubset({s["source"]["reference"] for s in episodes(f)}))

    def test_transmission_professionnelle_apres_travail_et_sans_relecture_du_monde(self):
        c = Carriere("parole")
        maud, jun = c.equipage["Maud"], c.equipage["Jun"]
        lecon = episodes(maud)[0]
        self.assertFalse(episodes(jun))
        c.monde["faits"][0]["f"] = "ONU"
        vie._former(c)
        acquis = episodes(jun)[0]
        self.assertEqual(acquis["genre"], "rapporte")
        self.assertEqual(acquis["source"]["formateur"], maud["personne_id"])
        self.assertEqual(acquis["source"]["extrait"], lecon["source"]["extrait"])
        self.assertNotIn(lecon["lecture"], acquis["texte"])
        self.assertNotIn(acquis["texte"], interface.ecran_dossier(c, "Jun"))
        self.assertFalse(TEM.documents_prives(c, "confidences"))
        self.assertFalse(episodes(c.equipage["Lin"]))
        c.succeder("Jun", "retraite")
        r = Carriere.importer(c.exporter())
        self.assertEqual(episodes(r.capitaine), [acquis])
        self.assertIn(acquis["texte"], TEM.documents_prives(r, "confidences")[0]["donnees"]["texte"])
        self.assertFalse(TEM.documents_prives(Carriere("parole"), "confidences"))

    def test_eloignement_et_incapacite_ne_produisent_pas_un_entretien(self):
        c = Carriere("parole")
        quarts.activer(c)
        q = c.vie["quarts"]["gens"]
        q["Jun"]["case"] = [-5, -5, -5]
        vie._former(c)
        self.assertFalse(episodes(c.equipage["Jun"]))
        c.vie["sante"]["gens"]["Maud"]["hors_bord"] = True
        self.assertIsNone(PE.decouvrir(c, "Maud", "parcours"))
        self.assertFalse(TEM.documents_prives(c, "confidences"))

    def test_experience_relationnelle_change_un_avis_et_survit_a_la_releve(self):
        c = Carriere("parole")
        f = c.equipage["Maud"]
        avant = PAS._tient(c, "Maud")[0]["secourir"]
        dossier = c.dossier("Maud")
        ancien = deepcopy(c.capitaine[PN.CLE])
        vie.lier(c, "Maud", "Jun", vie.AMIS, "moteurs")
        s = episodes(f)[-1]
        self.assertEqual(s["genre"], "vecu")
        self.assertEqual(s["date"], horloge.instant(c))
        self.assertEqual(s["source"]["autre"], IDS.personne(c, "Jun"))
        self.assertGreater(PAS._tient(c, "Maud")[0]["secourir"], avant)
        self.assertEqual(c.dossier("Maud"), dossier)
        apres = deepcopy(f[PN.CLE])
        c.succeder("Maud", "retraite")
        c.passer(1)
        r = Carriere.importer(c.exporter())
        self.assertEqual(r.capitaine[PN.CLE], apres)
        self.assertEqual(r.anciens[-1][PN.CLE], ancien)
        self.assertNotIn(s["lecture"], interface.ecran_dossier(r, "Jun"))

    def test_consensus_possible_sans_obligation_de_plaider(self):
        c = Carriere("parole")
        choix = [{"texte": "Recevoir", "pour": {"gain": 1}}, {"texte": "Refuser"}]
        with patch.object(PAS, "histoires", return_value=["dette"]):
            self.assertEqual({PAS.avis(c, n, choix)[0] for n in c.equipage}, {0})
        self.assertFalse(TEM.documents_prives(c, "confidences"))

    def test_diplome_a_terre_et_non_simple_inscription(self):
        c = Carriere("parole")
        personnel.former(c, "secourisme", "place", "Maud")
        a = c.perso["absents"]["Maud"]
        avant = deepcopy(episodes(a["fiche"]))
        c.jour = a["retour"] - 1
        personnel.journee(c)
        self.assertEqual(episodes(a["fiche"]), avant)
        c.jour += 1
        personnel.journee(c)
        personnel.journee(c)
        personnel.rappeler(c, "Maud")
        s = episodes(c.equipage["Maud"])
        self.assertEqual(s[:-1], avant)
        self.assertEqual(s[-1]["source"], {"reference": "diplome:secourisme", "mode": "place", "lieu": "Terre"})
        self.assertEqual(s[-1]["date"], horloge.instant(c))

    def test_confidence_figee_privee_et_non_copiee_sur_une_recrue(self):
        c = Carriere(10)
        f = c.equipage["Lin"]
        self.assertIsNone(PE.decouvrir(c, "Lin", "parcours", "Maud", observation_officier=True))
        horloge_avant = horloge.instant(c)
        texte = PE.decouvrir(c, "Lin", "parcours")
        self.assertIn(episodes(f)[0]["lecture"], texte)
        docs = TEM.documents_prives(c, "confidences")
        self.assertEqual(docs[0]["date"], horloge_avant)
        self.assertIn(f["personne_id"], docs[0]["reference"])
        avant = interface.ecran_dossier(c, "Lin")
        episodes(f)[0]["lecture"] = "Avis ultérieur privé"
        self.assertEqual(interface.ecran_dossier(c, "Lin"), avant)
        self.assertIn(texte, avant)
        self.assertEqual(TEM.documents_prives(c, "confidences"), docs)
        autre = c.embaucher("Lin", f)
        self.assertNotIn(texte, interface.ecran_dossier(c, autre))
        self.assertNotEqual(IDS.personne(c, "Lin"), IDS.personne(c, autre))
        self.assertIsNone(PE.decouvrir(c, "Lin", "parcours"))
        c.succeder("Tomas", "retraite")
        r = Carriere.importer(c.exporter())
        self.assertNotIn(texte, interface.ecran_dossier(r, "Lin"))
        self.assertFalse(TEM.documents_prives(r, "confidences"))
        self.assertNotIn("Avis ultérieur privé", interface.ecran_dossier(r, "Lin"))

    def test_demande_personnelle_et_reponse_ne_changent_pas_de_titulaire(self):
        c = Carriere("parole")
        with patch.object(PAS, "histoires", lambda c, n: ["dette"] if n == "Maud" else []):
            PAS.journee(c)
        self.assertTrue(PAS.demandes(c))
        r = Carriere.importer(c.exporter())
        PAS.repondre(c, "Maud", "dette", True)
        s = episodes(c.equipage["Maud"])[-1]
        self.assertEqual(s["source"]["commandant"], IDS.personne(c))
        self.assertTrue(s["source"]["accord"])
        r.succeder("Tomas", "retraite")
        r = Carriere.importer(r.exporter())
        self.assertFalse(PAS.demandes(r))
        self.assertFalse(PAS.connues(r, "Maud"))
        with self.assertRaises(Interdit):
            PAS.repondre(r, "Maud", "dette", True)

    def test_filiation_ou_simple_assertion_sans_piece_ne_suffisent_pas(self):
        c = Carriere(10)
        avant = deepcopy(c.equipage)
        TEM.observer(c, IDS.personne(c, "Lin"), "enfant-inconnu", "geste_familial",
                     libelle="Aide", signal="accompagnement", perception="présence",
                     interpretation="aide", certitude=1, fondement="familles:absent")
        self.assertEqual(c.equipage, avant)
        self.assertFalse(TEM.vue_connaissances(c))
