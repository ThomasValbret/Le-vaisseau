"""Le registre est complet pour ses sources annoncées, pas un certificat de jeu."""
import json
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
        p=self.d['proposition_externe']
        self.assertEqual(p['comptes'],{'technologies:ajout_propose':56,'objets:modification_proposee':64,'objets:ajout_propose':168})
        self.assertEqual(sum(e['statut']=='repris_adapte_teste' for e in p['entrees']),5)
        self.assertTrue(all(e['source'] and e['cible_naturelle'] and e['raison'] for e in p['entrees']))

    def test_document_genere_correspond_au_code(self):
        self.assertEqual(I.markdown(self.d),(I.REGISTRE.parent/'inventaire.md').read_text(encoding='utf-8'))

if __name__=='__main__':
    unittest.main()
