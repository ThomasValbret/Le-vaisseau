"""La proximité d'une projection ne donne pas accès au blessé."""
import unittest

from chantier import bord3d, quarts as Q, sante
from chantier.spatial3d import Surface
from tests.test_stabilisation_quai import reprendre
from vaisseau.jeu import Jeu


class ContactSecours(unittest.TestCase):
    sas = (2, 1, 5)
    face = (2, 2, 5)

    @classmethod
    def setUpClass(cls):
        c = Jeu(graine="0").c
        gens = c.vie["quarts"]["gens"]
        for nom, p in (("Lin", cls.sas), ("Awa", cls.face)):
            gens[nom].update(case=list(c.cases_chantier[p]), chemin=[], trace=[])
        bord3d._replacer_gens(c)
        corps = sante.corps(c, "Lin")
        sante.traumatisme(c, "Lin", "jambe_gauche", "perforant", 800, "os", corps["minute"])
        gens["Awa"]["ordre"] = dict(quoi="soigner", cible="Lin", reste=60, premiers_secours=True)
        cls.source = c

    def geste(self, c, attendu):
        g = c.vie["quarts"]["gens"]["Awa"]
        o = g["ordre"]
        lesion = sante.corps(c, "Lin")["lesions"][-1]
        self.assertFalse(lesion["compression"]["jusqua"])
        plan = Q.Plan(c)
        plan.marcheur = "Awa"
        Q._executer(c, plan, "Awa", g, [])
        self.assertEqual(bool(lesion["compression"]["jusqua"]), attendu)
        self.assertEqual(bool(o.get("stabilise")), attendu)
        self.assertEqual(o["reste"], 59 if attendu else 60)

    def test_face_ouverte_ou_fermee_apres_reprise(self):
        for ouvert, verrouille in ((False, True), (False, False), (True, False)):
            source = reprendre(self.source)
            if ouvert:
                source.bord3d.porte(self.sas, True)
            if verrouille:
                source.bord3d.gaz[self.sas] = (0., 0., 0.)
            for reprise, c in ((False, source), (True, reprendre(source))):
                with self.subTest(ouvert=ouvert, verrouille=verrouille, reprise=reprise):
                    # Une face close interdit le contact direct, même si Awa
                    # pourra ensuite ouvrir en allant rejoindre Lin.
                    gens = c.vie["quarts"]["gens"]
                    face = c.cases_chantier[self.face]
                    sas = c.cases_chantier[self.sas]
                    self.assertEqual(face in Q.cases_contact(c, sas), ouvert)
                    self.assertEqual(c.bord3d.portes[self.sas], ouvert)
                    self.geste(c, not verrouille)
                    self.assertEqual(c.bord3d.portes[self.sas], not verrouille)
                    self.assertEqual(tuple(gens["Awa"]["case"]), face if ouvert or verrouille else sas)

    def test_dans_le_meme_sas_ferme(self):
        c = reprendre(self.source)
        c.vie["quarts"]["gens"]["Awa"]["case"] = list(c.cases_chantier[self.sas])
        bord3d._replacer_gens(c)
        self.geste(c, True)

    def test_portes_ouvertes_mais_face_obstruee(self):
        c = reprendre(self.source)
        c.bord3d.porte(self.sas, True)
        cellule = c.bord3d.plan.cases[self.face]
        normale = (0, 1, 0)
        if surface := cellule.surface(normale):
            surface.ouverture = False
        else:
            cellule.surfaces.append(Surface(normale))
        self.assertFalse(c.bord3d.plan.libre(self.face, self.sas))
        self.geste(c, False)

    def test_case_memorisee_ne_vaut_pas_presence(self):
        for nom in ("Awa", "Lin"):
            with self.subTest(nom=nom):
                c = reprendre(self.source)
                c.bord3d.porte(self.sas, True)
                sante.corps(c, nom)["hors_bord"] = True
                self.geste(c, False)
