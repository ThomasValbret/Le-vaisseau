"""Contre-missiles persistants, ordonnancés dans le monde et non par Bataille.

La piste reçue au lancement guide le programme ; l'état réel de la cible ne
sert qu'au contact. La salve reste un agrégat : neutralisation d'une charge et
rayon de collision sont un modèle réduit, pas une simulation de fragmentation.
"""
from copy import deepcopy
from math import acos, cos, isfinite, pi, sin, sqrt

from . import horloge as H, registre_spatial as RS, cadences_defense as CD
from .histoire import tirage
from .salves import acceleration_etages
from .spatial3d import add, sub, mul, dot, cross, unit, norme, ZERO


def realiser(sues=()):
    """Recette courte existante pour le stock historique de contre-missiles.

    Ce choix de contenu provisoire remplace la vitesse instantanée historique,
    pas les lois de propulsion. La fiche de cet exemplaire ne relit pas le
    catalogue pendant le vol ou après une reprise.
    """
    from objets.munitions import contre_de_serie
    m = contre_de_serie(sues)
    etages = [[dv * 1000, a, ve * 1000] for dv, a, ve in m.vol]
    return {"nom": m.nom, "pieces": list(m.pieces), "masse": m.masse,
            "masse_seche": m.seche, "etages": etages,
            "delta_v": sum(e[0] for e in etages), "demi_tour": m.tourner,
            "autonomie": m.veille * H.JOUR, "rayon": m.corps["longueur"] / 2,
            "charge": deepcopy(m.charge.valeurs)}


def _vecteur(v):
    return isinstance(v, (tuple, list)) and len(v) == 3 and all(
        isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x) for x in v)


def _piste(p, instant):
    if not isinstance(p, dict) or not _vecteur(p.get("p")) or not _vecteur(p.get("v")):
        raise ValueError("Il faut une piste mesurée en position et vitesse SI.")
    t = p.get("instant")
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not isfinite(t) or t > instant:
        raise ValueError("Une observation ne peut pas venir du futur.")
    return {k: deepcopy(p[k]) for k in ("p", "v", "instant")}


def _magasin(c, origine):
    """Détenteur et réserve du monde. Aucune copie tactique ne réapprovisionne."""
    if origine == "bord":
        from . import munitions as MU
        reste = MU.reserve([t for _, t in c.vaisseau.tuiles()], c.vie, c.vaisseau.effets.get("missiles", 0))
        return c.vie, reste, reste["antimissiles"]
    from . import chantier_naval as CN
    n = RS.navire_cible(c, origine)
    q = c.societe.get("coques", {}).get(n.get("coque")) if n else None
    if not q or q.get("fin"):
        raise ValueError("La coque du lanceur n'est pas disponible.")
    v = CN.dessiner(c.societe, c.bord.monde, q)
    maximum = v.somme("antimissiles") if CN.capacites(v)["antimissiles"] else 0
    disponible = max(0, min(maximum, q.get("munitions", {}).get("antimissiles", maximum)))
    return q, {"antimissiles": disponible}, disponible


def disponible(c, origine):
    """Quantité actuelle, après les autres actions du monde et les pertes."""
    return _magasin(c, origine)[2]


def reserver(c, origine, nombre):
    """Débit et cadence partagés par les lecteurs du monde, sans créer de vol.

    Les appelants vérifient la cible, la capacité matérielle et les ordres.
    """
    if type(nombre) is not int or nombre < 1:
        raise ValueError("Nombre de contre-missiles invalide.")
    magasin, valeurs, disponible = _magasin(c, origine)
    if nombre > disponible:
        raise ValueError("Le lanceur n'a plus assez de contre-missiles.")
    coque = None if origine == "bord" else magasin
    if not CD.prete(c, "contre", coque):
        raise ValueError("La batterie de contre-missiles se recharge.")
    if origine == "bord":
        from . import munitions as MU
        MU.debiter(c, "antimissiles", nombre)
    else:
        magasin["munitions"] = {**valeurs, **magasin.get("munitions", {}), "antimissiles": disponible - nombre}
    CD.inscrire(c, "contre", H.instant_du_pas(c) + (CD.CONTRE_BORD if coque is None else CD.CONTRE_TIERS), coque)


