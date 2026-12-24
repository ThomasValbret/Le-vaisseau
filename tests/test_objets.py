"""Le catalogue d'objets et les drones : python3 -m unittest"""

import unittest

from chantier import contenu, personnel
from objets.catalogue import CANAUX, GENRES_ARME, GENRES_DEFENSE, OBJETS, SUPPORTS, TYPES, accessibles, arme, de_techno, defense, fabricables, parade
from objets.detection import ETAPES, NIVEAUX, chance_detection, chance_impact, credibilite, distance_detection, emission, etape, etape_adverse, leurres, part_sur_le_vrai, signature
from objets.drones import IA_SEULE, MODELES, PROFIL, Drone, Refus, assembler, gene, groupe, modele, montables
from societe import pieces
from technologies.bord import COMPRISE, UTILISEE, Bord
from technologies.catalogue import MONDE, SPECIFIQUES, TECHNOS, VAISSEAU
from technologies.monde import Monde
from technologies.partie import Arbre

SOURCES = {"tuile": contenu.TUILES, "objet": personnel.OBJETS, "implant": personnel.IMPLANTS, "poste": contenu.POSTES,
           "piece": {**pieces.PIECES, **pieces.MACHINES}, "equipement": pieces.EQUIPEMENTS}
D_UNE_PERSONNE = {"travail", "etude", "soin", "sortie", "parole", "quart", "encadre", "moral", "humeur", "indemnite", "soin_bord"}
BASE = ("chassis_leger", "tuyere_chimique", "reservoir_drone", "pile_drone", "cerveau_simple")


def par_type(*types):
    return [o for o in OBJETS.values() if o.type in types]


class Catalogue(unittest.TestCase):
    def test_chaque_technologie_debouche_sur_plusieurs_objets(self):
        for t in SPECIFIQUES.values():
            if t.palier:
                self.assertGreaterEqual(sum(map(len, de_techno(t.id))), 2, t.id)

    def test_tous_les_types_sont_fournis(self):
        for k in TYPES:
            self.assertGreaterEqual(len(par_type(k)), 10, k)

    def test_technologies_existantes(self):
        for o in OBJETS.values():
            for x in [x for g in o.requis for x in g] + list(o.aides):
                self.assertIn(x, TECHNOS, o.id)
            self.assertTrue(o.requis, o.id)

    def test_les_objets_cites_existent_dans_le_jeu(self):
        for o in par_type("existant"):
            source, id_ = o.id.split(":")
            self.assertIn(id_, SOURCES[source])

    def test_valeurs_lisibles(self):
        cles = {"salle": VAISSEAU, "materiel": VAISSEAU, "personnel": VAISSEAU, "salle_station": MONDE, "materiel_station": MONDE, "outil": D_UNE_PERSONNE}
        for o in OBJETS.values():
            if o.type in cles:
                self.assertTrue(o.usage and o.valeurs, o.id)
                self.assertLessEqual(set(o.valeurs), set(cles[o.type]), o.id)

    def test_chaque_materiel_a_sa_salle(self):
        for o in par_type("materiel"):
            self.assertTrue(o.details["dans"] in contenu.TUILES or OBJETS[o.details["dans"]].type == "salle", o.id)
        for o in par_type("materiel_station"):
            d = o.details["dans"]
            self.assertTrue(d in SOURCES["piece"] or OBJETS[d].type == "salle_station", o.id)

    def test_metiers_et_outils_se_branchent(self):
        for o in par_type("personnel"):
            self.assertIn(o.details["specialite"], contenu.SPECIALITES)
        for o in par_type("outil"):
            self.assertIn(o.details["place"], personnel.PLACES)

    def test_risques_complets(self):
        self.assertEqual(OBJETS["oeil_solaire"].details["risque"], "perte de contact")
        for o in par_type("salle_station"):
            self.assertTrue(o.details.get("risque"), o.id)

    def test_versions(self):
        o = OBJETS["laser_leger"]
        self.assertEqual(o.ameliorees(()), o.valeurs)
        mieux = o.ameliorees(o.aides)
        self.assertGreater(mieux["degats"], o.valeurs["degats"])
        self.assertEqual(mieux["masse"], o.valeurs["masse"])


class Acces(unittest.TestCase):
    def test_acheter_puis_fabriquer(self):
        b = Bord(Monde(Arbre(1)))
        self.assertNotIn("laser_leger", accessibles(b))
        b.etats["laser_combat"] = UTILISEE
        self.assertEqual(accessibles(b)["laser_leger"], "acheter")
        b.etats["laser_combat"] = COMPRISE
        self.assertEqual(accessibles(b)["laser_leger"], "fabriquer")

    def test_le_monde_ouvre_de_nouveaux_objets_avec_le_temps(self):
        m = Monde(Arbre(1))
        avant = set(fabricables(m, "Mars"))
        m.avancer(600)
        self.assertLess(avant, set(fabricables(m, "Mars")))


