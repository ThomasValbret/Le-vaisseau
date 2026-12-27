"""Missions proposées, grades et vaisseaux que l'on obtient."""
import json
import unittest
from unittest.mock import patch

from chantier import allegeance as A
from chantier import contenu as C
from chantier import flotte as F
from chantier import personnel as P
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.interface import executer
from chantier.vaisseau import Interdit, Vaisseau
from societe import catalogue as O
from societe import habitats as B
from technologies.catalogue import TECHNOS

from .aide import ancien_vaisseau, moteur_vif


def riche(modele, **etat):
    """Une carrière qui remplit toutes les conditions d'un modèle."""
    m = F.MODELES[modele]
    c = Carriere()
    if "onu" not in m.get("pavillon", C.STATUTS):
        A.changer(c, "pirate", None)
    c.rang, c.credits, c.acte = m["grade"], 10**6, 5
    c.relations = {f: 500 for f in C.FACTIONS}
    c.contacts[m["origine"]] = m.get("contact", 0)
    c.drapeaux += [m["quete"]] if "quete" in m else []
    c.lieu = O.ORGS[m["origine"]].lieu
    for t in m.get("technos", ()):
        c.bord.monde.connues.setdefault(t, (0, c.lieu))
        c.bord.monde.mois = 1200
    for k, v in etat.items():
        setattr(c, k, v)
    return c


def a_portee(c, sauf=()):
    """Le numéro de la première offre que ce vaisseau peut honorer."""
    return next(n for n, m in enumerate(c.offres(), 1) if m.get("type") not in sauf and not T.obstacles(c, m))


def prendre(c, type_, client, *ports):
    with patch("chantier.travaux.version", lambda cle, t, cadre: t):  # la version de la table
        c.choisie = json.loads(json.dumps(T._offre(c, type_, client, ports=ports)))
    return c.choisie


