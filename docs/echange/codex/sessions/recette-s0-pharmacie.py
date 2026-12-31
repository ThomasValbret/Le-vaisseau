import json
from contextlib import ExitStack
from types import SimpleNamespace

from chantier import objets_bord as OB
from tests.aide import ancien_vaisseau
from vaisseau.jeu import Jeu

objet = "antalgiques"
prix = OB.PRIX[objet]
with ExitStack() as sorties:
    ancien_vaisseau(SimpleNamespace(addCleanup=sorties.callback))
    jeu = Jeu(accueil=False)
    c = jeu.c
    c.allegeance.update(statut="libre", camp=None)
    c.credits = 2 * prix
    stock = OB.nombre(c, objet)
    credits = c.credits
    demande = {"type": "medical", "action": "acheter", "objet": objet, "nombre": 1}
    invalide = jeu.agir({**demande, "nombre": True})
    assert invalide["refus"] and OB.nombre(c, objet) == stock and c.credits == credits
    etat = jeu.agir(demande)
    print(json.dumps({"refus": etat["refus"], "stock_ajoute": OB.nombre(c, objet) - stock,
                      "credits_debites": credits - c.credits, "prix": prix}, ensure_ascii=False))
