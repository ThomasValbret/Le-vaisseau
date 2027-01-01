"""Trois branches depuis le même départ ordinaire. Chaque reprise relit le fichier du jeu."""

import json
import os
import shutil
import sys
import time
from pathlib import Path

from vaisseau.jeu import Jeu

f = Path("partie-fret.json")
t0 = time.monotonic()
i = int(sys.argv[1])
if i:
    f = Path(f"partie-fret-{i}.json")
    shutil.copy("partie-fret.json", f)
j = Jeu(f, graine="2")


def action(**d):
    e = j.agir(d)
    assert not e["refus"], e["refus"]
    return e


def note(e):
    c = j.c
    print(
        json.dumps(
            dict(
                pid=os.getpid(),
                t=round(time.monotonic() - t0, 1),
                instant=e["instant"],
                decision=bool(e.get("decision")),
                vol=e["en_route"],
                lieu=e["lieu"],
                argent=c.credits,
                service=c.service,
                courriers=c.courriers,
                contact=c.contacts,
                confiance={k: v["confiance"] for k, v in c.equipage.items()},
                journal=c.journal[-4:],
                avance=e.get("avance"),
            ),
            ensure_ascii=False,
        ),
        flush=True,
    )


if not i:
    assert j.etat()["port"]["missions"][10]["titre"] == "Fret urgent"
    action(type="ligne", ligne="accepter 11")
    e = action(type="ligne", ligne="partir")
else:
    e = j.etat()
    assert e.get("decision")
    note(e)
    print(json.dumps(e["decision"]["choix"][i - 1], ensure_ascii=False), flush=True)
    e = action(type="ligne", ligne=str(i))
note(e)
for _ in range(50):
    if not j.c.mission or e.get("decision"):
        break
    assert e["en_route"] and not j.fil and not j.b
    avant = e["instant"]
    e = action(type="temps", secondes=86400)
    a = e["avance"]
    assert a["jouees"] + a["restantes"] == 86400 and a["jouees"] == e["instant"] - avant
    note(e)
assert (e.get("decision") and i == 0) or (i and not j.c.mission and j.c.courriers == 1 and j.c.lieu == "Lune")
action(type="sauver")
c = j.c
j = Jeu(f)
note(j.etat())
for k in ("courriers", "lieu", "service", "credits", "contacts", "relations", "journal", "drapeaux", "quetes"):
    assert getattr(c, k) == getattr(j.c, k), k
