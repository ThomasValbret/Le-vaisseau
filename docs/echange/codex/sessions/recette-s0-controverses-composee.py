"""Contrôler l’échéance métier et la connaissance du capitaine après reprise."""

import json
import unittest

from chantier import cameras as CAM
from chantier import horloge as H
from chantier.carriere import Carriere
from societe import enjeux as J
from societe import evenements as E
from societe import habitats as B
from societe import reseau as R
from vaisseau.jeu import Jeu


def ouvrir(c, indices):
    s, m = c.societe, c.monde
    habitat = next(
        ident
        for ident, fiche in s["habitats"].items()
        if fiche["region"] == "Mars" and not fiche.get("secret")
    )
    sources = sorted(s["orgs"])
    faits = []
    for numero in indices:
        texte = f"Sinistre du témoin de controverses {numero}."
        fait = B.fait(s, m, "catastrophe", "Mars", texte, habitat=habitat)
        debut = numero * 6
        exactes = sources[debut:debut + 3]
        fausses = sources[debut + 3:debut + 6]
        nouvelle = R._publier(
            s, m, texte, exactes, fait["id"], "catastrophe", lieu="Mars"
        )
        for source in fausses:
            R._recevoir(s, m, nouvelle, source, 80, R.NIEE, exactes[0])
        faits.append(fait)
    return faits


def sortie_non_recue(c, faits):
    ids = {fait["id"] for fait in faits}
    assert all(R.vu_du_bord(c.societe, c.monde, fait) is None for fait in faits)
    recues = [
        n for n in c.societe["nouvelles"]
        if n.get("fait") in ids and R.BORD in n["recues"]
    ]
    assert not recues, recues


class RecetteControverses(unittest.TestCase):
    def test_deux_et_trois_controverses_apres_reprise(self):
        for nombre in (2, 3):
            with self.subTest(nombre=nombre):
                self.verifier_scenario(nombre)

    def verifier_scenario(self, nombre):
        c = Carriere("parole")
        Jeu(carriere=c)
        faits = ouvrir(c, range(2))
        cle = f"versions|{faits[0]['id']}"
        mois = c.monde["mois"]
        affaires_initiales = E.actualiser(c.societe, c.monde)
        reference = E.reference(c.societe, affaires_initiales[cle])
        limite = mois + 2
        suivi = {"depuis": mois, "limite": limite, "occurrence": reference}
        c.societe["enjeux"]["attendues"][cle] = suivi
        date = H.instant(c)
        if nombre == 3:
            faits.extend(ouvrir(c, (2,)))
        affaires = E.actualiser(c.societe, c.monde)
        cles = [f"versions|{fait['id']}" for fait in faits]
        self.assertEqual(len({affaires[k]["pour"] for k in cles}), nombre)
        self.assertEqual(E.reference(c.societe, affaires[cle]), reference)

        c = Carriere.importer(json.loads(json.dumps(c.exporter())))
        self.assertEqual((H.instant(c), c.monde["mois"]), (date, mois))
        jeu = Jeu(carriere=c)
        s, m = c.societe, c.monde
        lecture = E.lire_occurrence(s, m, reference)
        self.assertEqual(lecture["evenement"]["occurrence"], reference)
        self.assertEqual((lecture["etat"], lecture["limite"]), ("active", limite))
        selection = {e["id"] for e in E.en_cours(s, m, "Mars")}
        self.assertEqual(cle in selection, nombre == 2)
        sortie_non_recue(c, faits)

        monde_avant = json.dumps(m, sort_keys=True)
        societe_avant = json.dumps(s, sort_keys=True)
        journal_avant = len(CAM.journal_recu(c))
        resultat = jeu.agir({"type": "ligne", "ligne": "evenements Mars"})
        self.assertIsNone(resultat["refus"])
        self.assertEqual((H.instant(c), m["mois"]), (date, mois))
        self.assertEqual(json.dumps(m, sort_keys=True), monde_avant)
        self.assertEqual(json.dumps(s, sort_keys=True), societe_avant)
        self.assertEqual(s["enjeux"]["attendues"][cle], suivi)
        sortie_non_recue(c, faits)
        motif = "Deux récits circulent"
        console = sum(ligne.count(motif) for ligne in resultat["console"])
        journal = sum(
            notice["texte"].count(motif)
            for notice in CAM.journal_recu(c)[journal_avant:]
        )

        # On fixe les mois de la fixture et on joue le calendrier social.
        for date_sociale in range(mois, limite + 1):
            m["mois"] = date_sociale
            J.avancer(s, m)
            self.assertEqual(s["enjeux"]["attendues"][cle], suivi)
        m["mois"] = limite + 1
        J.avancer(s, m)
        self.assertEqual(E.lire_occurrence(s, m, reference)["etat"], "echue")
        self.assertNotIn(cle, s["enjeux"]["attendues"])
        print(
            f"controverses={nombre} reference={reference} "
            f"premiere_selectionnee={cle in selection} monde={date}s "
            f"limite={limite} traite_mois={m['mois']} "
            f"recues=0 console={console} journal={journal}",
            flush=True,
        )
        self.assertEqual((console, journal), (0, 0), "controverses sans réception")


if __name__ == "__main__":
    unittest.main(verbosity=2)
