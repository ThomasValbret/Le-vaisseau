"""Comparer l'enregistrement avant et après acceptation de la répartition."""
import json
from pathlib import Path
import sys


def lire(nom):
    return json.loads(Path(nom).read_text(encoding="utf-8"))


def verifier(avant, apres):
    assert avant["equipage"].keys() == apres["equipage"].keys()
    noms = set(apres["equipage"])
    a, b = avant["vie"], apres["vie"]
    # Le second reçoit les tâches de fond. Les créneaux réservés restent
    # rattachés à leurs titulaires, y compris les deux entrées du même exercice.
    def planning(vie):
        return {nom: g["planning"] for nom, g in vie["quarts"]["gens"].items()
                if g.get("planning")}

    plan = planning(a)
    assert plan and planning(b) == plan
    assert a["quarts"]["veille_postes"] == b["quarts"]["veille_postes"]
    assert a["quarts"]["minute"] == b["quarts"]["minute"]
    assert a["horloge"] == b["horloge"]
    print(sum(map(len, plan.values())), "créneaux individuels conservés")
    notices = b["journal_recu"]
    indice = len(a["journal_recu"])
    assert notices[:indice] == a["journal_recu"]
    recus = {(r["source"], action) for r in notices[indice:] for action in ("horaire", "affecter")
             if r["type"] == "ordre" and r["texte"].endswith(action + ".")}
    en_route = set()
    for nom in noms:
        g = b["quarts"]["gens"][nom]
        deja = a["quarts"]["gens"][nom]["messages"]
        for message in g["messages"][len(deja):]:
            ordre = message["ordre"]
            if ordre["quoi"] == "consigne":
                en_route.add((nom, ordre["action"]))
        if (nom, "horaire") in recus:
            assert g["fixe"] and g["quart"]
        if (nom, "affecter") in recus:
            assert isinstance(g["taches"], list)
    demandes = {(nom, acte) for nom in noms for acte in ("horaire", "affecter")}
    print(len(noms), "destinataires", len(recus), "accusés", len(en_route), "en transit")
    assert recus.isdisjoint(en_route)
    assert demandes == recus | en_route


if __name__ == "__main__":
    verifier(lire(sys.argv[1]), lire(sys.argv[2]))
