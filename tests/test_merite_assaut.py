"""Le service prévu pour l'exploit ne vaut pas accomplissement de l'assaut."""
import unittest
from chantier import conversions, travaux
from vaisseau.objectifs import conclure_assaut


class MeriteAssaut(unittest.TestCase):
    def test_le_service_ordinaire_reste_acquis(self):
        choix = {"effets": {"service": 2}}
        conclure_assaut(choix, "abandonnee", 0)
        self.assertEqual(choix["effets"]["service"], 2)

    def test_effets_reels_du_repaire(self):
        t = conversions.version("piraterie", travaux.TYPES["piraterie"], "habitat")
        for fin, civils, merite in (("abandonnee", 0, False), ("repoussee", 0, False),
                                    ("prise", 4, False), ("prise", 0, True), ("rendue", 0, True)):
            with self.subTest(fin=fin, civils=civils):
                choix = travaux._etape(t["texte"], t["choix"], 2)["choix"][0]
                self.assertGreaterEqual(choix["effets"]["service"], travaux.ECLAT)
                conclure_assaut(choix, fin, civils)
                effets = choix["effets"]
                self.assertEqual(bool(effets.get("eclat")), merite)
                self.assertEqual(effets.get("service", 0) >= travaux.ECLAT, merite)
                self.assertEqual(effets["contact"], 5 if fin in ("prise", "rendue") else -4)
                if civils:
                    self.assertLess(effets["confiance_tous"], 0)
