"""Contrôle hors interface, nouvelle instance après le parcours commandes.cjs."""
import json
from pathlib import Path

from chantier import horloge as H
from vaisseau.jeu import Jeu


def convocations(vie):
    return [ordre for membre in vie["quarts"]["gens"].values()
            if (ordre := membre.get("ordre")) and ordre.get("rapport") == "machines"]


def verifier_vol(vie, instant):
    vol = vie["solaire"]
    assert abs((vol["jour0"] - 1) * H.JOUR + vol["secondes"] - instant) < 1e-5
    return vol["secondes"]


journal = [json.loads(l) for l in Path("traitements.jsonl").read_text().splitlines()]
brut = json.loads(Path("nav.json").read_text(encoding="utf-8"))
instant = (brut["jour"]-1)*H.JOUR + 60*brut["vie"]["quarts"]["minute"] + brut["vie"]["horloge"]["seconde"]
assert [t["type"] for t in journal].count("sauver") == 1
assert journal[-1]["type"] == "sauver" and not journal[-1]["refus"]
assert journal[-1]["apres"] == instant
assert sum(t["action"] == "rapport" and t["convocation"] for t in journal) == 1
for t in journal:
    if a := t["avance"]:
        assert a["jouees"] == t["apres"] - t["avant"]
        assert a["jouees"] + a["restantes"] == a["demandees"]
assert instant - 21600 == sum(t["avance"]["jouees"] for t in journal if t["avance"])
vol = verifier_vol(brut["vie"], instant)
jeu = Jeu("nav.json")
vue = jeu.etat()
assert vue["mission"]["titre"] == "Première parole"
assert vue["instant"] == H.instant(jeu.c) == instant
assert verifier_vol(jeu.c.vie, instant) == vol
assert convocations(brut["vie"]) == convocations(jeu.c.vie)
rapport = vue["rapports_bord"]["machines"]
assert len(convocations(jeu.c.vie)) == 1 and rapport["statut"] == "inconnu", (
    "Dans ce départ à la première minute, convocation en cours attendue. "
    "Pour une autre durée, vérifier si le rapport a réellement été reçu.")
print(json.dumps(dict(instant=instant, secondes_vol=vol, convocations=1,
                      machines=rapport["statut"], prevision=vue["organisation"].get("arrivee"))))
