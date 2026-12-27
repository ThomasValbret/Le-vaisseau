"""Un interdit n'arrête personne : dans le monde, et à bord."""

import json
import unittest
from random import Random

from chantier import entorses as ENT
from chantier import fautes as F
from chantier import interface as I
from chantier import occasions as OC
from chantier import renseignement as RE
from chantier.carriere import Carriere
from societe import arsenal as SA
from societe import entorses as E
from societe import querelles as Q
from societe import renseignements as W
from societe import reseau as R
from societe.catalogue import org


def carriere(graine="entorses"):
    c = Carriere(graine)
    E.etat(c.societe)["cours"] = []
    return c


def fiche(sorte, ref, par, ou="Terre", **plus):
    return {"sorte": sorte, "ref": ref, "par": par, "ou": ou, "gain": 0, "vu": 0, "duree": (10, 10), **plus}


def au_pouvoir(s):
    return s["pouvoir"]["ONU"]


def un_autre(s, *sauf):
    return next(o for o in sorted(s["orgs"]) if o not in sauf and org(s, o).lieu == "Terre" and org(s, o).genre != "reseau")


class TestPenchant(unittest.TestCase):
    def test_jamais_impossible_jamais_certain(self):
        saint = E.penchant({"vie": 100}, {"vie": 1}, 0, 100, 100)
        cynique = E.penchant({"vie": -100}, {"vie": 1}, 100, 0, 0)
        self.assertGreater(saint, 0)
        self.assertLess(cynique, 1)
        self.assertGreater(cynique, 0.9)

    def test_ce_qui_retient_et_ce_qui_pousse(self):
        base = E.penchant({"vie": 0}, {"vie": 1})
        self.assertLess(base, 0.05)        # à la marge
        self.assertLess(E.penchant({"vie": 60}, {"vie": 1}), base)
        self.assertLess(E.penchant({"vie": 0}, {"vie": 1}, risque=90), base)
        self.assertLess(E.penchant({"vie": 0}, {"vie": 1}, loyaute=90), base)
        self.assertGreater(E.penchant({"vie": 0}, {"vie": 1}, tentation=80), base)
        self.assertGreater(E.penchant({"liberte": 80}, {"liberte": -1}), base)     # on enfreint aussi par conviction

    def test_les_chefs_ou_leur_dos(self):
        c = carriere()
        s, o, r = c.societe, un_autre(c.societe), Random(4)
        e = s["orgs"][o]
        e["caisse"] = 60
        def compter():
            v = [E.ose(s, c.monde, o, {"vie": 1}, 75, 30, r) for _ in range(400)]
            return v.count("tete"), v.count("dos")
        e["culture"]["vie"], e["franchise"], e["cohesion"] = 90, 95, 5
        tete, dos = compter()
        self.assertGreater(dos, tete)      # des chefs scrupuleux, une maison qui ne les suit plus
        e["culture"]["vie"], e["franchise"], e["cohesion"] = -80, 10, 95
        tete, dos = compter()
        self.assertGreater(tete, dos)


