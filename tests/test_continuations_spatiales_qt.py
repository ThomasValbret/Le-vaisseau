"""Reprise d'une même interaction par HTTP et la passerelle Qt en 2D et 3D."""
import json
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import Request, urlopen
import unittest
from tests.passerelle_qt import Fenetre
from chantier import horloge as H
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride
from vaisseau.serveur import creer_serveur


class RepriseClients(unittest.TestCase):
    def ouvrir(self):
        j = Jeu(accueil=True)
        self.assertIsNone(j.agir({'type': 'partie', 'faire': 'scenario', 'scenario': 'escorte'})['refus'])
        self.assertIsNone(j.avancer_secondes(60)['refus'])
        self.assertIsNotNone(j.b)
        self.assertIsNone(j.fil)
        return j

    def test_sauvegarde_http_reprise_widgets_et_horloge_unique(self):
        j = self.ouvrir()
        serveur = creer_serveur(jeu=j)
        fil = Thread(target=serveur.serve_forever, daemon=True); fil.start()
        try:
            with TemporaryDirectory() as dossier:
                fichier = Path(dossier) / 'partie.json'
                url = f'http://127.0.0.1:{serveur.server_address[1]}/commande'
                requete = Request(url, json.dumps({'type': 'sauver', 'fichier': str(fichier)}).encode(), {'Content-Type': 'application/json'})
                with urlopen(requete, timeout=10) as reponse:
                    e = json.loads(reponse.read())
                self.assertIsNone(e['refus'])
                r = Jeu(fichier)
            p = PartieHybride(r.c, jeu=r)
            w = Fenetre(jeu=r)
            try:
                w.js("$('vue3d').click()")
                self.assertTrue(w.js("enVolume && !$('volume').hidden"))
                t = H.instant(r.c)
                self.assertEqual(t, H.instant(j.c))
                self.assertIs(p.combat, r.b)
                self.assertIs(w.jeu.b, r.b)
                self.assertIs(w.jeu.c.bord3d, p.sim)
                self.assertEqual(w.jeu.etat()['bataille'], j.etat()['bataille'])
                w.pas(1)
                self.assertIsNone(w.e['refus'])
                self.assertEqual(H.instant(r.c), t + 1)
                w.voir_interieur()
                self.assertEqual(H.instant(r.c), t + 1)
                self.assertIs(p.combat, r.b)
            finally:
                w.close()
        finally:
            serveur.shutdown(); serveur.server_close(); fil.join(timeout=3)

    def test_facade_chargee_se_raccorde_sans_engager_un_autre_adversaire(self):
        j = self.ouvrir()
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / 'partie.json'
            PartieHybride(j.c, jeu=j).sauver(fichier)
            p = PartieHybride.charger(fichier)
            w = Fenetre(jeu=p.raccorder())
            try:
                self.assertIs(p.raccorder().c, p.c)
                self.assertIs(p.raccorder().b, p.combat)
                self.assertEqual(len(p.combat.adversaires), len(j.b.adversaires))
                t = H.instant(p.c)
                w.pas(1)
                self.assertIsNone(w.e["refus"])
                self.assertEqual(H.instant(p.c), t + 1)
                self.assertIs(p.combat.sim, p.sim)
                self.assertIs(p.combat.carriere.c, p.c)
            finally:
                w.close()


if __name__ == '__main__':
    unittest.main()
