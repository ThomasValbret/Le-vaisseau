"""L'atelier et le hangar interviennent sur le même exemplaire, y compris à l'escale."""
import unittest
from copy import deepcopy

from chantier import bord3d as B3, detours as DT, drones_monde as DM, horloge as H
from chantier import objets_bord as OB, quarts as Q, registre_spatial as RS
from chantier.spatial3d import add
from chantier.carriere import Carriere
from objets.atelier import Plan, modele
from tests.test_stabilisation_quai import reprendre
from tests.test_trajets import partir
from vaisseau import escadrille
from vaisseau.jeu import Jeu
from vaisseau.partie_hybride import PartieHybride


def equiper(c):
    p = PartieHybride(c)
    plan = modele("eclaireur").exporter()
    c.vie["quarts"]["atelier"]["drones"] = [dict(deepcopy(plan), id=f"dr-{i}") for i in (1, 2)]
    p._preparer_drones()
    d = c.vie["drones"]["dr-1"]
    d.update(reserve=.125, coups={"coque": 2})
    d["plan"]["pieces"][0]["etat"] = 200
    return c


def approche():
    c = equiper(partir(None))
    s = c.vie["solaire"]
    for phase in ("evasion", "spirale", "plongee"):
        s.pop(phase, None)
    p, v = B3._port(c, "Lune", s["jour0"])
    s.update(entraine=True, coupe=3600, position=p, vitesse=v, quai=7)
    c.bord3d.vol.position = tuple(p)
    c.bord3d.vol._vitesse(tuple(v))
    return c


def bilan(c):
    q = c.vie["quarts"]
    return (H.instant(c), c.credits, deepcopy(c.vie["drones"]), deepcopy(q["atelier"]),
            deepcopy(q["objets"]), deepcopy(q.get("prelevements3d")))