class Missions(unittest.TestCase):
    def test_la_table_est_complete(self):
        genres = {o.genre for o in O.ORGS.values()}
        for k, t in T.TYPES.items():
            with self.subTest(k):
                self.assertTrue(t.get("client") in O.ORGS or set(t["clients"]) <= genres)
                self.assertGreaterEqual(len(t["choix"]), 3)
                for choix in (t["choix"], *(x for _, x in t.get("suites", ()))):
                    self.assertTrue(any(not x.get("exige") and not x.get("poste") for x in choix))  # jamais d'impasse
                for x in [*t["choix"], *(y for _, x in t.get("suites", ()) for y in x)]:
                    self.assertIn(x.get("exige", "coque"), C.TUILES)
                    self.assertIn(x.get("poste", "second"), C.POSTES)
        obtenues = {x["effets"].get("drapeau") for t in T.TYPES.values() for x in t["choix"]}
        self.assertLessEqual({m["quete"] for m in F.MODELES.values() if "quete" in m} - {"escorte"}, obtenues)

    def test_les_parts_varient_et_grandissent_avec_le_grade(self):
        parts = {round(t["credits"] / (t["influence"] + 1)) for t in T.TYPES.values()}
        self.assertGreater(len(parts), 10)
        for k in T.TYPES:
            bas, haut = T.gains(k, 0, "Mars", "Terre"), T.gains(k, 3, "Mars", "Terre")
            self.assertGreater(haut[0], bas[0])
            self.assertGreaterEqual(haut[1], bas[1])
        self.assertGreater(T.gains("fret", 0, "Ceinture", "Terre")[0], T.gains("fret", 0, "Lune", "Terre")[0])

    def test_un_grade_ouvre_des_missions(self):
        vues = {}
        for rang in range(4):
            vues[rang] = set()
            for graine in range(30):
                c = Carriere(graine)
                c.rang = rang
                offres = T.offres(c)
                self.assertTrue(any(not T.obstacles(c, m) for m in offres), (rang, graine))
                self.assertTrue(1 <= len(offres) <= T.OFFRES)
                self.assertTrue(all(T.TYPES[m["type"]]["grade"] <= m["niveau"] <= rang + 2 for m in offres))
                for m in offres:
                    if T._genre(c, m["client"]) == "onu":
                        self.assertEqual((m["niveau"] <= rang, T.obstacles(c, m)), (True, []))
                vues[rang] |= {m["type"] for m in offres}
        self.assertNotIn("sommet", vues[0])
        self.assertIn("sommet", vues[3])

    def test_accepter_partir_et_etre_paye(self):
        ancien_vaisseau(self)   # un trajet d'un jour : rien ne s'use ni ne se perd en route
        c = Carriere()
        self.assertEqual(T.offres(c), T.offres(Carriere()))
        m, avant = prendre(c, "vaccins", "garantie"), dict(c.relations)
        with self.assertRaisesRegex(Interdit, "déjà"):
            c.accepter(1)
        self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())
        caisse = c.credits
        c.partir()
        c.choisir(1)
        self.assertEqual((c.lieu, c.choisie, c.acte, c.courriers), (m["vers"], None, 0, 1))
        self.assertGreaterEqual(c.credits, caisse + m["indemnite"])
        self.assertEqual(c.relations["ONU"], avant["ONU"] + round(m["influence"] * (0.9 + 0.2 * P.aptitude(c, "politique"))))
        self.assertGreater(T.contact(c, m["client"]), 0)
        self.assertEqual((c.echelon, c.eclats), (1, 0))  # la première mission suffit pour passer lieutenant

    def test_renoncer_ou_mal_faire_se_paie(self):
        c = Carriere()
        client = c.accepter(a_portee(c))["client"]
        c.renoncer()
        self.assertEqual((c.choisie, T.contact(c, client)), (None, -T.CONTACT))
        c = Carriere()
        m = prendre(c, "vaccins", "garantie", "Lune")
        caisse, jour = c.credits, c.jour
        c.partir()
        c.choisir(3)
        self.assertLess(c.credits - caisse, m["indemnite"] + c.budget() * (2 + (c.jour - jour) // 30))   # le voyage dure des mois
        self.assertLess(T.contact(c, m["client"]), 0)
        self.assertEqual(c.eclats, 0)

    def test_une_quete_ne_vient_qu_une_fois_et_d_un_ami(self):
        ancien_vaisseau(self)   # il est déjà dans la Ceinture, et peut en repartir
        c = Carriere()
        c.lieu, c.rang = "Ceinture", 1
        self.assertNotIn("noms_de_pallas", [m["type"] for m in T.offres(c)])
        c.contacts["pallas"] = 20
        self.assertEqual(T.offres(c)[0]["type"], "noms_de_pallas")
        c.accepter(1 + next(i for i, m in enumerate(c.offres()) if m["type"] == "noms_de_pallas"))
        c.partir()
        c.choisir(1)
        self.assertIn("quete_pallas", c.drapeaux)
        c.lieu = "Ceinture"
        self.assertNotIn("noms_de_pallas", [m["type"] for m in T.offres(c)])

    def test_des_missions_passent_par_les_habitats(self):
        moteur_vif(self)   # à la puissance des études publiées, les Confins sont à deux ans, au-delà des vivres : on ne les propose pas
        vus, confins = 0, 0
        for graine in range(12):
            c = Carriere(graine)
            c.vaisseau = F.composer("prospecteur")  # il porte assez de vivres pour les Confins
            habitats = {h["id"]: h for h in B.escales(c.societe)}
            for lieu in C.LIEUX:
                c.lieu, c.rang = lieu, 3
                for m in T.offres(c):
                    if "etape" not in m:
                        continue
                    h = habitats[m["etape"]["id"]]
                    vus += 1
                    self.assertIsNone(c.plan(m)["refus"])
                    self.assertLessEqual(c.trajet(m), c.autonomie(m))
                    confins += h["region"] == "Confins"
                    self.assertIn(m["vers"], C.LIEUX)  # on finit toujours dans un port
                    self.assertIn(h["region"], (m["vers"], "Confins", m["de"]))
                    self.assertIn(h["nom"].removeprefix("Le ").removeprefix("La "), m["ordre"])
                    self.assertGreater(c.trajet(m), 0)
        self.assertGreater(vus, 40)
        self.assertGreater(confins, 0)

    def test_un_client_peut_disparaitre_pendant_la_mission(self):
        c = Carriere()
        client = c.accepter(a_portee(c))["client"]
        c.contacts = {o: 0 for o in O.au(c.societe, "Terre")}
        del c.societe["orgs"][client]
        T.lier(c, client, 5)
        self.assertEqual(T.contact(c, client), 5)

    def test_sans_l_onu_il_reste_du_travail(self):
        c = Carriere()
        A.changer(c, "pirate", None)
        c.lieu = "Ceinture"
        self.assertTrue(T.offres(c))
        self.assertTrue(all(T.TYPES[m["type"]].get("libre") for m in T.offres(c)))


class Grades(unittest.TestCase):
    def test_un_grade_s_achete(self):
        c = Carriere()
        with self.assertRaisesRegex(Interdit, "première mission"):
            c.promotion()
        c.echelon = 1
        with self.assertRaisesRegex(Interdit, "30 crédits relationnels"):
            c.promotion()
        c.relations["ONU"], c.eclats = 35, 2
        c.promotion()
        self.assertEqual((c.rang, c.relations["ONU"], c.eclats, c.vaisseau.largeur), (1, 5, 0, C.GRADES[1]["cale"][0]))
        c.echelon = len(C.CARRIERE) - 1
        self.assertIsNone(c.suivant())
        with self.assertRaises(Interdit):
            c.promotion()

    def test_le_service_seul_ne_suffit_plus(self):
        c = Carriere()
        c.service = 10**4
        self.assertEqual(c.rang, 0)

    def test_un_grade_se_merite_par_des_actions_d_eclat(self):
        c = Carriere()
        c.echelon = 1
        for i in range(C.CARRIERE[2]["eclats"]):
            self.assertEqual(c.rang, 0)
            c._eclat()
        self.assertEqual((c.rang, c.eclats, c.relations["ONU"]), (1, 0, 10))

    def test_un_exploit_trop_facile_ne_compte_plus(self):
        for rang, attendu in ((1, 1), (2, 0)):
            c = Carriere()
            prendre(c, "vaccins", "garantie", "Lune")
            c.rang = rang
            c.echelon = max(1, c.echelon)
            c.partir()
            c.choisir(1)
            self.assertEqual(c.eclats, attendu)

    def test_le_successeur_garde_le_grade_pas_les_exploits(self):
        c = Carriere()
        c.rang, c.eclats = 2, 3
        c.mourir()
        self.assertEqual((c.rang, c.eclats), (2, 0))


class Flotte(unittest.TestCase):
    def test_chaque_modele_peut_naviguer(self):
        for k, m in F.MODELES.items():
            with self.subTest(k):
                v = F.composer(k)
                self.assertEqual(v.problemes(m["equipage"] + v.somme("passagers"), m["equipage"]), [])
                b = v.bilan(personnes=m["equipage"])
                self.assertGreaterEqual(b["acceleration"], m["acceleration"])
                self.assertGreaterEqual(min(b["autonomie"], b["ergols"]), m["jours"])
                self.assertTrue(all(v.nombre(t) >= n for t, n in m["plus"].items()))
                self.assertEqual(Vaisseau.importer(json.loads(json.dumps(v.exporter()))).exporter(), v.exporter())
                self.assertTrue(all(t in TECHNOS for t in m.get("technos", ())))
        self.assertEqual(max(m["equipage"] for m in F.MODELES.values()), 200)

    def test_chaque_modele_s_obtient_et_se_pilote(self):
        for k, m in F.MODELES.items():
            with self.subTest(k):
                c = riche(k)
                self.assertEqual(F.obstacles(c, k), [])
                n, monnaie = F.prix(c, k)
                f = O.FACTION[O.ORGS[m["origine"]].lieu]
                avant = c.credits, c.relations[f]
                F.obtenir(c, k)
                self.assertEqual((avant[0] - c.credits, avant[1] - c.relations[f]), (0, n) if monnaie == "influence" else (n, 0))
                F.embarquer(c, k)
                self.assertEqual(c.modele, k)
                self.assertEqual(c.propriete, "attribue" if monnaie == "influence" else "bord")
                while c.personnes() < F.equipage_minimal(c):
                    self.assertTrue(any("au moins" in p for p in c.empechements()))
                    c.recrues = 0
                    c.recruter("machines", min(c.places(), F.equipage_minimal(c) - c.personnes()))
                self.assertFalse(any("au moins" in p for p in c.empechements()))
                self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())

    def test_chaque_condition_compte(self):
        for etat, mot in (({"rang": 0}, "grade"), ({"contacts": {}}, "confiance"), ({"drapeaux": []}, "quête"), ({"lieu": "Terre"}, "se trouve"), ({"relations": dict.fromkeys(C.FACTIONS, 0)}, "influence")):
            c = riche("temoin", **etat)
            self.assertEqual([mot in p for p in F.obstacles(c, "temoin")], [True])
            with self.assertRaisesRegex(Interdit, mot):
                F.obtenir(c, "temoin")
        self.assertIn("crédits", F.obstacles(riche("cargo", credits=0), "cargo")[0])
        c = riche("porte_drones")
        for t in F.MODELES["porte_drones"]["technos"]:
            c.bord.monde.connues.pop(t, None)
        self.assertIn("technologie", F.obstacles(c, "porte_drones")[0])
        c = riche("fregate")
        A.changer(c, "pirate", None)
        self.assertTrue(any("réservé" in p for p in F.obstacles(c, "fregate")))

    def test_un_contact_fache_n_empeche_que_ce_qui_demande_sa_confiance(self):
        c = riche("aviso", contacts={"garantie": -10})
        self.assertEqual(F.obstacles(c, "aviso"), [])

    def test_un_vaisseau_attribue_se_rend_un_vaisseau_achete_se_garde(self):
        c = riche("cargo")
        F.obtenir(c, "cargo")
        with self.assertRaises(Interdit):
            F.vendre(c, "garant")
        self.assertTrue(F.embarquer(c, "cargo"))
        self.assertEqual(c.quais, [])
        c.lieu, c.rang = "Terre", 1
        F.obtenir(c, "aviso")
        self.assertFalse(F.embarquer(c, "aviso"))
        self.assertEqual([q["modele"] for q in c.quais], ["cargo"])
        with self.assertRaisesRegex(Interdit, "À quai ici : cargo"):
            F.embarquer(c, "aviso")
        caisse = c.credits
        prix = F.vendre(c, "cargo")
        self.assertEqual((c.credits, c.quais), (caisse + prix, []))
        self.assertLess(prix, F.prix(c, "cargo")[0])  # on ne s'enrichit pas en revendant

    def test_quitter_l_onu_c_est_partir_avec_le_vaisseau(self):
        c = Carriere()
        A.changer(c, "pirate", None)
        self.assertEqual(c.propriete, "bord")

    def test_une_epave_se_ramene_se_repare_puis_se_pilote(self):
        c = Carriere()
        type_ = next(o for o in O.AU["Terre"] if O.ORGS[o].genre == "syndicat")
        c.choisie = json.loads(json.dumps(T._offre(c, "epave", type_, ports=("Lune",))))
        c.partir()
        c.choisir(1)
        q = c.quais[0]
        k = q["modele"]
        self.assertEqual((q["lieu"], q["propriete"]), (c.lieu, "bord"))
        self.assertGreater(F.abime(q), 100)
        with self.assertRaisesRegex(Interdit, "restaurer"):
            F.embarquer(c, k)
        c.credits = 2000
        r = F.restaurer(c, k)
        self.assertGreater(r["reste"], 0)
        self.assertGreaterEqual(c.credits, 0)
        abimees = F.abime(q)
        c.estimer()
        self.assertEqual(F.abime(q), abimees)  # estimer ne répare rien
        self.assertTrue(any("travaux" in p for p in c.empechements()))
        c.passer(c.estimer())
        self.assertEqual((F.abime(c.quais[0]), c.travaux), (r["reste"], []))
        c.credits = 10**6
        F.restaurer(c, k)
        while c.travaux:
            c.passer(min(400, c.estimer()))
        self.assertEqual(F.abime(c.quais[0]), 0)
        F.embarquer(c, k)
        self.assertEqual(c.modele, k)

    def test_les_logiciels_suivent_l_equipage_pas_les_pieces(self):
        c = riche("cargo")
        deja = c.bord.installees
        logiciel, piece = (next(k for k, t in TECHNOS.items() if t.installation == i and t.palier and k not in deja) for i in ("logiciel", "equipement"))
        c.bord.installees |= {logiciel, piece}
        c.bord.etats |= {logiciel: C.UTILISE, piece: C.UTILISE}
        F.obtenir(c, "cargo")
        F.embarquer(c, "cargo")
        self.assertIn(logiciel, c.bord.installees)
        self.assertNotIn(piece, c.bord.installees)

    def test_ecrans(self):
        c = Carriere()
        n = a_portee(c, ("depeche",))   # un ordre trouvé au marché n'a pas de client à nommer
        for ligne, mot in (("missions", "propose"), ("vaisseaux", "aviso"), ("vaisseau aviso", "Il manque"), ("vaisseau amiral", "Modèles connus"), ("capitaine", "Grade suivant"),
                           (f"accepter {n}", "Client"), ("missions", "Acceptée"), ("renoncer", "rendue"), ("promotion", "première mission"), ("obtenir cargo", "Il vous manque"), ("embarquer cargo", "aucun autre"),
                           ("restaurer cargo", "aucun autre"), ("vendre cargo", "aucun autre")):
            self.assertIn(mot, executer(c, ligne)[1], ligne)
        c = riche("aviso")
        self.assertIn("rendu", executer(c, "obtenir aviso")[1])
        self.assertIn("aviso de liaison", executer(c, "embarquer aviso")[1])


if __name__ == "__main__":
    unittest.main()
