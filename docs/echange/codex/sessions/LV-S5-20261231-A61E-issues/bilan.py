"""Rapport séparant la couverture des chemins de celle des résultats non déterminés par le seul choix."""

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from issues import T, chemins, depot, table, versions

base = Path(__file__).parent


def charger(f):
    return json.loads(f.read_text(encoding="utf-8"))


def nomchemin(p):
    return ".".join(map(str, p))


def csvf(n, rows, entete):
    with (base / n).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(entete)
        w.writerows(rows)


def delta(x, y):
    return ", ".join(
        f"{k} {y.get(k, 0) - x.get(k, 0):+d}" for k in sorted(set(x) | set(y)) if y.get(k, 0) != x.get(k, 0)
    )


def champs(debut, fin, texte):
    if not fin:
        return [""] * 14
    noms = debut["confiance"].keys() & fin["confiance"].keys()
    dif = [fin["confiance"][k] - debut["confiance"][k] for k in noms]
    paie = re.search(r"(\d+) crédits d'indemnité", texte)
    assert paie
    assert fin["courriers"] == 1 and fin["acte"] == 0
    return [
        fin["jour"],
        int(paie[1]),
        fin["credits"] - debut["credits"],
        fin["service"] - debut["service"],
        fin["contact"] - debut["contact"],
        delta(debut["relations"], fin["relations"]),
        min(dif),
        max(dif),
        fin["coque"] - debut["coque"],
        fin["eclats"] - debut["eclats"],
        ", ".join(fin["quetes"]),
        ", ".join(fin["drapeaux"]),
        ", ".join(x[0] for x in fin["flotte"] if x not in debut["flotte"]),
        texte,
    ]


mesures = [
    "Jour final",
    "Indemnité annoncée",
    "Δ crédits",
    "Δ service",
    "Δ contact",
    "Δ relations",
    "Δ confiance min.",
    "Δ confiance max.",
    "Δ usure des tuiles",
    "Δ éclats",
    "Quêtes",
    "Drapeaux",
    "Coques supplémentaires",
    "Journal",
]


def cas(f):
    r = charger(f)
    if "erreur" in r:
        print("ERREUR", f.name, r["erreur"][-220:])
    for x in r["cas"]:
        if x.get("etat") == "erreur" or "erreur" in x:
            print("ERREUR", f.name, x.get("erreur", x.get("motif", ""))[-220:])
        yield r, x


