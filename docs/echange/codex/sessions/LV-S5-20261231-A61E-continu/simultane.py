"""Comparer les deux patrouilleurs, à la même seconde du monde, sans prendre la décision."""

from pathlib import Path
from tempfile import TemporaryDirectory
from departs import Jeu, sauver, avancer, ecrire
from longs import diagnostic
from reseau import releve
from chantier import aptitudes as AP, sante as SA

if __name__ == "__main__":
    r = {}
    for tag, b in [("origine", Path(".")), ("sangles", Path("options"))]:
        j = Jeu(b / "local/assaut-0/partie-choix.json")
        e = j.etat()
        pas = []
        if e["instant"] < 799200:
            avancer(j, pas, 799200 - e["instant"])
        with TemporaryDirectory(dir="local") as td:
            j = sauver(
                j, Path(td) / "partie-contre.json", j.c.mission["contenu"]["client"]
            )
        y = j.etat()
        assert (
            y["instant"] == 799200
            and y.get("decision")
            and y["decision"]["texte"] == e["decision"]["texte"]
        )
        c = j.c
        p = diagnostic(j, y)
        s = c.bord3d
        lieu = s.plan.gens[c.capitaine["nom"]].case
        z = c.successeur()
        coef = {
            act: sum(
                AP.facteur(c, q, act) > 0
                for q in c.equipage
                if q in c.vie["quarts"]["gens"]
            )
            for act in ["porter", "soigner", "pilotage", "radio"]
        }
        r[tag] = dict(
            debut=e["instant"],
            instant=y["instant"],
            pas=pas,
            diagnostic=p,
            decision_conservee=e["decision"] == y["decision"],
            dossier_visible=bool(j.vue_medicale()),
            temperature=releve(j)["temperature_local"],
            O2=s.o2(lieu),
            CO2=s.co2(lieu),
            etat_successeur=SA.signes(c, z)["etat"] if z else None,
            aptitudes=coef,
            production=s.reseau["production"],
            service=s.reseau["servie"],
        )
        print(
            tag,
            y["instant"],
            p["etat"],
            p["effectifs"],
            r[tag]["etat_successeur"],
            r[tag]["CO2"],
            coef,
            flush=True,
        )
    ecrire(Path("mesures/simultane.json"), r)