class ArmesEtDefenses(unittest.TestCase):
    def test_genres(self):
        self.assertEqual({arme(o.id)["genre"] for o in par_type("arme")}, set(GENRES_ARME))
        self.assertEqual({defense(o.id)["genre"] for o in par_type("defense")}, set(GENRES_DEFENSE))
        for o in par_type("arme", "defense"):
            self.assertTrue(o.details["sur"] and set(o.details["sur"]) <= set(SUPPORTS))

    def test_chaque_arme_a_plusieurs_parades_et_aucune_defense_ne_pare_tout(self):
        toutes = [defense(o.id) for o in par_type("defense")]
        for g in GENRES_ARME:
            self.assertGreaterEqual(sum(d["efficacite"][g] >= 200 for d in toutes), 2, g)
        for d in toutes:
            self.assertIn(0, d["efficacite"].values(), d["id"])

    def test_les_defenses_se_completent_sans_etre_parfaites(self):
        d = defense("miroirs")
        self.assertEqual(parade("missile", [d]), 0)
        self.assertGreater(parade("faisceau", [d, defense("nuage")]), parade("faisceau", [d]))
        self.assertLess(parade("faisceau", [d, defense("nuage")]), 1000)


class Drones(unittest.TestCase):
    def test_tous_les_modeles_volent(self):
        for k in MODELES:
            d = modele(k)
            self.assertGreater(d.acceleration, 1, k)
            self.assertGreater(d.reserve, 0.5, k)
            p = d.profil()
            for cle in PROFIL:
                self.assertTrue(0 <= p[cle] <= 1000, f"{k} {cle}")
            if p["genres"]:
                self.assertAlmostEqual(sum(p["genres"].values()), 1000, delta=2)

    def test_les_capacites_s_additionnent(self):
        a, b = assembler(BASE), assembler((*BASE, "canon_court", "yeux_optiques"))
        self.assertEqual(b.masse - a.masse, 250 + 40)
        self.assertEqual(b.total["kw"] - a.total["kw"], 10 + 3)
        self.assertGreater(b.profil()["attaque"], a.profil()["attaque"])
        self.assertLess(b.acceleration, a.acceleration)

    def test_inertie(self):
        lent = assembler(BASE)
        self.assertLess(assembler((*BASE, "gyroscopes")).demi_tour, lent.demi_tour)
        self.assertGreater(assembler((*BASE, "plaque_tungstene")).demi_tour, lent.demi_tour)

    def test_refus(self):
        for composants in (("tuyere_chimique",), BASE[:1] + BASE[2:], (*BASE, "chassis_moyen"), (*BASE, "laser_lourd"), (*BASE, "laser_leger"),
                           (*BASE, "plaque_tungstene", "plaque_tungstene", "plaque_tungstene"), (*BASE, *["liaison_radio"] * 4), BASE[:-1], (*BASE, "salle_tir"), [x for x in BASE if x != "reservoir_drone"]):
            with self.assertRaises(Refus):
                assembler(composants)

    def test_un_pilote_limite_l_acceleration(self):
        composants = ("chassis_lourd", "tuyere_pulsee", "reservoir_drone", "reacteur_drone", "gouttes_drone", "gouttes_drone")
        self.assertGreater(assembler((*composants, "cerveau_tactique")).acceleration, assembler((*composants, "cabine_pilote")).acceleration)
        self.assertLessEqual(assembler((*composants, "cabine_pilote")).acceleration, 9)

    def test_l_equipement_change_avec_les_technologies(self):
        self.assertGreater(modele("chasseur", OBJETS["missile_leger"].aides).profil()["attaque"], modele("chasseur").profil()["attaque"])
        self.assertEqual(montables(set()), [])
        self.assertEqual(set(montables(set(TECHNOS))), set(MODELES))

    def test_groupe(self):
        un, deux = groupe([modele("chasseur")]), groupe([modele("chasseur"), modele("leurre")])
        self.assertEqual(deux["nombre"], 2)
        self.assertGreater(deux["interception"], un["interception"])
        self.assertEqual({*PROFIL, "genres", "defenses", "nombre", "nom"}, set(deux))
        self.assertEqual(set(groupe([])), set(deux))

    def test_guerre_electronique_dans_les_deux_sens(self):
        nous, eux = modele("brouilleur").profil(), modele("garde").profil()
        self.assertGreater(gene(nous, eux), 0)
        self.assertEqual(gene(eux, nous), 0)
        durci = Drone((*MODELES["garde"][1], "cage_faraday")).profil()
        self.assertLess(gene(nous, durci), gene(nous, eux))
        seul = Drone([x if x != "cerveau_simple" else "cerveau_borne" for x in MODELES["garde"][1]] + ["coeur_isotope"]).profil()
        self.assertLess(gene(nous, seul), gene(nous, eux))
        self.assertGreater(OBJETS["cerveau_simple"].valeurs["ia"] + 1, IA_SEULE)


FROID = {"chaleur": 300, "radiateurs": "rentres", "profil": True, "peinture": True}
PLEIN_FEU = {"chaleur": 600, "poussee": 100, "actif": True}


