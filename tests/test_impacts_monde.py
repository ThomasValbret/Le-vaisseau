"""Une salve détachée continue dans le monde, sans connaissance de sa vraie cible."""
import unittest
from copy import deepcopy

from chantier import horloge as H, registre_spatial as RS, alentours as AL, impacts as I
from chantier.carriere import Carriere
from chantier.spatial3d import add, mul, sub
from societe import navires as N
from vaisseau.jeu import Jeu
from vaisseau.espace import Salve


class ImpactsMonde(unittest.TestCase):
    def partie(self, preparer=None):
        j = Jeu(accueil=True)
        self.assertIsNone(j.agir({"type": "partie", "faire": "scenario", "scenario": "voyage", "graine": "parole"})["refus"])
        j.agir({"type": "temps", "n": 1})
        c = j.c
        if preparer is not None:
            preparer(c)
        x = next(x for x in AL.contacts(c, AL.heure(c)) if x["a_vue"])
        self.assertIsNone(j.agir({"type": "ligne", "ligne": "attaquer " + x["id"]})["refus"])
        b = j.b
        self.assertIsNotNone(b.ancrage)
        n = N.au_registre(c.societe, x)
        return j, b, n

    def salve(self, b, cible, ennemi=False, manque=False):
        c = b.carriere.c
        a = b.adversaires[0]
        s = Salve("essai", "ennemi" if ennemi else "nous", a.eux if ennemi else b.nous,
                  {"penetrant": 1}, "froid", 500, 1)
        s.adv = a
        if ennemi:
            s.but = b.bord
        s = b._inscrire_salve(s, a.eux if ennemi else b.nous)
        fiche = s.fiche
        p, v = RS.etat_cible(c, cible, H.instant(c))
        r = b.ancrage.repere
        # Un passage complet dans un seul pas ; une piste périmée peut être
        # à côté de la coque. La distance d'essai ne définit pas la règle.
        piste = add(p, mul(r.ey, 5000)) if manque else p
        fiche["p"] = list(sub(piste, mul(r.ex, 1000)))
        fiche["v"] = list(add(v, mul(r.ex, 2000)))
        fiche["piste"] = {"p": list(piste), "v": list(v), "instant": H.instant(c)}
        s.bruler = s.reserve = 0
        s.limite = H.instant(c) + 10
        return fiche

    def quitter(self, j, b):
        if not b.fin:
            b.rendre()
        self.assertIsNone(j.agir({"type": "bataille", "action": "quitter"})["refus"])

    def test_distance_relative_continue(self):
        self.assertEqual(I.distance_segment((-2, 0, 0), (3, 0, 0)), 0)
        self.assertAlmostEqual(I.distance_segment((-2, 5, 0), (3, 5, 0)), 5)
        self.assertEqual(I.distance_segment((3, 0, 0), (3, 0, 0)), 3)

    def test_impact_sur_coque_du_monde_apres_cloture_et_reprise(self):
        j, b, n = self.partie()
        f = self.salve(b, n["id"])
        self.quitter(j, b)
        # La sauvegarde contient bien le projectile en vol, pas la bataille.
        c = Carriere.importer(j.c.exporter())
        q = c.societe["coques"][n["coque"]]
        traces = deepcopy(q.get("traces", {}))
        connue = q.get("connue")
        from chantier import quarts as Q
        t = H.instant(c)
        Q.avancer_secondes(c, 1)
        self.assertEqual(H.instant(c), t + 1)
        self.assertNotIn(f["id"], RS.projectiles(c))
        self.assertNotEqual(q.get("traces", {}), traces)
        self.assertEqual(q.get("connue"), connue)
        apres = deepcopy(q)
        RS.resoudre_contacts(c)
        self.assertEqual(apres, q, "aucun second impact")

    def test_passage_sur_piste_perimee_ne_touche_pas_la_coque(self):
        j, b, n = self.partie()
        f = self.salve(b, n["id"], manque=True)
        self.quitter(j, b)
        c = j.c
        q = c.societe["coques"][n["coque"]]
        avant = deepcopy(q.get("traces", {}))
        t = H.instant(c)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertIn(f["id"], RS.projectiles(c))
        self.assertNotIn("terminal", f)
        self.assertEqual(f["instant"], t + 1)
        self.assertEqual(q.get("traces", {}), avant)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(f["instant"], t + 2)

    def test_impact_sur_bord_sans_vue_tactique(self):
        j, b, n = self.partie()
        f = self.salve(b, "bord", ennemi=True)
        self.quitter(j, b)
        c = j.c
        avant = c.vaisseau.exporter()["tuiles"]
        t = H.instant(c)
        e = j.avancer_secondes(1)
        self.assertIsNone(e["refus"])
        self.assertEqual(H.instant(c), t + 1)
        self.assertNotIn(f["id"], RS.projectiles(c))
        self.assertNotEqual(c.vaisseau.exporter()["tuiles"], avant)
        self.assertTrue(any(x["type"] == "impact" and x["pause"] for x in e["evenements"]))

    def test_salve_enregistre_avec_ancienne_selection_continue_apres_reprise(self):
        j, b, n = self.partie()
        f = self.salve(b, n["id"], manque=True)
        selection = f["engagement"]
        self.assertIsNotNone(selection)
        # Import du seul registre, sans reconstruire le solveur historique.
        c = Carriere.importer(j.c.exporter())
        from chantier import quarts as Q
        reprise = RS.projectiles(c)[f["id"]]
        t = H.instant(c)
        Q.avancer_secondes(c, 2)
        self.assertEqual(H.instant(c), t + 2)
        self.assertEqual(reprise["instant"], t + 2)
        self.assertEqual(reprise["engagement"], selection)
        self.assertIs(RS.projectiles(c)[f["id"]], reprise)
        self.assertNotIn("terminal", reprise)

    def test_salve_avec_selection_peut_toucher_sans_solveur(self):
        j, b, n = self.partie()
        f = self.salve(b, n["id"])
        c = Carriere.importer(j.c.exporter())
        q = c.societe["coques"][n["coque"]]
        avant = deepcopy(q.get("traces", {}))
        from chantier import quarts as Q
        Q.avancer_secondes(c, 1)
        self.assertNotIn(f["id"], RS.projectiles(c))
        self.assertNotEqual(q.get("traces", {}), avant)

    def test_calendrier_ne_rejoue_pas_une_salve_deja_avancee(self):
        from chantier import quarts as Q, bord3d as B3, projectiles as P
        from unittest.mock import patch
        j, b, n = self.partie()
        c = j.c
        f = self.salve(b, n["id"], manque=True)
        s = b.salves.vue(f)
        t = H.instant(c)
        def physique(dt):
            B3.avancer(c, dt / 60)
            s.avancer()
        with patch.object(P, "avancer_sans_guidage", wraps=P.avancer_sans_guidage) as avance:
            Q.avancer_secondes(c, 1, physique=physique)
        avance.assert_not_called()
        self.assertEqual(H.instant(c), t + 1)
        self.assertEqual(f["instant"], t + 1)
        self.assertIs(RS.projectiles(c)[f["id"]], f)

    def test_retrait_selection_ne_reinitialise_pas_minuterie(self):
        from chantier.salves import ATTENTE
        j, b, n = self.partie()
        c = j.c
        f = self.salve(b, n["id"], manque=True)
        s = b.salves.vue(f)
        s.limite = None
        t = H.instant(c)
        b.salves.liberer()
        self.assertIsNone(s.limite)
        self.quitter(j, b)
        self.assertIsNone(s.limite)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(s.limite, t + 1 + ATTENTE)
        self.assertIsNone(j.avancer_secondes(1)["refus"])
        self.assertEqual(s.limite, t + 1 + ATTENTE)


if __name__ == "__main__":
    unittest.main()
