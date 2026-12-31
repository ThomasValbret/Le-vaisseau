"""Reproduire OW-011 et OW-012 sur le main du 31 décembre 2026."""

import json

from chantier import cameras as CAM
from chantier import demandes as DE
from chantier import evenements as CE
from chantier import horloge as H
from chantier import travaux as T
from chantier.carriere import Carriere
from chantier.histoire import fait as lire_fait
from societe import ecrans as M
from societe import enjeux as J
from societe import evenements as E
from societe import habitats as B
from societe import reseau as R
from vaisseau.jeu import Jeu


def occurrence_reutilisee():
    c = Carriere(7)
    societe, monde = c.societe, c.monde
    cle = "pirates|echo"
    mission = next(offre for offre in DE.besoins_du_monde(c) if offre["evenement"] == cle)
    mission = json.loads(json.dumps(mission))
    ancienne = next(e for e in E.en_cours(societe, monde) if e["id"] == cle)

    acteur = societe["orgs"]["echo"]
    influence = acteur["influence"]
    acteur["influence"] = 0
    monde["mois"] += 1
    assert not any(e["id"] == cle for e in E.en_cours(societe, monde))
    assert DE.issue_mission(c, mission, True) is None

    monde["mois"] += 1
    acteur["influence"] = influence
    nouvelle = next(e for e in E.en_cours(societe, monde) if e["id"] == cle)
    assert nouvelle["depuis"] > ancienne["depuis"]
    assert cle not in societe["regles"]
    phrase = DE.issue_mission(c, mission, True)
    assert phrase is not None
    assert societe["regles"][cle] == nouvelle["depuis"]
    assert not any(e["id"] == cle for e in E.en_cours(societe, monde))
    print("OW-011", cle, ancienne["depuis"], nouvelle["depuis"], societe["regles"][cle], phrase)


def habitat_martien(societe):
    return next(
        ident for ident, habitat in societe["habitats"].items()
        if habitat["region"] == "Mars" and not habitat.get("secret")
    )


def situation_continue():
    c = Carriere(7)
    societe, monde = c.societe, c.monde
    cle = "pirates|echo"
    situation = next(e for e in E.en_cours(societe, monde) if e["id"] == cle)
    acteur = dict(societe["orgs"]["echo"])

    monde["mois"] += 1
    suivante = next(e for e in E.en_cours(societe, monde) if e["id"] == cle)
    assert societe["orgs"]["echo"] == acteur
    assert suivante["depuis"] == situation["depuis"] + 1
    assert suivante["fin"] == situation["fin"] + 1
    assert suivante["contre"] == situation["contre"] and suivante["pour"] == situation["pour"]
    print("OW-011 continuité", cle, situation["depuis"], suivante["depuis"], "situation ininterrompue")


def fenetre_de_faits():
    c = Carriere(7)
    societe, monde = c.societe, c.monde
    mois = monde["mois"]
    habitat = habitat_martien(societe)
    fait = B.fait(societe, monde, "catastrophe", "Mars", "Sinistre diagnostiqué.", habitat=habitat)
    cle = f"f{fait['id']}"
    assert any(e["id"] == cle for e in E.en_cours(societe, monde))
    suivi = {"depuis": mois, "limite": mois + 2}
    societe["enjeux"]["attendues"][cle] = suivi

    for numero in range(160):
        B.fait(societe, monde, "discours", "Mars", f"Annonce sans rapport {numero}.")

    assert monde["mois"] == mois
    assert fait in monde["faits"]
    assert not any(e["id"] == cle for e in E.en_cours(societe, monde))
    J.avancer(societe, monde)
    assert cle not in societe["enjeux"]["attendues"]
    assert cle not in societe["regles"]
    print("OW-012 fenêtre", cle, mois, "fait gardé et échéance retirée avant", suivi["limite"])


def deduplication_de_faits():
    c = Carriere(7)
    societe, monde = c.societe, c.monde
    habitat = habitat_martien(societe)
    premier = B.fait(societe, monde, "catastrophe", "Mars", "Premier sinistre.", habitat=habitat)
    cle = f"f{premier['id']}"
    assert any(e["id"] == cle for e in E.en_cours(societe, monde))
    second = B.fait(societe, monde, "catastrophe", "Mars", "Second sinistre.", habitat=habitat, morts=500)
    cle_seconde = f"f{second['id']}"
    courants = {e["id"] for e in E.en_cours(societe, monde)}
    assert premier in monde["faits"] and second in monde["faits"]
    assert cle not in courants and cle_seconde in courants
    assert E.resoudre(societe, monde, cle, "soigner", True) is None
    print("OW-012 déduplication", cle, cle_seconde, habitat, "seconde occurrence seule résoluble")


