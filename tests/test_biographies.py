"""Des preuves aux réactions individuelles, puis à une confidence éventuelle."""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from chantier import biographies as BIO, dossiers, histoire, horloge, identifiants as IDS
from chantier import interface, passes as PAS, personnalites as PN, personnel, personnes as PE
from chantier import psyche, quarts, temoignages as TEM, vie
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from societe import ames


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
        with self.assertRaises(Interdit):
            PE.convoquer(c, "Maud")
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

    def test_deux_foyers_ne_prouvent_ni_trajet_ni_changement_de_conviction(self):
        c = Carriere("parole")
        valeurs = deepcopy(c.capitaine[PN.CLE]["valeurs"])
        personnel.loger(c, "chambre")
        personnel.rendre(c)
        # Seconde escale préparée. La trajectoire elle-même n'est pas testée.
        c.lieu = "Mars"
        personnel.loger(c, "chambre")
        r = Carriere.importer(c.exporter())
        lieux = [s["source"] for s in episodes(r.capitaine) if s["source"]["reference"] == "foyer"]
        self.assertEqual([x["lieu"] for x in lieux], ["Terre", "Mars"])
        self.assertEqual(lieux[-1]["precedent"], "Terre")
        self.assertEqual(valeurs, r.capitaine[PN.CLE]["valeurs"])
        self.assertFalse(TEM.documents_prives(r, "confidences"))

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

    def test_dossier_sans_libelle_apres_releve(self):
        c = Carriere(10)
        sujets = ("parcours", "valeurs", "dispositions", "traits")
        for sujet in sujets:
            self.assertTrue(PE.decouvrir(c, "Lin", sujet))
        fiche = c.equipage["Lin"]
        for d in fiche["decouvert"]:
            del d["destinataire"]  # le libellé a disparu, l'identité est intacte
        c = Carriere.importer(json.loads(json.dumps(c.exporter())))
        citations = dossiers.lisible(c, "Lin")["decouvert"]
        self.assertEqual([x["sujet"] for x in citations], list(sujets))
        self.assertTrue(TEM.documents_prives(c, "confidences"))
        avant = deepcopy(c.equipage["Lin"]["decouvert"])
        c.succeder("Tomas", "retraite")
        r = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertFalse(TEM.documents_prives(r, "confidences"))
        self.assertFalse(dossiers.lisible(r, "Lin")["decouvert"])
        for x in citations:
            self.assertNotIn(x["texte"], interface.ecran_dossier(r, "Lin"))
        self.assertEqual(r.equipage["Lin"]["decouvert"], avant)

    def test_confidences_non_attribuees_et_dossier_institutionnel(self):
        c = Carriere(10)
        for sujet in ("parcours", "dispositions", "valeurs", "sante"):
            self.assertTrue(PE.decouvrir(c, "Lin", sujet))
        self.assertTrue(PE.decouvrir(c, "Lin", "traits", "Maud", observation_officier=True))
        for d in c.equipage["Lin"]["decouvert"]:
            del d["destinataire"], d["destinataire_id"]
        public = PE.decouvrir(c, "Lin", "constitution")
        self.assertTrue(public)
        c.succeder("Tomas", "retraite")
        r = Carriere.importer(json.loads(json.dumps(c.exporter())))
        avant = deepcopy(r.equipage["Lin"]["decouvert"])
        self.assertEqual([d["texte"] for d in dossiers.lisible(r, "Lin")["decouvert"]], [public])
        self.assertEqual(r.equipage["Lin"]["decouvert"], avant)
        self.assertFalse(TEM.documents_prives(r, "confidences"))

    def test_tous_les_sujets_d_entretien_avec_et_sans_adresse(self):
        c = Carriere(10)
        prives = [s for s in PE.SUJETS if s != "constitution"]
        for sujet in prives:
            self.assertTrue(PE.decouvrir(c, "Lin", sujet), sujet)
        self.assertTrue(PE.decouvrir(c, "Lin", "constitution"))
        for retraits in ((), ("destinataire",), ("destinataire", "destinataire_id"), ("destinataire_id",)):
            with self.subTest(retraits=retraits):
                partie = json.loads(json.dumps(c.exporter()))
                lignes = partie["equipage"]["Lin"]["decouvert"]
                for d in lignes:
                    if d["sujet"] in prives:
                        for champ in retraits:
                            del d[champ]
                avant = deepcopy(lignes)
                r = Carriere.importer(partie)
                attendus = [] if "destinataire_id" in retraits else prives
                self.assertEqual([d["sujet"] for d in PE.decouvertes(r, r.equipage["Lin"])],
                                 attendus + ["constitution"])
                # L'archive des pièces garde ses propres remises attestées.
                self.assertTrue(TEM.documents_prives(r, "confidences"))
                r.succeder("Tomas", "retraite")
                r = Carriere.importer(json.loads(json.dumps(r.exporter())))
                self.assertEqual([d["sujet"] for d in dossiers.lisible(r, "Lin")["decouvert"]],
                                 ["constitution"])
                self.assertFalse(TEM.documents_prives(r, "confidences"))
                self.assertEqual(r.equipage["Lin"]["decouvert"], avant)

    def test_un_ancien_nom_seul_ne_prouve_pas_la_remise(self):
        c = Carriere(10)
        self.assertTrue(PE.decouvrir(c, "Lin", "traits"))
        partie = json.loads(json.dumps(c.exporter()))
        del partie["capitaine"]["personne_id"]
        ligne, = partie["equipage"]["Lin"]["decouvert"]
        del ligne["destinataire_id"]
        avant = deepcopy(ligne)
        r = Carriere.importer(partie)
        self.assertFalse(dossiers.lisible(r, "Lin")["decouvert"])
        self.assertEqual(r.equipage["Lin"]["decouvert"], [avant])

    def test_origines_publiques_et_observation_privee(self):
        c = Carriere(10)
        self.assertTrue(PE.decouvrir(c, "Lin", "religion", "Maud"))
        self.assertTrue(PE.decouvrir(c, "Lin", "contact", "Maud", observation_officier=True))
        # Forme historique de la découverte publique dans interventions._sauver.
        c.equipage["Lin"]["decouvert"].append(
            {"sujet": "talent", "cle": "genie", "texte": "Un génie, quand tout est perdu.",
             "par": "vous", "jour": c.jour})
        c.succeder("Tomas", "retraite")
        r = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual([d["sujet"] for d in dossiers.lisible(r, "Lin")["decouvert"]],
                         ["religion", "talent"])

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


