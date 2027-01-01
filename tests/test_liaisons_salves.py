"""Une piste émise demeure une information en transit jusqu'au pas de réception."""
import json
import unittest
from copy import deepcopy
from random import Random
from unittest.mock import patch

from chantier import (bord3d as B3, branle_bas as BR, chantier_naval as CN, contenu as CT,
                      horloge as H, interceptions as IN, liaisons as L, liaisons_salves as LS,
                      pistes_spatiales as PS, quarts as Q, registre_spatial as RS, tirs_directs as TD)
from chantier.carriere import Carriere
from chantier.spatial3d import C, add, mul
from societe import coques as CQ, navires as N
from tests import test_impacts_monde as IM
from tests.test_coques import coque as creer_coque
from vaisseau.jeu import Jeu


class PistesEnVol(unittest.TestCase):
    def installer_postes(self, c):
        if not BR.etat(c):
            BR.sonner(c)
        plan = Q.Plan(c)
        for nom, affectation in BR.affectations(c).items():
            if affectation[0] in ('tir', 'defense'):
                ordre = BR.ordre(c, plan, nom)
                ordre['arrive'] = True
                c.vie['quarts']['gens'][nom].update(case=ordre['case'], ordre=ordre, messages=[])
        presents = BR.occupants(c)
        self.assertIn('tir', presents)
        self.assertIn('defense', presents)
        self.assertGreater(L.portee_radio(c), 0)
        return presents

    def mesurer(self, c, cible, t, p, observateur='bord'):
        precedent = PS.mesurer(c.graine, observateur, cible, t - 1, p, 5000., 800, 'capteur')
        piste = PS.mesurer(c.graine, observateur, cible, t, add(p, (0, 100, 0)), 5000., 900, 'capteur', precedent)
        c.societe.setdefault('pistes_spatiales', {}).setdefault(observateur, {})[cible] = piste
        return deepcopy(piste)

    def salve_lointaine(self):
        j, b, n = IM.ImpactsMonde().partie()
        c = j.c
        presentes = self.installer_postes(c)
        f = IM.ImpactsMonde().salve(b, n['id'], manque=True)
        t = H.instant(c)
        p, v = RS.etat_cible(c, 'bord', t)
        f.update(p=list(add(p, mul(b.ancrage.repere.ey, 2.2 * C))), v=list(v))
        f['piste']['instant'] = t - 1
        mesure = self.mesurer(c, n['id'], t, f['piste']['p'])
        return c, b, f, mesure, presentes['tir']

    def test_piste_recue_au_front_lumineux_avec_ou_sans_lecteur(self):
        c, b, f, mesure, emetteur = self.salve_lointaine()
        t = H.instant(c)
        ident, avant = f['id'], deepcopy(f['piste'])
        detache = Carriere.importer(json.loads(json.dumps(c.exporter(avec_activite=False))))

        def physique(dt):
            B3.avancer(c, dt / 60)
            b._voler_salve(b.salves.vue(f))

        # La portée de l'essai force un trajet de plusieurs secondes sans
        # modifier la portée des transmissions du catalogue.
        with patch.object(L, 'portee_radio', return_value=3 * C):
            Q.avancer_secondes(c, 1, physique=physique)
            Q.avancer_secondes(detache, 1, pas=20)
        self.assertEqual(f['piste'], avant)
        self.assertEqual(len(f['liaison_pistes']['ondes']), 1)
        reprise = Carriere.importer(json.loads(json.dumps(detache.exporter(avec_activite=False))))
        r = RS.projectiles(reprise)[ident]
        self.assertEqual(r['piste'], avant)
        self.assertEqual(len(r['liaison_pistes']['ondes']), 1)

        with patch.object(L, 'portee_radio', return_value=0):
            Q.avancer_secondes(c, 1, physique=physique)
            Q.avancer_secondes(reprise, 1, pas=20)
            self.assertEqual(r['piste'], avant)
            Q.avancer_secondes(c, 1, physique=physique)
            Q.avancer_secondes(reprise, 1, pas=20)
        self.assertEqual(H.instant(reprise), t + 3)
        self.assertEqual(r['piste'], mesure)
        self.assertEqual(r['reception_piste']['emission'], t)
        self.assertEqual(r['reception_piste']['instant'], t + 3)
        self.assertEqual(r['reception_piste']['emetteur'], emetteur)
        self.assertEqual(r, json.loads(json.dumps(f)))
        self.assertFalse(r['liaison_pistes']['ondes'])
        self.assertEqual(r['etat']['reserve'], f['etat']['reserve'])

    def test_pas_de_radio_sans_operateur_ni_depuis_une_autre_coque(self):
        c, _, f, _, emetteur = self.salve_lointaine()
        avant = deepcopy(f['piste'])
        ordre = c.vie['quarts']['gens'][emetteur]['ordre']
        c.vie['quarts']['gens'][emetteur]['ordre'] = None
        Q.avancer_secondes(c, 1)
        self.assertFalse(f['liaison_pistes']['ondes'])
        c.vie['quarts']['gens'][emetteur]['ordre'] = ordre
        c.vie['generation_coque'] = c.vie.get('generation_coque', 0) + 1
        with patch.object(L, 'portee_radio', return_value=3 * C):
            Q.avancer_secondes(c, 4, pas=20)
        self.assertEqual(f['piste'], avant)
        self.assertFalse(f['liaison_pistes']['ondes'])

    def test_message_hors_portee_expire_et_la_piste_reste(self):
        c, _, f, _, _ = self.salve_lointaine()
        avant = deepcopy(f['piste'])
        with patch.object(L, 'portee_radio', return_value=2 * C):
            Q.avancer_secondes(c, 1)
            self.assertEqual(len(f['liaison_pistes']['ondes']), 1)
            Q.avancer_secondes(c, 3, pas=20)
        self.assertEqual(f['piste'], avant)
        self.assertFalse(f['liaison_pistes']['ondes'])
        self.assertNotIn('reception_piste', f)

    def test_une_piste_plus_ancienne_ne_remplace_pas_une_observation_locale(self):
        c, _, f, mesure, _ = self.salve_lointaine()
        with patch.object(L, 'portee_radio', return_value=3 * C):
            Q.avancer_secondes(c, 1)
            recente = {**mesure, 'instant': H.instant(c), 'source': 'chercheur embarqué'}
            f['piste'] = recente
            Q.avancer_secondes(c, 3, pas=20)
        self.assertEqual(f['piste'], recente)
        self.assertNotIn('reception_piste', f)
        self.assertFalse(f['liaison_pistes']['ondes'])

    def test_contre_missile_recoit_la_mesure_du_pupitre(self):
        j, b, _ = IM.ImpactsMonde().partie()
        c = j.c
        presents = self.installer_postes(c)
        cible = IM.ImpactsMonde().salve(b, 'bord', ennemi=True, manque=True)
        t = H.instant(c)
        depart = self.mesurer(c, cible['id'], t - 1, cible['p'])
        f, = IN.lancer(c, 'bord', cible['id'], depart, 1, 1000, 1000)
        mesure = self.mesurer(c, cible['id'], t, cible['p'])
        avant = deepcopy(f['piste'])
        Q.avancer_secondes(c, 0)
        self.assertEqual(f['piste'], avant)
        Q.avancer_secondes(c, 1)
        self.assertEqual(f['piste'], mesure)
        self.assertEqual(f['reception_piste']['instant'], t + 1)
        self.assertEqual(f['reception_piste']['emetteur'], presents['defense'])
        self.assertEqual(f['cible'], cible['id'])
        self.assertFalse(f['liaison_pistes']['ondes'])

    def test_salve_entre_tiers_recoit_la_piste_de_sa_coque_sans_equipage(self):
        jeu, b, navire = IM.ImpactsMonde().partie()
        c, tiers = jeu.c, navire['id']
        coque = TD.coque(c, tiers)
        cible = next(n['id'] for n in c.societe['navires']
                     if n.get('coque') != coque['id'] and TD.coque(c, n['id']) is not None)
        coque['metier'] = 'rodeur'
        coque['axes'][list(CQ.AXES).index('automatisation')] = CQ.SEUL
        coque.pop('forme_physique', None)
        TD.materialiser(c, tiers)
        f = IM.ImpactsMonde().salve(b, 'bord', ennemi=True, manque=True)
        f['liens']['but'] = cible
        self.assertIn('liaison_pistes', f)
        self.assertEqual(f['liaison_pistes']['navire'], tiers)
        t = H.instant(c)
        source, v = RS.etat_cible(c, tiers, t)
        position_cible, _ = RS.etat_cible(c, cible, t)
        f.update(p=list(add(source, mul(b.ancrage.repere.ey, .25 * C))), v=list(v))
        f['piste']['instant'] = t - 1
        self.mesurer(c, cible, t, position_cible)
        LS.emettre(c)
        self.assertFalse(f['liaison_pistes']['ondes'])
        mesure = self.mesurer(c, cible, t, position_cible, observateur=tiers)

        plan = CN.dessiner(c.societe, c.bord.monde, coque)
        producteurs = {piece['type'] for _, piece in plan.tuiles()
                        if CT.TUILES[piece['type']].get('energie', 0) > 0}
        for panne, types in (('radio', {'transmissions'}), ('automate', {'automate'}), ('énergie', producteurs)):
            with self.subTest(panne=panne):
                endommage = deepcopy(plan)
                for _, piece in endommage.tuiles():
                    if piece['type'] in types:
                        piece['etat'] = 0
                traces = {**coque.get('traces', {}), **CN.traces(plan, endommage)}
                self.assertTrue(traces)
                with patch.dict(coque, traces=traces):
                    LS.emettre(c)
                    self.assertFalse(f['liaison_pistes']['ondes'])
        with patch.dict(coque, fin='detruit'):
            LS.emettre(c)
            self.assertFalse(f['liaison_pistes']['ondes'])

        monde_seul = Carriere.importer(c.exporter(avec_activite=False))
        Q.avancer_secondes(monde_seul, 1)
        r = RS.projectiles(monde_seul)[f['id']]
        self.assertEqual(r['piste'], mesure)
        self.assertEqual(r['reception_piste'], {'instant': t + 1, 'emission': t,
                                                'cible': cible, 'emetteur': coque['id']})

        LS.emettre(c)
        self.assertNotEqual(f['piste'], mesure)
        self.assertEqual(len(f['liaison_pistes']['ondes']), 1)
        coque['fin'] = 'detruit'
        reprise = Carriere.importer(json.loads(json.dumps(c.exporter(avec_activite=False))))
        Q.avancer_secondes(reprise, 1)
        apres = RS.projectiles(reprise)[f['id']]
        self.assertEqual(apres['piste'], mesure)
        self.assertEqual(apres['reception_piste'], r['reception_piste'])
        self.assertFalse(apres['liaison_pistes']['ondes'])

    def test_contre_missile_tiers_recoit_la_piste_sans_debiter_le_bord(self):
        jeu, b, _ = IM.ImpactsMonde().partie()
        c = jeu.c
        coque = creer_coque(c, militarisation=80, technique=80, automatisation=CQ.SEUL)
        voyage = N._lancer(c.societe, Random('relais-contre-tiers'), 'patrouille', coque['proprio'],
                           'Terre', 'Mars', RS.date_mois(c), coque=coque['id'])
        coque['lieu'] = None
        c.societe['navires'].append(voyage)
        tiers = voyage['id']
        TD.materialiser(c, tiers)
        menace = IM.ImpactsMonde().salve(b, 'bord', ennemi=True, manque=True)
        menace['liens']['but'] = tiers
        t = H.instant(c)
        position, vitesse = RS.etat_cible(c, tiers, t)
        menace.update(p=list(add(position, mul(b.ancrage.repere.ey, .25 * C))), v=list(vitesse))
        piste = self.mesurer(c, menace['id'], t - 1, menace['p'], observateur=tiers)
        stock_tiers, stock_bord = IN.disponible(c, tiers), IN.disponible(c, 'bord')
        contre, = IN.lancer(c, tiers, menace['id'], piste, 1, 1000, 1000)
        piste_depart = deepcopy(contre['piste'])
        self.assertEqual(IN.disponible(c, tiers), stock_tiers - 1)
        self.assertEqual(IN.disponible(c, 'bord'), stock_bord)
        mesure = self.mesurer(c, menace['id'], t, menace['p'], observateur=tiers)

        monde_seul = Carriere.importer(json.loads(json.dumps(c.exporter(avec_activite=False))))
        fiche = RS.projectiles(monde_seul)[contre['id']]
        self.assertEqual(fiche['piste'], piste_depart)
        Q.avancer_secondes(monde_seul, 1)
        self.assertEqual(fiche['piste'], mesure)
        self.assertEqual(fiche['reception_piste']['emetteur'], coque['id'])
        self.assertEqual(fiche['reception_piste']['instant'], t + 1)
        self.assertEqual(IN.disponible(monde_seul, tiers), stock_tiers - 1)
        self.assertEqual(IN.disponible(monde_seul, 'bord'), stock_bord)

    def test_sauvegarde_active_retrouve_la_meme_reception_apres_rupture(self):
        c, _, f, mesure, _ = self.salve_lointaine()
        ident, avant = f['id'], deepcopy(f['piste'])
        actif = Jeu(carriere=Carriere.importer(json.loads(json.dumps(c.exporter()))))
        self.assertIsNotNone(actif.b)
        with patch.object(L, 'portee_radio', return_value=3 * C):
            self.assertIsNone(actif.avancer_secondes(1)['refus'])
        self.assertEqual(actif.b.fin, 'rupture')
        sauvegarde = json.loads(json.dumps(actif.c.exporter()))
        repris = Jeu(carriere=Carriere.importer(sauvegarde))
        detache = Jeu(carriere=Carriere.importer(actif.c.exporter(avec_activite=False)))
        self.assertIsNotNone(repris.b)
        self.assertIsNone(detache.b)
        for j in (actif, repris, detache):
            fiche = RS.projectiles(j.c)[ident]
            self.assertEqual(fiche['piste'], avant)
            self.assertIsNone(j.avancer_secondes(2)['refus'])
            self.assertEqual(fiche['piste'], mesure)
            self.assertIsNone(j.b)
        # La restitution retire la sélection de l'ancien lecteur. Le monde seul
        # ne restitue aucun lecteur et conserve la référence de présentation.
        seule = RS.projectiles(detache.c)[ident]
        self.assertIsNotNone(seule['engagement'])
        self.assertEqual(RS.projectiles(repris.c)[ident], seule | {'engagement': None})
        self.assertEqual(RS.projectiles(actif.c)[ident], seule | {'engagement': None})
