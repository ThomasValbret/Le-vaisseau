"""Ajouter les contre-épreuves, avec une colonne distincte par référence."""

import csv
import json
from pathlib import Path


def lire(f):
    return json.loads(f.read_text(encoding="utf-8"))


def ecrire(f, table):
    with f.open("w", encoding="utf-8-sig", newline="") as d:
        csv.writer(d, delimiter=";", lineterminator="\n").writerows(table)


def ouvrir(f):
    with f.open(encoding="utf-8-sig") as d:
        return list(csv.reader(d, delimiter=";"))


def completer():
    p = Path(__file__).parent
    t = ouvrir(p / "matrice.csv")
    entete = t[0]
    assert len(entete) == 13
    entete[3] = "Chemins au jour"
    entete[10] = "Jeu #139 · arrivées rechargées"
    entete[11] = "Jeu #139 · décisions ou arrêt de l’essai"
    entete.extend(
        [
            "Jeu B.2 · contrôle supplémentaire",
            "Arrivée confirmée dans Jeu · au moins un contexte",
        ]
    )
    couv = ouvrir(p / "parcours.csv")
    couv[0][5] = "Au jour · arrivée et 2 relectures"
    couv[0].extend(
        ["Jeu #139 · état de la vérification", "Jeu B.2 · contrôle supplémentaire"]
    )
    etats = {tuple(x[:3]): ["Non qualifié en continu", ""] for x in couv[1:]}
    assert len(etats) == len(couv) - 1
    for cas in ouvrir(p / "jeu.csv")[1:]:
        cle = tuple(cas[:3])
        etats[cle][0] = f"Arrivée rechargée à {cas[9]} s · {cas[10]} cr"
    for row in t[1:]:
        k = row[1]
        r = p / "B2" / "resultats-navigation" / (k + ".json")
        a = p / "B2" / ("attente-" + k + ".json")
        msg = ""
        oui = int(row[10]) > 0
        v = p / "resultats-navigation" / (k + ".json")
        if v.exists():
            vol = lire(v)
            if not vol.get("relu") and vol["choix"]:
                dernier = vol["depart"] + sum(a["jouees"] for a in vol["avance"])
                if (
                    k == "sommet"
                    and len(vol["avance"]) + len(vol["choix"])
                    == 2 * vol["attendu"] + 25
                ):
                    row[11] = (
                        f"Borne du script atteinte à {dernier} s en {vol['modele']}"
                    )
                elif "commandement est indisponible" in vol.get("erreur", ""):
                    row[11] = (
                        f"Commande refusée à {dernier} s après reprise, commandement indisponible"
                    )
                cle = (k, vol["titre"], ".".join(str(o["i"]) for o in vol["choix"]))
                if cle in etats:
                    etats[cle][0] = row[11]
        if r.exists():
            x = lire(r)
            assert (
                x["relu"]
                and x["fin"]["courriers"] == 1
                and x["fin"]["lieu"] == x["vers"]
                and x["reprises"][-1] == x["instant_final"]
            )
            oui = True
            msg = f"{x['modele']} · {x['choix'][0]['texte']} · {x['instant_final']} s · {x['arrivee'][0]}"
            cle = (k, x["titre"], ".".join(str(o["i"]) for o in x["choix"]))
            etats[cle][1] = msg
        if a.exists():
            x = lire(a)
            if "fin" in x:
                assert (
                    x["fin"]["courriers"] == 1
                    and x["fin"]["lieu"] == x["vers"]
                    and x["reprises"][-1] == x["instant_final"]
                )
                oui = True
                msg = f"Arrivée rechargée à {x['instant_final']} s"
            elif "controle" in x:
                msg = f"Ordre refusé à {x['refus'][0]} s · reprise à {x['controle']['instant']} s · décision conservée {x['controle']['decision_conservee']}"
            else:
                msg = "Aucune arrivée confirmée sur cette référence"
            if x.get("refus"):
                for entree in couv[1:]:
                    if entree[0] == k and entree[3] == x["refus"][2]:
                        etats[tuple(entree[:3])][1] = msg
        etat = p / "B2" / ("disponibilite-" + k + ".json")
        if etat.exists():
            diag = lire(etat)
            vol = lire(v)
            mesures = diag["observations"]
            assert diag["reprise"] and mesures[-2] == mesures[-1]
            assert diag["graine"] == vol["graine"] and diag["modele"] == vol["modele"]
            instants = [vol["depart"]]
            for pas in vol["avance"]:
                instants.append(instants[-1] + pas["jouees"])
            assert [x["instant"] for x in mesures[:-1]] == instants[: len(mesures) - 1]
            if not mesures[-1]["disponible"]:
                assert all(x["disponible"] for x in mesures[:-2])
                dernier = mesures[-1]
                obs = f"État du titulaire à {dernier['instant']} s et après reprise · {dernier['etat']}"
                msg = " · ".join(filter(None, [obs, msg]))
        row.extend([msg, "oui" if oui else "non"])
    for entree in couv[1:]:
        entree.extend(etats[tuple(entree[:3])])
    ecrire(p / "couverture.csv", couv)
    assert len(t) == 27
    print(
        "Familles avec au moins une arrivée sous Jeu",
        sum(x[-1] == "oui" for x in t[1:]),
    )
    ecrire(p / "matrice.csv", t)


if __name__ == "__main__":
    completer()
