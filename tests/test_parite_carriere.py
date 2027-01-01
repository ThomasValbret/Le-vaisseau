"""Raccords communs : événements reçus, histoires et effets matériels.

Les modifications de contexte et les canaux simulés sont des entrées contrôlées,
pas une partie humaine. Aucun moteur de combat n'est nécessaire aux catalogues.
"""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from chantier import cameras as CAM, quarts as Q, vie as V, objets_bord as OB
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class HistoiresRaccordees(unittest.TestCase):
    def setUp(self):
        self.j = Jeu(graine='parole')
        self.c = self.j.c
        self.a, self.b = 'Maud', 'Solène'

    def scene(self, sorte):
        self.c.vie['affaires'] = [{'type': sorte, 'noms': [self.a, self.b], 'tache': 'coque'}]
        return V.etape(self.c)

    def test_separer_emet_un_horaire_mais_n_anticipe_pas_sa_reception(self):
        gens = self.c.vie['quarts']['gens']
        gens[self.a]['quart'] = gens[self.b]['quart'] = 'matin'
        e = self.scene('dispute')['choix'][1]['effets']
        with patch.object(Q, 'verifier_canal', return_value=('messager', 5)):
            r = V.appliquer_quarts(self.c, e)
        self.assertIn('réception en attente', ' '.join(r))
        self.assertEqual(gens[self.b]['quart'], 'matin')
        # Le message survit à la sauvegarde, sans autre ordonnanceur.
        reprise = Carriere.importer(self.c.exporter())
        g = reprise.vie['quarts']['gens'][self.b]
        Q._recevoir(reprise, self.b, g['messages'].pop()['ordre'], False)
        self.assertNotEqual(g['quart'], 'matin')

    def test_reunir_change_le_quart_par_le_canal_ordinaire(self):
        gens = self.c.vie['quarts']['gens']
        gens[self.a]['quart'], gens[self.b]['quart'] = 'matin', 'nuit'
        e = self.scene('amis')['choix'][0]['effets']
        with patch.object(Q, 'verifier_canal', return_value=('voix', 0)):
            V.appliquer_quarts(self.c, e)
        self.assertEqual(gens[self.b]['quart'], 'matin')

    def test_refus_injoignable_ne_change_ni_file_ni_horaire(self):
        gens = self.c.vie['quarts']['gens']
        gens[self.a]['quart'] = gens[self.b]['quart'] = 'matin'
        e = self.scene('dispute')['choix'][1]['effets']
        avant = deepcopy(gens[self.b])
        with patch.object(Q, 'verifier_canal', side_effect=Interdit('isolée')):
            r = V.appliquer_quarts(self.c, e)
        self.assertEqual(gens[self.b], avant)
        self.assertIn('non transmise', ' '.join(r))

    def test_choix_de_carriere_appelle_le_raccord(self):
        scene = self.scene('dispute')
        self.c.mission = {'contenu': {'id': 'libre', 'etapes': [scene]}, 'etape': 0, 'duree': 2, 'jours': 0}
        self.c.vie['quarts']['voyage'] = None
        with patch.object(self.c, '_avancer'), patch.object(V, 'appliquer_quarts', return_value=['reçu']) as transmettre:
            self.c.choisir(2)
        self.assertIn('quarts_bord', transmettre.call_args.args[1])

    def test_purge_recontrole_la_presence_au_geste(self):
        c = self.c; plan = Q.Plan(c)
        occupees = {plan.piece.get(tuple(g['case'])) for g in c.vie['quarts']['gens'].values()}
        case = next(k for k, n in plan.piece.items() if n not in occupees)
        Q.purger(c, case)
        g = c.vie['quarts']['gens'][c.capitaine['nom']]
        g['case'] = list(g['ordre']['poste_purge'])
        c.vie['quarts']['gens'][self.a]['case'] = list(case)  # arrivée après la décision
        gaz = deepcopy(c.bord3d.gaz)
        ev = []
        Q._executer(c, plan, c.capitaine['nom'], g, ev)
        self.assertEqual(c.bord3d.gaz, gaz)
        self.assertTrue(any(x['type'] == 'bloque' for x in ev))


