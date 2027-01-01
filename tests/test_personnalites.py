"""K — caractères composites, contexte réel, savoir privé et effets en jeu."""
import unittest
from copy import deepcopy
from chantier import personnalites as PN, personnes as PE, passes as PAS, identifiants as IDS
from chantier.carriere import Carriere
from chantier import histoire as H


class Personnalites(unittest.TestCase):
    def test_creation_identite_reprise_et_origine_non_determinante(self):
        c = Carriere("orientations")
        noms = list(c.equipage)
        self.assertTrue(noms)
        profils = [c.equipage[n][PN.CLE] for n in noms]
        self.assertEqual(len({p["personne_id"] for p in profils}), len(noms))
        self.assertTrue(all(-100 <= v <= 100 for p in profils
                            for d in ("dispositions", "valeurs") for v in p[d].values()))
        self.assertEqual(Carriere.importer(c.exporter()).equipage[noms[0]][PN.CLE], profils[0])
        a = c.equipage[noms[0]]
        b = deepcopy(a)
        b.pop("personne_id")
        IDS.assurer_personne(c, b)
        p = PN.initialiser(c, noms[0], b)
        self.assertEqual(p["origine"], profils[0]["origine"])
        self.assertNotEqual(p["personne_id"], profils[0]["personne_id"])
        self.assertNotEqual(p["valeurs"], profils[0]["valeurs"])
        self.assertIs(PN.initialiser(c, noms[0], a), profils[0])

    def test_contexte_public_local_et_date(self):
        c = Carriere("contexte")
        n = next(iter(c.equipage))
        f = c.equipage[n]
        origine = {"region": "Mars"}
        # Utilise une date réelle du calendrier historique, sans événement futur.
        mois = c.monde["mois"]
        naissance = H.annee(mois) - 18
        c.monde["faits"] = [
            {"id": 0, "mois": mois, "type": "embargo", "f": "ONU", "g": "Mars"},
            {"id": 1, "mois": mois, "type": "penurie", "f": "Mars", "secret": True},
            {"id": 2, "mois": mois + 1, "type": "secours", "f": "Mars"},
            {"id": 3, "mois": mois, "type": "penurie", "f": "Lune"},
            {"id": 4, "mois": mois - 19 * 12, "type": "penurie", "f": "Mars"},
        ]
        self.assertEqual([x["id"] for x in PN.contexte(c, origine, naissance)], [0])
        self.assertEqual(PN.contexte(c, {"region": None}, naissance), [])
        self.assertEqual(PN.contexte(c, origine, None), [])

    def test_confidence_sans_oracle_ni_heritage(self):
        c = Carriere("confidences-personnalite")
        sujet, autre = list(c.equipage)[:2]
        avant = deepcopy(c.vie)
        fiche = deepcopy(c.equipage[sujet])
        dossier = c.dossier(sujet)
        self.assertNotIn("valeurs", [x["sujet"] for x in dossier["decouvert"]])
        self.assertIsNone(PE.decouvrir(c, sujet, "valeurs", autre, observation_officier=True))
        self.assertEqual(c.vie, avant)
        self.assertEqual(c.equipage[sujet], fiche)
        texte = PE.decouvrir(c, sujet, "valeurs")
        self.assertTrue(texte)
        self.assertIn(texte, str(c.dossier(sujet)["decouvert"]))
        c.succeder(autre, "retraite")
        self.assertNotIn(texte, str(c.dossier(sujet)["decouvert"]))
        self.assertTrue(PE.decouvrir(c, sujet, "valeurs"))

    def test_convictions_et_caractere_modulent_les_interactions(self):
        c = Carriere("choix")
        a, b = list(c.equipage)[:2]
        fa, fb = c.equipage[a], c.equipage[b]
        fb["idee"] = fa["idee"]
        for k in PN.VALEURS:
            fa[PN.CLE]["valeurs"][k] = 80
            fb[PN.CLE]["valeurs"][k] = 80
        proche = PE.entente(c, a, b)
        for k in PN.VALEURS:
            fb[PN.CLE]["valeurs"][k] = -80
        self.assertGreater(proche, PE.entente(c, a, b))
        fa[PN.CLE]["valeurs"]["solidarite"] = -100
        bas, sources = PAS._tient(c, a)
        fa[PN.CLE]["valeurs"]["solidarite"] = 100
        haut, sources2 = PAS._tient(c, a)
        self.assertGreater(haut["secourir"], bas["secourir"])
        self.assertEqual(sources, sources2)
        fa[PN.CLE]["dispositions"].update(sociabilite=80, discretion=-80)
        ouverte = PN.ouverture(fa)
        fa[PN.CLE]["dispositions"].update(sociabilite=-80, discretion=80)
        self.assertGreater(ouverte, PN.ouverture(fa))


if __name__ == "__main__":
    unittest.main()
