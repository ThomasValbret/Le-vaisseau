"""Reprend un drone déployé après reddition ou défaite dans un autre processus."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from tests.test_drones_monde import DronesMonde


lecteur = '''
import json
from pathlib import Path
import sys
from chantier import horloge as H, drones_monde as DM
from vaisseau.jeu import Jeu
sauvegarde, preuve, cas = map(Path, sys.argv[1:])
attendu = json.loads(preuve.read_text())
jeu = Jeu(sauvegarde)
drone = jeu.c.vie["drones"][attendu["id"]]
assert all(drone[k] == attendu[k] for k in ("id", "mission", "reserve", "statut"))
instant = H.instant(jeu.c)
assert instant == attendu["instant_vol"]
position, vitesse = DM.position(jeu.c, drone, instant + 1)
assert jeu.avancer_secondes(1)["refus"] is None
assert jeu.b is None
assert H.instant(jeu.c) == drone["instant_vol"] == instant + 1
assert drone["position"] == list(position) and drone["vitesse"] == list(vitesse)
assert all(drone[k] == attendu[k] for k in ("id", "mission", "reserve", "statut"))
print(f"{cas} : reprise interprocessus de {instant} à {H.instant(jeu.c)} pour {drone['id']}")
'''

with TemporaryDirectory() as dossier:
    for cas in ("reddition", "defaite"):
        jeu, bataille, groupe, drone = DronesMonde().situation()
        if cas == "reddition":
            bataille.rendre()
            assert jeu.agir({"type": "bataille", "action": "quitter"})["refus"] is None
        else:
            for module in ("reacteur", "passerelle"):
                bataille._porter_module(module, 1000, "Essai de défaite interprocessus")
            assert jeu.avancer_secondes(1)["refus"] is None and bataille.fin == "perdu"
        assert drone["statut"] == "déployé" and drone["vol_autonome"]
        sauvegarde = Path(dossier) / (cas + ".json")
        preuve = Path(dossier) / (cas + "-preuve.json")
        assert jeu.agir({"type": "sauver", "fichier": str(sauvegarde)})["refus"] is None
        preuve.write_text(json.dumps({k: drone[k] for k in ("id", "mission", "reserve", "statut", "instant_vol")}))
        subprocess.run([sys.executable, "-c", lecteur, str(sauvegarde), str(preuve), cas], check=True)
