import json
import unittest
from unittest.mock import patch

from chantier import flotte
from chantier.carriere import Carriere
from vaisseau import campagne
from vaisseau.abordage import BUTS, DUREE, Abordage, executer_abordage, texte_abordage
from vaisseau.campagne import appliquer_abordage, tour
from vaisseau.moteur import OrdreInvalide


def abordage(but="voler", force=0, graine="t", cyber="aucun", **etat):
    d = Carriere("t").exporter()
    d.update(etat)
    return Abordage(d, but, force, graine, cyber)


def tenir(a):
    """Tout le monde auprès du but, porte verrouillée."""
    while not a.fin:
        a.ordre_central("verrouiller", a.cible())
        a.jouer()
    return a


def desarmer(a):
    for q in a.gens.values():
        q["sante"] = 100
    return a


class Regles(unittest.TestCase):
    def test_tous_les_vaisseaux_se_laissent_aborder_et_dessiner(self):
        for modele in flotte.MODELES:
            c = Carriere("t")
            if modele != flotte.ORIGINE:
                c.vaisseau = flotte.composer(modele)
            for but in BUTS:
                a = Abordage(c.exporter(), but, 3)
                self.assertTrue(all(a.chemin(g["lieu"], a.cible()) is not None for g in a.groupes), modele)
                while not a.fin:
                    texte_abordage(a)
                    a.jouer()
                self.assertLessEqual(a.pas, DUREE)

    def test_meme_graine_meme_abordage(self):
        self.assertEqual(tenir(abordage(force=2)).journal, tenir(abordage(force=2)).journal)

    def test_sans_defense_chaque_but_a_son_effet(self):
        for but, b in BUTS.items():
            a = desarmer(abordage(but))
            while not a.fin:
                a.jouer()
            self.assertEqual((a.fin, a.sort), ("pris", b["sort"]))

    def test_une_porte_verrouillee_retarde(self):
        libre, close = desarmer(abordage()), desarmer(abordage())
        while not libre.fin:
            libre.jouer()
        close.ordre_central("verrouiller", close.cible())
        while not close.fin:
            close.jouer()
        self.assertGreater(close.pas, libre.pas)
        self.assertEqual((len(close.ouvertes), len(libre.ouvertes)), (1, 0))

    def test_ils_suivent_la_depeche_que_l_on_deplace(self):
        a = abordage()
        a.groupes = []
        loin = next(k for k in a.noms if len(a.chemin(a.cible(), k) or ()) >= 2)
        a.ordonner("A", "porter", loin)
        a._juger = lambda: None
        for _ in range(10):
            a.jouer()
        self.assertEqual(a.cible(), loin)
        self.assertEqual(a.equipes[a.porteur]["lieu"], loin)

    def test_brouiller_demande_un_hacker_et_fige(self):
        with self.assertRaises(OrdreInvalide):
            abordage().ordre_central("brouiller", 0)
        figes = 0
        for i in range(20):
            a = abordage(cyber="equipe_rouge", graine=str(i))
            a.ordre_central("brouiller", a.groupes[0]["lieu"])
            a.jouer()
            figes += a.groupes[0]["fige"]
        self.assertGreater(figes, 10)

    def test_sans_transmissions_on_voit_moins_et_les_portes_n_obeissent_plus(self):
        d = Carriere("t").exporter()
        for t in d["vaisseau"]["tuiles"]:
            if t["type"] == "transmissions":
                t["etat"] = 0
        a = desarmer(Abordage(d))
        self.assertIsNone(a.vus(a.groupes[0]["lieu"]))
        with self.assertRaises(OrdreInvalide):
            a.ordre_central("verrouiller", 0)
        self.assertIn("automates : ?", texte_abordage(a))

    def test_bruler_ou_rendre(self):
        a = abordage("changer")
        a.bruler()
        self.assertEqual((a.fin, a.sort), ("brulee", "detruite"))
        a = abordage("prendre")
        with self.assertRaises(OrdreInvalide):
            a.bruler()
        a.rendre()
        self.assertEqual((a.fin, a.sort), ("reddition", None))
        with self.assertRaises(OrdreInvalide):
            a.jouer()

    def test_une_personne_protegee_ne_se_brule_pas(self):
        a = Abordage(Carriere("t").exporter(), "voler", personne=True)
        with self.assertRaises(OrdreInvalide):
            a.bruler()
        desarmer(a)
        while not a.fin:
            a.jouer()
        texte = texte_abordage(a) + " ".join(t for _, t in a.journal)
        self.assertIn("la personne protégée", texte)
        self.assertNotIn("dépêche", texte)

    def test_commandes_fausses(self):
        a = abordage()
        for mots in (["a"], ["a", "99"], ["z", "1"], ["a", "tenir"], ["a", "danser"], ["a", "porter"], ["confier", "a", "personne"], ["reunir", "a"], ["brouiller", "1"], ["verrouiller", "lune"], ["a", "²"]):
            with self.assertRaises(OrdreInvalide, msg=mots):
                executer_abordage(a, mots)
        self.assertIn("a compris", executer_abordage(a, ["a", "tenir", "infirmerie"]))
        self.assertIn("a compris", executer_abordage(a, ["a", "3"]))
        self.assertEqual(a.sections["A"]["lieu"], 2)

    def test_les_blesses_au_repos_ne_se_battent_pas(self):
        d = Carriere("t").exporter()
        for q in d["equipage"].values():
            q["repos"] = 99
        a = Abordage(d)
        self.assertEqual(a.gens, {})
        while not a.fin:
            a.jouer()
        self.assertEqual(a.sort, "volee")

    def test_se_defendre_vaut_mieux_que_subir(self):
        c = Carriere("t")
        c.vaisseau = flotte.composer("aviso")
        d = c.exporter()
        tenus = subis = 0
        for i in range(30):
            tenus += tenir(Abordage(d, "voler", 1, str(i))).fin != "pris"
            a = Abordage(d, "voler", 1, str(i))
            a.ordonner("A", "reculer")
            while not a.fin:
                a.jouer()
            subis += a.fin != "pris"
        self.assertGreater(tenus, subis)


