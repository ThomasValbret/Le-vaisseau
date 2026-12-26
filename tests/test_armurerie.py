import json
import unittest
from unittest.mock import patch

from chantier import allegeance as A
from chantier import armurerie as AM
from chantier import contenu as C
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.interface import AIDE, executer
from chantier.vaisseau import Interdit
from objets.catalogue import OBJETS
from societe import arsenal as W
from societe.catalogue import org

G = "nucleaire"


def partie(graine="armes", confiance=100):
    """À quai sur Terre, avec un détenteur connu, et sans traité."""
    c = Carriere(graine)
    a = c.societe["armes"]
    a["traites"] = {}
    for x in a["detenteurs"][G].values():
        x["secret"] = False
    for o in c.societe["orgs"]:
        c.societe["orgs"][o]["politiques"] = []
        c.contacts[o] = confiance
    return c


def mission(c, voie):
    AM.viser(c, G)
    return next(m for m in AM.offres(c) if m["voie"] == voie)


def jouer(c, m, choisir):
    """Va au bout de la mission. choisir(options) rend le numéro du choix."""
    c.choisie = json.loads(json.dumps(m))
    with patch.object(Carriere, "empechements", return_value=[]):
        c.partir()
    for _ in range(20):
        if not c.mission:
            return
        c.choisir(choisir(c.choix()))
    raise AssertionError("mission sans fin")


def bonne(options):
    return next(i for i, (x, obstacle) in enumerate(options, 1) if not obstacle and not x["effets"].get("manque"))


def mauvaise(options):
    return next((i for i, (x, obstacle) in enumerate(options, 1) if not obstacle and x["effets"].get("manque")), 1)


def armee(voie="autorisation", secret=False, **plus):
    c = partie()
    aupres = c.societe["pouvoir"]["ONU"]
    c.societe["armes"]["detenteurs"][G][W.BORD] = {"voie": voie, "aupres": aupres, "depuis": 0, "secret": secret, **plus}
    AM.soute(c)["torpille_fission"] = 2
    return c


