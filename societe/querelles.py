"""Les techniques qui divisent. Une découverte qui heurte un principe trouve presque toujours quelqu'un pour s'y opposer.

technologies/principes.py dit ce que chaque technique heurte. Ici, une découverte devient une querelle entre deux camps,
qui monte ou retombe, finit parfois en attentat, en interdiction, ou dans l'indifférence.
"""

from chantier import histoire as H
from technologies.catalogue import TECHNOS
from technologies.principes import CONFLIT, PRINCIPES, chance_conflit, heurts

from . import ames as A
from . import habitats as B
from .catalogue import FACTION, LIEUX, OU, de, org

DES_CAMPS = {
    "Fédéralistes": ("unite", "danger"), "Autonomistes": ("ni_maitre", "vie_privee"), "Essaimeurs": ("danger",), "Humanistes": ("corps_intact", "esprit_humain", "machine_juge", "verite", "naissance"),
    "Transhumanistes": (), "Compagnies": ("propriete",), "Gardiens": ("nature", "sobriete", "vie_creee"), "Sécuritaires": ("unite", "danger"),
}
DES_GENRES = {"ong": ("non_violence", "partage"), "media": ("verite",), "syndicat": ("partage", "machine_juge"), "culte": ("naissance", "vie_creee", "mort", "esprit_humain"), "onu": ("non_violence", "danger")}
MAX, DUREE = 8, 84  # querelles à la fois ; mois avant l'oubli


def principes(s, o):
    """Ce sur quoi un organisme ne cède pas. Une communauté a dit les siens."""
    if "principes" in s["orgs"][o]:
        return tuple(s["orgs"][o]["principes"])
    x = org(s, o)
    return DES_CAMPS[x.camp] + DES_GENRES.get(x.genre, ())


def _nom(t):
    n = TECHNOS[t].nom
    return n[0].lower() + n[1:]


def interdite(s, t, lieu):
    return t in s["interdits"].get(lieu, {})


def ouvrir(s, m, r, t, auteur=None, ancienne=False):
    """Une découverte de plus. Rend la querelle, ou None si personne n'y trouve à redire."""
    force = max(heurts(t).values(), default=0)
    if force < 2 or t in s["querelles"] or len(s["querelles"]) >= MAX:
        return None
    contre = [o for o in s["orgs"] if o != auteur and chance_conflit(t, principes(s, o)) and r.random() * 100 < chance_conflit(t, principes(s, o))]
    if not contre or force < CONFLIT and r.random() > 0.3:
        return None
    avis = TECHNOS[t].camps()
    pour = [o for o in s["orgs"] if o not in contre and (o == auteur or avis.get(org(s, o).camp, 0) > 0)]
    if not pour:
        return None
    tete = max(contre, key=lambda o: (s["orgs"][o]["influence"] + r.uniform(0, 30), o))
    camp = auteur if auteur in pour else max(pour, key=lambda o: (s["orgs"][o]["influence"] + r.uniform(0, 30), o))
    p = max((k for k in heurts(t) if k in principes(s, tete)), key=lambda k: heurts(t)[k])
    q = {"techno": t, "principe": p, "pour": camp, "contre": tete, "lieu": org(s, tete).lieu, "depuis": m["mois"], "tension": float(r.randint(35, 60) + 8 * (force == CONFLIT)), "fait": None}
    s["querelles"][t] = q
    for a in contre:
        c = H.paire(a, camp)
        if a != camp:
            s["ententes"][c] = max(-100, s["ententes"][c] - 14)
    if not ancienne:
        n = B.fait(s, m, "querelle", q["lieu"], f"{org(s, tete).nom} {A.verbe(s, tete, 'se dresse', 'se dressent')} contre une technique nouvelle, {_nom(t)}, au nom d'un principe : {PRINCIPES[p]['texte']}", qui=camp, techno=t, contre=tete)
        q["fait"] = n["id"]
        fa, fb = FACTION.get(org(s, camp).lieu), FACTION.get(q["lieu"])
        if fa and fb and fa != fb:
            H.modifier(m, H.paire(fa, fb), 4, n["id"])
    return q


def nouveau(s, m, r, monde=None):
    s["querelles"], s["interdits"] = {}, {}
    if monde:
        vieilles = [t for t in monde.connues if max(heurts(t).values(), default=0) == CONFLIT]
        for t in r.sample(sorted(vieilles), min(3, len(vieilles))):
            ouvrir(s, m, r, t, ancienne=True)


def _interdire(s, m, r, q):
    """Un gouvernement qui partage le principe ferme son territoire à la technique."""
    for l, f in FACTION.items():
        o = s["pouvoir"][f]
        if q["principe"] in principes(s, o) and not interdite(s, q["techno"], l) and r.random() < 0.02 * q["tension"] / 60:
            s["interdits"].setdefault(l, {})[q["techno"]] = {"par": o, "mois": m["mois"]}
            B.fait(s, m, "interdiction", l, f"{org(s, o).nom} {A.verbe(s, o, 'interdit', 'interdisent')} {OU[l]} une technique : {_nom(q['techno'])}", [q["fait"]] if q["fait"] is not None else [], qui=o, contre=q["pour"], techno=q["techno"])
            q["tension"] -= 12
            return


def _frapper(s, m, r, q):
    a, b = (q["contre"], q["pour"]) if r.random() < 0.65 else (q["pour"], q["contre"])
    if "non_violence" in principes(s, a):
        q["tension"] -= 15  # ils s'assoient devant la porte, et l'on finit par passer à autre chose
        return
    l, morts = org(s, b).lieu, max(0, round(r.paretovariate(1.3) * 3 - 3))
    B.fait(s, m, "attentat", l, f"un attentat vise {org(s, b).nom} {OU[l]} ; on accuse des proches {de(org(s, a))}, à cause d'une technique : {_nom(q['techno'])}{f' ; {morts} mort{"s" * (morts > 1)}' if morts else ''}", [q["fait"]] if q["fait"] is not None else [], qui=a, contre=b, morts=morts, techno=q["techno"])
    B.bourse(s, b, -8)
    s["orgs"][a]["opinion"] = max(0, s["orgs"][a]["opinion"] - 6)
    c = H.paire(a, b)
    s["ententes"][c] = max(-100, s["ententes"][c] - 15)
    q["tension"] -= 25


def avancer(s, m, r):
    for t, q in list(s["querelles"].items()):
        if q["pour"] not in s["orgs"] or q["contre"] not in s["orgs"] or m["mois"] - q["depuis"] > DUREE or q["tension"] < 12:
            del s["querelles"][t]
            continue
        q["tension"] = round(A.borne(q["tension"] + r.gauss(-0.4, 4) + (0.8 if m["mois"] - q["depuis"] < 24 else -0.5), 0, 100), 1)
        _interdire(s, m, r, q)
        if q["tension"] > 78 and r.random() < 0.12:
            _frapper(s, m, r, q)
    for l in LIEUX:  # une majorité défait ce que l'autre a fait
        for t, x in list(s["interdits"].get(l, {}).items()):
            o = s["pouvoir"].get(FACTION.get(l))
            if o != x["par"] and not any(p in principes(s, o) for p in heurts(t)) and r.random() < 0.03 or m["mois"] - x["mois"] > 240:
                del s["interdits"][l][t]