class EnCarriere(unittest.TestCase):
    def etape(self, combat, but="voler", garant=None):
        c = Carriere("t")
        c.empechements = lambda: []
        c.choisie = {"id": "libre", "titre": "Un pli", "de": c.lieu, "vers": "Lune", "indemnite": 100, "ordre": "", "delai": 60, "garant": garant,
                     "etapes": [{"moment": "route", "texte": "Ils arrivent.", "but": but, "force": 1, "opposant": "la Dérive",
                                 "choix": [{"texte": "Résister", "suite": "", "combat": combat, "effets": {"choc": 900, "service": 2}}]}]}
        with patch("chantier.vie.etape", lambda c: None), patch("chantier.allegeance.etape", lambda c: None):
            tour(c, "partir", None, lambda _: None)
        self.assertTrue(c.etape())
        return c

    def resoudre(self, c, combat=None, abordage=None):
        def espace(x, *_, **__):
            x._finir(combat, "")

        def bord(x, *_, **__):
            self.assertIsNotNone(abordage, "aucun accès établi")
            desarmer(x)
            while not x.fin:
                x.jouer()
            self.assertEqual((x.fin, x.sort), (abordage[0], abordage[2]))
        fiche, ecrans = c.mission, []
        with patch.object(campagne, "jouer_combat", espace), patch.object(campagne, "jouer_abordage", bord):
            tour(c, "1", None, ecrans.append)
        self.assertIsNone(c.mission)
        return fiche, "\n".join(ecrans)

    def test_interception_sans_passage_entre_coques(self):
        for combat in ("croisement", "reddition", "perdu"):
            for but in ("voler", "changer", "detruire"):
                with self.subTest(combat=combat, but=but):
                    fiche, texte = self.resoudre(self.etape("interception", but), combat)
                    self.assertEqual(fiche["depeche"], "intacte")
                    self.assertNotIn("manque", fiche)
                    self.assertNotIn("s'amarre", texte)
                    self.assertIn("la Dérive", texte)

    def test_cesser_le_combat_ne_livre_ni_la_personne_ni_le_pli(self):
        for personne in (False, True):
            for lu in (False, True):
                c = self.etape("abordage")
                a = campagne.aborder(c, "voler", 1)
                a.personne, a.lue = personne, lu
                a.rendre()
                attendu = "lue" if lu else "intacte"
                self.assertEqual(a.sort, attendu)
                appliquer_abordage(c, a)
                self.assertEqual(c.mission["depeche"], attendu)

    def test_la_passerelle_ne_donne_pas_la_caisse(self):
        for fin in ("reddition", "pris"):
            c = Carriere("t")
            avant = c.credits, dict(c.stock)
            a = campagne.aborder(c, "prendre", 0)
            if fin == "reddition":
                a.rendre()
            else:
                desarmer(a)
                while not a.fin:
                    a.jouer()
                self.assertTrue(a.prise_effective())
            self.assertEqual(a.fin, fin)
            appliquer_abordage(c, a)
            self.assertEqual((c.credits, c.stock), avant)

    def test_une_depeche_changee_ne_se_voit_pas(self):
        fiche, texte = self.resoudre(self.etape("abordage", "changer"), abordage=("pris", BUTS["changer"]["fin"], "changee"))
        self.assertEqual(fiche["depeche"], "changee")
        self.assertIn("Rien ne manque", texte)
        self.assertNotIn("eclat", fiche)

    def test_le_garant_passager_peut_mourir_mais_pas_un_membre_du_bord(self):
        morts = 0
        for nom in ("Une Passagère", "Maud"):
            for i in range(25):
                c = self.etape("abordage", garant=nom)
                c.graine = str(i)
                mort = self.resoudre(c, abordage=("pris", "", "volee"))[0].get("garant_mort", False)
                morts += mort
                self.assertFalse(mort and nom == "Maud")
        self.assertTrue(2 <= morts <= 18)

    def test_les_traces_restent_et_se_sauvegardent(self):
        c = Carriere("t")
        a = campagne.aborder(c, "voler", 3)
        noms = list(a.gens)
        a.gens[noms[0]]["sante"], a.gens[noms[1]]["sante"] = 0, 500
        a.ouvertes.add(next(iter(a.portes)))
        a.rendre()
        lignes = "\n".join(appliquer_abordage(c, a))
        self.assertNotIn(noms[0], c.equipage)
        self.assertGreater(c.equipage[noms[1]]["repos"], c.jour)
        self.assertEqual(c.vaisseau.cases[next(iter(a.ouvertes))]["structure"]["etat"], 0)
        self.assertIn("coque est percée", lignes)
        self.assertEqual(Carriere.importer(json.loads(json.dumps(c.exporter()))).exporter(), c.exporter())

    def test_un_abordage_entier_au_clavier(self):
        c, ecrans = self.etape("abordage"), []
        saisies = iter(["quitter", "danser", "a proteger", "verrouiller 1"] + ["fin"] * DUREE)
        fiche = c.mission
        tour(c, "1", lambda _: next(saisies), ecrans.append)
        texte = "\n".join(ecrans)
        for attendu in ("On ne quitte pas un combat", "Commande inconnue", "protéger la dépêche", "CE QUI RESTE"):
            self.assertIn(attendu, texte)
        self.assertIn(fiche["depeche"], ("intacte", "lue", "volee"))


if __name__ == "__main__":
    unittest.main()
