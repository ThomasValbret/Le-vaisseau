"""Une reddition, une perte de prime et une garde sont des faits distincts."""
import json
import unittest
from unittest.mock import patch

from chantier import bord3d as B3, communications as CO, convoitises as CV
from chantier import detours as DT, fautes as F, flotte, horloge as H, identifiants as IDS
from chantier import quarts, temoignages as TEM, travaux
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit
from societe import arsenal as W
from societe.catalogue import org
from vaisseau.campagne import tour

from .test_convoitises import G, calme, choisir, mission, partir, partie


def reprise(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter(), allow_nan=False)))


def recus(c, fournisseur="garde"):
    return TEM.documents(c, fournisseur, IDS.personne(c))


class Garde(unittest.TestCase):
    def test_fuite_du_pirate_et_reddition_du_bord(self):
        # Témoin S5 au jour. La frégate, le contrat et le premier ordre sont identiques.
        c = Carriere("0")
        c.modele, c.vaisseau = "fregate", flotte.composer("fregate")
        c.rang = travaux.TYPES["piraterie"]["grade"]
        c.choisie = travaux._offre(c, "piraterie", "garantie", ports=["Lune"])
        with patch.object(c, "empechements", return_value=[]), patch("chantier.vie.etape", return_value=None), \
                patch("chantier.allegeance.etape", return_value=None):
            tour(c, "partir", None, lambda _: None)
        for ordre, tours, perte in (("fin", 12, 0.5), ("rendre", 1, 1)):
            with self.subTest(ordre=ordre):
                bord = reprise(c)
                avant, contrat = H.instant(bord), bord.mission
                dits, lus = [], []
                def lire(*_):
                    lus.append(ordre)
                    self.assertLessEqual(len(lus), tours)
                    return ordre
                tour(bord, "1", lire, dits.append)
                self.assertEqual(len(lus), tours)
                self.assertEqual(contrat["manque"], perte)
                if ordre == "fin":
                    self.assertIn("Il vous échappe", str(dits))
                self.assertNotIn("Dans vos cellules", str(dits))
                self.assertGreater(H.instant(bord), avant)
                self.assertIsNone(bord.mission)
                for _ in range(2):
                    bord = reprise(bord)
                    self.assertEqual(F.etat(bord)["detenus"], [])
                    self.assertEqual(recus(bord), [])

    def test_aucune_issue_de_contrat_ne_cree_de_personne(self):
        c = Carriere("0")
        c.jour = 4  # le tirage historique aurait créé un détenu
        for famille in ("piraterie", "assaut", "repris", "otages"):
            m = {"type": famille, "client": "garantie"}
            for issue in ("prise", "rendue", "repoussee", "abandonnee"):
                c.mission = {"contenu": m, "assaut": issue, "manque": 0, "capture": True}
                self.assertIsNone(CO.captures(c, m))
        self.assertEqual(F.etat(c)["detenus"], [])
        self.assertEqual(recus(c), [])

    def test_position_et_sas_relus_au_moment_de_la_remise(self):
        c = Carriere("0")
        with self.assertRaisesRegex(Interdit, "dépositaire"):
            CO.ecrouer(c, "un des vaincus", "garantie", 500)
        F.etat(c)["acces"]["Mars"] = c.jour + 1
        self.assertTrue(CO.acces(c, "Mars"))
        with self.assertRaises(Interdit):
            CO.parler(c, "port:Mars", "prendre_detenus", "transferer")
        c.vie["solaire"]["integre"] = True
        with self.assertRaises(Interdit):
            CO.parler(c, "port:Terre", "prendre_detenus", "transferer")
        c.vie["solaire"]["integre"] = False
        for _, tuile in c.vaisseau.tuiles():
            if tuile["type"] == "sas":
                tuile["etat"] = 0
        c = reprise(c)
        with self.assertRaisesRegex(Interdit, "sas"):
            CO.parler(c, "port:Terre", "prendre_detenus", "transferer")
        self.assertFalse(F.etat(c)["detenus"])
        self.assertFalse(recus(c))

    def test_reponse_differee_et_ancienne_autorite(self):
        c = Carriere("0")
        quarts.activer(c)
        B3.ouvrir(c)
        sas = next(k for k, v in c.bord3d.plan.cases.items() if v.type == "sas")
        c.bord3d.porte(sas, True)
        x = CO._trouver(c, "port:Terre")
        c.vie["radio"] = [{"qui": x, "nom": x["nom"], "sujet": "prendre_detenus",
                           "choix": "transferer", "pretexte": None, "lue": False,
                           "arrive": CO._minute(c), "capitaine_id": IDS.personne(c),
                           "emission": H.instant(c), "interlocuteur": x["id"], "dit": "Test"}]
        c.societe["pouvoir"]["ONU"] = c.societe["pouvoir"]["Mars"]
        c = reprise(c)
        reponse, = CO.recevoir(c)
        self.assertIn("changé", reponse["reponse"])
        self.assertFalse(CO.recevoir(reprise(c)))
        self.assertFalse(F.etat(c)["detenus"])
        self.assertFalse(recus(c))

    def test_remise_a_quai_avec_passage_reel_et_reprises(self):
        c = Carriere("0")
        quarts.activer(c)
        B3.ouvrir(c)
        sas = next(k for k, v in c.bord3d.plan.cases.items() if v.type == "sas")
        with self.assertRaisesRegex(Interdit, "sas"):
            CO.parler(c, "port:Terre", "prendre_detenus", "transferer")
        self.assertFalse(c.bord3d.portes[sas])
        c.bord3d.porte(sas, True)
        c = reprise(c)
        date = H.instant(c)
        CO.parler(c, "port:Terre", "prendre_detenus", "transferer")
        c = reprise(c)
        d, = F.etat(c)["detenus"]
        entree, = recus(c)
        self.assertEqual((entree["date"], entree["reference"]), (date, d["entree"]))
        self.assertEqual(entree["donnees"]["personne"], d["personne_id"])
        self.assertEqual(entree["donnees"]["destination"], flotte.coque_bord(c))
        self.assertEqual(entree["donnees"]["source"], c.societe["pouvoir"]["ONU"])
        self.assertEqual(entree["donnees"]["quantite"], 1)
        with self.assertRaises(Interdit):
            CO.parler(c, "port:Terre", "prendre_detenus", "transferer")
        choix = f"liberer|{d['id']}"
        c.bord3d.porte(sas, False)
        c = reprise(c)
        with self.assertRaisesRegex(Interdit, "sas"):
            CO.parler(c, "port:Terre", "remettre_detenus", choix)
        self.assertEqual(F.etat(c)["detenus"], [d])
        c.bord3d.porte(sas, True)
        CO.parler(c, "port:Terre", "remettre_detenus", choix)
        c = reprise(c)
        with self.assertRaises(Interdit):
            CO.parler(c, "port:Terre", "remettre_detenus", choix)
        self.assertFalse(F.etat(c)["detenus"])
        premier, sortie = recus(c)
        self.assertEqual(premier, entree)
        self.assertEqual(sortie["donnees"]["source"], flotte.coque_bord(c))
        self.assertEqual(sortie["donnees"]["destination"], d["personne_id"])
        self.assertNotEqual(entree["reference"], sortie["reference"])

    def test_ancienne_garde_payee_une_fois_sans_inventer_son_origine(self):
        c = Carriere("0")
        o = c.societe["pouvoir"]["ONU"]
        F.etat(c).update(numero=1, detenus=[dict(id=1, nom="Ancien", sorte="témoin", pour=o, valeur=500, jour=1)])
        c = reprise(c)
        avant = c.credits
        CO.parler(c, "port:Terre", "remettre_detenus", "rendre|1")
        c = reprise(c)
        with self.assertRaises(Interdit):
            CO.parler(c, "port:Terre", "remettre_detenus", "rendre|1")
        self.assertEqual(c.credits, avant + 500)
        self.assertEqual(F.etat(c)["detenus"], [])
        d, = c.societe["orgs"][o]["detenus"]
        recu, = recus(c)
        self.assertNotIn("entree", d)
        self.assertEqual(recu["donnees"]["personne"], d["personne_id"])
        self.assertEqual(recu["donnees"]["destination"], o)


