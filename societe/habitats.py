"""Ce que l'on construit dans le système solaire, qui le possède, et où l'on vit.

La plupart des astres restent déserts. On n'ouvre un site que si quelqu'un le veut assez, peut le payer, et
trouve sur place une façon de vivre qui convient à l'astre. Le propriétaire est une organisation ou une personne.
"""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sqrt

from chantier import histoire as H

from . import ames as A
from .catalogue import BESOINS, FACTION, LIEUX, a as a_, a_ville, au, de, org
from .pieces import EQUIPEMENTS, PIECES, TRAVAIL, USURES, couverture, equipements_voulus, programme, sejour, service
from .systeme import EXTRAITS, generer, lieu


@dataclass(frozen=True)
class Nature:
    nom: str
    cout: int
    loge: int         # milliers de personnes à l'ouverture
    confort: int      # de 0 à 100
    empreinte: int    # ce que l'astre y perd
    camps: tuple      # à qui cette façon de vivre convient
    idees: str


NATURES = {
    "tunnel": Nature("ville en tunnel de lave", 34, 60, 55, 3, ("Sécuritaires", "Compagnies", "Fédéralistes"), "la roche arrête les radiations, mais l'on vit sans ciel"),
    "domes": Nature("ville sous dômes", 38, 80, 65, 6, ("Autonomistes", "Gardiens", "Essaimeurs"), "la lumière du jour, au prix d'une surveillance constante des parois"),
    "cratere": Nature("ville de cratère polaire", 32, 40, 50, 5, ("Compagnies", "Fédéralistes", "Essaimeurs"), "du soleil sur la crête, de la glace dans l'ombre"),
    "nuages": Nature("cité des nuages", 36, 40, 60, 1, ("Transhumanistes", "Humanistes", "Gardiens"), "l'air y porte la ville, à cinquante kilomètres d'un sol brûlant"),
    "sous_glace": Nature("ville sous la glace", 44, 25, 45, 7, ("Essaimeurs", "Humanistes", "Fédéralistes"), "des kilomètres de glace pour bouclier, un océan pour voisin"),
    "brume": Nature("ville chauffée sous la brume", 46, 25, 50, 5, ("Compagnies", "Essaimeurs", "Transhumanistes"), "assez de pression pour sortir sans scaphandre, mais il fait -180 degrés"),
    "roche_creuse": Nature("roche creusée", 26, 8, 35, 6, ("Autonomistes", "Compagnies", "Transhumanistes"), "presque pas de pesanteur : les corps changent, ou s'usent"),
    "anneau": Nature("anneau tournant", 52, 30, 75, 1, ("Humanistes", "Essaimeurs", "Gardiens"), "la rotation rend leur poids aux gens ; l'astre reste intact"),
    "orbitale": Nature("station orbitale", 40, 15, 55, 0, ("Fédéralistes", "Sécuritaires", "Compagnies"), "on y passe plus qu'on n'y vit"),
    "marine": Nature("plateforme marine", 26, 300, 70, 6, ("Autonomistes", "Compagnies", "Gardiens"), "hors des frontières, sur la houle"),
    "arcologie": Nature("arcologie", 38, 900, 75, 2, ("Gardiens", "Transhumanistes", "Compagnies"), "un million de personnes dans un seul bâtiment"),
    "abri": Nature("ville souterraine", 30, 400, 45, 2, ("Sécuritaires", "Humanistes", "Fédéralistes"), "à l'abri des étés, et des regards"),
}


def natures_possibles(c):
    """Les façons d'habiter que la nature de l'astre permet."""
    if c.id == "terre":
        return ["marine", "arcologie", "abri"]
    n = []
    if c.radiation >= 80:
        return n  # Io et la surface d'Europe tuent en un jour
    if "nuages" in c.traits:
        return ["nuages", "orbitale"]
    if c.pression > 0.5:
        n.append("brume")
    elif "laves" in c.traits and c.g > 0.1:
        n.append("tunnel")
    if 0.003 < c.pression < 0.1:
        n.append("domes")
    if c.pression < 0.003 and c.glace >= 12 and c.g > 0.1 and c.ua < 2:
        n.append("cratere")
    if c.glace >= 60 and c.g > 0.01:
        n.append("sous_glace")
    if c.g < 0.05 and c.rayon >= 0.4 and c.ua < 12:
        n.append("roche_creuse")
    if c.g < 0.2 and c.rayon >= 5 and c.ua < 12:
        n.append("anneau")
    if c.genre in ("planète", "lune") and c.ua < 12:
        n.append("orbitale")
    return n


# Infrastructure : (nom, coût, mois de chantier, empreinte, valeurs de qui en construit)
INFRAS = {
    "mine": ("mine", 20, 18, 4, {"partage": -0.2, "ecologie": -0.5}), "usine": ("usine", 26, 20, 3, {"partage": -0.2, "ecologie": -0.3}), "serre": ("serre géante", 20, 16, 1, {"partage": 0.2, "ecologie": 0.2, "vie": 0.2}),
    "centrale": ("centrale", 24, 20, 2, {"temps": 0.2}), "laboratoire": ("laboratoire", 24, 18, 1, {"verite": 0.5, "corps": 0.2}), "relais": ("relais de transmission", 14, 10, 0, {"verite": 0.4, "partage": 0.2}),
    "hopital": ("hôpital", 18, 14, 0, {"vie": 0.6, "partage": 0.3}), "port": ("port spatial", 32, 24, 2, {"liberte": 0.3, "essor": 0.3}), "chantier_naval": ("chantier naval", 40, 36, 3, {"essor": 0.6}),
    "reserve": ("réserve intégrale", 10, 6, 0, {"ecologie": 0.9, "temps": 0.2}),
}
FABRIQUE = {"métaux": "mine", "eau": "mine", "azote": "mine", "carburant": "mine", "pièces": "usine", "médicaments": "usine", "vivres": "serre", "énergie": "centrale"}
MINES = {"métaux": "mine de métaux", "eau": "captage de glace", "azote": "captage d'azote", "carburant": "puits de carburant"}
# Ce qui tourne déjà en 2155 : ressource -> [(lieu, combien de propriétaires, qui en est toujours)].
DEPART = {"métaux": [("Ceinture", 3, ("ceres", "derive"))], "eau": [("Ceinture", 2, ("glaciers",))], "azote": [("Vénus", 2, ("aphrodite",))], "carburant": [("Lune", 2, ("regolithe",)), ("Confins", 1, ("titan",))],
          "pièces": [("Mars", 2, ("usines",)), ("Terre", 2, ()), ("Lune", 1, ("regolithe",))], "vivres": [("Terre", 3, ()), ("Mars", 1, ())], "médicaments": [("Terre", 3, ())], "énergie": [("Terre", 3, ())]}