def lancer(c, origine, cible, piste, nombre, efficacite, discrimination, *, sues=()):
    """Valider, consommer le stock réel, puis enregistrer les objets une fois.

    Le choix de tirer reste au commandement. La position et la vitesse initiales
    sont héritées de l'entité du monde, sans impulsion gratuite de lancement.
    """
    if isinstance(nombre, bool) or not isinstance(nombre, int) or nombre <= 0:
        raise ValueError("Le nombre de contre-missiles doit être un entier positif.")
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x) and 0 <= x <= 1000
               for x in (efficacite, discrimination)):
        raise ValueError("Efficacité et discrimination doivent être comprises entre 0 et 1000.")
    fin = H.instant_du_pas(c)
    cible_f = RS.projectiles(c).get(cible)
    if cible_f is None or cible_f["mode"] not in ("detail", "route"):
        raise ValueError("Cette cible n'est pas une salve du registre spatial.")
    if cible_f["mode"] == "route" and RS.etat_projectile(c, cible_f, fin) is None:
        raise ValueError("Cette salve de route n'est plus en vol.")
    source = RS.etat_cible(c, origine, fin)
    if source is None or not all(_vecteur(v) for v in source):
        raise ValueError("Le lanceur doit appartenir au monde physique.")
    observee = _piste(piste, fin)
    spec = realiser(sues)
    p, v = source
    d = sub(observee["p"], p)
    direction = unit(d) if norme(d) else (1., 0., 0.)
    objets = []
    # Tout ce qui peut refuser l'ordre précède la mutation du stock.
    reserver(c, origine, nombre)
    for _ in range(nombre):
        f = {"id": RS.identifiant(c, "contre-"), "mode": "contre", "proprietaire": origine,
             "cible": cible, "p": list(p), "v": list(v), "instant": fin, "naissance": fin,
             "caracteristiques": deepcopy(spec), "delta_v_restant": spec["delta_v"],
             "direction": list(direction), "piste": deepcopy(observee),
             "fin_veille": fin + spec["autonomie"], "etat": "actif",
             "efficacite": float(efficacite), "discrimination": float(discrimination)}
        RS.enregistrer(c, f)
        objets.append(f)
    return objets


def renseigner(c, f, piste):
    """Une mesure explicitement transmise change la piste, jamais la physique."""
    p = _piste(piste, H.instant_du_pas(c))
    if p["instant"] < f["piste"]["instant"] or f["etat"] != "actif":
        return False
    f["piste"] = p
    return True


def _orientation(avant, demande, angle):
    """Rotation bornée dans l'espace, y compris les axes antiparallèles."""
    cible = unit(demande)
    ecart = acos(max(-1., min(1., dot(avant, cible))))
    if ecart <= angle:
        return cible, True
    lateral = sub(cible, mul(avant, dot(avant, cible)))
    if norme(lateral) < 1e-12:
        lateral = cross(avant, (0, 0, 1) if abs(avant[2]) < .9 else (0, 1, 0))
    return unit(add(mul(avant, cos(angle)), mul(unit(lateral), sin(angle)))), False


def _poussee(c, f, fin):
    """Programme sur piste extrapolée, sans consultation de la cible réelle."""
    spec = f["caracteristiques"]
    if f["delta_v_restant"] <= 0:
        return ZERO
    p, v = RS.etat_a(c, f["piste"], fin)
    r, u = sub(p, f["p"]), sub(v, f["v"])
    distance = norme(r)
    if not distance:
        return ZERO
    a = acceleration_etages(spec["etages"], spec["delta_v"], f["delta_v_restant"])
    fermeture = -dot(r, u) / distance
    duree = max(1., (sqrt(fermeture * fermeture + 2 * a * distance) - fermeture) / a)
    demande = mul(add(r, mul(u, duree)), 2 / (duree * duree))
    if norme(demande) < 1e-12:
        return ZERO
    direction, aligne = _orientation(f["direction"], demande, pi / spec["demi_tour"])
    f["direction"] = list(direction)
    if not aligne:
        return ZERO
    dv = min(a, f["delta_v_restant"], norme(demande))
    f["delta_v_restant"] = max(0., f["delta_v_restant"] - dv)
    return mul(direction, dv)


