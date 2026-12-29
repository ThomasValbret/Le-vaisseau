"""Invariants temporels : le passage à un détail différent ne crée pas de temps."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from chantier import horloge as H, quarts as Q, tirs as TI, tirs_recus as TR
from vaisseau.jeu import Jeu
from vaisseau import campagne, scenarios


class Horloge(unittest.TestCase):
    def test_echeance_fractionnaire_et_minuit(self):
        c = SimpleNamespace(jour=3, mission=None, societe={}, vie={"quarts": {"minute": 1439}, "horloge": {"seconde": 53}})
        cible = H.instant(c) + 3
        c.vie["tirs"] = [{"id": "essai", "arrive": 1 + cible / H.JOUR}]
        physique, minutes, impacts = [], [], []
        def minute(n):
            minutes.append(n)
            c.vie["quarts"]["minute"] += n
            if c.vie["quarts"]["minute"] == 1440:
                c.jour += 1
                c.vie["quarts"]["minute"] = 0
            return []
        def echeance():
            if TI.en_route(c) and H.instant(c) >= cible:
                impacts.append(H.instant(c)); c.societe["projectiles"].clear()
            return []
        initial = H.instant(c)
        H.avancer(c, 12, physique.append, minute, lambda: 10, echeances=echeance)
        self.assertEqual(impacts, [cible])
        self.assertEqual(sum(physique), 12)
        self.assertEqual(minutes, [1])
        self.assertEqual(H.instant(c), initial + 12)
        self.assertEqual((c.jour, c.vie["quarts"]["minute"], H.seconde(c)), (4, 0, 5))

    def test_interruption_ne_stocke_pas_le_temps_non_joue(self):
        c = SimpleNamespace(jour=1, mission=None, societe={}, vie={"quarts": {"minute": 0}})
        physique = []
        def minute(n):
            c.vie["quarts"]["minute"] += n
            return [{"pause": True}]
        H.avancer(c, 600, physique.append, minute, lambda: 1)
        self.assertEqual(physique, [60])
        self.assertEqual(H.instant(c), 60)


class CarriereCommune(unittest.TestCase):
    def test_fraction_de_minute_sauvegardee_et_vraiment_vecue(self):
        j = Jeu(graine="parole")
        c = j.c
        initial, propre = H.instant(c), c.bord3d.vol.propre
        self.assertIsNone(j.avancer_secondes(23)["refus"])
        self.assertEqual(H.instant(c), initial + 23)
        self.assertGreater(c.bord3d.vol.propre, propre)
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "partie.json")
            self.assertIsNone(j.agir({"type": "sauver", "fichier": f})["refus"])
            autre = Jeu(f)
            self.assertEqual(H.instant(autre.c), H.instant(c))
            self.assertEqual(autre.c.bord3d.vol.propre, c.bord3d.vol.propre)
            self.assertIsNone(autre.avancer_secondes(37)["refus"])
            self.assertEqual(H.instant(autre.c), initial + 60)

    def test_combat_au_milieu_de_la_minute_et_services_communs(self):
        j = Jeu(graine="parole")
        scenarios.appliquer(j, "voyage")
        c = j.c
        self.assertIsNone(j.avancer_secondes(59)["refus"])
        initial = H.instant(c)
        minute = c.vie["quarts"]["minute"]
        # Le banc de scénario déclenche ici le calcul détaillé, sans avancer le temps.
        j._lancer(lambda lire, ecrire: campagne.rencontrer(c, "chasseur", lire, ecrire))
        self.assertEqual(H.instant(c), initial)
        self.assertIsNotNone(j.b)
        with patch.object(Q, "_pas_bord", wraps=Q._pas_bord) as pas:
            e = j.avancer_secondes(1)
            self.assertIsNone(e["refus"])
            self.assertEqual(pas.call_count, 1)
        self.assertEqual(H.instant(c), initial + 1)
        self.assertEqual(c.vie["quarts"]["minute"], minute + 1)
        self.assertEqual(H.seconde(c), 0)
        j.b.rendre()
        self.assertIsNone(j.agir({"type": "bataille", "action": "quitter"})["refus"])
        self.assertEqual(H.instant(c), initial + 1)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(H.instant(c), initial + 2)

    def test_salve_recues_arrive_avant_minuit(self):
        j = Jeu(graine="parole")
        scenarios.appliquer(j, "voyage")
        c = j.c
        t = H.instant(c) + 7
        c.vie["recus"] = [{"id": "essai-date", "arrive": 1 + t / H.JOUR}]
        dates = []
        def arriver(c, salve):
            dates.append(H.instant(c)); c.societe["projectiles"].pop(salve["id"])
        # Le calcul d'impact existant a ses propres tests. Ici on vérifie son échéance réelle.
        with patch.object(TR, "_arriver", side_effect=arriver):
            self.assertIsNone(j.avancer_secondes(13)["refus"])
        self.assertEqual(dates, [t])
        self.assertEqual(H.instant(c), t + 6)


if __name__ == "__main__":
    unittest.main()
