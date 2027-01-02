"""Le pupitre est un habillage du client de carrière, servi sur la même origine."""
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from vaisseau.serveur import creer_serveur


class RessourcesPupitre(unittest.TestCase):
    def test_ressources_de_carriere_locales_uniquement(self):
        # Aucun accès à l'état de la carrière n'est nécessaire pour lire le décor.
        with creer_serveur(jeu=object()) as serveur:
            fond = Thread(target=serveur.serve_forever, daemon=True)
            fond.start()
            self.addCleanup(fond.join)
            base = f"http://127.0.0.1:{serveur.server_port}/"
            try:
                for fichier, mime in (("pupitre.js", "text/javascript"), ("pupitre.css", "text/css"),
                                      ("illustrations/quart.webp", "image/webp"),
                                      ("illustrations/ciel.webp", "image/webp")):
                    with self.subTest(fichier=fichier):
                        with urlopen(base + fichier) as rep:
                            self.assertEqual(rep.headers.get_content_type(), mime)
                            debut = rep.read(12)
                            self.assertTrue(debut)
                            if mime == "image/webp":
                                self.assertEqual(debut[:4] + debut[8:], b"RIFFWEBP")
                        for entetes in ({"Origin": "https://example.org"}, {"Host": "example.org"}):
                            with self.assertRaises(HTTPError) as refus:
                                urlopen(Request(base + fichier, headers=entetes))
                            self.assertEqual(refus.exception.code, 403)
                with self.assertRaises(HTTPError) as refus:
                    urlopen(base + "illustrations/inconnue.webp")
                self.assertEqual(refus.exception.code, 404)
            finally:
                serveur.shutdown()
