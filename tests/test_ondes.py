import json
import unittest

from chantier import communications as CO
from chantier import fautes as F
from chantier import occasions as O
from chantier import quarts as Q
from chantier.carriere import Carriere
from societe import habitats as B
from vaisseau.jeu import Jeu


def ouvert():
    j = Jeu()
    e = j.agir({"type": "radio", "faire": "ouvrir"})
    return j, e


class Ondes(unittest.TestCase):
    def test_la_radio_ne_se_calcule_qu_ouverte(self):
        j, e = ouvert()
        self.assertTrue(e["radio"]["liste"])
        self.assertNotIn("radio", j.agir({"type": "radio", "faire": "fermer"}))

    def test_on_parle_et_la_reponse_attend_la_lumiere(self):
        j, e = ouvert()
        loin = next(x for x in e["radio"]["liste"] if x["id"] == "port:Mars")
        self.assertGreater(loin["delai_min"], 1)
        e = j.agir({"type": "radio", "faire": "ouvrir", "qui": "port:Mars"})
        s = next(s for s in e["radio"]["sujets"] if s["cle"] == "donnees")
        e = j.agir({"type": "radio", "faire": "dire", "qui": "port:Mars", "sujet": "donnees", "choix": s["choix"][0]["cle"]})
        self.assertIsNone(e["refus"])
        x = e["radio"]["echanges"][0]
        self.assertNotIn("reponse", x)
        e = j.agir({"type": "temps", "n": 1})
        self.assertFalse([v for v in e["evenements"] if v["type"] == "radio"])
        e = j.agir({"type": "temps", "n": x["dans"]})
        self.assertEqual(len([v for v in e["evenements"] if v["type"] == "radio"]), 1)
        self.assertIn("reponse", e["radio"]["echanges"][0])
        self.assertFalse([v for v in j.agir({"type": "temps", "n": 1})["evenements"] if v["type"] == "radio"])
        json.dumps(j.c.exporter())

    def _demander(self, j, qui="port:Mars", sujet="donnees", choix="journal"):
        return j.agir({"type": "radio", "faire": "dire", "qui": qui, "sujet": sujet, "choix": choix})

    def test_rien_ne_change_avant_la_reponse(self):
        j, _ = ouvert()
        savoir = lambda: (j.c.societe["peuples"]["Mars"]["information"], j.c.service)
        avant = savoir()
        self.assertIsNone(self._demander(j)["refus"])
        dans = j.etat()["radio"]["echanges"][0]["dans"]
        self.assertNotIn("reponse", j.c.vie["radio"][0])                       # rien à lire d'avance, même dans la sauvegarde
        self.assertTrue(self._demander(j)["refus"])                            # une seule fois
        j.agir({"type": "temps", "n": dans - 1})
        self.assertEqual(savoir(), avant)
        j.agir({"type": "temps", "n": 1})
        self.assertGreater(savoir()[0], avant[0])
        self.assertGreater(savoir()[1], avant[1])

    def test_un_message_en_route_survit_a_la_sauvegarde(self):
        j, _ = ouvert()
        self._demander(j)
        service = j.c.service
        c = Carriere.importer(json.loads(json.dumps(j.c.exporter())))
        evenements = Q.avancer(c, 120)
        self.assertEqual(sum(e["type"] == "radio" for e in evenements), 1)
        self.assertGreater(c.service, service)

    def test_un_saut_de_plusieurs_jours_remet_aussi_les_reponses(self):
        j, _ = ouvert()
        self._demander(j)
        service = j.c.service
        j.c.passer(1)
        self.assertTrue(j.c.vie["radio"][0]["lue"])
        self.assertGreater(j.c.service, service)

    def test_on_ne_paie_pas_ce_que_l_on_n_a_plus(self):
        j, _ = ouvert()
        loin = next(f"hab:{h['id']}" for h in B.escales(j.c.societe) if h["region"] == "Mars")
        self.assertIsNone(self._demander(j, loin, "accostage", "payer")["refus"])
        j.c.credits = 0
        j.agir({"type": "temps", "n": 120})
        self.assertEqual(j.c.credits, 0)
        self.assertFalse(CO.acces(j.c, loin.split(":")[1]))
        self.assertIn("caisse insuffisante", j.c.vie["radio"][0]["reponse"])

    def test_une_vieille_reponse_deja_appliquee_ne_l_est_pas_deux_fois(self):
        j, _ = ouvert()
        service = j.c.service
        j.c.vie["radio"] = [{"nom": "Mars", "dit": "x", "reponse": "Reçu.", "suites": [], "arrive": 0, "lue": False,
                             "capitaine_id": j.c.capitaine["personne_id"]}]
        e = j.agir({"type": "temps", "n": 1})
        self.assertEqual(sum(v["type"] == "radio" for v in e["evenements"]), 1)
        self.assertEqual(j.c.service, service)

    def test_a_la_ligne_de_commande_aussi(self):
        j, _ = ouvert()
        i = next(i for i, x in enumerate(CO.interlocuteurs(j.c), 1) if x["id"] == "port:Mars")
        service = j.c.service
        self.assertIn("est parti", CO.commande(j.c, "dire", [str(i), "donnees", "1"]))
        self.assertEqual(j.c.service, service)

    def test_on_ne_dit_pas_n_importe_quoi(self):
        j, _ = ouvert()
        for d in ({"qui": "port:Pluton", "sujet": "donnees", "choix": "1"}, {"qui": "port:Mars", "sujet": "rien", "choix": "1"}):
            self.assertTrue(j.agir({"type": "radio", "faire": "dire", **d})["refus"])

    def test_une_occasion_se_voit_et_se_saisit(self):
        j = Jeu()
        o = next(o for k in O.possibles(j.c) if (o := O.proposer(j.c, k)))
        e = j.etat()
        vue = next(x for x in e["occasions"]["ouvertes"] if x["id"] == o["id"])
        choix = next(y for y in vue["choix"] if not y["refus"])
        e = j.agir({"type": "radio", "faire": "saisir", "id": o["id"], "choix": choix["cle"]})
        self.assertIsNone(e["refus"])
        self.assertFalse(e["occasions"]["ouvertes"])
        self.assertTrue(e["occasions"]["reponse"])

    def test_une_faute_secrete_s_avoue(self):
        j = Jeu()
        f = F.commettre(j.c, "vol", 30, "avoir pris une caisse")
        self.assertEqual(j.etat()["occasions"]["secretes"][0]["texte"], "pris une caisse")
        self.assertNotIn("temoins", json.dumps(j.etat()["occasions"]))
        e = j.agir({"type": "radio", "faire": "avouer", "id": f["id"]})
        self.assertFalse(e["occasions"]["secretes"])
        self.assertEqual(len(e["occasions"]["sues"]), 1)

    def test_un_garant_n_a_pas_de_pretexte(self):
        j, e = ouvert()
        self.assertEqual(e["radio"]["pretextes"], {})
        j.c.allegeance["statut"] = "corsaire"
        self.assertEqual(set(j.etat()["radio"]["pretextes"]), set(CO.PRETEXTES))


if __name__ == "__main__":
    unittest.main()
