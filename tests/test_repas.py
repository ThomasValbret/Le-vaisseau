"""Repas par portion, faim personnelle et temps de bord indépendant de l'écran."""

import json
import unittest
from copy import deepcopy

from chantier import objets_bord, quarts, repas
from chantier.carriere import Carriere


class Reserve:
    def __init__(self, paquets):
        self.paquets = paquets
        self.demandes = []

    def prendre(self, demande):
        self.demandes.append(demande)
        nombre = min(self.paquets, demande)
        self.paquets -= nombre
        return nombre


def en_route():
    c = Carriere("repas-essai")
    c.mission = {"contenu": {}, "jours": 0}
    return c


class Repas(unittest.TestCase):
    def test_le_paquet_donne_trois_portions_et_le_stock_peut_refuser(self):
        c, reserve = en_route(), Reserve(1)
        self.assertEqual(repas._portions(c, 2, reserve.prendre), 2)
        self.assertEqual(repas.portions_stock(c, reserve.paquets), 1)
        self.assertEqual(repas._portions(c, 5, reserve.prendre), 1)
        self.assertEqual(repas.portions_stock(c, reserve.paquets), 0)
        self.assertEqual(repas._portions(c, 1, reserve.prendre), 0)

    def test_chaque_portion_servie_a_ete_prelevee(self):
        c, reserve = en_route(), Reserve(640)
        servis = 0
        for jour in range(10):
            services = repas.journee(c, jour, reserve.prendre)
            servis += sum(map(len, (s["servis"] for s in services)))
        self.assertEqual(servis, 640 * repas.PORTIONS_PAQUET - repas.portions_stock(c, reserve.paquets))
        self.assertGreater(servis, 0)

    def test_le_service_debite_les_piles_du_vaisseau(self):
        c = Carriere("repas-avec-stock")
        quarts.activer(c)
        c.mission = {"contenu": {"passagers": 1}}
        avant = repas.portions_stock(c, objets_bord.nombre(c, "rations"))
        services = repas.journee(c, 0, lambda n: objets_bord.consommer(c, "rations", n))
        apres = repas.portions_stock(c, objets_bord.nombre(c, "rations"))
        self.assertEqual(avant - apres, sum(len(s["servis"]) for s in services))
        self.assertLess(apres, avant)
        self.assertIn("passager/1", c.vie["repas"]["gens"])

    def test_creneau_supprime_pour_tout_le_bord_y_compris_le_capitaine(self):
        c, reserve = en_route(), Reserve(640)
        c.mission["contenu"]["passagers"] = 1
        for nom in repas.CRENEAUX:
            repas.regler(c, nom, False)
        services = repas.journee(c, 0, reserve.prendre)
        self.assertEqual(len(services), 3)
        self.assertTrue(all(s["ferme"] and not s["servis"] for s in services))
        self.assertEqual(reserve.demandes, [])
        self.assertEqual(repas.creneaux(c), ())
        repas.regler(c, "soir", True)
        services = repas.journee(c, 1, reserve.prendre)
        self.assertEqual(repas.creneaux(c), ("soir",))
        self.assertIn(c.capitaine["nom"], services[-1]["servis"])
        self.assertIn("passager/1", services[-1]["servis"])

    def test_un_rassasie_saute_son_repas(self):
        c, reserve = en_route(), Reserve(10)
        minute = repas.HORAIRES["matin"]
        resultat = repas.avancer(c, minute, 1, reserve.prendre)[0]
        self.assertEqual(set(resultat["sautes"]), {c.capitaine["nom"], *c.equipage})
        self.assertEqual(reserve.demandes, [])
        self.assertEqual(repas.avancer(c, minute, 1, reserve.prendre), [])

    def test_la_commande_ferme_le_creneau_et_l_affichage_lit_le_service(self):
        c, reserve = en_route(), Reserve(10)
        minute = repas.HORAIRES["midi"]
        avant = deepcopy(c.vie)
        self.assertIn("midi ouvert", repas.commande(c, [], minute))
        self.assertEqual(c.vie, avant)
        self.assertIn("midi fermé", repas.commande(c, ["midi", "non"], minute))
        self.assertIsNone(repas.service_en_cours(c, minute))
        services = repas.avancer(c, minute, 30, reserve.prendre)
        self.assertTrue(repas.service_en_cours(c, minute)["ferme"])
        self.assertEqual(repas.service_en_cours(c, minute), services[0])
        self.assertIsNone(repas.service_en_cours(c, minute + 30))
        self.assertEqual(reserve.demandes, [])

    def test_les_malus_suivent_la_faim_de_chacun(self):
        c, reserve = en_route(), Reserve(0)
        avant = {n: p["confiance"] for n, p in c.equipage.items()}
        for jour in range(3):
            repas.journee(c, jour, reserve.prendre)
        a = sorted(c.equipage)[0]
        self.assertLess(c.equipage[a]["confiance"], avant[a])
        self.assertLess(repas.rendement(c, a), 1)
        e = c.vie["repas"]["gens"]
        e[a]["faim"] = 0
        e[a]["fatigue"] = 0
        e[a]["minute"] = 3 * repas.JOUR
        bilan = repas.resume(c, 3 * repas.JOUR)
        self.assertEqual(bilan["personnes"][a]["faim"], 0)
        self.assertGreater(max(p["irritabilite"] for p in bilan["personnes"].values()), 0)
        self.assertGreater(len({p["faim"] for p in bilan["personnes"].values()}), 1)
        self.assertEqual(repas.rendement(c, a), 1)

    def test_la_serre_et_les_repas_a_quai_epargnent_les_stocks(self):
        c, reserve = en_route(), Reserve(0)
        for x in range(18, 24):
            for y in range(3, 6):
                c.vaisseau.placer((x, y), "serre", "acier")
        self.assertGreaterEqual(c.vaisseau.somme("nourrit"), c.personnes())
        services = repas.journee(c, 0, reserve.prendre)
        self.assertTrue(any(s["servis"] for s in services))
        self.assertEqual(reserve.demandes, [])
        c.mission = None
        services = repas.journee(c, 1, reserve.prendre)
        self.assertTrue(any(s["servis"] for s in services))
        self.assertEqual(reserve.demandes, [])

    def test_meme_resultat_en_pas_de_une_minute_ou_en_journees(self):
        lent, rapide, groupe = en_route(), en_route(), en_route()
        stocks = [Reserve(13) for _ in range(3)]
        for c in (lent, rapide, groupe):
            c.mission["contenu"]["passagers"] = 1
            repas.regler(c, "midi", False)
        fin = 3 * repas.JOUR
        a = repas.avancer(rapide, 0, fin, stocks[0].prendre)
        b = [service for minute in range(fin) for service in repas.avancer(lent, minute, 1, stocks[1].prendre)]
        d = [service for jour in range(3) for service in repas.journee(groupe, jour, stocks[2].prendre)]
        self.assertEqual(a, b)
        self.assertEqual(a, d)
        self.assertEqual(rapide.vie["repas"], lent.vie["repas"])
        self.assertEqual(rapide.vie["repas"], groupe.vie["repas"])
        self.assertEqual(rapide.equipage, lent.equipage)
        self.assertEqual(rapide.equipage, groupe.equipage)
        self.assertEqual(stocks[0].demandes, stocks[1].demandes)
        self.assertEqual(stocks[0].demandes, stocks[2].demandes)

    def test_lecture_sauvegarde_et_depart_ne_dupliquent_rien(self):
        c, reserve = en_route(), Reserve(15)
        avant = deepcopy(c.vie)
        self.assertEqual(repas.faim(c, c.capitaine["nom"], 0), 0)
        self.assertEqual(repas.portions_stock(c, 0), 0)
        self.assertEqual(c.vie, avant)
        repas.journee(c, 0, reserve.prendre)
        d = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual(c.vie["repas"], d.vie["repas"])
        self.assertEqual(repas.journee(d, 0, reserve.prendre), [])
        nom = next(iter(d.equipage))
        del d.equipage[nom]
        repas.journee(d, 1, reserve.prendre)
        self.assertNotIn(nom, d.vie["repas"]["gens"])
