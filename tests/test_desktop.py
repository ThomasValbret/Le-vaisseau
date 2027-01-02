"""Recette des parcours utiles de l'ancien bureau avec la vraie passerelle."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from chantier import cameras as CAM, temoignages as TEM, horloge as HOR
from tests.passerelle_qt import Fenetre
from vaisseau.jeu import Jeu


class Desktop(unittest.TestCase):
    def ouvrir(self, jeu):
        self.f = Fenetre(jeu)
        self.addCleanup(self.f.close)
        return self.f

    def test_choix_reversible_avant_la_generation(self):
        from vaisseau import lancement
        with TemporaryDirectory() as dossier, patch.object(lancement, "dossier", return_value=Path(dossier)):
            f = self.ouvrir(Jeu(accueil=True, choisir_monde=True))
            f.bouton("Paramètres", "#accueil")
            for mode in ("bureau", "web", "choisir"):
                f.js("""(() => {
                    const e = document.querySelector('#accueil select[aria-label="Au prochain lancement"]');
                    e.value = '%s';
                    e.dispatchEvent(new Event('change'));
                })()""" % mode)
                f.attendre("!document.querySelector('#accueil select').disabled")
                self.assertEqual(lancement.preference(), mode if mode != "choisir" else None)
                self.assertIsNone(f.jeu.c)

    def test_accueil_depart_et_sauvegarde(self):
        jeu = Jeu(accueil=True, choisir_monde=True)
        with patch("webbrowser.open", side_effect=AssertionError("navigateur externe")):
            f = self.ouvrir(jeu)
            self.assertTrue(f.js("etat.accueil"))
            with TemporaryDirectory() as dossier:
                fichier = str(Path(dossier) / "partie.json")
                f.agir(dict(type="partie", faire="generer", graine="parole", confirmation=True))
                monde = jeu.c
                f.agir(dict(type="partie", faire="nouvelle", fichier=fichier, graine="parole"))
                self.assertIs(jeu.c, monde)
                self.assertEqual(f.genre, "bord")
                f.action("taper('partir')")
                if f.js("!!etat.decision"):
                    f.action("taper('1')")
                if not f.js("etat.en_route"):
                    f.action("taper('partir')")
                self.assertTrue(f.js("etat.en_route"))
                f.pas(1)
                f.agir(dict(type="sauver", fichier=fichier))
                self.assertTrue(Path(fichier).exists())
                date = f.e["instant"]
                f.agir(dict(type="partie", faire="accueil"))
                f.agir(dict(type="partie", faire="reprendre", fichier=fichier))
                self.assertEqual(f.e["instant"], date)

    def test_dossier_de_commandement_sans_saisie_terminal(self):
        jeu = Jeu()
        c, nom = jeu.c, "Solène"
        gens = c.vie["quarts"]["gens"]
        gens[nom]["case"] = list(gens[c.capitaine["nom"]]["case"])
        for _ in range(2):
            CAM.transmettre_rapport(c, nom, "machines")
        f = self.ouvrir(jeu)
        f.onglet("rapports")
        f.bouton("Historique", indice=f.js("Object.keys(etat.rapports_bord).indexOf('machines')"))
        self.assertEqual(f.js("etat.archives.total"), 2)
        f.bouton("Lire", indice=f.js("etat.archives.pieces.findIndex(p=>p.id === 1)"))
        self.assertEqual(f.js("etat.archives.a"), 1)
        f.bouton("Comparer avec la pièce 1")
        self.assertEqual(f.js("etat.archives.b"), 2)
        self.assertIn("Même auteur", f.panneau())
        f.bouton("Demander un nouveau compte rendu à " + nom)
        self.assertIn("reste à recevoir", f.panneau())
        self.assertEqual(len(TEM.rapports_recus(c, "machines")), 2)
        self.assertEqual(gens[nom]["ordre"]["rapport"], "machines")

    def test_repere_du_commandement_ouvre_les_pieces_reelles(self):
        jeu = Jeu()
        c = jeu.c
        date = HOR.instant(c)
        for nom, feu in zip(list(c.equipage)[:2], (False, True)):
            TEM.recevoir_rapport(c, "machines", {
                "capitaine": c.capitaine["nom"], "auteur": nom, "date": date,
                "canal": "de vive voix", "mesures": {},
                "observations": [{"case": [1, 2], "date": date,
                                  "feu": feu, "degrade": False}]})
        f = self.ouvrir(jeu)
        avant = TEM.rapports_recus(c, "machines")
        f.bouton("Comparer les pièces")
        self.assertEqual(f.js("[onglet,etat.archives.a,etat.archives.b]"), ["rapports", 2, 1])
        self.assertIn("divergence", f.panneau())
        self.assertEqual(TEM.rapports_recus(c, "machines"), avant)
        self.assertEqual(HOR.instant(c), date)

    def test_repas_et_incendie(self):
        f = self.ouvrir(Jeu(accueil=True))
        f.agir(dict(type="partie", faire="scenario", scenario="incendie"))
        self.assertTrue(f.js("etat.objets.feux.length || etat.objets.alarmes.length"))
        self.assertEqual(f.js("vitesse"), 0)
        f.action("taper('repas personnel')")
        self.assertIsNone(f.e["refus"])
        f.onglet("vie")
        self.assertEqual(f.genre, "bord")

    def test_combat_et_pause(self):
        f = self.ouvrir(Jeu(accueil=True))
        f.agir(dict(type="partie", faire="scenario", scenario="combat"))
        sim = f.jeu.c.bord3d
        f.pas(60)
        self.assertEqual(f.e["mode"], "bataille")
        self.assertEqual(f.js("vitesse"), 0)
        b = f.jeu.b
        self.assertTrue(b.adversaires)
        f.js("$('vue3d').click()")
        f.image("volume")
        self.assertEqual(f.genre, "bord")
        f.pas(1)
        self.assertEqual(f.genre, "bord")
        date = HOR.instant(f.jeu.c)
        f.voir_tactique()
        self.assertEqual(f.genre, "bataille")
        f.image("tactique")
        f.action("$('versCarte').click()")
        f.image("systeme-toile")
        f.voir_interieur()
        self.assertEqual(f.genre, "bord")
        self.assertIs(f.jeu.b, b)
        self.assertIs(b.sim, sim)
        self.assertEqual(HOR.instant(f.jeu.c), date)