class Vol(unittest.TestCase):
    def test_tolerance_sans_titre_puis_formation_effective_et_releve(self):
        c = Carriere(3)
        n = next(n for n, f in c.equipage.items() if f["vol"] == "spatial")
        for nom, f in c.equipage.items():
            self.assertNotIn(PE.FORMATION_G[f["vol"]][0], interface.ecran_dossier(c, nom))
        PE.entrainer(c, [n], "spatial")
        PE.journee(c)
        PE.cesser(c, n)
        self.assertNotIn("Vol spatial", interface.ecran_dossier(c, n))
        PE.entrainer(c, [n], "spatial")
        for _ in range(PE.JOURS_ENTRAINEMENT["spatial"] - 1):
            c.jour += 1
            PE.journee(c)
        r = Carriere.importer(c.exporter())
        f = r.equipage[n]
        self.assertNotIn("Vol spatial", interface.ecran_dossier(r, n))
        autre = r.embaucher(n, f)
        self.assertNotIn("entraine", r.equipage[autre])
        r.jour += 1
        PE.journee(r)
        acte = f["service"]["formation_vol"]
        self.assertEqual(acte, {"personne_id": f["personne_id"], "date": horloge.instant(r), "type": "spatial"})
        self.assertIn("Vol spatial", interface.ecran_dossier(r, n))
        self.assertNotIn("Vol spatial", interface.ecran_dossier(r, autre))
        self.assertIsNone(PE.formation_vol(dict(f, personne_id=IDS.personne(r, autre))))
        r.succeder(n, "relève")
        self.assertIn("Vol spatial", interface.ecran_dossier(Carriere.importer(r.exporter())))

    def test_absence_ne_valide_pas_la_derniere_journee(self):
        c = Carriere(3)
        quarts.activer(c)
        PE.entrainer(c, ["Maud"], "spatial")
        f = c.equipage["Maud"]
        f["entraine"]["reste"] = 1
        corps = c.vie["sante"]["gens"]["Maud"]
        corps["hors_bord"] = True
        PE.journee(c)
        self.assertEqual(f["entraine"]["reste"], 1)
        self.assertIsNone(PE.formation_vol(f))
        corps["hors_bord"] = False
        PE.journee(c)
        self.assertEqual(PE.formation_vol(f), "spatial")


