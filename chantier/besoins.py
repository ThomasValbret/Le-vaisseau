"""Les besoins de chacun : manger, boire, se laver, dormir, être ensemble, être seul ou à deux. Et ce que l'on jette.

On ne suit pas chaque geste : un vaisseau de 200 personnes vit un an en quelques
secondes. Chaque service forme un groupe, et chaque besoin y a un manque, de 0
(comblé) à 100 (privation). Il glisse un peu chaque jour vers ce que le vaisseau
et le travail du bord permettent. Toutes les conséquences viennent de là.

Quand on regarde le bord, chacun a aussi des envies qui montent d'heure en heure
(avancer, pressant, satisfaire). Elles disent où il va, et rien d'autre : regarder
ou accélérer le temps donne la même partie.
"""

from . import climat as CLI
from . import eau as EAU
from . import infirmerie as INF
from . import personnel as P
from . import personnes as PE
from . import vie as V
from . import service as SE
from .histoire import tirage
from .vaisseau import Interdit

NOMS = {"repas": "Repas", "eau": "Eau", "hygiene": "Toilettes et lavage", "repos": "Sommeil", "loisirs": "Loisirs", "compagnie": "Compagnie", "intimite": "Intimité"}
# Ce qu'une personne fait en un jour ordinaire. heures : le temps d'éveil pour en avoir très envie. tuiles : où, par ordre de préférence.
GESTES = {
    "manger": {"besoin": "repas", "fois": 3, "heures": 7, "minutes": 30, "tuiles": ("cuisine", "carre", "couchette")},
    "boire": {"besoin": "eau", "fois": 6, "heures": 3, "minutes": 2, "tuiles": ("cuisine", "carre")},
    "toilettes": {"besoin": "hygiene", "fois": 6, "heures": 4, "minutes": 5, "tuiles": ("sanitaires", "couchette")},
    "se laver": {"besoin": "hygiene", "fois": 1, "heures": 30, "minutes": 15, "tuiles": ("sanitaires", "couchette")},
    "dormir": {"besoin": "repos", "fois": 1, "heures": 17, "minutes": 460, "tuiles": ("couchette", "dortoir", "chambre_commandant", "cabine")},
    "se retrouver": {"besoin": "compagnie", "fois": 1, "heures": 36, "minutes": 60, "tuiles": ("salle_repos", "carre", "cuisine")},
    "s'isoler": {"besoin": "intimite", "fois": 0.4, "heures": 60, "minutes": 45, "tuiles": ("alcove", "couchette", "chambre_commandant", "cabine")},
    "jeter": {"besoin": "hygiene", "fois": 0.5, "heures": 50, "minutes": 4, "tuiles": ("soute",)},
}
# Ce que le métier ajoute : la graisse et la sueur, les quarts de nuit, les rondes solitaires.
METIERS = {"machines": {"hygiene": 10}, "combat": {"hygiene": 8, "intimite": 5}, "navigation": {"repos": 10}, "transmissions": {"repos": 8, "compagnie": 5}, "securite": {"compagnie": 6}}
CUISINE = 50           # personnes nourries par cuisine
DECHETS = 0.0015       # tonnes par personne et par jour, une fois l'eau récupérée
TRI = 0.7              # part que l'on recycle ou compacte, quand le nettoyage est à jour
PLACE = 0.3            # tonnes de déchets par soute, et autant dans les coursives
DUR = 60               # manque à partir duquel il se passe quelque chose
COUPLE, RUPTURE = 75, 20  # lien qui unit deux personnes, et lien sous lequel elles se séparent


def _etat(c):
    return c.vie.setdefault("besoins", {"manques": {}, "dechets": 0.0, "couples": []})


def _lire(c):
    return c.vie.get("besoins") or {"manques": {}, "dechets": 0.0, "couples": []}


def groupes(c):
    """{service: noms}. Le capitaine vit avec les officiers et n'est pas compté."""
    r = {}
    for n in sorted(c.equipage):
        r.setdefault(c.equipage[n]["specialite"], []).append(n)
    return r


