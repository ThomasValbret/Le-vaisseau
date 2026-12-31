import unittest
from copy import deepcopy
from chantier import medecine_bord as MB
from chantier import objets_bord as OB
from vaisseau.jeu import Jeu
from .aide import ancien_vaisseau
class Pupitre(unittest.TestCase):
    def test_vue_medicale_et_lecture_sans_mutation(self):
        ancien_vaisseau(self)
        j=Jeu(accueil=False)
        avant=deepcopy(j.c.vie)
        d=MB.vue_bord(j.c)
        self.assertIn("stocks",d)
        self.assertEqual(j.c.vie,avant)
        self.assertTrue(all("patient" not in m for m in d["appareils"]))
        self.assertIn("medical",j.etat())
    def test_achat_invalide_sans_debit(self):
        ancien_vaisseau(self)
        j=Jeu(accueil=False)
        avant=j.c.credits
        e=j.agir({"type":"medical","action":"acheter","objet":"antalgiques","nombre":True})
        self.assertIsNotNone(e["refus"])
        self.assertEqual(j.c.credits,avant)

    def test_achat_depose_une_unite_au_stock(self):
        ancien_vaisseau(self)
        jeu = Jeu(accueil=False)
        demande = {"type": "medical", "action": "acheter", "objet": "antalgiques", "nombre": 1}
        avant = OB.nombre(jeu.c, demande["objet"])

        etat = jeu.agir(demande)

        self.assertIsNone(etat["refus"])
        self.assertEqual(OB.nombre(jeu.c, demande["objet"]), avant + 1)