class Armurerie(unittest.TestCase):
    def test_l_argent_ne_suffit_pas(self):
        c = partie(confiance=0)
        c.credits = 10 ** 6
        with self.assertRaisesRegex(Interdit, "titre"):
            AM.armer(c, "torpille_fission")
        self.assertEqual(AM.catalogue(c), {})
        self.assertEqual(AM.offres(c), [])
        AM.viser(c, G)
        self.assertLessEqual({m["voie"] for m in AM.offres(c)}, {"vol"})

    def test_chaque_voie_a_une_issue_pour_tous(self):
        for voie in (*AM.NOMS,):
            for _, choix in AM._scenes(voie, 3000):
                self.assertTrue(any(not {"exige", "poste"} & set(x) and x["effets"].get("credits", 0) >= 0 for x in choix), voie)
                for x in choix:
                    self.assertIn(x.get("exige", "coque"), C.TUILES)
                    self.assertIn(x.get("poste", "second"), C.POSTES)

    def test_la_confiance_mene_a_un_titre(self):
        for voie, secret in (("autorisation", False), ("partage", False), ("parrain", True)):
            c = partie()
            c.credits = 20000
            for o in c.societe["orgs"].values():
                o["franchise"] = 40
            jouer(c, mission(c, voie), bonne)
            x = W.titre(c.societe, W.BORD, G)
            self.assertEqual((x["voie"], x["secret"]), (voie, secret))
            self.assertEqual(AM.soute(c), {"torpille_fission": AM.NEUVES})
            self.assertIsNone(c.societe["armes"]["vise"])
            self.assertEqual("rappel" in x, voie == "parrain")

    def test_on_n_autorise_pas_ce_qui_n_existe_pas(self):
        c = partie()
        c.bord.monde.connues.pop("arme_antimatiere", None)
        self.assertEqual(AM.voies(c, "antimatiere"), [])
        c.bord.monde.connues["arme_antimatiere"] = (0, "Terre")
        self.assertTrue(AM.voies(c, "antimatiere"))

    def test_echouer_ne_donne_rien(self):
        c = partie()
        jouer(c, mission(c, "autorisation"), mauvaise)
        self.assertEqual(W.titres(c.societe, W.BORD), ())
        self.assertFalse(AM.soute(c))

    def test_un_vol_se_fait_sans_ami(self):
        c = partie(confiance=0)
        c.credits = 50000
        m = mission(c, "vol")
        self.assertNotEqual(m["client"], m["aupres"])
        jouer(c, m, bonne)
        self.assertTrue(W.titre(c.societe, W.BORD, G)["secret"])

    def test_acheter_ou_fabriquer(self):
        c = armee()
        c.credits = 50000
        with patch.object(AM, "accessibles", return_value={"torpille_fission": "acheter", "torpille_fusion": "acheter"}):
            self.assertEqual(AM.armer(c, "torpille_fusion")[0], "acheter") if AM.places(c) > 2 else None
            AM.soute(c).clear()
            avant = c.credits
            comment, prix = AM.armer(c, "torpille_fission", 2)
            self.assertEqual((comment, c.credits), ("acheter", avant - prix))
            with self.assertRaisesRegex(Interdit, "soute"):
                AM.armer(c, "torpille_fission", 9)
            AM.soute(c).clear()
            c.societe["armes"]["detenteurs"][G][W.BORD]["secret"] = True
            with self.assertRaisesRegex(Interdit, "marchand"):
                AM.armer(c, "torpille_fission")

    def test_le_secret_tombe_et_les_ports_se_ferment(self):
        c = armee("vol", True)
        chef = c.societe["pouvoir"]["Mars"]
        c.societe["armes"]["traites"][G] = [chef]
        avant = T.contact(c, chef)
        self.assertNotIn("Mars", [l for l in C.LIEUX if A.refuse(c, l)])
        self.assertIn("Mars", AM._reveler(c, G))
        self.assertIn("Mars", [l for l in C.LIEUX if A.refuse(c, l)])
        self.assertLess(T.contact(c, chef), avant)
        self.assertTrue(any("Mars refuse" in x for x in T.obstacles(c, {"de": "Terre", "vers": "Mars"})))
        self.assertNotEqual(c.mission_suivante()["vers"], "Mars")
        AM.desarmer(c, G)
        self.assertFalse(AM.soute(c))
        self.assertNotIn("Mars", [l for l in C.LIEUX if A.refuse(c, l)])

    def test_le_temps_use_le_secret(self):
        c, vus = armee("vol", True), 0
        for _ in range(600):
            c.monde["mois"] += 1
            vus += len(AM.mois(c))
            if not W.titre(c.societe, W.BORD, G)["secret"]:
                break
        self.assertEqual(vus, 1)

    def test_une_dette_se_rappelle(self):
        c = armee("parrain", True, rappel=0)
        x = W.titre(c.societe, W.BORD, G)
        x["aupres"] = next(o for o in c.societe["orgs"] if org(c.societe, o).lieu == "Terre")
        m = AM.offres(c)[0]
        self.assertEqual(m["voie"], "dette")
        c.credits = 50000
        jouer(c, m, bonne)
        self.assertIsNone(x["rappel"])
        x["rappel"], x["secret"] = 0, True
        c.monde["mois"] = AM.PATIENCE + 1
        self.assertTrue(AM.mois(c))
        self.assertFalse(x["secret"])

    def test_l_allie_reprend_ce_qu_il_a_confie(self):
        c = armee()
        c.contacts[W.titre(c.societe, W.BORD, G)["aupres"]] = -100
        self.assertEqual(len(AM.mois(c)), 1)
        self.assertEqual((W.titres(c.societe, W.BORD), AM.soute(c)), ((), {}))

    def test_montrer_ou_tirer(self):
        combat = {"moment": "route", "texte": "?", "but": "voler", "force": 0, "choix": [{"texte": "Se battre", "suite": ".", "effets": {"choc": 1}, "combat": "assaut"}]}
        m = {"id": "contrat", "type": "x", "etapes": [combat]}
        self.assertIs(AM.preparer(partie(), m), m)
        c = armee("vol", True)
        k = next(k for k, y in c.societe["habitats"].items() if y["population"] > 1 and not y.get("secret"))
        m = AM.preparer(c, {**m, "besoin": "attaquer", "etape": {"id": k}})
        self.assertEqual(len(combat["choix"]), 1)
        _, montrer, tirer = m["etapes"][0]["choix"]
        AM.appliquer(c, montrer["effets"])
        self.assertFalse(W.titre(c.societe, W.BORD, G)["secret"])
        self.assertEqual(AM.soute(c)["torpille_fission"], 2)
        avant, onu = sum(c.contacts.values()), c.relations["ONU"]
        AM.appliquer(c, tirer["effets"])
        self.assertEqual(AM.soute(c)["torpille_fission"], 1)
        self.assertEqual(W.titre(c.societe, W.BORD, G)["voie"], "frappe")
        self.assertEqual(c.monde["faits"][-1]["type"], "frappe")
        self.assertLess(sum(c.contacts.values()), avant)
        self.assertLess(c.relations["ONU"], onu - 30)
        self.assertEqual(AM.appliquer(c, {"choc": 1}), [])

    def test_les_commandes_et_la_sauvegarde(self):
        c = partie()
        self.assertIn("armurerie", AIDE)
        self.assertIn("(visées)", executer(c, "viser nucleaire")[1])
        self.assertIn(AM.NOMS["autorisation"], executer(c, "missions")[1])
        for ligne in ("viser", "viser lune", "armer x", "armer torpille_fission deux", "desarmer nucleaire", "armurerie", "viser rien"):
            self.assertTrue(executer(c, ligne)[1])
        c = armee()
        copie = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(AM.soute(copie), {"torpille_fission": 2})
        self.assertIn("2 ×", executer(copie, "armurerie")[1])
        self.assertEqual(set(AM.PREMIERE), set(W.REGIMES))
        self.assertTrue(all(OBJETS[k].details["politique"] == g for g, k in AM.PREMIERE.items()))


if __name__ == "__main__":
    unittest.main()
