"""Le registre S3 reçoit le rapport médical déjà filtré par le soignant."""

import json
import unittest

from chantier import medecine_bord as MB, sante as SA, temoignages as TEM
from chantier import familles as F, identifiants as IDS, intendance as INT
from chantier import personnes as PE
from chantier.carriere import Carriere
from tests.aide import ancien_vaisseau, officiers
from vaisseau.jeu import Jeu


class RecuMedical(unittest.TestCase):
    def test_le_registre_commun_garde_les_versions_du_seul_destinataire(self):
        ancien_vaisseau(self)
        jeu = Jeu(accueil=False)
        c = officiers(jeu.c)
        gens = c.vie["quarts"]["gens"]
        gens["Awa"]["case"] = list(gens[c.capitaine["nom"]]["case"])
        minute = SA.corps(c, "Lin")["minute"]
        lesion = SA.traumatisme(c, "Lin", "bras_gauche", "tranchant", 500, "muscle", minute)
        SA.diagnostiquer(c, "Lin", lesion["id"], minute, competence=1000, materiel=1000, soignant="Awa")
        SA.regler_confidentialite(c, ethique_commandement=1000, ethique_equipage=1000)
        premier = MB.demander_rapport(c)
        self.assertNotIn("Lin", premier["diagnostics"])
        SA.consentir(c, "Lin", "commandement")
        self.assertEqual(MB.vue_bord(c), premier)
        second = MB.demander_rapport(c)
        self.assertIn("Lin", second["diagnostics"])
        self.assertNotIn("rapports_medicaux_commandement", c.vie)
        versions = TEM.rapports_recus(c, "medical")
        self.assertEqual(len(versions), 2)
        self.assertIsNotNone(versions[1]["capitaine_id"])
        self.assertEqual(versions[1]["capitaine_id"], IDS.personne(c))
        self.assertEqual(versions[1]["auteur_id"], IDS.personne(c, "Awa"))
        self.assertEqual(versions[1]["coque"], second["coque"])
        self.assertEqual(versions[1]["diagnostics"], second["diagnostics"])
        self.assertNotIn("Lin", versions[0]["diagnostics"])
        reprise = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(MB.vue_bord(reprise), second)
        reprise.capitaine["personne_id"] = IDS.personne(reprise, "Solène")
        self.assertEqual(TEM.rapports_recus(reprise, "medical"), [])
        self.assertIsNone(MB.vue_bord(reprise)["source"])
        reprise = Carriere.importer(c.exporter())
        reprise.succeder("Solène", "relève du commandement d'essai")
        self.assertEqual(TEM.rapports_recus(reprise, "medical"), [])
        self.assertIsNone(MB.vue_bord(reprise)["source"])

    def test_ancien_recu_repris_une_fois_pour_le_seul_destinataire(self):
        ancien_vaisseau(self)
        c = officiers(Jeu(accueil=False).c)
        gens = c.vie["quarts"]["gens"]
        gens["Awa"]["case"] = list(gens[c.capitaine["nom"]]["case"])
        rapport = MB.demander_rapport(c)
        fiche = json.loads(json.dumps(c.exporter()))
        fiche["vie"][TEM.CLE]["rapports"].pop("medical")
        fiche["capitaine"].pop("personne_id")
        cle = f"{c.capitaine['nom']}|{c.capitaine.get('naissance', '')}"
        ancien = {k: v for k, v in rapport.items() if k not in (
            "coque", "modele", "date", "auteur", "auteur_id", "capitaine", "capitaine_id", "canal")}
        fiche["vie"]["rapports_medicaux_commandement"] = {cle: ancien}

        reprise = Carriere.importer(fiche)
        self.assertNotIn("rapports_medicaux_commandement", reprise.vie)
        recus = TEM.rapports_recus(reprise, "medical")
        self.assertEqual(len(recus), 1)
        self.assertEqual(recus[0]["precision_date_secondes"], 60)
        self.assertNotIn("coque", recus[0])
        self.assertEqual(MB.vue_bord(reprise)["source"], "Awa")
        self.assertEqual(MB.vue_bord(reprise)["statut"], "périmé")
        reprise = Carriere.importer(reprise.exporter())
        self.assertEqual(TEM.rapports_recus(reprise, "medical"), recus)
        reprise.succeder("Solène", "relève du commandement d'essai")
        self.assertEqual(TEM.rapports_recus(reprise, "medical"), [])

    def test_confidence_medicale_archivee_pour_son_destinataire(self):
        ancien_vaisseau(self)
        c = officiers(Jeu(accueil=False).c)
        texte = PE.decouvrir(c, "Lin", "sante")
        document, = TEM.documents_prives(c, "confidences")
        self.assertEqual(document["donnees"]["texte"], texte)
        self.assertEqual(document["donnees"]["source"], "Lin")
        self.assertEqual(document["destinataire"], TEM.adresse_personnelle(c))
        reprise = Carriere.importer(c.exporter())
        self.assertEqual(TEM.documents_prives(reprise, "confidences"), [document])
        reprise.succeder("Solène", "relève du commandement d'essai")
        self.assertEqual(TEM.documents_prives(reprise, "confidences"), [])


class PersonneACharge(unittest.TestCase):
    def test_identite_de_la_naissance_a_l_engagement(self):
        c = Carriere("famille-test")
        mere, pere = sorted(c.equipage)[:2]
        for nom, type_reproductif in ((mere, "ovocytaire"), (pere, "spermatique")):
            fiche = c.equipage[nom]
            fiche.update(type_reproductif=type_reproductif, naissance=c.annee() - 25)
            SA.initialiser(c, nom, 0)
        self.assertTrue(F.debut_grossesse(c, mere, pere))
        grossesse = F.etat(c)["grossesses"][mere]
        c.jour = grossesse["terme"]
        F.gestation(c, grossesse)
        fin = grossesse["fin_travail"]
        c.vie["quarts"] = {"minute": fin % 1440}
        c.jour = fin // 1440 + 1
        SA.corps(c, mere)["minute"] = INT.minute(c)
        F.actualiser_travail(c)
        c.vie.pop("quarts")

        nom, enfant = next(iter(F.presents(c).items()))
        identifiant = enfant["personne_id"]
        self.assertEqual(IDS.personne(c, nom), identifiant)
        self.assertNotIn(identifiant, {f["personne_id"] for f in c.equipage.values()})
        c = Carriere.importer(c.exporter())
        self.assertEqual(IDS.personne(c, nom), identifiant)

        ancienne = json.loads(json.dumps(c.exporter()))
        del ancienne["vie"]["familles"]["enfants"][nom]["personne_id"]
        migre = IDS.personne(Carriere.importer(ancienne), nom)
        self.assertIsNotNone(migre)
        self.assertEqual(IDS.personne(Carriere.importer(ancienne), nom), migre)

        c.jour += 19 * 366
        corps = SA.corps(c, nom)
        corps.update(age_biologique=19, maturation={})
        enfant = F.presents(c)[nom]
        enfant["candidature"] = "machines"
        enfant["apprentissage"]["technique"] = 500
        F.engager(c, nom)
        self.assertEqual(IDS.personne(c, nom), identifiant)
        self.assertIs(SA.corps(c, nom), corps)
        self.assertNotIn(nom, F.presents(c))
        self.assertEqual(IDS.personne(Carriere.importer(c.exporter()), nom), identifiant)