class PersonnalitesExterieures(unittest.TestCase):
    def test_souvenirs_sans_plafond_et_annuaire_sans_vie_privee(self):
        c = Carriere("parole")
        o, org = next((o, e) for o, e in c.societe["orgs"].items() if e["dirigeant"])
        ident = org["dirigeant"]
        p = c.societe["ames"][ident]
        commandes = [f"personnalite {ident}", f"personnalites {p['lieu']}",
                     f"organisation {ident}", f"organisation {o}"]
        def terminal():
            return [interface.executer(c, cmd)[1] for cmd in commandes]
        avant = terminal()
        self.assertTrue(all(p["nom"] in texte for texte in avant))
        vecu = deepcopy(p["vecu"])
        for i in range(12):
            ames.vivre(p, c.monde["mois"], f"témoignage privé {i}")
        p["valeurs"] = {k: -v for k, v in org["culture"].items()}
        p["directions"] = ["ambition privée"]
        p["traits"].update(empathie=99, orgueil=1)
        p["fortune"] += 37
        self.assertEqual(terminal(), avant)
        r = Carriere.importer(c.exporter())
        self.assertEqual(r.societe["ames"][ident]["vecu"],
                         vecu + [[c.monde["mois"], f"témoignage privé {i}"] for i in range(12)])
        self.assertFalse(TEM.documents_prives(r, "confidences"))


