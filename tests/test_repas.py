"""Repas par portion, faim personnelle et temps de bord indépendant de l'écran."""

import json
import unittest
from copy import deepcopy

from chantier import personnes as PE
from chantier import objets_bord, quarts, repas
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit


class Reserve:
    def __init__(self, paquets):
        self.paquets = paquets
        self.demandes = []
        self.production = []

    def prendre(self, demande):
        self.demandes.append(demande)
        nombre = min(self.paquets, demande)
        self.paquets -= nombre
        return nombre

    def stocker(self, nombre):
        self.production.append(nombre)
        self.paquets += nombre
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

    def test_trois_repas_ouverts_suffisent_a_tous_sur_90_jours(self):
        for graine in range(12):
            c = Carriere(graine)
            c.mission = {"contenu": {}}
            for n in c.equipage:
                PE.de(c, n)["sante"] = []       # une dépression peut couper l'appétit : voir test_vivres
            avant = {n: p["confiance"] for n, p in c.equipage.items()}
            for jour in range(90):
                repas.journee(c, jour, lambda n: n)
            self.assertTrue(all(repas.fatigue(c, n) == 0 for n in avant), graine)
            self.assertEqual({n: p["confiance"] for n, p in c.equipage.items()}, avant)

    def test_moins_de_repas_aggrave_le_deficit_et_le_rendement(self):
        pertes = []
        for fermes in ((), ("midi",), ("matin", "midi"), repas.CRENEAUX):
            c = en_route()
            for nom in fermes:
                repas.regler(c, nom, False)
            for jour in range(90):
                repas.journee(c, jour, lambda n: n)
            pertes.append(sum(1 - repas.rendement(c, nom) for nom in c.equipage))
        self.assertEqual(pertes[0], 0)
        self.assertTrue(all(b - a > 0.5 for a, b in zip(pertes, pertes[1:])), pertes)

    def test_la_serre_produit_des_paquets_et_ne_reduit_pas_les_besoins(self):
        c, reserve = en_route(), Reserve(0)
        for x in range(18, 24):
            for y in range(3, 6):
                c.vaisseau.placer((x, y), "serre", "acier")
        self.assertGreaterEqual(c.vaisseau.somme("nourrit"), c.personnes())
        production = c.vaisseau.somme("nourrit")
        services = repas.journee(c, 0, reserve.prendre, deposer_production=reserve.stocker)
        self.assertTrue(any(s["servis"] for s in services))
        self.assertEqual(reserve.production, [production])
        self.assertEqual(repas.PORTIONS_PAQUET * production - repas.portions_stock(c, reserve.paquets),
                         sum(len(s["servis"]) for s in services))
        repas.journee(c, 0, reserve.prendre, deposer_production=reserve.stocker)
        self.assertEqual(reserve.production, [production])
        avant = list(reserve.demandes)
        c.mission = None
        services = repas.journee(c, 1, reserve.prendre, deposer_production=reserve.stocker)
        self.assertTrue(any(s["servis"] for s in services))
        self.assertGreater(len(reserve.demandes), len(avant))
        self.assertEqual(reserve.production, [production, production])

    def test_recolte_non_stockee_ne_nourrit_personne(self):
        c, reserve = en_route(), Reserve(0)
        c.vaisseau.placer((18, 3), "serre", "acier")
        resultats = repas.journee(c, 0, reserve.prendre, deposer_production=lambda n: 0)
        self.assertEqual(repas.resume(c, 0)["recolte"]["stockees"], 0)
        self.assertGreater(repas.resume(c, 0)["recolte"]["produites"], 0)
        self.assertTrue(any(s["manques"] for s in resultats))
        self.assertFalse(any(s["servis"] for s in resultats))

    def test_le_vol_sans_contrat_epuise_les_rations_du_bord(self):
        from chantier import bord3d, intendance

        c = Carriere("repas-sans-contrat")
        quarts.activer(c)
        solaire = bord3d.placer_solaire(c)
        solaire["vol_solaire"] = True
        objets_bord.consommer(c, "rations", objets_bord.nombre(c, "rations"))
        objets_bord.poser(c, "rations", 1, quarts.Plan(c).libres[0])
        resultat = intendance.avancer(c, 0, repas.JOUR)
        self.assertEqual(objets_bord.nombre(c, "rations"), 0)
        portions = sum(len(s["servis"]) + len(s.get("supplements", ())) for s in resultat)
        self.assertEqual(portions, repas.PORTIONS_PAQUET)
        self.assertTrue(any(s["manques"] for s in resultat))

    def test_la_ration_nominative_reste_a_la_personne(self):
        c, reserve = en_route(), Reserve(1)
        repas.regler(c, "matin", False)
        repas.distribuer(c, "personnel")
        repas.avancer(c, 0, repas.HORAIRES["midi"], reserve.prendre)
        personnes, gens = repas._personnes(c, 0)
        a, b = personnes[:2]
        self.assertEqual(repas._distribuer_un(c, [a], gens, reserve.prendre, True), [a])
        self.assertEqual(repas._distribuer_un(c, [b], gens, reserve.prendre, True), [])
        self.assertEqual(repas._distribuer_un(c, [a], gens, reserve.prendre, True), [a])
        self.assertEqual(repas.portions_stock(c, reserve.paquets), 1)

    def test_le_supplement_est_nominatif_et_preleve_du_stock(self):
        c, reserve = en_route(), Reserve(20)
        debut = repas.HORAIRES["matin"]
        capitaine = c.capitaine["nom"]
        repas.attribuer(c, capitaine, 1)
        repas.avancer(c, 0, debut, reserve.prendre)
        _, gens = repas._personnes(c, 0)
        for p in gens.values():
            p.update(faim=100, minute=debut)
        avant = repas.portions_stock(c, reserve.paquets)
        service = repas.avancer(c, debut, 1, reserve.prendre)[0]
        self.assertEqual(service["supplements"], [capitaine])
        self.assertEqual(avant - repas.portions_stock(c, reserve.paquets), len(service["servis"]) + 1)
        self.assertLess(repas.faim(c, capitaine, debut), repas.faim(c, next(iter(c.equipage)), debut))

    def test_meme_resultat_en_pas_de_une_minute_ou_en_journees(self):
        lent, rapide, groupe = en_route(), en_route(), en_route()
        stocks = [Reserve(13) for _ in range(3)]
        for c in (lent, rapide, groupe):
            c.mission["contenu"]["passagers"] = 1
            c.vaisseau.placer((18, 3), "serre", "acier")
            repas.distribuer(c, "personnel")
            repas.attribuer(c, c.capitaine["nom"], 1)
            repas.regler(c, "midi", False)
        fin = 3 * repas.JOUR
        a = repas.avancer(rapide, 0, fin, stocks[0].prendre, deposer_production=stocks[0].stocker)
        b = [service for minute in range(fin)
             for service in repas.avancer(lent, minute, 1, stocks[1].prendre, deposer_production=stocks[1].stocker)]
        d = [service for jour in range(3)
             for service in repas.journee(groupe, jour, stocks[2].prendre, deposer_production=stocks[2].stocker)]
        self.assertEqual(a, b)
        self.assertEqual(a, d)
        self.assertEqual(rapide.vie["repas"], lent.vie["repas"])
        self.assertEqual(rapide.vie["repas"], groupe.vie["repas"])
        self.assertEqual(rapide.equipage, lent.equipage)
        self.assertEqual(rapide.equipage, groupe.equipage)
        self.assertEqual(stocks[0].demandes, stocks[1].demandes)
        self.assertEqual(stocks[0].demandes, stocks[2].demandes)
        self.assertEqual(stocks[0].production, stocks[1].production)
        self.assertEqual(stocks[0].production, stocks[2].production)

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

    def test_urgence_ne_saute_le_repas_que_des_personnes_mobilisees(self):
        c, reserve = en_route(), Reserve(30)
        mobilise = next(iter(c.equipage))
        autre = c.capitaine["nom"]
        repas.declarer_urgence(c, "feu-1", [mobilise], repas.HORAIRES["matin"], 600, "incendie")
        repas.avancer(c, 0, repas.HORAIRES["matin"], reserve.prendre)
        _, gens = repas._personnes(c, 0)
        for p in gens.values():
            p.update(faim=100, minute=repas.HORAIRES["matin"])
        service = repas.avancer(c, repas.HORAIRES["matin"], 1, reserve.prendre)[0]
        self.assertIn(mobilise, service["sautes_urgence"])
        self.assertNotIn(mobilise, service["servis"])
        self.assertIn(autre, service["servis"])
        self.assertEqual(service["mobilises"], [mobilise])
        self.assertEqual(c.vie["repas"]["urgences"]["feu-1"]["reports"][mobilise], ["0:matin"])

    def test_reprise_hors_creneau_apres_urgence_et_prelevement_reel(self):
        c, reserve = en_route(), Reserve(30)
        mobilise = next(iter(c.equipage))
        repas.declarer_urgence(c, "avarie-1", [mobilise], 360, 600, "avarie")
        resultats = repas.avancer(c, 0, 601, reserve.prendre)
        reprises = [s for s in resultats if s["creneau"] == "rattrapage"]
        self.assertEqual(len(reprises), 1)
        self.assertIn(mobilise, reprises[0]["servis"])
        self.assertEqual(reprises[0]["urgence"], "avarie-1")
        self.assertTrue(c.vie["repas"]["urgences"]["avarie-1"]["rattrape"])
        self.assertEqual(repas.avancer(c, 0, 601, reserve.prendre), [])
        self.assertEqual(repas.resume(c, 601)["rattrapages"], 1)

    def test_urgence_ouverte_puis_levee_declenche_la_reprise(self):
        c, reserve = en_route(), Reserve(30)
        mobilise = next(iter(c.equipage))
        repas.declarer_urgence(c, "abordage-sortant", [mobilise], 360, nature="abordage")
        repas.avancer(c, 0, 361, reserve.prendre)
        repas.lever_urgence(c, "abordage-sortant", 480)
        resultats = repas.avancer(c, 361, 120, reserve.prendre)
        self.assertTrue(any(s["creneau"] == "rattrapage" and s["urgence"] == "abordage-sortant" for s in resultats))
        with self.assertRaises(Interdit):
            repas.lever_urgence(c, "abordage-sortant", 500)

    def test_urgence_finie_a_l_heure_du_collectif_ne_double_pas_le_repas(self):
        c, reserve = en_route(), Reserve(30)
        mobilise = next(iter(c.equipage))
        repas.declarer_urgence(c, "combat-1", [mobilise], 360, repas.HORAIRES["midi"], "combat")
        resultats = repas.avancer(c, 0, repas.HORAIRES["midi"] + 1, reserve.prendre)
        self.assertFalse(any(s["creneau"] == "rattrapage" for s in resultats))
        self.assertNotIn(mobilise, resultats[0]["servis"])
        self.assertIn(mobilise, resultats[1]["servis"])

    def test_effort_soutenu_augmente_les_besoins_et_provoque_une_carence(self):
        actif, calme = en_route(), en_route()
        nom = next(iter(actif.equipage))
        for jour in range(10):
            repas.enregistrer_effort(actif, nom, jour, 8 * 60, "intense")
            repas.journee(actif, jour, lambda n: n)
            repas.journee(calme, jour, lambda n: n)
        a = actif.vie["repas"]["gens"][nom]
        b = calme.vie["repas"]["gens"][nom]
        self.assertGreater(a["carences"]["energie"], 0)
        self.assertGreater(a["carences"]["sodium"], 0)
        self.assertEqual(b["carences"]["energie"], 0)
        self.assertEqual(b["carences"]["sodium"], 0)
        self.assertEqual(a["carences"]["vitamine_c"], b["carences"]["vitamine_c"])

    def test_effort_modere_ne_change_pas_le_besoin_en_vitamines(self):
        c = en_route()
        nom = c.capitaine["nom"]
        repas.avancer(c, 0, 1, lambda n: n)
        _, gens = repas._personnes(c, 0)
        avant = repas._besoins_nutritionnels(c, nom, gens[nom], 0)
        repas.enregistrer_effort(c, nom, 0, 240, "moderee")
        apres = repas._besoins_nutritionnels(c, nom, gens[nom], 0)
        self.assertGreater(apres["energie"], avant["energie"])
        self.assertGreater(apres["proteines"], avant["proteines"])
        self.assertEqual(apres["vitamine_c"], avant["vitamine_c"])
        self.assertEqual(apres["vitamine_b12"], avant["vitamine_b12"])
        with self.assertRaises(Interdit):
            repas.enregistrer_effort(c, nom, 0, 60, "inventee")

    def test_trois_repas_ne_carentent_pas_un_bord_bien_nourri(self):
        c = en_route()
        for jour in range(90):
            repas.journee(c, jour, lambda n: n)
        for p in c.vie["repas"]["gens"].values():
            self.assertTrue(all(x == 0 for x in p["carences"].values()))
            self.assertTrue(all(p["reserves"][k] > 0 for k in repas.NUTRIMENTS))

    def test_carence_specifique_est_cachee_puis_diagnostiquee_selon_l_examen(self):
        c = en_route()
        nom = c.capitaine["nom"]
        repas.avancer(c, 0, 1, lambda n: n)
        _, gens = repas._personnes(c, 0)
        gens[nom]["reserves"]["vitamine_c"] = 0
        gens[nom]["carences"]["vitamine_c"] = 20
        self.assertEqual(repas.resume(c, 1)["personnes"][nom]["carences"], {})
        self.assertEqual(repas.diagnostiquer(c, nom, 0, 0), [])
        trouves = repas.diagnostiquer(c, nom, 0, 1000)
        self.assertEqual([x["nutriment"] for x in trouves], ["vitamine_c"])
        self.assertIn("vitamine_c", repas.resume(c, 1)["personnes"][nom]["carences"])
        self.assertIn("Vitamine C", repas.commande(c, [], 1))

    def test_prescription_exige_un_diagnostic(self):
        c = en_route()
        nom = c.capitaine["nom"]
        with self.assertRaises(Interdit):
            repas.prescrire(c, nom, "vitamine_c", 0, doses=1, jours=2)
        with self.assertRaises(Interdit):
            repas.diagnostiquer(c, "inconnu", 0, 1000)

    def test_traitement_cible_consomme_les_supplements_et_fait_regresser_la_carence(self):
        c, reserve = en_route(), Reserve(20)
        nom = c.capitaine["nom"]
        repas.avancer(c, 0, 1, reserve.prendre)
        _, gens = repas._personnes(c, 0)
        gens[nom]["reserves"]["vitamine_c"] = 0
        gens[nom]["carences"]["vitamine_c"] = 48
        repas.diagnostiquer(c, nom, 0, 1000)
        repas.prescrire(c, nom, "vitamine_c", 0, doses=3, jours=2)
        appels = []

        def fournir(personne, nutriment, nombre):
            appels.append((personne, nutriment, nombre))
            return nombre

        repas.journee(c, 0, reserve.prendre, prendre_supplements=fournir)
        repas.journee(c, 1, reserve.prendre, prendre_supplements=fournir)
        self.assertEqual(appels, [(nom, "vitamine_c", 3), (nom, "vitamine_c", 3)])
        self.assertEqual(gens[nom]["traitements"], {})
        self.assertEqual(gens[nom]["carences"]["vitamine_c"], 0)
        self.assertEqual(repas.carences(c, nom), {})
        self.assertEqual(c.vie["repas"]["hier_traitements"][0]["recu"], 3)

    def test_traitement_sans_stock_reste_a_faire_et_peut_etre_arrete(self):
        c = en_route()
        nom = c.capitaine["nom"]
        repas.avancer(c, 0, 1, lambda n: n)
        _, gens = repas._personnes(c, 0)
        gens[nom]["carences"]["fer"] = 30
        repas.diagnostiquer(c, nom, 0, 1000)
        repas.prescrire(c, nom, "fer", 0, doses=1, jours=3)
        repas.journee(c, 0, lambda n: n, prendre_supplements=lambda n, k, d: 0)
        self.assertEqual(gens[nom]["traitements"]["fer"]["reste"], 3)
        self.assertEqual(c.vie["repas"]["hier_traitements"], [{"nom": nom, "nutriment": "fer", "demande": 1, "recu": 0}])
        repas.arreter_traitement(c, nom, "fer")
        self.assertEqual(gens[nom]["traitements"], {})

    def test_nutrition_suit_capitaine_equipage_et_passagers(self):
        c = en_route()
        c.mission["contenu"]["passagers"] = 2
        repas.journee(c, 0, lambda n: n)
        for nom in repas._presents(c):
            p = c.vie["repas"]["gens"][nom]
            self.assertEqual(set(p["reserves"]), set(repas.NUTRIMENTS))
            self.assertEqual(set(p["carences"]), set(repas.NUTRIMENTS))

    def test_urgences_nutrition_et_traitements_identiques_a_toutes_les_vitesses(self):
        lent, rapide, groupe = en_route(), en_route(), en_route()
        stocks = [Reserve(50) for _ in range(3)]
        supplements = [[], [], []]
        resultats = []
        for i, c in enumerate((lent, rapide, groupe)):
            nom = next(iter(c.equipage))
            repas.declarer_urgence(c, "feu", [nom], 360, 600, "incendie")
            repas.enregistrer_effort(c, nom, 0, 120, "intense")
            repas.avancer(c, 0, 1, stocks[i].prendre)
            _, gens = repas._personnes(c, 0)
            gens[nom]["carences"]["vitamine_c"] = 20
            repas.diagnostiquer(c, nom, 0, 1000)
            repas.prescrire(c, nom, "vitamine_c", 0, doses=1, jours=2)

        def fournir(i):
            def stock(nom, nutriment, nombre):
                supplements[i].append((nom, nutriment, nombre))
                return nombre
            return stock

        resultats.append(repas.avancer(rapide, 1, 2 * repas.JOUR - 1, stocks[1].prendre,
                                       prendre_supplements=fournir(1)))
        resultats.append([s for minute in range(1, 2 * repas.JOUR)
                          for s in repas.avancer(lent, minute, 1, stocks[0].prendre,
                                                 prendre_supplements=fournir(0))])
        resultats.append([s for jour in range(2)
                          for s in repas.journee(groupe, jour, stocks[2].prendre,
                                                 prendre_supplements=fournir(2))])
        self.assertEqual(resultats[0], resultats[1])
        self.assertEqual(resultats[0], resultats[2])
        self.assertEqual(rapide.vie["repas"], lent.vie["repas"])
        self.assertEqual(rapide.vie["repas"], groupe.vie["repas"])
        self.assertEqual(supplements[0], supplements[1])
        self.assertEqual(supplements[0], supplements[2])
        json.dumps(rapide.exporter(), ensure_ascii=False)
        d = Carriere.importer(json.loads(json.dumps(rapide.exporter())))
        self.assertEqual(d.vie["repas"], rapide.vie["repas"])
        self.assertEqual(repas.journee(d, 1, stocks[1].prendre), [])