def rapport():
    donnees = defaultdict(list)
    pistes = {}
    for k, a, t in versions():
        for p in chemins(t):
            choix = [q[i - 1] for q, i in zip(table(t), p)]
            cle = (k, t["nom"], p)
            assert cle not in pistes
            pistes[cle] = (
                " → ".join(o["texte"] for o in choix),
                next((o["combat"] for o in choix if o.get("combat")), ""),
            )
    port = defaultdict(Counter)
    suites = defaultdict(int)
    alertes = []
    for mode in (
        "cible",
        "port",
        "combat",
        "accord",
        "manoeuvres",
        "renforts",
        "patrouille",
        "blocus",
        "pirates",
        "cargos",
    ):
        rows = []
        for f in sorted(depot(mode).glob("*.json")):
            for r, x in cas(f):
                k = r["type"]
                p = tuple(x.get("chemin", x.get("choix", [])))
                cle = (k, r["titre"], p)
                arm = mode not in ("port", "cible")
                fin = x.get("fin") if x.get("reprises") == 2 else None
                if arm and k == "assaut" and p[0] == 2 and mode == "combat":
                    # Sur ces traces originales l'assaut est repoussé ou abandonné. La reddition
                    # n'a pas lieu. Une décision de bord ultérieure ne compte jamais dans cette matrice.
                    assert all(z[1] not in ("prise", "rendue") for z in x["scenes"])
                    cle = (k, r["titre"], (2,))
                    assert cle not in pistes
                statut = x.get("etat") or ("arrivée" if fin else "erreur")
                if mode == "port":
                    port[k][statut] += 1
                if fin:
                    assert len(x.get("arrivees", x.get("arrivee", []))) == 1
                    if mode != "port" and cle in pistes:
                        assert bool(pistes[cle][1]) == arm
                        donnees[cle].append((mode, r, x))
                    if not arm:
                        ef = [o["effets"] for o in x["actions"]]
                        expected = r["debut"]["service"] + 3 + sum(i["service"] for i in ef)
                        if fin["service"] != expected:
                            alertes.append((mode, k, r["titre"], p, "service", expected, fin["service"]))
                        if mode == "cible":
                            manque = next((x["manque"] for x in reversed(ef) if "manque" in x), 0)
                            attendu = (
                                r["debut"]["contact"]
                                + sum(x.get("contact", 0) for x in ef)
                                + (T.CONTACT if 1 - manque > 0.5 else -T.CONTACT)
                            )
                            if fin["contact"] != attendu:
                                alertes.append((k, p, "contact", attendu, fin["contact"]))
                            if "quete" in T.TYPES[k]:
                                ident = T.TYPES[k]["quete"]
                                assert fin["quetes"] == [ident]
                                assert (ident in fin["drapeaux"]) == (p[0] in (1, 2))
                        if any(e.get("choc") for e in ef) and not any(
                            "Impact en " in y for o in x["actions"] for y in o.get("retour", [])
                        ):
                            alertes.append((mode, k, r["titre"], p, "impact non lu"))
                        assert all(
                            op["texte"] == q[i - 1]["texte"]
                            for op, q, i in zip(
                                x["actions"],
                                table(next(t for j, b, t in versions() if j == k and t["nom"] == r["titre"])),
                                p,
                            )
                        )
                if arm:
                    suites[x.get("suite", "")] += 1
                pk = nomchemin(cle[2])
                note = "hors reddition" if cle not in pistes and arm else ""
                if x.get("refus"):
                    note += " · Ordres refusés pendant le parcours, voir JSON"
                resultat = x.get("arrivees", x.get("arrivee", [""]))[0]
                rows.append(
                    [
                        k,
                        r["titre"],
                        r.get("situation", ""),
                        r["graine"],
                        r.get("modele") or "initial",
                        pk,
                        statut,
                        x.get("motif", ""),
                        x.get("ordre", ""),
                        x.get("suite", "")
                        or " / ".join(v for o in x.get("actions", []) for v in o.get("retour", [])),
                        note,
                        x.get("reprises", 0),
                        *champs(x["avant"] if arm and fin else r.get("debut"), fin, resultat),
                    ]
                )
        csvf(
            mode + ".csv",
            rows,
            [
                "Type",
                "Titre",
                "Situation",
                "Graine",
                "Coque",
                "Choix",
                "État",
                "Motif",
                "Ordre",
                "Récit et retours",
                "Réserve",
                "Relectures",
                *mesures,
            ],
        )
    index = []
    stats = defaultdict(Counter)
    for (k, t, p), (lib, arme) in pistes.items():
        obs = donnees.get((k, t, p), [])
        stats[k]["total"] += 1
        stats[k]["armes"] += bool(arme)
        stats[k]["vu"] += bool(obs)
        detail = []
        for mode, r, x in obs:
            fin = x["fin"]
            texte = x.get("arrivees", x.get("arrivee", [""]))[0]
            m = champs(x.get("avant", r.get("debut")), fin, texte)
            detail.append(f"{x.get('ordre', mode)} · J{m[0]} · {m[1]} cr · service {m[3]:+d} · contact {m[4]:+d}")
        index.append(
            [k, t, nomchemin(p), lib, arme, "observé" if obs else "à vérifier", len(obs), " / ".join(detail)]
        )
    csvf(
        "parcours.csv",
        index,
        [
            "Type",
            "Titre",
            "Choix",
            "Décisions",
            "Objectif",
            "Arrivée et 2 relectures",
            "Essais couvrants",
            "Effets constatés selon le contexte",
        ],
    )
    tableau = []
    for k, t in T.TYPES.items():
        s = stats[k]
        tableau.append(
            [
                t["nom"],
                k,
                s["vu"],
                s["total"],
                s["armes"],
                port.get(k, Counter())["arrivée"],
                port.get(k, Counter())["refus"],
                port.get(k, Counter())["combat"],
                port.get(k, Counter())["erreur"],
            ]
        )
    csvf(
        "missions.csv",
        tableau,
        [
            "Mission",
            "Type",
            "Chemins couverts au banc",
            "Chemins nominaux",
            "Dont armés",
            "Port · arrivées",
            "Port · refus",
            "Port · combats à poursuivre",
            "Port · erreurs",
        ],
    )
    continu = []
    for f in sorted([*depot("continu").glob("*.json"), *depot("continu-arme").glob("*.json")]):
        r = charger(f)
        for x in r["cas"]:
            statut = "rechargé" if x.get("relu") else x.get("non_joue") or x.get("erreur", "suite")
            continu.append(
                [
                    f.parent.name,
                    r["titre"],
                    r["graine"],
                    r.get("modele"),
                    nomchemin(x["choix"]),
                    x["libelle"],
                    statut,
                    x.get("instant_final"),
                    *champs(r["debut"], x.get("fin"), x.get("arrivee", [""])[0]),
                ]
            )
    csvf(
        "continu.csv",
        continu,
        ["Série", "Titre", "Graine", "Coque", "Choix", "Décision", "État", "Instant final", *mesures],
    )
    print(
        "Couverture",
        len(donnees),
        "/",
        len(pistes),
        "dont avec objectif",
        sum(bool(pistes[cle][1]) for cle in donnees),
    )
    print("Port", len(port), sum(port.values(), Counter()))
    print("À revoir", [(r[1], r[2], r[3]) for r in tableau if r[2] != r[3]])
    print("Contrôles supplémentaires", len(alertes), alertes[:12])
    assert len(pistes) == 194 and len(stats) == 26
    assert set(pistes) == set(donnees) and not alertes


if __name__ == "__main__":
    rapport()