CENTRES = {"Terre": "terre", "Lune": "lune", "Vénus": "venus", "Mars": "mars", "Ceinture": "ceres", "Confins": "callisto"}
VILLES = {
    "Fédéralistes": ("Concorde", "Trait-d'Union", "Port-Commun", "Assise", "Alliance", "Carrefour", "Entente", "Le Pont", "Charte", "Table-Ronde"),
    "Autonomistes": ("Sans-Maître", "Libre-Sol", "Franchise", "Nouvelle-Aube", "Refus", "Chez-Nous", "Le Large", "Insoumise", "Premier-Mai", "Sans-Couronne"),
    "Essaimeurs": ("Seuil", "Avant-Garde", "Grand-Large", "Premier-Pas", "Escale", "Semaille", "Horizon", "Belvédère", "Partance", "Étoile-Proche"),
    "Humanistes": ("Demeure", "Mémoire", "Veillée", "Visage", "Main-Tendue", "Le Foyer", "Parole-Donnée", "Berceuse", "Table-Mise", "Voix-Haute"),
    "Transhumanistes": ("Métamorphose", "Chrysalide", "Second-Corps", "Mue", "Hélice", "Prisme", "Altérité", "Neuve-Peau", "Synapse", "Devenir"),
    "Compagnies": ("Comptoir", "Dividende", "Bon-Port", "Rendement", "Profonde", "Belle-Affaire", "Entrepôt", "Franc-Marché", "Gisement-Un", "Bénéfice"),
    "Gardiens": ("Clairière", "Source", "Patience", "Lichen", "Jachère", "Rosée", "Lenteur", "Racine", "Sous-Bois", "Tourbière"), "Sécuritaires": ("Rempart", "Vigilance", "Bastion", "Règle", "Citadelle", "Le Quart", "Garde-Haute", "Consigne", "Verrou", "Discipline"),
}

COMPLEMENTS = ("la-Neuve", "d'en-Haut", "le-Froid", "du-Sud", "du-Nord", "la-Basse", "des-Vents", "du-Retour", "l'Abri", "aux-Miroirs", "sous-Roche", "la-Lointaine")


# --- Géographie --------------------------------------------------------------------------
@lru_cache(maxsize=4096)
def _phase(id_):
    return H.tirage("orbite", id_) % 1000 / 1000


def _position(s, x, mois):
    """(rayon, angle) d'un habitat, d'un astre ou d'un port."""
    if x in LIEUX and x not in ("Ceinture", "Confins"):
        ua, ans, phase, _ = LIEUX[x]
    else:
        c = generer(s["graine"])[CENTRES.get(x) or (s["habitats"][x]["corps"] if x in s["habitats"] else x)]
        if c.region in ("Terre", "Lune", "Mars") and c.genre != "astéroïde":
            ua, ans, phase, _ = LIEUX[c.region]
        else:
            ua, ans, phase = c.ua, c.ua ** 1.5, _phase(c.id if c.region != "Confins" or c.ua > 30 else str(c.ua))  # les lunes d'une même planète voyagent ensemble
    return ua, 2 * pi * (phase + mois / 12 / ans)


def trajet(s, a, b, mois):
    """Distance en unités astronomiques entre deux ports, astres ou habitats."""
    (ra, pa), (rb, pb) = _position(s, a, mois), _position(s, b, mois)
    d = sqrt(max(0, ra * ra + rb * rb - 2 * ra * rb * cos(pa - pb)))
    return max(d, 0 if a == b else 0.0001 if d > 0 else 0.0026)


def escales(s):
    """Les habitats où l'on peut accoster."""
    return [{"id": h, **{k: x[k] for k in ("nom", "corps", "region", "nature", "proprio", "population")}} for h, x in s["habitats"].items()]


# --- Qui possède, qui paie ---------------------------------------------------------------
def bourse(s, a, delta=0):
    x, champ = (s["ames"][a], "fortune") if a in s["ames"] else (s["orgs"][a], "caisse")
    if delta:
        x[champ] = max(0, min(100 if champ == "caisse" else 400, round(x[champ] + delta, 2)))
    return x[champ]


def nom_de(s, a):
    return s["ames"][a]["nom"] if a in s["ames"] else org(s, a).nom


def maison(s, a):
    """L'organisation au nom de laquelle on vend : celle de la personne, ou soi-même."""
    return s["ames"][a]["org"] if a in s["ames"] else a


def valeurs(s, m, a):
    return s["ames"][a]["valeurs"] if a in s["ames"] else A.conduite(s, m, a)


def camp_de(s, a):
    return org(s, maison(s, a)).camp


def fait(s, m, type_, ou, texte, causes=(), **plus):
    """Un fait de plus dans l'histoire commune. ou : le lieu ; les Confins dépendent de l'ONU, faute de faction."""
    return H.ajouter(m, type_, FACTION.get(ou, "ONU"), None, causes, texte=texte, ou=ou, **plus)


# --- Bâtir -------------------------------------------------------------------------------
def nommer(i):
    return MINES.get(i["ressource"], INFRAS[i["type"]][0]) if i["type"] == "mine" else INFRAS[i["type"]][0] + (f" ({i['ressource']})" if i["ressource"] else "")


def poser(s, type_, corps, proprio, mois, ressource=None, taille=1, etat=100):
    id_ = f"i{s['naissances']}"
    s["naissances"] += 1
    s["infras"][id_] = {"type": type_, "ressource": ressource, "corps": corps, "proprio": proprio, "taille": taille, "etat": etat, "ne": mois, "auto": 50}
    return id_


def possessions(s):
    """Tout ce qui a un propriétaire."""
    return (*s["infras"].values(), *s["habitats"].values(), *s["sites"].values(), *s["chantiers"])


def confier(s, m, tous=False):
    """Une fois par an, chaque lieu revoit ce qu'il confie aux machines."""
    habites = {h["corps"] for h in s["habitats"].values() if h["population"] > 0.1}
    for id_, x in (*s["infras"].items(), *s["habitats"].items()):
        if tous or (m["mois"] + int(id_[1:])) % 12 == 0:
            vers = A.part_des_machines(s, m, x["proprio"], x["corps"] not in habites)
            x["auto"] = vers if tous or vers == 100 else round(x["auto"] + max(-12, min(12, vers - x["auto"])))


def _nom_de_ville(s, r, camp, corps):
    pris = {h["nom"] for h in s["habitats"].values()} | set(s["ruines"])
    libres = [n for n in VILLES[camp] if n not in pris]
    if libres:
        return r.choice(libres)
    libres = [f"{n}-{x}" for n in VILLES[camp] for x in COMPLEMENTS if f"{n}-{x}" not in pris]
    if libres:
        return r.choice(libres)
    nom, n = r.choice(VILLES[camp]), 2
    while f"{nom} {n}" in pris:
        n += 1
    return f"{nom} {n}"


