"""Les écrans ne sont pas un canal d’acquisition de connaissance."""
import unittest
from copy import deepcopy
from chantier import medecine_bord as MB,sante as SA
from vaisseau.jeu import Jeu
from .aide import ancien_vaisseau,officiers

class Connaissance(unittest.TestCase):
    def setUp(self):
        ancien_vaisseau(self)
        self.j=Jeu(accueil=False)
        self.c=self.j.c
        officiers(self.c)
        self.n="Lin"
        self.q=self.c.vie["quarts"]["gens"]
        self.q["Awa"]["case"]=list(self.q[self.c.capitaine["nom"]]["case"])
        self.p=SA.corps(self.c,self.n)
        l=SA.traumatisme(self.c,self.n,"bras_gauche","tranchant",700,"muscle",int(self.p["minute"]))
        SA.diagnostiquer(self.c,self.n,l["id"],int(self.p["minute"]),competence=1000,materiel=1000)
        SA.regler_confidentialite(self.c,ethique_commandement=1000,ethique_equipage=1000)
    def test_defaut_aveugle_meme_si_consentement(self):
        SA.consentir(self.c,self.n,"commandement")
        avant=deepcopy(self.c.vie)
        d=MB.vue_bord(self.c)
        self.assertIsNone(d["source"])
        self.assertEqual(d["stocks"],[])
        self.assertEqual(d["infirmerie"]["patients"],[])
        self.assertIsNone(MB.diagnostics_connus(self.c,self.n))
        self.assertEqual(avant,self.c.vie)
        e=self.j.etat()
        self.assertIsNone(next(g for g in e["gens"] if g["nom"]==self.n)["diagnostics"])
    def test_transmission_explicite_et_secret(self):
        d=MB.demander_rapport(self.c)
        self.assertEqual(d["source"],"Awa")
        self.assertNotIn(self.n,d["diagnostics"])
        SA.consentir(self.c,self.n,"commandement")
        self.assertNotIn(self.n,MB.vue_bord(self.c)["diagnostics"])
        d=MB.demander_rapport(self.c)
        self.assertIn(self.n,d["diagnostics"])
        d["diagnostics"].clear()
        self.assertIn(self.n,MB.vue_bord(self.c)["diagnostics"])
    def test_succession_pas_de_souvenirs_prives(self):
        SA.consentir(self.c,self.n,"commandement")
        rapport = MB.demander_rapport(self.c)
        self.assertIn(self.n, rapport["diagnostics"])
        ancien = self.c.capitaine["personne_id"]
        successeur = self.c.equipage["Solène"]["personne_id"]
        self.assertNotEqual(ancien, successeur)
        self.c.succeder("Solène", "relève de recette")
        self.assertEqual(self.c.capitaine["personne_id"], successeur)
        self.assertIsNone(MB.vue_bord(self.c)["source"])
        self.assertEqual(MB.vue_bord(self.c)["diagnostics"],{})
