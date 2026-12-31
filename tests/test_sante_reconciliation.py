"""Recette S4 sur les entrées de carrière et la sauvegarde commune."""

import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from chantier import branle_bas as BR, cameras as CAM, horloge as HOR
from chantier import infirmerie as INF, medecine_bord as MB, objets_bord as OB
from chantier import personnes as PE, psyche as PSY, quarts as Q, sante as SA
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from tests.aide import ancien_vaisseau, officiers
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class Reconciliation(unittest.TestCase):
    def setUp(self):
        ancien_vaisseau(self)
        self.jeu = Jeu(accueil=False)
        self.c = officiers(self.jeu.c)
        self.medecin, self.patient = "Awa", "Lin"
        self.gens = self.c.vie["quarts"]["gens"]
        self.gens[self.medecin]["case"] = list(self.gens[self.c.capitaine["nom"]]["case"])
        SA.regler_confidentialite(self.c, ethique_commandement=1000, ethique_equipage=1000)

    def test_carriere_ordinaire_pas_de_repos_ni_de_proposition_issus_du_corps_cache(self):
        c, patient = self.c, self.patient
        c.vaisseau.cameras = []
        vues = CAM.regard(c)[0]
        self.gens[patient]["case"] = list(next(k for k in sorted(Q.Plan(c).sol) if k not in vues))
        INF.marquer(c, patient, 7)
        self.assertTrue(INF.malade(c, patient))
        self.assertEqual(MB.vue_bord(c)["infirmerie"]["patients"], [])
        fiche = next(g for g in self.jeu.etat()["gens"] if g["nom"] == patient)
        self.assertEqual((fiche["signes"], fiche["diagnostics"], fiche["repos"]), ([], None, 0))
        self.assertFalse(c.dossier(patient)["au_repos"])
        partie = PartieHybride(c, jeu=self.jeu)
        self.assertEqual(partie.rapports_services()["medical"]["statut"], "inconnu")
        self.assertFalse(any(p["service"] == "medical" for p in partie.actualiser_commandement()))
        c.acte = 1  # ouvrir le bilan d'un voyage terminé
        self.assertNotIn(patient, self.jeu.etat()["bilan"]["repos"])

    def test_visite_confidentielle_rapport_attribue_et_succession_reelle(self):
        c, n = self.c, self.patient
        t = SA.corps(c, n)["minute"]
        lesion = SA.traumatisme(c, n, "bras_gauche", "tranchant", 500, "muscle", t)
        SA.diagnostiquer(c, n, lesion["id"], t, competence=1000, materiel=1000, soignant=self.medecin)
        self.assertNotIn(n, MB.demander_rapport(c)["diagnostics"])
        SA.consentir(c, n, "commandement")
        self.assertIsNone(MB.diagnostics_connus(c, n))
        rapport = self.jeu.agir({"type": "medical", "action": "rapport"})["medical"]
        self.assertEqual((rapport["auteur"], rapport["canal"], rapport["date"]),
                         (self.medecin, "de vive voix", HOR.instant(c)))
        constat, = rapport["constats"][n]
        self.assertEqual((constat["auteur"], constat["minute_observation"], constat["confirme"]),
                         (self.medecin, t, True))
        self.assertEqual(SA._conf(c)["journal"][-1]["motif"], "consentement")
        reprise = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(MB.vue_bord(reprise), rapport)
        reprise.succeder("Solène", "relève du commandement d'essai")
        self.assertEqual(reprise.capitaine["nom"], "Solène")
        self.assertIsNone(MB.vue_bord(reprise)["source"])
        self.assertIsNone(MB.diagnostics_connus(reprise, n))

    def test_rapport_injoignable_ne_rafraichit_aucune_connaissance(self):
        c = self.c
        deja_recu = deepcopy(MB.demander_rapport(c))
        with patch.object(Q, "canal", return_value=("injoignable", None)):
            with self.assertRaisesRegex(Interdit, "Aucun médecin joignable"):
                MB.demander_rapport(c)
        self.assertEqual(MB.vue_bord(c), deja_recu)

    def test_le_releve_ne_compte_pas_le_stock_hors_de_portee(self):
        c = self.c
        ici = tuple(self.gens[self.medecin]["case"])
        plan = Q.Plan(c)
        cases = {ici, *plan.voisines(ici)}
        loin = next(k for k in sorted(plan.sol) if k not in cases)
        OB.poser(c, "antiviraux", 2, ici)
        OB.poser(c, "antiviraux", 7, loin)
        d = MB.demander_rapport(c)
        releve = next(s for s in d["stocks"] if s["id"] == "antiviraux")
        self.assertEqual(releve["nombre"], 2)
        self.assertEqual(OB.nombre(c, "antiviraux"), 9)

    def test_confiance_medicale_du_patient_attribuee_au_destinataire(self):
        c = self.c
        fiche = PE.de(c, self.patient)
        fiche["sante"] = ["os"]
        self.assertIsNone(PE.decouvrir(c, self.patient, "sante", "le service médical"))
        self.assertTrue(PE.decouvrir(c, self.patient, "sante"))
        confidence, = [d for d in c.dossier(self.patient)["decouvert"] if d["sujet"] == "sante"]
        self.assertEqual(confidence["par"], self.patient)
        self.assertNotIn("apesanteur", confidence["texte"])
        PSY._declarer(c, self.patient, "depression", PSY._esprit(c, self.patient))
        self.assertIn(confidence, c.dossier(self.patient)["decouvert"])
        c.succeder("Solène", "relève du commandement d'essai")
        self.assertFalse(any(d["sujet"] == "sante" for d in c.dossier(self.patient)["decouvert"]))

    def test_hypothese_psychologique_privee_jusqu_a_la_reception(self):
        c, n = self.c, self.patient
        def esprit_public():
            return next(g for g in self.jeu.etat()["gens"] if g["nom"] == n)["gestion"]["esprit"]

        avant = esprit_public()
        esprit = PE.de(c, n).setdefault("esprit", {})
        esprit.update(equilibre=10, mal={}, avis={"mal": "depression", "par": self.medecin, "jour": c.jour})
        self.assertEqual(esprit_public(), avant)
        self.assertNotIn(n, MB.demander_rapport(c)["avis_psychologiques"])
        SA.consentir(c, n, "commandement")
        self.assertEqual(esprit_public(), avant)
        avis = MB.demander_rapport(c)["avis_psychologiques"][n]
        self.assertEqual(avis["auteur"], self.medecin)
        self.assertFalse(avis["confirme"])
        self.assertEqual(esprit_public()["avis"], avis["texte"])
        esprit["avis"]["mal"] = "fatigue"
        self.assertEqual(esprit_public()["avis"], avis["texte"])

    def test_le_patient_peut_rapporter_ce_que_le_medecin_lui_a_dit(self):
        c, n = self.c, self.patient
        minute = SA.corps(c, n)["minute"]
        SA.traumatisme(c, n, "bras_gauche", "tranchant", 500, "muscle", minute)
        self.gens[n]["case"] = list(self.gens[self.medecin]["case"])
        c.equipage[self.medecin]["competence"] = 1000
        with patch.object(MB, "examen", return_value=1000):
            INF.examiner(c, self.medecin, n, communique=True)
        self.assertIsNone(MB.diagnostics_connus(c, n))
        parole = PE.decouvrir(c, n, "sante")
        self.assertIn("coupure au bras gauche", parole)
        self.assertIsNone(MB.diagnostics_connus(c, n))

    def test_veille_medicale_transmet_les_gestes_et_rejoint_son_poste(self):
        c, medic, patient = self.c, self.medecin, self.patient
        BR.sonner(c)
        g = self.gens[medic]
        for _ in range(25):
            Q.avancer(c, 1)
            if (g["ordre"] or {}).get("arrive"):
                break
        self.assertTrue(g["ordre"]["arrive"])
        poste = tuple(g["case"])
        corps = SA.corps(c, patient)
        INF.marquer(c, patient, 4)
        t = HOR.instant(c)
        for _ in range(60):
            Q.avancer(c, 1)
            if (g["ordre"] or {}).get("intervention"):
                break
        self.assertEqual(g["ordre"]["cible"], patient)
        self.assertEqual(g["file"][0]["quoi"], "poste")
        self.assertFalse(g["file"][0]["arrive"])
        for _ in range(90):
            Q.avancer(c, 1)
            ordre = g["ordre"] or {}
            if ordre.get("quoi") == "poste" and ordre.get("arrive"):
                break
        self.assertTrue(g["ordre"]["arrive"])
        self.assertEqual(tuple(g["case"]), poste)
        self.assertGreater(HOR.instant(c), t)
        self.assertIs(SA.corps(c, patient), corps)
        self.assertEqual(corps["suivi_medical"]["rapport_patient"]["auteur"], medic)
        self.assertTrue(BR.etat(c))


if __name__ == "__main__":
    unittest.main()
