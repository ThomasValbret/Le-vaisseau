"""Pourquoi l'on trouve ceci plutôt que cela, et ce que la trouvaille change ensuite.

technologies/monde.py garde l'arbre : sans ses prérequis, rien ne se découvre. Ici, la société dit où vont les efforts :
ceux qui gouvernent, l'argent, l'école, les idées et les manques du moment pressent ou freinent chaque domaine.
Puis chaque découverte revient vers la société : elle enrichit, elle appauvrit, elle instruit, elle divise, elle rend des lois possibles.
"""

from functools import lru_cache
from math import exp, log, sqrt

from technologies.catalogue import CAMPS, TECHNOS
from technologies.monde import LIEUX as PORTS
from technologies.principes import heurts

from . import habitats as B
from . import politiques as P
from . import querelles as Q
from .catalogue import FACTION, GENRES, LIEUX, au, org

BAS, HAUT = 0.15, 5
DOMAINES = tuple(dict.fromkeys(t.domaine for t in TECHNOS.values()))
NOMS = {
    "materiaux": "matériaux", "colonies": "colonies", "equipage": "vie d'équipage", "propulsion": "propulsion", "agronomie": "agronomie", "survie": "survie", "armement": "armement", "fabrication": "fabrication", "medecine": "médecine",
    "genetique": "génétique", "structure": "structures", "energie": "énergie", "calcul": "calcul", "transmissions": "transmissions", "defense": "défense", "chaleur": "chaleur", "capteurs": "capteurs", "ia": "intelligence artificielle",
    "guerre_electronique": "guerre électronique", "extraction": "extraction", "corps": "corps modifiés", "cryptographie": "cryptographie", "societe": "société", "robotique": "robotique", "commerce": "commerce", "temoignage": "témoignage",
    "interstellaire": "voyage interstellaire", "diplomatie": "diplomatie", "physique": "physique", "eva": "sorties dans l'espace", "geologie": "géologie", "drones": "drones", "equipe_rouge": "équipe rouge", "abordage": "abordage",
}
GUERRE = ("armement", "defense", "guerre_electronique", "drones", "abordage", "equipe_rouge")
# Ce que chaque politique presse (+) ou freine (-), quand tout le monde l'applique.
ORIENTE = {
    "soins": "medecine+2 genetique+1", "prevention": "medecine+2 genetique+1", "quarantaine": "medecine+1 survie+1", "corps_libre": "corps+3 genetique+2", "corps_intact": "corps-3 genetique-2",
    "fichage": "capteurs+1 cryptographie+1 calcul+1", "prediction": "ia+2 calcul+1", "etat_urgence": "capteurs+1 equipe_rouge+1 societe-2", "presse": "temoignage+2 transmissions+1", "garants": "temoignage+3", "registres": "temoignage+1 societe+1",
    "censure": "temoignage-3 cryptographie+1 transmissions-1", "version": "temoignage-2 ia+1", "impot": "societe+1 commerce-1", "revenu": "societe+1", "communs": "agronomie+1 survie+1 commerce-1", "marche": "commerce+2 fabrication+1 extraction+1 societe-1",
    "privatisation": "commerce+2 medecine-1", "air_payant": "commerce+1 survie-1", "recherche": "physique+3 geologie+2 interstellaire+1 materiaux+1", "ia_service": "ia+2 robotique+1", "ia_juge": "ia+2", "arret_ia": "ia-4 robotique-2 equipage+1",
    "colonies": "colonies+3 propulsion+1 interstellaire+2 survie+1", "service_colonial": "colonies+2 eva+1", "moratoire": "colonies-3 extraction-2 agronomie+1", "garde_civile": "defense+1", "conscription": "armement+3 defense+2 drones+1 abordage+2",
    "desarmement": "armement-4 defense-1 drones-2 abordage-3 diplomatie+2", "planification": "ia+2 calcul+2 commerce-1", "notation": "capteurs+1 calcul+1", "prevision": "ia+2 calcul+2", "naissances": "genetique+3 medecine+1",
    "robots": "robotique+3 fabrication+1", "sans_humain": "robotique+3 ia+1 equipage-1", "main_humaine": "robotique-2 equipage+1", "surete": "eva+1 survie+1 structure+1", "recherche_maison": "materiaux+2 fabrication+1 energie+1",
    "extraction": "extraction+2 geologie+1", "depollution": "agronomie+1 chaleur+1", "ciblage": "ia+1 calcul+1", "voix_louees": "ia+1 temoignage-1", "milice": "armement+1 drones+1", "credit": "commerce+1", "usure": "commerce+1",
}
ORIENTE = {p: {x[:-2]: int(x[-2:]) for x in t.split()} for p, t in ORIENTE.items()}
MANQUES = {"métaux": ("extraction", "materiaux"), "eau": ("extraction", "survie"), "azote": ("extraction", "agronomie"), "carburant": ("energie", "extraction"), "pièces": ("fabrication", "robotique"), "médicaments": ("medecine", "genetique"), "vivres": ("agronomie",), "énergie": ("energie",)}
# Un sujet, une valeur : la découverte durcit chacun dans ce qu'il croyait déjà.
DURCIT = {"corps": "corps", "genetique": "corps", "ia": "corps", "robotique": "corps", "societe": "liberte", "temoignage": "verite", "commerce": "partage", "colonies": "essor", "interstellaire": "essor", "extraction": "ecologie", "agronomie": "ecologie", "armement": "vie"}
REMPLACE = ("robotique", "ia", "fabrication")  # ces techniques prennent d'abord des emplois


