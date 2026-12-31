"""Reprendre la même onde en vol, avec et sans calcul spatial sauvegardé."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

from chantier import horloge as H, liaisons as L, registre_spatial as RS
from chantier.carriere import Carriere
from chantier.spatial3d import C
from tests.test_liaisons_salves import PistesEnVol
from vaisseau.jeu import Jeu


def lire(chemin):
    return json.loads(chemin.read_text(encoding="utf-8"))


def ecrire(chemin, valeur):
    chemin.write_text(json.dumps(valeur, ensure_ascii=False, sort_keys=True), encoding="utf-8")


def preparer(dossier):
    c, _, fiche, mesure, emetteur = PistesEnVol().salve_lointaine()
    ident = fiche["id"]
    ancien = dict(fiche["piste"])
    emission = H.instant(c)
    j = Jeu(carriere=Carriere.importer(c.exporter()))
    with patch.object(L, "portee_radio", return_value=3 * C):
        assert j.avancer_secondes(1)["refus"] is None
    reception = RS.projectiles(j.c)[ident]
    assert reception["piste"] == ancien
    assert len(reception["liaison_pistes"]["ondes"]) == 1
    assert j.b is not None and j.b.fin == "rupture"
    ecrire(dossier / "actif.json", j.c.exporter())
    ecrire(dossier / "monde.json", j.c.exporter(avec_activite=False))
    ecrire(dossier / "attendu.json", {
        "id": ident, "avant": ancien, "piste": mesure, "emetteur": emetteur, "emission": emission,
    })
    print(emission, H.instant(j.c), "onde émise, deux sauvegardes avant réception")


def reprendre(dossier, mode):
    donnees = lire(dossier / f"{mode}.json")
    attendu = lire(dossier / "attendu.json")
    j = Jeu(carriere=Carriere.importer(donnees))
    assert (j.b is not None) == (mode == "actif")
    fiche = RS.projectiles(j.c)[attendu["id"]]
    assert fiche["piste"] == attendu["avant"]
    assert len(fiche["liaison_pistes"]["ondes"]) == 1
    with patch.object(L, "portee_radio", return_value=0):
        assert j.avancer_secondes(1)["refus"] is None
        assert fiche["piste"] == attendu["avant"]
        assert "reception_piste" not in fiche
        assert j.avancer_secondes(1)["refus"] is None
    date = attendu["emission"] + 3
    assert H.instant(j.c) == date
    assert fiche["piste"] == attendu["piste"]
    assert not fiche["liaison_pistes"]["ondes"]
    assert fiche["reception_piste"]["instant"] == date
    assert fiche["reception_piste"]["emission"] == attendu["emission"]
    assert fiche["reception_piste"]["emetteur"] == attendu["emetteur"]
    assert j.b is None
    ecrire(dossier / f"reception-{mode}.json", {k: v for k, v in fiche.items() if k != "engagement"})
    print(mode, donnees["version"], date, "réception attestée, transmission coupée après émission")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dossier", type=Path)
    parser.add_argument("mode", choices=("preparer", "actif", "monde"))
    args = parser.parse_args()
    if args.mode == "preparer":
        preparer(args.dossier)
    else:
        reprendre(args.dossier, args.mode)
