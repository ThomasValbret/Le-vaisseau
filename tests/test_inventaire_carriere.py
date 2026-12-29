"""Le registre est complet pour ses sources annoncées, pas un certificat de jeu."""
import json
from collections import Counter
from pathlib import Path
import unittest
from outils import inventaire_carriere as I

class Inventaire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = I.inventaire()

    def test_tous_les_catalogues_sont_recenses_et_references_valides(self):
        from technologies.catalogue import TECHNOS
        from objets.catalogue import OBJETS
        self.assertEqual({t['id'] for t in self.d['technologies']}, set(TECHNOS))
        self.assertEqual({o['id'] for o in self.d['objets']}, set(OBJETS))
        for genre in ('technologies','objets'):
            for e in self.d[genre]:
                self.assertTrue((I.RACINE / e['source'].split(':')[0]).is_file(), e['source'])
        for f in self.d['features']:
            for p in f['sources'] + f['tests']:
                self.assertTrue((I.RACINE / p).is_file(), p)

    def test_reserve_explicitement_non_certifiee_et_correspondances_sans_doublon(self):
        from technologies.catalogue import TECHNOS
        for x in self.d['correspondances_technologies_prevues']:
            self.assertTrue(x['limite'])
            self.assertTrue(all(k in TECHNOS for k in x['technologies']), x)
        self.assertTrue(all(x['statut'] in ('reserve_a_rapprocher','historique_a_rapprocher') for x in self.d['propositions']))
        self.assertGreaterEqual(sum(x['section']=='1. Évènements à bord' for x in self.d['propositions']),24)
        self.assertGreaterEqual(sum(x['section']=='2. Missions' for x in self.d['propositions']),22)

    def test_aucune_histoire_du_corpus_annonce_n_est_perdue(self):
        from chantier.missions import MISSIONS
        from chantier.passes import HISTOIRES, SITUATIONS, DEMANDES
        from chantier.occasions import MODELES
        h=self.d['histoires_codees']
        self.assertEqual(len(h),len(MISSIONS)+len(HISTOIRES)+len(SITUATIONS)+len(DEMANDES)+len(MODELES)+2)
        self.assertEqual(len({(e['type'],e['id']) for e in h}),len(h))
        self.assertTrue(all(e['raccord'] and e['source'] for e in h))

    def test_la_proposition_ancienne_reste_un_suivi_pas_une_fusion(self):
        from technologies.catalogue import TECHNOS
        from objets.catalogue import OBJETS
        p=self.d['proposition_externe']
        self.assertEqual(p['comptes'], dict(Counter(f"{e['type']}:{e['difference']}" for e in p['entrees'])))
        self.assertEqual(len({(e['type'], e['id'], e['difference']) for e in p['entrees']}), len(p['entrees']))
        self.assertTrue(all(e['source'] and e['cible_naturelle'] and e['raison'] for e in p['entrees']))
        for e in p['entrees']:
            if e['statut']=='repris_adapte_teste':
                self.assertIn(e.get('cible_id', e['id']), {'technologies':TECHNOS,'objets':OBJETS}[e['type']])

    def test_document_genere_correspond_au_code(self):
        self.assertEqual(I.markdown(self.d),(I.REGISTRE.parent/'inventaire.md').read_text(encoding='utf-8'))

    def test_dependances_sans_cycle_et_references_existantes(self):
        dep = {x['id']: x for x in self.d['dependances']}
        self.assertEqual(len(dep), len(self.d['dependances']))
        termine, pile = set(), set()
        def visiter(k):
            self.assertIn(k, dep)
            self.assertNotIn(k, pile, 'cycle de dépendance')
            if k in termine: return
            pile.add(k)
            for parent in dep[k]['depend_de']: visiter(parent)
            pile.remove(k); termine.add(k)
        for k in dep: visiter(k)
        self.assertEqual(termine, set(dep))

    def test_dependance_testee_n_est_pas_une_cloture_sans_critere(self):
        for d in self.d['dependances']:
            self.assertTrue(d['critere'] and d['limite'])
            for chemin in d['sources'] + d['tests']:
                self.assertTrue((I.RACINE / chemin).is_file(), chemin)
            if d['statut'] == 'raccord_teste': self.assertTrue(d['tests'])

    def test_statuts_de_dependances_sont_documentes(self):
        statuts = json.loads(I.REGISTRE.read_text(encoding='utf-8'))['statuts']
        for d in self.d['dependances']:
            self.assertIn(d['statut'], statuts)
            self.assertTrue(statuts[d['statut']])

if __name__=='__main__':
    unittest.main()