class Courrier(unittest.TestCase):
    def setUp(self):
        self.c = c = Carriere("date")
        self.g = PAS._gens(c, "Maud")
        self.g.update(dates={"naissance": c.jour}, histoires=["naissance"])
        self.adresse = TEM.adresse_personnelle(c, "Maud")

    def test_sans_nouvelles_meme_en_mission_puis_remise_tardive_et_releve(self):
        c = self.c
        psyche.regler_courrier(c, "aucun")
        avant = deepcopy((c.equipage["Maud"], c.journal, PAS.connues(c, "Maud")))
        autre = Carriere.importer(c.exporter())
        autre.mission = {"contenu": {}, "jours": 1, "duree": 5}
        for monde in (c, autre):
            e = PAS._gens(monde, "Maud")
            PAS._echeances(monde, "Maud", e)
            self.assertEqual((monde.equipage["Maud"], monde.journal, PAS.connues(monde, "Maud")), avant)
            self.assertEqual(TEM._lire(monde)["faits"][-1]["nature"], "naissance")
            self.assertFalse(TEM.documents(monde, "courrier", self.adresse))
            self.assertNotIn("naissance", PAS.histoires(monde, "Maud"))
        self.assertEqual(TEM._lire(c)["faits"][-1], TEM._lire(autre)["faits"][-1])
        c.passer(2)
        c = Carriere.importer(c.exporter())
        self.assertFalse(TEM.documents(c, "courrier", self.adresse))
        psyche.regler_courrier(c, "jour")
        c.passer(1)
        doc, = TEM.documents(c, "courrier", self.adresse)
        s = episodes(c.equipage["Maud"])[-1]
        self.assertEqual((doc["date"], doc["donnees"]["emission"]), (3 * horloge.JOUR, 0))
        self.assertEqual((s["genre"], s["date"], s["source"]["reference"]),
                         ("rapporte", doc["date"], doc["reference"]))
        self.assertFalse(TEM.vue_consultation(c, "courrier")["pieces"])
        self.assertFalse(PAS.connues(c, "Maud"))
        self.assertNotIn(doc["donnees"]["texte"], str(c.journal))
        c.succeder("Maud", "relève")
        c = Carriere.importer(c.exporter())
        self.assertEqual(PAS.remettre_courrier(c, "Maud"), 0)
        self.assertEqual(TEM.documents_prives(c, "courrier"), [doc])
        self.assertIn(doc["donnees"]["texte"], str(TEM.vue_consultation(c, "courrier", a=1)["contenu"]))
        self.assertEqual(episodes(c.capitaine)[-1], s)
        c.succeder("Tomas", "relève")
        self.assertFalse(TEM.documents_prives(c, "courrier"))

    def test_bonne_adresse_liaison_conscience_et_date_du_pas(self):
        c = self.c
        self.g.update(dates={"parent_malade": c.jour}, histoires=["parent_malade"])
        PAS._echeances(c, "Maud", self.g)
        psyche.regler_courrier(c, "jour")
        self.assertEqual(PAS.remettre_courrier(c, "Maud"), 0)
        c.jour += 1
        with patch.dict(c.equipage["Maud"], personne_id="homonyme"):
            self.assertEqual(PAS.remettre_courrier(c, "Maud"), 0)
        with patch.object(c.vaisseau, "nombre", return_value=0):
            self.assertEqual(PAS.remettre_courrier(c, "Maud"), 0)
        quarts.activer(c)
        with patch.dict(c.vie["sante"]["gens"]["Maud"], decede=True):
            self.assertEqual(PAS.remettre_courrier(c, "Maud"), 0)
        with patch.object(BIO.sante, "signes", return_value={"etat": "inconscient"}):
            self.assertEqual(PAS.remettre_courrier(c, "Maud"), 0)
        self.assertFalse(TEM.documents(c, "courrier", self.adresse))
        moral = psyche._esprit(c, "Maud")["equilibre"]
        date = horloge.instant(c) + 7
        with patch.object(horloge, "instant_du_pas", return_value=date):
            self.assertEqual(PAS.remettre_courrier(c, "Maud"), 1)
            self.assertEqual(PAS.remettre_courrier(c, "Maud"), 0)
        doc, = TEM.documents(c, "courrier", self.adresse)
        self.assertEqual((doc["nature"], doc["date"]), ("deces_parent", date))
        self.assertLess(psyche._esprit(c, "Maud")["equilibre"], moral)
        self.assertNotIn("adieu", episodes(c.equipage["Maud"])[-1]["texte"])

    def test_promesse_constatee_sans_prejuger_de_la_naissance(self):
        c = self.c
        PAS._etat(c)["promesses"].append({"nom": "Maud", "cle": "naissance", "date": c.jour,
                                          "auteur": IDS.personne(c, "Maud"), "destinataire": IDS.personne(c)})
        PAS._echeances(c, "Maud", self.g)
        s = episodes(c.equipage["Maud"])[-1]
        self.assertEqual((s["genre"], s["source"]["port"]), ("vecu", "Terre"))
        self.assertNotIn("enfant", s["texte"])
        self.assertFalse(TEM.documents(c, "courrier", self.adresse))
        self.assertFalse(PAS.connues(c, "Maud"))
        c.succeder("Maud", "relève")
        c.passer(7)
        self.assertEqual(len(TEM.documents_prives(c, "courrier")), 1)
        self.assertEqual(episodes(c.capitaine)[-1]["genre"], "rapporte")
