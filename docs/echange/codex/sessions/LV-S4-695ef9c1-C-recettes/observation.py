"""Relever la première indisponibilité sur deux trajets. Lecture QA sans effet sur la simulation."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import commandement as COM
from chantier import sante as SA

from navigation import Jeu, preparer


def observer(k):
    j = Jeu(carriere=preparer(k))
    r = dict(type=k, graine=j.c.graine, modele=j.c.modele, observations=[])
    fichier = Path("disponibilite-" + k + ".json")

    def agir(**d):
        e = j.agir(d)
        assert not e["refus"], e["refus"]
        return e

    def observer_etat(e):
        c = j.c
        titulaire = c.capitaine["nom"]
        assert e["commandement_disponible"] == COM.titulaire_peut_agir(c)
        corps = SA.corps(c, titulaire)
        r["observations"].append(
            dict(
                instant=e["instant"],
                disponible=e["commandement_disponible"],
                decision=bool(e.get("decision")),
                affecte=titulaire in c.vie["quarts"]["gens"],
                absent=titulaire in c.perso["absents"],
                hors_bord=bool(corps.get("hors_bord")) if corps is not None else None,
                etat=SA.signes(c, titulaire)["etat"] if corps is not None else None,
            )
        )
        fichier.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
        print(k, r["observations"][-1], flush=True)
        gens=c.vie["quarts"]["gens"]
        with open(k+"-mesures.jsonl","a") as out:
            print(json.dumps(dict(t=e["instant"],nom=titulaire,p=corps,g=gens.get(titulaire),equipage=gens,clefs=list(c.vie),dernier=c.journal[-4:],bord={x:c.vie.get(x) for x in ["secours","soins","medecine_bord","infirmerie","eau","vivres","besoins","releve"]}),default=str),file=out)


    with TemporaryDirectory() as td:

        def reprendre():
            nonlocal j
            a = j.etat()
            f = Path(td) / (
                "partie-"
                + str(a["instant"])
                + "-"
                + str(len(r["observations"]))
                + ".json"
            )
            agir(type="sauver", fichier=str(f))
            if not a["commandement_disponible"]:
                Path(k+"-reprise.json").write_bytes(f.read_bytes())
            j = Jeu(f)
            e = j.etat()
            for cle in ["instant", "decision", "commandement_disponible", "en_route"]:
                assert a.get(cle) == e.get(cle)
            return e

        reprendre()
        agir(type="ligne", ligne="partir")
        e = reprendre()
        debut = e["instant"]
        observer_etat(e)
        while (
            e["instant"] - debut < 25 * 86400
            and not e.get("decision")
            and e["commandement_disponible"]
        ):
            n = min(86400, 25 * 86400 - (e["instant"] - debut))
            avant = e["instant"]
            e = agir(type="temps", secondes=n)
            a = e["avance"]
            assert a["jouees"] > 0 and a["jouees"] + a["restantes"] == n
            assert e["instant"] == avant + a["jouees"]
            observer_etat(e)
        e = reprendre()
        r["reprise"] = True
        observer_etat(e)
        assert r["observations"][-2] == r["observations"][-1]


if __name__ == "__main__":
    observer(sys.argv[1])
