import json
import unittest
from unittest.mock import patch

from chantier import contenu as C
from chantier import conversions as V
from chantier import evenements as EV
from chantier import flotte as F
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.interface import executer
from societe import evenements as E


def evenement(c, **plus):
    pour, contre = [o for o in c.societe["orgs"]][:2]
    return {"id": "x1", "famille": "industriel", "type": "greve", "lieu": "Mars", "habitat": None, "corps": None, "ressource": None, "pour": pour, "contre": contre, "gravite": 50, "depuis": 0, "fin": 9,
            "texte": "La grève gagne Mars.", "fait": None, "besoins": list(EV.GESTES), "besoins_contre": ["saboter"], **plus}


class Evenements(unittest.TestCase):
    def test_tout_ce_que_le_monde_demande_se_joue(self):
        self.assertEqual(set(EV.GESTES), set(E.BESOINS))
        self.assertEqual(set(EV.DEMANDES), set(E.BESOINS))
        self.assertEqual(set(EV.SUITES), set(E.FAMILLES))
        for k, (*_, cadres) in EV.GESTES.items():
            self.assertEqual(set(cadres), {"vaisseau", "habitat"})
            for _, choix in [*cadres.values(), *(x for f in EV.SUITES.values() for x in f)]:
                self.assertTrue(any(not {"exige", "poste"} & set(x) and x["effets"].get("credits", 0) >= 0 for x in choix), k)
                for x in choix:
                    self.assertIn(x.get("exige", "coque"), C.TUILES)
                    self.assertIn(x.get("poste", "second"), C.POSTES)

    def test_chaque_port_en_tire_du_travail(self):
        vues, total = set(), 0
        for graine in range(4):
            c = Carriere(graine)
            for mois in range(6):
                for lieu in C.LIEUX:
                    c.lieu = lieu
                    offres = EV.offres(c)
                    self.assertEqual(offres, EV.offres(c))
                    self.assertLessEqual(len(offres), EV.PAR_PORT)
                    total += len(offres)
                    vues |= {(m["besoin"], m["cadre"]) for m in offres}
                    for m in offres:
                        self.assertNotEqual(m["vers"], lieu)
                        if T._genre(c, m["client"]) == "onu":
                            self.assertEqual(T.obstacles(c, m), [])
                c.passer(31)
        self.assertGreater(total, 150)
        self.assertGreater(len(vues), 12)

    def test_un_client_des_confins_paie_aussi(self):
        c = Carriere()
        c.choisie = json.loads(json.dumps(EV._mission(c, evenement(c, pour="titan", lieu="Lune"), "pour", "titan", "livrer")))
        c.choisie["etapes"] = [T._etape("Alors ?", [V.choix("Oui", "Bien.")], 0)]
        c.partir()
        avant, influence = c.relations["ONU"], c.mission["contenu"]["influence"]
        self.assertEqual(T.terminer(c, c.mission["contenu"])["ONU"], influence)
        self.assertEqual(c.relations["ONU"], avant + influence)

    def test_le_monde_en_garde_la_trace(self):
        for choix, reussi in ((1, True), (3, False)):
            c = Carriere()
            e = evenement(c, lieu="Lune")
            c.choisie = json.loads(json.dumps(EV._mission(c, e, "pour", e["pour"], "evacuer")))
            c.choisie["etapes"] = [T._etape("Alors ?", [V.choix("Oui", "Bien."), V.choix("Bof", "Bon."), V.choix("Non", "Ah.", manque=0.9)], 0)]
            with patch.object(E, "resoudre_contrat", return_value="C'est noté.") as r:
                c.partir()
                c.choisir(choix)
            contrat, resultat = r.call_args.args[2:]
            self.assertEqual((contrat["evenement"], contrat["besoin"], resultat), ("x1", "evacuer", reussi))
            self.assertTrue(any("C'est noté." in t for _, t in c.journal))

    def test_l_adversaire_fait_une_offre(self):
        c = Carriere()
        e = evenement(c)
        m = EV._mission(c, e, "pour", e["pour"], "livrer")
        self.assertTrue(any("Accepter l'offre" in x["texte"] for x in m["etapes"][1]["choix"]))
        m = EV._mission(c, evenement(c, contre=None), "pour", e["pour"], "livrer")
        self.assertFalse(any("Accepter l'offre" in x["texte"] for x in m["etapes"][1]["choix"]))

    def test_un_habitat_bien_garde_resiste_mieux(self):
        c = Carriere()
        c.rang = 3
        h = next(iter(c.societe["habitats"]))
        for points, force in ((100, 0), (1000, 3)):
            with patch("societe.habitats.defense", return_value={"force": points}):
                self.assertEqual(EV._force(c, evenement(c, habitat=h), 3, False), force)