class TestMonde(unittest.TestCase):
    def test_chaque_interdit_se_dit_et_vaut_encore(self):
        for graine in ("a", "b"):
            c = carriere(graine)
            s, m = c.societe, c.monde
            m["embargos"]["Mars"] = 0
            vus = set()
            for o in s["orgs"]:
                for i in E.interdits(s, m, o, c.bord.monde):
                    vus.add(i["sorte"])
                    self.assertTrue(E.en_vigueur(s, m, i["sorte"], i["ref"]), i)
                    self.assertTrue(E.dire(s, i["sorte"], i["ref"]))
                    self.assertIn(i["par"], s["orgs"])
                    self.assertTrue(E.connu(s, i["sorte"], i["ref"]))
            self.assertLessEqual({"arme", "mesure", "embargo"}, vus)

    def test_une_technique_interdite_se_trouve_sous_le_comptoir(self):
        c = carriere()
        s = c.societe
        t = next(t for t, x in s["savoirs"].items() if x)
        o = un_autre(s)
        s["interdits"].setdefault("Terre", {})[t] = {"par": au_pouvoir(s), "mois": 0}
        self.assertFalse(R.acces(s, t, "Terre", -5000))
        E.commencer(s, c.monde, Random(1), o, fiche("technique", f"Terre|{t}", au_pouvoir(s)), "dos")
        self.assertTrue(R.acces(s, t, "Terre", -5000))

    def test_un_embargo_que_l_on_force(self):
        c = carriere()
        s, m = c.societe, c.monde
        m["embargos"]["Mars"] = 0
        v = next((o for o in sorted(s["orgs"]) if org(s, o).genre != "reseau" and any(i["sorte"] == "embargo" for i in E.interdits(s, m, o))), None)
        self.assertIsNotNone(v)
        def passe():
            total = 0
            for i in range(12):
                R._commercer(s, m, Random(i))
                total += sum(x["clandestin"] and x["de"] == v and x["vers"] == "Mars" for x in s["cargaisons"])
                s["stocks"]["Mars"]["azote"] = 0
            return total
        self.assertEqual(0, passe())
        E.commencer(s, m, Random(1), v, fiche("embargo", "Mars", au_pouvoir(s)), "tete")
        self.assertGreater(passe(), 0)

    def test_une_arme_interdite_se_fabrique_sans_que_l_on_l_annonce(self):
        c = carriere()
        s, m = c.societe, c.monde
        o = next(o for o in sorted(s["orgs"]) if not SA.titre(s, o, "biologique"))
        s["orgs"][o]["politiques"] = ["desarmement"]       # même chez ceux qui ont promis de n'en plus avoir
        E.commencer(s, m, Random(1), o, fiche("arme", "biologique", au_pouvoir(s), duree=None), "dos")
        s["armes"]["programmes"][f"{o}|biologique"]["fin"] = m["mois"]
        n = len(m["faits"])
        SA._programmes(s, m, type("R", (), {"random": lambda self: 0.5})())
        self.assertTrue(SA.titre(s, o, "biologique")["secret"])
        self.assertEqual(n, len(m["faits"]))
        fait = E.reveler(s, m, o, "arme", "biologique", au_pouvoir(s) if o != au_pouvoir(s) else None)
        self.assertEqual("entorse", fait["type"])
        self.assertFalse(SA.titre(s, o, "biologique")["secret"])

    def test_on_pardonne_mieux_a_des_chefs_trompes(self):
        pertes = {}
        for voie in ("dos", "tete"):
            c = carriere()
            s, m = c.societe, c.monde
            loi = au_pouvoir(s)
            o = un_autre(s, loi)
            s["orgs"][o]["franchise"] = 60
            E.commencer(s, m, Random(1), o, fiche("mesure", f"registres|{loi}", loi), voie)
            f = E.reveler(s, m, o, "mesure", f"registres|{loi}", loi)
            self.assertEqual("dans le dos" in f["texte"], voie == "dos")
            pertes[voie] = 60 - s["orgs"][o]["franchise"]
            self.assertIsNone(E.enfreint(s, o, "mesure", f"registres|{loi}"))
            self.assertIn("seconde comptabilité", E.ecran(s, m))
        self.assertGreater(pertes["tete"], 2 * pertes["dos"])

    def test_celui_qui_interdit_peut_se_l_autoriser_et_y_perdre_sa_loi(self):
        c = carriere()
        s, m, loi = c.societe, c.monde, au_pouvoir(c.societe)
        t = next(iter(s["savoirs"]))
        s["interdits"].setdefault("Terre", {})[t] = {"par": loi, "mois": 0}
        E.commencer(s, m, Random(1), loi, fiche("technique", f"Terre|{t}", loi), "tete")
        f = E.reveler(s, m, loi, "technique", f"Terre|{t}", un_autre(s, loi))
        self.assertIn("la règle était pourtant", f["texte"])
        self.assertFalse(Q.interdite(s, t, "Terre"))

    def test_un_allie_ferme_les_yeux(self):
        c = carriere()
        s, m, loi = c.societe, c.monde, au_pouvoir(c.societe)
        o = un_autre(s, loi)
        x = E.commencer(s, m, Random(1), o, fiche("mesure", f"registres|{loi}", loi), "tete")
        x["savent"] = [loi]
        cle = E.H.paire(o, loi)
        s["ententes"][cle] = 80
        self.assertFalse(any(E._parler(s, m, Random(i), x) for i in range(200)))
        s["ententes"][cle] = -80
        self.assertTrue(any(E._parler(s, m, Random(i), x) for i in range(200)))

    def test_rare_et_varie_sur_dix_ans(self):
        vues, voies = 0, set()
        for graine in ("p", "q"):
            c = Carriere(graine)
            s, m = c.societe, c.monde
            for _ in range(120):
                m["mois"] += 1
                E.avancer(s, m, c.bord.monde)
                self.assertLessEqual(len(E.etat(s)["cours"]), E.AU_PLUS)
                voies |= {x["voie"] for x in E.etat(s)["cours"]}
            vues += E.etat(s)["numero"]
            json.dumps(s["entorses"])
        self.assertLessEqual({"tete", "dos"}, voies)
        self.assertTrue(10 < vues < 160, vues)

    def test_meme_graine_meme_histoire(self):
        def jouer():
            c = Carriere("double")
            for _ in range(40):
                c.monde["mois"] += 1
                E.avancer(c.societe, c.monde, c.bord.monde)
            return E.etat(c.societe)
        self.assertEqual(jouer(), jouer())

    def test_une_vieille_sauvegarde(self):
        c = carriere()
        del c.societe["entorses"]
        E.avancer(c.societe, c.monde)
        self.assertIn("cours", c.societe["entorses"])


