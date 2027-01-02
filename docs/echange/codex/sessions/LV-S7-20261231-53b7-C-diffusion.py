"""Contre-épreuve S7 de la livraison d'un fait déjà diffusé ou inédit."""
from copy import deepcopy
import json

from chantier import histoire as H
from chantier.carriere import Carriere
from societe import apprentissage, reseau as R
from societe.catalogue import au


def verifier():
    initial = Carriere("acte").exporter()
    for deja in (False, True):
        for mission in ("libre", "histoire"):
            c = Carriere.importer(deepcopy(initial))
            m, s = c.monde, c.societe
            diffuses = {n["fait"] for n in s["nouvelles"]}
            if deja:
                f = next(f for f in reversed(m["faits"]) if f["type"] in apprentissage.FAITS
                         and f["id"] in diffuses and not f.get("secret"))
            else:
                f = H.ajouter(m, "secours", "ONU", "Mars")
            source = f["id"]
            def pieces(societe):
                return [n for n in societe["nouvelles"] if n["fait"] == source]
            avant = deepcopy(pieces(s))
            assert len(avant) == int(deja)
            effet = {"parole": {"type": "parole", "g": "Mars", "texte": "Récit de contrôle"}}
            etape = {"moment": "arrivee", "texte": "", "choix": [{"texte": "Oui", "effets": effet, "suite": ""}]}
            c.mission = {"contenu": {"id": mission, "fait": source, "titre": "Essai", "de": "Terre",
                                     "vers": "Mars", "indemnite": 0, "etapes": [etape]},
                         "etape": 0, "duree": 0, "jours": 0}
            c.choisir(1)
            assert any(n["type"] == "parole" and source in n["causes"] for n in m["faits"])
            apres = pieces(s)
            if mission == "libre":
                assert apres == avant
            else:
                n, = apres
                assert not avant or avant[0]["id"] == n["id"]
                assert au(s, "Mars")
                assert all(n["recues"][o] == [m["mois"], 95, R.EXACTE, R.BORD]
                           for o in [*au(s, "Mars"), R.BORD])
                assert apres != avant
            reprise = Carriere.importer(json.loads(json.dumps(c.exporter())))
            assert pieces(reprise.societe) == apres
            print(f["type"], source, mission, len(avant), len(apres), "réceptions modifiées", avant != apres)


if __name__ == "__main__":
    verifier()
