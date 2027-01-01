import json
import unittest
from copy import deepcopy

from chantier import demandes as DE
from chantier import evenements as CE
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from societe import enjeux as J
from societe import evenements as E
from societe import habitats as B
from societe import reseau as R
from vaisseau.partie_hybride import PartieHybride


def reprendre(carriere):
    return Carriere.importer(json.loads(json.dumps(carriere.exporter())))


def accepter_pirates(c):
    numero = next(i for i, offre in enumerate(c.offres(), 1)
                  if offre.get("evenement") == "pirates|o51" and not T.obstacles(c, offre))
    return c.accepter(numero)


def habitat_martien(s):
    return next(h for h, y in s["habitats"].items() if y["region"] == "Mars" and not y.get("secret"))


class ContratsOccurrents(unittest.TestCase):
    def test_reference_de_l_offre_au_contrat_repris_et_transforme(self):
        partie = PartieHybride.nouvelle()
        c = partie.c
        contrat = accepter_pirates(c)
        ref = contrat["occurrence"]
        self.assertEqual(ref, {"cle": "pirates|o51", "numero": 1})
        self.assertEqual(reprendre(c).choisie["occurrence"], ref)
        c.societe["enjeux"]["attendues"][ref["cle"]] = {"depuis": c.monde["mois"], "limite": c.monde["mois"] + 2, "occurrence": ref}
        partie.partir()
        c = reprendre(c)
        contrat = c.mission["contenu"]
        self.assertEqual(contrat["occurrence"], ref)
        avant = CE.lire_occurrence(c, contrat)
        self.assertEqual(avant["etat"], "active")
        c.societe["orgs"]["o51"]["influence"] += 5
        c.monde["mois"] += 1
        E.actualiser(c.societe, c.monde)
        apres = CE.lire_occurrence(c, contrat)
        self.assertEqual(apres["evenement"]["occurrence"], ref)
        self.assertEqual(apres["depuis"], avant["depuis"])
        self.assertEqual(apres["limite"], avant["limite"])
        self.assertGreater(apres["evenement"]["gravite"], avant["evenement"]["gravite"])

    def test_remplacement_apres_depart_et_reprise_sans_effet_de_l_ancien_contrat(self):
        partie = PartieHybride.nouvelle()
        c = partie.c
        accepter_pirates(c)
        partie.partir()
        c = reprendre(c)
        contrat = c.mission["contenu"]
        ancienne = contrat["occurrence"]
        debut = c.monde["mois"]
        c.societe["enjeux"]["attendues"][ancienne["cle"]] = {"depuis": debut, "limite": debut + 2, "occurrence": ancienne}
        acteur = c.societe["orgs"]["o51"]
        influence = acteur["influence"]
        acteur["influence"] = 0
        c.monde["mois"] += 1
        J.avancer(c.societe, c.monde)
        self.assertEqual(CE.lire_occurrence(c, contrat)["etat"], "caduque")
        cloture = CE.lire_occurrence(c, contrat)
        self.assertEqual(cloture["fin"], debut + 1)
        self.assertEqual(cloture["echeance"], {"depuis": debut, "limite": debut + 2})
        acteur["influence"] = influence
        c.monde["mois"] += 1
        J.avancer(c.societe, c.monde)
        c = reprendre(c)
        contrat = c.mission["contenu"]
        lecture = CE.lire_occurrence(c, contrat)
        self.assertEqual(lecture, {"etat": "remplacee", "historique": cloture})
        lecture["historique"]["contexte"]["pour"] = "autre acteur"
        self.assertEqual(CE.lire_occurrence(c, contrat)["historique"], cloture)
        nouvelle = next(e for e in E.en_cours(c.societe, c.monde) if e["id"] == ancienne["cle"])
        self.assertEqual(nouvelle["occurrence"], {"cle": ancienne["cle"], "numero": 2})
        avant = c.exporter()
        self.assertIsNone(CE.terminer(c, contrat))
        self.assertEqual(c.exporter(), avant)

        nouveau_contrat = {"evenement": nouvelle["id"], "occurrence": nouvelle["occurrence"],
                           "besoin": "enqueter", "camp": "pour"}
        self.assertIsNotNone(E.resoudre_contrat(c.societe, c.monde, nouveau_contrat, False))
        avant = c.exporter()
        self.assertIsNone(E.resoudre_contrat(c.societe, c.monde, nouveau_contrat, False))
        self.assertEqual(c.exporter(), avant)
        self.assertEqual(CE.lire_occurrence(c, nouveau_contrat)["etat"], "active")

        # La sauvegarde du lecteur initial connaît le dernier numéro seulement.
        ancienne_sauvegarde = c.exporter(avec_activite=False)
        ancienne_sauvegarde["societe"]["enjeux"].pop("historique_occurrences")
        reprise_ancienne = Carriere.importer(ancienne_sauvegarde)
        self.assertEqual(CE.lire_occurrence(reprise_ancienne, contrat), {"etat": "remplacee"})
        self.assertEqual(CE.lire_occurrence(reprise_ancienne, nouveau_contrat)["etat"], "active")

    def test_reprise_ancienne_route_et_cle_recurrente_indeterminee(self):
        partie = PartieHybride.nouvelle()
        c = partie.c
        accepter_pirates(c)
        partie.partir()
        d = json.loads(json.dumps(c.exporter()))
        d["societe"]["enjeux"].pop("occurrences")
        d["mission"]["contenu"].pop("occurrence")
        repris = Carriere.importer(d)
        contrat = repris.mission["contenu"]
        self.assertEqual(contrat["evenement"], "pirates|o51")
        self.assertIsNone(contrat["occurrence"])
        self.assertEqual(repris.mission["plan"], d["mission"]["plan"])
        self.assertEqual(CE.lire_occurrence(repris, contrat), {"etat": "indeterminee"})
        self.assertIsNone(CE.terminer(repris, contrat))

    def test_reprise_ancienne_reference_au_fait_ponctuel(self):
        c = Carriere("parole")
        fait = B.fait(c.societe, c.monde, "catastrophe", "Mars", "Sinistre du témoin.",
                      habitat=habitat_martien(c.societe), morts=1500)
        cle = f"f{fait['id']}"
        c.choisie = next(m for m in CE.offres(c) if m["evenement"] == cle)
        d = json.loads(json.dumps(c.exporter()))
        d["societe"]["enjeux"].pop("occurrences")
        d["choisie"].pop("occurrence")
        self.assertNotIn("cause", d["choisie"])
        repris = Carriere.importer(d)
        self.assertEqual(CE.lire_occurrence(repris, repris.choisie)["evenement"]["fait"], fait["id"])
        self.assertIsNotNone(E.resoudre_contrat(repris.societe, repris.monde, repris.choisie, True))
        apres = reprendre(repris)
        self.assertEqual(CE.lire_occurrence(apres, apres.choisie)["etat"], "resolue")


