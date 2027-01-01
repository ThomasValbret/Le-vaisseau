"""Vrais widgets de carrière : le panneau commun n'ouvre pas une seconde partie."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import unittest
from copy import deepcopy
from unittest.mock import patch
try:
    from PySide6.QtWidgets import QApplication
    from vaisseau.desktop import Fenetre
    from vaisseau.desktop_3d import Atelier3D
except ImportError:
    QApplication = None
from vaisseau.jeu import Jeu
from vaisseau import campagne
from vaisseau.partie_hybride import PartieHybride
from chantier import horloge as H, cameras as CAM, quarts as Q
from chantier.carriere import Carriere
from vaisseau.lecture_bord import lecture_carriere


@unittest.skipUnless(QApplication, 'Qt non installé')
class PariteWidgets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.jeu = Jeu(graine='parole')
        self.p = PartieHybride(self.jeu.c, jeu=self.jeu)
        self.w = Atelier3D(self.p.sim.plan, self.p.sim.vol, partie=self.p)

    def tearDown(self):
        self.w.close(); self.app.processEvents()

    def test_cadence_et_pause_en_qt2d_sans_jouer_la_scene(self):
        j = self.jeu
        j._lancer(lambda lire, ecrire: campagne._livrer_abordage(j.c, "prendre", 0, lire, ecrire))
        w = Fenetre(jeu=j)
        try:
            w.horloge.stop()
            instant, minute = H.instant(j.c), j.a.pas
            w.regler(0)
            w.tick()
            self.assertEqual(H.instant(j.c), instant)
            w.regler(1)
            w.pas(1)
            self.assertEqual((H.instant(j.c), j.a.pas, w.vitesse), (instant + 1, minute, 1))
            w.ligne("fin")
            self.assertEqual(j.a.pas, minute + 1)
        finally:
            w.close()
            if j.fil:
                j._repondre("rendre")

    def test_pause_volontaire_et_decision_reportee_en_qt3d(self):
        j = self.jeu
        self.p.partir()
        j.c._parvenir()
        etape, instant = j.c.etape(), H.instant(j.c)
        self.w.horloge.start()
        self.w.tick()
        self.w.tick()
        self.assertTrue(self.w.horloge.isActive())
        self.assertEqual(H.instant(j.c), instant + 10)
        self.w.horloge.stop()
        self.app.processEvents()
        self.assertEqual(H.instant(j.c), instant + 10)
        self.assertIs(j.c.etape(), etape)

    def test_passerelle_complete_meme_jeu_et_une_seule_horloge(self):
        avant = H.instant(self.jeu.c)
        d, w = self.w.preparer_passerelle(1)
        try:
            self.assertIs(w.jeu, self.jeu)
            self.assertIs(w.jeu.c, self.p.c)
            self.assertIs(w.jeu.c.bord3d, self.p.sim)
            self.assertFalse(self.w.horloge.isActive())
            self.assertEqual(H.instant(self.jeu.c), avant)
            w.jeu.avancer_secondes(1)
            self.assertEqual(H.instant(self.jeu.c), avant + 1)
            w.jeu.agir({'type': 'homme', 'action': 'horaire', 'nom': 'Maud', 'quart': 'nuit'})
            self.assertEqual(self.p.c.vie['quarts']['gens']['Maud']['quart'], 'nuit')
            self.assertEqual(w.onglets.count(), 10)
        finally:
            w.horloge.stop(); w.close(); d.close()

    def test_widgets_n_affichent_pas_les_etats_bruts_non_recus(self):
        e = deepcopy(self.jeu.etat())
        with patch.object(self.jeu, 'etat', return_value=e):
            self.w.actualiser()
            avant = (self.w.info_vol.text(), self.w.info_personne.text(), self.w.info_repas.text(), self.w.journal_sim.toPlainText())
            self.p.sim.vol._vitesse((123456., 98765., 54321.))
            self.p.c.noter('SECRET DU SOLVEUR')
            self.w.actualiser()
            apres = (self.w.info_vol.text(), self.w.info_personne.text(), self.w.info_repas.text(), self.w.journal_sim.toPlainText())
        self.assertEqual(avant, apres)
        self.assertNotIn('SECRET DU SOLVEUR', str(apres))
        self.assertIn(lecture_carriere(e)['navigation'], self.w.info_vol.text())

    def test_choix_conditionnels_ne_fuient_pas_et_gardent_leur_numero(self):
        e = deepcopy(self.jeu.etat())
        e['decision'] = {'texte': 'Décision reçue', 'choix': [{'n': 1, 'texte': 'Choix public', 'refus': None}]}
        # Il existe une étape privée différente, non servie à ce client.
        self.p.c.mission = {'contenu': {'id': 'libre', 'etapes': [{'choix': [{'texte': 'SECRET'}]}]}, 'etape': 0}
        with patch.object(self.jeu, 'etat', return_value=e):
            self.w.actualiser()
        self.assertEqual(self.w.choix_mission.count(), 1)
        self.assertNotIn('SECRET', self.w.choix_mission.itemText(0))
        self.assertEqual(self.w.choix_mission.itemData(0), 0)

    def test_meme_action_par_api_et_passerelle(self):
        sauvegarde = deepcopy(self.jeu.c.exporter())
        autre = Jeu(graine='parole'); autre.c = Carriere.importer(sauvegarde)
        d, w = self.w.preparer_passerelle()
        try:
            action = {'type': 'homme', 'action': 'horaire', 'nom': 'Solène', 'quart': 'nuit'}
            w.agir(action); autre.agir(action)
            self.assertEqual(w.jeu.c.exporter(), autre.c.exporter())
        finally:
            w.horloge.stop(); w.close(); d.close()

    def test_http_qt2d_et_qt3d_partagent_donnees_et_actions(self):
        import json
        from threading import Thread
        from urllib.request import urlopen, Request
        from vaisseau.serveur import creer_serveur
        serveur = creer_serveur(jeu=self.jeu)
        fil = Thread(target=serveur.serve_forever, daemon=True); fil.start()
        d, w = self.w.preparer_passerelle()
        w.horloge.stop()
        try:
            url = f'http://127.0.0.1:{serveur.server_address[1]}'
            t = H.instant(self.jeu.c)
            with urlopen(Request(url + '/commande', json.dumps({
                'type': 'controle_temps', 'faire': 'prendre', 'fenetre': 'recette',
            }).encode(), {'Content-Type': 'application/json'})) as reponse:
                jeton = json.load(reponse)['ticket_temps']
            with urlopen(Request(url + '/commande', json.dumps({
                'type': 'temps', 'secondes': 1, 'fenetre': 'recette', 'ticket_temps': jeton,
            }).encode(), {'Content-Type': 'application/json'})) as reponse:
                e = json.loads(reponse.read())
            self.assertIsNone(e['refus'])
            self.assertEqual(H.instant(self.jeu.c),t+1)
            self.w.actualiser()
            self.assertEqual(self.w.etat_public['rapports_bord'],e['rapports_bord'])
            self.assertIs(w.jeu.c,self.w.partie.c)
            # Un ordre reçu par le panneau natif est visible dans l'API web,
            # sans reconstruction de partie ni copie de temps.
            w.agir({'type':'homme','action':'horaire','nom':'Maud','quart':'nuit'})
            with urlopen(url+'/etat') as reponse:
                e = json.loads(reponse.read())
            self.assertEqual(next(p for p in e['gens'] if p['nom']=='Maud')['quart'],'nuit')
            self.assertEqual(H.instant(self.jeu.c),t+1)
        finally:
            w.horloge.stop(); w.close(); d.close()
            serveur.shutdown(); serveur.server_close(); fil.join(timeout=3)


if __name__ == '__main__':
    unittest.main()
