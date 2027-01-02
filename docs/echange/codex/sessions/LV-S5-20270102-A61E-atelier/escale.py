"""Recette Chromium de la table en escale avec la préparation officielle de S2."""
from pathlib import Path
import subprocess
from threading import Thread

from tests.test_entretien_drones import approche, bilan, reprendre
from chantier import detours as DT, horloge as H, objets_bord as OB, quarts as Q
from objets.atelier import modele
from vaisseau.jeu import Jeu
from vaisseau.serveur import creer_serveur


def controles(c, instant, stock, credits, escale):
    assert H.instant(c) == instant and DT.port_amarrage(c) == "Lune" and c.mission
    assert c.vie["solaire"]["escale"] == escale
    assert OB.nombre(c, "composants") == stock == c.bord3d.stock("composants")
    assert c.credits == credits
    d = c.vie["drones"]["dr-1"]
    assert d["plan"]["pieces"][0]["etat"] == 1000 and not d["coups"]
    assert d["reserve"] == modele("eclaireur").drone().reserve
    assert c.vie["quarts"]["atelier"]["drones"][0] == d["plan"]


def essayer(source, refus):
    c = reprendre(source)
    mode = "penurie" if refus else "escale"
    fichier = Path(mode + ".json")
    assert not fichier.exists()
    if refus:
        OB.consommer(c, "composants", OB.nombre(c, "composants") - 3)
        c.bord3d.prendre("composants", .5)
    jeu = Jeu(fichier, carriere=c)
    avant = bilan(c)
    stock = OB.nombre(c, "composants")
    escale = c.vie["solaire"]["escale"]
    with creer_serveur(jeu=jeu) as serveur:
        fil = Thread(target=serveur.serve_forever)
        fil.start()
        try:
            subprocess.run(["node", str(Path(__file__).with_suffix(".cjs")), str(serveur.server_port), mode],
                           check=True)
        finally:
            serveur.shutdown()
            fil.join()
    if refus:
        assert bilan(c) == avant and not fichier.exists()
    else:
        controles(c, avant[0], stock - 3, avant[1], escale)
        controles(Jeu(fichier).c, avant[0], stock - 3, avant[1], escale)
    print(mode, "composants", stock, OB.nombre(c, "composants"), "instant", H.instant(c), flush=True)


if __name__ == "__main__":
    source = approche()
    Q.avancer_secondes(source, 60)
    assert source.mission and DT.port_amarrage(source) == "Lune"
    essayer(source, False)
    essayer(source, True)
