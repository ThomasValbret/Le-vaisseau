"""Raccord S7 avec la commande de sas S2. Carrière temporaire, reprises JSON."""
from copy import deepcopy

from chantier import bord3d, commandement, communications, fautes, flotte, horloge
from chantier import identifiants, prises, quarts, sante
from chantier.carriere import Carriere
from chantier.vaisseau import Interdit
from tests.test_prises_effectives import recus, reprise


def refuser(c, motif, sujet="prendre_detenus", choix="transferer"):
    def garde():
        return deepcopy((c.credits, fautes.etat(c)["detenus"], recus(c), horloge.instant(c)))
    avant = garde()
    try:
        communications.parler(c, "port:Terre", sujet, choix)
    except Interdit as e:
        assert motif in str(e), e
        assert avant == garde()
        print(horloge.instant(c), sujet, "refus", str(e))
    else:
        raise AssertionError("remise indue")


def verifier():
    c = Carriere("0")
    quarts.activer(c)
    bord3d.ouvrir(c)
    sas = (2, 1, 5)
    nom = c.capitaine["nom"]
    origine = horloge.instant(c)
    titulaire, coque, solde = identifiants.personne(c), flotte.coque_bord(c), c.credits

    def ordonner(c, ouvrir):
        quarts.ordonner(c, nom, {"quoi": "porte", "case3d": list(sas), "ouvrir": ouvrir})
        quarts.avancer_secondes(c, 60)
        return reprise(c)

    c = ordonner(c, True)
    # La carrière par jours peut attendre le premier acte pour identifier le bord.
    premier_pas = flotte.coque_bord(c)
    assert premier_pas and (coque is None or coque == premier_pas)
    print("Avant et après le premier pas, coque", coque, premier_pas)
    coque = premier_pas
    assert not c.bord3d.portes[sas]
    refuser(c, "sas")
    quarts.avancer_secondes(c, 60)
    c = reprise(c)
    assert horloge.instant(c) == origine + 120
    assert c.bord3d.portes[sas] and prises.sas(c) is not None
    assert bord3d.case_volume(c, c.vie["quarts"]["gens"][nom]["case"]) == (2, 2, 5)
    assert not fautes.etat(c)["detenus"] and not recus(c)
    # Trois contre-épreuves sur copies distinctes du même état à porte ouverte.
    absent = reprise(c)
    sante.corps(absent, nom)["hors_bord"] = True
    absent = reprise(absent)
    assert not commandement.titulaire_peut_agir(absent)
    refuser(absent, "commandant")
    vacant = reprise(c)
    del vacant.vie["quarts"]["gens"][nom]
    vacant = reprise(vacant)
    assert not sante.corps(vacant, nom).get("hors_bord")
    assert not commandement.titulaire_peut_agir(vacant)
    refuser(vacant, "commandant")
    vol = reprise(c)
    vol.vie["solaire"]["integre"] = True
    refuser(reprise(vol), "quai")

    date = horloge.instant(c)
    assert flotte.coque_bord(c) == coque
    communications.parler(c, "port:Terre", "prendre_detenus", "transferer")
    assert flotte.coque_bord(c) == coque
    c = reprise(c)
    d, = fautes.etat(c)["detenus"]
    entree, = recus(c)
    donnees = entree["donnees"]
    assert (entree["date"], entree["reference"]) == (date, d["entree"])
    assert donnees["personne"] == d["personne_id"] and donnees["destination"] == coque
    assert donnees["lieu"] == "Terre" and donnees["moyen"] == "sas"
    assert donnees["source"] == c.societe["pouvoir"]["ONU"]
    assert identifiants.personne(c) == titulaire and flotte.coque_bord(c) == coque
    print(date, "entrée", d["personne_id"], entree["reference"], coque)
    choix = f"liberer|{d['id']}"
    c = ordonner(c, False)
    assert not c.bord3d.portes[sas]
    refuser(c, "sas", "remettre_detenus", choix)
    assert fautes.etat(c)["detenus"] == [d]
    c = ordonner(c, True)
    assert c.bord3d.portes[sas]
    date = horloge.instant(c)
    communications.parler(c, "port:Terre", "remettre_detenus", choix)
    c = reprise(c)
    assert not fautes.etat(c)["detenus"]
    refuser(c, "parler", "remettre_detenus", choix)
    premier, sortie = recus(reprise(c))
    assert premier == entree and entree["reference"] != sortie["reference"]
    assert sortie["date"] == date and sortie["donnees"]["source"] == coque
    assert sortie["donnees"]["destination"] == d["personne_id"]
    assert c.credits == solde and flotte.coque_bord(c) == coque
    print(date, "sortie", d["personne_id"], sortie["reference"], "solde", solde)


if __name__ == "__main__":
    verifier()
