"""Vérification de recette, dans un autre processus, à partir de la sauvegarde reçue du navigateur."""
import sys
from copy import deepcopy
from pathlib import Path

from chantier import horloge as H, spatial3d
from vaisseau.jeu import Jeu

fichier = Path(sys.argv[1])
original = fichier.read_bytes()
jeu = Jeu(fichier)
c = jeu.c
g = c.vie["quarts"]["gens"]["Maud"]
attendus = [
    {"action": "bottes", "porter": True},
    {"action": "bottes", "porter": False},
    {"action": "attacher", "protection": "fauteuil"},
    {"action": "attacher", "protection": "caisson"},
    {"action": "attacher", "protection": ""},
    *({"action": "orienter", "face": list(face)} for face in spatial3d.AXES),
]
ordres = [g["ordre"], *g["file"]]
assert len(ordres) == len(attendus)
for ordre, attendu in zip(ordres, attendus, strict=True):
    assert ordre["quoi"] == "equipement"
    assert all(ordre[k] == v for k, v in attendu.items())
assert H.instant(c) == 21600
assert not c.bord3d.plan.gens["Maud"].bottes
print("Onze intentions vérifiées après reprise à", H.instant(c), flush=True)
# Une normale non axiale doit être refusée sans remplacer le premier ordre.
avant = deepcopy(ordres)
refus = jeu.agir({"type": "homme", "nom": "Maud", "action": "ordonner",
                  "ordre": {"quoi": "equipement", "action": "orienter", "face": [1, 1, 0]}})
assert refus["refus"] and "face" in refus["refus"] and H.instant(c) == 21600
assert avant == [g["ordre"], *g["file"]]
print("Refus", refus["refus"], flush=True)
# Ne considérer comme reçus que les événements que Jeu restitue.
for i in range(11):
    avant = H.instant(c)
    vue = jeu.avancer_secondes(60)
    assert not vue["refus"] and H.instant(c) == avant + 60
    if i == 0:
        assert not c.bord3d.plan.gens["Maud"].bottes
    print(vue["instant"], len(g["file"]), (g["ordre"] or {}).get("action"),
          [e["type"] for e in vue["evenements"] if e.get("qui") == "Maud"], flush=True)
assert not g["file"] and not g["ordre"]
assert fichier.read_bytes() == original
