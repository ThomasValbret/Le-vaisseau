"""Sauvegarder un calcul en cours sans rejouer ni rencontre ni conséquences."""
from copy import deepcopy
import json
import errno
from itertools import product
from math import hypot
from os import environ
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from chantier import alentours as AL, bord3d as B3, horloge as H, registre_spatial as RS
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride
from vaisseau.espace import ECART, Salve, croisement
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

    def engagement_au_seuil(self, distance=2000):
        j = self.ouvrir('voyage')
        b, c = j.b, j.c
        cible = b.adversaires[0]
        # Le témoin commence près du seuil sans déplacer l'horloge mondiale.
        b.debut = H.instant(c) - 5998
        b.modes = dict.fromkeys(b.modes, 'capitaine')
        # La navette de la fixture ne se rend pas d'emblée à cause de sa classe.
        cible.lui = {**cible.lui, 'rupture': 0}
        cible.eux.x, cible.eux.y = b.nous.x + distance, b.nous.y
        cible.eux.vx, cible.eux.vy = b.nous.vx + .4, b.nous.vy
        salve = Salve('essai-6000', 'nous', b.nous, {'penetrant': 1}, 'croisiere', 500, 1)
        salve.adv = cible
        salve = b._inscrire_salve(salve, b.nous)
        return j, b.ancrage.acteurs[cible], salve.id

    def test_engagement_poursuivi_au_dela_de_6000_selon_la_vue_et_la_reprise(self):
        environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        try:
            from PySide6.QtWidgets import QApplication
        except ModuleNotFoundError as e:
            if e.name != 'PySide6':
                raise
            self.skipTest('installer requirements-desktop.txt pour tester Qt')
        from vaisseau.desktop import Fenetre

        app = QApplication.instance() or QApplication([])
        j, ident, id_salve = self.engagement_au_seuil()
        debut, instant = j.b.debut, H.instant(j.c)

        def sauvegarder(fenetre, fichier):
            fenetre.agir({'type': 'sauver', 'fichier': str(fichier)})
            self.assertIsNone(fenetre.e['refus'])

        def ouvrir(fenetre, fichier, tactique):
            fenetre.agir({'type': 'partie', 'faire': 'reprendre', 'fichier': str(fichier)})
            self.assertIsNone(fenetre.e['refus'])
            if tactique:
                fenetre.voir_tactique()
            else:
                fenetre.voir_interieur()
            self.assertEqual(fenetre.toile.genre, 'bataille' if tactique else 'bord')

        def relever(fenetre, duree):
            b, c = fenetre.jeu.b, fenetre.jeu.c
            self.assertIsNotNone(b)
            self.assertIsNone(b.fin)
            self.assertIs(c.activite_spatiale['calcul'], b)
            self.assertEqual(c.activite_spatiale['suite']['type'], 'attaque')
            self.assertEqual((b.debut, b.t, H.instant(c)), (debut, duree, instant + duree - 5998))
            cible = b.adversaires[0]
            self.assertEqual(b.ancrage.acteurs[cible], ident)
            navire = RS.navire_cible(c, ident)
            self.assertIs(cible.eux.etat, navire['deviation'])
            self.assertFalse(b._au_large(cible))
            self.assertFalse(any(s.camp == 'ennemi' for s in b.salves))
            salve = next(s for s in b.salves if s.id == id_salve)
            self.assertIs(salve.adv, cible)
            self.assertIs(salve.fiche, RS.projectiles(c)[id_salve])
            self.assertEqual(salve.fiche['instant'], H.instant(c))
            return (deepcopy(navire['deviation']), deepcopy(salve.fiche), deepcopy(c.vie['solaire']))

        reference = None
        with TemporaryDirectory() as dossier, patch(
            'vaisseau.desktop.QMessageBox.warning', side_effect=AssertionError('Avertissement Qt')
        ):
            depart = Path(dossier) / 'depart.json'
            self.assertIsNone(j.agir({'type': 'sauver', 'fichier': str(depart)})['refus'])
            for tactique in (False, True):
                for seuil in (None, 5999, 6000):
                    with self.subTest(tactique=tactique, reprise=seuil):
                        reprise = Path(dossier) / f'reprise-{tactique}-{seuil}.json'
                        fenetre = Fenetre(jeu=Jeu(accueil=True))
                        try:
                            ouvrir(fenetre, depart, tactique)
                            b = fenetre.jeu.b
                            parcours = [relever(fenetre, 5998)]
                            for duree in range(5999, 6003):
                                fenetre.pas(1)
                                self.assertIsNone(fenetre.e['refus'])
                                self.assertIs(fenetre.jeu.b, b)
                                etat = relever(fenetre, duree)
                                self.assertNotEqual(etat[0]['p'], parcours[-1][0]['p'])
                                self.assertNotEqual(etat[1]['p'], parcours[-1][1]['p'])
                                parcours.append(etat)
                                if duree == seuil:
                                    sauvegarder(fenetre, reprise)
                                    ouvrir(fenetre, reprise, tactique)
                                    self.assertEqual(relever(fenetre, duree), etat)
                                    b = fenetre.jeu.b
                            if reference is None:
                                reference = parcours
                            self.assertEqual(parcours, reference)
                        finally:
                            fenetre.close()
                            app.processEvents()

    def poursuite_au_seuil(self):
        j, ident, id_salve = self.engagement_au_seuil(distance=ECART - .001)
        b = j.b
        cible = b.adversaires[0]
        cible.eux.vx = b.nous.vx + .0015
        with b._sur(cible):
            # Les deux bords viennent de s'observer. Le poursuivant a des moteurs
            # et l'ordre d'approcher, mais s'éloigne encore sur son élan.
            b._etre_vus(tir=True)
            b._le_revoir()
            b.cap_lui = 'approche'
        self.assertGreater(cible.f['acc'], 0)
        self.assertLess(b.nous.distance(cible.eux), ECART)
        self.assertEqual(croisement(b.nous, cible.eux)[0], 0)
        return j, ident, id_salve

    def test_poursuite_ancree_au_dela_de_30000_km(self):
        j, ident, id_salve = self.poursuite_au_seuil()
        b, c = j.b, j.c
        cible = b.adversaires[0]
        depart = H.instant(c)

        with self.subTest('franchissement'):
            self.assertIsNone(j.avancer_secondes(3)['refus'])
            self.assertIsNone(b.fin)
            self.assertGreater(b.nous.distance(cible.eux), ECART)
            self.assertEqual(croisement(b.nous, cible.eux)[0], 0)

        with self.subTest('rapprochement'):
            distance = b.nous.distance(cible.eux)
            self.assertIsNone(j.avancer_secondes(9)['refus'])
            self.assertIs(j.b, b)
            self.assertIsNone(b.fin)
            self.assertEqual(H.instant(c), depart + 12)
            self.assertGreater(b.nous.distance(cible.eux), ECART)
            self.assertLess(b.nous.distance(cible.eux), distance)
            self.assertGreater(croisement(b.nous, cible.eux)[0], 0)
            self.assertIs(cible.eux.etat, RS.navire_cible(c, ident)['deviation'])
            self.assertEqual(RS.projectiles(c)[id_salve]['instant'], H.instant(c))

    def test_poursuite_selon_la_vue_le_pas_et_la_reprise(self):
        self.comparer_poursuite(('gaz', 'liquide'))

    def test_poursuite_sous_faible_poussee(self):
        self.comparer_poursuite(('gaz',))

    def test_poursuite_sans_ergols(self):
        self.comparer_poursuite(())

    def comparer_poursuite(self, carburants):
        environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        try:
            from PySide6.QtWidgets import QApplication
        except ModuleNotFoundError as e:
            if e.name != 'PySide6':
                raise
            self.skipTest('installer requirements-desktop.txt pour tester Qt')
        from vaisseau.desktop import Fenetre

        app = QApplication.instance() or QApplication([])
        j, ident, id_salve = self.poursuite_au_seuil()
        # À matériel identique, ne garder que les réserves du cas à éprouver.
        for k in j.b.sim.vol.ergols:
            if k not in carburants:
                j.b.sim.vol.ergols[k] = 0.
        B3._reprendre_ergols(j.c)
        instant = H.instant(j.c)

        def ouvrir(fenetre, fichier, tactique, pas_bord):
            fenetre.agir({'type': 'partie', 'faire': 'reprendre', 'fichier': str(fichier)})
            self.assertIsNone(fenetre.e['refus'])
            if tactique:
                fenetre.voir_tactique()
            else:
                fenetre.voir_interieur()
            self.assertEqual(fenetre.toile.genre, 'bataille' if tactique else 'bord')
            # La cadence numérique est un réglage d'essai, réappliqué après chargement.
            fenetre.jeu.b.sim.pas_max = pas_bord

        def avancer(fenetre, durees, pas_bord):
            sim = fenetre.jeu.b.sim
            with patch.object(sim, '_pas', wraps=sim._pas) as pas:
                for duree in durees:
                    fenetre.pas(duree)
                    self.assertIsNone(fenetre.e['refus'])
            self.assertEqual([appel.args[0] for appel in pas.call_args_list],
                             [pas_bord] * int(sum(durees) / pas_bord))

        def relever(jeu, secondes):
            b, c = jeu.b, jeu.c
            self.assertIsNotNone(b)
            self.assertIsNone(b.fin)
            self.assertIs(c.activite_spatiale['calcul'], b)
            self.assertEqual(H.instant(c), instant + secondes)
            cible = b.adversaires[0]
            self.assertEqual(cible.cap_lui, 'approche')
            self.assertEqual(b.ancrage.acteurs[cible], ident)
            navire = RS.navire_cible(c, ident)['deviation']
            salve = RS.projectiles(c)[id_salve]
            self.assertIs(cible.eux.etat, navire)
            self.assertIs(next(s for s in b.salves if s.id == id_salve).fiche, salve)
            self.assertEqual((navire['instant'], salve['instant']), (H.instant(c),) * 2)
            distance = b.nous.distance(cible.eux)
            self.assertGreater(distance, ECART)
            self.assertEqual(croisement(b.nous, cible.eux)[0] > 0, secondes == 12)
            vol = b.sim.vol
            for carburant, kg in vol.ergols.items():
                self.assertEqual(c.vie['reserves']['ergols'][carburant], kg / 1000)
                if carburant not in carburants:
                    self.assertEqual(kg, 0)
            if not carburants:
                self.assertEqual(hypot(*vol.acceleration), 0)
            elif 'liquide' not in carburants:
                self.assertGreater(hypot(*vol.acceleration), 0)
                self.assertLess(hypot(*vol.acceleration), .005)
            return (distance, (*vol.position, *navire['p'], *salve['p']),
                    (*vol.vitesse, *navire['v'], *salve['v']),
                    salve['etat']['reserve'], dict(vol.ergols), vol.attitude, vol.omega, vol.acceleration)

        references = {}
        with TemporaryDirectory() as dossier, patch(
            'vaisseau.desktop.QMessageBox.warning', side_effect=AssertionError('Avertissement Qt')
        ):
            initial = Path(dossier) / 'depart.json'
            self.assertIsNone(j.agir({'type': 'sauver', 'fichier': str(initial)})['refus'])
            for tactique, pas_bord, sauvegarde in product((False, True), (1., .25), (False, True)):
                groupe = tactique != sauvegarde
                with self.subTest(tactique=tactique, groupe=groupe, pas_bord=pas_bord,
                                  sauvegarde=sauvegarde):
                    fenetre = Fenetre(jeu=Jeu(accueil=True))
                    try:
                        ouvrir(fenetre, initial, tactique, pas_bord)
                        avancer(fenetre, (3,) if groupe else (1,) * 3, pas_bord)
                        franchi = relever(fenetre.jeu, 3)
                        if sauvegarde:
                            reprise = Path(dossier) / f'au-large-{tactique}-{pas_bord}.json'
                            fenetre.agir({'type': 'sauver', 'fichier': str(reprise)})
                            self.assertIsNone(fenetre.e['refus'])
                            ouvrir(fenetre, reprise, tactique, pas_bord)
                            self.assertEqual(relever(fenetre.jeu, 3), franchi)
                        avancer(fenetre, (9,) if groupe else (1,) * 9, pas_bord)
                        rapproche = relever(fenetre.jeu, 12)
                        self.assertLess(rapproche[0], franchi[0])
                        self.assertLess(rapproche[3], franchi[3])
                        for carburant in carburants:
                            self.assertLess(rapproche[4][carburant], franchi[4][carburant])
                        parcours = (franchi, rapproche)
                        self.assertEqual(parcours, references.setdefault(pas_bord, parcours))
                    finally:
                        fenetre.close()
                        app.processEvents()
        # Le pas du bord ne doit modifier ni la trajectoire ni le coût de la poursuite.
        self.assertEqual(references[.25], references[1.])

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
            self.assertIsNone(j.agir({'type': 'sauver', 'fichier': str(fichier)})['refus'])
            ancienne = fichier.read_bytes()
            self.assertIsNone(j.avancer_secondes(1)['refus'])
            with patch('chantier.fichiers.os.replace', side_effect=OSError(errno.ENOSPC, 'disque plein')) as remplacer:
                e = j.agir({'type': 'sauver', 'fichier': str(fichier)})
            remplacer.assert_called_once()
            self.assertIn('disque plein', e['refus'])
            self.assertIn('intacte', e['refus'])
            self.assertEqual(fichier.read_bytes(), ancienne)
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
