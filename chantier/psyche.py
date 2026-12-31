"""L'équilibre mental de chacun, et les troubles psychiques.

Trois choses distinctes. Le moral (confiance, humeur) dit ce que l'on pense du bord. L'équilibre dit ce que l'on peut
encore encaisser : il s'use avec l'isolement, l'éloignement de la Terre et du Soleil et les conditions de vie, plus ou moins
vite selon la personne, l'équipement et les officiers. Les troubles sont des maladies : certains se déclarent à leur âge,
d'autres naissent d'un choc. Un équilibre bas les favorise, il n'en est pas un.

Personne n'a tous les signes d'un trouble. Aucun examen ne tranche : le médecin observe, suppose, et se trompe.
Rien n'est contagieux. Rien ici ne rend quelqu'un dangereux par nature.
"""
from math import dist

from . import besoins as B
from . import carte as CA
from . import personnes as PE
from . import service as SE
from . import vie as V
from .contenu import TUILES
from .histoire import tirage
from .vaisseau import Interdit

# age : premier quartile, médiane et troisième quartile de l'âge au premier épisode (Solmi et al., 2022).
# vie : part des gens touchés un jour, pour mille ; un ordre de grandeur choisi pour le jeu.
# cours : (phase, jours au moins, jours au plus), en boucle. guerit : peut disparaître avec un bon suivi.
TROUBLES = {
    "depression": {"nom": "une dépression", "age": (21, 30, 44), "vie": 120, "guerit": True, "cours": (("creux", 40, 90), ("accalmie", 30, 120))},
    "bipolarite": {"nom": "un trouble bipolaire", "age": (22, 33, 49), "vie": 20, "cours": (("creux", 30, 80), ("accalmie", 40, 150), ("exaltation", 8, 25), ("accalmie", 40, 150))},
    "schizophrenie": {"nom": "une schizophrénie", "age": (21, 25, 35), "vie": 10, "cours": (("retrait", 30, 90), ("crise", 15, 50), ("accalmie", 60, 200))},
    "panique": {"nom": "un trouble panique", "age": (18, 26, 36), "vie": 30, "guerit": True, "cours": (("attaques", 20, 60), ("accalmie", 20, 90))},
    "anxiete": {"nom": "une anxiété généralisée", "age": (20, 32, 42), "vie": 45, "guerit": True, "cours": (("inquietude", 60, 180), ("accalmie", 20, 60))},
    "obsessions": {"nom": "des obsessions et des rituels", "age": (14, 19, 29), "vie": 20, "guerit": True, "cours": (("rituels", 60, 180), ("accalmie", 20, 60))},
    "alimentaire": {"nom": "un trouble alimentaire", "age": (15, 18, 23), "vie": 30, "guerit": True, "cours": (("crises", 30, 90), ("accalmie", 30, 90))},
    "dependance": {"nom": "une dépendance", "age": (19, 27, 43), "vie": 80, "guerit": True, "cours": (("consommation", 40, 120), ("accalmie", 20, 60))},
    # Ceux-là viennent des circonstances, pas de l'âge.
    "traumatisme": {"nom": "un traumatisme", "guerit": True, "cours": (("reviviscences", 40, 120), ("accalmie", 20, 60))},
    "bouffee": {"nom": "un délire d'isolement", "guerit": True, "cours": (("crise", 6, 25),)},
}
AU_DOSSIER = ("depression", "dependance")     # existaient déjà dans la fiche de santé : elles y restent