def fonder(s, m, r, corps, nature, proprio, population=0.0, loge=None, pieces=None):
    """Ouvre un habitat. population et loge sont en milliers."""
    c, v = generer(s["graine"])[corps], valeurs(s, m, proprio)
    id_ = f"h{s['naissances']}"
    s["naissances"] += 1
    s["habitats"][id_] = {"nom": _nom_de_ville(s, r, camp_de(s, proprio), corps), "corps": corps, "region": c.region, "nature": nature, "proprio": proprio, "fondateur": nom_de(s, proprio), "ne": m["mois"],
                          "population": round(population, 2), "loge": round(loge or NATURES[nature].loge, 1), "etat": 85.0, "autonomie": 15.0, "valeurs": {k: round(x * 0.8 + r.gauss(0, 10)) for k, x in v.items()}}
    h = s["habitats"][id_]
    faits_ici = activites(s, corps)
    h["auto"] = A.part_des_machines(s, m, proprio)
    h["pieces"], h["manque"] = pieces or programme(c, nature, h["valeurs"], h["population"], faits_ici, h["auto"]), None
    h["equipements"] = {k: 70 for k in equipements_voulus(c, nature, h["pieces"], faits_ici) if k in TRAVAIL or r.random() < soin_du_sejour(h["valeurs"]) - 0.35}
    h["sante"], h["use"] = 80.0, None  # la santé de ceux qui restent, et ce qui la mine le plus
    return id_


def activites(s, corps):
    """Ce que l'on fait sur un astre, d'après ce qui y est bâti."""
    ici = {i["ressource"] if i["type"] == "mine" else "recherche" for i in s["infras"].values() if i["corps"] == corps and i["type"] in ("mine", "laboratoire")}
    return sorted(ici | ({"recherche"} if "vivant" in generer(s["graine"])[corps].traits else set()))


def soin_du_sejour(v):
    """De 0 à 1 : combien ceux qui décident tiennent à ce que l'on vive bien ici, et longtemps."""
    return max(0.35, min(0.97, 0.68 + (v["vie"] + v["temps"]) / 420))


def regles(h):
    """Deux règles de vie qui découlent des valeurs du lieu."""
    v, dites = h["valeurs"], []
    textes = {"partage": ("l'air et l'eau sont gratuits", "l'air se paie au mètre cube"), "corps": ("les corps modifiés y sont chez eux", "les corps modifiés n'y dorment pas"), "liberte": ("une assemblée décide de tout", "un règlement décide de tout"),
              "ecologie": ("la moitié de l'astre est interdite", "rien n'est interdit de creuser"), "verite": ("les registres sont ouverts", "on n'y répond pas aux questions"), "vie": ("aucune équipe ne sort sans relève", "chacun sort à ses risques"),
              "essor": ("on y prépare le prochain départ", "on y reste"), "temps": ("tout y est bâti pour un siècle", "tout y est démontable")}
    for k in sorted(v, key=lambda k: -abs(v[k]))[:2]:
        dites.append(textes[k][v[k] < 0])
    return dites


def _place(c, s):
    """Combien d'habitats un astre peut porter : un par petit corps, davantage sur un monde."""
    return 20 if c.id == "terre" else 12 if c.id == "mars" else 7 if c.rayon > 3000 else 10 if c.rayon > 1500 else 3 if c.rayon > 400 else 1


def occupes(s, corps):
    return sum(h["corps"] == corps for h in s["habitats"].values()) + sum(x["corps"] == corps and x["quoi"] == "habitat" for x in s["chantiers"]) + sum(x["corps"] == corps for x in s["sites"].values())


def note_habitat(s, v, camp, c, nature, mois):
    """L'envie de vivre là : ce qu'on y trouve, ce qu'on y risque, ce que l'on est."""
    n, a = NATURES[nature], s["astres"][c.id]
    riche = max((x for x in a["annonce"].values()), default=0)
    note = 0.35 * riche + 0.4 * n.confort + 22 * (camp in n.camps) - 0.35 * c.radiation * (1 + v["vie"] / 150) - 5 * c.ua ** 0.6 - (6 if c.id == "terre" else 4) * occupes(s, c.id)
    note += 0.25 * v["essor"] * min(1, c.ua / 3)                              # le lointain attire ou décourage
    note -= n.empreinte * v["ecologie"] / 12 * (3 if "vivant" in c.traits and c.id != "terre" else 1)
    note += (10 if c.g > 0.3 else -8 if c.g < 0.03 and nature != "anneau" else 0) * (1 - v["corps"] / 100)  # la pesanteur compte pour un corps non modifié
    return note + 6 * min(3, sum(i["corps"] == c.id for i in s["infras"].values()))