class Conversions(unittest.TestCase):
    def test_chaque_mission_a_ses_deux_versions(self):
        ordinaires = {k for k, t in T.TYPES.items() if "quete" not in t}
        self.assertEqual(ordinaires - {"courrier_scelle"}, set(V.AUTRE))
        for k in V.AUTRE:
            ici = V.CADRE[k]
            la = {"vaisseau": "habitat", "habitat": "vaisseau"}[ici]
            self.assertIs(V.version(k, T.TYPES[k], ici), T.TYPES[k])
            t = V.version(k, T.TYPES[k], la)
            self.assertNotEqual((t["nom"], t["ordre"]), (T.TYPES[k]["nom"], T.TYPES[k]["ordre"]))
            for avant, apres in V.AUTRE[k].get("remplace", ()):
                self.assertIn(apres, json.dumps(t, ensure_ascii=False))
                self.assertNotIn(avant, json.dumps([t["choix"], t.get("suites")], ensure_ascii=False))
            for choix in (t["choix"], *(x for _, x in t.get("suites", ()))):
                self.assertTrue(any(not {"exige", "poste"} & set(x) for x in choix), k)


class Variantes(unittest.TestCase):
    def test_quarante_vaisseaux_et_leurs_variantes_naviguent(self):
        self.assertEqual(len(F.MODELES) + 1, 40)
        for k in F.MODELES:
            for x in F.VARIANTES:
                m, v = F.fiche(f"{k}:{x}"), F.composer(f"{k}:{x}")
                self.assertEqual(v.problemes(m["equipage"] + v.somme("passagers"), m["equipage"]), [], (k, x))
                self.assertGreaterEqual(v.bilan(personnes=m["equipage"])["acceleration"], m["acceleration"])

    def vendeur(self, variante="vole", statut="onu"):
        for graine in range(200):
            c = Carriere(graine)
            c.credits, c.allegeance["statut"] = 10**6, statut
            for k in F.occasions(c):
                if k.endswith(":" + variante) and not F.obstacles(c, k):
                    return c, k
        self.fail("aucune occasion")

    def test_une_coque_volee_coute_moins_et_se_reconnait(self):
        c, k = self.vendeur()
        modele = k.partition(":")[0]
        self.assertIn(k, executer(c, "vaisseaux")[1])
        self.assertIn("coque volée", executer(c, f"vaisseau {k}")[1])
        F.obtenir(c, k)
        c.modele, c.lieu = k, F.O.ORGS[F.MODELES[modele]["origine"]].lieu
        caisse = c.credits
        for _ in range(20):
            F.controler(c)
            c.jour += 1
        self.assertLess(c.credits, caisse)
        self.assertLess(T.contact(c, F.MODELES[modele]["origine"]), 0)
        F.regulariser(c)
        self.assertEqual(c.modele, modele)
        self.assertEqual(Carriere.importer(c.exporter()).exporter(), c.exporter())

    def test_les_armes_rebelles_ne_se_proposent_pas_a_l_onu(self):
        for graine in range(40):
            self.assertTrue(all(k.endswith(":vole") for k in F.occasions(Carriere(graine))))
        c, k = self.vendeur("pirate", "pirate")
        self.assertGreater(F.fiche(k)["plus"]["arme"], F.MODELES[k.partition(":")[0]]["plus"].get("arme", 0))

    def test_un_vaisseau_repris_peut_se_garder(self):
        c = Carriere()
        c.rang = 1
        c.choisie = json.loads(json.dumps(T._offre(c, "repris", "garantie", ports=("Lune",))))
        c.partir()
        c.choisir(3)
        self.assertTrue(c.quais[0]["modele"].endswith(":vole"))