class CatalogueAdditif(unittest.TestCase):
    AJOUTS = ('lidar_multispectral', 'interferometre_optique', 'blindage_ceramique', 'missile_eclair')

    def test_un_ajout_independant_ne_chasse_pas_les_generiques(self):
        from technologies.catalogue import SPECIFIQUES, Techno
        from technologies.generiques import generer
        from dataclasses import replace
        avant = generer(SPECIFIQUES, Techno)
        t = next(iter(SPECIFIQUES.values()))
        nouveau = replace(t, id='essai_ajout_independant', nom='Ajout indépendant de test')
        apres = generer({**SPECIFIQUES, nouveau.id: nouveau}, Techno)
        self.assertLessEqual(set(avant), set(apres))
        self.assertEqual(avant, {k: apres[k] for k in avant})

    def test_arbre_et_catalogues_naturels(self):
        from technologies.catalogue import TECHNOS
        from objets.catalogue import OBJETS, de_techno
        self.assertEqual(TECHNOS['traitement_signal_avance'].domaine, 'capteurs')
        self.assertEqual([OBJETS[k].type for k in self.AJOUTS], ['detecteur', 'detecteur', 'defense', 'arme'])
        self.assertIn('lidar_multispectral', de_techno('traitement_signal_avance')[1])
        for k in self.AJOUTS:
            for groupe in OBJETS[k].requis:
                self.assertTrue(all(t in TECHNOS for t in groupe))

    def test_disponibilite_depend_du_savoir_local(self):
        from objets.catalogue import fabricables, OBJETS
        class Lieu:
            connues = set()
            def disponible(self, techno, lieu):
                return lieu == 'Lune' and techno in self.connues
        monde = Lieu()
        for k in self.AJOUTS:
            self.assertNotIn(k, fabricables(monde, 'Lune'))
            monde.connues.update(t for g in OBJETS[k].requis for t in g)
            self.assertIn(k, fabricables(monde, 'Lune'))
            self.assertNotIn(k, fabricables(monde, 'Mars'))

    def test_les_objets_sont_montables_sans_bataille(self):
        from objets.atelier import Plan, pieces
        from technologies.catalogue import TECHNOS
        from objets.catalogue import OBJETS
        choix = pieces(set(TECHNOS), ())
        for k in self.AJOUTS:
            self.assertTrue(any(k in groupe for groupe in choix.values()), k)
            p = Plan('chassis_lourd', sues=set(TECHNOS))
            for case in sorted(p.forme):
                try:
                    p.poser(k, case)
                    break
                except ValueError:
                    pass
            else:
                self.fail('aucune implantation pour ' + k)
            self.assertEqual(Plan.importer(p.exporter()).pieces[0]['id'], k)
            self.assertGreater(p.prix, OBJETS['chassis_lourd'].prix)

    def test_detecteur_et_blindage_modifient_le_materiel_reel(self):
        from objets.drones import Drone, MODELES
        from objets.detection import signature, distance_detection
        base = list(MODELES['chasseur'][1])
        nu = Drone(base)
        blind = Drone(base + ['blindage_ceramique'])
        self.assertGreater(blind.masse, nu.masse)
        self.assertGreater(blind.profil()['blindage'], nu.profil()['blindage'])
        optique = Drone([('lidar_multispectral' if k == 'yeux_lidar' else k) for k in base])
        self.assertIn('lidar_multispectral', optique.detecteurs())
        self.assertGreater(distance_detection('lidar_multispectral', signature({})), 0)
        self.assertEqual(distance_detection('lidar_multispectral', {'optique': 0}), 0)

    def test_fabrication_payee_et_sauvegardee_dans_la_carriere(self):
        from objets.atelier import Plan, modele
        from objets.tenue import chassis
        from technologies.catalogue import TECHNOS
        from technologies.bord import COMPRISE, UTILISEE
        j = Jeu(graine='parole'); c = j.c
        # Entrée contrôlée : les plans sont connus, pas de technologie offerte en jeu.
        progres = 'champ_tenue'
        connues = set(TECHNOS) - {progres}
        for k in connues:
            c.bord._savoir(k, COMPRISE, ['Maud'])
        c.credits = 100000
        p = modele('chasseur', connues)
        remplacements = {'yeux_lidar': 'lidar_multispectral', 'missile_leger': 'missile_eclair'}
        for piece in list(p.pieces):
            if piece['id'] in remplacements:
                case = piece['cases'][0]
                p.retirer(case); p.poser(remplacements[piece['id']], case)
        j.plan = p; avant = c.credits
        e = j.agir({'type': 'atelier', 'faire': 'construire'})
        self.assertIsNone(e.get('refus'))
        self.assertEqual(c.credits, avant - p.prix)
        self.assertIsNone(j.b)
        realise = p.exporter()
        c.bord._savoir(progres, UTILISEE, ['Maud'])
        copie = Carriere.importer(c.exporter())
        drone = copie.vie['quarts']['atelier']['drones'][-1]
        self.assertTrue(drone['id'])
        self.assertIn('missile_eclair', [x['id'] for x in drone['pieces']])
        self.assertIn('lidar_multispectral', [x['id'] for x in drone['pieces']])
        self.assertNotIn(progres, drone['sues'])
        self.assertEqual(drone['materiau'], realise['materiau'])
        self.assertEqual(chassis(Plan.importer(drone)), chassis(p))
        nouveau_plan = Plan.importer({**realise, 'sues': [*realise['sues'], progres]})
        self.assertGreater(chassis(nouveau_plan), chassis(p))

    def test_missile_utilise_le_lecteur_et_l_inventaire_existants(self):
        from vaisseau.arsenal import MISSILES
        from objets.drones import Drone, MODELES
        from chantier import armurerie as AM
        m = MISSILES['missile_eclair']
        self.assertGreater(m['dv'], 0)
        self.assertEqual(m['famille'], 'missile')
        c = Carriere('catalogue-carriere')
        self.assertNotIn('missile_eclair', AM.soute(c))  # pas de dotation gratuite
        d = Drone([('missile_eclair' if k == 'missile_leger' else k) for k in MODELES['chasseur'][1]])
        self.assertTrue(any(o.id == 'missile_eclair' for o, _ in d.armes))