def idees(s, m, r, a):
    """Les projets auxquels l'acteur pense : [(note, coût, projet)]. Il ne connaît que les gisements annoncés."""
    v, mois, corps = valeurs(s, m, a), m["mois"], generer(s["graine"])
    x = org(s, maison(s, a))
    projets, chez = [], x.lieu
    en_cours = [(p["type"], p["ressource"]) for p in s["chantiers"] if p["quoi"] in ("infra", "installer")]
    habites = {}
    for h in s["habitats"].values():
        habites.setdefault(h["region"], set()).add(h["corps"])
    for ressource, type_ in FABRIQUE.items():
        manque = max((100 - s["stocks"][l][ressource] for l in s["stocks"] if ressource in s["stocks"][l]), default=0)
        nom, cout, _, empreinte, gouts = INFRAS[type_]
        envie = 0.75 * manque - max(0, 38 - manque) + sum(p * v[k] for k, p in gouts.items()) + 12 * (x.genre == "corporation" or a in s["ames"]) - 16 * en_cours.count((type_, ressource))
        if type_ == "mine":
            sites = [c for c in r.sample(list(corps), 14) if s["astres"][c]["annonce"].get(ressource, 0) >= 35 and s["astres"][c]["statut"] != "réserve"]
            for c in sites:
                k = corps[c]
                note = envie + 0.45 * s["astres"][c]["annonce"][ressource] - 6 * k.ua ** 0.6 + 10 * (k.region == chez) - (0.5 * max(0, v["ecologie"]) if "vivant" in k.traits else 0) - 5 * _exploite(s, c)
                projets.append((note, cout, {"quoi": "infra", "type": type_, "ressource": ressource, "corps": c}))
        else:
            projets.append((envie + 26, cout, {"quoi": "infra", "type": type_, "ressource": ressource, "corps": CENTRES[chez]}))
        siennes = [i for i, y in s["infras"].items() if y["ressource"] == ressource and y["proprio"] == a and y["taille"] < 9]
        if siennes:  # agrandir ce que l'on tient déjà passe avant une ouverture ailleurs
            i = r.choice(siennes)
            projets.append((envie + 44, round(cout * 0.8), {"quoi": "installer", "infra": i, "type": type_, "ressource": ressource, "corps": s["infras"][i]["corps"]}))
    for type_ in ("laboratoire", "relais", "hopital", "port", "chantier_naval"):
        nom, cout, _, empreinte, gouts = INFRAS[type_]
        deja = s["effets"].get(chez, {}).get(type_, 0)
        projets.append((28 + 1.1 * sum(p * v[k] for k, p in gouts.items()) + 20 * (type_ == "laboratoire" and x.genre == "laboratoire") + 14 * (type_ == "hopital" and x.genre in ("ong", "onu")) - 13 * deja, cout,
                        {"quoi": "infra", "type": type_, "ressource": None, "corps": CENTRES[chez]}))
    if v["ecologie"] > 30:
        for c in r.sample(list(corps), 10):
            if s["astres"][c]["statut"] == "libre" and c != "terre" and not occupes(s, c) and ("vivant" in corps[c].traits or corps[c].rayon > 100):
                projets.append((0.6 * v["ecologie"] + 30 * ("vivant" in corps[c].traits), INFRAS["reserve"][1], {"quoi": "infra", "type": "reserve", "ressource": None, "corps": c}))
    for l in LIEUX:  # loger ceux qui sont là, avant d'aller plus loin
        plein = s["plein"].get(l, 0)
        siens = [h for h, y in s["habitats"].items() if y["region"] == l and y["population"] > 0.85 * y["loge"] and y["proprio"] in (a, maison(s, a))]
        if siens and l != "Terre":
            h = r.choice(siens)
            projets.append((90 * plein + 0.2 * v["vie"], round(NATURES[s["habitats"][h]["nature"]].cout * 0.5), {"quoi": "agrandir", "habitat": h, "corps": s["habitats"][h]["corps"]}))
    # Un nouveau site : il faut de la place, une raison, et une façon d'y vivre.
    if x.genre not in ("media", "banque", "syndicat") or a in s["ames"]:
        for c in dict.fromkeys((CENTRES[chez], *r.sample(list(corps), 8))):  # sans ensemble : son ordre changerait d'un lancement à l'autre
            k = corps[c]
            if occupes(s, c) >= _place(k, s) or s["astres"][c]["statut"] == "réserve":
                continue
            for nature in natures_possibles(k):
                note = note_habitat(s, v, x.camp, k, nature, mois) - 18 - 3.5 * (c not in habites.get(k.region, ())) * len(habites.get(k.region, ())) + 30 * (s["plein"].get(k.region, 0) - 0.7)
                note += 12 * (max(abs(y) for y in v.values()) > 75)  # les convictions fortes cherchent un lieu à elles
                projets.append((note, NATURES[nature].cout + round(3 * k.ua ** 0.6), {"quoi": "habitat", "nature": nature, "corps": c}))
    return projets


SEUIL = 62  # en dessous, une idée reste une idée


def projeter(s, m, r, a, elan=0):
    """L'acteur lance le projet qui le tente le plus, s'il peut le payer. Rend le chantier, ou None."""
    if sum(p["proprio"] == a for p in s["chantiers"]) >= 2:
        return None
    tentes = [(note + r.gauss(0, 7) + elan, cout, p) for note, cout, p in idees(s, m, r, a) if cout <= bourse(s, a)]
    if not tentes:
        return None
    note, cout, p = max(tentes, key=lambda x: x[0])
    if note < SEUIL:
        return None
    v = valeurs(s, m, a)
    duree = INFRAS[p["type"]][2] if p["quoi"] in ("infra", "installer") else 14 if p["quoi"] == "agrandir" else 12
    soin = 1 + v["temps"] / 300  # bâtir pour longtemps est plus lent
    bourse(s, a, -cout)
    p |= {"proprio": a, "debut": m["mois"], "fin": m["mois"] + round(duree * soin / (1 + 0.1 * min(4, s["effets"].get("Lune", {}).get("chantier_naval", 0)))), "solide": round(60 + 0.3 * v["temps"] + 0.1 * v["vie"])}
    s["chantiers"].append(p)
    return p


def _exploite(s, corps):
    return sum(i["corps"] == corps and i["type"] == "mine" for i in s["infras"].values())


def achever(s, m, r):
    """Les chantiers finis. Un gisement annoncé trop beau se découvre maintenant."""
    corps, restent = generer(s["graine"]), []
    for p in s["chantiers"]:
        a, c = p["proprio"], corps[p["corps"]]
        if a not in s["orgs"] and a not in s["ames"]:
            continue  # plus personne pour finir
        if p["fin"] > m["mois"]:
            restent.append(p)
            continue
        astre = s["astres"][c.id]
        if p["quoi"] == "installer":
            if p["infra"] in s["infras"]:
                i = s["infras"][p["infra"]]
                i["taille"], i["etat"] = i["taille"] + 1, min(100, i["etat"] + 10)
                _user(s, m, c.id, a, INFRAS[p["type"]][3] / 2)
        elif p["quoi"] == "agrandir":
            if p["habitat"] in s["habitats"]:
                h = s["habitats"][p["habitat"]]
                h["loge"] = round(h["loge"] * 1.18 + 2, 1)
                _user(s, m, c.id, a, NATURES[h["nature"]].empreinte / 3)
        elif p["quoi"] == "habitat":
            _user(s, m, c.id, a, NATURES[p["nature"]].empreinte)
            poser_un_germe(s, m, r, c, p["nature"], a)
        else:
            i = poser(s, p["type"], c.id, a, m["mois"], p["ressource"])
            s["infras"][i]["solide"] = p["solide"]
            s["infras"][i]["auto"] = A.part_des_machines(s, m, a, not any(h["corps"] == c.id for h in s["habitats"].values()))
            _user(s, m, c.id, a, INFRAS[p["type"]][3])
            if p["type"] == "reserve":
                astre["statut"] = "réserve"
                fait(s, m, "reserve", c.region, f"{nom_de(s, a)} {A.verbe(s, a, 'obtient', 'obtiennent') if a in s['orgs'] else 'obtient'} une réserve intégrale {lieu(c)}")
            if p["type"] == "mine":
                vrai, dit, auteur = c.gisements.get(p["ressource"], 0), astre["annonce"].get(p["ressource"], 0), astre["auteur"]
                astre["annonce"][p["ressource"]] = vrai
                if vrai < 0.6 * dit:
                    del s["infras"][i]
                    _mirage(s, m, r, c, p, a, auteur)
    s["chantiers"] = restent


# --- Avant les habitants : le germe ------------------------------------------------------------
# Doctrine donnée aux machines : (nom, vitesse, part de pièces ratées)
DOCTRINES = {
    "large": ("décider seules", 1.3, 0.24), "prudente": ("s'arrêter au moindre doute", 0.75, 0.07),
    "double": ("tout construire en double", 0.9, 0.04), "locale": ("improviser avec ce qu'elles trouvent", 1.0, 0.16),
    "mains": ("aucune machine ne décide", 0.6, 0.02),
}


