"""Le vrai contact ne change pas de place lors du passage en calcul détaillé."""
import unittest
from math import dist
from chantier import alentours as AL, carte as CA
from chantier.carriere import Carriere
from chantier.transferts import UA
from societe import navires as N, orbites as R
from vaisseau.jeu import Jeu
from vaisseau.ancrage import capturer, date_bord


class AncrageCombat(unittest.TestCase):
    def test_contact_du_monde_et_registre_restent_contigus(self):
        j = Jeu(accueil=True)
        self.assertIsNone(j.agir({"type":"partie","faire":"scenario","scenario":"voyage","graine":"parole"})["refus"])
        c = j.c
        j.agir({"type":"temps","n":1})
        self.assertTrue(c.vie["solaire"]["vol_solaire"])
        x = next(x for x in AL.contacts(c, AL.heure(c)) if x["a_vue"])
        id_ = x["id"]
        avant = next(n for n in j.carte_connue()["navires"] if n["id"] == id_)
        p = tuple(avant[k]*UA for k in ("x","y","z"))
        nous = c.bord3d.vol.position
        etat = capturer(c, AL.inscrire(c, id_, AL.heure(c)))
        e = j.agir({"type":"ligne","ligne":"attaquer "+id_})
        self.assertIsNone(e["refus"])
        b = j.b
        self.assertIsNotNone(b.ancrage)
        self.assertEqual(b.ancrage.id,id_)
        self.assertLess(dist(b.sim.vol.position,nous),1)
        self.assertAlmostEqual(b.distance()*1000,dist(p,nous),places=3)
        n = N.au_registre(c.societe,{"id":id_})
        self.assertLess(dist(n["deviation"]["p"],p),1)
        self.assertLess(dist(n["deviation"]["v"],etat["v"]),1e-6)
        self.assertNotIn(id_, {n["id"] for n in j.carte_connue(1)["navires"]})
        b.adversaires[0].apercu = False
        self.assertNotIn(id_, {n["id"] for n in j.carte_connue()["navires"]})
        b.adversaires[0].apercu = True
        self.assertEqual(n["coque"],b.adversaires[0].gabarit["coque"])
        # L'état est écrit par l'horloge, non par l'affichage.
        t = date_bord(c)
        for _ in range(2):j.carte_connue()
        self.assertEqual(t,date_bord(c))
        self.assertEqual(b.t,0)
        j.avancer_secondes(1)
        self.assertEqual(b.t,1)
        self.assertGreater(date_bord(c),t)
        d = n["deviation"].copy()
        self.assertGreater(dist(d["p"],p),1)
        mois = R.mois_du_jour(c.societe,date_bord(c))
        self.assertLess(dist(tuple(a*UA for a in N.situer(N.tracer(c.societe,n),mois)),d["p"]),1)
        # À la fin de l'engagement, le jour ne revient pas au début de la minute.
        if not b.fin:b.rendre()
        self.assertIsNone(j.agir({"type":"bataille","action":"quitter"})["refus"])
        self.assertIsNone(j.b)
        self.assertAlmostEqual(j.carte_connue()["jour"],date_bord(c),places=9)
        repris = Carriere.importer(c.exporter())
        r = N.au_registre(repris.societe,{"id":id_})
        self.assertEqual(r["deviation"],d)


if __name__ == "__main__":
    unittest.main()