class TestRenseignement(unittest.TestCase):
    def test_on_l_apprend_et_on_le_vend(self):
        c = carriere()
        s, m, loi = c.societe, c.monde, au_pouvoir(c.societe)
        o = un_autre(s, loi)
        ref = f"registres|{loi}"
        E.commencer(s, m, Random(1), o, fiche("mesure", ref, loi), "tete")
        cle = (o, "mesure", ref)
        self.assertIn(cle, W.SUJETS["entorse"]["candidats"](s, m, "Terre"))
        self.assertGreater(len(W.SUJETS["entorse"]["candidats"](s, m, "Terre")), 1)       # des soupçons sans fondement aussi
        self.assertTrue(W.verite(s, m, "entorse", cle))
        self.assertNotIn("seconde comptabilité, sur ordre", E.ecran(s, m))      # l'écran ne trahit pas le secret
        note = RE._verser(c, W.observer(s, m, Random(1), RE.BORD, "entorse", cle, qualite=100, age=0))
        self.assertTrue(RE.croit(c, "entorse", *cle)["valeur"])
        self.assertEqual("entorse", W.reveler(s, m, note, loi)["type"])
        self.assertTrue(W.verite(s, m, "entorse", cle))


class TestBord(unittest.TestCase):
    def test_les_idees_et_les_traits_connus(self):
        from chantier import personnes as PE
        self.assertEqual(set(PE.IDEES), set(ENT.DES_IDEES))
        self.assertLessEqual(set(ENT.DES_TRAITS), set(PE.TRAITS))

    def test_la_confiance_et_le_caractere(self):
        c = carriere()
        nom = sorted(c.equipage)[0]
        f = ENT.PE.de(c, nom)
        f["idee"], f["traits"], f["confiance"] = "indifferent", ["loyal"], 900
        sur = ENT.chance(c, nom, {"vie": 1}, 60, 40)
        f["traits"], f["confiance"] = ["felon"], 100
        self.assertGreater(ENT.chance(c, nom, {"vie": 1}, 60, 40), 3 * sur)
        self.assertGreater(sur, 0)
        self.assertEqual(ENT.ose(c, nom, {"vie": 1}, 60, 40, "x"), ENT.ose(c, nom, {"vie": 1}, 60, 40, "x"))

    def test_un_secret_se_decouvre_et_se_tranche(self):
        for choix, sens in ((1, 1), (2, -1), (3, -1)):
            c = carriere()
            nom = sorted(c.equipage)[0]
            c.equipage[nom]["confiance"] = 500
            c.vie["entorses"] = [{"nom": nom, "acte": "presse", "mois": c.monde["mois"], "lieu": c.lieu, "trouve": True}]
            self.assertTrue(ENT.mois(c))
            o = next(o for o in OC.occasions(c) if o["titre"].startswith("Ce que l'on faisait"))
            self.assertIn(nom, o["texte"])
            self.assertIsNone(ENT.trouve(c))
            fautes = len(F.secretes(c))
            OC.saisir(c, o["id"], choix)
            self.assertGreater(sens * (c.equipage[nom]["confiance"] - 500), 0)
            self.assertEqual(choix == 1, len(F.secretes(c)) > fautes)

    def test_un_ordre_officieux_ne_dit_pas_d_ou_il_vient(self):
        c = carriere()
        a, b = (OC.proposer(c, k, 1) for k in ("ordre_d_en_haut", "ordre_dans_le_dos"))
        self.assertTrue(a and b)
        self.assertEqual(a["titre"], b["titre"])
        self.assertEqual([y["texte"] for y in a["choix"]], [y["texte"] for y in b["choix"]])
        avant = c.relations["ONU"]
        OC.saisir(c, a["id"], 3)
        self.assertLess(c.relations["ONU"], avant)
        avant = c.relations["ONU"]
        OC.saisir(c, b["id"], 3)
        self.assertGreater(c.relations["ONU"], avant)

    def test_acheter_ce_que_le_port_interdit(self):
        from chantier import savoir as S
        c = carriere()
        c.rang, c.credits = 3, 10 ** 6
        c.relations = dict.fromkeys(c.relations, 1000)
        t = next(t for t in S.offre(c.bord, c.lieu) if not c.technos[t] and S.rang(t) <= 3)
        c.societe["interdits"].setdefault(c.lieu, {})[t] = {"par": au_pouvoir(c.societe), "mois": 0}
        E.commencer(c.societe, c.monde, Random(1), un_autre(c.societe), fiche("technique", f"{c.lieu}|{t}", au_pouvoir(c.societe)), "dos")
        if t in S.offre(c.bord, c.lieu)[:30]:
            self.assertIn("interdit ici", I.executer(c, "port")[1])
        c.acquerir(t)
        self.assertEqual("contrebande", F.secretes(c)[-1]["sorte"])

    def test_l_ecran(self):
        c = carriere()
        self.assertIn("Un interdit n'arrête personne", I.executer(c, "interdits")[1])
        self.assertIn("Sur Mars", I.executer(c, "interdits mars")[1])


if __name__ == "__main__":
    unittest.main()
