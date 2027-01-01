"""Contrôle séparé de la coque de recette, montée avant attribution. N'écrit aucun système du jeu."""

from pathlib import Path
import sys, time, json
from objets import configurations as CF
from objets.catalogue import sues
from issues import F, C, T, Carriere, O, renforcer
from departs import Jeu, sauver, avancer, ecrire
from reseau import releve
from longs import diagnostic


def controle(k):
    t0 = time.monotonic()
    g, vers, fin = {
        "noms_de_pallas": ("1", "Mars", 1245600),
        "essai_moteur": ("6", "Vénus", 1762320),
    }[k]
    t = T.TYPES[k]
    c = Carriere(g)
    c.rang, c.credits, c.lieu = 3, 50000, O.ORGS[t["client"]].lieu
    c.contacts[t["client"]] = t["contact"]
    cl = T._clients(c, t)[0]
    v = F.composer("aviso")
    init = v.masse()
    config = CF.moins_chere(["apesanteur", "faible", "poussee"], sues(c.bord))
    assert config == "sanglee"
    n = 0
    for case, x in list(v.tuiles()):
        if (
            C.TUILES[x["type"]]["couche"] == "equipement"
            and C.TUILES[x["type"]]["lieu"] == "interieur"
        ):
            v.placer(case, x["type"], x["materiau"], config, x.get("face", "sol"))
            n += 1
    assert n > 0 and v.masse() > init
    F.ranger(c, "aviso", v, "attribue")
    F.embarquer(c, "aviso")
    renforcer(c, F.equipage_minimal(c))
    m = T._offre(c, k, cl, ports=[vers])
    assert not T.obstacles(c, m), T.obstacles(c, m)
    c.choisie = m
    d = Path("local") / ("sangles-" + k)
    d.mkdir(exist_ok=True, parents=True)
    f = Path("mesures") / ("sangles-" + k + ".json")
    r = dict(
        type=k,
        graine=g,
        titre=m["titre"],
        vers=vers,
        config=config,
        montages=n,
        masse_avant=init,
        masse_apres=v.masse(),
        plan=c.trajet(m),
        pas=[],
        observations=[],
    )
    j = Jeu(carriere=c)
    j = sauver(j, d / "partie-quai.json", cl)
    e = j.agir(dict(type="ligne", ligne="partir"))
    assert not e["refus"], e["refus"]
    j = sauver(j, d / "partie-vol.json", cl)
    for _ in range(160):
        e = j.etat()
        z = releve(j)
        obs = diagnostic(j, e)
        obs.update(
            temperature_local=z["temperature_local"],
            reseau=z["reseau"],
            reacteurs_actifs=sum(x["service"] > 0 for x in z["puissance"]),
        )
        r["observations"].append(obs)
        r["duree"] = round(time.monotonic() - t0, 1)
        ecrire(f, r)
        print(
            k,
            e["instant"],
            obs["etat"],
            obs["conscience"],
            obs["reacteurs_actifs"],
            obs["temperature_local"],
            flush=True,
        )
        if e["instant"] >= fin or e.get("decision"):
            break
        assert j.c.mission and not j.fil and not j.b
        avancer(j, r["pas"], min(86400, fin - e["instant"]))
    j = sauver(j, d / "partie-controle.json", cl)
    r["reprise"] = releve(j)
    assert r["reprise"]["instant"] == fin
    assert r["reprise"]["conscience"] == obs["conscience"]
    ecrire(f, r)


if __name__ == "__main__":
    controle(sys.argv[1])
