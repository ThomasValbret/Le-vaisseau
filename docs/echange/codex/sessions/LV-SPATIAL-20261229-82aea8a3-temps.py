"""Banc S2 hors jeu. Lancer depuis la racine à tester avec PYTHONPATH=$PWD."""
import hashlib
import json
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from math import dist
from time import perf_counter

from chantier import horloge as H
from tests.test_stabilisation_quai import reprendre
from tests.test_trajets import partir
from vaisseau.jeu import Jeu


def point(c):
    vol = c.bord3d.vol
    solaire = c.vie["solaire"]
    instant = H.instant(c)
    if abs((solaire["jour0"] - 1) * H.JOUR + solaire["secondes"] - instant) > 1e-5:
        raise AssertionError("Décalage entre calendrier et trajectoire")
    return dict(instant=instant, solaire=solaire["secondes"], eta=solaire.get("arrivee"),
                position=vol.position, vitesse=vol.vitesse, rotation=vol.omega,
                centre=vol.centre_masse, ergols=dict(vol.ergols))


def jouer(jeu, duree):
    avant = H.instant(jeu.c)
    debut = perf_counter()
    etat = jeu.agir(dict(type="temps", secondes=duree))
    cout = perf_counter() - debut
    avance = etat["avance"]
    mesure = point(jeu.c)
    print(json.dumps(dict(**mesure, **avance, traitement_s=cout,
                          motifs=[e["type"] for e in etat["evenements"] if e.get("pause")])))
    if (avance != dict(demandees=duree, jouees=duree, restantes=0)
            or avant + duree != etat["instant"] or etat["instant"] != mesure["instant"]):
        raise AssertionError("Avance incomplète ou discordante, ne pas rejouer le solde")
    return mesure


def comparer(source, total, coupe):
    def parcours(tranches, reprise=False):
        jeu = Jeu(carriere=reprendre(source))
        for i, dt in enumerate(tranches):
            if i and reprise:
                jeu = Jeu(carriere=reprendre(jeu.c))
            fin = jouer(jeu, dt)
        observations = {(r["coque"], r["observateur_id"], cle): r["date"]
                        for vues in jeu.c.vie.get("observations_bord", {}).values()
                        for cle, r in vues.items()}
        return fin, observations

    reference, vues = parcours([total])
    for reprise in (False, True):
        fin, suite = parcours([coupe, total - coupe], reprise)
        ecarts = {k: dist(reference[k], fin[k]) for k in ("position", "vitesse", "rotation", "centre")}
        gaz = fin["ergols"]["gaz"] - reference["ergols"]["gaz"]
        print(json.dumps(dict(total=total, coupe=coupe, reprise=reprise, ecarts=ecarts,
                              gaz_kg=gaz, cles_exclusives=len(vues.keys() ^ suite.keys()),
                              dates_case=[(cle[1], vues[cle], suite[cle])
                                           for cle in sorted(vues.keys() & suite.keys())
                                           if cle[2] == "10,2,1" and vues[cle] != suite[cle]],
                              dates_distinctes=sum(vues[k] != suite[k] for k in vues.keys() & suite.keys()))))


def depart(tranches):
    print(json.dumps(dict(preparation=tranches)))
    jeu = Jeu(graine="parole")
    for action in (dict(type="homme", action="planifier", noms=["Maud"], tache="menage",
                        jour=1, minute=360, duree=60), dict(type="ligne", ligne="partir")):
        refus = jeu.agir(action)["refus"]
        if refus:
            raise AssertionError(refus)
    for dt in tranches:
        jouer(jeu, dt)
    with TemporaryDirectory() as dossier:
        fichier = Path(dossier) / "avant.json"
        refus = jeu.agir(dict(type="sauver", fichier=str(fichier)))["refus"]
        if refus:
            raise AssertionError(refus)
        print(json.dumps(dict(sha256=hashlib.sha256(fichier.read_bytes()).hexdigest())))
        return Jeu(fichier).c


if __name__ == "__main__":
    options = ArgumentParser(description=__doc__)
    options.add_argument("--cas", choices=("court", "7", "2212", "tous"), default="tous")
    cas = options.parse_args().cas
    if cas in ("court", "tous"):
        comparer(partir("garant"), 60, 1)
    if cas in ("7", "tous"):
        comparer(depart([7]), 43200, 21600)
    if cas in ("2212", "tous"):
        comparer(depart([2, 2, 1, 2]), 43200, 21600)