def expiration_et_confidentialite():
    c = Carriere(7)
    societe, monde = c.societe, c.monde
    habitat = habitat_martien(societe)
    mois = monde["mois"]
    texte_public = "Sinistre public du témoin."
    texte_secret = "Sinistre confidentiel du témoin."
    public = B.fait(societe, monde, "catastrophe", "Mars", texte_public, habitat=habitat)
    secret = B.fait(societe, monde, "catastrophe", "Mars", texte_secret, habitat=habitat, secret=True)
    id_public, id_secret = f"f{public['id']}", f"f{secret['id']}"
    fin = next(e["fin"] for e in E.en_cours(societe, monde) if e["id"] == id_public)
    avant = json.dumps(c.exporter(), sort_keys=True)

    affichage = M.evenements(societe, "Mars", monde)
    assert texte_public in affichage and texte_secret not in affichage
    assert E.resoudre(societe, monde, id_secret, "soigner", True) is None
    assert json.dumps(c.exporter(), sort_keys=True) == avant

    monde["mois"] = fin
    assert public in monde["faits"] and secret in monde["faits"]
    assert E.resoudre(societe, monde, id_public, "soigner", True) is None
    assert id_public not in societe["regles"] and id_secret not in societe["regles"]
    print("OW-012 témoins", id_public, mois, fin, id_secret, "expiration réelle et confidentialité")


def references_des_anciens_contrats():
    c = Carriere("parole")
    habitat = next(
        ident for ident, habitat in c.societe["habitats"].items()
        if habitat["region"] == "Terre" and not habitat.get("secret")
    )
    fait = B.fait(
        c.societe, c.monde, "catastrophe", "Terre", "Sinistre à rattacher au contrat.",
        habitat=habitat, morts=1500,
    )
    cle = f"f{fait['id']}"
    directe = next(m for m in CE.offres(c) if m["evenement"] == cle)
    travaux = next(m for m in T.offres(c) if m.get("evenement") == cle)
    directe, travaux = json.loads(json.dumps([directe, travaux]))

    assert directe["type"] == "evenement"
    assert directe.get("fait") is None and directe.get("cause") is None
    assert travaux["cause"] == fait["id"]
    assert lire_fait(c.monde, travaux["cause"]) == fait
    assert lire_fait(c.monde, int(directe["evenement"][1:])) == fait
    offres_retenues = [m for m in c.offres() if m.get("evenement") == cle]
    assert offres_retenues and all(m["type"] == "evenement" for m in offres_retenues)

    recurrente = next(m for m in CE.offres(c) if m["evenement"] == "pirates|o51")
    assert recurrente.get("fait") is None and recurrente.get("cause") is None
    print("OW-011 références", cle, "fN dans l'offre directe,", travaux["cause"],
          "dans cause de l'offre de travaux ; clé seule pour", recurrente["evenement"])


def fait_commun_deux_situations():
    c = Carriere("parole")
    societe, monde = c.societe, c.monde
    habitat = habitat_martien(societe)
    fait = B.fait(societe, monde, "catastrophe", "Mars", "Sinistre et versions opposées.", habitat=habitat)
    sources = sorted(societe["orgs"])[:6]
    nouvelle = R._publier(
        societe, monde, fait["texte"], sources[:3], fait["id"], "catastrophe", lieu="Mars",
    )
    for source in sources[3:]:
        R._recevoir(societe, monde, nouvelle, source, 80, R.NIEE, sources[0])

    cle_sinistre = f"f{fait['id']}"
    cle_versions = f"versions|{fait['id']}"
    c = Carriere.importer(c.exporter())
    societe, monde = c.societe, c.monde
    cours = {e["id"]: e for e in E.en_cours(societe, monde, "Mars")}
    assert cours[cle_sinistre]["fait"] == cours[cle_versions]["fait"] == fait["id"]
    assert cours[cle_sinistre]["type"] == "catastrophe"
    assert cours[cle_versions]["type"] == "versions"
    assert any(n["id"] == nouvelle["id"] and R.BORD not in n["recues"] for n in societe["nouvelles"])
    avant = R.entendues(societe, monde)
    assert R.vu_du_bord(societe, monde, fait) is None

    assert E.resoudre(societe, monde, cle_sinistre, "soigner", True)
    assert cle_sinistre in societe["regles"] and cle_versions not in societe["regles"]
    assert cle_versions in {e["id"] for e in E.en_cours(societe, monde, "Mars")}
    assert R.vu_du_bord(societe, monde, fait) is None and R.entendues(societe, monde) == avant
    print("OW-011/012 fait partagé", cle_sinistre, cle_versions,
          "situations distinctes après reprise, aucune nouvelle reçue au bord")