class Entretien(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terre = equiper(Carriere("trace"))

    def test_reparer_le_plan_reel_sans_ravitailler(self):
        c = reprendre(self.terre)
        j = Jeu(carriere=c)
        d = c.vie["drones"]["dr-1"]
        # Une ancienne sauvegarde comporte deux états différents du même appareil.
        c.vie["quarts"]["atelier"]["drones"][0] = dict(modele("eclaireur").exporter(), id="dr-1")
        d["plan"] = deepcopy(self.terre.vie["drones"]["dr-1"]["plan"])
        plan = Plan.importer(d["plan"])
        cout = escadrille.cout_reparation(plan)
        self.assertGreater(cout, 0)
        avant = c.credits, OB.nombre(c, "composants")
        stock = j.agir({"type": "atelier", "faire": "montrer"})["atelier"]["drones"]
        self.assertEqual((stock[0]["etat"], stock[0]["reparer"]), (escadrille.etat(plan), cout))
        self.assertEqual([x["id"] for x in stock], ["dr-1", "dr-2"])
        self.assertEqual([x["entretien"] for x in stock], [3, 0])
        self.assertEqual(d["plan"]["pieces"][0]["etat"], 200)
        self.assertIsNone(j.agir({"type": "atelier", "faire": "reparer", "n": 0})["refus"])
        self.assertEqual((c.credits + cout, OB.nombre(c, "composants")), avant)
        for y in (c, reprendre(c)):
            fiche = y.vie["drones"]["dr-1"]
            self.assertEqual(fiche["plan"]["pieces"][0]["etat"], 1000)
            self.assertEqual(fiche["plan"], y.vie["quarts"]["atelier"]["drones"][0])
            self.assertEqual((fiche["reserve"], fiche["coups"]), (.125, {"coque": 2}))

    def test_aucun_service_sur_un_appareil_absent_ou_immobilise(self):
        j = Jeu(carriere=reprendre(self.terre))
        for statut in ("déployé", "perdu", "abandonné", "détruit", "maintenance"):
            for action in ("reparer", "demonter", "entretenir"):
                with self.subTest(statut=statut, action=action):
                    c = j.c = reprendre(self.terre)
                    c.vie["drones"]["dr-1"]["statut"] = statut
                    avant = bilan(c)
                    with self.assertRaises(ValueError):
                        j._atelier({"faire": action, "n": 0, "id": "dr-1"})
                    self.assertEqual(bilan(c), avant)
                    self.assertEqual(len(escadrille.embarques(c.exporter())), 1)

    def test_demonter_sans_revendre_ni_perdre_un_homonyme(self):
        c = reprendre(self.terre)
        j = Jeu(carriere=c)
        avant = c.credits
        second = deepcopy(c.vie["drones"]["dr-2"])
        p = Plan.importer(c.vie["drones"]["dr-1"]["plan"])
        ordre = {"type": "atelier", "faire": "demonter", "id": "dr-1", "n": 0}
        self.assertIsNone(j.agir(ordre)["refus"])
        self.assertEqual(c.credits, avant - (-p.prix * escadrille.etat(p) // 2000))
        self.assertEqual(c.vie["drones"]["dr-1"]["statut"], "démonté")
        for y in (c, reprendre(c)):
            jeu = Jeu(carriere=y)
            avant = bilan(y)
            self.assertIsNotNone(jeu.agir(ordre)["refus"])
            self.assertEqual(bilan(y), avant)
            self.assertEqual(y.vie["drones"]["dr-2"], second)
            self.assertEqual([i for i, _ in PartieHybride(y).drones_embarquables()], ["dr-2"])

    def test_escale_et_reprise_meme_service_meme_prelevement(self):
        c = approche()
        Q.avancer_secondes(c, 60)
        self.assertTrue(c.mission)
        self.assertEqual(DT.port_amarrage(c), "Lune")
        for via_jeu, y in ((True, reprendre(c)), (False, c)):
            with self.subTest(via_jeu=via_jeu):
                j = Jeu(carriere=y)
                uid = "dr-1"
                d = y.vie["drones"][uid]
                self.assertTrue(DM._hangar(y, d))
                avant = OB.nombre(y, "composants")
                escale = y.vie["solaire"]["escale"]
                if via_jeu:
                    vue = j.agir({"type": "atelier", "faire": "montrer"})["atelier"]
                    self.assertTrue(vue["a_quai"])
                    self.assertEqual(vue["drones"][0]["entretien"], 3)
                    etat = j.agir({"type": "atelier", "faire": "entretenir", "id": uid})
                    self.assertIsNone(etat["refus"])
                    self.assertEqual(etat["atelier"]["drones"][0]["entretien"], 0)
                else:
                    PartieHybride(y, jeu=j).entretenir_drone(uid)
                self.assertEqual(OB.nombre(y, "composants"), avant - 3)
                self.assertEqual(y.bord3d.stock("composants"), avant - 3)
                self.assertEqual(d["coups"], {})
                self.assertEqual(d["reserve"], modele("eclaireur").drone().reserve)
                self.assertEqual(d["plan"], y.vie["quarts"]["atelier"]["drones"][0])
                self.assertEqual(y.vie["solaire"]["escale"], escale)
                copie = reprendre(y)
                avant = bilan(copie)
                with self.assertRaises(ValueError):
                    PartieHybride(copie).entretenir_drone(uid)
                self.assertEqual(bilan(copie), avant)

    def test_retour_sur_l_elan_puis_entretien_apres_amarrage(self):
        c = approche()
        debut = H.instant(c)
        d = c.vie["drones"]["dr-1"]
        d.update(statut="déployé", reserve=0)
        p, v = RS.etat_cible(c, "bord", debut)
        DM.memoriser(c, d, add(p, (-600, 0, 0)), add(v, (40, 0, 0)), "bord")
        self.assertTrue(DM.detacher(d))
        stock = OB.nombre(c, "composants")
        for pas in (1, 20):
            for sauver in (False, True):
                with self.subTest(pas=pas, reprise=sauver):
                    y = reprendre(c)
                    for t in (2, 4, 60):
                        Q.avancer_secondes(y, debut + t - H.instant(y), pas=pas)
                        if sauver:
                            y = reprendre(y)
                        f = y.vie["drones"]["dr-1"]
                        self.assertEqual(H.instant(y), debut + t)
                        self.assertEqual(f["statut"], "déployé" if t == 2 else "bord")
                        self.assertEqual((f["reserve"], f["coups"]), (0, {"coque": 2}))
                        self.assertEqual(OB.nombre(y, "composants"), stock)
                        bord = RS.etat_cible(y, "bord", debut + t)
                        if t == 2:
                            self.assertNotEqual(DM.position(y, f), bord)
                        else:
                            self.assertEqual(DM.position(y, f), bord)
                        if t < 60:
                            avant = bilan(y)
                            with self.assertRaises(ValueError):
                                DM.entretenir(y, "dr-1")
                            self.assertEqual(bilan(y), avant)
                    self.assertEqual(DT.port_amarrage(y), "Lune")
                    self.assertIs(DM.entretenir(y, "dr-1"), f)
                    self.assertEqual(OB.nombre(y, "composants"), stock - 3)
                    self.assertEqual(f["reserve"], modele("eclaireur").drone().reserve)
                    self.assertEqual(f["coups"], {})

    def test_identifiant_en_desaccord_ou_cout_non_couvert(self):
        c = reprendre(self.terre)
        j = Jeu(carriere=c)
        c.credits = 0
        for ordre in (dict(faire="entretenir", n=0), dict(faire="entretenir", id="dr-1", n=1),
                      dict(faire="demonter", id="dr-2", n=0), dict(faire="reparer", id="dr-1")):
            with self.subTest(ordre=ordre):
                avant = bilan(c)
                with self.assertRaises(ValueError):
                    j._atelier(ordre)
                self.assertEqual(bilan(c), avant)
        c.vie["quarts"]["atelier"]["drones"].append({"id": "dr-1"})
        avant = bilan(c)
        with self.assertRaises(ValueError):
            j._atelier(dict(faire="entretenir", id="dr-1"))
        self.assertEqual(bilan(c), avant)

    def test_plan_illisible_ne_bloque_pas_le_second_appareil(self):
        c = reprendre(self.terre)
        c.vie["drones"]["dr-1"]["plan"] = {"id": "dr-1"}
        j = Jeu(carriere=c)
        stock = j.agir({"type": "atelier", "faire": "montrer"})["atelier"]["drones"]
        self.assertEqual([(x["n"], x["id"]) for x in stock], [(1, "dr-2")])
        avant = bilan(c)
        self.assertIsNotNone(j.agir({"type": "atelier", "faire": "entretenir", "id": "dr-1"})["refus"])
        self.assertEqual(bilan(c), avant)

    def test_refus_sans_debit(self):
        for motif in ("hors_quai", "hangar", "arret", "retour", "coque", "absent", "pieces", "coups", "plan"):
            with self.subTest(motif=motif):
                c = reprendre(self.terre)
                p = PartieHybride(c)
                d = c.vie["drones"]["dr-1"]
                if motif == "hors_quai":
                    c.vie["solaire"]["integre"] = True
                elif motif == "hangar":
                    d["hangar"] = "retiré"
                elif motif == "arret":
                    next(m for m in DM.hangars(c) if m.uid == d["hangar"]).service = 0
                elif motif == "retour":
                    d.update(hangar=None, coque_vol=c.vie.get("generation_coque", 0))
                elif motif == "coque":
                    d["coque_vol"] = c.vie.get("generation_coque", 0) + 1
                elif motif == "absent":
                    c.perso["absents"][c.capitaine["nom"]] = {}
                elif motif == "coups":
                    d["coups"] = {"coque": -1}
                elif motif == "pieces":
                    OB.consommer(c, "composants", OB.nombre(c, "composants") - 3)
                    c.bord3d.prendre("composants", .5)
                else:
                    d["plan"] = {"id": "dr-1"}
                avant = bilan(c)
                with self.assertRaises(ValueError):
                    p.entretenir_drone("dr-1")
                self.assertEqual(bilan(c), avant)
