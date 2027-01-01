import unittest
from unittest.mock import patch

from chantier import histoire, horloge, receptions_evenements as receptions, temoignages
from chantier.carriere import Carriere
from societe import habitats, reseau
from vaisseau.jeu import Jeu


class ReceptionsEvenements(unittest.TestCase):
    def setUp(self):
        self.c = Carriere("parole")
        Jeu(carriere=self.c)
        self.s = self.c.societe
        self.m = self.c.monde
        self.s["nouvelles"].clear()
        self.source = sorted(reseau.au(self.s, "Mars"))[0]
        self.habitat = next(identifiant for identifiant, fiche in self.s["habitats"].items()
                            if fiche["region"] == "Mars" and not fiche.get("secret"))

    def controverse(self, numero):
        fait = habitats.fait(self.s, self.m, "catastrophe", "Mars",
                             f"Sinistre du témoin de controverses {numero}.", habitat=self.habitat)
        hors_mars = sorted(set(self.s["orgs"]) - set(reseau.au(self.s, "Mars")))
        exactes = hors_mars[numero * 6:numero * 6 + 3]
        fausses = hors_mars[numero * 6 + 3:numero * 6 + 6]
        nouvelle = reseau._publier(self.s, self.m, fait["texte"], exactes, fait["id"],
                                    "catastrophe", lieu="Mars")
        for source in fausses:
            reseau._recevoir(self.s, self.m, nouvelle, source, 80, reseau.NIEE, exactes[0])
        return nouvelle

    def ecouter(self):
        # Point d'arrivée S0. Le moteur de diffusion choisit réellement la version.
        for nouvelle, _ in reseau._a_bord(self.s, self.m, "Mars"):
            receptions.attester_reception(self.c, nouvelle, "Mars")

    def reprendre(self):
        self.c = Carriere.importer(self.c.exporter())
        self.s = self.c.societe
        self.m = self.c.monde

    def test_trois_controverses_et_une_seule_version_recue(self):
        nouvelles = [self.controverse(i) for i in range(3)]
        avant = self.c.exporter()
        self.assertEqual(receptions.versions_recues(self.c, lieu="Mars"), [])
        self.assertEqual(self.c.exporter(), avant)
        nouvelle = nouvelles[0]
        nouvelle["dementi"] = True  # Non transmis, comme l'état privé de la controverse.
        reseau._recevoir(self.s, self.m, nouvelle, self.source, 80, reseau.NIEE, None)
        date = horloge.instant(self.c)
        self.ecouter()
        texte = reseau.version(self.m, nouvelle, reseau.NIEE)
        self.assertEqual(nouvelle["recues"][reseau.BORD],
                         [self.m["mois"], 76, reseau.NIEE, self.source])
        self.reprendre()
        Jeu(carriere=self.c).avancer_secondes(7)
        self.assertEqual(horloge.instant(self.c), date + 7)
        avant = self.c.exporter()
        piece, = receptions.versions_recues(self.c, lieu="Mars")
        self.assertEqual(piece, {
            "reference": {"nouvelle": nouvelle["id"], "fait": nouvelle["fait"],
                          "lieu": "Mars", "reception": date},
            "contenu": texte, "provenance": {"source": self.source, "canal": "à quai"},
            "date_reception": date, "destinataire": "bord:" + self.c.vie["coque_bord"],
            "contredit": [],
        })
        self.assertEqual(receptions.versions_recues(self.c, fait=nouvelles[1]["fait"]), [])
        self.assertEqual(receptions.versions_recues(self.c, lieu="Terre"), [])
        piece["reference"]["fait"] = -1
        self.assertEqual(self.c.exporter(), avant)

    def test_succession_et_reprise_distinguent_la_coque_et_la_personne(self):
        nouvelle = self.controverse(0)
        reseau._recevoir(self.s, self.m, nouvelle, self.source, 80, reseau.NIEE, None)
        self.ecouter()
        piece, = receptions.versions_recues(self.c)
        destinataire = temoignages.adresse_personnelle(self.c)
        temoignages.recevoir_document_prive(
            self.c, receptions.FOURNISSEUR, piece["reference"], receptions.NATURE,
            "Remise personnelle du témoin.", "témoin", "entretien",
        )
        self.reprendre()
        _, privee = receptions.versions_recues(self.c)
        self.assertEqual(privee["destinataire"], destinataire)
        self.c.succeder("Solène", "relève de recette")
        self.reprendre()
        self.assertNotEqual(temoignages.adresse_personnelle(self.c), destinataire)
        self.assertEqual(receptions.versions_recues(self.c), [piece])
        self.assertEqual(len(temoignages.documents(self.c, receptions.FOURNISSEUR, destinataire)), 1)

    def test_trace_ancienne_et_absence_de_titulaire(self):
        nouvelle = self.controverse(0)
        reseau._recevoir(self.s, self.m, nouvelle, self.source, 80, reseau.NIEE, None)
        reseau._a_bord(self.s, self.m, "Mars")
        # L'ancien format conserve un mois, sans pièce ni date à la seconde.
        self.reprendre()
        self.assertEqual(receptions.versions_recues(self.c), [])

        nouvelle = self.controverse(1)
        reseau._recevoir(self.s, self.m, nouvelle, self.source, 80, reseau.NIEE, None)
        self.ecouter()
        self.assertEqual(len(receptions.versions_recues(self.c)), 1)
        with patch("chantier.receptions_evenements.commandement.titulaire_peut_agir", return_value=False):
            self.assertEqual(receptions.versions_recues(self.c), [])

    def test_une_nouvelle_version_et_un_dementi_ne_reecrivent_pas_le_recu(self):
        nouvelle = self.controverse(0)
        reseau._recevoir(self.s, self.m, nouvelle, self.source, 80, reseau.NIEE, None)
        self.ecouter()
        premiere, = receptions.versions_recues(self.c)
        Jeu(carriere=self.c).avancer_secondes(7)
        reseau._recevoir(self.s, self.m, nouvelle, self.source, 95, reseau.EXACTE, None)
        dementi = histoire.ajouter(self.m, "dementi", "Mars", None, [nouvelle["fait"]],
                                    texte="Le témoin contredit le récit précédent.")
        reseau._publier(self.s, self.m, dementi["texte"], (self.source,), dementi["id"],
                         "dementi", lieu="Mars")
        self.ecouter()
        self.s["nouvelles"].clear()
        self.reprendre()
        ancienne, autre, rectification = receptions.versions_recues(self.c)
        self.assertEqual(ancienne, premiere)
        self.assertNotEqual(autre["reference"], premiere["reference"])
        self.assertEqual(autre["date_reception"], premiere["date_reception"] + 7)
        self.assertEqual(rectification["contredit"], [nouvelle["fait"]])

    def test_le_pas_mensuel_verse_la_reception_dans_le_registre(self):
        nouvelle = self.controverse(0)
        reseau._recevoir(self.s, self.m, nouvelle, self.source, 80, reseau.NIEE, None)
        self.c.jour = histoire.MOIS
        self.c.lieu = "Mars"
        with patch.object(reseau, "avancer", side_effect=lambda s, m, _, lieu: reseau._a_bord(s, m, lieu)):
            self.c._un_jour()
        piece, = receptions.versions_recues(self.c, fait=nouvelle["fait"])
        self.assertEqual(piece["date_reception"], horloge.instant(self.c))
        self.assertEqual(piece["provenance"], {"source": self.source, "canal": "à quai"})
