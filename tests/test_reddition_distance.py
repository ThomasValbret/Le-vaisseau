"""Restitution d'une reddition sans opération de prise, avant et après sauvegarde."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from chantier import fautes, horloge, registre_spatial
from chantier.vaisseau import Interdit
from vaisseau import campagne
from vaisseau.jeu import Jeu

from . import test_abordage, test_continuations_spatiales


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
