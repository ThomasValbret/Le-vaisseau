"""L'échéance, le trajet du pli et le souvenir personnel sont trois choses distinctes."""
from copy import deepcopy
import json
import unittest

from chantier import biographies, horloge, identifiants, passes, personnalites, psyche, temoignages
from chantier.carriere import Carriere


def reprise(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def courrier(c, nom):
    return [s for _, s in personnalites.souvenirs(c.equipage[nom])
            if s["source"].get("canal") == "courrier familial"]


def preparer(c, cle="naissance", nom="Maud", promesse=False):
    # Échéance rapprochée pour éprouver la chaîne ordinaire de remise.
    gens = passes._gens(c, nom)
    gens.update(histoires=[cle], dates={cle: c.jour})
    if promesse:
        passes._etat(c)["promesses"].append({
            "cle": cle, "nom": nom, "date": c.jour,
            "auteur": identifiants.personne(c, nom), "destinataire": identifiants.personne(c)})
    passes._echeances(c, nom, gens)
    return deepcopy(gens["courrier"][0])


class CourrierPersonnel(unittest.TestCase):
    def test_meme_lettre_deux_lectures_et_deux_influences(self):
        c = Carriere("date")
        pli = preparer(c)
        psyche.regler_courrier(c, "jour")
        lectures = []
        for axe, cause in (("solidarite", "secourir"), ("interet_materiel", "gain")):
            r = reprise(c)
            f = r.equipage["Maud"]
            f["personnalite"]["valeurs"][axe] = 85
            avant = personnalites.poids_decision(f)
            self.assertEqual(passes.remettre_courrier(r, "Maud"), 0)
            self.assertFalse(courrier(r, "Maud"))
            r.jour += 1
            self.assertEqual(passes.remettre_courrier(r, "Maud"), 1)
            recu, = courrier(r, "Maud")
            self.assertIn(pli["texte"], recu["texte"])
            self.assertEqual(recu["source"]["reference"], pli["reference"])
            self.assertEqual(recu["genre"], "rapporte")
            self.assertEqual(set(recu["effets"]), {axe})
            self.assertGreater(personnalites.poids_decision(f)[cause], avant[cause])
            lectures.append(recu["lecture"])
        self.assertNotEqual(*lectures)

    def test_promesse_constatee_seulement_pour_le_meme_evenement(self):
        for promis, vol in ((False, False), (True, True), (True, False)):
            with self.subTest(promis=promis, vol=vol):
                c = Carriere("date")
                if vol:
                    c.vie["solaire"].update(integre=True, vol_solaire=True)
                preparer(c, promesse=promis)
                self.assertFalse(courrier(c, "Maud"))
                c = reprise(c)
                psyche.regler_courrier(c, "jour")
                c.jour += 1
                self.assertEqual(passes.remettre_courrier(c, "Maud"), 1)
                lettre, = courrier(c, "Maud")
                self.assertEqual("souvenir_promesse" in lettre["source"], promis)
                if promis:
                    i = lettre["source"]["souvenir_promesse"]
                    promesse = dict(personnalites.souvenirs(c.equipage["Maud"]))[i]
                    self.assertEqual(promesse["genre"], "vecu")
                    self.assertEqual(promesse["source"]["port"] is None, vol)
                    self.assertIn("en vol" if vol else "à quai", lettre["lecture"])
                preparer(c, "parent_malade")
                c.jour += 1
                self.assertEqual(passes.remettre_courrier(c, "Maud"), 1)
                deuil = courrier(c, "Maud")[-1]
                self.assertNotIn("souvenir_promesse", deuil["source"])
                self.assertNotEqual(lettre["lecture"], deuil["lecture"])

    def test_copie_sans_remise_mauvaise_adresse_et_rappel(self):
        c = Carriere("date")
        pli = preparer(c)
        psyche.regler_courrier(c, "jour")
        c.jour += 1
        biographies.nouvelle(c, "Maud", pli)
        self.assertFalse(courrier(c, "Maud"))
        self.assertEqual(passes.remettre_courrier(c, "Maud"), 1)
        reference = deepcopy(c.equipage["Maud"]["personnalite"])
        biographies.nouvelle(c, "Lin", pli)
        biographies.nouvelle(c, "Maud", pli)
        self.assertFalse(courrier(c, "Lin"))
        self.assertEqual(c.equipage["Maud"]["personnalite"], reference)

    def test_lettre_privee_et_interpretation_apres_deux_releves(self):
        c = Carriere("date")
        pli = preparer(c, "parent_malade")
        psyche.regler_courrier(c, "jour")
        c.jour += 1
        self.assertEqual(passes.remettre_courrier(c, "Maud"), 1)
        s, = courrier(c, "Maud")
        self.assertEqual(s["date"], horloge.instant(c))
        self.assertEqual(s["source"]["emission"], pli["emission"])
        self.assertNotIn(s["lecture"], str(c.dossier("Maud")))
        self.assertFalse(temoignages.documents_prives(c, "courrier"))
        c.succeder("Maud", "relève")
        c = reprise(c)
        doc, = temoignages.documents_prives(c, "courrier")
        self.assertEqual(doc["donnees"], pli)
        self.assertNotIn(s["lecture"], str(doc))
        self.assertIn(s, dict(personnalites.souvenirs(c.capitaine)).values())
        self.assertEqual(passes.remettre_courrier(c, "Maud"), 0)
        c.succeder("Tomas", "relève")
        c = reprise(c)
        self.assertFalse(temoignages.documents_prives(c, "courrier"))
        self.assertNotIn(s, dict(personnalites.souvenirs(c.capitaine)).values())
        self.assertNotIn(pli["texte"], str(c.journal))

    def test_echeances_generees_sans_intervention_sur_la_famille(self):
        c = Carriere("date")
        psyche.regler_courrier(c, "jour")
        attendus = {"Tomas": "parent_malade", "Pavel": "naissance"}
        dates = {n: passes._gens(c, n)["dates"][cle] for n, cle in attendus.items()}
        c.passer(max(dates.values()) - c.jour + 1)
        r = reprise(c)
        for nom, cle in attendus.items():
            lettre, = courrier(r, nom)
            ident = identifiants.personne(r, nom)
            self.assertEqual(lettre["source"]["reference"], f"passes:{cle}:{ident}:{dates[nom]}")
            self.assertEqual(lettre["date"], lettre["source"]["emission"] + horloge.JOUR)
            self.assertNotIn(lettre["lecture"], str(r.dossier(nom)))
            self.assertNotIn(lettre["texte"], str(r.journal))
            self.assertEqual(courrier(c, nom), [lettre])
        self.assertFalse(temoignages.documents_prives(r, "courrier"))
