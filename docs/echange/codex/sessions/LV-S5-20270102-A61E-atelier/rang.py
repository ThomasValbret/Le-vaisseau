"""L'appareil d'indice 1 devient le premier visible mais reste dr-2."""
from copy import deepcopy
from pathlib import Path
import subprocess
from threading import Thread

from chantier import detours as DT, horloge as H, objets_bord as OB, quarts as Q
from tests.test_entretien_drones import approche, reprendre
from vaisseau.jeu import Jeu
from vaisseau.serveur import creer_serveur

source = approche()
Q.avancer_secondes(source, 60)
c = reprendre(source)
j = Jeu(carriere=c)
c.vie["drones"]["dr-1"]["statut"] = "déployé"
premier = deepcopy(c.vie["drones"]["dr-1"])
second = c.vie["drones"]["dr-2"]
second["plan"]["pieces"][0]["etat"] = 200
second["reserve"] = .125
avant = H.instant(c), OB.nombre(c, "composants"), c.credits
with creer_serveur(jeu=j) as serveur:
    fil = Thread(target=serveur.serve_forever)
    fil.start()
    try:
        subprocess.run(["node", str(Path(__file__).with_suffix(".cjs")), str(serveur.server_port)], check=True)
    finally:
        serveur.shutdown()
        fil.join()
for etat in (c, reprendre(c)):
    assert DT.port_amarrage(etat) == "Lune" and etat.mission
    assert H.instant(etat) == avant[0] and OB.nombre(etat, "composants") == avant[1]
    assert etat.vie["drones"]["dr-1"] == premier
    assert etat.vie["drones"]["dr-2"]["statut"] == "démonté"
    assert etat.vie["drones"]["dr-2"]["plan"]["pieces"][0]["etat"] == 1000
    assert etat.vie["drones"]["dr-2"]["reserve"] == .125
    assert [d["id"] for d in etat.vie["quarts"]["atelier"]["drones"]] == ["dr-1"]
print("Après reprise", H.instant(c), OB.nombre(c, "composants"), c.credits)
