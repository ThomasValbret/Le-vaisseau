"""Une page Qt appelle le même contrôleur, avec les mêmes droits que le Web."""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch
from urllib.request import urlopen, Request

from chantier import horloge as H
from chantier.carriere import Carriere
from tests.passerelle_qt import Fenetre
from vaisseau import campagne
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


class Parite(unittest.TestCase):
    def setUp(self):
        self.jeu = Jeu(graine='parole')
        self.p = PartieHybride(self.jeu.c, jeu=self.jeu)

    def ouvrir(self):
        w = Fenetre(self.jeu)
        self.addCleanup(w.close)
        return w

    def test_cadence_et_pause_en_vue_2d_sans_jouer_la_scene(self):
        j = self.jeu
        j._lancer(lambda lire, ecrire: campagne._livrer_abordage(j.c, "prendre", 0, lire, ecrire))
        try:
            instant, minute = H.instant(j.c), j.a.pas
            w = self.ouvrir()
            self.assertEqual((H.instant(j.c), w.js("vitesse")), (instant, 0))
            w.pas(1)
            self.assertEqual((H.instant(j.c), j.a.pas), (instant + 1, minute))
            w.action("taper('fin')")
            self.assertEqual(j.a.pas, minute + 1)
        finally:
            if j.fil:
                j._repondre("rendre")

    def test_pause_volontaire_et_decision_reportee_en_vue_3d(self):
        j = self.jeu
        self.p.partir()
        j.c._parvenir()
        etape, instant = j.c.etape(), H.instant(j.c)
        w = self.ouvrir()
        w.js("$('vue3d').click()")
        w.pas(5)
        w.pas(5)
        self.assertEqual(H.instant(j.c), instant + 10)
        w.voir_interieur()
        w.actualiser()
        self.assertEqual((H.instant(j.c), w.js("vitesse")), (instant + 10, 0))
        self.assertIs(j.c.etape(), etape)

    def test_passerelle_complete_meme_jeu_et_une_seule_horloge(self):
        avant = H.instant(self.jeu.c)
        w = self.ouvrir()
        self.assertIs(w.jeu.c, self.p.c)
        self.assertIs(w.jeu.c.bord3d, self.p.sim)
        self.assertEqual(H.instant(self.jeu.c), avant)
        w.pas(1)
        self.assertEqual(H.instant(self.jeu.c), avant + 1)
        w.agir({'type': 'homme', 'action': 'horaire', 'nom': 'Maud', 'quart': 'nuit'})
        self.assertEqual(self.p.c.vie['quarts']['gens']['Maud']['quart'], 'nuit')
        for k in ("commandement", "port", "rapports", "medical", "equipage", "travail",
                  "vie", "monde", "passerelle", "postes"):
            w.onglet(k)
            self.assertTrue(w.panneau().strip(), k)

    def test_panneaux_n_affichent_pas_les_etats_bruts_non_recus(self):
        e = deepcopy(self.jeu.etat())
        with patch.object(self.jeu, 'etat', return_value=e):
            w = self.ouvrir()
            w.onglet("rapports")
            avant = w.panneau()
            self.p.sim.vol._vitesse((123456., 98765., 54321.))
            self.p.c.noter('SECRET DU SOLVEUR')
            w.actualiser()
            self.assertEqual(avant, w.panneau())
            self.assertNotIn('SECRET DU SOLVEUR', w.js("document.body.innerText"))

    def test_choix_conditionnels_ne_fuient_pas_et_gardent_leur_numero(self):
        e = deepcopy(self.jeu.etat())
        e['decision'] = {'texte': 'Décision reçue', 'choix': [{'n': 3, 'texte': 'Choix public', 'refus': None}]}
        self.p.c.mission = {'contenu': {'id': 'libre', 'etapes': [{'choix': [{'texte': 'SECRET'}]}]}, 'etape': 0}
        with patch.object(self.jeu, 'etat', return_value=e):
            w = self.ouvrir()
            self.assertEqual(w.js("[...$('decision').querySelectorAll('.choix button')].map(b=>b.textContent)"), ['Choix public'])
            self.assertNotIn('SECRET', w.panneau())
            with patch.object(self.jeu, "agir", return_value=e) as agir:
                w.bouton("Choix public", "#decision")
                self.assertEqual(agir.call_args.args[0]["ligne"], "3")

    def test_meme_action_par_api_et_passerelle(self):
        w = self.ouvrir()
        autre = Jeu(carriere=Carriere.importer(deepcopy(self.jeu.c.exporter())))
        action = {'type':'homme','action':'horaire','nom':'Solène','quart':'nuit'}
        w.agir(action)
        autre.agir(action)
        self.assertEqual(w.jeu.c.exporter(), autre.c.exporter())

    def test_http_et_webengine_en_2d_et_3d_partagent_donnees_et_actions(self):
        w = self.ouvrir()
        url = f'http://127.0.0.1:{w.service.serveur.server_port}'
        t = H.instant(self.jeu.c)
        def poster(d):
            with urlopen(url + '/etat') as r:
                etat = json.load(r)
            d.update(revision=etat['revision'], session_temps=etat['session_temps'])
            with urlopen(Request(url + '/commande', json.dumps(d).encode(),
                                 {'Content-Type':'application/json'})) as reponse:
                return json.load(reponse)
        jeton = poster(dict(type='controle_temps', faire='prendre', fenetre='recette'))['ticket_temps']
        e = poster(dict(type='temps', secondes=1, fenetre='recette', ticket_temps=jeton))
        self.assertIsNone(e['refus'])
        self.assertEqual(H.instant(self.jeu.c), t + 1)
        w.js("$('vue3d').click()")
        # L’autre fenêtre a avancé. Le premier clic sur la vue périmée
        # resynchronise sans accorder de nouveau ticket ni jouer la durée.
        w.js("demander(controleTemps('prendre')), null")
        w.attendre("etat.perimee && !occupe")
        self.assertIsNone(w.js("ticketTemps"))
        self.assertEqual(H.instant(self.jeu.c), t + 1)
        w.actualiser()
        self.assertEqual(w.js("etat.rapports_bord"), e['rapports_bord'])
        self.assertIs(w.jeu.c, self.p.c)
        w.agir({'type':'homme','action':'horaire','nom':'Maud','quart':'nuit'})
        with urlopen(url+'/etat') as reponse:
            e = json.load(reponse)
        self.assertEqual(next(p for p in e['gens'] if p['nom']=='Maud')['quart'], 'nuit')
        self.assertEqual(H.instant(self.jeu.c), t + 1)