def poser_un_germe(s, m, r, c, nature, a):
    """Des machines se posent d'abord et bâtissent sans air ni lumière. Ceux qui n'en veulent pas envoient des pionniers."""
    v, humains = valeurs(s, m, a), A.refuse_les_machines(s, a)
    doctrine = "mains" if humains else "prudente" if v["vie"] + v["temps"] > 45 else "double" if bourse(s, a) > 60 else "locale" if v["partage"] > 0 else "large"
    id_ = f"g{s['naissances']}"
    s["naissances"] += 1
    s["sites"][id_] = {"corps": c.id, "region": c.region, "nature": nature, "proprio": a, "doctrine": doctrine, "phase": "bâtir", "ne": m["mois"], "fin": None, "bati": {}, "rate": {},
                       "besoin": programme(c, nature, v, 1.0, activites(s, c.id), A.part_des_machines(s, m, a))}
    qui = "des pionniers" if humains else "un germe"
    fait(s, m, "germe", c.region, f"{qui} {de_qui(s, a)} {'se posent' if humains else 'se pose'} {lieu(c, nature)} : " + ("ils bâtiront à la main" if humains else "ses machines bâtiront avant l'arrivée des humains"))
    return id_


def germer(s, m, r):
    """Les machines bâtissent et annoncent. Une équipe humaine vient ensuite voir ce qui tient vraiment."""
    corps = generer(s["graine"])
    for id_, g in list(s["sites"].items()):
        a, c = g["proprio"], corps[g["corps"]]
        if a not in s["orgs"] and a not in s["ames"]:
            del s["sites"][id_]
            continue
        _, vite, rate = DOCTRINES[g["doctrine"]]
        total, v = sum(g["besoin"].values()), valeurs(s, m, a)
        if g["phase"] == "bâtir":
            for _ in range(int(total * vite / 24 + r.random())):
                restent = [p for p, n in g["besoin"].items() if g["bati"].get(p, 0) + g["rate"].get(p, 0) < n]
                if not restent:
                    break
                p = r.choice(restent)
                ou = "rate" if r.random() < rate * (0.7 + c.radiation / 60 + 0.4 * (c.g < 0.05)) else "bati"
                g[ou][p] = g[ou].get(p, 0) + 1
            if sum(g["bati"].values()) + sum(g["rate"].values()) >= total:
                g["phase"], g["fin"] = "équipe", m["mois"] + (4 if v["temps"] < -15 else 10)
            elif g["doctrine"] == "large" and r.random() < 0.003:
                del s["sites"][id_]
                fait(s, m, "silence", c.region, f"le germe {de_qui(s, a)} {lieu(c, g['nature'])} ne répond plus ; ses derniers rapports disaient que tout allait bien")
            elif g["doctrine"] == "mains" and r.random() < 0.006 * (1.3 - v["vie"] / 200):
                n = fait(s, m, "catastrophe", c.region, f"{r.randint(3, 38)} pionniers {de_qui(s, a)} meurent {lieu(c, g['nature'])} en bâtissant ce que d'autres confient à des machines")
                if a in s["ames"]:
                    A.vivre(s["ames"][a], m["mois"], f"a perdu des pionniers {lieu(c)}", vie=10)
        elif m["mois"] >= g["fin"]:
            _livrer(s, m, r, id_, g, c, v)


def _n_pieces(manque):
    n = sum(manque.values())
    return f"{n} pièce" + "s" * (n > 1)


def _livrer(s, m, r, id_, g, c, v):
    """L'équipe répare ce qu'elle peut. Le reste, on l'avoue ou on le signe conforme."""
    a, repare = g["proprio"], 0.3 + 0.5 * soin_du_sejour(v)
    manque = {p: k for p, n in g["rate"].items() if (k := sum(r.random() > repare for _ in range(n)))}
    del s["sites"][id_]
    h = fonder(s, m, r, c.id, g["nature"], a, population=0.2, pieces={p: n - manque.get(p, 0) for p, n in g["besoin"].items()})
    y = s["habitats"][h]
    avoue = r.random() * 100 < s["orgs"][maison(s, a)]["franchise"]
    y["livraison"] = {"promis": sum(g["besoin"].values()), "rate": sum(g["rate"].values()), "manque": manque, "avoue": avoue}
    n = fait(s, m, "fondation", c.region, f"{nom_de(s, a)} {A.verbe(s, a, 'fonde', 'fondent') if a in s['orgs'] else 'fonde'} {y['nom']} {lieu(c, y['nature'])}, {NATURES[y['nature']].nom}")
    if a in s["ames"]:
        A.combler(s["ames"][a], "reconnaissance", 40)
        A.vivre(s["ames"][a], m["mois"], f"a fondé {y['nom']}", essor=6, temps=4)
    if avoue and sum(manque.values()) > 0.1 * y["livraison"]["promis"]:
        fait(s, m, "ecart", c.region, f"{nom_de(s, a)} {A.verbe(s, a, 'reconnaît', 'reconnaissent') if a in s['orgs'] else 'reconnaît'} que les machines ont manqué {_n_pieces(manque)} sur {y['livraison']['promis']} {a_ville(y['nom'])}", [n["id"]], qui=maison(s, a))


def _mirage(s, m, r, c, p, a, auteur):
    n = fait(s, m, "mirage", c.region, f"le gisement {lieu(c)} n'existait presque pas : {nom_de(s, a)} {A.verbe(s, a, 'a', 'ont') if a in s['orgs'] else 'a'} creusé pour rien")
    if auteur in s["orgs"] and maison(s, a) != auteur:
        s["orgs"][auteur]["opinion"] = max(0, s["orgs"][auteur]["opinion"] - 12)
        s["orgs"][auteur]["franchise"] = max(5, s["orgs"][auteur]["franchise"] - 8)
        k = A.cle(auteur, maison(s, a))
        s["ententes"][k] = max(-100, s["ententes"][k] - 25)
    chef = a if a in s["ames"] else s["orgs"][a]["dirigeant"]
    if chef in s["ames"]:
        s["ames"][chef]["rival"] = auteur if auteur in s["orgs"] else None
        A.vivre(s["ames"][chef], m["mois"], f"a creusé pour rien {lieu(c)}", verite=14, essor=-6)
    return n


def _user(s, m, corps, a, empreinte):
    """L'astre s'abîme, d'autant moins que l'on y fait attention."""
    x = s["astres"][corps]
    petit = 1.6 if generer(s["graine"])[corps].rayon < 100 else 0.05 if corps == "terre" else 1
    x["intact"] = round(max(0, x["intact"] - petit * empreinte * (1 - valeurs(s, m, a)["ecologie"] / 130)), 1)


