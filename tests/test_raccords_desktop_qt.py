"""Projection stellaire et dépêches reçues sur le pont de la carrière."""
import unittest
from chantier import horloge as H
from societe import reseau as SO
from tests.passerelle_qt import Fenetre
from vaisseau.jeu import Jeu


class DialoguesCarriere(unittest.TestCase):
    def setUp(self):
        self.j = Jeu(accueil=True)
        e = self.j.agir({"type": "partie", "faire": "scenario",
                         "scenario": "voyage", "graine": "parole"})
        self.assertIsNone(e["refus"])

    def test_carte_en_route_rendue_avec_position_du_bord(self):
        w = Fenetre(self.j)
        self.addCleanup(w.close)
        t = H.instant(self.j.c)
        w.action("$('versCarte').click()")
        w.image("systeme-toile")
        self.assertTrue(w.js("objetsCarte().some(x=>x.cle === 'bord' && x.o === etat.carte.bord)"))
        self.assertGreaterEqual(w.js("Object.keys(C.couches).length"), 7)
        w.bouton("Orbites", "#cartePlus")
        self.assertFalse(w.js("C.couches.orbites"))
        w.bouton("Orbites", "#cartePlus")
        z = w.js("(cadrerTout(), C.z)")
        self.assertGreater(w.js("(cadrerProche(), C.z)"), z)
        w.js("cadrerVoyage()")
        w.action("""(() => {const e=$('cartePlus').querySelector('input[type=range]');
                     e.value=5; e.dispatchEvent(new Event('change'));})()""")
        self.assertAlmostEqual(w.js("etat.carte.jour - etat.jour - etat.minute/1440"), 5)
        w.action("$('versCarte').click()")
        self.assertEqual(w.genre, "bord")
        self.assertFalse(w.js("!!etat.carte"))
        self.assertEqual(H.instant(self.j.c), t)

    def test_dialogue_des_depeches_sans_erreur_de_format(self):
        c = self.j.c
        SO._publier(c.societe, c.monde, "Version non reçue", (), type_="annonce")
        source = next(iter(c.societe["orgs"]))
        n = SO._publier(c.societe, c.monde, "Dépêche de contrôle", (), type_="annonce")
        SO._recevoir(c.societe, c.monde, n, SO.BORD, 73, SO.EXACTE, source)
        w = Fenetre(self.j)
        self.addCleanup(w.close)
        w.onglet("monde")
        w.bouton("Dépêches")
        self.assertTrue(w.js("!!etat.console.at(-1)"))
        w.bouton("Ce que l'on entend")
        self.assertIn("73 %", w.panneau())
        self.assertIn("Dépêche de contrôle", w.panneau())
        self.assertNotIn("Version non reçue", w.panneau())
