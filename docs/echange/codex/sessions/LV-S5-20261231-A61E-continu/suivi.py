"""États d'essais distincts. Un même chemin n'est compté qu'une fois, même avec plusieurs vaisseaux."""

from pathlib import Path
import json, csv, collections
from functools import lru_cache


@lru_cache(None)
def lire(f):
    if f.exists():
        return json.loads(f.read_text())
    return {}


def source():
    with open("couverture.csv", encoding="utf-8-sig", newline="") as f:
        titres = {}
        for row in list(csv.reader(f, delimiter=";"))[1:]:
            k, titre, chemin = row[:3]
            titres.setdefault(k, {}).setdefault(titre, len(titres[k]))
            if not any("Arrivée" in x for x in row[-2:]):
                yield k + "-" + str(titres[k][titre]), titre, chemin, row[3]


def retrouver(k, titre, p, libelles):
    r = []
    for base in (Path("."), Path("options")):
        d = base / "departs" / (k + ".json")
        dep = lire(d)
        if not dep.get("pret"):
            continue
        assert dep["titre"] == titre, (k, titre, dep["titre"])
        noms = []
        for i, nom in enumerate(libelles.split(" → "), 1):
            pref = ".".join(p.split(".")[:i])
            f = base / "etapes" / (k + "_" + pref + ".json")
            x = lire(f)
            if not x:
                break
            noms.append(f)
            if "libelle" in x:
                assert x["libelle"] == nom, (k, titre, p, x["libelle"], nom)
            if pref != p:
                if x["etat"] != "suite":
                    r.append(("préfixe " + x["etat"], dep, x, noms))
                    break
            else:
                r.append((x["etat"], dep, x, noms[:]))
                for dossier in ["arrivees", "vols"]:
                    f2 = base / dossier / f.name
                    if not f2.exists():
                        continue
                    y = lire(f2)
                    assert y.get("libelle") == nom
                    if y["etat"] != "calcul":
                        r.append((y["etat"], dep, y, noms + [f2]))
    if k in ("noms_de_pallas-0", "essai_moteur-0"):
        f = Path("mesures") / (k[:-2] + ".json")
        d = lire(f)
        for a in d.get("essais", []):
            if a["i"] == int(p):
                assert (
                    a["texte"] == libelles
                    and a["refus"]
                    and a["export_identique"]
                    and a["decision_identique"]
                )
                r.append(("refus", d, a, [f]))
    return r


RANG = ["arrivee", "observation", "jalon", "autre_issue", "refus", "incident", "calcul"]


def choix(cas):
    return min(
        cas,
        key=lambda x: RANG.index(x[0]) if x[0] in RANG else len(RANG),
        default=("attente", {}, {}, []),
    )


if __name__ == "__main__":
    lignes = list(source())
    assert len(lignes) == len(set(lignes)) == 160
    rows = [(k, p, choix(retrouver(k, t, p, m))[0]) for k, t, p, m in lignes]
    print(dict(collections.Counter(z for _, _, z in rows)))
    print(
        "Restants par version",
        dict(
            collections.Counter(
                k
                for k, p, z in rows
                if z not in ("arrivee", "observation", "jalon", "refus", "autre_issue")
            )
        ),
    )