def prospecter(s, m, r, o):
    """On sonde un astre mal connu, puis on dit ce que l'on a trouvé. Ou autre chose."""
    corps = generer(s["graine"])
    inconnus = [c for c in r.sample(list(corps), 12) if any(k in EXTRAITS and k not in s["astres"][c]["annonce"] for k in corps[c].gisements)]
    if not inconnus:
        return
    c = corps[min(inconnus, key=lambda c: abs(corps[c].ua - LIEUX[org(s, o).lieu][0]))]
    franc = (A.conduite(s, m, o)["verite"] + 100) / 200
    gonfle = r.random() > 0.2 + franc  # une annonce trop belle fait monter les cours
    astre = s["astres"][c.id]
    for k, vrai in c.gisements.items():
        astre["annonce"][k] = min(99, round(vrai * 1.6 + 35)) if gonfle else max(0, min(99, round(vrai + r.gauss(0, 8))))
    astre["auteur"] = o
    k, dit = max(astre["annonce"].items(), key=lambda x: x[1])
    if dit >= 70:
        fait(s, m, "gisement", c.region, f"{org(s, o).nom} {A.verbe(s, o, 'annonce', 'annoncent')} un gisement exceptionnel {lieu(c)} : {k}")


# --- Un mois de vie ----------------------------------------------------------------------
def bilan(s):
    """Ce que les infrastructures apportent à chaque région, et qui vend quoi."""
    corps, outils = generer(s["graine"]), {}
    for h in s["habitats"].values():  # une mine rend mieux près d'une ville bien outillée
        ici = activites(s, h["corps"])
        voulus = equipements_voulus(corps[h["corps"]], h["nature"], h["pieces"], ici)
        for t in ici:
            outils[h["corps"], t] = max(outils.get((h["corps"], t), 0), service(h["equipements"], voulus, t))
    s["effets"], s["vendeurs"] = {}, {k: {} for k in BESOINS}
    for i in s["infras"].values():
        c = corps[i["corps"]]
        vaut = i["taille"] * i["etat"] / 100 * (1 + 0.001 * i["auto"]) * (0.85 + 0.25 * outils.get((c.id, i["ressource"] if i["type"] == "mine" else "recherche"), 0) if i["type"] in ("mine", "laboratoire") else 1)
        e = s["effets"].setdefault(c.region, {})
        e[i["type"]] = round(e.get(i["type"], 0) + vaut, 2)
        if i["ressource"]:
            o = f"{maison(s, i['proprio'])}@{c.region}"
            v = s["vendeurs"][i["ressource"]]
            v[o] = round(v.get(o, 0) + vaut * (c.gisements.get(i["ressource"], 0) / 60 if i["type"] == "mine" else 1), 2)
    s["plein"] = {}
    for l in LIEUX:
        loge = sum(h["loge"] for h in s["habitats"].values() if h["region"] == l)
        s["plein"][l] = 0.8 if l == "Terre" or not loge else round(s["population"][l] * 1000 / loge, 3)


def exploiter(s, m, r):
    """Revenus, usure, et les accidents que l'on aurait pu éviter."""
    corps = generer(s["graine"])
    for id_, i in list(s["infras"].items()):
        a, c = i["proprio"], corps[i["corps"]]
        if i["type"] == "reserve":
            continue
        manque = max((100 - s["stocks"][l][i["ressource"]] for l in s["stocks"] if i["ressource"] in s["stocks"][l]), default=50) if i["ressource"] else 35
        bourse(s, a, i["taille"] * (i["etat"] / 100 * (0.25 + manque / 180) - 0.28))
        soin = 0.5 if bourse(s, a) > 8 else 0
        soin -= 0.15 * (i["auto"] >= 95)  # personne ne passe : une panne lente ne se voit pas
        if i["auto"] >= 95 and i["etat"] < 22 and not i.get("muette"):
            i["muette"] = True
            fait(s, m, "silence", c.region, f"{nommer(i)} automatique {de_qui(s, a)} {lieu(c)} : les rapports restent bons, mais plus rien n'arrive")
        i["etat"] = round(max(0, min(100, i["etat"] - 0.45 + soin + 0.1 * (i.get("solide", 60) > 60))), 1)
        if i["etat"] <= 5:
            del s["infras"][id_]
            continue
        if i["type"] == "mine" and r.random() < 0.02:
            _user(s, m, c.id, a, 1)
        if r.random() < 0.0025 * (1.3 - i.get("solide", 60) / 100) * (150 - i["etat"]) / 60:
            _accident(s, m, r, id_, i, c)


def _accident(s, m, r, id_, i, c):
    a, v = i["proprio"], valeurs(s, m, i["proprio"])
    o = maison(s, a)
    morts = round(r.paretovariate(1.1) * 6 * (1.4 - v["vie"] / 100) / (1 + 0.3 * s["effets"].get(c.region, {}).get("hopital", 0)))
    morts = round(morts * (1.05 - i["auto"] / 100))  # là où il n'y a personne, il ne meurt personne
    i["etat"] = max(6, i["etat"] - 40)
    chef = a if a in s["ames"] else s["orgs"][o]["dirigeant"]
    s["orgs"][o]["opinion"] = max(0, s["orgs"][o]["opinion"] - min(25, morts / 6))
    if morts < 40:
        return
    n = fait(s, m, "catastrophe", c.region, f"{min(morts, 4000)} morts {lieu(c)} : {nommer(i)}, propriété {de_qui(s, a)}", qui=o, morts=min(morts, 4000))
    f = FACTION.get(c.region)
    if f:
        H.modifier(m, f"{f}.soutien", -4, n["id"])
    if chef in s["ames"]:
        p = s["ames"][chef]
        if p["traits"]["orgueil"] - p["traits"]["empathie"] > 25:  # certains apprennent, d'autres nient
            A.vivre(p, m["mois"], f"a nié sa part dans les morts {lieu(c)}", verite=-15, vie=-5)
            s["orgs"][o]["franchise"] = max(5, s["orgs"][o]["franchise"] - 6)
        else:
            A.vivre(p, m["mois"], f"a compté les morts {lieu(c)}", vie=22, temps=10)


def de_qui(s, a):
    if a in s["orgs"]:
        return de(org(s, a))
    n = nom_de(s, a)
    return ("d'" if n[0] in "AEIOUÉÈHaeiou" else "de ") + n


def a_qui(s, a):
    return a_(org(s, a)) if a in s["orgs"] else "à " + nom_de(s, a)


