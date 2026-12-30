"""De vrais dépôts Git locaux, sans réseau ni droits d'écriture sur GitHub."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from outils.garde_branche import controler, Divergence, main


class GardeBranche(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / 'travail'
        self.remote = self.root / 'distant.git'
        self.repo.mkdir()
        self.git('init', '-q', '--initial-branch=main')
        self.git('config', 'user.name', 'Agent de test')
        self.git('config', 'user.email', 'agent@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.git('config', 'core.hooksPath', '/dev/null')
        (self.repo / 'source.txt').write_text('base\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'base')
        self.base = self.git('rev-parse', 'HEAD')
        self.tree = self.git('rev-parse', 'HEAD^{tree}')
        self.git('init', '-q', '--bare', str(self.remote))
        self.git('remote', 'add', 'origin', str(self.remote))
        self.git('push', '-q', 'origin', 'HEAD:refs/heads/main', 'HEAD:refs/heads/session')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args], stderr=subprocess.DEVNULL, text=True).strip()

    def controle(self, **kw):
        return controler(self.repo, 'session', self.base, kw.pop('arbre', self.tree),
                         session='session-test', base_attendue=self.base, **kw)

    def nouveau(self):
        (self.repo / 'source.txt').write_text('nouveau\n')
        self.git('commit', '-qam', 'Session-Agent: imitation du même auteur')
        return self.git('rev-parse', 'HEAD'), self.git('rev-parse', 'HEAD^{tree}')

    def test_tetes_et_arbre_exacts(self):
        preuve = self.controle()
        self.assertEqual(preuve['references_distantes']['refs/heads/session'], self.base)
        self.assertEqual(preuve['arbre_local'], self.tree)

    def test_un_auteur_identique_ne_dispense_pas_du_controle(self):
        _, tree = self.nouveau()
        self.git('push', '-q', 'origin', 'HEAD:refs/heads/session')
        with self.assertRaisesRegex(Divergence, 'distante'):
            self.controle(arbre=tree)

    def test_un_nouveau_main_invalide_la_combinaison(self):
        _, tree = self.nouveau()
        self.git('push', '-q', 'origin', 'HEAD:refs/heads/main')
        with self.assertRaisesRegex(Divergence, 'distante'):
            self.controle(arbre=tree)

    def test_branche_supprimee_refusee(self):
        self.git('push', '-q', 'origin', ':refs/heads/session')
        with self.assertRaises(Divergence):
            self.controle()

    def test_source_modifiee_refusee(self):
        (self.repo / 'source.txt').write_text('autre\n')
        with self.assertRaises(Divergence):
            self.controle()

    def test_index_modifie_refuse(self):
        (self.repo / 'source.txt').write_text('autre\n')
        self.git('add', '.')
        with self.assertRaises(Divergence):
            self.controle()

    def test_fichier_python_non_suivi_refuse(self):
        (self.repo / 'intrus.py').write_text('pass\n')
        with self.assertRaises(Divergence):
            self.controle()

    def test_autre_arbre_refuse(self):
        self.nouveau()
        with self.assertRaisesRegex(Divergence, 'Arbre local'):
            self.controle()

    def test_distant_inaccessible_refuse_sans_repli_cache(self):
        self.git('remote', 'set-url', 'origin', str(self.root / 'absent.git'))
        with self.assertRaises(Divergence):
            self.controle()

    def test_sha_invalide_refuse(self):
        with self.assertRaises(Divergence):
            self.controle(arbre='main')

    def test_recu_non_ecrasable(self):
        preuve = self.root / 'recu.json'
        args = ['--racine', str(self.repo), '--branche', 'session', '--attendu', self.base,
                '--arbre', self.tree, '--session', 'session-test', '--recu', str(preuve)]
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main(args), 0)
            texte = preuve.read_text()
            self.assertEqual(main(args), 2)
        self.assertEqual(preuve.read_text(), texte)

    def test_recu_dans_sources_refuse(self):
        with redirect_stderr(StringIO()):
            self.assertEqual(main(['--racine', str(self.repo), '--branche', 'session',
                                  '--attendu', self.base, '--arbre', self.tree,
                                  '--session', 'session-test', '--recu', str(self.repo / 'recu.json')]), 2)
        self.assertFalse((self.repo / 'recu.json').exists())
