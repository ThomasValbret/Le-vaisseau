"""Sauvegarder un calcul en cours sans rejouer ni rencontre ni conséquences."""
from copy import deepcopy
import json
import errno
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from chantier import alentours as AL, horloge as H, registre_spatial as RS
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride
from vaisseau.espace import Salve
from vaisseau import campagne as CP


class Continuations(unittest.TestCase):
    def ouvrir(self, scenario='escorte'):
        j = Jeu(accueil=True)
        self.assertIsNone(j.agir({'type': 'partie', 'faire': 'scenario', 'scenario': scenario, 'graine': 'parole'})['refus'])
        self.assertIsNone(j.avancer_secondes(60)['refus'])
        if scenario == 'voyage':
            x = next(x for x in AL.contacts(j.c, AL.heure(j.c)) if x['a_vue'])
            self.assertIsNone(j.agir({'type': 'ligne', 'ligne': 'attaquer ' + x['id']})['refus'])
        self.assertIsNotNone(j.b)
        self.assertIsNone(j.fil)
        return j

    def reprendre(self, j):
        donnees = json.loads(json.dumps(j.c.exporter(), allow_nan=False))
        with patch.object(CP, 'engager', side_effect=AssertionError('recréation de rencontre')):
            r = Jeu(carriere=Carriere.importer(donnees))
        return r

    def test_sauvegarde_active_par_facade_et_reprise_sans_avance(self):
        j = self.ouvrir()
        p = PartieHybride(j.c, jeu=j)
        t, stocks, savoir = H.instant(j.c), deepcopy(j.b.stocks), deepcopy(j.b.adversaires[0].dossier)
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / 'partie.json'
            p.sauver(fichier)
            r = Jeu(fichier)
        self.assertEqual(H.instant(r.c), t)
        self.assertIsNone(r.fil)
        self.assertEqual(r.b.stocks, stocks)
        self.assertEqual(r.b.adversaires[0].dossier, savoir)
        self.assertIs(r.b.carriere.c, r.c)
        self.assertIs(r.b.sim, r.c.bord3d)
        self.assertIs(r.b.p.c, r.c)

    def test_meme_suite_physique_apres_reprise(self):
        j = self.ouvrir()
        j.b.modes = dict.fromkeys(j.b.modes, 'capitaine')
        j.avancer_secondes(7)
        r = self.reprendre(j)
        for dt in (1, 2, 7):
            self.assertIsNone(j.avancer_secondes(dt)['refus'])
            self.assertIsNone(r.avancer_secondes(dt)['refus'])
            self.assertEqual(H.instant(j.c), H.instant(r.c))
            self.assertEqual(json.loads(json.dumps(j.c.bord3d.vol.exporter())), json.loads(json.dumps(r.c.bord3d.vol.exporter())))
            self.assertEqual(j.b.stocks, r.b.stocks)
            self.assertEqual(j.b.tubes, r.b.tubes)
            self.assertEqual(j.b.journal, r.b.journal)

    def test_salves_et_navires_reprennent_les_memes_fiches_du_monde(self):
        j = self.ouvrir('voyage'); b = j.b
        s = Salve('essai', 'nous', b.nous, {'penetrant': 1}, 'croisiere', 500, 1)
        s.adv = b.adversaires[0]
        s = b._inscrire_salve(s, b.nous)
        uid = s.id
        r = self.reprendre(j)
        sr = next(x for x in r.b.salves if x.id == uid)
        self.assertIs(sr.fiche, RS.projectiles(r.c)[uid])
        self.assertIs(sr.adv, r.b.adversaires[0])
        self.assertIs(r.b.adversaires[0].eux.etat, next(n['deviation'] for n in r.c.societe['navires'] if n['id'] == r.b.ancrage.acteurs[r.b.adversaires[0]]))
        sr.reserve -= .1
        self.assertEqual(RS.projectiles(r.c)[uid]['etat']['reserve'], sr.reserve)
        self.assertIsNone(r.avancer_secondes(1)['refus'])
        self.assertEqual(sr.fiche['instant'], H.instant(r.c))

    def test_solder_une_seule_fois_avant_ou_apres_reprise(self):
        j = self.ouvrir(); j.b.rendre()
        r = self.reprendre(j)
        for jeu in (j, r):
            self.assertIsNone(jeu.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
            self.assertIsNone(jeu.b)
            self.assertIsNone(getattr(jeu.c, 'activite_spatiale', None))
            avant = jeu.c.credits
            self.assertIsNotNone(jeu.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
            self.assertEqual(jeu.c.credits, avant)
        self.assertEqual(j.c.credits, r.c.credits)
        self.assertEqual(j.c.journal, r.c.journal)
        self.assertEqual(j.c.vie.get('munitions'), r.c.vie.get('munitions'))

    def test_sauvegarde_ne_revele_pas_le_graphe_dans_les_vues_publiques(self):
        j = self.ouvrir()
        r = self.reprendre(j)
        etat = r.etat()
        self.assertNotIn('activite_spatiale', etat)
        self.assertNotIn('noeuds', etat)
        self.assertEqual(j.b.tableau(), r.b.tableau())

    def test_corruption_ou_version_inconnue_refusee(self):
        j = self.ouvrir()
        d = j.c.exporter()
        for champ, valeur in (('version', 999), ('instant', H.instant(j.c) + 1), ('racine', {'ref': -1})):
            with self.subTest(champ=champ):
                faux = deepcopy(d); faux['activite_spatiale'][champ] = valeur
                with self.assertRaises(Interdit): Carriere.importer(faux)
        d['activite_spatiale']['noeuds'][0]['type'] = 'subprocess.Popen'
        with self.assertRaises(Interdit): Carriere.importer(d)

    def test_type_non_serialisable_ne_remplace_pas_le_fichier(self):
        j = self.ouvrir(); j.b.non_serialisable = lambda: None
        with TemporaryDirectory() as dossier:
            f = Path(dossier) / 'partie.json'; f.write_text('ancienne')
            e = j.agir({'type': 'sauver', 'fichier': str(f)})
            self.assertIsNotNone(e['refus'])
            self.assertEqual(f.read_text(), 'ancienne')

    def test_radio_non_interdite_par_un_fil_de_bataille(self):
        j = self.ouvrir()
        self.assertIsNone(j.fil)
        # Le garde ne décide plus selon l'existence d'un engagement : les
        # autorisations réelles restent dans les actions de communication.
        j._au_calme()
        avant = H.instant(j.c)
        b = j.b
        self.assertIsNone(j.agir({'type': 'radio', 'faire': 'ouvrir'})['refus'])
        self.assertEqual(j.onde, '')
        self.assertIsNone(j.agir({'type': 'radio', 'faire': 'fermer'})['refus'])
        self.assertIs(j.b, b)
        self.assertEqual(H.instant(j.c), avant)

    def test_index_drones_ne_dependent_pas_des_adresses_du_processus(self):
        from tests.test_groupes import ABord
        from vaisseau.continuations import LecteurContinu
        j = Jeu(); b = ABord().combat(); j.c = b.carriere.c
        LecteurContinu(j).suspendre(b, {'type': 'rencontre', 'adversaire': 'chasseur', 'lui': b._a.gabarit})
        b.forcer('drones', {'repartir': {'B': [0]}, 'drones': {'B': 'interception'}})
        for _ in range(3): b._seconde()
        r = self.reprendre(j)
        self.assertEqual(r.b.vue_drones(), b.vue_drones())
        self.assertEqual(r.b.vue_groupes(), b.vue_groupes())
        self.assertNotEqual(id(r.b.flotte[0]), id(b.flotte[0]))
        for p in r.b.flotte:
            self.assertIn(id(p), r.b._ids_drones)
            self.assertIs(p, next(p2 for g in r.b.groupes for p2 in g.plans if p2 is p))
        for _ in range(3):
            b._seconde(); r.b._seconde()
        self.assertEqual(r.b.vue_drones(), b.vue_drones())
        self.assertEqual(r.c.vie['drones'], j.c.vie['drones'])

    def objectif(self):
        from tests.test_campagne import Missions
        c = Missions().en_route('piraterie')
        j = Jeu(carriere=c)
        self.assertIsNone(j.agir({'type': 'ligne', 'ligne': '1'})['refus'])
        self.assertEqual(c.activite_spatiale['suite']['type'], 'objectif')
        self.assertIsNone(j.fil)
        return j

    def test_objectif_repris_ne_rejoue_pas_le_depart_et_ne_repaye_pas(self):
        j = self.objectif()
        for _, tuile in j.c.vaisseau.tuiles():
            if tuile['type'] == 'arme':
                tuile['etat'] = 0
        r = self.reprendre(j)
        for jeu in (j, r):
            fiche = jeu.c.mission
            jeu.b._finir('treve', '')
            with patch.object(CP, 'engager', side_effect=AssertionError('second départ')):
                self.assertIsNone(jeu.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
            self.assertTrue(fiche.get('eclat'))
            self.assertEqual(fiche['etape'], 1)
            self.assertIsNone(jeu.b)
            self.assertIsNone(getattr(jeu.c, 'activite_spatiale', None))
            avant = (jeu.c.credits, jeu.c.service, deepcopy(fiche))
            self.assertIsNotNone(jeu.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
            self.assertEqual((jeu.c.credits, jeu.c.service, fiche), avant)
        self.assertEqual(json.loads(json.dumps(j.c.mission)), json.loads(json.dumps(r.c.mission)))
        self.assertEqual(j.c.credits, r.c.credits)
        self.assertEqual(j.c.service, r.c.service)

    def test_objectif_invalide_refuse_avant_toute_consequence(self):
        j = self.objectif()
        j.b._finir('treve', '')
        j.c.activite_spatiale['suite']['texte'] = 'autre choix'
        d = j.c.exporter()
        with self.assertRaises(Interdit): Carriere.importer(json.loads(json.dumps(d)))
        avant = (j.c.credits, j.c.service, deepcopy(j.c.mission))
        b = j.b
        self.assertIsNotNone(j.agir({'type': 'bataille', 'action': 'quitter'})['refus'])
        self.assertEqual((j.c.credits, j.c.service, j.c.mission), avant)
        self.assertIs(j.b, b)
        self.assertIsNotNone(j.c.activite_spatiale)

    def test_la_suite_exportee_n_est_pas_une_reference_vivante(self):
        j = self.ouvrir()
        d = j.c.exporter()
        d['activite_spatiale']['suite']['type'] = 'invalide'
        self.assertEqual(j.c.activite_spatiale['suite']['type'], 'rencontre')

    def test_disque_plein_ne_perd_ni_sauvegarde_ni_interaction(self):
        j = self.ouvrir()
        b = j.b
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / 'partie.json'
            fichier.write_text('ancienne')
            with patch('chantier.fichiers.os.replace', side_effect=OSError(errno.ENOSPC, 'disque plein')):
                e = j.agir({'type': 'sauver', 'fichier': str(fichier)})
            self.assertIn('intacte', e['refus'])
            self.assertEqual(fichier.read_text(), 'ancienne')
            self.assertEqual(list(Path(dossier).glob('*.tmp')), [])
        self.assertIs(j.b, b)
        self.assertIs(j.c.activite_spatiale['calcul'], b)

    def test_dialogue_historique_non_serialisable_refuse_sans_effacer(self):
        j = Jeu()
        j._lancer(lambda lire, ecrire: lire('Réponse attendue'))
        try:
            with TemporaryDirectory() as dossier:
                fichier = Path(dossier) / 'partie.json'
                fichier.write_text('ancienne')
                e = j.agir({'type': 'sauver', 'fichier': str(fichier)})
                self.assertIn('dialogue', e['refus'])
                self.assertEqual(fichier.read_text(), 'ancienne')
        finally:
            j._repondre('réponse')
        self.assertIsNone(j.fil)

    def test_format_actif_ne_peut_pas_etre_ignore_par_un_ancien_lecteur(self):
        from chantier.carriere import SAUVEGARDE
        j = self.ouvrir()
        d = j.c.exporter()
        self.assertNotEqual(d['version'], SAUVEGARDE)
        tronque = deepcopy(d); tronque.pop('activite_spatiale')
        with self.assertRaises(Interdit): Carriere.importer(tronque)
        maquille = deepcopy(d); maquille['version'] = SAUVEGARDE
        with self.assertRaises(Interdit): Carriere.importer(maquille)


if __name__ == '__main__':
    unittest.main()