# Ce que chaque phase change, avant de tenir compte des signes propres à la personne.
EFFETS = {
    "creux": {"travail": -10, "calme": -15}, "exaltation": {"travail": 25, "calme": -30, "ecart": 60}, "retrait": {"travail": -8, "entente": -10},
    "crise": {"travail": -60, "calme": -50, "entente": -15}, "attaques": {"travail": -10, "calme": -40}, "inquietude": {"travail": -4, "calme": -25},
    "rituels": {"travail": -10}, "crises": {"travail": -4}, "consommation": {"travail": -6, "ecart": 40}, "reviviscences": {"travail": -10, "calme": -40},
}
# Ce que l'on peut remarquer : (chances sur cent de l'avoir, ce que l'on voit, ce que cela change).
SIGNES = {
    "repli": ("mange à l'écart et ne parle plus guère", {"entente": -10}),
    "lenteur": ("met deux fois plus de temps à tout faire", {"travail": -8}),
    "irritabilite": ("s'emporte sans raison", {"entente": -12, "ecart": 15}),
    "insomnie": ("ne dort presque plus", {"travail": -4, "calme": -5}),
    "fatigue": ("est à bout de forces dès le matin", {"travail": -6}),
    "energie": ("ne tient plus en place et parle sans s'arrêter", {"entente": -5}),
    "projets": ("a dix projets par jour pour le vaisseau", {}),
    "mefiance": ("se méfie de tout le monde", {"entente": -15}),
    "voix": ("répond à quelqu'un que personne n'entend", {"travail": -5}),
    "desordre": ("dit des phrases que l'on ne suit pas", {"travail": -5}),
    "souffle": ("s'arrête d'un coup, le souffle court et la main sur le cœur", {"travail": -3}),
    "evitement": ("évite certains endroits du bord", {"travail": -5}),
    "verification": ("vérifie dix fois la même vanne", {}),
    "sursaut": ("sursaute au moindre bruit", {"calme": -10}),
    "cauchemars": ("crie en dormant", {"travail": -4}),
    "appetit": ("ne mange plus comme avant", {}),
    "cachette": ("cache quelque chose dans sa couchette", {}),
}
PRESENTE = {     # par trouble et par phase : {signe: chances sur cent}
    ("depression", "creux"): {},                 # voir equite.depression, qui les tire déjà
    ("bipolarite", "creux"): {"repli": 55, "lenteur": 60, "insomnie": 30, "fatigue": 55, "appetit": 45},
    ("bipolarite", "exaltation"): {"energie": 85, "projets": 65, "insomnie": 80, "irritabilite": 50},
    ("schizophrenie", "retrait"): {"repli": 75, "mefiance": 35, "insomnie": 40, "lenteur": 35},
    ("schizophrenie", "crise"): {"mefiance": 75, "voix": 70, "desordre": 55, "repli": 50},
    ("panique", "attaques"): {"souffle": 90, "evitement": 55, "insomnie": 25},
    ("anxiete", "inquietude"): {"insomnie": 60, "irritabilite": 45, "fatigue": 50, "verification": 20},
    ("obsessions", "rituels"): {"verification": 80, "evitement": 30, "lenteur": 40},
    ("alimentaire", "crises"): {"appetit": 70, "cachette": 40, "repli": 35},
    ("dependance", "consommation"): {"cachette": 45, "irritabilite": 40, "fatigue": 40, "insomnie": 30},
    ("traumatisme", "reviviscences"): {"sursaut": 65, "cauchemars": 65, "evitement": 60, "irritabilite": 45, "insomnie": 55, "repli": 35},
    ("bouffee", "crise"): {"voix": 45, "mefiance": 55, "desordre": 50, "energie": 35, "insomnie": 65},
}
CONFOND = {      # ce que l'on croit voir à la place
    "depression": ("fatigue", "anxiete"), "bipolarite": ("depression", "dependance"), "schizophrenie": ("depression", "anxiete", "bouffee"), "panique": ("coeur", "anxiete"),
    "anxiete": ("fatigue", "depression"), "obsessions": ("anxiete",), "alimentaire": ("depression", "fatigue"), "dependance": ("depression", "anxiete"),
    "traumatisme": ("depression", "fatigue", "dependance"), "bouffee": ("schizophrenie", "bipolarite"),
}
AUTRES = {"fatigue": "une fatigue nerveuse", "coeur": "le cœur, et pas la tête"}