class Remise(unittest.TestCase):
    def test_refus_en_vol_et_transfert_du_reliquat_au_quai(self):
        c = partie()
        with calme():
            m = mission(c, attaque=True)
            o = m["attaquant"] = next(k for k in sorted(c.societe["orgs"])
                                      if org(c.societe, k).lieu == "Lune" and not W.titre(c.societe, k, G))
            partir(c, m)
            choisir(c, cle="seul")
            choisir(c, prendre=True)
        x = CV.cargaison(c)
        ref = x["remise_proposee"]["reference"]
        self.assertIn(ref, CV.ecran(c))
        self.assertNotIn(org(c.societe, o).nom, CV.ecran(c))
        self.assertEqual(CV.reste(c), 4)
        c = reprise(c)
        with self.assertRaisesRegex(Interdit, "quai"):
            CV.remettre_caisses(c, ref)
        self.assertFalse(W.titre(c.societe, o, G))
        self.assertFalse(recus(c, "convoi"))
        autre = reprise(c)
        autre.vie["coque_bord"] = "autre-coque"
        with self.assertRaisesRegex(Interdit, "vaisseau"):
            CV.remettre_caisses(autre, ref)
        self.assertEqual(CV.reste(autre), 4)
        # Escale préparée sur l'autorité de vol. Une caisse a déjà été perdue.
        CV._perdre(c, 1, comment="jetee")
        position, vitesse = B3._port(c, "Lune")
        c.vie["solaire"] = dict(lieu="Lune", position=position, vitesse=vitesse, secondes=0)
        DT._amarrer(c.vie["solaire"], 1)
        c = reprise(c)
        date = H.instant(c)
        with self.assertRaises(Interdit):
            CV.remettre_caisses(c, ref + "0")
        self.assertEqual(CV.reste(c), 3)
        _, texte, _ = executer(c, f"cargaison remettre {ref}")
        self.assertIn("3 caisse", texte)
        c = reprise(c)
        with self.assertRaises(Interdit):
            CV.remettre_caisses(c, ref)
        self.assertEqual(CV.reste(c), 0)
        self.assertEqual(W.titre(c.societe, o, G)["voie"], "vol")
        self.assertEqual(c.societe["orgs"][o]["caisses_recues"][G], 3)
        recu, = recus(c, "convoi")
        self.assertEqual((recu["reference"], recu["date"]), (ref, date))
        d = recu["donnees"]
        self.assertEqual((d["source"], d["destination"], d["quantite"]), (flotte.coque_bord(c), o, 3))
        self.assertEqual(CV.cargaison(c)["pertes"][-1]["operation"], ref)
