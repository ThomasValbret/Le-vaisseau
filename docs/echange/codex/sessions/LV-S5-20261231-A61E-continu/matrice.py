"""Relecture des journaux, sans exécuter le jeu ni déduire une arrivée d'un délai théorique."""

import csv, collections, sys
from pathlib import Path
from suivi import source, retrouver, choix, lire


def verifier(d, x, chemin, preuves):
    if "pas" not in x:
        return

    def horaire(serie):
        for a, b, v, r, *_ in serie:
            assert v + r == b and v >= 0 and r >= 0

    horaire(d["pas"])
    assert d["instant"] == d["depart"] + sum(p[2] for p in d["pas"])
    courant = d["instant"]
    for f in preuves:
        if (
            f.parent.name == "etapes"
            and f.name == preuves[-1].name
            and f != preuves[-1]
        ):
            continue
        y = lire(f)
        horaire(y["pas"])
        if "instant" not in y:
            continue
        assert y["instant"] == courant
        assert y["actions"][0][0] == y["chemin"].split(".")[-1]
        if y["etat"] in ("suite", "jalon", "arrivee", "autre_issue", "observation"):
            assert all(not cmd[2] for cmd in y["actions"])
            assert y["sauvegardes"]
            courant = y["sauvegardes"][-1][-1]
            assert courant == y.get("instant_fin", y.get("instant_jalon"))
            assert courant - y["instant"] == sum(p[2] for p in y["pas"]), (
                str(f),
                courant,
                y["instant"],
                y["pas"],
            )
        elif y["etat"] == "refus":
            assert y["decision_conservee"] and y["sans_effet"]
    if x["etat"] == "arrivee":
        assert x["relu"] and len(x["arrivee"]) == 1 and x["fin"]["lieu"] == d["vers"]
        assert x["fin"]["courriers"] == d["avant"]["courriers"] + 1
        for f in preuves:
            y = lire(f)
            assert x["journal_choix"].count("Choix : " + y["libelle"] + ".") == 1
    if x["etat"] == "jalon":
        assert x["pas"][-1][1] == 60 and x["pas"][-1][2] > 0


def exporter():
    lignes = []
    options = []
    registre = []
    for k, t, p, m in source():
        essais = retrouver(k, t, p, m)
        statut, d, x, preuves = choix(essais)
        for s, dep, et, fs in essais:
            if et.get("etat") not in ("incident", "calcul", None):
                verifier(dep, et, p, fs)
            if (
                s.startswith("préfixe")
                or s == "refus"
                or s in ("incident", "observation", "autre_issue")
            ):
                options.append(
                    [
                        k,
                        t,
                        p,
                        s,
                        dep["modele"],
                        et.get("chemin", p),
                        et.get("refus", et.get("erreur", "").splitlines()[-1:] or ""),
                        str(fs[-1]),
                    ]
                )
        fin = x.get("fin") or x.get("au_jalon") or {}
        debut = d.get("avant", {})

        def delta(q):
            return fin[q] - debut[q] if q in fin and q in debut else ""

        sortie = (
            " ".join(x.get("arrivee", []))
            or x.get("refus", "")
            or x.get("distance", "")
            if statut != "jalon"
            else ""
        )
        situation = statut
        en_cours = preuves and Path(str(preuves[-1]).replace("etapes/", "arrivees/"))
        if (
            statut == "jalon"
            and en_cours.exists()
            and lire(en_cours)["etat"] == "calcul"
        ):
            situation = "jalon, vol en cours"
        commandes = []
        for f in preuves:
            if (
                f.parent.name == "etapes"
                and f.name == preuves[-1].name
                and f != preuves[-1]
            ):
                continue
            for cmd, sec, refus in lire(f).get("actions", []):
                commandes.append(
                    str(
                        cmd
                        if isinstance(cmd, str)
                        else cmd.get(
                            "ligne", cmd.get("action", cmd.get("secondes", ""))
                        )
                    )
                )
        lignes.append(
            [
                k,
                t,
                p,
                m,
                situation,
                d.get("modele", ""),
                d.get("config", "catalogue") if d else "",
                d.get("graine", ""),
                d.get("instant", x.get("instant", "")),
                x.get("instant_fin", x.get("instant_jalon", "")),
                ", ".join(commandes),
                delta("credits"),
                delta("service"),
                delta("contact"),
                delta("courriers"),
                delta("coque"),
                sortie,
                " + ".join(str(f) for f in preuves),
            ]
        )
        registre.append((k, t, p, statut))
    assert len(lignes) == len(set(registre)) == 160
    for fichier, colonnes, contenu in [
        (
            "matrice.csv",
            "Version;Mission;Chemin;Choix successifs;Observation;Coque;Montage;Graine texte;Décision (s);Dernière relecture (s);Commandes;Δ crédits;Δ service;Δ contact;Δ courriers;Δ dégâts coque;Message;Traces",
            lignes,
        ),
        (
            "ecarts.csv",
            "Version;Mission;Chemin concerné;État du contrôle;Coque;Dernière commande;Motif;Trace",
            options,
        ),
    ]:
        with open(fichier, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";", lineterminator="\n")
            w.writerow(colonnes.split(";"))
            w.writerows(contenu)
    print(dict(collections.Counter(q[3] for q in registre)))
    with open("par-version.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(
            [
                "Version",
                "Mission",
                "À examiner",
                "Arrivées rechargées",
                "Décisions relues en vol",
                "Autres",
            ]
        )
        for k, t in dict.fromkeys((k, t) for k, t, p, s in registre):
            r = collections.Counter(s for key, _, p, s in registre if key == k)
            w.writerow(
                [
                    k,
                    t,
                    r.total(),
                    r["arrivee"],
                    r["jalon"],
                    r.total() - r["arrivee"] - r["jalon"],
                ]
            )


if __name__ == "__main__":
    exporter()