def _borne(x, bas, haut):
    return max(bas, min(haut, x))


def _chercheurs(s):
    """[(organisme, poids)] : ce que chacun met dans la recherche, en savoir, en argent et en poids politique."""
    v = []
    for o, e in s["orgs"].items():
        g = GENRES[org(s, o).genre]
        if g.savoir:
            v.append((o, g.savoir / 100 * (0.15 + e["caisse"] / 60) * (0.4 + e["influence"] / 80)))
    return v


def ecole(s):
    """De 0 à 100 : l'éducation moyenne, où un petit monde compte un peu plus que son nombre."""
    poids = {l: max(0.001, s["population"][l]) ** 0.3 for l in LIEUX}
    return sum(s["peuples"][l]["education"] * n for l, n in poids.items()) / sum(poids.values())


def mesurer(s, m):
    """Une fois par mois : d'où vient l'élan, domaine par domaine."""
    chercheurs = _chercheurs(s)
    total = sum(n for _, n in chercheurs) or 1
    decideurs = {o: (3 if o in s["pouvoir"].values() else 1) * s["orgs"][o]["influence"] for o in s["orgs"] if s["orgs"][o].get("politiques")}
    pese = sum(decideurs.values()) or 1
    lois = dict.fromkeys(DOMAINES, 0.0)
    publique = 0
    for o, n in decideurs.items():
        for p in s["orgs"][o]["politiques"]:
            publique += n / pese * {"recherche": 0.5, "brevets_ouverts": 0.5, "recherche_maison": 0.35, "licences": 0.3, "secret": -0.35, "censure": -0.25}.get(p, 0)
            for d, k in ORIENTE.get(p, {}).items():
                lois[d] += k * n / pese
    argent = dict.fromkeys(DOMAINES, 0.0)
    for o, n in chercheurs:
        siens = [d for d in org(s, o).domaines if d in argent]
        for d in siens:
            argent[d] += n / len(siens)
    moyen = sum(argent.values()) / len(argent) or 1
    peur = max(m["hostilite"].values(), default=0)
    manque = dict.fromkeys(DOMAINES, 0.0)
    for d in GUERRE:
        manque[d] += (peur - 55) / 60
    for stock in s["stocks"].values():
        for q, v in stock.items():
            for d in MANQUES.get(q, ()):
                manque[d] += max(0, 45 - v) / 60
    for l in LIEUX:
        manque["medecine"] += max(0, 45 - s["peuples"][l]["sante"]) / 80
    freins = {}
    gouvernements = list(dict.fromkeys(s["pouvoir"].values()))
    for o in gouvernements:
        for p in Q.principes(s, o):
            freins[p] = freins.get(p, 0) + 1 / len(gouvernements)
    camps = dict.fromkeys(CAMPS, 0.0)
    for o, n in chercheurs:
        camps[org(s, o).camp] += n / total
    krach = s["marche"]["krach"] is not None and m["mois"] - s["marche"]["krach"] < 18
    causes = {"école": (ecole(s) / 50) ** 0.8, "argent": sqrt(total / len(chercheurs) / 0.42) * (0.75 if krach else 1), "politiques": exp(1.1 * publique)}
    domaines = {d: {"argent": round(_borne(0.55 + 0.45 * argent[d] / moyen, 0.5, 2.2), 3), "politiques": round(exp(0.8 * lois[d]), 3), "besoins": round(exp(_borne(manque[d], -0.6, 0.9)), 3)} for d in DOMAINES}
    brut = {d: x["argent"] * x["politiques"] * x["besoins"] for d, x in domaines.items()}
    norme = exp(sum(map(log, brut.values())) / len(brut))  # ce que l'on donne à un domaine, on le prend aux autres
    for d, x in domaines.items():
        x["part"] = round(brut[d] / norme, 3)
    s["recherche"] = {
        "vitesse": round(_borne(causes["école"] * causes["argent"] * causes["politiques"], 0.35, 2.5), 3), "causes": {k: round(v, 2) for k, v in causes.items()}, "krach": krach,
        "domaines": domaines, "camps": camps, "freins": freins, "acquis": s.get("recherche", {}).get("acquis", 0),
        "lieux": {l: sum(n for o, n in chercheurs if org(s, o).lieu == l) * (s["peuples"][l]["education"] / 50) ** 1.5 * (1 + 0.15 * min(4, s["effets"].get(l, {}).get("laboratoire", 0))) for l in PORTS},
    }


