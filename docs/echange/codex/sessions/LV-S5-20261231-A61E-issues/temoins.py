"""Contrôles structurels des traces de cette référence. Ces nombres sont un dénominateur de recette daté."""

import csv
from collections import Counter

from vaisseau.objectifs import SUITES_ASSAUT

from bilan import base, cas, charger, csvf, depot

issues = {}
messages = {"arraisonner": 4, "assaut": 4, "escorte": 6, "bouclier": 6, "passer": 4, "percer": 3}
modes = ["combat", "manoeuvres", "renforts", "patrouille", "pirates", "blocus", "cargos"]
for mode in modes:
    for f in sorted(depot(mode).glob("*.json")):
        for r, x in cas(f):
            assert not x.get("erreur") and x["reprises"] == 2 and x["fin"]["courriers"] == 1
            q = x["objectif"]
            assert q in messages
            texte = x["suite"]
            if q == "assaut":
                assert texte in SUITES_ASSAUT.values()
            avant, fin = x["avant"], x["fin"]
            cle = (q, texte)
            nb = issues.get(cle, [0])[0] + 1
            if cle in issues and (not issues[cle][-1] or x.get("refus")):
                issues[cle][0] = nb
                continue
            issues[cle] = [
                nb,
                q,
                texte,
                mode,
                f.name,
                r["graine"],
                r["modele"],
                x["ordre"],
                x["effets"].get("manque", ""),
                fin["contact"] - avant["contact"],
                x["arrivee"][0],
                len(x.get("refus", [])),
            ]
observes = Counter(q for q, _ in issues)
print("Libellés distincts par objectif", dict(observes), "sur", messages)
assert observes == messages
csvf(
    "objectifs.csv",
    [issues[k] for k in sorted(issues)],
    [
        "Traces avec relecture",
        "Objectif",
        "Sort observé",
        "Banc témoin",
        "Fichier",
        "Graine",
        "Coque",
        "Ordre",
        "Perte explicite",
        "Δ contact depuis action",
        "Arrivée",
        "Motifs de rejet internes relevés",
    ],
)
for ex in ("cible", "port", "accord", "continu", "continu-arme", *modes):
    liste = [charger(f) for f in depot(ex).glob("*.json")]
    assert all(not r.get("erreur") for r in liste)
    etats = Counter()
    for r in liste:
        for x in r["cas"]:
            assert not x.get("erreur")
            if ex.startswith("continu"):
                assert x.get("relu") or x.get("non_joue") or x.get("suite")
                etats[x.get("non_joue") or ("arrivée" if x.get("relu") else "suite")] += 1
            else:
                verdict = x.get("etat", "arrivée")
                if verdict == "arrivée":
                    assert x["reprises"] == 2
                assert verdict in ("combat", "refus", "arrivée")
                etats[verdict] += 1
    print(ex, len(liste), dict(etats))
with (base / "parcours.csv").open(encoding="utf-8-sig") as f:
    lignes = list(csv.reader(f, delimiter=";"))[1:]
assert all(x[5] == "observé" and int(x[6]) >= 1 for x in lignes)
assert len({(x[0], x[1], x[2]) for x in lignes}) == len(lignes) == 194
assert len({(x[0], x[1]) for x in lignes}) == 48
assert len({x[0] for x in lignes}) == 26
assert sum(bool(x[4]) for x in lignes) == 20
print("Vérification des chemins sans duplication réussie")