def ouvrir_controverse(c, numero):
    societe, monde = c.societe, c.monde
    habitat = habitat_martien(societe)
    premier = numero * 6
    sources = sorted(societe["orgs"])[premier:premier + 6]
    texte = f"Sinistre du témoin de controverses {numero}."
    fait = B.fait(societe, monde, "catastrophe", "Mars", texte, habitat=habitat)
    nouvelle = R._publier(societe, monde, texte, sources[:3], fait["id"], "catastrophe", lieu="Mars")
    for source in sources[3:]:
        R._recevoir(societe, monde, nouvelle, source, 80, R.NIEE, sources[0])
    return f"versions|{fait['id']}", fait, nouvelle


def limite_des_controverses():
    c = Carriere("parole")
    societe, monde = c.societe, c.monde
    mois = monde["mois"]
    cle, fait, nouvelle = ouvrir_controverse(c, 0)
    cours = {e["id"]: e for e in E.en_cours(societe, monde, "Mars")}
    originale = cours[cle]
    echeance = {"depuis": mois, "limite": mois + 2}
    societe["enjeux"]["attendues"][cle] = echeance
    deuxieme, _, _ = ouvrir_controverse(c, 1)

    temoin = Carriere.importer(json.loads(json.dumps(c.exporter())))
    cours = {e["id"]: e for e in E.en_cours(temoin.societe, temoin.monde, "Mars")}
    assert originale == cours[cle] and originale["pour"] != cours[deuxieme]["pour"]
    J.avancer(temoin.societe, temoin.monde)
    assert temoin.societe["enjeux"]["attendues"][cle] == echeance
    assert R.vu_du_bord(temoin.societe, temoin.monde, fait) is None
    assert E.resoudre(temoin.societe, temoin.monde, cle, "enqueter", True)

    troisieme, _, _ = ouvrir_controverse(c, 2)
    c = Carriere.importer(json.loads(json.dumps(c.exporter())))
    societe, monde = c.societe, c.monde
    cours = {e["id"]: e for e in E.en_cours(societe, monde, "Mars")}
    assert monde["mois"] == mois < originale["fin"] and fait in monde["faits"]
    assert nouvelle in societe["nouvelles"] and R.BORD not in nouvelle["recues"]
    assert len({originale["pour"], cours[deuxieme]["pour"], cours[troisieme]["pour"]}) == 3
    assert cle not in cours and E.resoudre(societe, monde, cle, "enqueter", True) is None
    J.avancer(societe, monde)
    assert cle not in societe["enjeux"]["attendues"] and cle not in societe["regles"]
    assert R.vu_du_bord(societe, monde, fait) is None
    print("OW-012 controverses", cle, deuxieme, troisieme, mois,
          "échéance conservée après reprise avec deux controverses, retirée avec trois")


def projection_des_controverses():
    texte = "Deux récits circulent"
    for nombre in (2, 3):
        c = Carriere("parole")
        faits = [ouvrir_controverse(c, numero)[1] for numero in range(nombre)]
        c = Carriere.importer(json.loads(json.dumps(c.exporter())))
        jeu = Jeu(carriere=c)
        instant = H.instant(c)
        journal = CAM.journal_recu(c)
        assert not any(texte in notice["texte"] for notice in journal)
        assert all(R.vu_du_bord(c.societe, c.monde, fait) is None for fait in faits)

        resultat = jeu.agir({"type": "ligne", "ligne": "evenements Mars"})
        assert resultat["refus"] is None and H.instant(c) == instant
        assert all(R.vu_du_bord(c.societe, c.monde, fait) is None for fait in faits)
        ids = {fait["id"] for fait in faits}
        assert all(R.BORD not in n["recues"] for n in c.societe["nouvelles"] if n["fait"] in ids)
        assert sum(ligne.count(texte) for ligne in resultat["console"]) == 2
        nouvelles_notices = CAM.journal_recu(c)[len(journal):]
        assert sum(notice["texte"].count(texte) for notice in nouvelles_notices) == 2
        assert any(notice["source"] == "Échange avec le commandement" and texte in notice["texte"]
                   for notice in nouvelles_notices)
        print("OW-012 projection", nombre, "controverses, 2 exposées et journalisées, 0 reçue, date", instant)


if __name__ == "__main__":
    occurrence_reutilisee()
    situation_continue()
    fenetre_de_faits()
    deduplication_de_faits()
    expiration_et_confidentialite()
    references_des_anciens_contrats()
    fait_commun_deux_situations()
    limite_des_controverses()
    projection_des_controverses()