class AlertesCommunes(unittest.TestCase):
    def test_minuit_ne_detache_pas_une_alarme_de_sa_preuve(self):
        from chantier import horloge as H
        j = Jeu(graine='parole'); c = j.c
        c.vie['quarts']['minute'] = 1439
        c.vie['horloge'] = {'seconde': 0}
        texte = 'Un choc est perçu contre notre coque.'
        preuve = {'source': 'Notre coque', 'canal': 'choc perçu'}
        def physique(dt):
            c.vie['alarme_salve'] = texte
            c.vie['preuve_alarme_salve'] = deepcopy(preuve)
        with patch.object(c, 'passer', side_effect=lambda n: setattr(c, 'jour', c.jour+n)):
            ev = Q.avancer_secondes(c, 60, physique=physique)
        impacts = [e for e in ev if e['type'] == 'impact']
        self.assertEqual(len(impacts), 1)
        self.assertEqual(impacts[0]['source'], 'Notre coque')
        self.assertTrue(impacts[0]['pause'])
        self.assertNotIn('preuve_alarme_salve', c.vie)
        self.assertFalse(any(e['type'] == 'impact' for e in Q.avancer_secondes(c, 0)))

    def test_approche_inconnue_n_emprunte_pas_la_preuve_d_un_choc(self):
        from chantier import approches as AP
        c = Jeu(graine='parole').c
        c.vie['alarme_salve'] = 'Choc reçu'
        c.vie['preuve_alarme_salve'] = {'source': 'Notre coque', 'canal': 'choc perçu'}
        AP._alarme(c, 'Poursuite cachée')
        ev = Q.avancer_secondes(c, 0)
        self.assertEqual(ev[0]['texte'], 'Choc reçu')
        self.assertNotIn('Poursuite cachée', str(ev))
        AP._alarme(c, 'Contact détecté', observe=True)
        ev = Q.avancer_secondes(c, 0)
        self.assertEqual(ev[0]['type'], 'approche')
        self.assertEqual(ev[0]['canal'], 'capteurs')


if __name__ == '__main__':
    unittest.main()
