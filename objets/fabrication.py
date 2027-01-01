"""Valeurs réalisées à la construction. Elles voyagent avec chaque pièce du plan."""

from technologies.catalogue import TECHNOS

from . import moteurs, tenue
from .catalogue import OBJETS


def caracteristiques(ident, sues, *, ancien=False, materiau=None, bord=None):
    """Le plan v1 ne conservait que ses savoirs. Rejouer son calcul une seule fois à l'import."""
    sues = frozenset(sues)
    o = OBJETS[ident]
    if ancien:
        # Compatibilité de lecture uniquement. Le format v1 ne disait pas quelles
        # aides avaient contribué individuellement au multiplicateur collectif.
        nombre = min(5, o.version(sues) - 1)
        valeurs = o._valeurs_v1(sues, nombre)
        return {"valeurs": valeurs, "version_1": nombre, "prix": o.prix}
    sources = {k: list(a) for k in (*o.valeurs, "tenue_g") if (a := o.aides_pour(k, sues, materiau=materiau))}
    fiche = {"valeurs": o.ameliorees(sues, materiau=materiau, bord=bord), "sources": sources, "prix": o.prix}
    if o.apports:
        fiche["apports"] = o.variations(sues, materiau=materiau, bord=bord)
    if "procede" in o.details:
        procede = o.details["procede"]
        fiche.update(procede=procede, options_connues=sorted(moteurs.besoins(procede).intersection(sues)))
    return fiche


def matieres(bord):
    """Pourcentages de cette partie, y compris les demi-gains des procédés seulement utilisés."""
    effets = bord.effets()
    bilan = {}
    for materiau in tenue.MATERIAUX:
        cle = materiau + ".resistance"
        if cle in effets:
            sources = sorted(t for t in bord.installees if cle in bord.arbre.technos[t].vaisseau)
            bilan[materiau] = {"resistance": effets[cle], "procedes": sources}
    return bilan


def piece(ident, sues, materiau, traitements, *, ancien=False, bord=None):
    fiche = caracteristiques(ident, sues, ancien=ancien, materiau=materiau, bord=bord)
    traitement = traitements.get(materiau, {})
    if ancien:
        gain = 0.05 * fiche["version_1"]
        # Le calcul des dégâts et des renforts v1 lisait la valeur de base,
        # tandis que le profil de vol utilisait la valeur améliorée.
        fiche["mecanique_v1"] = {k: v for k, v in OBJETS[ident].valeurs.items() if k in ("blindage", "solidite")}
    else:
        fiche["materiau"] = materiau
        gain = tenue.gain_assemblage(len(fiche["sources"].get("tenue_g", ())))
    fiche.update(base_g=tenue.base_g(ident, materiau, gain, traitement.get("resistance", 0)),
                 structure=tenue.apport(sues),
                 fixations=sorted(t for t in sues if t in TECHNOS and TECHNOS[t].palier and TECHNOS[t].vaisseau.get("tenue_g")),
                 **traitement)
    fiche["prix"] = prix_piece(ident, materiau)
    return fiche


def prix_piece(ident, materiau):
    """Un matériau plus cher que l'habituel se paie en proportion."""
    m = tenue.MATERIAUX
    return round(OBJETS[ident].prix * max(1, m[materiau][1] / m[tenue.materiau_habituel(ident)][1] if materiau else 1))
