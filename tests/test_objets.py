"""Le catalogue d'objets et les drones : python3 -m unittest"""

import json
import unittest

from chantier import contenu, personnel
from objets.catalogue import CANAUX, GENRES_ARME, GENRES_DEFENSE, OBJETS, SUPPORTS, TYPES, accessibles, arme, de_techno, defense, fabricables, parade
from objets import armes, atelier, cameras, configurations, munitions, tenue
from objets.physique import physique
from objets.detection import ETAPES, NIVEAUX, chance_detection, chance_impact, credibilite, distance_detection, emission, etape, etape_adverse, leurres, part_sur_le_vrai, signature
from objets.drones import IA_SEULE, MODELES, PROFIL, Drone, Refus, assembler, gene, groupe, modele, montables
from societe import pieces
from technologies.bord import COMPRISE, UTILISEE, Bord
from technologies.catalogue import MONDE, SPECIFIQUES, TECHNOS, VAISSEAU
from technologies.monde import Monde
from technologies.partie import Arbre

SOURCES = {"tuile": contenu.TUILES, "objet": personnel.OBJETS, "implant": personnel.IMPLANTS, "poste": contenu.POSTES,
           "piece": {**pieces.PIECES, **pieces.MACHINES}, "equipement": pieces.EQUIPEMENTS}
D_UNE_PERSONNE = {"travail", "etude", "soin", "sortie", "parole", "quart", "encadre", "moral", "humeur", "indemnite", "soin_bord", "endurance_g", "conscience_g", "souffle_g", "vaisseaux_g", "mobilite_g"}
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

    def test_un_berceau_a_champ_releve_la_limite_du_pilote(self):
        bref = ("chassis_lourd", *("tuyere_solide",) * 4, "reservoir_drone", "pile_drone", "yeux_lidar", "liaison_lumiere", "cabine_pilote")
        sans, avec = assembler(bref), assembler((*bref, "berceau_champ"))
        self.assertLessEqual(sans.acceleration, 9)
        self.assertGreater(avec.acceleration, 9)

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