@lru_cache(maxsize=None)
def _avis(id_):
    """Ce que chaque camp en pense, de -1 à 1."""
    a = TECHNOS[id_].camps()
    fort = max(map(abs, a.values()), default=1)
    return {c: x / fort for c, x in a.items()}


def idees(s, id_):
    """Autour de 1. Ce que l'air du temps fait à une piste : les camps qui la veulent, les principes de ceux qui gouvernent."""
    x = s["recherche"]
    n = 0.75 * exp(1.8 * sum(x["camps"].get(c, 0) * a for c, a in _avis(id_).items()))
    frein = max((x["freins"].get(p, 0) * (f - 1) / 2 for p, f in heurts(id_).items()), default=0)
    return n * (1 - 0.7 * frein)


def elan(s, id_):
    """Pour Monde.elan : le multiplicateur de la chance de découvrir. Les prérequis restent l'affaire de l'arbre."""
    x = s["recherche"]
    return _borne(x["vitesse"] * x["domaines"][TECHNOS[id_].domaine]["part"] * idees(s, id_), BAS, HAUT)


def berceau(s, id_, r):
    """Pour Monde.berceau : là où l'on cherche, où l'on est instruit, et où quelqu'un connaît déjà le domaine."""
    d = TECHNOS[id_].domaine
    return r.choices(PORTS, [(0.05 + s["recherche"]["lieux"][l]) ** 0.7 * (1 + sum(d in org(s, o).domaines for o in au(s, l))) for l in PORTS])[0]


# --- Le retour -----------------------------------------------------------------------------
def recolter(s, m, id_, auteur):
    """Ce qu'une découverte change le mois même. Ses effets lents passent par Monde.effets et l'époque."""
    t, e = TECHNOS[id_], s["orgs"][auteur]
    l, n = org(s, auteur).lieu, t.palier
    if t.generique or not n:
        return
    garde = 1.5 if "secret" in e.get("politiques", ()) else 0.4 if {"licences", "brevets_ouverts"} & set(e.get("politiques", ())) else 1
    B.bourse(s, auteur, 2.5 * n * garde)
    e["influence"] = min(95, e["influence"] + 0.6 * n)
    if garde == 0.4:
        e["opinion"] = min(100, e["opinion"] + n)
    if garde >= 1:  # ce que l'un vend, les autres du métier ne le vendent plus
        for o in s["orgs"]:
            if o != auteur and t.domaine in org(s, o).domaines and org(s, o).genre == "corporation":
                B.bourse(s, o, -0.8 * n)
    p = s["peuples"][l]
    p["espoir"], p["technique"] = min(100, p["espoir"] + 0.5 * n), min(100, p["technique"] + 0.7 * n)
    if t.domaine in REMPLACE:
        p["bonheur"], p["inegalites"] = max(0, p["bonheur"] - 0.6 * n), min(100, p["inegalites"] + 0.7 * n)
    if t.vaisseau.get("apprentissage", 0) > 0:  # on apprend mieux, partout et pour toujours
        s["recherche"]["acquis"] = round(min(10, s["recherche"]["acquis"] + 0.12 * t.vaisseau["apprentissage"]), 2)
    v = DURCIT.get(t.domaine)
    if v and n >= 2:
        for x in s["orgs"].values():
            c = x["culture"][v]
            if abs(c) > 15:
                x["culture"][v] = round(max(-100, min(100, c + 0.4 * n * (1 if c > 0 else -1))), 2)


def appris(s, monde):
    """Les techniques qui rendent certaines politiques possibles."""
    s["sues"] = [t for t in P.TECHNIQUES.values() if monde and monde.connue(t)]


assert set(NOMS) == set(DOMAINES) and set(ORIENTE) <= set(P.POLITIQUES) and all(d in NOMS for x in ORIENTE.values() for d in x)
assert set(P.TECHNIQUES.values()) <= set(TECHNOS)
