"""Depuis le dernier contrôle positif sauvegardé, faire la même demande, sans action de santé."""

import sys
import json
from pathlib import Path
from longs import diagnostic, Jeu
from departs import avancer, ecrire
from reseau import releve

if __name__ == "__main__":
    for k in sys.argv[1:]:
        dossier = Path("local") / k
        attendu = json.loads((Path("mesures") / (k + ".json")).read_text())[
            "observations"
        ]
        i = next(i for i, o in enumerate(attendu) if not o["apte"])
        j = Jeu(dossier / "partie-avant.json")
        r = dict(cle=k, pas=[], avant=releve(j))
        assert (
            r["avant"]["instant"] == attendu[i - 1]["instant"]
            and j.commandement_disponible
        )
        e = avancer(j, r["pas"])
        r.update(apres=releve(j), diagnostic=diagnostic(j, e))
        r["ecarts"] = [
            k for k, val in attendu[i].items() if r["diagnostic"].get(k) != val
        ]
        ecrire(Path("mesures") / ("bascule-" + k + ".json"), r)
        assert (
            e["instant"] == attendu[i]["instant"] and not e["commandement_disponible"]
        )
        print(
            k,
            r["apres"]["instant"],
            r["apres"]["temperature_local"],
            r["apres"]["temperature_centrale"],
            r["apres"]["conscience"],
            r["ecarts"],
            flush=True,
        )