class Detection(unittest.TestCase):
    def test_actifs_et_passifs_sur_tous_les_canaux(self):
        d = par_type("detecteur")
        self.assertEqual({o.details["canal"] for o in d}, set(CANAUX))
        self.assertEqual({o.details["mode"] for o in d}, {"actif", "passif"})
        for o in d:
            self.assertEqual(o.valeurs.get("emet", 0) > 0, o.details["mode"] == "actif", o.id)

    def test_chaque_contre_mesure_change_ce_que_l_on_montre(self):
        nu = signature({**PLEIN_FEU, "actif": False, "emet": 100})
        for o in par_type("furtivite"):
            s = signature({**PLEIN_FEU, "actif": False, "emet": 100, "modules": [o.id]})
            self.assertTrue(any(s[c] < nu[c] for c in CANAUX), o.id)
            self.assertTrue(any(s[c] >= nu[c] for c in CANAUX), f"{o.id} cache tout")

    def test_de_loin_on_ne_voit_que_ce_qui_brule_ou_parle(self):
        yeux = ("veille_froide", "grand_oeil", "radar_veille")
        self.assertGreater(chance_detection(yeux, signature(PLEIN_FEU), 60_000), 600)
        self.assertLess(chance_detection(yeux, signature(FROID), 60_000), 50)
        self.assertLess(chance_detection(yeux, signature(FROID), 20_000), 600)
        self.assertGreater(chance_detection(yeux, signature(FROID), 5_000), 950)

    def test_qui_regarde_se_montre(self):
        s = signature({**FROID, "emet": emission(["radar_veille"])})
        self.assertEqual(distance_detection("gonio", signature(FROID)), 0)
        self.assertGreater(distance_detection("gonio", s), 2 * distance_detection("radar_veille", signature({})))

    def test_radiateurs_orientes_d_un_seul_cote(self):
        d = {"chaleur": 800, "radiateurs": "orientes"}
        droit = signature({"chaleur": 800})["thermique"]
        self.assertLess(signature(d)["thermique"], droit)
        self.assertGreater(signature(d, de_face=False)["thermique"], droit)

    def test_des_recepteurs_disperses_percent_la_peinture(self):
        nu, peint = signature({}), signature({"modules": ["coque_large_bande", "manteau_metamateriaux"]})

        def reste(x):
            return distance_detection(x, peint) / distance_detection(x, nu)
        self.assertGreater(reste("recepteurs_disperses"), reste("radar_plan"))

    def test_munitions_chercheuses(self):
        self.assertLess(chance_impact("missile_chaleur", signature(FROID)), chance_impact("missile_chaleur", signature(PLEIN_FEU)))
        self.assertLess(chance_impact("missile_radar", signature(FROID)), chance_impact("missile_radar", signature({})))
        self.assertEqual(chance_impact("missile_silence", signature(FROID)), 0)
        self.assertGreater(chance_impact("missile_silence", signature(PLEIN_FEU)), 700)
        self.assertLess(chance_impact("missile_radar", signature({}), gene=800), chance_impact("missile_radar", signature({})))

    def test_leurres_face_a_une_ia(self):
        lots = {n: {"niveau": n, "nombre": 4} for n in NIVEAUX}
        apres = [credibilite(lots[n], 600, 850) for n in NIVEAUX]
        self.assertEqual(apres, sorted(apres))
        self.assertLess(apres[0], 20)
        self.assertGreater(apres[2], 400)
        self.assertLess(credibilite(lots["calibre"], 600, 850), credibilite(lots["calibre"], 600, 200))
        self.assertLess(credibilite(lots["calibre"], 120, 850, lus=3), credibilite(lots["calibre"], 120, 850))
        self.assertGreater(credibilite(lots["algorithme"], 600, 850, calcul=1000), credibilite(lots["algorithme"], 600, 850, calcul=0))
        self.assertEqual(part_sur_le_vrai(None, 0), 1000)

    def test_les_leurres_protegent(self):
        s = signature({})
        seul = chance_impact("missile_chaleur", s)
        simple = chance_impact("missile_chaleur", s, lot=leurres("leurres"), secondes=240, ia=850)
        acteurs = chance_impact("missile_chaleur", s, lot=leurres("leurres_acteurs"), secondes=240, ia=850)
        self.assertTrue(acteurs < simple < seul)

    def test_introduction_progressive(self):
        b = Bord(Monde(Arbre(1)))
        self.assertEqual(etape(set(b.etats)), 0)
        self.assertEqual(etape({"leurres_algorithmes"}), 0, "on ne saute pas d'étape")
        self.assertEqual(etape(set(TECHNOS)), len(ETAPES) - 1)
        self.assertEqual(etape_adverse(set(TECHNOS), 0), 1)
        for e in ETAPES:
            self.assertLessEqual(set(e["technos"]), set(TECHNOS))

    def test_un_drone_se_cache_aussi(self):
        nu, peint = assembler(BASE), assembler((*BASE, "coque_peinte"))
        self.assertLess(signature(peint.etat())["radar"], signature(nu.etat())["radar"])
        self.assertGreater(peint.profil()["discretion"], nu.profil()["discretion"])
        self.assertEqual(modele("eclaireur").detecteurs(), ["yeux_optiques"])


if __name__ == "__main__":
    unittest.main()