class Armes(unittest.TestCase):
    TOUT = set(TECHNOS)

    def test_fiches_completes(self):
        self.assertEqual({o.details["famille"] for o in par_type("arme")} | {o.details["famille"] for o in par_type("munition") if "famille" in o.details}, set(armes.FAMILLES))
        for o in par_type("arme"):
            a = armes.fiche(o.id)
            self.assertGreater(a["recharge"], 0)
            if o.details["genre"] == "missile":
                self.assertTrue(set(a["chercheur"]) <= set(CANAUX) and a["vue"], o.id)

    def test_chaque_famille_a_son_caractere(self):
        def coup(id_, *cible):
            return armes.degats(armes.fiche(id_), *cible)
        self.assertLess(coup("laser_lourd", 9000)["coque"], coup("laser_lourd")["coque"])
        self.assertEqual(coup("lance_ions", 26000), coup("lance_ions"))
        self.assertEqual(coup("canon_muons_bord", 0, 500, 900)["bouclier"], 0)
        self.assertGreater(coup("canon_muons_bord", 0, 500, 900)["modules"], 100)
        self.assertGreater(coup("canon_micro_ondes", 0, 1000)["bouclier"], coup("laser_lourd", 0, 1000)["bouclier"])
        self.assertGreater(coup("torpille_rayonnement", 0, 0, 800)["equipage"], 400)

    def test_esquiver_un_obus_pas_un_laser(self):
        rail, laser = armes.fiche("canon_rail"), armes.fiche("laser_lourd")
        self.assertLess(armes.chance_toucher(rail, 5000, esquive=600), armes.chance_toucher(rail, 5000) / 2)
        self.assertEqual(armes.chance_toucher(laser, 5000, esquive=600), armes.chance_toucher(laser, 5000))
        self.assertEqual(armes.chance_toucher(rail, 7000), 0)
        with self.assertRaises(ValueError):
            armes.chance_toucher(armes.fiche("missile_leger"), 10)

    def test_montures(self):
        fixe, tourelle, axe = (armes.fiche("canon_rail", m) for m in ("fixe", "tourelle", "axiale"))
        self.assertGreater(armes.chance_toucher(tourelle, 1000, vitesse=60), armes.chance_toucher(fixe, 1000, vitesse=60))
        self.assertGreater(axe["degats"], fixe["degats"])
        self.assertTrue(armes.manque("missile_leger", "tourelle", sues=self.TOUT))

    def test_plus_l_ia_decide_plus_on_risque(self):
        n = [armes.fiche("canon_rail", mediation=k) for k in range(len(armes.MEDIATIONS))]
        for cle in ("pointage", "prise"):
            self.assertEqual([x[cle] for x in n], sorted(x[cle] for x in n))
        self.assertGreater(n[3]["erreur"], n[1]["erreur"])
        self.assertLess(n[3]["reaction"], n[0]["reaction"])

    def test_une_arme_politique_ne_s_achete_ni_ne_se_fabrique(self):
        m = Monde(Arbre(1))
        b = Bord(m)
        b.etats = dict.fromkeys(TECHNOS, COMPRISE)
        self.assertIn("charge_fission", m.connues)
        politiques = {k for k, o in OBJETS.items() if "politique" in o.details}
        self.assertEqual({OBJETS[k].details["politique"] for k in politiques}, set(armes.REGIMES))
        self.assertFalse(politiques & set(accessibles(b)))
        self.assertIn("torpille_fission", accessibles(b, ("nucleaire",)))
        for lieu in ("Terre", "Mars"):
            self.assertFalse(politiques & set(fabricables(m, lieu)))
        self.assertTrue(armes.manque("canon_rail", mediation=3, sues=self.TOUT))
        self.assertFalse(armes.manque("canon_rail", mediation=3, sues=self.TOUT, titres=("autonome",)))
        self.assertNotIn("serment", munitions.assemblables(self.TOUT))

    def test_le_moment_change_d_une_partie_a_l_autre(self):
        suites = []
        for g in range(10):
            m = Monde(Arbre(g))
            m.avancer(360)
            suites.append({k: max(0, m.connues[k][0]) for k in m.arbre.rythme if k in m.connues})
            self.assertTrue({"antimissile", "guidage_autonome", "tir_rapproche"} <= m.arbre.connues_2155)
        for k in ("laser_ultraviolet", "tetes_multiples", "reseau_tir", "drone_porteur"):
            self.assertGreaterEqual(len({s.get(k) for s in suites}), 3, k)

    def test_munitions_assemblees(self):
        for k in munitions.MODELES:
            m = munitions.modele(k)
            self.assertGreater(armes.fiche(m)["portee"], 5000, k)
            self.assertGreater(chance_impact(m, signature({**PLEIN_FEU, "actif": True})), 200, k)
        nu, lourd = (munitions.Munition(("corps_long", "moteur_liquide", "nez_thermique", c)) for c in ("charge_eclats", "charge_percante"))
        self.assertGreater(nu.reserve, lourd.reserve)
        for pieces_ in (("corps_court", "moteur_poudre", "charge_eclats"), ("corps_court", "moteur_poudre", "nez_radar"), ("corps_court", "moteur_poudre", "charge_fusion_petite", "nez_radar", "fantomes"),
                        ("corps_lourd", "moteur_liquide", "charge_fission_petite", "distributeur", "nez_radar")):
            with self.assertRaises(Refus):
                munitions.Munition(pieces_)

    def test_une_seconde_chance_aide(self):
        base = ("corps_long", "moteur_liquide", "charge_eclats", "nez_radar")
        s = signature({})
        self.assertGreater(chance_impact(munitions.Munition((*base, "cerveau_tenace")), s, 600), chance_impact(munitions.Munition(base), s, 600))


