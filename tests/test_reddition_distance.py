"""Restitution d'une reddition sans opération de prise, avant et après sauvegarde."""
import json
import math
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from chantier import fautes, horloge, registre_spatial, travaux
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau import campagne, objectifs
from vaisseau.jeu import Jeu

from . import test_abordage, test_continuations_spatiales, test_plis


class Reddition(unittest.TestCase):
    def commande(self, jeu, **action):
        etat = jeu.agir(action)
        self.assertIsNone(etat["refus"])
        return etat

    def test_sans_voyage_et_avec_voyage_qui_s_eloigne(self):
        for scenario in ("combat", "voyage"):
            with self.subTest(scenario=scenario), TemporaryDirectory() as dossier:
                jeu = test_continuations_spatiales.Continuations().ouvrir(scenario)
                if scenario == "combat":
                    self.commande(jeu, type="temps", secondes=1)
                    self.assertFalse(jeu.b.ancrage)
                else:
                    cible = jeu.b.ancrage.acteurs[jeu.b.adversaires[0]]
                    avant = self.distance(jeu.c, cible)
                    self.assertGreater(avant, 60_000_000)
                date, caisse, stock = horloge.instant(jeu.c), jeu.c.credits, dict(jeu.c.stock)
                self.commande(jeu, type="bataille", action="rendre")
                self.assertEqual(jeu.b.fin, "reddition")
                fichier = str(Path(dossier) / "avant.json")
                self.commande(jeu, type="sauver", fichier=fichier)
                for i, bord in enumerate((jeu, Jeu(fichier))):
                    self.assertEqual(horloge.instant(bord.c), date)
                    etat = self.commande(bord, type="temps", secondes=1)
                    self.assertIsNone(bord.b)
                    texte = str((etat["console"], etat["journal"]))
                    for faux in ("crédits de marchandises", "vide la soute", "s'amarre"):
                        self.assertNotIn(faux, texte)
                    apres = str(Path(dossier) / f"apres-{i}.json")
                    self.commande(bord, type="sauver", fichier=apres)
                    relu = Jeu(apres)
                    self.assertIsNotNone(relu.agir({"type": "bataille", "action": "quitter"})["refus"])
                    for fin in (bord, relu):
                        self.assertIsNone(fin.b)
                        self.assertEqual(horloge.instant(fin.c), date + 1)
                        self.assertEqual((fin.c.credits, fin.c.stock), (caisse, stock))
                        self.assertFalse(fautes.etat(fin.c)["detenus"])
                        if scenario == "voyage":
                            self.assertGreater(self.distance(fin.c, cible), avant)

    @staticmethod
    def distance(c, cible):
        return math.dist(*(registre_spatial.etat_cible(c, v, horloge.instant(c))[0]
                           for v in ("bord", cible)))

    def test_le_seul_libelle_pris_ne_deplace_pas_le_pli(self):
        c = test_abordage.EnCarriere().etape("abordage")
        a = campagne.aborder(c, "voler", 1)
        a._finir("pris", "", "volee")
        avant = c.exporter()
        with self.assertRaises(Interdit):
            campagne.appliquer_abordage(c, a)
        self.assertEqual(c.exporter(), avant)

    def test_interception_sans_inspection_ni_avis_au_client(self):
        recits = {}
        for sort in ("intacte", "changee", "lue", "volee", "detruite"):
            for gagne in (False, True):
                with self.subTest(sort=sort, gagne=gagne):
                    choix = {"combat": "interception", "effets": {"contact": 6, "service": 9, "eclat": True}}
                    objectifs.conclure_scene(choix, sort, gagne)
                    self.assertNotIn("contact", choix["effets"])
                    self.assertNotIn(choix["suite"], objectifs.SUITES.values())
                    self.assertEqual(choix["suite"], recits.setdefault(gagne, choix["suite"]))
                    if not gagne:
                        self.assertNotIn("service", choix["effets"])
                        self.assertNotIn("eclat", choix["effets"])
                    elif sort == "intacte":
                        self.assertTrue(choix["effets"]["eclat"])

    def test_le_tir_precedant_la_reddition_garde_sa_consequence(self):
        opposant = test_plis.opposant(test_plis.porteur())
        c = test_plis.depart([opposant])
        client = c.mission["contenu"]["client"]
        ordres = iter(("missiles 1", "fin", "rendre"))
        campagne.tour(c, "1", lambda *_: next(ordres), lambda _: None)
        self.assertLess(travaux.contact(c, opposant["qui"]), 0)
        self.assertNotIn(client, c.contacts)
        self.assertEqual(c.mission["depeche"], "intacte")

    def test_la_lecture_apres_reprise_engage_le_client(self):
        # La première inspection peut être authentique. Exiger les deux
        # issues effectives, sans forcer le tirage ni modifier la dépêche.
        attendus = {"sans inspection", "inspection", "substitution"}
        for graine in range(12):
            porteur = Carriere(graine)
            if not test_plis.PL.depeches(porteur):
                continue
            for controle in ([False, True] if "sans inspection" in attendus else [True]):
                genes = [test_plis.opposant(porteur)]
                if controle:
                    genes.insert(0, test_plis.opposant(porteur, moyens=["substitution"]))
                c = test_plis.depart(genes, partie=Carriere.importer(porteur.exporter()))
                cas = "sans inspection"
                if controle:
                    option, = [x for x, _ in c.choix() if x["texte"] == "La laisser faire"]
                    cas = "substitution" if "pli" in option["effets"] else "inspection"
                if cas not in attendus:
                    continue
                attendus.remove(cas)
                with self.subTest(graine=graine, cas=cas):
                    self._lecture_apres_reprise(c, cas)
            if not attendus:
                break
        self.assertFalse(attendus, f"Circonstances non exercées : {attendus}")

    def _lecture_apres_reprise(self, c, cas):
        substitution = cas == "substitution"
        if cas != "sans inspection":
            test_plis.choisir(c, "La laisser faire")
        if substitution:
            self.assertEqual(c.mission["depeche"], "changee")
            self.assertTrue(c.mission["par"])
        else:
            self.assertEqual(c.mission.get("depeche", "intacte"), "intacte")
        contenu = c.mission["contenu"]
        pli, client = contenu["pli"], contenu["client"]
        acte = deepcopy(c.societe["depeches"][pli])
        contacts, service = dict(c.contacts), c.service
        self.assertEqual(c.etape()["choix"][0]["combat"], "interception")
        # Franchir le même jalon sans combat, transfert ni choix
        # commercial. La diffusion ordinaire continue sur le trajet.
        temoin = Carriere.importer(c.exporter())
        temoin._avancer()
        diffusion = temoin.societe["depeches"][pli]["connue"]
        self.assertGreaterEqual(diffusion, acte["connue"])
        self.assertLessEqual(diffusion, 100)
        attendu = {**acte, "connue": diffusion}
        self.assertEqual(temoin.societe["depeches"][pli], attendu)
        campagne.tour(c, "1", lambda *_: "rendre", lambda _: None)
        reprise = Carriere.importer(json.loads(json.dumps(c.exporter())))
        for bord in (c, reprise):
            self.assertEqual((horloge.instant(bord), bord.jour), (horloge.instant(temoin), temoin.jour))
            self.assertEqual(bord.mission["contenu"]["pli"], pli)
            self.assertEqual(bord.societe["depeches"][pli], attendu)
            self.assertEqual(bord.mission["depeche"], "changee" if substitution else "intacte")
            self.assertEqual(bord.contacts, contacts)
            self.assertEqual(bord.service, service)
            self.assertFalse(bord.mission.get("eclat"))
        test_plis.choisir(reprise, "Entrer")
        test_plis.choisir(reprise, "Lire l'acte tel")
        self.assertNotIn(pli, reprise.societe["depeches"])
        variation = travaux.contact(reprise, client) - contacts.get(client, 0)
        if substitution:
            self.assertLess(variation, 0)
        else:
            self.assertGreater(variation, 0)