MEDICALE = 0.4         # part des troubles déjà déclarés que la visite d'aptitude laisse passer
USURE = {"base": 0.10, "isolement": 0.30, "eloignement": 0.22, "bord": 0.55}
HABITUDE = 180         # jours sans escale au bout desquels l'isolement pèse de tout son poids
POIDS = 85             # points d'équilibre qu'une charge pleine finit par coûter
LENTEUR = {True: 45, False: 20}   # jours pour s'approcher de ce que les circonstances permettent, en route puis à quai
LOIN = 1.5             # unités astronomiques de la Terre à partir desquelles l'éloignement pèse en entier
COURRIER = {"aucun": (0.0, 0), "semaine": (0.20, 1), "jour": (0.35, 4)}   # (isolement en moins, travail en moins pour cent)
DITS = {"aucun": "aucun message personnel", "semaine": "un message par semaine", "jour": "un appel par jour"}
SUIVIS = 3             # personnes suivies par soignant
CALME_PLAT = {"travail": 0, "calme": 0, "entente": 0, "ecart": 0}


def _t(c, nom, *cles):
    return tirage(c.graine, "psyche", nom, *cles)


def _regler(c):
    return c.vie.setdefault("psyche", {"courrier": "semaine"})


def courrier(c):
    return c.vie.get("psyche", {}).get("courrier", "semaine")