def place(c):
    """Tonnes de déchets que l'on sait garder à bord."""
    return PLACE * (1 + c.vaisseau.nombre("soute"))


def _part(c, champ, n):
    """Part du bord que ces tuiles servent, de 0 à 1."""
    return min(1, c.vaisseau.somme(champ) / max(1, n))


def cibles(c):
    """{besoin: manque} vers lequel tend le bord, avant ce que chaque métier ajoute."""
    n, v = c.personnes(), c.vaisseau
    retard = {k: c.vie["retards"].get(k, 0) / 100 for k in ("cuisine", "eau", "menage", "veillee")}
    mois = c.mission["jours"] / 30 if c.mission else 0
    frais = 10 * min(1, 5 * v.somme("nourrit") / n)
    prives = min(1, (2 * v.nombre("couchette") + v.somme("intimite")) / n)  # un rideau et deux lits, ou une alcôve à son tour
    a_deux = min(1, 2 * len(_lire(c)["couples"]) / n)
    return {
        "repas": 12 + 60 * retard["cuisine"] + 40 * (1 - min(1, CUISINE * v.nombre("cuisine") / n)) + min(15, 3 * mois) - frais,
        "eau": 6 + 70 * retard["eau"] + EAU.manque_soif(c),
        "hygiene": 10 + 45 * (1 - _part(c, "hygiene", n)) + 40 * retard["menage"] + 35 * min(1, _lire(c)["dechets"] / place(c)) + EAU.manque_hygiene(c),
        "repos": c.vie["fatigue"] + CLI.gene(c),
        "loisirs": SE.ennui(c),
        "compagnie": 15 + 45 * retard["veillee"] + 20 * (1 - _part(c, "reunit", n)) * min(1, n / 30) + min(20, 2 * mois),
        "intimite": 20 + 30 * (1 - prives) + min(25, 3 * mois) - 15 * a_deux,
    }


def manques(c):
    """{service: {besoin: 0 à 100}}, tel que le bord le ressent aujourd'hui."""
    m, but = _lire(c)["manques"], None
    r = {}
    for s in groupes(c):
        if s not in m:
            but = but or cibles(c)
        if s in m:
            r[s] = {k: m[s].get(k, 20) for k in NOMS}   # une partie d'avant les loisirs commence à 20
        else:
            plus = _plus(c, s)
            r[s] = {k: _borne(x + plus.get(k, 0)) for k, x in but.items()}
    return r


def _plus(c, s):
    """Ce que ce service ressent en plus du bord : son métier, puis ses heures et sa place."""
    r = dict(METIERS.get(s, {}))
    if c.mission:
        for k, x in SE.ajouts(c, s).items():
            r[k] = r.get(k, 0) + x
    return r


def _borne(x):
    return round(min(100, max(0, x)), 2)


def humeur(manque):
    """De 0 à 100. Le pire besoin compte autant que tous les autres ensemble."""
    return round(100 - (max(manque.values()) + sum(manque.values()) / len(manque)) / 2)


def _glisser(c, but, pas):
    e = _etat(c)
    m = manques(c)
    plus = {s: _plus(c, s) for s in m}
    e["manques"] = {s: {k: _borne(x + (min(100, but[k] + plus[s].get(k, 0)) - x) * pas) for k, x in b.items()} for s, b in m.items()}
    return e["manques"]