def habiter(s, m, r):
    """Les gens vont où il y a de la place et de quoi vivre ; les lieux prospèrent, s'éloignent ou se vident."""
    for l in LIEUX:
        siens = [(h, y) for h, y in s["habitats"].items() if y["region"] == l]
        if l == "Terre":
            for h, y in siens:
                y["population"] = round(y["population"] + 0.02 * (0.95 * y["loge"] - y["population"]), 2)
                _entretenir(s, m, r, h, y, 1)
            continue
        if not siens:
            continue
        pop, loge = s["population"][l] * 1000, sum(y["loge"] for _, y in siens)
        place = max(0, 0.97 * loge - pop)
        stock = s["stocks"][l]
        vivable = sum(min(60, stock[k]) for k in stock) / len(stock) / 60 if stock else 1
        sante = sum(y["sante"] * y["population"] for _, y in siens) / max(0.001, sum(y["population"] for _, y in siens))
        neufs = 0.0003 * pop * vivable * (place > 0) * (sante - 25) / 45  # là où l'on s'use, il meurt plus de gens qu'il n'en naît
        venus = min(place * 0.02, 0.0006 * pop + 0.3) * vivable                    # ils viennent surtout de la Terre
        s["population"][l] += (neufs + venus) / 1000
        s["population"]["Terre"] -= venus / 1000
        pop = s["population"][l] * 1000
        poids = {h: y["loge"] * (0.4 + 0.6 * y["etat"] / 100) * (0.5 + NATURES[y["nature"]].confort / 100) for h, y in siens}
        total = sum(poids.values())
        for h, y in siens:
            jeune = m["mois"] - y["ne"] < 60 and m["mois"] > 120
            y["population"] = round(y["population"] + (0.05 if jeune else 0.1) * (pop * poids[h] / total - y["population"]), 2)
        ecart = pop / max(0.001, sum(y["population"] for _, y in siens))
        for h, y in siens:
            y["population"] = round(y["population"] * ecart, 2)
            if y["proprio"] not in s["orgs"] and y["proprio"] not in s["ames"]:
                y["proprio"] = max(au(s, l), key=lambda o: s["orgs"][o]["influence"])
            _entretenir(s, m, r, h, y, vivable)
            if y["etat"] < 12 and y["population"] < 400:
                _abandonner(s, m, h)
                continue
            _s_eloigner(s, m, r, h, y)


