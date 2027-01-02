"""Recette S6 du Playtest C. Depuis la racine de la composition, avec PYTHONPATH=."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from chantier import objets_bord
from objets.industrie import prevoir_bord, prevoir_rangement
from technologies.bord import COMPRISE
from vaisseau.jeu import Jeu


def verifier():
    ident = "presse_reprise"
    with TemporaryDirectory() as dossier:
        chemin = Path(dossier) / "atelier.json"
        jeu = Jeu(chemin, graine="parole")
        c = jeu.c
        assert ident not in c.vaisseau.amenagements
        assert not any(x["id"] == ident for x in jeu.etat()["port"]["amenagements"]["choix"])
        # Préconditions de banc uniquement. Le scénario ne fournit ni argent ni savoir.
        c.credits = 100000
        for technique in ("tri_alliages", "matricage_froid"):
            c.bord._savoir(technique, COMPRISE, ["Maud"])
        offre = next(x for x in jeu.etat()["port"]["amenagements"]["choix"] if x["id"] == ident)
        assert not offre["refus"]
        technique = offre["technique"]
        assert technique["dimensions_cm"] == [100, 60, 80]
        assert not {"stock", "etat", "lots"}.intersection(technique)
        assert technique["cycle"]["composants"] == 17
        avant = c.credits
        jeu.agir({"type": "ligne", "ligne": "amenager " + ident})
        assert c.credits < avant and ident in c.vaisseau.amenagements
        fiche = deepcopy(c.vaisseau.fiches_amenagements[ident])
        case = next(k for k, tuile in c.vaisseau.tuiles() if tuile["type"] == "atelier")
        objets_bord.poser(c, "ferraille", 1, case)
        jeu.agir({"type": "sauver"})
        assert chemin.is_file()
        reprise = Jeu(chemin)
        assert reprise.c.vaisseau.fiches_amenagements[ident] == fiche
        pose = next(x for x in reprise.etat()["port"]["amenagements"]["bord"] if x["id"] == ident)
        assert pose["technique"] == technique and pose["effet"] == offre["effet"]
        etat = deepcopy(reprise.c.exporter())
        devis = prevoir_bord(reprise.c, ferraille=1, kwh=12, heures=4)
        for sec, bac, lots in ((50, 7, 0), (51, 5, 0), (51, 6, 1)):
            places = prevoir_rangement(devis, place_composants_l=sec, place_residus_l=bac)
            assert places["lots"] == lots
            print(sec, bac, places["sorties"])
        assert places["sorties"] == {"composants": 17, "chutes_triees": 6}
        assert reprise.c.exporter() == etat
        reprise.agir({"type": "ligne", "ligne": "debarrasser " + ident})
        assert ident not in reprise.c.vaisseau.amenagements
        assert ident not in reprise.c.vaisseau.fiches_amenagements
        print("Installation, reprise, devis et retrait vérifiés. Prix affiché", offre["prix"])


if __name__ == "__main__":
    verifier()
