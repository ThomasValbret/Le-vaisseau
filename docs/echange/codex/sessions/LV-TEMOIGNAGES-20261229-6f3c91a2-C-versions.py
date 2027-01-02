"""Recette après gel, avec les deltas de lecture S3 et S5, depuis le jeu composé."""
from copy import deepcopy
import json

from chantier import horloge, receptions_evenements as REC, temoignages as TEM
from chantier.carriere import Carriere
from societe import origines, reseau
from vaisseau import terminal
from vaisseau.jeu import Jeu


def reprise(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def verifier(jeu, cours, date, public, prive):
    c = jeu.c
    avant = deepcopy(c.exporter())
    notices = deepcopy(c.vie.get("journal_recu", []))
    for commande in ("monde", "nouvelles", f"pourquoi {cours['fait']}"):
        for _ in range(2):
            etat = terminal.demander(jeu, commande)
            assert etat["refus"] is None, (commande, etat["refus"])
            texte = jeu.console[-1]
            assert (cours["texte"] in texte) == public, commande
            assert ("Parole réservée au premier titulaire." in texte) == prive, commande
            assert "Récit ultérieur en circulation." not in texte
            if public:
                assert f"{date} s" in texte, (commande, date)
            assert c.vie.get("journal_recu", []) == notices
            assert c.exporter() == avant, commande
    print(horloge.instant(c), "public", public, "privé", prive, "notices stables", len(notices))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Les contrôles demandent Python sans optimisation.")
    carriere = Carriere("parole")
    Jeu(carriere=carriere)
    s, m = carriere.societe, carriere.monde
    _, cours = origines.contextes(s, m, debut=136, fin=137, habitat="h248")
    date = horloge.instant(carriere)
    verifier(Jeu(carriere=reprise(carriere)), cours, date, False, False)
    for n, _ in reseau._a_bord(s, m, "Mars"):
        REC.attester_reception(carriere, n, "Mars")
        if n["fait"] == cours["fait"]:
            n["texte"] = "Récit ultérieur en circulation."
    piece, = REC.versions_recues(carriere, fait=cours["fait"])
    TEM.recevoir_document_prive(carriere, REC.FOURNISSEUR, piece["reference"], REC.NATURE,
                                "Parole réservée au premier titulaire.", "Lin", "entretien")
    jeu = Jeu(carriere=reprise(carriere))
    jeu.avancer_secondes(7)
    assert horloge.instant(jeu.c) == date + 7
    verifier(jeu, cours, date, True, True)
    jeu.c.succeder("Tomas", "retraite")
    verifier(Jeu(carriere=reprise(jeu.c)), cours, date, True, False)
