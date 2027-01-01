"""Rejeu S7 de la passerelle composée avec #138 et les deux correctifs d'accueil."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import evenements, passes, temoignages
from vaisseau.jeu import Jeu


def histoires(c):
    return {f["personne_id"]: passes.histoires(c, nom) for nom, f in c.equipage.items()}


def rejouer(dossier):
    jeu = Jeu(accueil=True)

    def agir(type_, **options):
        vue = jeu.agir({"type": type_, **options})
        assert vue["refus"] is None, vue["refus"]
        return vue

    premier, autre = str(dossier / "campagne.json"), str(dossier / "neuve.json")
    debut = agir("partie", faire="nouvelle", graine="parole", fichier=premier)
    initiale = jeu.c
    assert (debut["jour"], debut["lieu"]) == (1, "Terre")
    assert debut["port"]["attend"]["titre"] == "Première parole"
    assert debut["port"]["attend"]["vers"] == "Lune"
    passes_initiaux = histoires(initiale)
    assert len(passes_initiaux) == len(initiale.equipage) and all(passes_initiaux.values())
    assert not any(passes.connues(initiale, n) for n in initiale.equipage)

    offres = initiale.offres()
    references = set()
    for annonce, offre in zip(debut["port"]["missions"], offres, strict=True):
        assert annonce["titre"] == offre["titre"]
        if offre.get("evenement"):
            lecture = evenements.lire_occurrence(initiale, offre)
            assert lecture["etat"] == "active"
            assert lecture["evenement"]["occurrence"] == offre["occurrence"]
            references.add((offre["evenement"], offre["occurrence"]["numero"]))
    numero, offre = next((a["n"], o) for a, o in zip(debut["port"]["missions"], offres)
                         if o.get("evenement") == "pirates|o51" and not a["manque"])
    accepte = agir("ligne", ligne=f"accepter {numero}")
    assert accepte["port"]["attend"]["choisie"] and jeu.c is initiale
    contrat = deepcopy(jeu.c.choisie)
    assert contrat["occurrence"] == offre["occurrence"]
    affaire = evenements.lire_occurrence(jeu.c, contrat)
    assert affaire["limite"] is not None
    assert affaire["evenement"][contrat["camp"]] == contrat["client"]
    # Appel métier de l'entretien, distinct des commandes envoyées par la page.
    assert passes.se_raconter(jeu.c, "Idriss")
    confidence = deepcopy(temoignages.documents_prives(jeu.c, "confidences"))
    assert confidence and confidence[0]["donnees"]["source"] == "Idriss"
    assert confidence[0]["date"] == debut["instant"]
    suite = agir("temps", n=1440)
    assert suite["jour"] == 2 and jeu.c is initiale
    assert histoires(jeu.c) == passes_initiaux
    assert evenements.lire_occurrence(jeu.c, contrat) == affaire
    demandes = passes.demandes(jeu.c)
    assert demandes
    agir("sauver")
    octets = Path(premier).read_bytes()
    agir("partie", faire="accueil")
    for faire in ("nouvelle", "scenario"):
        e = jeu.agir({"type": "partie", "faire": faire, "fichier": premier, "graine": "verification-s7"})
        assert e["accueil"] and e["refus"] and jeu.c is initiale
        assert Path(premier).read_bytes() == octets

    # La même graine reproduit le départ sans récupérer une confidence ou un contrat.
    neuve = agir("partie", faire="nouvelle", graine="parole", fichier=autre)
    assert jeu.c is not initiale and neuve["instant"] == debut["instant"]
    assert jeu.c.choisie is None and jeu.c.mission is None
    assert histoires(jeu.c) == passes_initiaux
    assert not temoignages.documents_prives(jeu.c, "confidences")
    assert not passes.demandes(jeu.c)
    agir("sauver")
    assert Path(premier).read_bytes() == octets
    agir("partie", faire="accueil")
    reprise = agir("partie", faire="reprendre", fichier=premier)
    assert reprise["instant"] == suite["instant"]
    assert jeu.c.choisie == contrat
    assert evenements.lire_occurrence(jeu.c, jeu.c.choisie) == affaire
    assert histoires(jeu.c) == passes_initiaux
    assert passes.demandes(jeu.c) == demandes
    assert temoignages.documents_prives(jeu.c, "confidences") == confidence
    assert Path(premier).read_bytes() == octets
    print(len(references), "occurrences offertes,", len(passes_initiaux), "membres,",
          sum(map(len, passes_initiaux.values())), "fragments,", contrat["occurrence"],
          "échéance", affaire["limite"], "reprise à", reprise["instant"], "s")


if __name__ == "__main__":
    with TemporaryDirectory() as dossier:
        rejouer(Path(dossier))
