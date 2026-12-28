import unittest
from chantier import protection_personnes as P,service as SE
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
class Protection(unittest.TestCase):
    def setUp(self):
        self.c=Carriere("protection")
        self.n=next(iter(self.c.equipage))
    def test_secret(self):
        uid=P.signalement(self.c,self.n,"harcelement")
        self.assertEqual(P.vue(self.c),[])
        with self.assertRaises(Interdit):P.commander(self.c,"soutien",uid)
    def test_reponse_sans_divulgation(self):
        uid=P.signalement(self.c,self.n,"violence_sexiste",communique=True)
        self.assertNotIn("personne",P.vue(self.c)[0])
        P.commander(self.c,"soutien",uid)
        P.commander(self.c,"protection",uid)
        P.commander(self.c,"enquete",uid)
        self.assertTrue(P.besoin_soutien(self.c,self.n))
        P.visite(self.c,self.n,800)
        self.assertFalse(P.besoin_soutien(self.c,self.n))
        self.assertIsNone(P.vue(self.c)[0]["conclusion"])
    def test_prevention(self):
        P.commander(self.c,"prevention")
        self.assertTrue(P.etat(self.c)["prevention"])

    def test_dossier_service_unique(self):
        fait={"nom":"autre","victime":self.n,"jour":self.c.jour}
        P.reprendre_service(self.c,fait)
        self.assertEqual(P.vue(self.c),[])
        P.reprendre_service(self.c,fait,communique=True)
        P.reprendre_service(self.c,fait,communique=True)
        self.assertEqual(len(P.etat(self.c)["cas"]),1)
        self.assertEqual(len(P.vue(self.c)),1)
        P.repare_service(self.c,fait)
        self.assertEqual(P.vue(self.c)[0]["etat"],"traitement disciplinaire")
