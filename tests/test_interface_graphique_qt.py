"""Recettes de la présentation commune rendue par Qt WebEngine."""
import unittest
from tests.passerelle_qt import Fenetre
from vaisseau.jeu import Jeu


class LectureQt(unittest.TestCase):
    def setUp(self):
        self.w = Fenetre(Jeu())
        self.addCleanup(self.w.close)

    def test_styles_legendes_et_dossier_sans_ordre(self):
        w = self.w
        self.assertEqual(w.genre, "bord")
        w.image("carte")
        self.assertGreater(w.js("$('carte').width"), 200)
        for style in ("tuiles", "leche"):
            w.js("$('style').click()")
            self.assertEqual(w.js("rendu.style"), style)
        for visible in (False, True):
            w.js("$('legendes').click()")
            self.assertEqual(w.js("rendu.legendes"), visible)
        avant = w.js("etat.gens.map(p=>[p.nom,p.ordre,p.file])")
        w.onglet("commandement")
        w.action("""document.querySelector('[aria-label="Dossier de Lin"]').click()""")
        self.assertIn("Lin", w.panneau())
        self.assertEqual(w.js("etat.gens.map(p=>[p.nom,p.ordre,p.file])"), avant)

    def test_geste_d_equipement_et_identite_au_changement_de_vue(self):
        w = self.w
        w.onglet("commandement")
        w.action("""document.querySelector('[aria-label="Dossier de Maud"]').click()""")
        w.bouton("Parler ou donner un ordre")
        select = """document.querySelector('select[aria-label="Geste d’équipement"]')"""
        self.assertEqual(w.js(select+".options.length"), 12)
        avant = w.js("etat.gens.find(g=>g.nom==='Maud').ordre")
        w.js(f"(() => {{const s={select}; s.selectedIndex=5; s.dispatchEvent(new Event('change'));}})()")
        self.assertEqual(w.js("etat.gens.find(g=>g.nom==='Maud').ordre"), avant)
        w.bouton("Donner cet ordre")
        w.js("$('vue3d').click()")
        w.image("volume")
        self.assertEqual(w.js("choisi"), "Maud")
        g = w.jeu.c.vie["quarts"]["gens"]["Maud"]
        self.assertTrue(any(x.get("action") == "attacher" and x.get("protection") == ""
                            for x in [g.get("ordre") or {}, *g["file"], *g.get("messages", [])]))

    def test_porte_une_intention_explicite_jamais_une_bascule_secrete(self):
        w = self.w
        portes = dict(w.jeu.c.bord3d.portes)
        sas = list(next(iter(portes)))
        w.agir(dict(type="homme", action="ordonner", nom=w.jeu.c.capitaine["nom"],
                    ordre=dict(quoi="porte", case3d=sas)))
        self.assertTrue(w.e["refus"])
        self.assertEqual(w.jeu.c.bord3d.portes, portes)
