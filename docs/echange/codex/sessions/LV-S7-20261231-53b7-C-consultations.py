"""Contre-épreuve S7 des consultations. Utiliser uniquement sur un bord neuf.
Les indicateurs imprimés sont des diagnostics et non des résultats attendus.
"""
from copy import deepcopy
from chantier import horloge, interface, temoignages, receptions_evenements
from chantier.carriere import Carriere
from societe import ecrans
from vaisseau.jeu import Jeu


def pieces(c):
    return deepcopy((horloge.instant(c), temoignages.notices_recues(c),
                     temoignages.vue_connaissances(c), receptions_evenements.versions_recues(c)))


def comparer(c, commande, source, champ, valeur):
    avant = pieces(c)
    rendu = interface.executer(c, commande)[1]
    initial = source[champ]
    try:
        # Seule la réalité sous-jacente varie, sans émission ni avance.
        source[champ] = valeur
        variante = interface.executer(c, commande)[1]
        assert avant == pieces(c)
    finally:
        source[champ] = initial
    print(commande, champ, "rendu modifié", rendu != variante,
          "pièces et date identiques", avant == pieces(c))
    if rendu != variante:
        print(next((s for s in variante.splitlines() if s not in rendu.splitlines()), "ordre différent"))


def verifier():
    jeu = Jeu(graine="parole")
    c = jeu.c
    print("Date", horloge.instant(c))
    etat = c.exporter()
    faction = next(iter(c.monde["factions"].values()))
    comparer(c, "monde", faction, "reserve", faction["reserve"] + 1)
    comparer(c, "monde", faction, "credit", faction["credit"] + 1)
    comparer(c, "monde", faction, "soutien", faction["soutien"] + 1)
    o = max(ecrans.au(c.societe, c.lieu), key=lambda k: c.societe["orgs"][k]["influence"])
    org = c.societe["orgs"][o]
    valeur = org["influence"] + (2 if org["influence"] <= 98 else -2)
    comparer(c, "organisations", org, "influence", valeur)
    comparer(c, "evenements", org, "influence", valeur)
    assert c.exporter() == etat
    for commande in ("evenements", "organisations", "monde"):
        copie = Jeu(carriere=Carriere.importer(deepcopy(etat)))
        avant = pieces(copie.c)
        copie._ligne({"ligne": commande})
        apres = pieces(copie.c)
        assert avant[0] == apres[0]
        print(commande, "notices visibles", len(avant[1]), "→", len(apres[1]),
              "autres pièces identiques", avant[2:] == apres[2:])


if __name__ == "__main__":
    verifier()