class Atelier(unittest.TestCase):
    def plan(self):
        p = atelier.Plan("chassis_leger")
        for id_, c in (("tuyere_chimique", (1, 2)), ("reservoir_drone", (1, 1)), ("pile_drone", (0, 1)), ("cerveau_simple", (2, 1)), ("canon_court", (1, 0))):
            p.poser(id_, c)
        return p

    def test_formes(self):
        self.assertEqual(set(atelier.FORMES), {k for k, o in OBJETS.items() if "attaches" in o.valeurs})
        for k in atelier.FORMES:
            self.assertEqual(len(atelier.Plan(k).forme), OBJETS[k].valeurs["attaches"], k)

    def test_poser_a_la_main(self):
        p = self.plan()
        self.assertEqual(p.problemes(), [])
        self.assertEqual(p.armes()[0][1], ["avant", "gauche", "droite"])
        for id_, c in (("tuyere_chimique", (0, 0)), ("canon_court", (1, 0)), ("tuyere_chimique", (0, 1)), ("laser_lourd", (0, 2)), ("chassis_leger", (0, 2)), ("salle_tir", (0, 2))):
            with self.assertRaises(atelier.Interdit):
                p.poser(id_, c)
        q = atelier.Plan("chassis_leger")
        with self.assertRaisesRegex(atelier.Interdit, "arrière"):
            q.poser("tuyere_chimique", (1, 1))
        with self.assertRaisesRegex(atelier.Interdit, "extérieur"):
            q.poser("yeux_optiques", (1, 1))
        self.assertTrue(q.problemes())

    def test_la_place_des_pieces_compte(self):
        droit, tordu = self.plan(), self.plan()
        tordu.retirer((1, 2))
        tordu.poser("tuyere_chimique", (0, 2))
        self.assertGreater(tordu.bilan()["perte"], droit.bilan()["perte"])
        self.assertLess(tordu.bilan()["acceleration"], droit.bilan()["acceleration"])

    def test_tous_les_modeles_ont_un_plan(self):
        for k, (_, c) in MODELES.items():
            p = atelier.modele(k)
            self.assertEqual(sorted(p.drone().composants), sorted(c), k)
            self.assertEqual(p.problemes(), [], k)
            self.assertLess(p.bilan()["perte"], 150, k)

    def test_un_porteur_porte_des_drones_qui_portent(self):
        p = atelier.modele("porteur")
        self.assertEqual(len(p.drone().embarques), 3)
        ligne = atelier.modele("ligne")
        self.assertEqual(sum(a["famille"] == "missile" for a, _ in ligne.armes()), 4)
        porteur = atelier.composer(MODELES["porteur"][1], emports=[atelier.modele("garde")])
        self.assertEqual(porteur.drone().etages, 2)
        p = self.plan()
        with self.assertRaises(atelier.Interdit):
            p.accrocher((1, 0), munitions.modele("aiguille"))

    def test_regimes(self):
        p = self.plan()
        p.poser("point_emport", (0, 2))
        p.accrocher((0, 2), munitions.Munition(("corps_long", "moteur_liquide", "charge_fission_petite", "nez_radar")))
        self.assertEqual(p.regimes(), {"nucleaire"})
        self.assertTrue(p.problemes(set(TECHNOS)))
        self.assertEqual(p.problemes(set(TECHNOS), ("nucleaire",)), [])

    def test_conduite_de_tir(self):
        p = atelier.composer(("chassis_leger", "tuyere_chimique", "reservoir_drone", "pile_drone", "cerveau_tactique", "canon_court"), sues=set(TECHNOS), conduite=3)
        self.assertEqual(p.armes()[0][0]["mediation"], 3)
        self.assertEqual(p.regimes(), {"autonome"})
        self.assertNotIn(4, p.conduites())
        self.assertEqual(self.plan().conduites(), [0])

    def test_frapper(self):
        p = self.plan()
        self.assertEqual(p.frapper("avant", 1, 900), ["canon_court"])
        self.assertFalse(p.armes())
        self.assertFalse(p.problemes())
        self.assertIn("tuyere_chimique", p.frapper("arriere", 1, 900))
        self.assertTrue(p.problemes())
        blinde = atelier.modele("brute")
        x = next(c[0] for q in blinde.pieces if q["id"] == "plaque_tungstene" for c in q["cases"])
        self.assertLessEqual(len(blinde.frapper("avant", x, 900)), 1)

    def test_aller_retour(self):
        for k in ("porteur", "ligne", "garde"):
            p = atelier.modele(k)
            d = p.exporter()
            q = atelier.Plan.importer(json.loads(json.dumps(d)))
            self.assertEqual((q.exporter(), q.bilan()), (d, p.bilan()))

    def test_les_pieces_evoluent(self):
        m = Monde(Arbre(2))
        avant = atelier.pieces(set(m.connues))
        m.avancer(600)
        apres = atelier.pieces(set(m.connues))
        self.assertGreater(sum(map(len, apres.values())), sum(map(len, avant.values())))
        self.assertGreater(len(apres["chassis"]), 3)