def _entretenir(s, m, r, h, y, vivable):
    """On ajoute les pièces qui manquent, une par une. Une pièce vitale en retard use tout le reste."""
    corps, ici = generer(s["graine"])[y["corps"]], activites(s, y["corps"])
    besoin, riche = programme(corps, y["nature"], y["valeurs"], y["population"], ici, y["auto"]), bourse(s, y["proprio"]) > 6
    for p, n in besoin.items():
        a = y["pieces"].get(p, 0)
        if a < n and p in y.get("livraison", {}).get("manque", ()) and m["mois"] - y["ne"] < 60 and r.random() > 0.05:
            continue  # ce que les machines ont raté est pris dans la roche : il faut tout rouvrir
        if a < n and (riche or r.random() < 0.3):
            y["pieces"][p] = min(n, a + 1 + n // 25)
    if r.random() < 0.006 * (1.5 - y["etat"] / 100):
        _avarie(s, m, r, y, corps)
    _equiper(s, m, r, y, corps, ici, riche)
    part, pire = couverture(y["pieces"], besoin)
    y["manque"] = pire if part < 0.9 else None
    soin = (0.6 if riche else -0.2) + 0.002 * y["auto"]
    y["etat"] = round(max(0, min(100, y["etat"] + soin - 2.5 * (1 - part) - 0.9 * (vivable < 0.45) - 0.4 * (y["population"] > 1.1 * y["loge"]) - 0.2)), 1)


def _equiper(s, m, r, y, corps, ici, riche):
    """Le matériel s'use et se remplace. Pour le travail, l'argent suffit ; pour le long séjour, il faut encore y tenir."""
    voulus, tient = equipements_voulus(corps, y["nature"], y["pieces"], ici), soin_du_sejour(valeurs(s, m, y["proprio"]))
    e = y["equipements"]
    for k in list(e):
        e[k] = min(100, e[k] + (1 if riche and r.random() < (0.75 if k in TRAVAIL else tient) else -2))
        if e[k] <= 5 or k not in voulus:
            del e[k]
    absents = [k for k in voulus if k not in e]
    if absents and riche and r.random() < 0.5:
        k = r.choice(absents)
        if k in TRAVAIL or r.random() < tient - 0.3:
            e[k] = 90
    vers, y["use"] = sejour(e, voulus, corps, y["nature"])
    y["sante"] = round(y["sante"] + 0.02 * (vers - y["sante"]), 2)
    if y["sante"] < 38 and y["population"] > 1 and m["mois"] - y.get("plainte", -999) > 180:
        y["plainte"] = m["mois"]
        n = fait(s, m, "usure", y["region"], f"{a_ville(y['nom'])}, {lieu(corps, y['nature'])}, {USURES[y['use']][1]}, faute d'équipement pour une vie entière")
        y["autonomie"] = min(100, y["autonomie"] + 10)
        o = maison(s, y["proprio"])
        s["orgs"][o]["opinion"] = max(0, s["orgs"][o]["opinion"] - 6)
        if FACTION.get(y["region"]):
            H.modifier(m, f"{FACTION[y['region']]}.soutien", -2, n["id"])


def _avarie(s, m, r, y, corps):
    """Une pièce cède, à la façon dont elle peut céder là où elle est."""
    p = r.choice([p for p in y["pieces"] if p in PIECES and PIECES[p].risques])
    for k in [k for k in y["equipements"] if EQUIPEMENTS[k].piece == p]:
        y["equipements"][k] = max(6, y["equipements"][k] - 30)
    perdues = max(1, round(y["pieces"][p] * r.uniform(0.1, 0.4)))
    y["pieces"][p] = max(0, y["pieces"][p] - perdues)
    y["etat"] = max(0, y["etat"] - 8)
    vente = y.get("livraison")
    if vente and vente["manque"] and not vente["avoue"]:
        vente["avoue"], o = True, maison(s, y["proprio"])
        fait(s, m, "ecart", y["region"], f"{a_ville(y['nom'])}, une avarie révèle {_n_pieces(vente['manque'])} qu'on disait conforme et qui n'a jamais été finie" if sum(vente["manque"].values()) == 1 else f"{a_ville(y['nom'])}, une avarie révèle {_n_pieces(vente['manque'])} déclarées conformes et jamais finies", qui=o)
        s["orgs"][o]["franchise"], s["orgs"][o]["opinion"] = max(5, s["orgs"][o]["franchise"] - 10), max(0, s["orgs"][o]["opinion"] - 10)
        y["autonomie"] = min(100, y["autonomie"] + 8)
    if not PIECES[p].vitale or y["population"] < 1:
        return
    morts = round(r.paretovariate(1.2) * 4 * (1.4 - y["valeurs"]["vie"] / 100))
    if morts < 40:
        return
    n = fait(s, m, "catastrophe", y["region"], f"{r.choice(PIECES[p].risques)} {a_ville(y['nom'])}, {lieu(corps, y['nature'])} : {min(morts, round(y['population'] * 100)):_} morts".replace("_", " "), qui=maison(s, y["proprio"]), morts=min(morts, round(y["population"] * 100)))
    y["autonomie"] = min(100, y["autonomie"] + 6)
    o = maison(s, y["proprio"])
    s["orgs"][o]["opinion"] = max(0, s["orgs"][o]["opinion"] - 8)
    chef = y["proprio"] if y["proprio"] in s["ames"] else s["orgs"][o]["dirigeant"]
    if chef in s["ames"]:
        A.vivre(s["ames"][chef], m["mois"], f"a vu mourir {y['nom']}", vie=14, temps=6)
    return n


def _abandonner(s, m, h):
    y = s["habitats"].pop(h)
    s["ruines"].append(y["nom"])
    ailleurs = [x for x in s["habitats"].values() if x["region"] == y["region"]]
    if ailleurs:
        max(ailleurs, key=lambda x: x["loge"])["population"] += y["population"]
    fait(s, m, "abandon", y["region"], f"{y['nom']} est abandonnée ; {max(1, round(y['population'] * 1000)):_} personnes cherchent où aller".replace("_", " "))


def _s_eloigner(s, m, r, h, y):
    """Loin, mal entretenu, gouverné par des gens qui ne lui ressemblent pas : un lieu finit par vouloir décider seul."""
    a = y["proprio"]
    v = valeurs(s, m, a)
    ecart = 1 - A.accord(y["valeurs"], v)
    y["autonomie"] = round(max(0, min(100, y["autonomie"] + 0.32 * ecart + 0.0035 * y["valeurs"]["liberte"] + 0.2 * (y["etat"] < 45) + 0.12 * (y["sante"] < 45) - 0.28)), 1)
    if r.random() < 0.05:  # la vie sur place change les gens
        k = r.choice(("liberte", "essor", "corps", "vie", "partage"))
        y["valeurs"][k] = round(A.borne(y["valeurs"][k] + r.choice((3, 3, -3)) + (3 if k == "corps" and y["nature"] == "roche_creuse" else 0)))


def decouvrir_le_systeme(s, r):
    """Ce que l'on croit savoir des astres en 2155 : les grands sont connus, un petit sur quatre a été sondé."""
    s["astres"] = {}
    for id_, c in generer(s["graine"]).items():
        grand = c.rayon > 100
        sonde = grand or r.random() < 0.25
        s["astres"][id_] = {"intact": 100.0 if id_ != "terre" else 46.0, "statut": "libre", "auteur": None,
                            "annonce": {k: max(1, min(99, round(v + r.gauss(0, 5 if grand else 12)))) for k, v in c.gisements.items()} if sonde else {}}


def peupler(s, m, r):
    """Les habitats de 2155. Ils suivent les mêmes règles que les suivants : un acteur, un astre, une façon d'y vivre."""
    corps = generer(s["graine"])
    combien = {"Lune": (5, 8), "Vénus": (3, 5), "Mars": (6, 10), "Ceinture": (6, 10), "Confins": (2, 4), "Terre": (4, 7)}
    for l, bornes in combien.items():
        n, total = r.randint(*bornes), s["population"][l] * 1000 if l != "Terre" else 4000
        parts = sorted((min(6, r.paretovariate(1.3)) for _ in range(n)), reverse=True)  # une capitale, pas une ville unique
        fondateurs = [o for o in au(s, l) if org(s, o).genre not in ("media", "banque", "reseau")]
        for i, part in enumerate(parts):
            o = r.choice(fondateurs)
            v = valeurs(s, m, o)
            choix = [(note_habitat(s, v, org(s, o).camp, c, nat, 0) + r.gauss(0, 14), c.id, nat) for c in corps.values()
                     if c.region == l and occupes(s, c.id) < _place(c, s) and (s["astres"][c.id]["annonce"] or l == "Terre") for nat in natures_possibles(c)
                     if total * part / sum(parts) < (1e9 if l == "Terre" else 700 if nat in ("roche_creuse", "orbitale") or c.rayon < 100 else 1500 if c.rayon < 1000 else 1e9)]  # on ne loge pas un million de personnes dans une roche
            if not choix:
                continue
            _, c, nat = max(choix)
            h = fonder(s, m, r, c, nat, o, total * part / sum(parts), total * part / sum(parts) / r.uniform(0.72, 0.92))
            s["habitats"][h] |= {"ne": -r.randint(24, 480), "etat": float(r.randint(60, 95)), "autonomie": float(r.randint(5, 45))}
            s["astres"][c]["intact"] = round(max(20, s["astres"][c]["intact"] - NATURES[nat].empreinte * (1 if l != "Terre" else 0.1)), 1)


def equiper(s, m, r):
    """Mines, usines et ports de 2155, avec leurs propriétaires."""
    corps = generer(s["graine"])
    for ressource, sites in DEPART.items():
        type_ = FABRIQUE[ressource]
        for l, n, toujours in sites:
            faits = [o for o in toujours if o in s["orgs"]]
            autres = [o for o in au(s, l) if o not in faits and org(s, o).genre in ("corporation", "etat", "syndicat", "onu")]
            faits += r.sample(autres, min(len(autres), max(0, n - len(faits))))
            for o in faits:
                riches = [c for c in corps.values() if c.region == l and c.gisements.get(ressource, 0) >= 20 and s["astres"][c.id]["annonce"]]
                c = r.choice(sorted(riches, key=lambda c: -c.gisements[ressource])[:4]).id if type_ == "mine" else CENTRES[l]
                a = o
                magnats = [p for p, x in s["ames"].items() if x["org"] == o and x["metier"] == "industriel"]
                if magnats and r.random() < 0.3:
                    a = r.choice(magnats)
                poser(s, type_, c, a, -r.randint(12, 300), ressource, 1 if o == "derive" else r.randint(2, 3), r.randint(60, 98))
    for l in LIEUX:
        gens = [o for o in au(s, l) if org(s, o).genre not in ("reseau", "media")]
        for type_ in ("port", "relais", "hopital", "laboratoire") + (("chantier_naval",) if l in ("Terre", "Lune") else ()):
            for _ in range(2 if l == "Terre" else 1):
                if l == "Confins" and type_ in ("hopital", "port"):
                    continue
                o = max(r.sample(gens, min(4, len(gens))), key=lambda o: sum(p * s["orgs"][o]["culture"][k] for k, p in INFRAS[type_][4].items()))
                poser(s, type_, CENTRES[l], o, -r.randint(12, 300), None, 1, r.randint(60, 98))
    confier(s, m, True)
    for h in s["habitats"].values():  # ce que des années de soin, ou de négligence, y ont laissé
        c, ici = corps[h["corps"]], activites(s, h["corps"])
        h["pieces"] = programme(c, h["nature"], h["valeurs"], h["population"], ici, h["auto"])
        voulus, tient = equipements_voulus(c, h["nature"], h["pieces"], ici), soin_du_sejour(h["valeurs"])
        h["equipements"] = {k: r.randint(40, 95) for k in voulus if r.random() < (0.85 if k in TRAVAIL else tient)}
        h["sante"], h["use"] = sejour(h["equipements"], voulus, c, h["nature"])
    bilan(s)


