import json
import unittest
from unittest.mock import patch

from chantier.carriere import Carriere
from vaisseau import campagne
from vaisseau.campagne import appliquer, croiser, engager, tour


def carriere(tuiles=()):
    c = Carriere("trace")
    libres = [k for k, d in c.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "pont" and not d["equipement"]]
    for case, t in zip(libres, tuiles):
        c.vaisseau.placer(case, t, "acier")
    return c


def etats(c, type_):
    return [t["etat"] for _, t in c.vaisseau.tuiles() if t["type"] == type_]


def subir(c, adversaire="chasseur"):
    combat = engager(c, adversaire)
    while not combat.fin:
        combat.jouer()
    return combat


class Traces(unittest.TestCase):
    def test_un_combat_subi_marque_le_vaisseau_et_se_sauvegarde(self):
        c = carriere()
        fatigue = c.vie["fatigue"]
        combat = subir(c)
        appliquer(c, combat)
        for module, type_ in campagne.TUILE_DU_MODULE.items():
            self.assertEqual(set(etats(c, type_)), {combat.p.modules[module]})
        self.assertGreater(combat.impacts, 0)
        self.assertLess(min(etats(c, "coque")), 1000)
        self.assertGreater(c.vie["fatigue"], fatigue)
        self.assertIn("Combat contre un chasseur", c.journal[-1][1])
        copie = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(copie.exporter(), c.exporter())

    def test_blesses_et_morts(self):
        c = carriere()
        combat = engager(c, "chasseur")
        uid = {q["nom"]: u for u, q in combat.p.equipage.items()}
        combat.p.equipage[uid["Jun"]]["sante"], combat.p.equipage[uid["Nour"]]["sante"] = 500, 0
        confiance = c.equipage["Maud"]["confiance"]
        combat.rendre()
        lignes = appliquer(c, combat)
        self.assertIn(c.equipage["Jun"]["repos"] - c.jour, range(1, 11))  # dix jours avec un médecin, moins selon le matériel
        self.assertNotIn("Nour", c.equipage)
        self.assertTrue(any("Nour" in l and "mort" in l for l in lignes))
        self.assertLess(c.equipage["Maud"]["confiance"], confiance)

    def test_les_drones_perdus_manquent_au_combat_suivant(self):
        c = carriere(["hangar", "hangar"])
        for perdus, reste in ((1, 3), (2, 1), (1, 0)):
            combat = engager(c, "corsaire")
            self.assertEqual(combat.drones, reste + perdus)
            combat.drones -= perdus
            combat.rendre()
            appliquer(c, combat)
            self.assertEqual(engager(c, "corsaire").drones, reste)

    def test_reddition_et_naufrage(self):
        c = carriere()
        c.credits = 100
        combat = engager(c, "corsaire")
        combat.rendre()
        appliquer(c, combat)
        self.assertEqual(c.credits, 50)
        combat = engager(c, "corsaire")
        combat.p.modules.update(reacteur=0, passerelle=0)
        combat._juger()
        self.assertEqual(combat.fin, "perdu")
        appliquer(c, combat)
        self.assertGreaterEqual(min(etats(c, "reacteur") + etats(c, "pilotage")), 300)

    def test_un_combat_sans_coup_ne_laisse_rien(self):
        c = carriere()
        combat = engager(c, "corsaire")
        combat._finir("treve", "")
        avant = c.vaisseau.exporter()
        self.assertEqual(appliquer(c, combat), ["Aucun dégât."])
        self.assertEqual(c.vaisseau.exporter(), avant)


class Rencontres(unittest.TestCase):
    def test_rares_au_debut_et_plus_frequentes_en_crise(self):
        def compte(hostilite):
            n = 0
            for i in range(400):
                c.jour, c.courriers = i, 1
                c.monde["hostilite"] = dict.fromkeys(c.monde["hostilite"], hostilite) if hostilite else depart
                n += croiser(c) is not None
            return n
        c = Carriere("r")
        depart = dict(c.monde["hostilite"])
        self.assertIsNone(croiser(c), "jamais au premier voyage")
        self.assertLess(compte(None), 40)
        self.assertGreater(compte(95), 80)

    def test_la_boucle_enchaine_depart_combat_et_suite(self):
        c, ecrans = carriere(), []
        reponses = iter(["quitter", "danser", "fin", "rendre"])
        with patch.object(campagne, "croiser", lambda c: "corsaire"):
            c, continuer = tour(c, "partir", lambda _: next(reponses), ecrans.append)
        texte = "\n".join(ecrans)
        self.assertTrue(continuer)
        for attendu in ("un vaisseau coupe votre trajectoire", "On ne quitte pas un combat", "CE QUI RESTE", "Départ de"):
            self.assertIn(attendu, texte)
        with patch.object(campagne, "croiser", lambda c: "corsaire"):  # déjà en route : pas de second combat
            ecrans.clear()
            tour(c, "partir", None, ecrans.append)
            tour(c, "", None, ecrans.append)
        self.assertNotIn("trajectoire", "\n".join(ecrans))

    def test_fin_de_saisie_pendant_un_combat(self):
        def coupe(_):
            raise EOFError
        c = carriere()
        with patch.object(campagne, "croiser", lambda c: "chasseur"):
            c, _ = tour(c, "partir", coupe, lambda _: None)
        self.assertTrue(any("Combat contre" in t for _, t in c.journal))


if __name__ == "__main__":
    unittest.main()
