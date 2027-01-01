"""Contrôles de développement hors des écrans du joueur. Exécuter avec S7 pour --s7."""
import json
from argparse import ArgumentParser
from copy import deepcopy

from chantier import dossiers, histoire, horloge, interface, personnes, personnalites
from chantier import receptions_evenements as receptions, temoignages
from chantier.carriere import Carriere


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def episodes(fiche, ref):
    return [s for _, s in personnalites.souvenirs(fiche) if s["source"]["reference"] == ref]


def deux_promotions():
    c = Carriere(10)
    lectures = {}
    for nom in ("Pavel", "Lin"):
        f = c.equipage[nom]
        s, = episodes(f, "monde:3")
        assert s["genre"] == "etudie"
        assert s["source"]["extrait"] == histoire.texte(c.monde, histoire.fait(c.monde, 3))
        assert s["lecture"] not in interface.ecran_dossier(c, nom)
        lectures[nom] = s["lecture"]
        print(nom, f["personne_id"], f["naissance"], f["specialite"],
              dossiers.promotion(c, nom, f), s["source"]["reference"], s["texte"], s["lecture"])
    assert lectures["Pavel"] != lectures["Lin"]
    assert not episodes(c.equipage["Maud"], "monde:3")
    assert not temoignages.documents_prives(c, "confidences")
    # Fenêtre du témoin déterministe. Aucun délai ajouté dans le jeu.
    for jour in range(1, 62, personnes.CONVOCATION):
        if jour > 1:
            c.passer(personnes.CONVOCATION)
        assert c.jour == jour
        entretien = interface.executer(c, "convoquer Lin")[1]
        if lectures["Lin"] in entretien:
            break
    assert lectures["Lin"] in entretien and lectures["Pavel"] not in entretien
    avant = temoignages.documents_prives(c, "confidences")
    doc, = [d for d in avant if lectures["Lin"] in d["donnees"]["texte"]]
    assert doc["date"] == horloge.instant(c)
    assert doc["donnees"]["source"] == "Lin"
    assert lectures["Lin"] in interface.ecran_dossier(c, "Lin")
    assert temoignages.documents_prives(c, "confidences") == avant
    print("Entretien", c.jour, doc["reference"], doc["date"], entretien)
    c.succeder("Tomas", "relève de contrôle")
    r = reprendre(c)
    assert lectures["Lin"] not in interface.ecran_dossier(r, "Lin")
    assert episodes(r.equipage["Lin"], "monde:3")[0]["lecture"] == lectures["Lin"]


def signatures(graine, habitat, numero):
    from societe import ames, origines
    c = Carriere(graine)
    accord, suite = origines.contextes(c.societe, c.monde, debut=136, fin=137, habitat=habitat)
    assert accord["fait"] == numero and numero in suite["causes"]
    assert len(set(accord["signataires"])) == 2 and not suite["signataires"]
    assert not receptions.versions_recues(c, fait=numero)
    for signature in accord["signatures"]:
        ident = signature["personne"]
        p = c.societe["ames"][ident]
        assert ames.age(p, 136) >= 0 and p["nom"] == signature["nom"]
        assert any(m == 136 and f"[{numero}]" in t for m, t in p["vecu"])
        print(graine, accord["reference"], signature, ames.age(p, 136), p["directions"])
        commande = "personnalite " + ident
        avant = interface.executer(c, commande)[1]
        assert p["nom"] in avant and f"[{numero}]" not in avant
        vecu = deepcopy(p["vecu"])
        # Marqueurs de rétention injectés en mémoire pour l'essai, hors du récit généré.
        for i in range(7):
            ames.vivre(p, c.monde["mois"], f"test privé {i}")
        assert interface.executer(c, commande)[1] == avant
        assert p["vecu"] == vecu + [[c.monde["mois"], f"test privé {i}"] for i in range(7)]
        assert reprendre(c).societe["ames"][ident]["vecu"] == p["vecu"]


def brevet():
    from societe import origines
    c = Carriere("famille-test")
    accord, travaux = origines.contextes(c.societe, c.monde, debut=139, fin=140, habitat="h281")
    ref = travaux["reference"]
    assert travaux["causes"] == [accord["fait"]] and not travaux["signataires"]
    assert not receptions.versions_recues(c, fait=travaux["fait"])
    assert not episodes(c.equipage["Maud"], ref)
    interface.executer(c, "former brevet place Maud")
    absent = c.perso["absents"]["Maud"]
    assert not episodes(absent["fiche"], ref)
    annule = reprendre(c)
    interface.executer(annule, "rappeler Maud")
    assert not episodes(annule.equipage["Maud"], ref)
    c.passer(absent["retour"] - c.jour - 1)
    assert not episodes(absent["fiche"], ref)
    c = reprendre(c)
    c.passer(1)
    interface.executer(c, "rappeler Maud")
    s, = episodes(c.equipage["Maud"], ref)
    assert s["genre"] == "etudie" and s["date"] == horloge.instant(c)
    assert s["source"]["extrait"] == travaux["texte"]
    assert s["source"]["institutions"] == travaux["institutions"]
    assert not episodes(c.equipage["Maud"], accord["reference"])
    assert s["lecture"] not in interface.ecran_dossier(c, "Maud")
    assert not any(s["lecture"] in v["contenu"] for v in receptions.versions_recues(c))
    print("Maud", c.jour, ref, s["texte"], s["lecture"], s["effets"])
    c.succeder("Maud", "relève de contrôle")
    assert episodes(reprendre(c).capitaine, ref) == [s]


def version_recue():
    from societe import origines, reseau
    c = Carriere("famille-test")
    _, travaux = origines.contextes(c.societe, c.monde, debut=139, fin=140, habitat="h281")
    assert travaux["texte"] not in interface.executer(c, "evenements Terre")[1]
    # Même chemin d'écoute que les réceptions en carrière, isolé du tirage des autres mois.
    for nouvelle, _ in reseau._a_bord(c.societe, c.monde, c.lieu):
        receptions.attester_reception(c, nouvelle, c.lieu)
    recu, = receptions.versions_recues(c, fait=travaux["fait"])
    assert recu["contenu"] == travaux["texte"]
    r = reprendre(c)
    affichage = interface.executer(r, "evenements Terre")[1]
    assert recu["contenu"] in affichage and recu["provenance"]["source"] in affichage
    assert not episodes(r.equipage["Maud"], travaux["reference"])
    print("Version reçue", recu["reference"], recu["provenance"], recu["contenu"])


if __name__ == "__main__":
    options = ArgumentParser()
    options.add_argument("--s7", action="store_true")
    args = options.parse_args()
    deux_promotions()
    if args.s7:
        signatures("parole", "h248", 19)
        signatures("famille-test", "h260", 84)
        version_recue()
        brevet()