class CalendrierOccurrences(unittest.TestCase):
    def test_sauvegarde_compacte_restitue_le_registre_et_la_suite_d_echeance(self):
        c = Carriere("parole")
        s, m = c.societe, c.monde
        fait = B.fait(s, m, "catastrophe", "Mars", "Sinistre du témoin.", habitat=habitat_martien(s))
        ref = {"cle": f"f{fait['id']}", "numero": 1}
        suivi = {"depuis": m["mois"], "limite": m["mois"] + 2, "occurrence": ref}
        s["enjeux"]["attendues"][ref["cle"]] = suivi
        E.actualiser(s, m)
        for i in range(160):
            B.fait(s, m, "discours", "Mars", f"Annonce sans rapport {i}.")
        brut = c.exporter(avec_activite=False)
        compact = c.exporter()
        bloc = compact["societe"]["enjeux"]["occurrences"]
        self.assertEqual(bloc["encodage"], J.ENCODAGE_OCCURRENCES)
        self.assertLess(len(json.dumps(bloc)), len(json.dumps(s["enjeux"]["occurrences"])))
        tronque = deepcopy(compact)
        tronque["societe"]["enjeux"]["occurrences"]["donnees"] = bloc["donnees"][:16]
        with self.assertRaisesRegex(Interdit, "registre d’occurrences"):
            Carriere.importer(tronque)
        c = Carriere.importer(json.loads(json.dumps(compact)))
        self.assertEqual(c.exporter(avec_activite=False), brut)
        s, m = c.societe, c.monde
        self.assertNotIn(ref["cle"], {e["id"] for e in E.en_cours(s, m)})
        self.assertEqual(E.lire_occurrence(s, m, ref)["limite"], suivi["limite"])
        m["mois"] = suivi["limite"] + 1
        J.avancer(s, m)
        c = reprendre(c)
        cloture = E.lire_occurrence(c.societe, c.monde, ref)
        self.assertEqual(cloture["etat"], "echue")
        self.assertEqual(cloture["contexte"]["fait"], fait["id"])
        self.assertEqual(cloture["echeance"]["limite"], suivi["limite"])
        effet, = cloture["effets"]
        self.assertEqual(effet["mode"], "echeance")
        suite, = [c.monde["faits"][n] for n in effet["faits"] if c.monde["faits"][n].get("occurrence") == ref]
        self.assertIn(suite["type"], ("reponse", "abandonnes"))

    def test_160_faits_et_un_second_sinistre_ne_masquent_pas_l_occurrence_metier(self):
        c = Carriere(7)
        s, m = c.societe, c.monde
        habitat = habitat_martien(s)
        fait = B.fait(s, m, "catastrophe", "Mars", "Premier sinistre.", habitat=habitat)
        cle = f"f{fait['id']}"
        ref = next(e["occurrence"] for e in E.en_cours(s, m, "Mars") if e["id"] == cle)
        suivi = {"depuis": m["mois"], "limite": m["mois"] + 2, "occurrence": ref}
        s["enjeux"]["attendues"][cle] = suivi
        second = B.fait(s, m, "catastrophe", "Mars", "Second sinistre.", habitat=habitat, morts=500)
        self.assertNotIn(cle, {e["id"] for e in E.en_cours(s, m, "Mars")})
        for i in range(160):
            B.fait(s, m, "discours", "Mars", f"Annonce sans rapport {i}.")
        c = reprendre(c)
        J.avancer(c.societe, c.monde)
        self.assertEqual(c.societe["enjeux"]["attendues"][cle], suivi)
        affaire = E.lire_occurrence(c.societe, c.monde, ref)["evenement"]
        self.assertEqual(affaire["fait"], fait["id"])
        contrat = {"evenement": cle, "occurrence": ref, "besoin": "soigner", "camp": "pour"}
        self.assertIsNotNone(E.resoudre_contrat(c.societe, c.monde, contrat, True))
        self.assertNotIn(f"f{second['id']}", c.societe["regles"])

    def test_trois_controverses_et_le_meme_fait_causal(self):
        c = Carriere("parole")
        s, m = c.societe, c.monde
        habitat = habitat_martien(s)
        sources = sorted(s["orgs"])[:18]

        def ouvrir(numero):
            fait = B.fait(s, m, "catastrophe", "Mars", f"Sinistre {numero}.", habitat=habitat)
            exactes = sources[numero * 6:numero * 6 + 3]
            nouvelle = R._publier(s, m, fait["texte"], exactes, fait["id"], "catastrophe", lieu="Mars")
            for source in sources[numero * 6 + 3:numero * 6 + 6]:
                R._recevoir(s, m, nouvelle, source, 80, R.NIEE, exactes[0])
            return fait

        fait = ouvrir(0)
        cle = f"versions|{fait['id']}"
        sinistre = f"f{fait['id']}"
        premier = next(e["occurrence"] for e in E.en_cours(s, m, "Mars") if e["id"] == cle)
        suivi = {"depuis": m["mois"], "limite": m["mois"] + 2, "occurrence": premier}
        s["enjeux"]["attendues"][cle] = suivi
        ouvrir(1)

        temoin = reprendre(c)
        J.avancer(temoin.societe, temoin.monde)
        self.assertEqual(temoin.societe["enjeux"]["attendues"][cle], suivi)

        ouvrir(2)
        c = reprendre(c)
        s, m = c.societe, c.monde
        avant = json.dumps(c.exporter(), sort_keys=True)
        self.assertNotIn(cle, {e["id"] for e in E.en_cours(s, m, "Mars")})
        lecture = E.lire_occurrence(s, m, premier)
        self.assertEqual(lecture["limite"], suivi["limite"])
        self.assertEqual(lecture["evenement"]["fait"], fait["id"])
        self.assertEqual(json.dumps(c.exporter(), sort_keys=True), avant)
        J.avancer(s, m)
        self.assertEqual(s["enjeux"]["attendues"][cle], suivi)
        self.assertTrue(E.resoudre(s, m, sinistre, "soigner", True))
        self.assertEqual(E.lire_occurrence(s, m, premier)["etat"], "active")
        self.assertIsNone(R.vu_du_bord(s, m, fait))
        self.assertIsNotNone(DE.issue_mission(c, {"raison": "Le débat reste ouvert.", "evenement": cle,
                                                 "occurrence": premier, "besoin": "enqueter", "camp": "pour",
                                                 "vers": "Mars"}, True))
        cloture = E.lire_occurrence(s, m, premier)
        self.assertEqual(cloture["etat"], "resolue")
        effet, = cloture["effets"]
        self.assertEqual(effet["mode"], "contrat")
        self.assertEqual(m["faits"][effet["faits"][-1]]["occurrence"], premier)
