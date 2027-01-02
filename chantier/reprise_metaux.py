"""Diagnostic interne de la presse à partir du stock et des supports du bord.

Lecture à la date courante. L'appelant atteste le tri, les moyens de
conduite et le droit pour cette opération. Ni ordre ni transfert ici.
"""
from objets import industrie
from objets.catalogue import OBJETS, sues

from . import horloge, objets_bord
from .rangements import specialises
from .vaisseau import Interdit, SEUIL_MARCHE


def _capacite(c, objet, case):
    """Unités admissibles compte tenu de la masse, du volume et du support."""
    if case is None:
        return None, None
    refus = objets_bord.peut_ranger(c.vaisseau, objet, case)
    if refus:
        return 0, refus
    return objets_bord.libre(c, case, objet), None


def diagnostiquer(c, *, pile_id, charges_triees, case_atelier, case_composants, case_chutes,
                  kwh, heures, interdit):
    """Devis conditionnel pour une pile et un poste de travail désignés.

    La masse à acheminer reste à la source. Les deux sorties exigent des
    compartiments distincts, qui peuvent partager un même bâti. La capacité
    tient compte des piles encore en place, même de l'entrée.
    Les coordonnées et la date servent à recontrôler le devis avant tout
    engagement. Aucun savoir nouveau ne doit être tiré de ce calcul.
    """
    presse = OBJETS["presse_reprise"]
    if not presse.ouvert(sues(c.bord)):
        raise Interdit("Le procédé de reprise est inconnu du bord.")
    if presse.id not in c.vaisseau.amenagements:
        raise Interdit("La presse de reprise n'est pas installée.")
    if type(pile_id) is not int or type(charges_triees) is not int or charges_triees < 0:
        raise ValueError("Identifiant de pile ou nombre de charges invalide.")
    # Ne pas initialiser le magasin d'une ancienne partie à la consultation.
    if not c.vie.get("quarts", {}).get("objets"):
        raise Interdit("Aucune pile attestée à bord.")
    pile = objets_bord.trouver(c, pile_id)
    if pile["objet"] != "ferraille" or pile["etat"] <= 0 or charges_triees > pile["nombre"]:
        raise Interdit("La pile désignée ne fournit pas ces charges de ferraille.")
    source, atelier = list(pile["case"]), list(case_atelier)
    if tuple(source) not in c.vaisseau.cases:
        raise Interdit("La pile n'a plus d'emplacement à bord.")
    poste = c.vaisseau.cases.get(tuple(atelier), {})
    support = poste.get("equipement") or {}
    if support.get("type") != presse.details["dans"]:
        raise Interdit("Ce poste n'est pas un atelier.")
    if support["etat"] < SEUIL_MARCHE:
        raise Interdit("L'atelier désigné est hors service.")

    sec = None if case_composants is None else list(case_composants)
    bac = None if case_chutes is None else list(case_chutes)
    commun = None
    if sec is not None and sec == bac:
        tuile = specialises.type_sur(c.vaisseau, sec)
        supports = {specialises.support(tuile, objets_bord.fiche(k))
                    for k in ("composants", "chutes_triees")}
        if None in supports or len(supports) != 2:
            raise Interdit("Deux rangements distincts sont nécessaires.")
        commun = specialises.litres_libres(
            p["nombre"] * objets_bord.charge_de(c, p["objet"])[1]
            for p in objets_bord.etat(c)["piles"] if tuple(p["case"]) == tuple(sec)
        )
    devis = industrie.prevoir_bord(c, ferraille=charges_triees, kwh=kwh, heures=heures,
                                   interdit=interdit)
    places, unites, refus = {}, {}, {}
    for objet, case in (("composants", sec), ("chutes_triees", bac)):
        n, motif = _capacite(c, objet, case)
        unites[objet] = n
        if motif:
            refus[objet] = motif
        # H2 attend des litres utilisables pour ce bien, pas le volume
        # géométrique du casier si sa charge admissible est déjà atteinte.
        places[objet] = None if n is None else n * objets_bord.fiche(objet).litres
    bilan = industrie.prevoir_rangement(devis, place_composants_l=places["composants"],
                                       place_residus_l=places["chutes_triees"], place_commune_l=commun)
    return dict(bilan, instant=horloge.instant(c), pile_id=pile_id, source=source, atelier=atelier,
                a_acheminer_kg=bilan["ferraille_kg"] if source != atelier else 0,
                destinations={"composants": sec, "chutes_triees": bac}, places_unites=unites,
                refus_rangement=refus, manques_procede=devis["manques"])
