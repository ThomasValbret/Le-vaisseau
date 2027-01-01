"""Chaque embranchement repart d'une sauvegarde produite par Jeu. Aucune avance au jour."""

import sys, json, time, tempfile, traceback, csv
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from chantier import bord3d as B3
from vaisseau import pourparlers as PP
from vaisseau.jeu import Jeu
from departs import chemins_restants, depart, sauver, avancer, etat, ecrire


def lire(f):
    return json.loads(f.read_text())


def etape(cle, prefixe, jalon=False, repertoire="etapes"):
    """Mettre en commun seulement le préfixe exact. Relire le fichier de décision pour chaque nouvelle réponse."""
    d = Path("local") / cle
    r = lire(Path("departs") / (cle + ".json"))
    debut = time.monotonic()
    cible = Path(repertoire) / (cle + "_" + prefixe + ".json")
    if cible.exists() and lire(cible).get("etat") in ("arrivee", "suite", "refus"):
        return lire(cible)
    if (
        cible.exists()
        and lire(cible).get("etat") in ("jalon", "autre_issue", "observation")
        and jalon
    ):
        return lire(cible)
    cl = r["client"]
    indices = prefixe.split(".")
    precedent = "choix" if len(indices) == 1 else ".".join(indices[:-1])
    i = int(indices[-1])
    x = dict(cle=cle, chemin=prefixe, actions=[], pas=[], sauvegardes=[], etat="calcul")

    def publier():
        x["duree"] = round(time.monotonic() - debut, 1)
        ecrire(cible, x)

    def sauver_ici(tag):
        nonlocal j
        with tempfile.TemporaryDirectory(dir=d) as td:
            f = Path(td) / "partie-vol.json"
            j = sauver(j, f, cl)
            f.replace(d / ("partie-" + tag + ".json"))
        x["sauvegardes"].append([tag, j.etat()["instant"]])

    def agir(**cmd):
        y = j.agir(cmd)
        x["actions"].append([cmd, y["instant"], y.get("refus")])
        if y.get("refus"):
            raise RuntimeError(y["refus"])
        return y

    def engagement():
        nonlocal j
        for n in range(16):
            point = PP.point(j.c)
            if point and not point["fin"] and not j.fil:
                if n == 0:
                    sauver_ici(prefixe + "-dialogue")
                arg = {"assaut-0": "prouver", "assaut-1": "menacer"}.get(cle, "rompre")
                agir(type="ligne", ligne=arg)
            elif j.b:
                if not j.b.fin:
                    if not j.fil:
                        sauver_ici(prefixe + "-combat")
                        assert j.b and not j.b.fin
                    x["calcul"] = type(j.b).__name__
                    agir(type="bataille", action="rendre")
                if j.b:
                    x["issue"] = j.b.fin
                    avant = j.etat()["instant"]
                    z = agir(type="temps", secondes=60)
                    a = z["avance"]
                    assert (
                        a["jouees"] + a["restantes"] == 60
                        and z["instant"] == avant + a["jouees"]
                    )
                    x["pas"].append(
                        [
                            avant,
                            60,
                            a["jouees"],
                            a["restantes"],
                            z["commandement_disponible"],
                        ]
                    )
            elif j.fil:
                action = {"Approche": "renoncer", "Assaut": "replier"}.get(
                    type(j.a).__name__
                )
                if not action:
                    raise RuntimeError(
                        "Interaction historique en attente " + type(j.a).__name__
                    )
                agir(type="ligne", ligne=action)
            else:
                return
        raise RuntimeError("Limite de la recette des interactions")

    def choisir():
        nonlocal j
        j = Jeu(d / ("partie-" + precedent + ".json"))
        e = j.etat()
        assert (
            e.get("decision")
            and e["decision"]["texte"] == r["etapes"][len(indices) - 1]
        )
        assert j.c.mission["contenu"]["titre"] == r["titre"]
        choix, obstacle = j.c.choix()[i - 1]
        assert e["decision"]["choix"][i - 1]["texte"] == choix["texte"]
        x.update(
            instant=e["instant"],
            apte=e["commandement_disponible"],
            libelle=choix["texte"],
            obstacle=obstacle,
            objectif=choix.get("combat"),
            avant=etat(j.c, cl),
            effets_prevus=deepcopy(choix["effets"]),
        )
        avant = deepcopy(j.c.exporter())
        y = j.agir(dict(type="ligne", ligne=str(i)))
        x["actions"].append([str(i), y["instant"], y.get("refus")])
        if y.get("refus"):
            x.update(
                refus=y["refus"],
                decision_conservee=e["decision"] == y.get("decision"),
                sans_effet=avant == j.c.exporter(),
            )
            assert (
                x["decision_conservee"]
                and x["sans_effet"]
                and x["instant"] == y["instant"]
            )
            x["etat"] = "refus"
            return
        engagement()
        x.update(
            apres=etat(j.c, cl),
            effets_declares_apres_commande=deepcopy(choix["effets"]),
        )
        publier()

    def jouer():
        nonlocal j, x, debut
        if cible.exists() and lire(cible).get("etat") == "jalon":
            x = lire(cible)
            debut -= x["duree"]
            j = Jeu(d / ("partie-" + prefixe + "-jalon.json"))
            assert (
                j.etat()["instant"] == x["instant_jalon"]
                and etat(j.c, cl) == x["au_jalon"]
            )
            x["etat"] = "calcul"
        else:
            choisir()
            if x["etat"] == "refus":
                return
        for _ in range(300):
            if not j.c.mission:
                break
            e = j.etat()
            if e.get("decision"):
                texte = e["decision"]["texte"]
                if (
                    len(indices) < len(r["etapes"])
                    and texte == r["etapes"][len(indices)]
                ):
                    assert (
                        sum(
                            m == "Choix : " + x["libelle"] + "." for _, m in j.c.journal
                        )
                        == 1
                    )
                    sauver_ici(prefixe)
                    x.update(
                        etat="suite",
                        suite=texte,
                        fin=etat(j.c, cl),
                        instant_fin=e["instant"],
                    )
                    return
                if texte in r["etapes"]:
                    raise RuntimeError("Étape inattendue après le choix " + texte[:100])
                num = next(
                    (
                        v
                        for v, (a, ob) in enumerate(j.c.choix(), 1)
                        if not ob and not a.get("combat")
                    ),
                    None,
                )
                if num is None:
                    raise RuntimeError("Décision annexe sans option accessible")
                x.setdefault("annexes", []).append([texte, num])
                agir(type="ligne", ligne=str(num))
            else:
                assert not j.b and not j.fil and e["en_route"]
                if jalon and len(indices) == len(r["etapes"]):
                    avant = len(x["pas"])
                    avancer(j, x["pas"], 60)
                    if j.b or j.fil:
                        engagement()
                    if j.c.mission:
                        assert len(x["pas"]) > avant
                        assert [m for _, m in j.c.journal].count(
                            "Choix : " + x["libelle"] + "."
                        ) == 1
                        sauver_ici(prefixe + "-jalon")
                        x.update(
                            etat="jalon",
                            au_jalon=etat(j.c, cl),
                            instant_jalon=j.etat()["instant"],
                        )
                        return
                    break
                avancer(j, x["pas"])
                if j.b or j.fil:
                    engagement()
                if j.c.mission:
                    x["distance"] = B3.dire_distance(j.c)
                    rv = B3._rendez_vous(j.c)
                    x.setdefault("approche", []).append(
                        [
                            j.etat()["instant"],
                            [round(z, 3) for z in rv] if rv else None,
                            j.c.jour,
                            j.c.mission["duree"],
                            j.c.mission["jours"],
                        ]
                    )
                    x["retards"] = [
                        t
                        for _, t in j.c.journal
                        if t.startswith("Un jour de retard : ")
                    ]
                publier()
                if j.c.mission and (
                    len(x["retards"]) >= 6
                    or (
                        len(x["approche"]) >= 4
                        and min(v[-2] - v[-1] for v in x["approche"][-4:])
                        > max(2 * r["plan"], r["plan"] + 20)
                        and x["approche"][-1][-2] >= x["approche"][-4][-2] + 2
                    )
                    or len(x["pas"]) >= max(35, 2 * r["plan"] + 12)
                    and not j.commandement_disponible
                ):
                    sauver_ici(prefixe + "-observation")
                    x.update(
                        etat="observation",
                        instant_fin=j.etat()["instant"],
                        fin=etat(j.c, cl),
                    )
                    return
        if j.c.mission:
            raise RuntimeError("Borne de la recette avant le règlement")
        x["arrivee"] = [m for _, m in j.c.journal if m.startswith("Arrivée :")]
        x["journal_choix"] = [m for _, m in j.c.journal if m.startswith("Choix :")]
        x["journal_assaut"] = [m for _, m in j.c.journal if m.startswith("Assaut :")]
        x.update(fin=etat(j.c, cl), instant_fin=j.etat()["instant"])
        assert (
            not j.c.choisie
            and j.c.courriers == 1
            and j.c.lieu == r["vers"]
            and len(x["arrivee"]) == 1
        )
        sauver_ici(prefixe + "-arrivee")
        x["relu"] = True
        assert x["journal_choix"].count("Choix : " + x["libelle"] + ".") == 1
        x["etat"] = "arrivee" if len(indices) == len(r["etapes"]) else "autre_issue"

    j = None
    try:
        jouer()
    except Exception:
        x.update(etat="incident", erreur=traceback.format_exc())
    publier()
    print(
        cle,
        prefixe,
        x["etat"],
        x.get("instant_fin"),
        x.get("refus", ""),
        x.get("erreur", "")[-130:],
        flush=True,
    )
    return x


def version(cle, jalon=False):
    try:
        f = Path("departs") / (cle + ".json")
        if not f.exists():
            depart(cle)
        r = lire(f)
        if not r.get("pret"):
            print("À revoir", cle, r.get("erreur", "")[-180:], flush=True)
            return
        for p in r["chemins"]:
            t = p.split(".")
            for n in range(1, len(t) + 1):
                x = etape(cle, ".".join(t[:n]), jalon)
                if x["etat"] != "suite":
                    break
    except Exception:
        print(cle, traceback.format_exc(), flush=True)


def sonder(cle):
    version(cle, True)


if __name__ == "__main__":
    Path("etapes").mkdir(exist_ok=True)
    Path("departs").mkdir(exist_ok=True)
    with ProcessPoolExecutor(int(sys.argv[1])) as pool:
        list(
            pool.map(
                sonder if "--jalon" in sys.argv else version,
                [a for a in sys.argv[2:] if not a.startswith("--")],
            )
        )
