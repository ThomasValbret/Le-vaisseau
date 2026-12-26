import json
import unittest

from chantier import contenu as C
from chantier.carriere import Carriere
from chantier.interface import ecran_equipage, executer
from chantier.vaisseau import Interdit
from vaisseau.abordage import Abordage, texte_abordage
from vaisseau.assaut import Assaut, texte_assaut
from vaisseau.campagne import _apres
from vaisseau.moteur import OrdreInvalide
from vaisseau.section import commandement, dotation, titre

from .aide import module_ancien_vaisseau, officiers

setUpModule = module_ancien_vaisseau   # l'ancien vaisseau n'avait pas d'armurerie


def bord(armureries=0, etat=1000, **postes):
    d = Carriere("t").exporter()
    d["postes"].update(postes)
    modele = next(t for t in d["vaisseau"]["tuiles"] if t["type"] == "soute")
    d["vaisseau"]["tuiles"] += [{**modele, "type": "armurerie", "etat": etat}] * armureries
    return d


def jouer(a):
    while not a.fin:
        a.jouer()
    return a


class Commandement(unittest.TestCase):
    def test_un_matelot_nomme_mene_les_officiers(self):
        self.assertEqual(Assaut(bord(abordage="Nour")).sections["A"]["chef"], "Nour")
        d = bord(abordage="Nour")
        d["equipage"]["Nour"]["repos"] = 99
        self.assertNotEqual(Assaut(d).sections["A"]["chef"], "Nour")

    def test_le_metier_et_l_experience_comptent(self):
        q = {"competence": 600, "specialite": "machines", "grade": "matelot", "confiance": 500}
        self.assertGreater(commandement({**q, "specialite": "combat"}), commandement(q))
        self.assertGreater(commandement({**q, "feu": 3}), commandement(q))
        self.assertEqual(titre({**q, "specialite": "combat", "grade": "officier"}), "lieutenant")

    def test_un_bon_chef_forme_plus_d_equipes_et_reussit_mieux(self):
        prises, equipes = {}, {}
        for talent in (0, 1000):
            d = bord(abordage="Jun")
            d["equipage"]["Jun"].update(competence=talent, confiance=talent, grade="matelot" if not talent else "officier")
            equipes[talent] = len(Assaut(d).equipes)
            prises[talent] = sum(jouer(Assaut(d, 1, str(i))).fin == "prise" for i in range(40))
        self.assertGreater(equipes[1000], equipes[0])
        self.assertGreater(prises[1000], prises[0])

    def test_le_chef_tombe_et_un_autre_prend_sa_place(self):
        a = Assaut(bord(abordage="Nour"))
        a.gens["Nour"]["sante"] = 100
        a.jouer()
        self.assertNotEqual(a.sections["A"]["chef"], "Nour")
        self.assertIn("flottement", " ".join(t for _, t in a.journal))

    def test_diviser_confier_reunir(self):
        a = Assaut(bord(abordage="Idriss"))
        tous = sorted(n for e in a.equipes.values() for n in e["gens"])
        self.assertEqual(a.diviser("A", "nour"), "B")
        self.assertEqual(a.sections["B"]["chef"], "Nour")
        self.assertNotEqual(a.sections["A"]["chef"], "Nour")
        self.assertEqual(sorted(n for e in a.equipes.values() for n in e["gens"]), tous)
        a.ordonner("B", "nettoyer")
        self.assertEqual((a.sections["A"]["ordre"], a.sections["B"]["ordre"]), ("tenir", "nettoyer"))
        a.jouer()
        a.confier("A", a.debout("A1")[-1])
        self.assertEqual(a.reunir("B"), "A")
        self.assertEqual(sorted(n for e in a.equipes.values() for n in e["gens"]), tous)
        for chef in tous:  # quel que soit le second choisi, personne ne se perd
            a = Assaut(bord())
            if chef != a.sections["A"]["chef"]:
                a.diviser("A", chef)
                self.assertTrue(all(any(s["chef"] in a.equipes[k]["gens"] for k in a.membres(g)) for g, s in a.sections.items()))
                self.assertTrue(all(e["gens"] for e in a.equipes.values()))
                self.assertEqual(sorted(n for e in a.equipes.values() for n in e["gens"]), tous)

    def test_une_equipe_seule_se_divise_aussi(self):
        d = bord()
        d["equipage"] = {n: d["equipage"][n] for n in ("Nour", "Maud", "Jun", "Lin")}
        a = Assaut(d)
        self.assertEqual(len(a.equipes), 1)
        a.diviser("A")
        self.assertEqual({len(e["gens"]) for e in a.equipes.values()}, {2})
        with self.assertRaises(OrdreInvalide):  # à deux, on ne se divise plus
            a.diviser("A")

    def test_une_equipe_prudente_rompt_plus_tot(self):
        reculs = {}
        for consigne in ("prudent", "coute"):
            reculs[consigne] = 0
            for i in range(20):
                a = Assaut(bord(), 3, str(i))
                a.consigner("A", consigne)
                while not a.fin:
                    a.jouer()
                    if any(e["recul"] for e in a.equipes.values()):
                        reculs[consigne] += 1
                        break
        self.assertGreater(reculs["prudent"], 5)
        self.assertEqual(reculs["coute"], 0)


