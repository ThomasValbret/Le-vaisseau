"""Les deux vues exploitent le volume installé sans en prendre le contrôle."""
import unittest
from chantier import horloge as H
from chantier.reseaux import Reseau
from tests.passerelle_qt import Fenetre
from vaisseau.jeu import Jeu
from vaisseau.lecture_bord import ARMES


class VolumeBureau(unittest.TestCase):
    def setUp(self):
        self.jeu = Jeu()
        self.w = Fenetre(self.jeu)
        self.addCleanup(self.w.close)
        self.sim = self.jeu.c.bord3d

    def test_geometrie_armes_et_rotation_sans_effet_sur_la_carriere(self):
        sim, w = self.sim, self.w
        t = H.instant(self.jeu.c)
        self.assertTrue(sim.vol.propulseurs)
        self.assertTrue(any(x.accessible for x in sim.plan.cases.values()))
        def armes():
            return [(c, o.type, o.face) for c, x in sim.plan.cases.items() for o in x.objets if o.type in ARMES]
        avant = armes()
        projection = w.js("Object.values(volumesPlan)")
        self.assertTrue(projection)
        for cle in projection:
            self.assertIn(tuple(cle), sim.plan.cases)
        w.js("$('vue3d').click()")
        w.image("volume")
        w.js("window.imageDepart=$('volume').toDataURL(),null")
        w.js("document.querySelector('[data-volume]').click()")
        w.attendre("$('volume').toDataURL() !== window.imageDepart")
        for commande in ("parois-volume", "exterieur-volume", "coupe-volume"):
            debut = w.js(f"$('{commande}').getAttribute('aria-pressed')")
            for etat in (str(debut != "true").lower(), debut):
                w.js(f"$('{commande}').click()")
                self.assertEqual(w.js(f"$('{commande}').getAttribute('aria-pressed')"), etat)
        w.voir_interieur()
        w.image("carte")
        self.assertIs(self.jeu.c.bord3d, sim)
        self.assertEqual(armes(), avant)
        self.assertEqual(H.instant(self.jeu.c), t)

    def test_une_panne_de_conduite_reste_un_diagnostic_du_banc(self):
        sim, w = self.sim, self.w
        w.js("$('vue3d').click()")
        w.image("volume")
        plan = w.js("JSON.stringify(planRecu, (k,v) => k==='tete' ? undefined : v)")
        reseau = Reseau()
        de = reseau.ajouter_port("amont", "liquide")
        vers = reseau.ajouter_port("aval", "liquide")
        uid = reseau.ajouter_segment("conduite", "liquide", de, vers, 1, .1, 1)
        region = next(iter(sim.plan.cases))
        reseau.placer(uid, region, region)
        sim.plan.reseaux = reseau
        reseau.segments[uid]["etat"] = 0
        sim.noter("Panne technique non observée")
        w.actualiser()
        self.assertEqual(reseau.segments[uid]["etat"], 0)
        self.assertNotIn("Panne technique", w.js("document.body.innerText"))
        self.assertEqual(w.js("JSON.stringify(planRecu, (k,v) => k==='tete' ? undefined : v)"), plan)
