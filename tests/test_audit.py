"""Les constats de l'audit du 25 décembre 2026 qui touchent le code : sauvegarde, vaisseau par défaut, graine."""

import json
import unittest
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

try:
    import resource
except ImportError:      # Windows
    resource = None

from chantier import interface as I
from chantier.carriere import Carriere
from chantier.fichiers import ecrire
from vaisseau import __main__ as M
from vaisseau import sauvegarde as SV
from vaisseau.jeu import Jeu
from vaisseau.partie3d import Partie3D
from vaisseau.partie_hybride import PartieHybride


@contextmanager
def disque_plein(octets=2000):
    """Le système refuse d'écrire au-delà : l'écriture s'arrête vraiment au milieu du fichier."""
    avant = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (octets, avant[1]))
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, avant)


class Sauvegarde(unittest.TestCase):
    def setUp(self):
        dossier = TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier = Path(dossier.name)
        self.fichier = self.dossier / "partie.json"

    @unittest.skipUnless(resource, "il faut pouvoir limiter la taille d'un fichier")
    def test_une_ecriture_coupee_laisse_la_sauvegarde_precedente(self):
        c = Carriere("parole")
        jeu, hybride, banc = Jeu(), PartieHybride(c), Partie3D.nouvelle()
        jeu.fichier = self.fichier
        for nom, sauver in (("page", lambda: jeu.agir({"type": "sauver"})), ("terminal", lambda: I.executer(c, f"sauver {self.fichier}")),
                            ("vue 3D", lambda: hybride.sauver(self.fichier)), ("banc 3D", lambda: banc.sauver(self.fichier))):
            with self.subTest(nom):
                self.fichier.write_text('{"bonne": true}', encoding="utf-8")
                with disque_plein():
                    try:
                        sauver()
                    except OSError:
                        pass
                self.assertEqual(json.loads(self.fichier.read_text(encoding="utf-8")), {"bonne": True})
                self.assertEqual([f.name for f in self.dossier.iterdir()], ["partie.json"])

    @unittest.skipUnless(resource, "il faut pouvoir limiter la taille d'un fichier")
    def test_la_page_dit_que_la_sauvegarde_a_echoue(self):
        j = Jeu()
        j.agir({"type": "sauver", "fichier": str(self.fichier)})
        with disque_plein():
            refus = j.agir({"type": "sauver", "fichier": str(self.dossier / "autre.json")})["refus"]
        self.assertIn("précédente", refus)
        self.assertEqual(j.fichier, self.fichier)

    def test_ecrire_suit_un_lien_et_garde_les_droits(self):
        self.fichier.write_text("avant", encoding="utf-8")
        self.fichier.chmod(0o640)
        lien = self.dossier / "lien.json"
        try:
            lien.symlink_to(self.fichier)
        except OSError:
            self.skipTest("pas de liens ici")
        droits = self.fichier.stat().st_mode
        ecrire(lien, "après")
        self.assertTrue(lien.is_symlink())
        self.assertEqual(self.fichier.read_text(encoding="utf-8"), "après")
        self.assertEqual(self.fichier.stat().st_mode, droits)


class VaisseauParDefaut(unittest.TestCase):
    def test_sans_fichier_on_montre_le_vaisseau_de_depart(self):
        neuf = Carriere("parole").vaisseau.exporter()
        self.assertEqual(SV.lire_plan(None)["plan"], neuf)
        self.assertEqual(SV.ouvrir(None)["vaisseau"], neuf)

    def test_le_plan_lisible_ne_transmet_pas_l_identite_des_composants(self):
        c = Carriere("parole")
        donnees = c.exporter()
        self.assertIn("composant_id", donnees["vaisseau"]["tuiles"][0])
        with TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "carriere.json"
            fichier.write_text(json.dumps(donnees), encoding="utf-8")
            self.assertEqual(SV.lire_plan(fichier)["plan"], c.vaisseau.exporter())
            self.assertEqual(SV.ouvrir(fichier), donnees)


class Graine(unittest.TestCase):
    def test_l_aide_dit_ce_que_fait_chaque_mode(self):
        aide = " ".join(M.arguments().format_help().split())
        self.assertIn("parole pour la carrière", aide)
        with mock.patch("vaisseau.serveur.lancer") as lancer, TemporaryDirectory() as dossier, mock.patch("vaisseau.lancement.choisir", return_value="web"), \
                mock.patch.object(Path, "cwd", return_value=Path(dossier)):
            for args in ([], ["--client", "web"], ["--sans-navigateur"]):
                with mock.patch("sys.argv", ["vaisseau", *args]):
                    M.main()
                jeu = lancer.call_args.kwargs["jeu"]
                self.assertIsNone(jeu.c)
                self.assertEqual(jeu.etat()["graine"], "parole")
                fait = jeu.agir({"type": "partie", "faire": "generer", "graine": "parole", "confirmation": True})
                self.assertIsNone(fait["refus"])
                self.assertEqual(jeu.c.graine, "parole")


if __name__ == "__main__":
    unittest.main()
