"""Lecture de recette seule. Ni nomination ni intervention dans la partie."""

from pathlib import Path
from collections import Counter
import json, sys
from vaisseau.jeu import Jeu
from chantier import sante as SA
from departs import ecrire


def controler(k):
    r = {}
    initial = json.loads((Path("local") / k / "partie-quai.json").read_text())[
        "capitaine"
    ]["personne_id"]
    for tag in ("quai", "avant", "choix", "attente"):
        f = Path("local") / k / ("partie-" + tag + ".json")
        if not f.exists():
            continue
        avant = f.read_bytes()
        j = Jeu(f)
        c = j.c
        e = j.etat()
        n = c.capitaine["nom"]
        p = SA.corps(c, n)
        gens = c.vie["quarts"]["gens"]
        s = c.successeur()
        r[tag] = dict(
            instant=e["instant"],
            titulaire_initial=c.capitaine["personne_id"] == initial,
            archive_initiale=any(x["personne_id"] == initial for x in c.anciens),
            anciens=len(c.anciens),
            apte=e["commandement_disponible"],
            decision=bool(e.get("decision")),
            corps=SA.signes(c, n)["etat"],
            decede=p["decede"],
            hors_bord=p.get("hors_bord"),
            cause=p.get("cause"),
            anoxie_minutes=p["anoxie_minutes"],
            constats=[q for q in p["journal"] if q["type"] == "deces"],
            successeur_propose=bool(s),
            etat_successeur=SA.signes(c, s)["etat"] if s and SA.corps(c, s) else None,
            releve_port_possible=c._releve_du_port(),
            au_quart=n in gens,
            personnes_quarts=len(gens),
            personnes_equipage=len(c.equipage),
            etats=dict(
                Counter(SA.signes(c, q)["etat"] for q in c.vie["sante"]["gens"])
            ),
            motifs=dict(
                Counter(
                    q.get("cause")
                    for q in c.vie["sante"]["gens"].values()
                    if q.get("decede")
                )
            ),
        )
        assert e["instant"] == j.etat()["instant"] and f.read_bytes() == avant
        print(
            k,
            tag,
            e["instant"],
            r[tag]["corps"],
            r[tag]["motifs"],
            r[tag]["successeur_propose"],
            len(gens),
            flush=True,
        )
    ecrire(Path("mesures") / ("releve-" + k + ".json"), r)


if __name__ == "__main__":
    for nom in sys.argv[1:]:
        controler(nom)
