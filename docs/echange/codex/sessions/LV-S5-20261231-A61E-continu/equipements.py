"""Plan factoriel à la première heure. Ne modifie que le vaisseau avant son attribution."""

from pathlib import Path
import tempfile, sys
from itertools import product
from chantier import climat as CL, bord3d as B3
from montages import (
    CF,
    sues,
    Carriere,
    T,
    O,
    F,
    renforcer,
    Jeu,
    sauver,
    avancer,
    ecrire,
    releve,
)


def tester(k, R, A):
    graine, vers = {"noms_de_pallas": ("1", "Mars"), "essai_moteur": ("6", "Vénus")}[k]
    t = T.TYPES[k]
    c = Carriere(graine)
    c.rang, c.credits, c.lieu = 3, 50000, O.ORGS[t["client"]].lieu
    c.contacts[t["client"]] = t["contact"]
    cl = T._clients(c, t)[0]
    v = F.composer("aviso")
    config = CF.moins_chere(["apesanteur", "faible", "poussee"], sues(c.bord))
    assert config == "sanglee"
    n = 0
    for case, x in list(v.tuiles()):
        if (R and x["type"] == "reacteur") or (A and x["type"] == "recycleur"):
            v.placer(case, x["type"], x["materiau"], config, x.get("face", "sol"))
            n += 1
    assert n == 8 * R + 2 * A
    F.ranger(c, "aviso", v, "attribue")
    F.embarquer(c, "aviso")
    renforcer(c, F.equipage_minimal(c))
    m = T._offre(c, k, cl, ports=[vers])
    assert not T.obstacles(c, m)
    c.choisie = m
    r = dict(
        cle=k,
        graine=graine,
        vers=vers,
        reacteurs_sangles=R * 8,
        recycleurs_sangles=A * 2,
        masse=v.masse(),
        pas=[],
    )
    with tempfile.TemporaryDirectory(dir="local") as td:
        j = sauver(Jeu(carriere=c), Path(td) / "partie-quai.json", cl)
        assert not j.agir(dict(type="ligne", ligne="partir"))["refus"]
        j = sauver(j, Path(td) / "partie-vol.json", cl)
        for t in (20, 580, 3000):
            avancer(j, r["pas"], t)
        z = releve(j)
        c = j.c
        s = c.bord3d
        case = s.plan.gens[c.capitaine["nom"]].case
        r.update(
            instant=z["instant"],
            production=s.reseau["production"],
            demande=s.reseau["demande"],
            service=s.reseau["servie"],
            debit_somme=sum(CL._circuit(c, CL._lieux(c), 0)["debit"].values()),
            local=z["temperature_local"],
            machines=z["reseaux"],
            O2=s.o2(case),
            CO2=s.co2(case),
            souffle=B3._souffle(s, case),
        )
        print(
            k,
            n,
            r["production"],
            r["service"],
            r["debit_somme"],
            r["local"],
            round(r["CO2"], 2),
            flush=True,
        )
    return r


if __name__ == "__main__":
    for k in sys.argv[1:]:
        data = []
        for a, b in product([0, 1], repeat=2):
            data.append(tester(k, a, b))
            ecrire(Path("mesures") / ("table-" + k + ".json"), {"cas": data})
