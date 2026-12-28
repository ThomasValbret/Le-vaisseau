"""Ceux qui font route avec nous : des vaisseaux du registre, avant, pendant et après la bataille."""
import unittest
from math import dist
from types import SimpleNamespace
from unittest.mock import patch

from chantier import approches as AP
from chantier import carte as CA
from chantier import escortes as EC
from chantier import fautes
from chantier import motifs as MO
from chantier import renseignement as RE
from chantier import tirs as TI
from chantier.carriere import Carriere
from societe import coques as Q
from societe import navires as N
from societe import orbites as R
from societe.catalogue import org
from tests.aide import officiers
from vaisseau import campagne as K
from vaisseau import rencontres as RC


class Lire:
    bataille = None


class Escortes(unittest.TestCase):
    def setUp(self):
        self.c = c = officiers(Carriere("a"))
        self.onu = next(o for o in sorted(c.societe["orgs"]) if org(c.societe, o).genre == "onu")
        c.courriers = 1
        c.mission = {"jours": 0, "duree": 90, "contenu": {"de": c.lieu, "vers": "Mars", "client": self.onu, "escorte": 2, "etapes": ()}}

    def test_ils_partent_avec_nous_et_leur_voyage_est_au_registre(self):
        c = self.c
        EC.partir(c)
        ceux = EC.compagnons(c)
        self.assertEqual(len(ceux), 2)
        for q in ceux:
            n = N.voyage(c.societe, q["id"])
            self.assertEqual((n["vers"], q["lieu"], q["metier"]), ("Mars", None, "patrouille"))
            self.assertIn(q["nom"], c.journal[-1][1])
        EC.partir(c)
        self.assertEqual(len(EC.compagnons(c)), 2, "on ne part qu'une fois")

    def test_celui_qui_attend_a_quai_part_plutot_qu_un_inconnu(self):
        c = self.c
        q = Q.nouvelle(c.societe, c.monde, "Tenace 7", self.onu, "patrouille", c.lieu, c.monde["mois"])
        q["etat"] = 700
        self.assertIn(q, EC.attendent(c, c.mission["contenu"]))
        EC.partir(c)
        self.assertIn(q, EC.compagnons(c))
        q["etat"] = 100
        self.assertNotIn(q, EC.attendent(c, c.mission["contenu"]), "on n'envoie pas une épave")

    def test_la_carte_les_montre_a_cote_de_nous_tout_le_voyage(self):
        c = self.c
        EC.partir(c)
        for jours in (0, 30, 80):
            c.jour, c.mission["jours"] = 1 + jours, jours
            EC.jour(c)
            avec = [n for n in CA.carte(c)["navires"] if n.get("avec_nous")]
            self.assertEqual(len(avec), 2)
            for n in avec:
                self.assertLess(n["distance"], .001)
                self.assertNotEqual(n["genre"], "inconnu", "nous savons qui est parti avec nous")
        self.assertIn("avec nous", CA.ecran(c))

    def test_un_retard_les_garde_avec_nous_et_l_arrivee_les_libere(self):
        c = self.c
        EC.partir(c)
        ceux = EC.compagnons(c)
        c.jour, c.mission["jours"] = 121, 120
        EC.jour(c)
        N._arriver(c.societe, {"mois": R.mois_du_jour(c.societe, c.jour)})
        self.assertEqual(EC.compagnons(c), ceux)
        c.mission, c.lieu = None, "Mars"
        EC.jour(c)
        self.assertEqual(EC.compagnons(c), [])
        for q in ceux:
            self.assertEqual(q["lieu"], "Mars")
            self.assertIsNone(N.voyage(c.societe, q["id"]))

    def test_le_mois_ne_leur_invente_pas_de_combat_loin_de_nous(self):
        c = self.c
        EC.partir(c)
        avant = [(q["etat"], list(q["vecu"])) for q in EC.compagnons(c)]
        with patch.object(Q, "_en_route", side_effect=lambda s, m, mois, r, q, n, *_: self.assertNotEqual(n.get("avec"), Q.AVEC_NOUS)):
            Q.avancer(c.societe, c.monde)
        self.assertEqual([(q["etat"], q["vecu"]) for q in EC.compagnons(c)], avant)

    def test_au_combat_ce_sont_eux_et_leurs_degats_restent(self):
        c = self.c
        EC.partir(c)
        a, b = EC.compagnons(c)
        a["etat"] = b["etat"] = 900
        combat = K.engager(c, "corsaire", Lire(), allies=RC.notre_escorte(c))
        eux = {x.gabarit["coque"]: x for x in combat.batiments if x.origine == "nous"}
        self.assertEqual(set(eux), {a["id"], b["id"]})
        self.assertTrue(all(x.avis == "ami" for x in eux.values()))
        eux[a["id"]].ennemi, eux[b["id"]].fin, combat.fin = 500, "detruit", "rupture"
        RC.solder(c, combat)
        self.assertEqual(a["etat"], 450)
        self.assertEqual(a["vecu"][-1][2], "il s'est battu à ses côtés")
        self.assertEqual(b["fin"], "detruit")
        self.assertEqual(EC.compagnons(c), [a])

    def test_tirer_sur_l_un_d_eux_l_eloigne_et_lui_donne_une_raison(self):
        c = self.c
        EC.partir(c)
        a, _ = EC.compagnons(c)
        combat = K.engager(c, "corsaire", Lire(), allies=RC.notre_escorte(c))
        lui = next(x for x in combat.batiments if x.gabarit.get("coque") == a["id"])
        combat.offenses.append(lui)
        lui.ennemi, combat.fin = 700, "rupture"
        RC.solder(c, combat)
        K._tirs_fratricides(c, combat)
        self.assertNotIn(a, EC.compagnons(c))
        self.assertIsNotNone(N.voyage(c.societe, a["id"]), "il est toujours en route")
        fautes.etat(c)["fautes"][-1]["sue"] = c.jour
        self.assertEqual(MO.raison(c, a)[0], "riposte")

    def test_une_proie_gardee_tente_moins(self):
        c = self.c
        seul = AP._hardiesse(c, "proie")
        EC.partir(c)
        self.assertLess(AP._hardiesse(c, "proie"), seul / 4)
        self.assertEqual(AP._hardiesse(c, "riposte"), 1)

    def test_une_rencontre_en_route_les_trouve_la(self):
        c, vus = self.c, []
        EC.partir(c)
        qui = next(q for q in c.societe["coques"].values() if q["metier"] == "rodeur" and not q.get("fin"))
        la = {"coque": qui["id"], "autres": [], "surprise": False, "connu": True, "sorte": "proie", "raison": "x", "geometrie": {"distance": 60000., "vitesse": 8.}}
        with patch.object(K, "engager", lambda c, lui, lire, **o: vus.append(o["allies"]) or SimpleNamespace(fin="rupture")), patch.object(K, "_livrer", lambda *a: None):
            K.rencontrer(c, la, Lire(), lambda _: None)
        self.assertEqual({a["coque"] for a in vus[0]}, {q["id"] for q in EC.compagnons(c)})

    def test_l_escadre_d_un_attaquant_le_suit(self):
        c = self.c
        ici = R.mois_du_jour(c.societe, c.jour)
        n = next(n for n in N.en_route(c.societe, ici) if n["genre"] in N.DISCRETS and n.get("coque"))
        q = Q.nouvelle(c.societe, c.monde, "Zélée 3", n["proprio"], n["genre"], c.lieu, c.monde["mois"])
        c.societe["navires"].append({**{k: x for k, x in n.items() if k not in ("trace", "elans")}, "id": "n9999", "coque": q["id"], "nom": q["nom"], "avec": n.get("avec") or n["id"]})
        AP._devier(c, n, {"place": (1e11, 0., 0.), "depart": (0., 3e4, 0.), "jours": 4})
        deux = [x for x in c.societe["navires"] if x["id"] in (n["id"], "n9999")]
        self.assertEqual(deux[0]["deviation"], deux[1]["deviation"])
        self.assertLess(dist(*(N.situer(N.tracer(c.societe, x), ici + .1) for x in deux)), 1e-6)

    def test_on_ne_leur_envoie_pas_un_tir_de_plusieurs_jours(self):
        c = self.c
        EC.partir(c)
        n = N.voyage(c.societe, EC.compagnons(c)[0]["id"])
        with self.assertRaisesRegex(TI.Interdit, "à côté de nous"):
            TI.lancer(c, n["id"], "vite")

    def test_le_dossier_les_nomme_avant_le_depart(self):
        c = self.c
        q = Q.nouvelle(c.societe, c.monde, "Tenace 7", self.onu, "patrouille", c.lieu, c.monde["mois"])
        q["etat"] = 1000
        m = {**c.mission["contenu"], "titre": "x", "type": "otages"}
        c.mission = None
        self.assertIn("Tenace 7", "\n".join(RE.dire_dossier(c, m)))


if __name__ == "__main__":
    unittest.main()
