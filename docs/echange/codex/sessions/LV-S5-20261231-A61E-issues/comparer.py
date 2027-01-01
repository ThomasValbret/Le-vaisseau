"""Comparer les branches communes sur deux extractions, indépendamment du temps de calcul."""

import json
import sys
from pathlib import Path


def comparer(a, b):
    for mode in ("cible", "combat", "accord"):
        dossier = "resultats-" + mode
        noms = {f.name for f in (a / dossier).glob("*.json")}
        assert noms and noms == {f.name for f in (b / dossier).glob("*.json")}, mode
        for nom in sorted(noms):
            x, y = [json.loads((d / dossier / nom).read_text(encoding="utf-8")) for d in (a, b)]
            for r in (x, y):
                r.pop("secondes", None)
            assert x == y, (dossier, nom)
        print(dossier, len(noms), "traces concordantes hors chronométrage")
    for nom in ("causalite.json", "effets.csv"):
        assert (a / nom).read_bytes() == (b / nom).read_bytes(), nom
        print(nom, "identique")


if __name__ == "__main__":
    comparer(Path(sys.argv[1]), Path(sys.argv[2]))