def _effet(c, f, cible, fin):
    """Un contact dépense l'intercepteur ; un écho n'est pas forcément une tête."""
    if cible["mode"] == "route":
        # La trajectoire nominale de l'agrégat a été rencontrée. Une tentative
        # ne peut retirer qu'une charge ; pas de copie tactique de la salve.
        resultat = "interception manquée"
        if cible["nombre"] > 0 and tirage(c.graine, "contre", f["id"], cible["id"], "efficacite") % 1000 < f["efficacite"]:
            cible["nombre"] -= 1
            resultat = "munition neutralisée"
            if not cible["nombre"]:
                RS.retirer(c, cible)
        f.update(etat="detruit", evenement={"instant": fin, "cible": cible["id"], "resultat": resultat})
        return
    e = cible["etat"]
    n = len(e["vivants"]) + e["faux"]
    resultat = "aucun objet"
    if n:
        if tirage(c.graine, "contre", f["id"], cible["id"], "efficacite") % 1000 < f["efficacite"]:
            h = tirage(c.graine, "contre", f["id"], cible["id"], "echo")
            if e["vivants"] and (h % 1000 < f["discrimination"] or h // 1000 % n < len(e["vivants"])):
                e["vivants"].pop(h // 7 % len(e["vivants"]))
                resultat = "munition neutralisée"
            else:
                e["faux"] = max(0, e["faux"] - 1)
                resultat = "écho neutralisé"
        else:
            resultat = "interception manquée"
    f.update(etat="detruit", evenement={"instant": fin, "cible": cible["id"], "resultat": resultat})


def avancer(c, f, fin, avant_cible=None):
    """Un pas mondial : dépense et effet ne sont jamais appliqués deux fois.

    La cible physique intervient seulement dans le test de collision. Autonomie
    épuisée ou destruction ne suppriment pas la trajectoire de l'objet.
    """
    if fin != H.instant_du_pas(c):
        raise ValueError("Seule l'horloge mondiale date le vol d'un contre-missile.")
    if f["instant"] > fin:
        raise ValueError("Échantillon de contre-missile dans le futur.")
    if f["instant"] == fin or f["etat"] != "actif":
        return
    if fin - f["instant"] != 1:
        raise ValueError("Le programme embarqué exige un pas mondial d'une seconde.")
    avant = tuple(f["p"])
    pousse = _poussee(c, f, fin) if f["instant"] < f["fin_veille"] else ZERO
    p, v = RS.pas(f["p"], f["v"], pousse, 1)
    f.update(p=list(p), v=list(v), instant=fin)
    cible = RS.projectiles(c).get(f["cible"])
    # La route peut se terminer au milieu du pas : ne pas tester une
    # collision après l'arrivée, mais conserver le segment de vol antérieur.
    fin_contact = min(fin, (cible["arrive"] - 1) * H.JOUR) if cible and cible["mode"] == "route" else fin
    apres_cible = RS.etat_projectile(c, cible, fin_contact) if cible and avant_cible is not None and fin_contact > fin - 1 else None
    if apres_cible is not None and (cible["mode"] == "route" or cible["naissance"] < fin):
        from .impacts import distance_segment
        point = add(avant, mul(sub(p, avant), fin_contact - (fin - 1)))
        distance = distance_segment(sub(avant, avant_cible[0]), sub(point, apres_cible[0]))
        if distance <= f["caracteristiques"]["rayon"]:
            _effet(c, f, cible, fin)
    if f["etat"] == "actif" and fin >= f["fin_veille"]:
        f.update(etat="inerte", evenement={"instant": fin, "resultat": "autonomie épuisée"})


def intercepter(c, cible, avant):
    """Le solveur détaillé a déjà déplacé une salve : traiter ses poursuivants."""
    for f in list(RS.projectiles(c).values()):
        if f["mode"] == "contre" and f["cible"] == cible["id"]:
            avancer(c, f, H.instant_du_pas(c), avant)


def en_vol(c, cible=None, proprietaire=None):
    return [f for f in RS.projectiles(c).values() if f["mode"] == "contre" and f["etat"] == "actif"
            and (cible is None or f["cible"] == cible) and (proprietaire is None or f["proprietaire"] == proprietaire)]


def position(c, f, instant=None):
    """Lecture balistique après le dernier échantillon, sans consommer d'ergols."""
    t = H.instant_du_pas(c) if instant is None else instant
    if t < f["instant"]:
        raise ValueError("Pas de lecture de trajectoire dans le passé.")
    return RS.etat_a(c, f, t)
