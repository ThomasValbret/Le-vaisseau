"""Reprise d'une même interaction par HTTP et les deux clients natifs."""
import json
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.request import Request, urlopen
import unittest
try:
    from PySide6.QtWidgets import QApplication
    from vaisseau.desktop import Fenetre
    from vaisseau.desktop_3d import Atelier3D
except ImportError:
    QApplication = None

from chantier import horloge as H
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride
from vaisseau.serveur import creer_serveur


@unittest.skipUnless(QApplication, 'Qt non installé')
class RepriseClients(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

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
            w = Atelier3D(p.sim.plan, p.sim.vol, partie=p)
            w.horloge.stop()
            d, pont = w.preparer_passerelle()
            pont.horloge.stop()
            try:
                t = H.instant(r.c)
                self.assertEqual(t, H.instant(j.c))
                self.assertIs(w.partie.combat, r.b)
                self.assertIs(pont.jeu.b, r.b)
                self.assertIs(pont.jeu.c.bord3d, p.sim)
                self.assertEqual(pont.jeu.etat()['bataille'], j.etat()['bataille'])
                self.assertIsNone(r.avancer_secondes(1)['refus'])
                self.assertEqual(H.instant(r.c), t + 1)
                w.actualiser()
                self.assertEqual(H.instant(r.c), t + 1)
                self.assertIs(w.partie.combat, r.b)
            finally:
                pont.horloge.stop(); pont.close(); d.close(); w.close()
                self.app.processEvents()
        finally:
            serveur.shutdown(); serveur.server_close(); fil.join(timeout=3)

    def test_facade_chargee_se_raccorde_sans_engager_un_autre_adversaire(self):
        j = self.ouvrir()
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / 'partie.json'
            PartieHybride(j.c, jeu=j).sauver(fichier)
            p = PartieHybride.charger(fichier)
            w = Atelier3D(p.sim.plan, p.sim.vol, partie=p)
            w.horloge.stop()
            try:
                self.assertIs(p.raccorder().c, p.c)
                self.assertIs(p.raccorder().b, p.combat)
                self.assertEqual(len(p.combat.adversaires), len(j.b.adversaires))
                t = H.instant(p.c)
                p.avancer(1)
                self.assertEqual(H.instant(p.c), t + 1)
                self.assertIs(p.combat.sim, p.sim)
                self.assertIs(p.combat.carriere.c, p.c)
            finally:
                w.close(); self.app.processEvents()


if __name__ == '__main__':
    unittest.main()
