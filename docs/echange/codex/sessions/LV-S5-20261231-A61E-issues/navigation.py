"""Une route complémentaire par type avec Jeu et quarts, hors des cinq types déjà couverts.
L'offre est sélectionnée dans le générateur, dans un contexte préparé avant départ.
À partir du chargement, seules des commandes ordinaires de Jeu sont utilisées."""

import json
import os
import sys
import tempfile
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from vaisseau.jeu import Jeu

from issues import Carriere, H, O, T, coque, depot, etat


def preparer(k):
    t = T.TYPES[k]
    lieu = O.ORGS[t["client"]].lieu if "quete" in t else "Terre"

    def eligible(g):
        def h(tag):
            return H.tirage(g, "offre", lieu, 1, k, tag)

        return (
            not h("cadre") % 2
            and h("habitat") % 2
            and not h("rare") % t.get("rare", 1)
            and T.ECARTS[h("niveau") % len(T.ECARTS)] <= 0
        )

    g = next(str(i) for i in range(500) if eligible(str(i)))
    c = Carriere(g)
    c.rang, c.credits, c.lieu = 3, 50000, lieu
    if "quete" in t:
        c.contacts[t["client"]] = t["contact"]
    cl = T._clients(c, t)[0]
    modele = {"sommet": "casques", "assaut": "fregate", "ligne": "patrouilleur", "piraterie": "patrouilleur"}.get(
        k, "aviso"
    )
    if k == "sommet" and os.getenv("S5_VEDETTE") == "1":
        modele = "vedette"
    coque(c, modele)
    ports = [v for v in T.A.ouverts(c) if v != c.lieu] if lieu != "Terre" else ["Lune"]
    permis = []
    for v in ports:
        m = T._offre(c, k, cl, ports=[v])
        if not T.obstacles(c, m):
            permis.append(m)
    assert permis, (lieu, ports, k, T.obstacles(c, m))
    c.choisie = min(permis, key=c.trajet)
    return c


def jouer(k):
    r = dict(type=k, pid=os.getpid(), avance=[], choix=[], reprises=[])
    f = depot("navigation") / (k + ".json")
    if f.exists():
        return
    debut = time.monotonic()

    def publier():
        r["secondes"] = round(time.monotonic() - debut, 1)
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

    try:
        c = preparer(k)
        m = c.choisie
        cl = m["client"]
        r.update(
            graine=c.graine,
            modele=c.modele,
            titre=m["titre"],
            vers=m["vers"],
            origine=c.lieu,
            attendu=c.trajet(m),
            client=cl,
        )
        print(k, r["graine"], c.modele, c.lieu, m["vers"], r["attendu"], flush=True)
        publier()
        with tempfile.TemporaryDirectory() as td:

            def agir(**d):
                e = j.agir(d)
                assert not e["refus"], e["refus"]
                return e

            def reprendre(j):
                a = j.etat()
                avant = etat(j.c, cl)
                fichier = Path(td) / ("partie-" + str(len(r["reprises"])) + ".json")
                agir(type="sauver", fichier=str(fichier))
                b = Jeu(fichier)
                e = b.etat()
                assert all(a.get(key) == e.get(key) for key in ("decision", "instant", "en_route", "lieu"))
                assert etat(b.c, cl) == avant and b.c.journal == j.c.journal
                for cle in ("mission", "choisie"):
                    assert getattr(b.c, cle) == json.loads(json.dumps(getattr(j.c, cle)))
                r["reprises"].append(e["instant"])
                return b, e

            j = Jeu(carriere=c)
            assert "quarts" in j.c.vie
            r["debut"] = etat(j.c, cl)
            j, e = reprendre(j)
            e = agir(type="ligne", ligne="partir")
            assert j.c.mission and j.c.mission["contenu"]["type"] == k
            r["depart"] = e["instant"]
            j, e = reprendre(j)
            for _ in range(2 * r["attendu"] + 25):
                if not j.c.mission:
                    break
                assert not j.b and not j.fil
                if e.get("decision"):
                    j, e = reprendre(j)
                    possibles = [
                        (i, x) for i, (x, bloc) in enumerate(j.c.choix(), 1) if not bloc and not x.get("combat")
                    ]
                    i, x = min(
                        possibles,
                        key=lambda item: (
                            item[1]["effets"].get("jours", 0),
                            item[1]["effets"].get("manque", 0),
                            item[1]["effets"].get("choc", 0),
                        ),
                    )
                    assert e["decision"]["choix"][i - 1]["texte"] == x["texte"]
                    r["choix"].append(
                        dict(
                            i=i,
                            texte=x["texte"],
                            instant=e["instant"],
                            effets=x["effets"],
                            etape=j.c.etape()["texte"],
                        )
                    )
                    e = agir(type="ligne", ligne=str(i))
                else:
                    assert e["en_route"]
                    avant = e["instant"]
                    e = agir(type="temps", secondes=86400)
                    av = e["avance"]
                    assert (
                        av["jouees"] > 0
                        and av["jouees"] + av["restantes"] == 86400
                        and av["jouees"] == e["instant"] - avant
                    )
                    r["avance"].append(av)
                publier()
            assert not j.c.mission and j.c.courriers == 1 and j.c.lieu == m["vers"] and not j.c.choisie
            assert all(any(o["etape"] == p["texte"] for o in r["choix"]) for p in m["etapes"])
            for o in r["choix"]:
                assert sum(t == "Choix : " + o["texte"] + "." for _, t in j.c.journal) == 1
            r["arrivee"] = [t for _, t in j.c.journal if t.startswith("Arrivée :")]
            assert len(r["arrivee"]) == 1
            assert e["instant"] == r["depart"] + sum(x["jouees"] for x in r["avance"])
            j, e = reprendre(j)
            r.update(fin=etat(j.c, cl), instant_final=e["instant"], relu=True)
    except Exception:
        r["erreur"] = traceback.format_exc()
    publier()
    print(k, r.get("relu"), [x["i"] for x in r["choix"]], r.get("erreur", "")[-200:], flush=True)


if __name__ == "__main__":
    depot("navigation").mkdir(exist_ok=True)
    jobs = sys.argv[2:] or [k for k in T.TYPES if k not in ("fret", "enquete", "evacuation", "blocus", "convoi")]
    with ProcessPoolExecutor(int(sys.argv[1])) as pool:
        list(pool.map(jouer, jobs))