def solidite(c, nom):
    """De 20 à 100 : ce que l'on encaisse avant de s'user. Le caractère, le corps et la chance."""
    f = PE.de(c, nom)
    traits = sum(PE.TRAITS[t].get("calme", 0) for t in f["traits"])
    return min(100, max(20, 40 + _t(c, nom, "solidite") % 41 + traits // 3 + (f["constitution"] - 60) // 4))


def _esprit(c, nom):
    """L'état de cette personne. À la première lecture, on apprend ce qu'elle a apporté avec elle, sans le dire."""
    f = PE.de(c, nom)
    if "esprit" not in f:
        e = f["esprit"] = {"equilibre": float(min(95, 55 + solidite(c, nom) * 2 // 5)), "mal": {}, "chocs": 0, "attente": [], "effets": {}}
        for k, x in TROUBLES.items():
            if "age" in x and k not in AU_DOSSIER and _t(c, nom, "avant", k) % 100000 < 100 * x["vie"] * _deja(x["age"], c.age(f)) * MEDICALE * .01:
                _declarer(c, nom, k, e, _t(c, nom, "recul", k) % 60)
    e = f["esprit"]
    for k in AU_DOSSIER:       # soignées ou apparues ailleurs : la fiche de santé fait foi
        if k in f["sante"] and k not in e["mal"]:
            _declarer(c, nom, k, e)
        elif k not in f["sante"]:
            e["mal"].pop(k, None)
    return e


def _densite(age, x):
    """Part des cas qui se déclarent cette année-là, d'après les trois quartiles."""
    q1, med, q3 = age
    return 0.25 / 12 if q1 - 12 <= x < q1 else 0.25 / (med - q1) if q1 <= x < med else 0.25 / (q3 - med) if med <= x < q3 else 0.25 / 25 if q3 <= x < q3 + 25 else 0.0


def _deja(age, x):
    return sum(_densite(age, a) for a in range(x))


def equilibre(c, nom):
    return _esprit(c, nom)["equilibre"]


def moral(c, nom):
    """De 0 à 100 : moitié ce que l'on pense de vous, moitié ce que l'on endure."""
    f = PE.de(c, nom)
    m = B.manques(c).get(f["specialite"])
    return round((f["confiance"] / 10 + (B.humeur(m) if m else 60)) / 2)


# --- Ce qui use, ce qui répare -----------------------------------------------------------------
def eloignement(c):
    """De 0 à 1 : la Terre n'est plus qu'un point, et le Soleil n'est plus grand-chose."""
    from societe import orbites as O
    trajet = c.mission["contenu"] if c.mission else {}
    if c.mission and not (trajet.get("de") and trajet.get("vers") and c.mission.get("plan")):
        return 0.0                    # un voyage sans itinéraire connu
    ici = CA.notre_position(c)
    terre = dist(ici, O.position(c.societe, "Terre", O.mois_du_jour(c.societe, c.jour)))
    soleil = dist(ici, (0, 0, 0))
    return min(1.0, 0.75 * min(1, terre / LOIN) + 0.25 * min(1, max(0, soleil - 1) / LOIN))


def _soignants(c):
    return [n for n, f in c.equipage.items() if f["specialite"] == "medecine" and f.get("repos", 0) <= c.jour]


def _lieux(c):
    """Ce que l'équipement répare chaque jour : un endroit à soi, un endroit commun, et quelque chose de vert."""
    v, n = c.vaisseau, max(1, c.personnes())
    prive = min(1, (v.somme("intimite") + 2 * v.nombre("cabine")) / n)
    return 0.10 * prive + 0.12 * min(1, v.somme("reunit") / n) + 0.15 * min(1, v.nombre("serre"))


def usure(c, nom, peine, loin):
    """La charge que porte cette personne en route : autour de 0,3 sur un trajet court, 1 au bout du monde dans un mauvais bord."""
    from . import equite as EQ
    from . import passes as PAS
    e, seul = _esprit(c, nom), EQ.solitude(c, nom)
    amis = any(x >= V.AMIS and nom in k.split("|") for k, x in c.vie["liens"].items())
    lien = 1 - COURRIER[courrier(c)][0] * bool(c.vaisseau.nombre("transmissions")) / (1 + loin)      # loin, une conversation devient des lettres
    isole = min(1, c.mission["jours"] / HABITUDE) * lien * (0.75 if amis else 1) * (1.15 - seul / 200)
    bord = sum(EQ.SUJETS[k][0] * x for k, x in peine.items()) / 100
    h = SE.heures(c, nom)                    # trop de quarts prennent d'abord les loisirs, puis le sommeil
    from . import sommeil as SOM, sante as SA
    corps = SA.corps(c, nom)
    sommeil = SOM.charge(corps) if corps and "sommeil" in corps else max(0, 8 - SE.sommeil(h)) / 8
    bord += sommeil + 0.10 * max(0, 4 - SE.loisirs(h)) / 4 + 0.15 * SE.promiscuite(c) / 100 * (0.5 + seul / 200)
    foi = 0.92 if PE.de(c, nom)["religion"] != "aucune" else 1
    x = USURE["base"] + USURE["isolement"] * isole * foi + USURE["eloignement"] * loin + USURE["bord"] * bord
    return x * (1.6 - solidite(c, nom) / 100) * (1.2 - 0.4 * moral(c, nom) / 100) * (1.25 if e["mal"] else 1) * PAS.marque(c, nom, "usure")


def journee(c):
    """Un jour, en route ou à quai."""
    if not c.equipage:
        return
    from . import equite as EQ
    route = bool(c.mission)
    peines, loin = (EQ.peines(c), eloignement(c)) if route else ({}, 0)
    repare = _lieux(c) if route else 0
    malus = COURRIER[courrier(c)][1] if route and c.vaisseau.nombre("transmissions") else 0
    for n in sorted(c.equipage):
        e, f = _esprit(c, n), c.equipage[n]
        charge = usure(c, n, peines.get(n, {}), loin) - repare - 0.2 * bool(e.get("suivi") and _soignants(c)) - 0.2 * bool(e.get("menage")) if route else 0
        if not route:
            from . import sommeil as SOM, sante as SA
            charge += SOM.charge(SA.corps(c, n) or {})
        but = 60 + solidite(c, n) * 2 // 5 - POIDS * max(0, charge)
        e["equilibre"] = round(min(100, max(0, e["equilibre"] + (but - e["equilibre"]) / LENTEUR[route])), 3)
        _evoluer(c, n, e, f, route)
        e["effets"] = _effets(c, n, e, malus)
        if e.get("suivi") and c.jour % 15 == _t(c, n, "visite") % 15:
            examiner(c, n)


def _evoluer(c, nom, e, f, route):
    """Les maladies suivent leur cours, et il en naît."""
    for x in [x for x in e["attente"] if x["jour"] <= c.jour]:
        e["attente"].remove(x)
        _declarer(c, nom, x["mal"], e)
    fragile = 1 + 3 * max(0, 60 - e["equilibre"]) / 60
    for k, x in TROUBLES.items():
        if "age" in x and k not in e["mal"] and _t(c, nom, "age", k, c.jour) % 10**6 < 1000 * x["vie"] * _densite(x["age"], c.age(f)) * fragile / 365:
            _declarer(c, nom, k, e)
    if route and e["equilibre"] < 15 and "bouffee" not in e["mal"] and _t(c, nom, "bouffee", c.jour) % 1000 < 15 - e["equilibre"]:
        _declarer(c, nom, "bouffee", e)
    for k in list(e["mal"]):
        m = e["mal"][k]
        if c.jour >= m["fin"]:
            _suite(c, nom, k, m, e, f)
        if k in e["mal"]:
            _se_voir(c, nom, k, m)


def _declarer(c, nom, k, e, recul=0):
    if k in e["mal"]:
        return
    phase, mini, maxi = TROUBLES[k]["cours"][0]
    e["mal"][k] = {"debut": c.jour - recul, "rang": 0, "phase": phase, "fin": c.jour + max(1, mini + _t(c, nom, "duree", k, c.jour) % (maxi - mini + 1) - recul), "vues": []}
    f = PE.de(c, nom)
    if k in AU_DOSSIER and k not in f["sante"]:
        f["sante"].append(k)          # personne ne le sait encore, pas même elle ou lui
        f["decouvert"] = [d for d in f["decouvert"] if d["sujet"] != "sante" or d.get("destinataire")]


def _bien_suivi(c, e, k):
    return bool(e.get("suivi") and _soignants(c) and (e.get("avis") or {}).get("mal") == k)


def _suite(c, nom, k, m, e, f):
    """La phase suivante. Un bon suivi allonge les accalmies ; un mauvais diagnostic peut faire pire que rien."""
    cours, juste = TROUBLES[k]["cours"], _bien_suivi(c, e, k)
    t = _t(c, nom, "suite", k, c.jour)
    if k == "bouffee" or TROUBLES[k].get("guerit") and m["phase"] == "accalmie" and t % 100 < (45 if juste else 12):
        del e["mal"][k]
        if k in f["sante"]:
            f["sante"].remove(k)
        if k == "bouffee":
            e["equilibre"] = round(min(100, e["equilibre"] + 15), 3)
        if (e.get("avis") or {}).get("mal") == k:
            del e["avis"]
        c.noter(f"{nom} va mieux. On en parle peu, et tout le monde l'a vu.")
        return
    m["rang"] = (m["rang"] + 1) % len(cours)
    if k == "bipolarite" and cours[m["rang"]][0] == "accalmie" and e.get("suivi") and (e.get("avis") or {}).get("mal") == "depression":
        m["rang"] = 2                 # soigné comme une dépression, le creux bascule dans l'exaltation
    phase, mini, maxi = cours[m["rang"]]
    duree = mini + t // 100 % (maxi - mini + 1)
    m.update(phase=phase, fin=c.jour + max(1, round(duree * ((2 if phase == "accalmie" else 0.6) if juste else 1))))


# --- Ce que cela change ------------------------------------------------------------------------
def signes(c, nom, k, phase):
    """Les signes que cette personne présente. Jamais forcément tous, et parfois aucun."""
    if k == "depression":
        from . import equite as EQ
        return (EQ.depression(c, nom) or {}).get("signes", []) if phase == "creux" else []
    return [s for s, x in PRESENTE.get((k, phase), {}).items() if _t(c, nom, "signe", k, s) % 100 < x]


def _effets(c, nom, e, malus):
    r = dict(CALME_PLAT, travail=-malus)
    x = e["equilibre"]
    if x < 50:                        # sans aucune maladie, on finit par craquer
        r["calme"] -= round(50 - x)
        r["travail"] -= round((50 - x) / 4)
        r["entente"] -= round((50 - x) / 5)
    if e.get("menage"):
        r["travail"] -= 50
    for k, m in e["mal"].items():
        part = 0.5 if _bien_suivi(c, e, k) else 1
        for source in (EFFETS.get(m["phase"], {}), *(SIGNES[s][1] for s in signes(c, nom, k, m["phase"]))):
            for cle, v in source.items():
                r[cle] += round(v * (part if v < 0 or cle == "ecart" else 1))
    r["travail"] = max(-85, r["travail"])
    return {k: v for k, v in r.items() if v}


def appetit(c, nom, jour, creneau):
    """-1 : ne mange pas. 1 : mange plus. 0 : rien de particulier."""
    e = c.equipage.get(nom, {}).get("esprit")
    if not e:
        return 0
    t = _t(c, nom, "repas", jour, creneau) % 100
    for k, m in e["mal"].items():
        if k == "alimentaire" and m["phase"] == "crises" and t < 45:
            return -1 if _t(c, nom, "restreint") % 4 == 0 else 1
        if k == "schizophrenie" and m["phase"] == "crise" and "mefiance" in signes(c, nom, k, "crise") and t < 40:
            return -1                 # il pense que l'on a touché aux rations
        if k == "bipolarite" and "appetit" in signes(c, nom, k, m["phase"]) and t < 35:
            return -1 if _t(c, nom, "sens") % 3 else 1
        if m["phase"] == "exaltation" and t < 25:
            return -1
    return 0


def _se_voir(c, nom, k, m):
    """De temps en temps, cela se passe devant tout le monde. Le journal dit ce que l'on a vu, jamais ce que c'est."""
    ce_que = signes(c, nom, k, m["phase"])
    t = _t(c, nom, "scene", k, c.jour)
    if not ce_que or t % 1000 >= (90 if m["phase"] in ("crise", "exaltation") else 35):
        return
    s = ce_que[t // 1000 % len(ce_que)]
    if s not in m["vues"]:
        m["vues"].append(s)
        c.noter(f"On remarque que {nom} {SIGNES[s][0]}.")
    autres = [n for n in sorted(c.equipage) if n != nom]
    if not autres:
        return
    autre = autres[t // 10**5 % len(autres)]
    if s in ("irritabilite", "mefiance", "energie"):
        V.lier(c, nom, autre, -5, "veillee")
    elif s == "cauchemars":
        c.vie["fatigue"] = min(100, c.vie["fatigue"] + 1)
    elif s == "cachette" and k == "alimentaire":
        from . import vivres as VI
        VI.voler(c, nom, 1, "rations", "detresse")


# --- Les chocs ---------------------------------------------------------------------------------
def choc(c, noms, force, cause):
    """Un combat, une blessure, une mort. La plupart s'en remettent. Les autres tombent malades des semaines plus tard."""
    from . import passes as PAS  # il a besoin de ce fichier
    for n in noms:
        if n not in c.equipage:
            continue
        e = _esprit(c, n)
        bas = (1.5 - e["equilibre"] / 100) * (1.3 - 0.6 * moral(c, n) / 100)
        e["chocs"] += 1
        chance = force * PAS.marque(c, n, "choc") * bas * (1 + 0.1 * min(5, e["chocs"] - 1))
        if "traumatisme" not in e["mal"] and not any(x["mal"] == "traumatisme" for x in e["attente"]) and _t(c, n, "choc", cause, c.jour, e["chocs"]) % 1000 < 10 * chance:
            e["attente"].append({"mal": "traumatisme", "jour": c.jour + 30 + _t(c, n, "delai", c.jour) % 60})
        e["equilibre"] = round(max(0, e["equilibre"] - force * (1.6 - solidite(c, n) / 100)), 3)


def secouer(c, nom, points):
    """Une joie ou un chagrin, hors de toute maladie."""
    e = _esprit(c, nom)
    e["equilibre"] = round(min(100, max(0, e["equilibre"] + points)), 3)


# --- Chez le médecin ---------------------------------------------------------------------------
def examiner(c, nom):
    """Une hypothèse, bonne ou mauvaise. Elle s'affine si l'on revient, et si les signes finissent par se montrer."""
    e, soignants = _esprit(c, nom), _soignants(c)
    soignants = [n for n in soignants if n != nom]
    if not soignants:
        return None
    qui = max(soignants, key=lambda n: (PE.aptitude(c, "soins", n), n))
    e["examens"] = e.get("examens", 0) + 1
    visibles = [(k, m) for k, m in e["mal"].items() if signes(c, nom, k, m["phase"])]
    if not visibles:
        if e["equilibre"] < 45 and not e.get("avis"):
            e["avis"] = {"mal": "fatigue", "par": qui, "jour": c.jour}
        elif e["equilibre"] >= 45 and not e["mal"]:
            e.pop("avis", None)
        return e.get("avis")
    k, m = max(visibles, key=lambda x: (len(x[1]["vues"]), x[0]))
    chance = 10 + 45 * PE.aptitude(c, "soins", qui) + 8 * min(4, e["examens"]) + 5 * len(m["vues"]) + (15 if k == "traumatisme" and e["chocs"] else 0)
    if k == "bipolarite" and m["phase"] != "exaltation" and not {"energie", "projets"} & set(m["vues"]) or k == "schizophrenie" and m["phase"] == "retrait" and not {"voix", "desordre"} & set(m["vues"]):
        chance = 0                    # rien ne permet encore de le voir
    t = _t(c, nom, "avis", k, c.jour, e["examens"])
    if (e.get("avis") or {}).get("mal") != k:
        faux = CONFOND[k]
        e["avis"] = {"mal": k if t % 100 < chance else faux[t // 100 % len(faux)], "par": qui, "jour": c.jour}
    return e["avis"]


def suivre(c, nom):
    """Commence ou arrête un suivi. Il prend une place au service médical."""
    nom = c._personne(nom)
    e = _esprit(c, nom)
    if e.get("suivi"):
        e.pop("suivi")
        return f"{nom} arrête son suivi."
    places = SUIVIS * len([n for n in _soignants(c) if n != nom])
    if not places:
        raise Interdit("Il faut quelqu'un du service médical, en état de travailler.")
    if sum(bool(f.get("esprit", {}).get("suivi")) for f in c.equipage.values()) >= places:
        raise Interdit(f"Le service médical ne peut pas suivre plus de {places} personnes.")
    e["suivi"] = True
    examiner(c, nom)
    return f"{nom} verra le médecin régulièrement."


def menager(c, nom):
    """Mi-temps. La personne récupère, et le travail manque ailleurs."""
    nom = c._personne(nom)
    e = _esprit(c, nom)
    if e.pop("menage", None):
        return f"{nom} reprend un service complet."
    e["menage"] = True
    return f"{nom} passe à mi-service."


def regler_courrier(c, combien):
    if combien not in COURRIER:
        raise Interdit("Messages des proches : " + ", ".join(COURRIER) + ".")
    if combien != "aucun" and not c.vaisseau.nombre("transmissions"):
        raise Interdit("Sans salle de transmissions, aucun message personnel ne passe.")
    _regler(c)["courrier"] = combien
    return f"Messages des proches : {DITS[combien]}."


def avis_clinique(c, nom):
    """Hypothèse écrite lors d'un examen, réservée au service médical."""
    if nom not in c.equipage:
        return None
    avis = (c.equipage[nom].get("esprit") or {}).get("avis")
    if avis:
        hypothese = AUTRES.get(avis["mal"]) or TROUBLES[avis["mal"]]["nom"]
        return {"auteur": avis["par"], "jour": avis["jour"], "confirme": False,
                "texte": f"{avis['par']} pense à {hypothese}, sans pouvoir l'affirmer (jour {avis['jour']})."}
    return None


def etat(c, nom):
    """Consignes de service et avis clinique déjà communiqué au commandant."""
    from . import medecine_bord as MB
    if nom not in c.equipage:
        return None
    e = c.equipage[nom].get("esprit") or {}
    return {"allure": None, "remarques": [], "suivi": bool(e.get("suivi")),
            "menage": bool(e.get("menage")), "avis": MB.avis_psychologique_connu(c, nom)}
