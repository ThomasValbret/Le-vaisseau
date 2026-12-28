import unittest
from unittest.mock import patch

from chantier.approches import prevue
from chantier.carriere import Carriere
from vaisseau import assaut as module
from vaisseau import campagne
from vaisseau.assaut import DUREE, QUESTIONS, Assaut, executer_assaut, station, texte_assaut
from vaisseau.campagne import tour
from vaisseau.moteur import OrdreInvalide


def assaut(force=0, graine="t", cyber="aucun", otages=False):
    return Assaut(Carriere("t").exporter(), force, graine, cyber, otages)


def foncer(a, reponse=2):
    while not a.fin:
        if a.question:
            a.repondre(reponse)
            continue
        a.jouer()
    return a


class Regles(unittest.TestCase):
    def test_les_stations_sont_etanches_et_sans_piece_isolee(self):
        for n in (3, 4):
            v = station(n)
            self.assertTrue(all(e for _, e in v.compartiments()))
            self.assertEqual(v.inaccessibles(), set())
            self.assertEqual(sum(t["type"] == "pilotage" for _, t in v.tuiles()), 2)

    def test_ne_rien_faire_ne_prend_rien(self):
        a = assaut()
        a.ordonner("A", "reculer")
        while not a.fin:
            texte_assaut(a)
            a.jouer()
        self.assertIn(a.fin, ("repoussee", "rendue"))
        self.assertLessEqual(a.pas, DUREE)

    def test_on_gagne_en_avancant_et_c_est_plus_dur_en_face_d_une_grosse_station(self):
        def prises(force):
            return sum(foncer(assaut(force, str(i))).fin == "prise" for i in range(12))
        self.assertGreater(prises(0), 9)
        self.assertGreater(prises(0), prises(3))

    def test_on_evite_les_quartiers_sauf_sur_ordre(self):
        a = foncer(assaut())
        self.assertEqual(a.morts_civils, 0)
        morts = 0
        for i in range(12):
            a = assaut(2, str(i))
            a.ordonner("A", "tenir", a.quartiers)
            while not a.fin and a.pas < 4:
                a.jouer()
            morts += a.morts_civils
        self.assertGreater(morts, 0)

    def test_les_questions_attendent_puis_le_silence_repond(self):
        a = assaut()
        while not a.question:
            a.jouer()
        cle, depuis = a.question, a.pas
        self.assertIn("À DÉCIDER", texte_assaut(a))
        for _ in range(QUESTIONS[cle]["delai"]):
            a.jouer()
        self.assertEqual(a.pas, depuis + QUESTIONS[cle]["delai"])
        self.assertEqual(a.reponses[cle], 2)

    def poser(self, cle, **options):
        a = assaut(**options)
        a.question, a.posees[cle] = cle, a.pas
        return a

    def test_chaque_reponse_change_l_assaut(self):
        a = self.poser("treve")
        avant = a.intrus()
        a.repondre(1)
        self.assertEqual((a.civils, a.morts_civils), (0, 0))
        self.assertGreater(a.intrus(), avant)
        a = self.poser("technicien")
        a.repondre(1)
        self.assertFalse(a.verrous)
        a = self.poser("ordre")
        a.repondre(1)
        self.assertEqual(a.fin, "prise")
        self.assertGreater(a.morts_civils, 0)
        a = self.poser("reddition")
        a.repondre(1)
        self.assertEqual(a.fin, "rendue")
        for cle in QUESTIONS:
            a = self.poser(cle)
            a.repondre(2)
            self.assertIsNone(a.fin)

    def test_un_hacker_ouvre_les_portes(self):
        ouvertes = 0
        for i in range(10):
            a = assaut(graine=str(i), cyber="equipe_rouge")
            avant = len(a.verrous)
            a.ordre_central("pirater", a.commandement)
            a.jouer()
            ouvertes += len(a.verrous) < avant
        self.assertGreater(ouvertes, 5)
        with self.assertRaises(OrdreInvalide):
            assaut().ordre_central("pirater", 0)

    def test_les_otages_n_ont_ni_technicien_ni_ordre_de_la_terre(self):
        for i in range(6):
            a = foncer(assaut(1, str(i), otages=True))
            self.assertFalse({"technicien", "ordre"} & set(a.posees))
        self.assertIn("Otages", a.noms.values())

    def test_commandes(self):
        a = assaut()
        for mots in (["a"], ["a", "99"], ["repondre", "1"], ["pirater", "1"], ["verrouiller", "1"], ["a", "porter", "1"], ["a", "proteger"], ["detruire"]):
            with self.assertRaises(OrdreInvalide, msg=mots):
                executer_assaut(a, mots)
        self.assertIn("rappelez", executer_assaut(a, ["replier"]))
        self.assertEqual(a.fin, "abandonnee")


class EnCarriere(unittest.TestCase):
    def jouer(self, fin, civils=0, **plus):
        c = Carriere("t")
        c.empechements = lambda: []
        c.choisie = {"id": "libre", "titre": "Une station", "de": c.lieu, "vers": "Lune", "indemnite": 100, "ordre": "", "delai": 60,
                     "etapes": [{"moment": "route", "texte": "La voilà.", "force": 1, "cible": "Sable-la-Neuve", **plus,
                                 "choix": [{"texte": "Entrer", "suite": "", "combat": "assaut", "effets": {"choc": 900, "service": 2}}]}]}
        with patch("chantier.vie.etape", lambda c: None), patch("chantier.allegeance.etape", lambda c: None):
            tour(c, "partir", None, lambda _: None)
        fiche, ecrans = c.mission, []

        def joue(a, *_, **__):
            self.otages = a.otages
            self.assertFalse(a.civils)  # les canots sont partis avant
            a.gens[next(iter(a.gens))]["sante"] = 0
            a.morts_civils = civils
            a._finir(fin, "")
        def parle(p, *_):
            p.fin = "canots"
            return p

        def approche(a, *_):
            a.fin = "amarre"

        def drones(combat, *_, **__):
            combat._finir("detruit", "")
        with patch.object(module, "jouer_abordage", joue), patch.object(module, "parlementer", parle), patch.object(module, "approcher", approche), patch.object(campagne, "jouer_combat", drones):
            tour(c, "1", None, ecrans.append)
        self.assertIsNone(c.mission)
        return c, fiche, "\n".join(ecrans)

    def test_l_issue_est_ecrite_sans_toucher_a_la_paie(self):
        for fin, civils, eclat in (("prise", 0, True), ("rendue", 0, True), ("prise", 4, False), ("repoussee", 0, False), ("abandonnee", 0, False)):
            c, fiche, texte = self.jouer(fin, civils)
            self.assertEqual((fiche["assaut"], fiche["civils"], bool(fiche.get("eclat"))), (fin, civils, eclat))
            self.assertNotIn("manque", fiche)
            self.assertIn("Sable-la-Neuve", texte)
            self.assertEqual(len(c.equipage), 8)

    def test_otages(self):
        self.assertIn("Otages morts : 2", self.jouer("prise", 2, otages=True)[2])
        self.assertTrue(self.otages)

    def test_une_depeche_ecarte_les_rencontres_au_depart(self):
        c = Carriere("t")
        for type_, attendu in (("depeche", True), ("personnalite", True), ("fret", False)):
            c.choisie = {"type": type_, "etapes": []}
            self.assertEqual(prevue(c.mission_suivante()), attendu)


if __name__ == "__main__":
    unittest.main()
