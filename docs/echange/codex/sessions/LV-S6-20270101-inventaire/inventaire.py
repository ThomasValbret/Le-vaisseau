"""Relevé documentaire ponctuel, hors du jeu. Depuis la racine, avec PYTHONPATH=."""
import csv
import re
import subprocess
from collections import Counter
from pathlib import Path

from objets.catalogue import OBJETS, TYPES
from objets.physique import DEDUITS, FICHES, physique
from technologies.catalogue import TECHNOS

ANCETRE = "d048d8e5d229e76ac377e256bdafef28d8880aca"
VIBE = "32de8335056123f443c8ed1ff4dffc4af5f81897"
MAIN = "a2a7e6b7686266998d1793ff0201e56b7ea9cca1"
LOT = "e0cf2f5f27fa0d64b322e482ee4455e30df53602"
ICI = Path(__file__).parent


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8")


def lignes(ref, domaine):
    # Comparaison de texte seulement. Aucun ancien code ou import de la #100.
    valeurs = {}
    for nom in git("ls-tree", "-r", "--name-only", ref, domaine + "/donnees").splitlines():
        if not re.search(r"/[0-9]+_.*\.txt$", nom):
            continue
        for n, ligne in enumerate(git("show", ref + ":" + nom).splitlines(), 1):
            if not ligne.strip() or ligne.lstrip().startswith("#"):
                continue
            colonnes = tuple(x.strip() for x in ligne.split("|"))
            ident = colonnes[int(domaine == "objets")]
            if ident in valeurs:
                raise ValueError(f"{nom} ligne {n}, identifiant répété {ident}")
            valeurs[ident] = (f"{nom}#{n}", colonnes)
    return valeurs


def ecrire(nom, lignes):
    with (ICI / nom).open("w", encoding="utf-8", newline="") as fichier:
        csv.writer(fichier, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_ALL).writerows(lignes)


def relever():
    if git("diff", "--name-only", LOT, "--", "objets", "technologies"):
        raise ValueError("Charger le catalogue sur la révision du relevé.")
    comparaison = [["domaine", "famille", "identifiant", "nom historique", "source #100",
                    "source main", "état sur le lot", "conditions #100", "champs #100", "champs actuels"]]
    for domaine in ("objets", "technologies"):
        origine, ancien, actuel, lot = (lignes(ref, domaine) for ref in (ANCETRE, VIBE, MAIN, LOT))
        actifs = set(OBJETS) if domaine == "objets" else {k for k, t in TECHNOS.items() if not t.generique}
        assert set(lot) == actifs and set(actuel) <= actifs
        for ident in sorted(ancien.keys() - origine.keys()):
            source, champs = ancien[ident]
            objet = domaine == "objets"
            famille = champs[0] if objet else Path(source).stem.split("_", 1)[1]
            statut = "absent par identifiant" if ident not in lot else (
                "même ligne" if lot[ident][1] == champs else "identifiant commun, ligne différente")
            comparaison.append([domaine, famille, ident, champs[1 + objet], source, actuel.get(ident, ("",))[0],
                                statut, champs[3], " | ".join(champs[4:]), " | ".join(lot.get(ident, ("", ()))[1][4:])])
        print(domaine, *(len(x) for x in (origine, ancien, actuel, lot)))
    print(Counter((a[0], a[6]) for a in comparaison[1:]))
    ecrire("apports-100.tsv", comparaison)
    familles = [["famille", "entrées", "physique explicite", "physique déduite", "sans fiche de rangement", "identifiants"]]
    for genre in TYPES:
        ids = sorted(k for k, o in OBJETS.items() if o.type == genre)
        n = sum(physique(k) is not None for k in ids)
        familles.append([genre, len(ids), n if genre not in DEDUITS else 0, n if genre in DEDUITS else 0,
                         len(ids) - n, " ".join(ids)])
    ecrire("familles.tsv", familles)
    domaines = [["domaine", "spécifiques", "génériques", "identifiants spécifiques", "identifiants génériques"]]
    for domaine in sorted({t.domaine for t in TECHNOS.values()}):
        propres, generiques = (sorted(k for k, t in TECHNOS.items() if t.domaine == domaine and t.generique == g)
                               for g in (False, True))
        domaines.append([domaine, len(propres), len(generiques), " ".join(propres), " ".join(generiques)])
    ecrire("domaines.tsv", domaines)
    print(len(OBJETS), len(TECHNOS), len(FICHES))


if __name__ == "__main__":
    relever()
