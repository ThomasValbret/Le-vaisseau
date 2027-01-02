"""Rejeu S7 depuis une carrière neuve sans édition de la partie."""
from pathlib import Path
import sys
from chantier import horloge as H, detours as DT, bord3d as B3, identifiants as IDS
from vaisseau.jeu import Jeu


def agir(j, type_, **d):
    r = j.agir(dict(type=type_, **d))
    assert not r.get("refus"), r.get("refus")
    return r


def voyage(nom):
    assert not nom.exists()
    j = Jeu(graine="parole")
    agir(j, "homme", action="planifier", noms=["Maud"], tache="reacteur", minute=360, duree=60)
    agir(j, "homme", action="designation", nom="Idriss", poste="manoeuvre", periode="permanent")
    agir(j, "ligne", ligne="partir")
    assert H.instant(j.c) == 21600
    for pas in [1801] + [86400] * 24:
        r = agir(j, "temps", secondes=pas)
        print(H.instant(j.c), j.c.lieu, j.c.credits, r["avance"], DT.port_amarrage(j.c))
        if r.get("decision"):
            print(r["decision"]["choix"][0]["texte"])
            assert "1 312" in r["decision"]["choix"][0]["texte"] and B3.au_port(j.c)
            agir(j, "sauver", fichier=str(nom))
            return
    raise AssertionError("pas de décision")


def etat(c):
    return H.instant(c), c.lieu, c.credits, c.service, c.drapeaux, DT.port_amarrage(c)


def verifier(j, phase):
    c = j.c
    print(phase, etat(c))
    t, lieu, credits, service, drapeaux, _ = etat(c)
    if phase in ("arrivee", "choix", "pause"):
        assert t == (840599 if phase == "pause" else 833400)
        assert (credits, service, drapeaux) == (1250, 0, [])
        assert c.mission["contenu"]["id"] == "premiere_parole"
        if phase == "arrivee":
            assert c.etape() and B3.au_port(c)
        else:
            assert c.etape() is None
            acte = c.mission["lecture_pallas"]
            assert (acte["lecteur"], acte["debut"]) == (IDS.personne(c), 833400)
    else:
        assert t == (840601 if phase == "suite" else 840600)
        assert c.mission is None
        assert (lieu, credits, service, drapeaux) == ("Lune", 1850, 12, ["parole_tenue"])


def rejouer(mode, entree, sortie=None):
    assert entree.is_file()
    j = Jeu(fichier=entree)
    if mode in ("debut", "continu"):
        verifier(j, "arrivee")
        agir(j, "ligne", ligne="1")
        verifier(j, "choix")
        agir(j, "temps", secondes=7199)
        verifier(j, "pause")
    if mode in ("fin", "continu"):
        verifier(j, "pause")
        agir(j, "temps", secondes=1)
        verifier(j, "fin")
    if mode in ("suite", "continu"):
        verifier(j, "fin")
        agir(j, "temps", secondes=1)
        verifier(j, "suite")
    if mode in ("debut", "fin"):
        assert not sortie.exists()
        agir(j, "sauver", fichier=str(sortie))
        assert sortie.is_file()
    assert mode in ("debut", "fin", "suite", "continu")


if __name__ == "__main__":
    if sys.argv[1] == "voyage":
        voyage(Path(sys.argv[2]))
    else:
        rejouer(sys.argv[1], *map(Path, sys.argv[2:]))
