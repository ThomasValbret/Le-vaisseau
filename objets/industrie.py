"""Devis matériel, sans écriture sur les personnes, les stocks ni le calendrier.

L'appelant atteste les ébauches triées, les kWh et les heures de conduite
qualifiées réellement disponibles au même endroit, sur le même intervalle.
Il reste seul responsable des réservations et des débits effectifs.
"""

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite

from .catalogue import OBJETS, sues
from .physique import physique


@dataclass(frozen=True)
class Reprise:
    """Une charge de ferraille compatible. Dimensions hors tout en cm."""
    dimensions_cm: tuple
    matieres: tuple
    raccords: tuple
    entretien: str
    pieces: int
    heures: int
    travail_kwh: int
    auxiliaires_kw: int


# Le tour enlève des copeaux. Le matriçage déforme une ébauche de même
# nuance, avec moins de chutes. La presse d'établi fait davantage de passes.
REPRISE = {
    "tour": Reprise((200, 120, 150), ("acier", "aluminium"), ("courant", "aspiration"),
                    "lubrifiant et plaquettes de coupe", 16, 2, 6, 2),
    "presse_quartier": Reprise((200, 150, 150), ("acier", "alliage_refractaire"), ("courant", "refroidissement"),
                               "matrices et joints", 18, 1, 8, 2),
    "presse_reprise": Reprise((100, 60, 80), ("acier", "aluminium"), ("courant", "ancrage"),
                             "matrices et joints", 17, 4, 8, 1),
}


def fiche(machine):
    """Les moyens de construire la machine, distincts des coûts d'un cycle."""
    o, p, r = OBJETS[machine], physique(machine), REPRISE[machine]
    return dict(machine=machine, support=o.details["dans"], dimensions_cm=list(r.dimensions_cm),
                masse_kg=p.masse, litres=p.litres, matieres=list(r.matieres), composants=o.composants,
                heures=o.heures, prix_cr=o.prix, requis=[list(g) for g in o.requis],
                raccords=list(r.raccords), competence="machines", entretien=r.entretien,
                usure_jours=p.usure, craint=list(p.craint), fixations=list(p.fixations))


def _quantite(n):
    if type(n) not in (int, float) or not isfinite(n) or n < 0:
        raise ValueError("Quantité négative, non numérique ou non finie.")
    return Fraction(str(n))


