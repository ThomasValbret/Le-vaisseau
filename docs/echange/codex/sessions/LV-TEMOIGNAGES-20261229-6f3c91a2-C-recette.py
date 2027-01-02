"""Diagnostic S3 à exécuter depuis le cumul C avec PYTHONPATH=$PWD.

Reprend la préparation S0 de trois controverses et les deux cas du
terminal S5. Le second parcours utilise la projection du jeu pour Lin.
Aucune sauvegarde de joueur, aucun changement au moteur.
"""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from chantier import dossiers, horloge, personnes, receptions_evenements, temoignages
from chantier.carriere import Carriere
from societe import habitats as B, reseau as R
from vaisseau import terminal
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


def verifier(avec_reception):
    c = Carriere("parole")
    Jeu(carriere=c)
    faits = ouvrir(c, range(3))
    ids = {fait["id"] for fait in faits}
    nouvelles = [n for n in c.societe["nouvelles"] if n["fait"] in ids]
    voix = set(R.au(c.societe, "Mars"))
    source = min(voix)
    for n in nouvelles:
        for organisation in voix:
            n["recues"].pop(organisation, None)
    date = horloge.instant(c)
    attendu = "Aucune version reçue pour cette consultation."
    if avec_reception:
        cible = nouvelles[0]
        R._recevoir(c.societe, c.monde, cible, source, 80, R.NIEE, None)
        recus = [(n, texte) for n, texte in R._a_bord(c.societe, c.monde, "Mars") if n["fait"] in ids]
        (nouvelle, _), = recus
        assert nouvelle is cible
        receptions_evenements.attester_reception(c, nouvelle, "Mars")
        attendu = f"{date} s · {source} (à quai) · Version rapportée · {R.version(c.monde, nouvelle, R.NIEE)}"
    c = Carriere.importer(json.loads(json.dumps(c.exporter())))
    jeu = Jeu(carriere=c)
    jeu.avancer_secondes(7)
    journal = deepcopy(c.vie.get("journal_recu", []))
    pieces = receptions_evenements.versions_recues(c, lieu="Mars")
    assert len(pieces) == int(avec_reception), pieces
    if avec_reception:
        assert pieces[0]["date_reception"] == date
        assert pieces[0]["provenance"] == {"source": source, "canal": "à quai"}
    for _ in range(2):
        etat = terminal.demander(jeu, "evenements Mars")
        assert etat["refus"] is None, etat["refus"]
        texte = "\n".join(etat["console"])
        assert attendu in texte, texte
        variantes_inconnues = faits[1:] if avec_reception else faits
        assert all(f["texte"].rstrip(".") not in texte for f in variantes_inconnues), texte
        assert "Deux récits circulent" not in texte, texte
        assert c.vie.get("journal_recu", []) == journal
        assert receptions_evenements.versions_recues(c, lieu="Mars") == pieces
        assert horloge.instant(c) == date + 7
    print(json.dumps({"recues": len(pieces), "date_initiale": date, "instant": horloge.instant(c),
                      "consultations": 2, "notices_avant": len(journal),
                      "notices_apres": len(c.vie.get("journal_recu", [])), "affichage": attendu},
                     ensure_ascii=False), flush=True)


ADRESSES = {
    "complete": (),
    "identifiant": ("destinataire",),
    "absente": ("destinataire", "destinataire_id"),
    "nom": ("destinataire_id",),
}


def portraits(etape, repertoire):
    """Séparer préparation, première reprise avec relève et nouvelle reprise."""
    if etape == "preparer":
        c = Carriere(10)
        for sujet in personnes.SUJETS:
            assert personnes.decouvrir(c, "Lin", sujet), sujet
    for variante, retraits in ADRESSES.items():
        fichier = repertoire / (variante + ".json")
        if etape == "preparer":
            partie = deepcopy(c.exporter())
            for d in partie["equipage"]["Lin"]["decouvert"]:
                if d["sujet"] != "constitution":
                    for champ in retraits:
                        del d[champ]
            fichier.write_text(json.dumps(partie), encoding="utf-8")
            continue
        partie = json.loads(fichier.read_text(encoding="utf-8"))
        avant = deepcopy(partie["equipage"]["Lin"]["decouvert"])
        r = Carriere.importer(partie)
        jeu = Jeu(carriere=r)
        journal = deepcopy(r.vie.get("journal_recu", []))
        premier = etape == "relever"
        attendus = list(personnes.SUJETS) if premier and "destinataire_id" not in retraits else ["constitution"]
        for _ in range(2):
            fiche = next(p for p in jeu.etat()["gens"] if p["nom"] == "Lin")
            assert fiche["dossier"] == dossiers.lisible(r, "Lin")
            sujets = [d["sujet"] for d in fiche["dossier"]["decouvert"]]
            assert sujets == attendus, (etape, variante, sujets)
            pieces = temoignages.documents_prives(r, "confidences")
            assert len(pieces) == (len(personnes.SUJETS) - 1 if premier else 0)
            assert r.equipage["Lin"]["decouvert"] == avant
            assert r.vie.get("journal_recu", []) == journal
        print(etape, variante, len(sujets), "rubrique(s),", len(pieces), "pièce(s)", flush=True)
        if premier:
            r.succeder("Tomas", "retraite")
            assert r.equipage["Lin"]["decouvert"] == avant
            fichier.write_text(json.dumps(r.exporter()), encoding="utf-8")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Les contrôles demandent Python sans optimisation.")
    if len(sys.argv) == 1:
        verifier(False)
        verifier(True)
        with TemporaryDirectory() as dossier:
            for phase in ("preparer", "relever", "verifier"):
                subprocess.run([sys.executable, __file__, phase, dossier], check=True)
    else:
        portraits(sys.argv[1], Path(sys.argv[2]))