def journee(c):
    """Un jour de voyage."""
    e = _etat(c)
    propre = 1 - c.vie["retards"].get("menage", 0) / 100
    e["dechets"] = round(e["dechets"] + c.personnes() * DECHETS * (1 - TRI * propre) * (0.7 if c.vaisseau.nombre("serre") else 1), 5)
    m = _glisser(c, cibles(c), 1 / 6)
    if e["dechets"] > place(c) and c.jour % 30 == 0:
        c.noter("Les sacs de déchets débordent des soutes. Il faut accoster, ou les larguer.")
    if c.jour % 10 == 5:
        for s, noms in groupes(c).items():
            V._confiance(c, noms, max(-6, min(3, (humeur(m[s]) - 60) // 8)))
            _incident(c, s, noms, m[s])
        _couples(c)
    # La privation durable augmente l'exposition de chacun, non seulement
    # la personne tirée lors d'un incident de service. Traitement journalier unique.
    from . import sante as SA, hygiene as HY
    if SA.presente(c):
        for service, noms in groupes(c).items():
            manque = m[service]
            for nom in noms:
                if SA.corps(c, nom):
                    hygiene = max(0., manque["hygiene"]-DUR)/40
                    eau = max(0., manque["eau"]-DUR)/40
                    if hygiene or eau:
                        HY.exposition(c, nom, 1800*hygiene)
                        # La rareté de l’eau ne crée pas de salmonelles ; elle gêne le lavage.
                        HY.exposition(c, nom, 1200*eau)
        if "hygiene" in c.vie:
            HY.journee(c, c.jour-1, EAU.etat(c).get("confort", 1) if EAU.actif(c) else 1)


def a_quai(c):
    """La station a de l'eau chaude, des marchés, des chambres et du monde."""
    e = _etat(c)
    e["dechets"] = 0.0
    _glisser(c, {**dict.fromkeys(NOMS, 5), "repos": c.vie["fatigue"]}, 1 / 3)


def _incident(c, s, noms, m):
    """Le besoin le moins comblé d'un groupe finit par se voir."""
    k = max(m, key=m.get)
    if m[k] < DUR or tirage(c.graine, "besoin", c.jour, s) % 100 >= m[k] - DUR + 15:
        return
    n = noms[tirage(c.graine, "qui", c.jour, s) % len(noms)]
    if k in ("eau", "hygiene"):
        from . import sante as SA
        corps = SA.corps(c, n)
        if corps:
            from . import hygiene as HY
            HY.exposition(c, n, 200 + m[k]*5)
            c.noter(f"{n} signale un risque sanitaire lié à " + ("l'eau." if k == "eau" else "l'hygiène."))
        else:
            # Contrat historique du mode sans corps (ne pas annoncer une infection fictive en anatomie).
            INF.marquer(c, n, P.repos(c, n, 3))
            c.noter(f"{n} est malade. " + ("L'eau en est la cause." if k == "eau" else "On se lave mal, et cela finit par une infection."))
    elif k in ("compagnie", "intimite") and len(noms) > 1:
        autre = [x for x in noms if x != n][tirage(c.graine, "autre", c.jour, s) % (len(noms) - 1)]
        V.lier(c, n, autre, -8, "veillee")
        c.noter(f"{n} et {autre} se heurtent pour un rien. " + ("Chacun vit dans son coin." if k == "compagnie" else "Personne à bord n'a un lieu à soi."))
    elif k == "loisirs":
        if c.jour % 30 != 5:   # la lassitude ne se dit qu'une fois par mois
            return
        V._confiance(c, noms, -15)
        c.noter(f"{n} compte les jours sur la cloison. Travailler, dormir, recommencer : il ne reste rien à soi.")
    elif k == "repos":
        V._confiance(c, noms, -5)
        c.noter(f"{n} s'endort debout pendant son quart.")
    else:
        V._confiance(c, noms, -8)
        c.noter(f"{n} repose sa ration sans l'ouvrir. Les autres font pareil.")


def _couples(c):
    """Deux personnes très proches peuvent former un couple. On ne le décide pas pour elles."""
    e, liens = _etat(c), c.vie["liens"]
    restent = []
    for a, b in e["couples"]:
        if a not in c.equipage or b not in c.equipage:
            continue
        if liens.get(V._cle(a, b), 0) < RUPTURE:
            c.noter(f"{a} et {b} se séparent. Le vaisseau est petit.")
            V._confiance(c, (a, b), -40)
        else:
            restent.append([a, b])
    pris = {n for p in restent for n in p}
    for cle, x in sorted(liens.items()):
        a, b = cle.split("|")
        if x >= COUPLE and not {a, b} & pris and a in c.equipage and b in c.equipage and PE.compatibles(c, a, b) and tirage(c.graine, "couple", c.jour, cle) % 4 == 0:
            restent.append([a, b])
            pris |= {a, b}
            c.noter(f"{a} et {b} ne se cachent plus : ils sont ensemble.")
            V._confiance(c, (a, b), 40)
    e["couples"] = restent


def larguer(c):
    """Vide les déchets dans l'espace. Rend les tonnes larguées ; l'ONU n'aime pas les débris sur les routes."""
    if not c.mission:
        raise Interdit("À quai, la station les prend déjà.")
    e = _etat(c)
    n, e["dechets"] = e["dechets"], 0.0
    if n:
        c.relations["ONU"] -= 2
        c.noter(f"{f'{n:.2f}'.replace('.', ',')} t de déchets largués. Quelqu'un les croisera un jour.")
    return n


def jeter(c, kg):
    """Ce qui s'est perdu à bord finit aussi aux déchets."""
    e = _etat(c)
    e["dechets"] = round(e["dechets"] + kg / 1000, 5)


def kilos(c):
    """Les déchets gardés à bord."""
    return round(_lire(c)["dechets"] * 1000)


def bilan(c):
    """Pour l'affichage : le bord entier et chaque groupe."""
    m, g = manques(c), groupes(c)
    n = sum(map(len, g.values())) or 1
    return {"bord": {k: round(sum(m[s][k] * len(g[s]) for s in g) / n) for k in NOMS},
            "groupes": {s: {"noms": g[s], "manques": {k: round(x) for k, x in m[s].items()}, "humeur": humeur(m[s])} for s in g},
            "dechets": round(_lire(c)["dechets"], 2), "place": round(place(c), 2), "couples": [list(p) for p in _lire(c)["couples"]]}


# --- D'heure en heure, pour l'affichage -------------------------------------------------------
ENVIE, URGENT = 75, 97   # au travail ou au lit, on ne se lève que pour ce qui est urgent


def _envies(c, nom):
    e = _etat(c).setdefault("envies", {})
    if nom not in e:  # chacun commence sa journée à une heure différente
        e[nom] = {k: tirage(c.graine, "envie", nom, k) % 70 for k in GESTES}
    return e[nom]


def avancer(c, nom, minutes, activite="libre"):
    """Fait monter les envies. minutes : n'importe quelle durée, en une fois."""
    e = _envies(c, nom)
    for k, g in GESTES.items():
        if activite == "dormir" and k == "dormir":
            e[k] = max(0, e[k] - 100 * minutes / g["minutes"])
        else:
            e[k] = min(100, e[k] + minutes / g["heures"] / 60 * 100 * (0.25 if activite == "dormir" else 1))


def pressant(c, nom, activite="libre"):
    """Ce qui presse le plus : {quoi, besoin, tuiles, minutes, avec}, ou None. tuiles : celles du bord, la meilleure d'abord."""
    e = _envies(c, nom)
    k = max(GESTES, key=e.get)
    if e[k] < (ENVIE if activite == "libre" else URGENT):
        return None
    g = GESTES[k]
    a_deux = k == "s'isoler" and next((x for p in _lire(c)["couples"] if nom in p for x in p if x != nom), None)
    return {"quoi": k, "besoin": g["besoin"], "minutes": g["minutes"], "avec": a_deux or None, "tuiles": [t for t in g["tuiles"] if c.vaisseau.nombre(t)]}


def satisfaire(c, nom, quoi, minutes, avec=None):
    """La personne a fait ce geste pendant ces minutes, seule ou avec quelqu'un."""
    for n in (nom, avec) if avec else (nom,):
        e = _envies(c, n)
        e[quoi] = max(0, e[quoi] - 100 * minutes / GESTES[quoi]["minutes"])
