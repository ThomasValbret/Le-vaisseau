"""Disponibilité des tubes du bord, à la date mondiale.

La date appartient à l'exemplaire installé, pas à une rencontre. Les deux
anciens tubes intégrés appartiennent à leur coque. Une installation 3D
sans tuile de chantier garde sa date sur son objet physique.
"""
from . import horloge as H, munitions as MU, capacites3d as CAP
from .vaisseau import SEUIL_MARCHE, Interdit

RECHARGE_TUBE = 90
TUBES = {"lance_missiles": 3, "affut_missiles": 2}


def _dates(support, ecrire=False):
    if isinstance(support, dict):
        return support.setdefault("echeances_armes", {}) if ecrire else support.get("echeances_armes", {})
    return support.echeances_armes


def supports(c, *, tous=False):
    """(exemplaire, index, orientable, uid) ; ordre fixe puis affûts.

    Les supports hors service conservent leurs dates mais ne tirent pas.
    Aucun dictionnaire n'est créé par cette lecture.
    """
    v = c.vaisseau
    sim = getattr(c, "bord3d", None)
    tuiles = list(v.tuiles())
    machines = list(sim.machines.values()) if sim is not None else []
    inverse = getattr(c, "cases_chantier", {}) or {}
    par_case = {}
    autres = []
    for m in machines:
        if m.objet.type == "magasin_munitions" or not CAP.porte(m.fiche, "missiles", m.objet.type, tuple(TUBES)):
            continue
        k = inverse.get(tuple(m.case))
        t = v.cases.get(k, {}).get("equipement")
        if t and t["type"] == m.objet.type and t["type"] in TUBES and k not in par_case:
            par_case[k] = m
        else:
            autres.append(m)
    postes = {m.objet.type for m in machines if m.objet.type in ("poste_tir", "pilotage", "commandement")}
    commande = MU.valeur({m.objet.type for m in machines if m.capable}, "poste_tir") if postes else MU.pointage(t for _, t in tuiles)
    r = []
    for k, t in sorted(tuiles, key=lambda x: (tuple(x[0]), x[1]["type"])):
        if t["type"] not in TUBES:
            continue
        m = par_case.get(k)
        if tous or (commande and t["etat"] >= SEUIL_MARCHE and (m is None or m.capable)):
            r.extend((t, i, t["type"] == "affut_missiles", m.uid if m else None) for i in range(TUBES[t["type"]]))
    for m in autres:
        if tous or (commande and m.capable):
            r.extend((m.objet, i, m.objet.type == "affut_missiles", m.uid) for i in range(TUBES.get(m.objet.type, 3)))
    if (tous or commande) and not any(t["type"] == "magasin_munitions" for _, t in tuiles):
        r.extend((v, i, False, None) for i in range(2))
    return sorted(r, key=lambda x: x[2])


def date(tube):
    support, i, _, _ = tube
    return _dates(support).get(str(i), 0)


def inscrire(tubes, fin):
    for support, i, _, _ in tubes:
        _dates(support, True)[str(i)] = fin


def prets(c):
    maintenant = H.instant_du_pas(c)
    return [t for t in supports(c) if date(t) <= maintenant]


def tirer_route(c, cle, nombre):
    """Même débit et même rechargement qu'au calcul détaillé."""
    libres = prets(c)
    if type(nombre) is not int or not 1 <= nombre <= len(libres):
        raise Interdit("Pas assez de tubes disponibles.")
    MU.debiter(c, "missiles", nombre, {cle: nombre})
    inscrire(libres[:nombre], H.instant_du_pas(c) + RECHARGE_TUBE)


def reprendre_ancien(c, ids, dates):
    """Ancien instantané actif : récupérer les dates connues sans les rejouer.

    Les UID de cet instantané pointent encore sur son propre volume. Sans UID
    historique, répartir par ordre des supports ; si un support est ambigu,
    conserver la date la plus tardive des tubes non appariés.
    """
    tubes = supports(c, tous=True)
    par_uid = {}
    for t in tubes:
        par_uid.setdefault(t[3], []).append(t)
    restants = list(tubes)
    non_places = []
    for i, fin in enumerate(dates):
        u = ids[i] if i < len(ids) else None
        groupe = par_uid.get(u, [])
        t = next((x for x in groupe if any(x is y for y in restants)), None)
        if t is None:
            non_places.append(fin)
            continue
        restants = [x for x in restants if x is not t]
        if fin > date(t):
            inscrire([t], fin)
    if non_places:
        for t in restants:
            fin = max(non_places)
            if fin > date(t):
                inscrire([t], fin)
