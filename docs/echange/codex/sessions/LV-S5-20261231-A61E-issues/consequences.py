"""Contrôles croisés supplémentaires hors combat. Sépare effets du choix et du reste du voyage."""

import re
from collections import Counter

from bilan import cas, champs, csvf, depot, nomchemin
from issues import T


def examiner():
    lignes = []
    stats = Counter()
    for f in sorted(depot("cible").glob("*.json")):
        famille = []
        for r, x in cas(f):
            if x["etat"] != "arrivée":
                continue
            assert x["reprises"] == 2
            d, b = r["debut"], x["fin"]
            actions = x["actions"]
            ef = [o["effets"] for o in actions]
            mesure = champs(d, b, x["arrivees"][0])
            manque = next((v["manque"] for v in ef[::-1] if "manque" in v), 0)
            delai = sum(v.get("jours", 0) for v in ef)
            brut = b["jour"] - d["jour"] - r["duree"]
            assert brut >= delai
            assert (
                0
                <= b["eclats"] - d["eclats"]
                <= int(any(v.get("eclat") or v.get("service", 0) >= T.ECLAT for v in ef))
            )
            if any(v.get("eclat") for v in ef):
                stats["avec action d’éclat"] += 1
                stats["éclat inscrit"] += int(b["eclats"] > d["eclats"])
            montant = 0
            for a in actions:
                v = a["effets"]
                if v.get("butin"):
                    texte = next(s for s in a["retour"] if s.startswith("Butin"))
                    nombres = list(map(int, re.findall(r"\b\d+\b", texte)))
                    assert nombres[0] == v["butin"] == sum(nombres[1:])
                    montant += nombres[-1]
                    stats["partage de butin"] += 1
                if v.get("choc"):
                    assert any(s.startswith("Impact en ") for s in a["retour"])
                    assert a["apres"]["coque"] > a["avant"]["coque"]
                    stats["impact constaté"] += 1
                for faction, n in v.get("rel", {}).items():
                    assert b["relations"][faction] - d["relations"][faction] >= n
                    stats["relation explicite"] += 1
            if delai:
                stats["délai respecté ou dépassé"] += 1
            if manque:
                stats["perte prévue" if manque > 0 else "prime prévue"] += 1
            if any(v.get("epave") or v.get("prise") for v in ef):
                stats["coque obtenue"] += 1
            if b["quetes"]:
                stats["quête inscrite"] += 1
            if b["drapeaux"]:
                stats["drapeau inscrit"] += 1
            famille.append((manque, mesure[1]))
            lignes.append(
                [
                    r["type"],
                    r["titre"],
                    nomchemin(x["choix"]),
                    r["duree"],
                    delai,
                    brut,
                    manque,
                    r["indemnite"],
                    mesure[1],
                    montant,
                    mesure[2] - mesure[1] - montant,
                    mesure[3],
                    mesure[4],
                    mesure[9],
                    mesure[10],
                    mesure[11],
                    mesure[12],
                ]
            )
        for p, a in famille:
            if p == 0:
                continue
            for q, v in famille:
                if q == 0:
                    stats["paires avec perte comparées" if p > 0 else "paires avec prime comparées"] += 1
                    if p > 0:
                        assert a < v, (f, p, a, v)
                    else:
                        assert a > v and abs(a - v * (1 - p)) <= 1, (f, p, a, v)
    assert len(lignes) == 174
    csvf(
        "effets.csv",
        lignes,
        [
            "Type",
            "Titre",
            "Choix",
            "Durée prévue",
            "Jours imposés",
            "Jours en plus observés",
            "Part retranchée (négative pour une prime)",
            "Indemnité de base",
            "Indemnité annoncée",
            "Butin du bord",
            "Autres mouvements nets",
            "Δ service",
            "Δ contact",
            "Δ éclats",
            "Quêtes",
            "Drapeaux",
            "Coques reçues",
        ],
    )
    print(dict(stats))


if __name__ == "__main__":
    examiner()
