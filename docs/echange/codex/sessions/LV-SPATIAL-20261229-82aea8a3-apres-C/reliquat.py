from pathlib import Path
from tempfile import TemporaryDirectory
from chantier import horloge as H, quarts as Q, organisation as O
from tests.test_stabilisation_quai import reprendre
from vaisseau.jeu import Jeu
import os,shutil
with TemporaryDirectory() as d:
    j=Jeu(shutil.copyfile(Path(os.environ["D"])/"lune.json",Path(d)/"input"))
    c=j.c
    print(H.instant(c), c.vie["quarts"]["minute"])
    g=c.vie["quarts"]["gens"]["Maud"]
    print("origine",g['case'],g['chemin'],g.get("reste_marche"))
    O.planifier(c,dict(noms=["Maud"], tache="menage", minute=c.vie["quarts"]["minute"],jour=c.jour,duree=60))
    for n in [1,29,30]:
        Q.avancer_secondes(c,n,pas=10,attendre_decision=False)
        print(H.instant(c), g['case'],len(g["trace"]), g.get("reste_marche"),g.get("fait"))
