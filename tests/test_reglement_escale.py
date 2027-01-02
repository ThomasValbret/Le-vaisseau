"""Règlement à l'escale, indépendamment de la vacance du commandement."""
import json
import unittest

from chantier import horloge, personnel, quarts, sante, travaux
from chantier.carriere import Carriere


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def arrivee(type_="convoi", **etat):
    """Dernier jalon préparé, avec les offres réelles des témoins de S5."""
    c = Carriere("6" if type_ == "piraterie" else "1")
    c.rang, c.credits = 3, 50000
    c.promu = c.rang
    offre = travaux._offre(c, type_, "atlantique", ports=["Lune"])
    c.mission = {"contenu": offre, "duree": 1, "jours": 1, "etape": len(offre["etapes"]), **etat}
    quarts.activer(c)
    c.vie["quarts"]["voyage"] = {"but": "arrivee", "fini": True, "jours": 1}
    return c


def disparaitre(c):
    for nom in list(c.equipage):
        c.mourir(nom)
    c.mourir()
    quarts.accorder_effectif(c)


class ReglementEscale(unittest.TestCase):
    def test_le_merite_ne_change_pas_de_titulaire_avec_le_commandement(self):
        c = arrivee(eclat=True)
        ancien, releve = c.capitaine["personne_id"], c.equipage["Maud"]["personne_id"]
        c.succeder("Maud", "relève")
        quarts.accorder_effectif(c)
        for nouvel_acte in (False, True):
            with self.subTest(nouvel_acte=nouvel_acte):
                partie = reprendre(c)
                self.assertEqual(partie.capitaine["personne_id"], releve)
                self.assertEqual(partie.anciens[-1]["personne_id"], ancien)
                self.assertEqual(partie.anciens[-1]["eclat_en_cours"]["vers"], "Lune")
                self.assertFalse(partie.mission.get("eclat"))
                if nouvel_acte:
                    partie.mission["eclat"] = True
                partie._parvenir()
                apres = reprendre(partie)
                self.assertEqual(apres.capitaine["service"]["missions"], 1)
                self.assertEqual(apres.capitaine["service"]["eclats"], int(nouvel_acte))
                self.assertEqual(apres.equipage["Awa"]["service"]["eclats"], 1)
                self.assertEqual(apres.anciens, c.anciens)
                self.assertGreater(apres.credits, c.credits)
                if not nouvel_acte:
                    self.assertEqual(apres.eclats, 0)

    def test_derniere_fiche_archivee_et_reglement_unique_apres_reprise(self):
        for type_, effets in (("convoi", {"eclat": True}), ("convoi", {"manque": .4}),
                              ("piraterie", {"assaut": "abandonnee", "civils": 0, "eclat": True})):
            with self.subTest(contrat=type_, effets=effets):
                c = arrivee(type_, **effets)
                if type_ == "piraterie":
                    c.mourir()  # le dernier titulaire n'est pas celui du départ
                c.capitaine["service"].update(missions=2, eclats=1)
                c.service, c.eclats = 11, 1
                disparaitre(c)
                avant = reprendre(c)
                self.assertEqual(avant.capitaine["personne_id"], avant.anciens[-1]["personne_id"])
                self.assertFalse(avant.vie["quarts"]["gens"])
                for partie in (c, reprendre(avant)):
                    partie._parvenir()
                    self.assertEqual(partie.lieu, "Lune")
                    self.assertIsNone(partie.mission)
                    self.assertEqual(horloge.instant(partie), horloge.instant(avant))
                    self.assertEqual(partie.capitaine["service"], avant.capitaine["service"])
                    self.assertEqual((partie.service, partie.eclats, partie.echelon), (11, 1, avant.echelon))
                    self.assertEqual(partie.anciens, avant.anciens)
                    self.assertEqual(partie.courriers, avant.courriers + 1)
                    self.assertGreater(partie.credits, avant.credits)
                    recu, = [texte for _, texte in partie.journal if texte.startswith("Arrivée :")]
                    self.assertNotIn("Mission accomplie", recu)
                    self.assertIn(str(partie.credits - avant.credits), recu)
                    apres = reprendre(partie)
                    self.assertIsNone(apres.mission)
                    self.assertEqual((apres.courriers, apres.credits, apres.journal),
                                     (partie.courriers, partie.credits, partie.journal))
                    self.assertEqual(apres.capitaine["service"], avant.capitaine["service"])
                    self.assertEqual((partie.credits, partie.journal), (c.credits, c.journal))

    def test_ancienne_carriere_sans_corps_ni_releve(self):
        c = Carriere("1")
        c.mission = {"contenu": travaux._offre(c, "convoi", "atlantique", ports=["Lune"]),
                     "jours": 1, "duree": 1, "eclat": True}
        for nom in list(c.equipage):
            c.mourir(nom)
        c.mourir()
        self.assertIsNone(sante.corps(c, c.capitaine["nom"]))
        c = reprendre(c)
        c._terminer()
        self.assertEqual((c.echelon, c.service, c.capitaine["service"]["missions"]), (0, 0, 0))
        self.assertIsNone(c.mission)

    def test_le_role_compte_avant_le_depart_en_etudes_et_sans_un_absent(self):
        c = arrivee(eclat=True)
        sante.corps(c, "Awa")["hors_bord"] = True
        avant = c.equipage["Awa"]["competence"]
        personnel.vie(c.equipage["Maud"])["depart"] = "brevet"
        c.equipage["Maud"]["epargne"] = 100
        c._parvenir()
        self.assertEqual(c.equipage["Awa"]["competence"], avant)
        self.assertEqual(c.equipage["Awa"]["service"]["missions"], 0)
        self.assertEqual(c.capitaine["service"]["missions"], 1)
        self.assertEqual(c.perso["absents"]["Maud"]["fiche"]["service"]["eclats"], 1)

    def test_deces_pas_encore_archive_sans_erreur_sur_le_reste_du_role(self):
        c = arrivee(eclat=True)
        sante.declarer_deces(c, c.capitaine["nom"], "accident")
        self.assertFalse(c.anciens)
        c._parvenir()
        self.assertEqual(c.capitaine["service"]["missions"], 0)
        self.assertEqual(c.equipage["Maud"]["service"]["missions"], 1)
        self.assertEqual(c.eclats, 0)