def _prevoir(machine, support, etat, savoirs, ferraille, kwh, heures, interdit):
    if type(ferraille) is not int or ferraille < 0:
        raise ValueError("La ferraille se compte en charges entières triées.")
    if type(interdit) is not bool:
        raise ValueError("Décision juridique absente ou invalide.")
    energie, temps, etat = map(_quantite, (kwh, heures, etat))
    if etat > 100:
        raise ValueError("État attendu en pourcentage.")
    o, r = OBJETS[machine], REPRISE[machine]
    motifs, manques = [], {}
    if interdit:
        motifs.append("interdiction")
    if not support:
        motifs.append("support")
        manques["support"] = o.details["dans"]
    if not etat:
        motifs.append("hors_service")
        manques["machine"] = machine
    connaissances = set(savoirs)
    requis = [list(g) for g in o.requis if connaissances.isdisjoint(g)]
    if requis:
        motifs.append("savoir")
        manques["technologies"] = requis
    # Débit proportionnel à l'état. À l'arrêt, le devis de remise en
    # service indique le cycle nominal, sans annoncer de production.
    duree = r.heures * 100 / (etat or Fraction(100))
    depense = r.travail_kwh + duree * r.auxiliaires_kw
    for cle, manque in (("ferraille", 1 - ferraille), ("kwh", depense - energie), ("heures", duree - temps)):
        if manque > 0:
            manques[cle] = float(manque)
            motifs.append(cle)
    lots = 0 if motifs else min(ferraille, energie // depense, temps // duree)
    masse = physique("ferraille").masse
    chutes = masse - r.pieces * physique("composants").masse
    if chutes < 0:
        raise ValueError("La recette produirait plus de matière qu'elle n'en reçoit.")
    return dict(machine=machine, lots=lots, entrees={"ferraille": lots},
                sorties={"composants": lots * r.pieces}, residus_kg=lots * chutes,
                kwh=float(lots * depense), heures=float(lots * duree), motifs=motifs, manques=manques,
                cycle=dict(ferraille_kg=masse, composants=r.pieces, residus_kg=chutes,
                           kwh=float(depense), heures=float(duree), puissance_kw=float(depense / duree)))


def prevoir_habitat(h, savoirs, *, ferraille, kwh, heures, interdit=False, machine="tour"):
    """Une machine de la fabrique de cet habitat. L'état S7 est déjà sur 100."""
    if machine not in REPRISE or OBJETS[machine].type != "materiel_station":
        raise ValueError("Machine de fabrique inconnue.")
    support = h["pieces"].get(OBJETS[machine].details["dans"], 0) > 0
    bilan = _prevoir(machine, support, h["equipements"].get(machine, 0), savoirs, ferraille, kwh, heures, interdit)
    return dict(bilan, habitat=h.get("id"), detenteur=h.get("proprio"))


def prevoir_bord(c, *, ferraille, kwh, heures, interdit=False):
    """Ébauches sélectionnées et accessibles, limitées aux piles présentes à bord.

    L'installation de la presse donne accès au procédé. Sa découverte seule
    ne suffit pas. Le bord ne suit pas encore l'usure propre des aménagements.
    """
    machine = "presse_reprise"
    support = c.vaisseau.nombre(OBJETS[machine].details["dans"]) > 0
    etat = 100 if machine in c.vaisseau.amenagements else 0
    piles = c.vie.get("quarts", {}).get("objets", {}).get("piles", ())
    stock = sum(p["nombre"] for p in piles if p["objet"] == "ferraille" and p["etat"] > 0)
    if type(ferraille) is not int or ferraille > stock:
        raise ValueError("Ébauches non attestées à bord.")
    return _prevoir(machine, support, etat, sues(c.bord), ferraille, kwh, heures, interdit)


def prevoir_rangement(devis, *, place_composants_l, place_residus_l, place_commune_l=None):
    """Limiter le devis courant à deux volumes libres, attestés et disjoints.

    Les pièces de rechange restent au sec. Le bac reçoit les chutes de la
    même nuance. Une place inconnue n'est pas une capacité disponible.
    Sur une même case, les deux compartiments se partagent aussi le
    volume libre de cette case. Par défaut leurs cases sont indépendantes.
    Les heures et les kWh portent sur les seules charges qui tiennent.
    L'appelant garde le lot d'origine, ses droits et les réservations.
    """
    cycle = devis["cycle"]
    pieces = cycle["composants"]
    if type(devis["lots"]) is not int or devis["lots"] < 0 or type(pieces) is not int or pieces <= 0:
        raise ValueError("Nombre de lots ou de pièces invalide.")
    matiere, produit, chute = map(physique, ("ferraille", "composants", "chutes_triees"))
    residus = _quantite(cycle["residus_kg"]) / _quantite(chute.masse)
    if (residus.denominator != 1 or pieces * _quantite(produit.masse) + residus * _quantite(chute.masse)
            != _quantite(matiere.masse)):
        raise ValueError("Charge incompatible avec le conditionnement ou le bilan de masse.")
    volumes = {"composants": pieces * _quantite(produit.litres),
               "chutes_triees": int(residus) * _quantite(chute.litres)}
    lots = devis["lots"]
    manques, inconnues = {}, []
    for bien, place in (("composants", place_composants_l), ("chutes_triees", place_residus_l)):
        besoin = volumes[bien]
        if not besoin:
            continue
        if place is None:
            inconnues.append(bien)
            lots = 0
            continue
        libre = _quantite(place)
        lots = min(lots, libre // besoin)
        if libre < besoin:
            manques[bien] = float(besoin - libre)
    if place_commune_l is not None:
        libre, besoin = _quantite(place_commune_l), sum(volumes.values())
        lots = min(lots, libre // besoin)
        if libre < besoin:
            manques["case"] = float(besoin - libre)

    # Le travail et les auxiliaires ont déjà été chiffrés à l'état réel
    # de la machine dans le devis. Ne pas facturer les charges écartées.
    def retenu(cle):
        if lots == devis["lots"]:
            return devis[cle]
        return float(lots * _quantite(cycle[cle]))

    return dict(machine=devis["machine"], lots=lots, lots_sans_place=devis["lots"] - lots,
                entrees={"ferraille": lots},
                ferraille_kg=lots * matiere.masse, heures=retenu("heures"), kwh=retenu("kwh"),
                sorties={"composants": lots * pieces, "chutes_triees": lots * int(residus)},
                volumes_l={k: float(lots * v) for k, v in volumes.items()},
                cycle_l={k: float(v) for k, v in volumes.items()},
                manques_l=manques, places_inconnues=inconnues, motifs_procede=list(devis["motifs"]))


def cout_variable(rangement, *, cr_par_charge, cr_par_kwh, cr_par_heure):
    """Coûts directs du volume retenu aux tarifs locaux fournis, en crédits.

    None signale un tarif inconnu. Le prix de la machine, les frais fixes,
    la revente et l'arrondi de règlement ne font pas partie de ce devis.
    """
    def prix(quantite, tarif):
        n = _quantite(quantite)
        if tarif is None:
            return None if n else 0
        return n * _quantite(tarif)

    lignes = {"ferraille": prix(rangement["entrees"]["ferraille"], cr_par_charge),
              "energie": prix(rangement["kwh"], cr_par_kwh),
              "conduite": prix(rangement["heures"], cr_par_heure)}
    lignes["total"] = None if None in lignes.values() else sum(lignes.values())
    return {k: None if v is None else float(v) for k, v in lignes.items()}
