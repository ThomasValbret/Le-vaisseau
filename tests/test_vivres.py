import unittest

from chantier import equite as EQ
from chantier import objets_bord as OB
from chantier import personnes as PE
from chantier import quarts as Q
from chantier import vie as V
from chantier import vivres as VI
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from vaisseau.jeu import Jeu


def a_quai():
    c = Carriere("trace")
    Q.activer(c)
    return c


def en_route():
    c = a_quai()
    c.partir()
    return c


class Charger(unittest.TestCase):
    def test_on_charge_pour_la_route_et_la_marge(self):
        for sorte, nombre in (("pourcent", 0), ("pourcent", 50), ("rations", 30)):
            with self.subTest(sorte=sorte, nombre=nombre):
                c = Carriere("trace")
                VI.regler_marge(c, sorte, nombre)
                Q.activer(c)
                p = VI.chargement(c)
                self.assertEqual(p["marge"], -(-p["route"] * nombre // 100) if sorte == "pourcent" else nombre)
                self.assertEqual(VI.reel(c), p["route"] + p["marge"])
                self.assertLess(VI.reel(c), c.vaisseau.somme("rations"))

    def test_une_marge_absurde_est_refusee(self):
        for sorte, nombre in (("caisses", 5), ("pourcent", -1), ("rations", 10**6), ("pourcent", 2.5)):
            with self.subTest(sorte=sorte, nombre=nombre), self.assertRaises(Interdit):
                VI.regler_marge(a_quai(), sorte, nombre)

    def test_changer_la_marge_vaut_au_depart(self):
        c = a_quai()
        avant = VI.reel(c)
        VI.regler_marge(c, "rations", 200)
        c.partir()
        self.assertGreater(VI.reel(c), avant)


class Compter(unittest.TestCase):
    def test_une_perte_ne_parait_qu_au_compte(self):
        c = en_route()
        avant = VI.compte(c)
        perdu = VI.egarer(c)
        self.assertGreater(perdu, 0)
        self.assertEqual((VI.compte(c), VI.reel(c)), (avant, avant - perdu))
        self.assertIn(f"Il en manque {perdu}", VI.compter(c))
        self.assertEqual(VI.compte(c), VI.reel(c))

    def test_un_inventaire_neglige_egare_de_vraies_rations(self):
        c = en_route()
        avant, credits_ = VI.reel(c), c.credits
        c.vie["retards"]["inventaire"] = 60
        V._negligence(c, "inventaire")
        self.assertLess(VI.reel(c), avant)
        self.assertEqual(c.credits, credits_)

    def test_compter_soi_meme_divise_le_bord_et_gene_la_passerelle(self):
        c = en_route()
        a, b, autre = list(c.equipage)[:3]
        for n, traits in ((a, ["travailleur"]), (b, ["indiscipline"]), (autre, [])):
            PE.de(c, n).update(traits=traits, idee="indifferent")
        avant = {n: c.equipage[n]["confiance"] for n in (a, b, autre)}
        VI.compter(c)
        self.assertGreater(c.equipage[a]["confiance"], avant[a])
        self.assertLess(c.equipage[b]["confiance"], avant[b])
        self.assertEqual(c.equipage[autre]["confiance"], avant[autre])
        self.assertTrue(VI.derange(c, "navigation"))
        self.assertFalse(VI.derange(c, "medecine"))
        c.jour += VI.DERANGE
        self.assertFalse(VI.derange(c, "navigation"))

    def test_descendre_quand_les_bras_manquent_est_mieux_vu(self):
        def gain(retard):
            c = en_route()
            c.vie["retards"]["cuisine"] = retard
            avant = sum(f["confiance"] for f in c.equipage.values())
            VI.compter(c)
            return sum(f["confiance"] for f in c.equipage.values()) - avant
        self.assertGreater(gain(80), max(0, gain(0)))

    def test_le_voleur_reagit_comme_un_independant(self):
        def ecart(prepare):
            c = en_route()
            n = next(iter(c.equipage))
            PE.de(c, n).update(traits=[], idee="indifferent")
            prepare(c, n)
            avant = c.equipage[n]["confiance"]
            VI.compter(c)
            return c.equipage[n]["confiance"] - avant
        voleur, independant = ecart(lambda c, n: VI.voler(c, n, 3)), ecart(lambda c, n: PE.de(c, n).update(idee="libertaire"))
        self.assertLess(voleur, 0)
        self.assertEqual(voleur, independant)

    def test_l_intendant_voleur_ne_dit_rien(self):
        c = en_route()
        qui = VI.responsable(c)
        VI.voler(c, qui, 20)
        VI.journee(c)
        c.jour += VI.INVENTAIRE
        VI.journee(c)
        self.assertEqual(VI._lire(c)["ecart"], 20)

    def test_la_page_montre_le_compte_pas_le_stock(self):
        jeu = Jeu(None, "parole")
        c = jeu.c
        c.partir()
        VI.egarer(c)
        o = jeu.etat()["objets"]
        self.assertEqual(o["vivres"]["compte"], VI.compte(c))
        self.assertNotIn(VI.reel(c), (o["vivres"]["compte"], sum(p["nombre"] for p in o["piles"] if p["objet"] == "rations")))


class Envier(unittest.TestCase):
    def test_la_faim_fait_envie_puis_vol(self):
        c = en_route()
        n = next(iter(c.equipage))
        avant = EQ.envie(c, n)
        base = EQ.chance_de_vol(c, n)
        for _ in range(12):
            for p in c.vie.setdefault("repas", {}).setdefault("gens", {}).values():
                p["dette"] = 0
            c.vie["repas"]["gens"].setdefault(n, {})["dette"] = 400
            EQ.journee(c)
        self.assertGreater(EQ.envie(c, n), avant + 20)
        self.assertGreater(EQ.chance_de_vol(c, n), 5 * base)

    def test_deux_raisons_pesent_plus_qu_une(self):
        c = en_route()
        n = next(iter(c.equipage))
        f = PE.de(c, n)
        f.update(traits=["avare"], sante=[], idee="indifferent", confiance=600)
        une = EQ.chance_de_vol(c, n, {})
        f["sante"] = ["depression"]
        self.assertGreater(EQ.chance_de_vol(c, n, {}), 4 * une)

    def test_un_vol_sans_temoin_baisse_le_stock_en_silence(self):
        c = en_route()
        n = next(x for x in c.equipage if x != VI.responsable(c))
        PE.de(c, n).update(traits=[], sante=[], confiance=0, idee="libertaire")
        temoin, VI.temoin = VI.temoin, lambda *_: (None, 0)
        try:
            avant, journal, compte = VI.reel(c), len(c.journal), VI.compte(c)
            pris = EQ.voler(c, n)
        finally:
            VI.temoin = temoin
        self.assertEqual(VI.reel(c), avant - pris)
        self.assertGreater(pris, 3)
        self.assertEqual((len(c.journal), VI.compte(c), PE.manquements(c)), (journal, compte, []))

    def test_un_vol_vu_se_punit(self):
        c = en_route()
        n = next(iter(c.equipage))
        temoin, VI.temoin = VI.temoin, lambda *_: ("Pavel", 90)
        try:
            EQ.voler(c, n)
        finally:
            VI.temoin = temoin
        self.assertEqual([(m["nom"], m["sorte"], m["preuve"]) for m in PE.manquements(c)], [(n, "vol", 90)])

    def test_la_surveillance_coute_et_surprend(self):
        c = en_route()
        qui = next(n for n, f in c.equipage.items() if f["grade"] == "sous-officier")
        voleur = next(n for n in c.equipage if n != qui)
        sans = sum(VI.temoin(c, voleur, t)[0] is not None for t in range(100))
        influence, estime = c.relations["ONU"], sum(f["confiance"] for f in c.equipage.values())
        c.relations["ONU"] = influence = max(influence, 10)
        VI.surveiller(c, qui)
        self.assertEqual(c.relations["ONU"], influence - VI.INFLUENCE)
        self.assertLess(sum(f["confiance"] for f in c.equipage.values()), estime)
        self.assertGreater(sum(VI.temoin(c, voleur, t)[0] is not None for t in range(100)), sans)
        matelot = next(n for n, f in c.equipage.items() if f["grade"] == "matelot")
        with self.assertRaises(Interdit):
            VI.surveiller(c, matelot)

    def _deprime(self, appetit):
        """Quelqu'un dont la dépression touche l'appétit de cette façon-là."""
        for graine in range(60):
            c = Carriere(str(graine))
            Q.activer(c)
            c.partir()
            for n in c.equipage:
                PE.de(c, n)["sante"] = ["depression"]
                if EQ.depression(c, n)["appetit"] == appetit:
                    for x in c.equipage:
                        PE.de(c, x)["sante"] = ["depression"] if x == n else []
                    return c, n
        self.fail(appetit)

    def test_chaque_depression_a_ses_signes(self):
        c = en_route()
        self.assertIsNone(EQ.depression(c, next(n for n in c.equipage if "depression" not in PE.de(c, n)["sante"])))
        for n in c.equipage:
            PE.de(c, n)["sante"] = ["depression"]
        tableaux = {str(EQ.depression(c, n)) for n in c.equipage}
        self.assertGreater(len(tableaux), 4)
        self.assertTrue(any(len(EQ.depression(c, n)["signes"]) < len(EQ.SIGNES) for n in c.equipage))

    def test_la_depression_coupe_l_appetit_l_excite_ou_n_y_touche_pas(self):
        for appetit, sens in (("coupe", -1), ("excessif", 1), ("inchange", 0)):
            with self.subTest(appetit):
                c, n = self._deprime(appetit)
                total = sum(EQ.appetit(c, n, j, "midi") for j in range(60))
                self.assertEqual((total > 0) - (total < 0), sens)
                self.assertLess(abs(total), 50)     # pas tous les jours
                f = PE.de(c, n)
                f["decouvert"].append({"sujet": "sante", "texte": "", "jour": c.jour, "par": "test"})
                self.assertEqual(sum(EQ.appetit(c, n, j, "midi") for j in range(60)), total)   # le diagnostic ne guérit pas

    def test_l_hyperphagie_entame_le_stock(self):
        c, n = self._deprime("excessif")
        from chantier import repas as RP
        def mange():
            c.vie.pop("repas", None)
            return sum(len(s["supplements"]) for j in range(20) for s in RP.journee(c, j, lambda k: k))
        avec = mange()
        PE.de(c, n)["sante"] = []
        self.assertGreater(avec, mange())

    def test_la_peur_de_manquer_pousse_a_faire_des_reserves(self):
        c = en_route()
        self.assertEqual(EQ.crainte(c), 0)
        OB.consommer(c, "rations", VI.reel(c) - 5)
        self.assertGreater(EQ.crainte(c), 0.5)

    def test_qui_oublie_de_manger_n_envie_personne(self):
        c = en_route()
        n = next(iter(c.equipage))
        c.vie.setdefault("repas", {}).setdefault("gens", {}).setdefault(n, {})["dette"] = 400
        PE.de(c, n)["sante"] = []
        self.assertEqual(EQ.peines(c)[n]["nourriture"], 100)
        c, n = self._deprime("coupe")
        c.vie.setdefault("repas", {}).setdefault("gens", {}).setdefault(n, {})["dette"] = 400
        self.assertEqual(EQ.peines(c)[n]["nourriture"], 0)

    def test_les_bonnes_couches_tournent_si_on_le_veut(self):
        c = en_route()
        avant = EQ.couches(c)
        c.jour += 7
        self.assertEqual(EQ.couches(c), avant)
        EQ.regler_couches(c, "tour")
        semaines = set()
        for _ in range(len(c.equipage)):
            c.jour += 7
            semaines.add(tuple(EQ.couches(c).values()) and next(iter(EQ.couches(c))))
        self.assertGreater(len(semaines), 3)
