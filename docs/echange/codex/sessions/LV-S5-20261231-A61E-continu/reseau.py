"""Lecture de recette après reprise. Compare chaque machine à la projection du simulateur de bord."""

import sys, json
from collections import Counter
from pathlib import Path
from chantier import climat as CL, sante as SA
from vaisseau.jeu import Jeu


def releve(j):
    e = j.etat()
    c = j.c
    n = c.capitaine["nom"]
    s = c.bord3d
    lieu = CL._lieux(c)
    compartiment = lieu.ou.get(tuple(c.vie["quarts"]["gens"][n]["case"]))
    p = SA.corps(c, n)

    def type_machine(m):
        return m.objet.type

    def ligne(m):
        cell = s.plan.cases[m.case]
        return dict(
            case=m.case,
            uid=m.uid,
            etat=m.objet.etat,
            motif=m.motif,
            service=m.service,
            actif=m.objet.actif,
            face=m.objet.face,
            accessible=cell.accessible,
            raison=s._compatible(m),
            energie=m.fiche.get("energie"),
            gravite=s._pesanteur(m.case),
        )

    ms = list(s.machines.values())
    cause = Counter((str(type_machine(m)), m.motif) for m in ms)
    return dict(
        instant=e["instant"],
        reseau=s.reseau,
        climat=c.vie.get("climat", {}).get("vu"),
        reseaux={f"{a} {b}": v for (a, b), v in sorted(cause.items())},
        puissance=[ligne(m) for m in ms if m.fiche.get("energie", 0) > 0],
        compartiment=compartiment,
        temperature_local=CL.temperatures(c).get(compartiment),
        temperature_centrale=p.get("temperature_centrale"),
        conscience=SA._capacites(p)["conscience"],
        oxygene=p.get("o2_cellulaire"),
        condition=SA.signes(c, n)["etat"],
        titre=c.modele,
    )


if __name__ == "__main__":
    for nom in sys.argv[1:]:
        d = Path("local") / nom
        r = {}
        for tag in ("quai", "vol", "avant", "choix", "attente"):
            chemin = d / ("partie-" + tag + ".json")
            if not chemin.exists():
                continue
            j = Jeu(chemin)
            r[tag] = releve(j)
            if tag == "vol":
                for i in [20, 580, 3000]:
                    x = j.agir(dict(type="temps", secondes=i))
                    assert not x["refus"], x["refus"]
                    r["pas-" + str(i)] = releve(j)
        dest = Path("reseau")
        dest.mkdir(exist_ok=True)
        (dest / (nom + ".json")).write_text(
            json.dumps(r, indent=1, ensure_ascii=False) + "\n"
        )
        for tag, x in r.items():
            print(
                nom,
                tag,
                x["instant"],
                x["reseau"]["production"],
                x["reseau"]["servie"],
                x["temperature_local"],
                x["temperature_centrale"],
                next(iter(x["puissance"]), {}).get("motif"),
                flush=True,
            )
