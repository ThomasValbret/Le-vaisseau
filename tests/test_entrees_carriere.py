"""Reprise des rencontres et du calendrier par les entrées de carrière."""
import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import horloge as H, leurres as L, quarts as Q, sante as SA
from chantier import histoire, intendance
from chantier.vaisseau import Interdit
from vaisseau.approche import Pourparlers, parlementer
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class EntreesCarriere(unittest.TestCase):
    def test_decision_reportee_au_pupitre_puis_reprise_de_la_sauvegarde(self):
        j = Jeu()
        j.agir({"type": "ligne", "ligne": "partir"})
        j.c._parvenir()
        decision = j.etat()["decision"]
        instant = H.instant(j.c)
        j.c.vie.update(alarme_salve="Alerte reçue pour la recette.",
                       preuve_alarme_salve={"source": "Veille", "canal": "intercom"})
        arret = j.agir({"type": "temps", "secondes": 5})
        self.assertTrue(any(e["pause"] for e in arret["evenements"]))
        self.assertEqual(arret["avance"]["jouees"], 0)
        reprise = j.agir({"type": "temps", "secondes": 5})
        self.assertEqual(reprise["decision"], decision)
        self.assertEqual(reprise["avance"]["jouees"], 5)
        corps = SA.corps(j.c, j.c.capitaine["nom"])
        corps["o2_cellulaire"] = 100
        self.assertIn("indisponible", j.agir({"type": "ligne", "ligne": "1"})["refus"])
        self.assertEqual(j.agir({"type": "temps", "secondes": 3})["avance"]["jouees"], 3)
        corps["o2_cellulaire"] = 1000
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "partie.json"
            self.assertIsNone(j.agir({"type": "ligne", "ligne": f"sauver {fichier}"})["refus"])
            relu = Jeu(fichier)
            self.assertEqual(relu.etat()["decision"], decision)
            self.assertEqual(H.instant(relu.c), instant + 8)
            self.assertEqual(relu.agir({"type": "temps", "secondes": 5})["avance"]["jouees"], 5)
            self.assertIsNone(relu.agir({"type": "ligne", "ligne": "1"})["refus"])

    def test_minuit_ne_reannonce_pas_une_decision_pendante_et_traite_les_echeances(self):
        j = Jeu()
        j.agir({"type": "ligne", "ligne": "partir"})
        c = j.c
        c._parvenir()
        etape, mois = c.etape(), c.monde["mois"]
        id_, evenement = next(iter(c.societe["enjeux"]["attendues"].items()))
        evenement["limite"] = mois
        c.jour = histoire.MOIS
        c.vie["quarts"]["minute"] = 1439
        c.vie["horloge"]["seconde"] = 59
        for nom in (c.capitaine["nom"], *c.equipage):
            SA.corps(c, nom)["minute"] = intendance.minute(c)
        instant = H.instant(c)
        e = j.avancer_secondes(2)
        self.assertIs(c.etape(), etape)
        self.assertEqual(c.monde["mois"], mois + 1)
        self.assertEqual(c.societe["regles"][id_], mois + 1)
        self.assertNotIn(id_, c.societe["enjeux"]["attendues"])
        self.assertFalse(any(x["type"] == "decision" for x in e["evenements"]))
        self.assertEqual(H.instant(c), instant + 2)

    def test_pourparlers_interruptibles_sans_usurper_la_reponse(self):
        j = Jeu()
        c = j.c
        p = Pourparlers(c.exporter())
        j._lancer(lambda lire, ecrire: parlementer(p, lire, ecrire))
        self.addCleanup(lambda: j._repondre("rompre") if j.fil else None)
        fil = j.fil
        voix = p.porte_parole
        instant = H.instant(c)
        f = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        position = list(f["p"])
        scene = j.etat()["scene"]
        reprise = j.avancer_secondes(5)
        self.assertEqual(reprise["scene"], scene)
        self.assertEqual(reprise["instant"], instant + 5)
        corps = SA.corps(c, c.capitaine["nom"])
        corps["o2_cellulaire"] = 100
        self.assertFalse(j.commandement_disponible)
        self.assertIn("indisponible", j.agir({"type": "ligne", "ligne": "promettre"})["refus"])
        self.assertEqual(j.avancer_secondes(7)["avance"]["jouees"], 7)
        self.assertEqual((H.instant(c), f["instant"]), (instant + 12, instant + 12))
        self.assertNotEqual(f["p"], position)
        self.assertIs(j.fil, fil)
        self.assertIs(j.a, p)
        self.assertEqual((p.porte_parole, p.tours, p.dits, p.fin), (voix, 0, [], None))
        corps["o2_cellulaire"] = 1000
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "promettre"})["refus"])
        self.assertEqual(p.dits, ["promettre"])

    def test_le_controleur_reprend_et_enregistre_la_rencontre(self):
        j = Jeu()
        j.agir({"type": "partie", "faire": "scenario", "scenario": "escorte"})
        with TemporaryDirectory() as dossier:
            avant = Path(dossier) / "avant.json"
            apres = Path(dossier) / "après le contact.json"
            self.assertIsNone(j.agir({"type": "sauver", "fichier": str(avant)})["refus"])
            resultat = subprocess.run(
                [sys.executable, "-c",
                 "import sys; from vaisseau.jeu import Jeu; j = Jeu(sys.argv[1]); "
                 "assert not j.avancer_secondes(60)['refus']; "
                 "assert not j.agir(dict(type='sauver', fichier=sys.argv[2]))['refus']; "
                 "print(j.etat()['mode'])", str(avant), str(apres)],
                encoding="utf-8",
                capture_output=True, check=True, timeout=60)
            self.assertEqual(resultat.stdout.strip(), "bataille")
            self.assertTrue(apres.exists(), resultat.stdout)
            p = PartieHybride.charger(apres)
        self.assertEqual(H.instant(p.c), H.instant(j.c) + 60)
        self.assertIs(p.combat, p.c.activite_spatiale["calcul"])
        self.assertIs(p.combat.sim, p.sim)
        self.assertIsNone(p.c.vie["quarts"].get("rencontre"))

    def test_la_facade_reprend_une_rencontre_deja_due_au_prochain_pas(self):
        j = Jeu()
        j.agir({"type": "partie", "faire": "scenario", "scenario": "escorte"})
        Q.avancer_secondes(j.c, 60)  # état qu'une ancienne façade pouvait sauvegarder
        instant = H.instant(j.c)
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "partie.json"
            fichier.write_text(json.dumps(j.c.exporter()), encoding="utf-8")
            p = PartieHybride.charger(fichier)
        self.assertIsNone(p.combat)
        self.assertEqual(H.instant(p.c), instant)
        p.avancer(60)
        self.assertEqual(H.instant(p.c), instant + 60)
        self.assertIs(p.combat, p.c.activite_spatiale["calcul"])
        self.assertIsNone(p.c.vie["quarts"].get("rencontre"))

    def test_absence_du_capitaine_refuse_les_ordres_et_laisse_voler_le_leurre(self):
        p = PartieHybride.nouvelle()
        p.partir()
        c, j = p.c, p.jeu
        f = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
        for nom in (p.capitaine, *c.equipage):
            SA.corps(c, nom)["decede"] = True
        Q._constater_deces(c)
        Q.accorder_effectif(c)
        self.assertFalse(j.etat()["commandement_disponible"])
        avant = deepcopy(c.exporter())
        position, instant = list(f["p"]), H.instant(c)
        for demande in (
            {"type": "ligne", "ligne": "branlebas sonner"},
            {"type": "homme", "action": "postes"},
            {"type": "radio", "faire": "parler"},
        ):
            self.assertIn("indisponible", j.agir(demande)["refus"])
        with self.assertRaisesRegex(Interdit, "indisponible"):
            p.autoriser_navigation()
        self.assertEqual(c.exporter(), avant)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual((H.instant(c), f["instant"]), (instant + 1, instant + 1))
        self.assertNotEqual(f["p"], position)

    def test_nouvelle_carriere_ne_peut_pas_lancer_un_exercice_isole(self):
        p = PartieHybride.nouvelle()
        p.partir()
        avant = deepcopy(p.c.exporter())
        with self.assertRaisesRegex(Interdit, "contact du monde"):
            p.engager_combat()
        self.assertEqual(p.c.exporter(), avant)
        self.assertIsNone(p.combat)

    def test_point_entree_campagne_conserve_le_calcul_persistant(self):
        j = Jeu()
        j.agir({"type": "partie", "faire": "scenario", "scenario": "escorte"})
        instant = H.instant(j.c)
        sortie = j.agir({"type": "temps", "secondes": 60})
        self.assertEqual(H.instant(j.c), instant + 60)
        self.assertEqual(j.c.activite_spatiale["suite"]["type"], "rencontre")
        self.assertIs(j.c.activite_spatiale["calcul"].sim, j.c.bord3d)
        self.assertEqual(sortie["mode"], "bataille")

    def test_titulaire_inconscient_ne_commande_pas_et_le_monde_avance(self):
        for succession in (False, True):
            with self.subTest(succession=succession):
                j = Jeu()
                j.agir({"type": "ligne", "ligne": "partir"})
                c = j.c
                titulaire = c.capitaine["nom"]
                if succession:
                    titulaire = next(iter(c.equipage))
                    for nom in (c.capitaine["nom"], *c.equipage):
                        if nom != titulaire:
                            SA.declarer_deces(c, nom, "Situation d’essai")
                    Q._constater_deces(c)
                    Q.accorder_effectif(c)
                self.assertEqual(c.capitaine["nom"], titulaire)
                self.assertIn(titulaire, c.vie["quarts"]["gens"])
                corps = SA.corps(c, titulaire)
                corps["o2_cellulaire"] = 100
                self.assertEqual(SA.signes(c, titulaire)["etat"], "inconscient")
                leurre = L.lancer(c, (0, 1, 0), {"niveau": "simple", "nombre": 1})
                position, instant = list(leurre["p"]), H.instant(c)
                ordre = {"type": "ligne", "ligne": "branlebas sonner"}
                etat = j.agir(ordre)
                self.assertFalse(etat["commandement_disponible"])
                self.assertIn("indisponible", etat["refus"])
                self.assertEqual(H.instant(c), instant)
                self.assertIsNone(j.avancer_secondes(1)["refus"])
                self.assertEqual((H.instant(c), leurre["instant"]), (instant + 1, instant + 1))
                self.assertNotEqual(leurre["p"], position)
                self.assertEqual(c.capitaine["nom"], titulaire)
                corps["o2_cellulaire"] = 1000
                self.assertTrue(j.etat()["commandement_disponible"])