class Acceleration(unittest.TestCase):
    def test_du_materiel_et_des_outils(self):
        aide = [o for o in OBJETS.values() if o.valeurs.get("endurance_g")]
        self.assertGreaterEqual(sum(o.type == "outil" for o in aide), 3)
        self.assertGreaterEqual(sum(o.type in ("salle", "materiel") for o in aide), 4)


class Tenue(unittest.TestCase):
    def test_une_valeur_par_piece_active(self):
        for k in MODELES:
            p = atelier.modele(k)
            g = tenue.tenues(p)
            self.assertEqual(len(g), len(p.actives))
            self.assertGreater(min(g), 5, k)
            p.pieces[0]["etat"] = 100
            self.assertEqual(len(tenue.tenues(p)), len(p.pieces) - 1)

    def test_materiau_attaches_technologies_et_qualite(self):
        r = tenue.resistance
        self.assertEqual((r("pile_drone", qualite=10) / r("pile_drone", qualite=-10)) > 1.2, True)
        self.assertEqual(r("pile_drone", qualite=50), r("pile_drone", qualite=10))
        self.assertGreater(r("pile_drone", materiau="titane"), r("pile_drone"))
        self.assertGreater(r("pile_drone", appui=1), r("pile_drone", appui=0.5))
        self.assertGreater(r("pile_drone", charge=100), r("pile_drone", charge=1000))
        self.assertGreater(r("pile_drone", ("jonctions_continues",)), r("pile_drone"))
        self.assertGreater(r("pile_drone"), r("pile_drone", etat=400))
        self.assertGreater(r("cerveau_simple"), r("ailettes_drone"))

    def test_la_qualite_reste_celle_de_la_piece(self):
        p = atelier.modele("chasseur")
        q = [x["qualite"] for x in p.pieces]
        self.assertTrue(all(-10 <= x <= 10 for x in q) and len(set(q)) > 2)
        p.nom = "Autre nom"
        copie = atelier.Plan.importer(json.loads(json.dumps(p.exporter())))
        self.assertEqual((tenue.tenues(copie), copie.materiau, copie.qualite), (tenue.tenues(p), p.materiau, p.qualite))

    def test_changer_de_materiau(self):
        p = atelier.modele("eclaireur")
        c, prix, avant = p.pieces[0]["cases"][0], p.prix, tenue.tenues(p)[0]
        p.forger("nanotubes", c)
        self.assertTrue(p.prix > prix and tenue.tenues(p)[0] > avant)
        self.assertTrue(f"{TECHNOS['nanotubes'].nom} : matériau inconnu." in p.problemes({"composite"}))
        self.assertRaises(atelier.Interdit, p.forger, "carton")


