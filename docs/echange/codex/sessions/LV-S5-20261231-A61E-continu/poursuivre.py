"""Dernier contrôle, point de décision et actions sur le témoin sanglé, sans rattrapage de dates."""

import time, sys
from pathlib import Path
from parcours160 import (
    lire,
    Jeu,
    etat,
    chemins_restants,
    sonder,
    sauver,
    avancer,
    ecrire,
)
from longs import diagnostic
from reseau import releve


def poursuivre(k):
    src = Path("local") / ("sangles-" + k)
    s = lire(Path("mesures") / ("sangles-" + k + ".json"))
    assert (
        s.get("reprise") and s["observations"][-1]["instant"] == s["reprise"]["instant"]
    )
    cle = k + "-0"
    d = Path("local") / cle
    d.mkdir(exist_ok=True, parents=True)
    f = Path("departs") / (cle + ".json")
    j = Jeu(src / "partie-quai.json")
    m = j.c.choisie
    cl = m["client"]
    r = dict(
        cle=cle,
        pas=s["pas"][:],
        chemins=chemins_restants()[cle],
        titre=s["titre"],
        graine=s["graine"],
        modele=j.c.modele,
        plan=s["plan"],
        origine=j.c.lieu,
        vers=m["vers"],
        client=cl,
        avant=etat(j.c, cl),
        etapes=[x["texte"] for x in m["etapes"]],
        depart=s["pas"][0][0],
        observations=[],
        config=s["config"],
        prise=s["reprise"]["instant"],
    )
    j = Jeu(src / "partie-controle.json")
    assert (
        j.etat()["instant"] == r["prise"]
        and j.c.mission["contenu"]["titre"] == r["titre"]
    )
    debut = time.monotonic()
    for _ in range(240):
        e = j.etat()
        z = releve(j)
        obs = diagnostic(j, e)
        r["observations"].append(
            dict(
                instant=e["instant"],
                etat=obs["etat"],
                apte=obs["apte"],
                decision=obs["decision"],
                effectifs=obs["effectifs"],
                conscience=obs["conscience"],
                centrale=z["temperature_centrale"],
                local=z["temperature_local"],
                reacteurs=sum(m["service"] > 0 for m in z["puissance"]),
            )
        )
        r["duree"] = round(time.monotonic() - debut, 1)
        ecrire(f, r)
        print(
            k,
            e["instant"],
            obs["etat"],
            obs["conscience"],
            z["temperature_local"],
            flush=True,
        )
        if e.get("decision"):
            break
        assert j.c.mission and e["en_route"] and not j.fil and not j.b
        avancer(j, r["pas"])
    assert e.get("decision") and e["decision"]["texte"] == r["etapes"][0]
    j = sauver(j, d / "partie-choix.json", cl)
    r.update(
        pret=True,
        instant=e["instant"],
        apte=e["commandement_disponible"],
        choix=[x["texte"] for x in e["decision"]["choix"]],
    )
    ecrire(f, r)
    sonder(cle)


if __name__ == "__main__":
    poursuivre(sys.argv[1])