class Brouillard(unittest.TestCase):
    def test_on_ne_voit_que_ce_que_l_on_a_visite(self):
        a = Assaut(bord(), 1)
        self.assertIn("????", texte_assaut(a))
        self.assertNotIn("!", a.carte())
        avant = len(a.explores)
        a.jouer(), a.jouer(), a.jouer()
        self.assertGreater(len(a.explores), avant)
        caches = set(a.noms) - a.explores - {a.commandement, a.quartiers}
        self.assertTrue(all("inconnue" in a.nom(l) for l in caches))

    def test_un_souvenir_vieillit(self):
        a = Assaut(bord(), 1)
        a.connu[a.quartiers] = (3, 0)
        self.assertIn(a.quartiers, a.menaces())
        a.pas = 9
        self.assertNotIn(a.quartiers, a.menaces())
        self.assertIn("vu il y a 9 min", texte_assaut(a))


class Materiel(unittest.TestCase):
    def test_une_armurerie_equipe(self):
        self.assertFalse(any(dotation(bord()).values()))
        self.assertEqual(dotation(bord(1)), {"eclaireurs": 2, "robots": 2, "charges": 2, "boucliers": 2})
        self.assertEqual(dotation(bord(1, 200))["robots"], 0)
        self.assertIn("2 robot(s) d'exploration, 2 de combat", texte_abordage(Abordage(bord(1))))

    def test_le_materiel_aide(self):
        gagnes, morts = [], []
        for n in (0, 1):
            r = [jouer(Assaut(bord(n), 1, str(i))) for i in range(40)]
            gagnes.append(sum(a.fin == "prise" for a in r))
            morts.append(sum(q["sante"] == 0 for a in r for q in a.gens.values()))
        self.assertGreater(gagnes[1], gagnes[0])
        self.assertLess(morts[1], morts[0])

    def test_un_medecin_sauve_des_vies(self):
        morts = []
        for talent in (0, 1000):
            d = bord()
            d["equipage"]["Awa"].update(competence=850)
            total = 0
            for i in range(40):
                a = Assaut(d, 2, str(i))
                a.gens["Awa"]["soin"] = talent
                total += sum(q["sante"] == 0 for q in jouer(a).gens.values())
            morts.append(total)
        self.assertLess(morts[1], morts[0])

    def test_ce_qu_il_en_reste(self):
        c = Carriere("t")
        c.equipage["Nour"]["specialite"] = "combat"
        libre = next(k for k, t in c.vaisseau.cases.items() if t["structure"] and t["structure"]["type"] == "pont" and not t["equipement"])
        c.vaisseau.placer(libre, "armurerie", "acier")
        a = Assaut(c.exporter())
        a.materiel["eclaireurs"] -= 1
        for e in a.equipes.values():
            e["robots"] = []
        self.assertIn("Robots perdus : 3", _apres(c, a)[0])
        self.assertEqual(c.vaisseau.cases[libre]["equipement"]["etat"], 250)
        self.assertEqual((c.equipage["Nour"]["feu"], c.equipage["Nour"]["competence"]), (1, 665))
        self.assertEqual(Carriere.importer(json.loads(json.dumps(c.exporter()))).exporter(), c.exporter())


class Filiere(unittest.TestCase):
    def test_soldat_sergent_lieutenant(self):
        c = Carriere("t")
        nom = c.recruter("combat")[0]
        c.equipage[nom]["competence"] = 700
        self.assertIn("soldat", ecran_equipage(c))
        self.assertIn("devient sergent", executer(c, f"promouvoir {nom}")[1])
        with self.assertRaises(Interdit):  # il faut un bord plus grand
            c.nommer("section", nom)
        for i in range(12):
            c.equipage[f"P{i}"] = dict(c.equipage["Jun"])
        c.echelon = 3
        c.nommer("section", nom)
        self.assertIn("lieutenant", ecran_equipage(c))

    def test_le_responsable_d_abordage_n_a_pas_besoin_d_un_grade(self):
        c = officiers(Carriere("t"))
        c.nommer("abordage", "Jun")
        self.assertEqual((c.postes["abordage"], c.equipage["Jun"]["grade"]), ("Jun", C.MATELOT))
        c.nommer("abordage", "Maud")  # une charge se cumule, et ne rétrograde personne
        self.assertEqual((c.postes["machines"], c.equipage["Jun"]["grade"], c.equipage["Maud"]["grade"]), ("Maud", C.MATELOT, C.OFFICIER))
        self.assertIn("Chef mécanicien, Responsable d'abordage", ecran_equipage(c))


if __name__ == "__main__":
    unittest.main()
