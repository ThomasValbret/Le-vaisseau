"""Trois processus. Créer sur la base, poursuivre puis relire sur le lot."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from unittest.mock import patch

from chantier import flotte, histoire, horloge, identifiants
from societe import evenements as E, origines as O, reseau
from vaisseau.jeu import Jeu


def commande(j, action, **params):
    r = j.agir(dict(type=action, **params))
    assert not r.get("refus"), r.get("refus")


def ouvrir(nom):
    with patch.object(reseau, "origines", side_effect=AssertionError), patch.object(histoire, "nouveau", side_effect=AssertionError):
        return Jeu(fichier=racine / nom)


def sauver(j, nom):
    fichier = racine / nom
    assert not fichier.exists()
    date = horloge.instant(j.c)
    commande(j, "sauver", fichier=str(fichier))
    assert date == horloge.instant(j.c) and fichier.is_file()
    donnees = json.loads(fichier.read_text())
    assert donnees["monde"] == normaliser(j.c.monde)
    print(nom, date, fichier.stat().st_size, "octets")


def normaliser(x):
    return json.loads(json.dumps(x))


def identites(c):
    return [flotte.coque_bord(c), {n: identifiants.personne(c, n) for n in (c.capitaine["nom"], *c.equipage)}]


def verifier(c):
    s, m = c.societe, c.monde
    fait, = O.institutions(s, m, debut=0, fin=m["mois"], habitat="h234")
    retrait = O.contextes(s, m, debut=0, fin=m["mois"], habitat="h234")[-1]
    ref = c.choisie["occurrence"]
    assert s["habitats"]["h234"]["proprio"] == fait["institution"]
    assert retrait["causes"] == [int(ref["cle"][1:]), fait["fait"]]
    ancienne = E.lire_occurrence(s, m, ref)
    politique = E.lire_occurrence(s, m, fait["occurrence"])
    assert ancienne["etat"] == "caduque" and politique["etat"] == "active"
    assert (politique["evenement"]["pour"], politique["evenement"]["contre"]) == (fait["institution"], fait["origine"])
    avant = deepcopy(c.exporter())
    assert E.resoudre_contrat(s, m, c.choisie, True) is None
    assert avant == c.exporter()
    print("Actes", retrait["causes"], retrait["fait"], fait["origine"], fait["institution"], fait["occurrence"], politique["limite"])
    return normaliser([identites(c), horloge.instant(c), c.monde, c.societe, c.choisie, ancienne, politique])


def initialiser():
    j = Jeu(graine="pallas")
    c = j.c
    flotte.assurer_coque(c)
    commande(j, "ligne", ligne="recruter machines 1")
    ref = O.demande_reemploi(c.societe, c.monde, "h234")["occurrence"]
    i = next(i for i, o in enumerate(c.offres(), 1) if o.get("occurrence") == ref)
    commande(j, "ligne", ligne=f"accepter {i}")
    assert c.choisie["occurrence"] == ref
    print(c.choisie["titre"], ref, identites(c))
    return j


racine, phase = Path(sys.argv[1]), sys.argv[2]
if phase == "base":
    j = initialiser()
    sauver(j, "avant.json")
    (racine / "initial.json").write_text(json.dumps([identites(j.c), j.c.monde, j.c.societe, j.c.choisie]))
elif phase in ("continu", "reprise"):
    j = initialiser() if phase == "continu" else ouvrir("avant.json")
    c = j.c
    assert normaliser([identites(c), c.monde, c.societe, c.choisie]) == json.loads((racine / "initial.json").read_text())
    avant, ids, contrat = horloge.instant(c), identites(c), deepcopy(c.choisie)
    c.societe["habitats"]["h234"]["autonomie"] = 100  # revendication préparée
    c.passer(histoire.MOIS)
    assert horloge.instant(c) == avant + 30 * horloge.JOUR and c.choisie == contrat and identites(c) == ids
    resultat = verifier(c)
    if phase == "continu":
        (racine / "temoin.json").write_text(json.dumps(resultat))
    else:
        assert resultat == json.loads((racine / "temoin.json").read_text())
        sauver(j, "apres.json")
elif phase == "relire":
    j = ouvrir("apres.json")
    assert verifier(j.c) == json.loads((racine / "temoin.json").read_text())
    print("Concordance des deux reprises et du continu")
