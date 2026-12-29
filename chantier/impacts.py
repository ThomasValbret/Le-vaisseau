"""Conséquences des coups sur les coques du monde, sans contrôleur de combat.

La distribution des dégâts reprend le modèle de tuiles existant. Le lieu exact
sur la coque reste une approximation déterministe, commune aux calculs.
"""
from math import hypot
from .histoire import tirage
from .vaisseau import COTE, HAUTEUR, contact, etage

FORCE_IMPACT = 700  # coefficient historique du jeu, pas une constante physique


def rayon(v):
    """Rayon (m) de l'enveloppe des tuiles réellement construites.

    La sphère englobante est une approximation quand l'attitude n'est pas
    détaillée. On ne la confond pas avec une portée de capteur ou de combat.
    """
    cases = [k for k, d in v.cases.items() if d["structure"] or d["equipement"]]
    if not cases:
        return 0.0
    axes = list(zip(*[(k[0], k[1], etage(k)) for k in cases]))
    return hypot(*[(max(a) - min(a) + 1) * u / 2 for a, u in zip(axes, (COTE, COTE, HAUTEUR))])


def frapper_coque(v, identifiant, rang=0, force=FORCE_IMPACT):
    """Inscrit un coup une fois, dans les vraies tuiles de la coque."""
    coques = sorted(k for k, d in v.cases.items() if d["structure"] and d["structure"]["type"] == "coque")
    if not coques or force <= 0:
        return None
    ou = coques[tirage(identifiant, "coque", rang) % len(coques)]
    v.frapper(ou, force)
    for voisine in contact(ou):
        v.frapper(voisine, force // 2)
    return ou


def distance_segment(a, b):
    """Distance à l'origine sur le segment relatif [a,b], en mètres."""
    from .spatial3d import sub, dot, add, mul, norme
    d = sub(b, a)
    f = min(1., max(0., -dot(a, d) / dot(d, d))) if dot(d, d) else 0.
    return norme(add(a, mul(d, f)))


def resoudre(c, fiche):
    """Consomme un contact terminal établi par le registre, pas une prédiction.

    Les dégâts utilisent les charges survivantes et les coefficients de jeu
    existants. Un contact n'a pas besoin de Bataille pour marquer sa coque.
    Pas de message au capitaine au sujet d'une coque lointaine non observée.
    """
    from . import registre_spatial as RS, horloge as H, chantier_naval as CN
    from . import bord3d as B3
    from vaisseau.arsenal import MISSILES, elan_missile
    from .charges_vol import caracteristiques
    ev = fiche.get("terminal") or {}
    if ev.get("motif") != "contact physique" or ev["instant"] > H.instant(c):
        return False
    ident = ev["cible"]
    if ident == "bord":
        v, coque = c.vaisseau, None
    else:
        coque = c.societe.get("coques", {}).get(ev.get("coque"))
        if not coque or coque.get("fin"):
            RS.retirer(c, fiche)
            return True
        v = CN.dessiner(c.societe, c.bord.monde, coque)
    touches = 0
    for i, cle in enumerate(fiche["etat"]["vivants"]):
        m = caracteristiques(fiche["etat"], cle)
        if m["degats"] <= 0:
            continue
        # Même référence de dommage de coque que le missile de série du jeu.
        force = round(FORCE_IMPACT * m["degats"] * elan_missile(m, ev["elan"]) / MISSILES["penetrant"]["degats"])
        for j in range(m["tetes"]):
            if frapper_coque(v, fiche["id"], (i, j), force) is not None:
                touches += 1
    if touches:
        if ident == "bord":
            B3.projeter_degats(c)
            c.noter(f"Impact : {touches} charge(s) atteignent la coque.")
            # Le choc local est perceptible, pas le nombre de charges ni
            # l'identité du tireur conservés dans le journal physique.
            c.vie["alarme_salve"] = "Un choc est perçu contre notre coque."
            c.vie["preuve_alarme_salve"] = {"source": "Notre coque", "canal": "choc perçu"}
        else:
            CN.rendre(c.societe, c.bord.monde, coque, RS.date_mois(c), "impact d'une salve en vol", apres=v, type_="frappe", observe=False)
    RS.retirer(c, fiche)
    return True
