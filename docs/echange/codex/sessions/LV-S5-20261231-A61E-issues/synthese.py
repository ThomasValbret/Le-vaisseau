"""Croisement des séries sur une ligne par mission et une par issue jouée avec Jeu."""

import csv
from collections import defaultdict

from bilan import base, cas, champs, charger, csvf, depot, nomchemin
from issues import T, versions


def table(nom):
    with (base / nom).open(encoding="utf-8-sig") as f:
        return list(csv.reader(f, delimiter=";"))[1:]


def navigation():
    noms = defaultdict(list)
    for k, _, t in versions():
        noms[k].append(t["nom"])
    lectures = defaultdict(list)
    lignes = []

    def ajouter(
        k, titre, p, lib, graine, modele, origine, vers, depart, fin, paie, service, contact, source, engagement=""
    ):
        assert titre in noms[k]
        assert (titre, p) not in lectures[k]
        lectures[k].append((titre, p))
        lignes.append(
            [
                k,
                titre,
                p,
                lib,
                graine,
                modele,
                origine,
                vers,
                depart,
                fin,
                paie,
                service,
                contact,
                source,
                engagement,
            ]
        )

    for n, action, instant, fin, paie, solde, contact, service, courriers in table("fret.csv"):
        assert int(courriers) == 1
        ajouter(
            "fret",
            "Fret urgent",
            n,
            action,
            "2",
            "garant",
            "Terre",
            "Lune",
            instant,
            fin,
            paie,
            service,
            contact,
            "Offre 11, nouvelle carrière",
        )

    def arrivee(r, x, p, lib, instant, engagement=""):
        assert x["relu"] and len(x["arrivee"]) == 1 and x["fin"]["lieu"] == r["vers"]
        assert x["fin"]["courriers"] == 1
        m = champs(r["debut"], x["fin"], x["arrivee"][0])
        ajouter(
            r["type"],
            r["titre"],
            p,
            lib,
            r["graine"],
            r["modele"],
            r["debut"]["lieu"],
            r["vers"],
            instant,
            x["instant_final"],
            m[1],
            m[3],
            m[4],
            "Contrat ciblé",
            engagement,
        )

    for ex in ("continu", "continu-arme"):
        for f in sorted(depot(ex).glob("*.json")):
            for r, x in cas(f):
                if x.get("non_joue") or x.get("suite"):
                    continue
                assert not x.get("erreur")
                engagement = ""
                if ex == "continu-arme":
                    assert x["reprise_engagement"] and x["calcul"] == "Combat3D"
                    engagement = f"{x['objectif']} · {x['calcul']} rechargé · {x['issue']}"
                assert x["instant_final"] == x["instant"] + sum(av["jouees"] for av in x["temps"])
                arrivee(r, x, nomchemin(x["choix"]), x["libelle"], x["instant"], engagement)
    incomplets = {}
    for f in sorted(depot("navigation").glob("*.json")):
        r = charger(f)
        k = r["type"]
        if not r.get("relu"):
            incomplets[k] = r.get("erreur", "en cours").splitlines()[-1]
            continue
        assert r["reprises"][-1] == r["instant_final"] and len(r["reprises"]) == 3 + len(r["choix"])
        assert r["instant_final"] == r["depart"] + sum(av["jouees"] for av in r["avance"])
        arrivee(
            r,
            r,
            nomchemin(x["i"] for x in r["choix"]),
            " → ".join(x["texte"] for x in r["choix"]),
            r["choix"][0]["instant"],
        )
    cles = {(k, t, c) for k, t, c, *reste in table("parcours.csv")}
    assert all((k, t, c) in cles for k, t, c, *reste in lignes)
    csvf(
        "jeu.csv",
        sorted(lignes),
        [
            "Type",
            "Titre",
            "Choix",
            "Décisions",
            "Graine",
            "Coque",
            "Origine",
            "Destination",
            "Première décision (s)",
            "Arrivée (s)",
            "Indemnité",
            "Δ service",
            "Δ contact",
            "Départ",
            "Calcul armé",
        ],
    )
    alertes = {
        "piraterie": "Fuite et détention simultanées au banc",
        "convoi": "Bilan de réussite avec tous les cargos muets",
        "blocus": "Bilan de réussite malgré le port fermé",
        "assaut": "Condition de prise à vérifier",
        "otages": "Condition de prise à vérifier",
        "repris": "Condition de prise à vérifier",
    }
    matrice = []
    for titre, k, vu, total, armes, arrivees, refus, combats, erreurs in table("missions.csv"):
        essais = " / ".join(f"{t} ({p})" for t, p in sorted(lectures.get(k, [])))
        matrice.append(
            [
                titre,
                k,
                " / ".join(noms[k]),
                vu,
                total,
                armes,
                arrivees,
                refus,
                combats,
                erreurs,
                len(lectures.get(k, [])),
                essais or incomplets.get(k, "aucune arrivée attestée"),
                alertes.get(k, ""),
            ]
        )
    csvf(
        "matrice.csv",
        matrice,
        [
            "Famille",
            "Type",
            "Versions",
            "Chemins au banc",
            "Chemins prévus",
            "Dont armés",
            "Port · arrivées",
            "Port · refus",
            "Port · objectifs transmis",
            "Port · erreurs",
            "Jeu · arrivées rechargées",
            "Jeu · décisions couvertes ou état",
            "Points de contrôle",
        ],
    )
    print(
        "Jeu",
        len(lectures),
        "familles",
        len(lignes),
        "arrivées distinctes. En attente ou à vérifier",
        incomplets,
        "autres absences",
        set(T.TYPES) - lectures.keys() - incomplets.keys(),
    )


if __name__ == "__main__":
    navigation()