class Cameras(unittest.TestCase):
    def test_ce_que_voit_une_camera(self):
        dome = cameras.fiche("cam_dome")
        self.assertTrue(cameras.voit(dome, 5, 40))
        for args in ((20, 0), (5, 90), (5, 0, True), (5, 0, False, True), (5, 0, False, False, 1)):
            self.assertFalse(cameras.voit(dome, *args), args)
        self.assertTrue(cameras.voit(cameras.fiche("cam_paroi"), 3, 0, True, False, 1))
        self.assertTrue(cameras.voit(cameras.fiche("cam_globe"), 3, 200))

    def test_courant_et_coups(self):
        dome, blindee = cameras.fiche("cam_dome"), cameras.fiche("cam_blindee")
        self.assertFalse(cameras.en_marche(dome, coupure=1))
        self.assertTrue(cameras.en_marche(blindee, coupure=12))
        self.assertFalse(cameras.en_marche(blindee, etat=100))
        self.assertGreater(blindee["robustesse"], dome["robustesse"])

    def test_la_forme_que_lit_l_ecran(self):
        for k in cameras.CAMERAS:
            v = OBJETS[k].details["camera"]
            self.assertEqual(set(v), {"portee", "angle", "voit", "lit", "support"}, k)
            self.assertIn(v["support"], ("tuile", "mur", "casque", "robot", "drone"), k)
        self.assertEqual({OBJETS[k].details["camera"]["support"] for k in cameras.CAMERAS}, {"tuile", "mur", "casque", "robot", "drone"})
        self.assertEqual(OBJETS["cam_incendie"].details["camera"]["voit"], ["visible", "thermique", "noir"])

    def test_existantes_au_depart_et_integrees(self):
        b = Bord(Monde(Arbre(1)))
        self.assertEqual(accessibles(b)["cam_dome"], "fabriquer")
        self.assertNotIn("cam_mur", accessibles(b))
        self.assertEqual(cameras.integrees("porte", TECHNOS), ["cam_porte"])
        self.assertEqual(cameras.integrees("porte"), [])
        for k in cameras.CAMERAS:
            f = cameras.fiche(k)
            self.assertTrue(f["portee"] and f["watts"] and physique(k), k)
            self.assertTrue(f["dans"] is None or f["dans"] in contenu.TUILES, k)


class Montages(unittest.TestCase):
    def test_chaque_regime_a_un_montage_et_les_prix_montent_avec_eux(self):
        for r in configurations.REGIMES:
            self.assertIsNotNone(configurations.moins_chere((r,), TECHNOS), r)
        self.assertEqual(configurations.moins_chere(configurations.REGIMES, TECHNOS), "integrale")
        self.assertEqual(configurations.moins_chere(("poussee",), TECHNOS), "fixe")
        self.assertIsNone(configurations.moins_chere(("forte",), ()))
        self.assertEqual([configurations.prix(100, k) for k in configurations.disponibles(TECHNOS)], [100, 125, 160, 180, 280])
        for c in configurations.CONFIGURATIONS.values():
            self.assertTrue(c.techno is None or c.techno in TECHNOS, c.id)
            self.assertEqual("forte" in c.regimes, c.charge > 1.5, c.id)

    def test_fonctionnement(self):
        f = configurations.fonctionne
        self.assertFalse(f("fixe", "apesanteur"))
        self.assertTrue(f("sanglee", "apesanteur", bas_change=True))
        self.assertFalse(f("sanglee", "tambour", bas_change=True))
        self.assertTrue(f("cardan", "tambour", bas_change=True))
        self.assertFalse(f("cardan", "forte"))

    def test_les_sangles_existent_au_depart_les_bottes_se_decouvrent(self):
        b = Bord(Monde(Arbre(2)))
        self.assertNotIn("bottes_mag", accessibles(b))
        self.assertNotIn("sols_magnetiques", b.monde.connues)
        self.assertEqual(configurations.disponibles({k for k, e in b.etats.items() if e})[:2], ["fixe", "sanglee"])


if __name__ == "__main__":
    unittest.main()
