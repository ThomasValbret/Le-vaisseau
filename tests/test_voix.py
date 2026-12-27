import json
import unittest
import unittest.mock

from chantier import armurerie as AR
from chantier import conversions as CV
from chantier import convoitises as CO
from chantier import evenements as EV
from chantier import passes as PAS
from chantier import renseignement as RE
from chantier import travaux as T
from chantier import voix as VO
from chantier.carriere import Carriere
from tests.test_evenements import evenement

CAUSES = {k for x in PAS.HISTOIRES.values() for k in x["tient"]}


def scenes():
    """Toutes les scènes des missions tirées du monde : (texte, choix)."""
    for _, _, _, cadres in EV.GESTES.values():
        yield from cadres.values()
    for suites in EV.SUITES.values():
        yield from suites
    for cle, t in T.TYPES.items():
        for x in (t, *(CV.version(cle, t, cadre) for cadre in ("vaisseau", "habitat"))):
            yield x["texte"], x["choix"]
            yield from x.get("suites", ())
    for voie in ("autorisation", "partage", "parrain", "dette", "vol"):
        yield from AR._scenes(voie, 1000)
    yield RE.PATROUILLE
    yield from (CO.CLE, CO.DEHORS)  # les autres se jouent porte fermée : personne n'y plaide
    for suites in RE.SCENES.values():
        yield from suites


class Voix(unittest.TestCase):
    def test_chaque_choix_a_ses_mots(self):
        manquent = {x["texte"] for texte, choix in scenes() for x in choix if not VO.lire(texte, x["texte"])}
        self.assertEqual(manquent, set())

    def test_les_causes_existent_et_les_phrases_sont_courtes(self):
        for cle, (_, phrase) in {**VO.VOIX, **VO.DEBUTS}.items():
            causes = VO.lire(*cle.split("|"))[0] if "|" in cle else VO.lire("", cle)[0]
            self.assertLessEqual(set(causes), CAUSES, cle)
            self.assertLess(len(phrase), 140, cle)
            self.assertTrue(not phrase or phrase[-1] in ".?!", cle)

    def test_aucune_phrase_ne_sert_plus(self):
        vus = {(texte, x["texte"]) for texte, choix in scenes() for x in choix}
        for cle in VO.VOIX:
            debut, _, texte = cle.rpartition("|")
            self.assertTrue(any(s.startswith(debut) and t == texte for s, t in vus), cle)

    def test_chaque_scene_peut_diviser_le_bord(self):
        c = Carriere(3)
        nom = next(iter(c.equipage))
        for f in c.equipage.values():
            f["traits"] = []
        for texte, choix in scenes():
            etape = T._etape(texte, choix, 0)
            demandes = set()
            for k in PAS.HISTOIRES:
                with unittest.mock.patch.object(PAS, "histoires", lambda _, n, k=k: [k] if n == nom else []):
                    i, ecarts, source = PAS.avis(c, nom, etape["choix"])
                if source and ecarts[i] >= PAS.TOUCHE and PAS._demande(etape["choix"][i]):
                    demandes.add(i)
            self.assertGreaterEqual(len(demandes), 2, texte)

    def test_un_meme_mot_change_de_sens_avec_la_scene(self):
        a = VO.lire("Tout est en règle à bord. Mais", "Signer")
        b = VO.lire("Les machines du site proposent de finir", "Signer")
        self.assertNotEqual(a, b)
        self.assertIsNone(VO.lire("Ailleurs", "Signer"))

    def test_deux_personnes_ne_repetent_pas_la_meme_phrase(self):
        c = Carriere(2)
        e = evenement(c, lieu="Lune")
        c.choisie = json.loads(json.dumps(EV._mission(c, e, "pour", e["pour"], "evacuer")))
        c.partir()
        for f in c.equipage.values():
            f.update(traits=[], confiance=600)
        a, b, d = list(c.equipage)[:3]
        gens = {a: ["mariage"], b: ["parent_malade"], d: ["mere_perdue"]}
        with unittest.mock.patch.object(PAS, "histoires", lambda _, nom: gens.get(nom, [])):
            c.mission.pop("audiences", None)
            dits = [x["dit"] for x in PAS.plaideurs(c)]
        self.assertEqual(len(dits), 3)
        self.assertEqual(sum("la même chose que" in x for x in dits), 1)

    def test_les_mots_restent_dans_une_partie_enregistree(self):
        texte, choix = EV.GESTES["evacuer"][3]["habitat"]
        e = json.loads(json.dumps(T._etape(texte, choix, 1)))
        self.assertIn("maison", PAS._demande(e["choix"][0]))
        self.assertEqual(PAS._demande(T._etape("x", EV.GESTES["saboter"][3]["habitat"][1], 0)["choix"][1]), "")


if __name__ == "__main__":
    unittest.main()
