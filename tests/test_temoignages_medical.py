"""Le dossier médical d'archives suit les reçus du destinataire attesté."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import horloge as HOR, identifiants as IDS, quarts as Q
from chantier import sante as SA
from chantier import temoignages as TEM
from chantier.carriere import Carriere
from tests.aide import ancien_vaisseau
from vaisseau.jeu import Jeu


def recevoir(c, texte):
    return TEM.recevoir_rapport(c, "medical", {
        "capitaine": c.capitaine["nom"], "auteur": "Awa", "source": "Awa", "canal": "de vive voix",
        "date": HOR.instant_du_pas(c), "jour": c.jour, "minute": c.vie.get("quarts", {}).get("minute", 0),
        "diagnostics": {"Lin": [texte]}, "avis_psychologiques": {}, "nutrition": {},
        "infirmerie": {"lits": 0, "poses": 0, "patients": []}, "stocks": [], "appareils": [],
    })


class ArchivesMedicales(unittest.TestCase):
    def test_vacance_retire_les_projections_sans_effacer_le_recu(self):
        ancien_vaisseau(self)
        jeu = Jeu(accueil=False)
        jeu.agir({"type": "ligne", "ligne": "partir"})
        c = jeu.c
        self.assertTrue(c.mission)
        nom = c.capitaine["nom"]
        identite = IDS.personne(c)
        recu = recevoir(c, "Constat réservé au titulaire")
        demande = {"type": "archives", "service": "medical", "a": 1, "capitaine": nom}
        avant = jeu.agir(demande)
        self.assertIn("Constat réservé au titulaire", str(avant["archives"]["contenu"]))
        self.assertEqual(avant["medical"]["diagnostics"], recu["diagnostics"])

        for occupant in (nom, *c.equipage):
            SA.declarer_deces(c, occupant, "Vacance de recette")
        Q._constater_deces(c)
        Q.accorder_effectif(c)
        self.assertFalse(c.equipage)
        self.assertEqual(IDS.personne(c), identite)

        with TemporaryDirectory() as dossier:
            apres = jeu.etat()
            self.assertFalse(apres["commandement_disponible"])
            self.assertIsNone(apres["archives"])
            self.assertIsNone(apres["medical"])
            fichier = Path(dossier) / "vacance.json"
            self.assertIsNone(jeu.agir({"type": "sauver", "fichier": str(fichier)})["refus"])
            reprise = Jeu(fichier=fichier)
            etat = reprise.etat()
            self.assertFalse(etat["commandement_disponible"])
            self.assertIsNone(etat["archives"])
            self.assertIsNone(etat["medical"])
            self.assertEqual(TEM.rapports_recus(reprise.c, "medical"), [recu])
            self.assertIn("indisponible", reprise.agir(demande)["refus"])

    def test_pieces_recues_lisibles_sans_actualiser_leur_contenu(self):
        c = Carriere("parole")
        rapport = recevoir(c, "Constat déjà remis")
        rapport["diagnostics"]["Lin"] = ["Remplacé en coulisse"]
        recevoir(c, "Deuxième constat remis")
        TEM.fait(c, "medical", "Lin", "examen privé", {"texte": "Non transmis"})
        vie = deepcopy(c.vie)
        date = HOR.instant(c)
        affichage = TEM.vue_consultation(c, "medical", a=1)
        self.assertEqual([p["id"] for p in affichage["pieces"]], [2, 1])
        self.assertEqual(affichage["selection"]["source"], "Awa")
        self.assertIn("Constat déjà remis", "\n".join(affichage["contenu"]))
        self.assertNotIn("Remplacé en coulisse", str(affichage))
        self.assertNotIn("Non transmis", str(affichage))
        self.assertNotIn("Deuxième constat remis", str(affichage))
        self.assertFalse(affichage["institutionnel"])
        self.assertFalse(affichage["comparer"])
        self.assertFalse(affichage["joindre"])
        with self.assertRaises(ValueError):
            TEM.vue_consultation(c, "medical", a=1, b=2)
        self.assertEqual(c.vie, vie)
        self.assertEqual(HOR.instant(c), date)

    def test_nom_identique_sans_identite_attestee_ne_donne_aucun_droit(self):
        c = Carriere("parole")
        recevoir(c, "Ancien reçu sans identité")
        recevoir(c, "Reçu pour un homonyme")
        premier, second = c.vie[TEM.CLE]["rapports"]["medical"]
        del premier["capitaine_id"]
        second["capitaine_id"] = IDS.personne(c, "Solène")
        reprise = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(TEM.vue_consultation(reprise, "medical")["total"], 0)
        with self.assertRaises(ValueError):
            TEM.vue_consultation(reprise, "medical", a=1)

    def test_relecture_avec_une_date_connue_a_la_minute(self):
        c = Carriere("parole")
        recevoir(c, "Constat ancien")
        recu, = c.vie[TEM.CLE]["rapports"]["medical"]
        recu.update(date=3660, precision_date_secondes=60, canal="non consigné")
        del recu["coque"]
        vue = TEM.vue_consultation(c, "medical", a=1)
        self.assertEqual(vue["selection"]["date"], "Jour 1, 01:01")
        self.assertFalse(vue["selection"]["coque_courante"])
        self.assertIn("coque non attribuée", str(vue["contenu"]))

    def test_client_reprise_et_releve_ouvrent_seulement_leurs_propres_recus(self):
        ancien_vaisseau(self)
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "archives.json"
            jeu = Jeu(fichier=fichier)
            recevoir(jeu.c, "Examen privé du prédécesseur")
            ancien = jeu.c.capitaine["nom"]
            demande = {"type": "archives", "service": "medical", "a": 1, "capitaine": ancien}
            self.assertIsNone(jeu.agir({"type": "sauver"})["refus"])
            jeu = Jeu(fichier=fichier)
            etat = jeu.agir(demande)
            self.assertIsNone(etat["refus"])
            self.assertIn("medical", etat["archives_categories"])
            self.assertIn("Examen privé du prédécesseur", str(etat["archives"]["contenu"]))
            terminal = jeu.agir({"type": "ligne", "ligne": "archives medical 1"})
            self.assertIsNone(terminal["refus"])
            self.assertIn("Examen privé du prédécesseur", str(terminal["console"]))

            jeu.c.succeder("Solène", "relève de recette")
            Q.activer(jeu.c)
            etat = jeu.agir(demande)
            self.assertIn("destinataire a changé", etat["refus"])
            self.assertIsNone(etat["archives"])
            self.assertNotIn("Examen privé du prédécesseur", str(etat["console"]))
            demande["capitaine"] = "Solène"
            self.assertIn("pièce n'est pas disponible", jeu.agir(demande)["refus"])
            recevoir(jeu.c, "Premier reçu de Solène")
            self.assertIsNone(jeu.agir({"type": "sauver"})["refus"])

            vue = Jeu(fichier=fichier).agir(demande)["archives"]
            self.assertEqual(vue["total"], 1)
            self.assertIn("Premier reçu de Solène", str(vue["contenu"]))
            self.assertNotIn("Examen privé du prédécesseur", str(vue))
