"""Ce que l'on construit dans le système solaire, qui le possède, et où l'on vit.

La plupart des astres restent déserts. On n'ouvre un site que si quelqu'un le veut assez, peut le payer, et
trouve sur place une façon de vivre qui convient à l'astre. Le propriétaire est une organisation ou une personne.
"""

from functools import lru_cache
from math import cos, exp, pi, sqrt

from chantier import histoire as H

from . import ames as A
from .catalogue import BESOINS, FACTION, LIEUX, a as a_, a_ville, au, de, org
from .pieces import EQUIPEMENTS, PIECES, TRAVAIL, USURES, couverture, equipements_voulus, programme, sejour, service
from .plans import DEFENSES, NATURES, OBJECTIFS, armer, concevoir, cout, force, natures_possibles, soin_du_sejour
from .systeme import EXTRAITS, generer, lieu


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
            ua, ans, phase = c.ua, c.ua ** 1.5, _phase(str(c.ua) if c.region == "Confins" and (c.genre in ("géante", "lune") or c.id == "pluton") else c.id)  # les lunes d'une même planète voyagent ensemble
    return ua, 2 * pi * (phase + mois / 12 / ans)


def trajet(s, a, b, mois):
    """Distance en unités astronomiques entre deux ports, astres ou habitats."""
    (ra, pa), (rb, pb) = _position(s, a, mois), _position(s, b, mois)
    d = sqrt(max(0, ra * ra + rb * rb - 2 * ra * rb * cos(pa - pb)))
    return max(d, 0 if a == b else 0.0001 if d > 0 else 0.0026)


def escales(s):
    """Les habitats connus où l'on peut accoster."""
    return [{"id": h, **{k: x[k] for k in ("nom", "corps", "region", "nature", "proprio", "population")}} for h, x in s["habitats"].items() if not x.get("secret")]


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


def menace(m, region):
    """De 0 à 100 : la pire hostilité qui vise ce lieu. Les Confins n'ont personne pour les défendre."""
    f = FACTION.get(region)
    return max(v for k, v in m["hostilite"].items() if f in k.split("|")) if f else 45


def objectif_de(s, m, r, a, corps):
    """Pourquoi bâtir là : ce que l'on est, ce que l'astre contient, et ce que l'on craint."""
    o, c, v = maison(s, a), generer(s["graine"])[corps], valeurs(s, m, a)
    x, riche = org(s, o), max(s["astres"][corps]["annonce"].values(), default=0)
    if x.genre == "reseau":
        return "cacher"
    if "solitude" in s["orgs"][o]:  # une communauté sait pourquoi elle est partie
        return s["orgs"][o]["but"]
    envies = {k: 8 + 34 * (x.genre in b.genres) + 26 * (x.camp in b.camps) for k, b in OBJECTIFS.items() if k != "cacher"}
    envies["extraire"] *= riche / 60 if riche >= 25 else 0
    envies["etudier"] += 30 * ("vivant" in c.traits)
    envies["commercer"] += 15 * (corps == CENTRES[c.region])
    envies["garder"] += 0.5 * max(0, menace(m, c.region) - 50)
    envies["accueillir"] += 25 * max(0, s["plein"].get(c.region, 0) - 0.8) + 0.1 * v["partage"]
    envies["partir"] += 0.2 * v["essor"]
    return r.choices(list(envies), [max(0.5, n) for n in envies.values()])[0]


def fonder(s, m, r, corps, nature, proprio, population=0.0, loge=None, pieces=None, objectif=None, budget=None, communaute=None):
    """Ouvre un habitat d'après un plan. population et loge sont en milliers."""
    c, v = generer(s["graine"])[corps], valeurs(s, m, proprio)
    id_ = f"h{s['naissances']}"
    s["naissances"] += 1
    s["habitats"][id_] = {"id": id_, "nom": _nom_de_ville(s, r, camp_de(s, proprio), corps), "corps": corps, "region": c.region, "nature": nature, "proprio": proprio, "fondateur": nom_de(s, proprio), "ne": m["mois"],
                          "population": round(population, 2), "loge": 1.0, "etat": 85.0, "autonomie": 15.0, "valeurs": {k: round(x * 0.8 + r.gauss(0, 10)) for k, x in v.items()}}
    h = s["habitats"][id_]
    faits_ici = activites(s, corps)
    h["auto"] = A.part_des_machines(s, m, proprio)
    x = org(s, maison(s, proprio))
    plan = concevoir(r, c, objectif or objectif_de(s, m, r, proprio, corps), budget or cout(c, nature), x.camp, x.genre, h["valeurs"], nature, menace(m, c.region), h["auto"],
                     not A.refuse_les_machines(s, proprio), faits_ici, h["population"], loge, pacifique(s, proprio))
    h |= plan | {"pieces": pieces or plan["pieces"], "manque": None, "origine": {"camp": x.camp, "genre": x.genre, "lieu": x.lieu, "par": x.nom, "statut": "officiel"}}
    if h["objectif"] == "cacher":
        h["secret"], h["origine"]["statut"] = True, "clandestin"
        if x.genre != "reseau":
            h["branche"] = {"but": r.choice(list(BRANCHES)), "contrat": mandant(s, maison(s, proprio), r.random() < 0.35)}
    if communaute:
        h["communaute"] = communaute
    h["sante"], h["use"] = 80.0, sejour(h["equipements"], equipements_voulus(c, nature, h["pieces"], faits_ici), c, nature)[1]  # la santé de ceux qui restent, et ce qui la mine le plus
    return id_


def pacifique(s, a):
    return "non_violence" in s["orgs"][maison(s, a)].get("principes", ())


# --- Loin des autres, ou loin des regards --------------------------------------------------
SOLITUDE = {"reseau": 75, "culte": 45, "laboratoire": 30, "ong": 10, "etat": 12, "corporation": 12, "cite": 25}
ENTREPRISES = ("corporation", "banque", "laboratoire")
BRANCHES = {  # ce que cache une branche que l'on n'avoue pas
    "armes": "un arsenal hors registre", "recherche": "un laboratoire dont les essais sont interdits ailleurs", "prison": "une prison sans registre", "reserves": "un entrepôt de stocks jamais déclarés", "ecoute": "un poste d'écoute",
}


def solitude(s, a):
    """De 0 à 100 : le besoin d'être loin des autres, ou hors de leur vue."""
    e, x = s["orgs"][maison(s, a)], org(s, maison(s, a))
    return e["solitude"] if "solitude" in e else A.borne(SOLITUDE.get(x.genre, 5) + 0.12 * e["culture"]["liberte"], 0, 100)


def portee(ecart, seul):
    """Chance relative de s'installer à cette distance (en unités astronomiques) : elle s'effondre, sauf pour qui cherche la solitude."""
    return exp(-ecart / (3 + 0.4 * seul)) * (1 + seul / 100 * min(3, ecart / 5))


def tirer_des_astres(s, r, a, combien, seul=None):
    """Quelques astres auxquels on pense, les proches plus souvent que les lointains."""
    corps, d = generer(s["graine"]), LIEUX[org(s, maison(s, a)).lieu][0]
    seul = solitude(s, a) if seul is None else seul
    return sorted(corps, key=dict(zip(corps, [-(r.random() ** k) for k in _exposants(s["graine"], d, seul)])).get)[:combien]


@lru_cache(maxsize=2048)
def _exposants(graine, d, seul):
    """Pour un tirage pondéré sans remise : un par astre. Mémorisés, car on y pense des milliers de fois par partie."""
    return [1 / portee(abs(c.ua - d), seul) for c in generer(graine).values()]


def a_decouvert(s, o):
    """Cet organisme possède-t-il quelque chose que tout le monde peut voir ?"""
    return any(maison(s, x["proprio"]) == o for x in (*s["infras"].values(), *(h for h in s["habitats"].values() if not h.get("secret"))))


def mandant(s, o, cherche=True):
    """L'État qui couvrirait une branche secrète de cette entreprise, ou None."""
    if not cherche or org(s, o).genre not in ENTREPRISES:
        return None
    etats = [e for e in s["orgs"] if e != o and (org(s, e).genre == "etat" or e in s["pouvoir"].values()) and s["ententes"][A.cle(o, e)] > 15]
    return max(etats, key=lambda e: (s["ententes"][A.cle(o, e)], e), default=None)


def peut_cacher(s, o):
    """Une société secrète, un État, ou une entreprise qui a pignon sur rue. Sans façade, il lui faut un contrat d'État."""
    g = org(s, o).genre
    return g in ("reseau", "etat", "onu") or g in ENTREPRISES and (a_decouvert(s, o) or mandant(s, o) is not None)


def _envie_de_cacher(s, m, a):
    o = maison(s, a)
    return 0.2 * (100 - valeurs(s, m, a)["verite"]) / 200 if org(s, o).genre != "reseau" and peut_cacher(s, o) else 0


def _choisir_une_cache(s, r, a, moyens):
    """Un petit corps désert, ou l'ombre d'un plus grand. La branche tient plus à la discrétion que la maison."""
    corps = generer(s["graine"])
    for c in (corps[i] for i in tirer_des_astres(s, r, a, 40, min(100, solitude(s, a) + 35))):
        natures = [n for n in ("roche_creuse", "orbitale") if n in natures_possibles(c)]
        if c.id != "terre" and natures and not occupes(s, c.id) and s["astres"][c.id]["statut"] != "réserve" and cout(c, natures[0]) <= moyens:
            return c, natures[0]
    return None


def activites(s, corps):
    """Ce que l'on fait sur un astre, d'après ce qui y est bâti."""
    ici = {i["ressource"] if i["type"] == "mine" else "recherche" for i in s["infras"].values() if i["corps"] == corps and i["type"] in ("mine", "laboratoire")}
    return sorted(ici | ({"recherche"} if "vivant" in generer(s["graine"])[corps].traits else set()))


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


def note_habitat(s, v, camp, c, nature, mois, seul=0):
    """L'envie de vivre là : ce qu'on y trouve, ce qu'on y risque, ce que l'on est."""
    n, a = NATURES[nature], s["astres"][c.id]
    riche = max((x for x in a["annonce"].values()), default=0)
    note = 0.35 * riche + 0.4 * n.confort + 22 * (camp in n.camps) - 0.35 * c.radiation * (1 + v["vie"] / 150) - 5 * (1 - 0.8 * seul / 100) * c.ua ** 0.6 - (6 if c.id == "terre" else 4) * occupes(s, c.id)
    note += 0.25 * v["essor"] * min(1, c.ua / 3)                              # le lointain attire ou décourage
    note -= n.empreinte * v["ecologie"] / 12 * (3 if "vivant" in c.traits and c.id != "terre" else 1)
    note += (10 if c.g > 0.3 else -8 if c.g < 0.03 and nature != "anneau" else 0) * (1 - v["corps"] / 100)  # la pesanteur compte pour un corps non modifié
    return note + 6 * min(3, sum(i["corps"] == c.id for i in s["infras"].values()))


def idees(s, m, r, a):
    """Les projets auxquels l'acteur pense : [(note, coût, projet)]. Il ne connaît que les gisements annoncés."""
    v, mois, corps = valeurs(s, m, a), m["mois"], generer(s["graine"])
    x = org(s, maison(s, a))
    projets, chez, seul = [], x.lieu, solitude(s, a)
    en_cours = [(p["type"], p["ressource"]) for p in s["chantiers"] if p["quoi"] in ("infra", "installer")]
    habites = {}
    for h in s["habitats"].values():
        habites.setdefault(h["region"], set()).add(h["corps"])
    for ressource, type_ in FABRIQUE.items():
        manque = max((100 - s["stocks"][l][ressource] for l in s["stocks"] if ressource in s["stocks"][l]), default=0)
        nom, cout, _, empreinte, gouts = INFRAS[type_]
        envie = 0.75 * manque - max(0, 38 - manque) + sum(p * v[k] for k, p in gouts.items()) + 12 * (x.genre == "corporation" or a in s["ames"]) - 16 * en_cours.count((type_, ressource))
        if type_ == "mine":
            sites = [c for c in tirer_des_astres(s, r, a, 14) if s["astres"][c]["annonce"].get(ressource, 0) >= 35 and s["astres"][c]["statut"] != "réserve"]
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
        for c in tirer_des_astres(s, r, a, 10):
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
        for c in dict.fromkeys((CENTRES[chez], *tirer_des_astres(s, r, a, 8))):  # sans ensemble : son ordre changerait d'un lancement à l'autre
            k = corps[c]
            if occupes(s, c) >= _place(k, s) or s["astres"][c]["statut"] == "réserve":
                continue
            for nature in natures_possibles(k):
                note = note_habitat(s, v, x.camp, k, nature, mois, seul) - 18 - 3.5 * (c not in habites.get(k.region, ())) * len(habites.get(k.region, ())) + 30 * (s["plein"].get(k.region, 0) - 0.7)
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
    if p["quoi"] == "habitat":  # ce que l'on a de trop va aussi dans les murs, le confort et les canons
        p["objectif"] = objectif_de(s, m, r, a, p["corps"])
        if r.random() < _envie_de_cacher(s, m, a) and (ou := _choisir_une_cache(s, r, a, bourse(s, a))):
            p |= {"objectif": "cacher", "corps": ou[0].id, "nature": ou[1]}
            cout = _prix(*ou)
        cout += 0.45 * (bourse(s, a) - cout)
    soin = 1 + v["temps"] / 300  # bâtir pour longtemps est plus lent
    bourse(s, a, -cout)
    p |= {"proprio": a, "budget": cout, "debut": m["mois"], "fin": m["mois"] + round(duree * soin / (1 + 0.1 * min(4, s["effets"].get("Lune", {}).get("chantier_naval", 0)))), "solide": round(60 + 0.3 * v["temps"] + 0.1 * v["vie"])}
    s["chantiers"].append(p)
    return p


def _prix(c, nature):  # projeter() nomme déjà « cout » ce qu'il dépense
    return cout(c, nature)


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
            poser_un_germe(s, m, r, c, p["nature"], a, p.get("objectif"), p.get("budget"))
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


def poser_un_germe(s, m, r, c, nature, a, objectif=None, budget=None):
    """Des machines se posent d'abord et bâtissent sans air ni lumière. Ceux qui n'en veulent pas envoient des pionniers."""
    v, humains = valeurs(s, m, a), A.refuse_les_machines(s, a)
    doctrine = "mains" if humains else "prudente" if v["vie"] + v["temps"] > 45 else "double" if bourse(s, a) > 60 else "locale" if v["partage"] > 0 else "large"
    objectif = objectif or objectif_de(s, m, r, a, c.id)
    id_ = f"g{s['naissances']}"
    s["naissances"] += 1
    s["sites"][id_] = {"corps": c.id, "region": c.region, "nature": nature, "proprio": a, "doctrine": doctrine, "phase": "bâtir", "ne": m["mois"], "fin": None, "bati": {}, "rate": {},
                       "objectif": objectif, "budget": budget, "besoin": programme(c, nature, v, 1.0, activites(s, c.id), A.part_des_machines(s, m, a), objectif)}
    if objectif == "cacher":
        s["sites"][id_]["secret"] = True
        return id_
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
                g.get("secret") or fait(s, m, "silence", c.region, f"le germe {de_qui(s, a)} {lieu(c, g['nature'])} ne répond plus ; ses derniers rapports disaient que tout allait bien")
            elif g["doctrine"] == "mains" and r.random() < 0.006 * (1.3 - v["vie"] / 200):
                g.get("secret") or fait(s, m, "catastrophe", c.region, f"{r.randint(3, 38)} pionniers {de_qui(s, a)} meurent {lieu(c, g['nature'])} en bâtissant ce que d'autres confient à des machines")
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
    h = fonder(s, m, r, c.id, g["nature"], a, population=0.2, pieces={p: n - manque.get(p, 0) for p, n in g["besoin"].items()}, objectif=g["objectif"], budget=g["budget"])
    y = s["habitats"][h]
    avoue = r.random() * 100 < s["orgs"][maison(s, a)]["franchise"]
    y["livraison"] = {"promis": sum(g["besoin"].values()), "rate": sum(g["rate"].values()), "manque": manque, "avoue": avoue}
    if y["parts"]["travail"] >= 13 and r.random() < 0.6:  # de quoi ouvrir le travail pour lequel on est venu
        riche = max(s["astres"][c.id]["annonce"], key=s["astres"][c.id]["annonce"].get, default=None)
        type_ = {"extraire": "mine", "etudier": "laboratoire", "commercer": "port", "produire": "usine"}.get(y["objectif"])
        if type_ and (type_ != "mine" or riche):
            poser(s, type_, c.id, a, m["mois"], {"mine": riche, "usine": "pièces"}.get(type_))
    if y.get("secret"):
        return
    n = fait(s, m, "fondation", c.region, f"{nom_de(s, a)} {A.verbe(s, a, 'fonde', 'fondent') if a in s['orgs'] else 'fonde'} {y['nom']} {lieu(c, y['nature'])}, {NATURES[y['nature']].nom} : {OBJECTIFS[y['objectif']].nom}, pour {OBJECTIFS[y['objectif']].idee}", habitat=h)
    if a in s["ames"]:
        A.combler(s["ames"][a], "reconnaissance", 40)
        A.vivre(s["ames"][a], m["mois"], f"a fondé {y['nom']}", essor=6, temps=4)
    if avoue and sum(manque.values()) > 0.1 * y["livraison"]["promis"]:
        fait(s, m, "ecart", c.region, f"{nom_de(s, a)} {A.verbe(s, a, 'reconnaît', 'reconnaissent') if a in s['orgs'] else 'reconnaît'} que les machines ont manqué {_n_pieces(manque)} sur {y['livraison']['promis']} {a_ville(y['nom'])}", [n["id"]], qui=maison(s, a), habitat=h)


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
        fait(s, m, "gisement", c.region, f"{org(s, o).nom} {A.verbe(s, o, 'annonce', 'annoncent')} un gisement exceptionnel {lieu(c)} : {k}", qui=o, ressource=k, corps=c.id)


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
        poids = {h: y["loge"] * (0.4 + 0.6 * y["etat"] / 100) * (0.7 + y.get("peuple", {}).get("espoir", 50) / 170) * (0.5 + NATURES[y["nature"]].confort / 100) for h, y in siens}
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
    besoin, riche = programme(corps, y["nature"], y["valeurs"], y["population"], ici, y["auto"], y["objectif"]), bourse(s, y["proprio"]) > 6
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
    voulus, tient = equipements_voulus(corps, y["nature"], y["pieces"], ici), min(0.97, soin_du_sejour(valeurs(s, m, y["proprio"])) + y["soin"])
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
    if y["sante"] < 38 and not y.get("secret") and y["population"] > 1 and m["mois"] - y.get("plainte", -999) > 180:
        y["plainte"] = m["mois"]
        n = fait(s, m, "usure", y["region"], f"{a_ville(y['nom'])}, {lieu(corps, y['nature'])}, {USURES[y['use']][1]}, faute d'équipement pour une vie entière", qui=maison(s, y["proprio"]), habitat=y["id"])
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
    if vente and vente["manque"] and not vente["avoue"] and not y.get("secret"):
        vente["avoue"], o = True, maison(s, y["proprio"])
        fait(s, m, "ecart", y["region"], f"{a_ville(y['nom'])}, une avarie révèle {_n_pieces(vente['manque'])} qu'on disait conforme et qui n'a jamais été finie" if sum(vente["manque"].values()) == 1 else f"{a_ville(y['nom'])}, une avarie révèle {_n_pieces(vente['manque'])} déclarées conformes et jamais finies", qui=o, habitat=y["id"])
        s["orgs"][o]["franchise"], s["orgs"][o]["opinion"] = max(5, s["orgs"][o]["franchise"] - 10), max(0, s["orgs"][o]["opinion"] - 10)
        y["autonomie"] = min(100, y["autonomie"] + 8)
    if not PIECES[p].vitale or y["population"] < 1 or y.get("secret"):
        return
    morts = round(r.paretovariate(1.2) * 4 * (1.4 - y["valeurs"]["vie"] / 100))
    if morts < 40:
        return
    n = fait(s, m, "catastrophe", y["region"], f"{r.choice(PIECES[p].risques)} {a_ville(y['nom'])}, {lieu(corps, y['nature'])} : {min(morts, round(y['population'] * 100)):_} morts".replace("_", " "), qui=maison(s, y["proprio"]), morts=min(morts, round(y["population"] * 100)), habitat=y["id"])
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
    y.get("secret") or fait(s, m, "abandon", y["region"], f"{y['nom']} est abandonnée ; {max(1, round(y['population'] * 1000)):_} personnes cherchent où aller".replace("_", " "))


def _s_eloigner(s, m, r, h, y):
    """Loin, mal entretenu, gouverné par des gens qui ne lui ressemblent pas : un lieu finit par vouloir décider seul."""
    a = y["proprio"]
    v = valeurs(s, m, a)
    ecart = 1 - A.accord(y["valeurs"], v)
    y["autonomie"] = round(max(0, min(100, y["autonomie"] + 0.32 * ecart + 0.0035 * y["valeurs"]["liberte"] + 0.2 * (y["etat"] < 45) + 0.12 * (y["sante"] < 45) - 0.28)), 1)
    if r.random() < 0.05:  # la vie sur place change les gens
        k = r.choice(("liberte", "essor", "corps", "vie", "partage"))
        y["valeurs"][k] = round(A.borne(y["valeurs"][k] + r.choice((3, 3, -3)) + (3 if k == "corps" and y["nature"] == "roche_creuse" else 0)))


# --- Se défendre ---------------------------------------------------------------------------
def defense(s, id_):
    """Ce qu'un assaillant trouverait. force va de 0 à 1000 ; les défenses qui tirent et celles qui protègent sont mêlées."""
    y = s["habitats"][id_]
    d, etat = y["defenses"], round(y["garde"])
    ia = min(1000, 250 * (d.get("garde_ia", 0) > 0) + 150 * d.get("garde_ia", 0) + 4 * y["auto"]) if d.get("garde_ia") or y["automates"] or y["drones"] else 0
    return {"nom": y["nom"], "nature": y["nature"], "objectif": y["objectif"], "origine": y["origine"], "proprio": y["proprio"], "force": force(d, y["drones"], y["automates"], y["garnison"], etat),
            "defenses": [{"genre": k, "nom": DEFENSES[k].nom, "nombre": n, "etat": etat} for k, n in d.items()], "drones": y["drones"], "automates": y["automates"], "garnison": y["garnison"],
            "ia": ia, "protection": min(1000, 220 * d.get("durcissement", 0) + 120 * d.get("brouilleur", 0)), "civils": round(y["population"] * 1000)}


def endommager(s, m, id_, defenses=None, etat=0, morts=0, drones=0, automates=0, garnison=0, par=None):
    """Le résultat d'un assaut, dans le monde. Sans effet si l'habitat n'existe plus."""
    y = s["habitats"].get(id_)
    if not y:
        return
    for k, n in (defenses or {}).items():
        reste = y["defenses"].get(k, 0) - n
        y["defenses"] = {a: b for a, b in (y["defenses"] | {k: reste}).items() if b > 0}
    for k, n in (("drones", drones), ("automates", automates), ("garnison", garnison)):
        y[k] = max(0, y[k] - n)
    y["etat"], y["garde"] = max(0, y["etat"] - etat), max(10, y["garde"] - etat)
    y["population"] = max(0.01, round(y["population"] - morts / 1000, 3))
    y["attaque"] = m["mois"]
    if par in s["orgs"] and maison(s, y["proprio"]) in s["orgs"] and par != maison(s, y["proprio"]):
        k = A.cle(par, maison(s, y["proprio"]))
        s["ententes"][k] = max(-100, s["ententes"][k] - 25)


def veiller(s, m, r):
    """On entretient ses défenses, on en rachète quand on a peur, et les caches finissent par se voir."""
    corps = generer(s["graine"])
    for id_, y in list(s["habitats"].items()):
        a, peur = y["proprio"], menace(m, y["region"]) + 40 * (m["mois"] - y.get("attaque", -999) < 24)
        if y["defenses"] or y["garnison"]:
            y["garde"] = round(max(10, min(100, y["garde"] + (1.5 if bourse(s, a) > 6 else -0.8))), 1)
        if y["region"] != "Terre" and peur > 65 and bourse(s, a) > 25 and defense(s, id_)["force"] < 300 + 900 * OBJECTIFS[y["objectif"]].parts[3] + 3 * (peur - 65) and r.random() < 0.012 * OBJECTIFS[y["objectif"]].parts[3] * 10:
            x, points = org(s, maison(s, a)), 5
            bourse(s, a, -points)
            y["defenses"], drones, automates, gardes = armer(r, points, x.camp, x.genre, y["nature"], not A.refuse_les_machines(s, a), y["defenses"], pacifique(s, a))
            y["drones"], y["automates"], y["garnison"] = y["drones"] + drones, y["automates"] + automates, y["garnison"] + gardes
        if y.get("branche") and y.get("secret") and org(s, maison(s, a)).genre in ENTREPRISES and y["branche"]["contrat"] not in s["orgs"] and not a_decouvert(s, maison(s, a)):
            y["branche"]["contrat"] = mandant(s, maison(s, a))
            if y["branche"]["contrat"] is None:  # une entreprise sans façade ni protecteur : ses livres s'ouvrent
                reveler_la_cache(s, m, id_)
                continue
        if y.get("secret") and r.random() < 0.0025 + 0.015 * (m["mois"] - y.get("sortie", -999) < 6):
            reveler_la_cache(s, m, id_)
    if r.random() < 0.05:
        _razzia(s, m, r, corps)


def reveler_la_cache(s, m, id_, par=None):
    y, c = s["habitats"][id_], generer(s["graine"])[s["habitats"][id_]["corps"]]
    y.pop("secret")
    qui = par if par in s["orgs"] else s["pouvoir"].get(FACTION.get(y["region"])) or max(au(s, y["region"]), key=lambda o: s["orgs"][o]["influence"])
    if y.get("branche"):
        return _scandale(s, m, id_, y, c, qui)
    return fait(s, m, "cache", y["region"], f"{org(s, qui).nom} {A.verbe(s, qui, 'repère', 'repèrent')} {y['nom']}, une cache {de_qui(s, y['proprio'])}, {lieu(c, y['nature'])}", qui=maison(s, y["proprio"]), habitat=id_)


def _scandale(s, m, id_, y, c, qui):
    """Une branche que l'on n'avouait pas. Celui qui l'a commandée paie aussi."""
    o, b = maison(s, y["proprio"]), y["branche"]
    etat = b["contrat"] if b["contrat"] in s["orgs"] else None
    if qui in (o, etat):  # on ne se dénonce pas soi-même
        qui = max((x for x in s["orgs"] if x not in (o, etat) and org(s, x).genre in ("media", "ong", "onu")), key=lambda x: (s["orgs"][x]["influence"], x), default=qui)
    for x in (o, etat):
        if x:
            e = s["orgs"][x]
            e["franchise"], e["opinion"] = max(5, e["franchise"] - 12), max(0, e["opinion"] - 14)
            if x != qui:
                s["ententes"][A.cle(x, qui)] = max(-100, s["ententes"][A.cle(x, qui)] - 25)
    commande = f", sur commande {de(org(s, etat))}" if etat else ""
    return fait(s, m, "scandale", y["region"], f"{org(s, qui).nom} {A.verbe(s, qui, 'révèle', 'révèlent')} {lieu(c, y['nature'])} {BRANCHES[b['but']]}, que {org(s, o).nom} {A.verbe(s, o, 'cachait', 'cachaient')}{commande}", qui=o, habitat=id_, contre=qui)


def _dissuade(s, o):
    """On évite de piller qui possède de quoi raser une ville, quand on le sait."""
    return any(o in g and not g[o]["secret"] for g in s.get("armes", {}).get("detenteurs", {}).values())


def _razzia(s, m, r, corps):
    """Un réseau clandestin attaque ce qui vaut la peine et se défend mal."""
    pillards = [o for o in s["orgs"] if org(s, o).genre == "reseau"]
    if not pillards:
        return
    o = r.choice(pillards)
    bases = [y for y in s["habitats"].values() if y["objectif"] == "cacher" and maison(s, y["proprio"]) == o]
    proies = [(k, y) for k, y in s["habitats"].items() if y["region"] != "Terre" and not y.get("secret") and maison(s, y["proprio"]) != o and (not bases or r.random() < 0.3 or y["region"] in [b["region"] for b in bases])]
    if not proies:
        return
    k, y = max(r.sample(proies, min(5, len(proies))), key=lambda x: OBJECTIFS[x[1]["objectif"]].parts[1] * 600 - defense(s, x[0])["force"] - 500 * _dissuade(s, maison(s, x[1]["proprio"])))
    attaque = 120 + 3 * s["orgs"][o]["influence"] + sum(force(b["defenses"], b["drones"], b["automates"], b["garnison"], b["garde"]) for b in bases) / 3
    pris = r.random() < attaque / (attaque + defense(s, k)["force"])
    for b in bases:
        b["sortie"] = m["mois"]
    ou = f"{y['nom']}, {lieu(corps[y['corps']], y['nature'])}"
    if pris:
        stock = s["stocks"].get(y["region"], {})
        if stock:
            quoi = max(stock, key=stock.get)
            stock[quoi] = max(0, stock[quoi] - 12)
        bourse(s, o, 12)
        bourse(s, y["proprio"], -10)
        fait(s, m, "raid", y["region"], f"{org(s, o).nom} {A.verbe(s, o, 'pille', 'pillent')} {ou}", qui=o, habitat=k, reussi=True)
        endommager(s, m, k, {g: 1 for g in list(y["defenses"])[:2]}, 14, r.randint(0, 60), y["drones"] // 2, par=o)
    else:
        s["orgs"][o]["influence"] = max(3, s["orgs"][o]["influence"] - 5)
        fait(s, m, "raid", y["region"], f"{y['nom']}, {lieu(corps[y['corps']], y['nature'])}, repousse une attaque {de(org(s, o))}", qui=o, habitat=k, reussi=False)
        endommager(s, m, k, {}, 4, 0, y["drones"] // 4, par=o)


def decouvrir_le_systeme(s, r):
    """Ce que l'on croit savoir des astres en 2155 : les grands sont connus, un petit sur quatre a été sondé."""
    s["astres"] = {}
    for id_, c in generer(s["graine"]).items():
        grand = c.rayon > 100
        sonde = grand or r.random() < 0.25 / (1 + c.ua / 30)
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
            choix = [(note_habitat(s, v, org(s, o).camp, c, nat, 0, solitude(s, o)) + r.gauss(0, 14), c.id, nat) for c in corps.values()
                     if c.region == l and occupes(s, c.id) < _place(c, s) and (s["astres"][c.id]["annonce"] or l == "Terre") for nat in natures_possibles(c)
                     if total * part / sum(parts) < (1e9 if l == "Terre" else 700 if nat in ("roche_creuse", "orbitale") or c.rayon < 100 else 1500 if c.rayon < 1000 else 1e9)]  # on ne loge pas un million de personnes dans une roche
            if not choix:
                continue
            _, c, nat = max(choix)
            h = fonder(s, m, r, c, nat, o, total * part / sum(parts), total * part / sum(parts) / r.uniform(0.72, 0.92), budget=cout(corps[c], nat) * r.uniform(0.75, 2.2))
            s["habitats"][h] |= {"ne": -r.randint(24, 480), "etat": float(r.randint(60, 95)), "autonomie": float(r.randint(5, 45))}
            s["astres"][c]["intact"] = round(max(20, s["astres"][c]["intact"] - NATURES[nat].empreinte * (1 if l != "Terre" else 0.1)), 1)


def cacher(s, m, r):
    """Les réseaux clandestins ont déjà quelques trous où personne ne regarde. Des États et des entreprises aussi."""
    for o in [o for o in s["orgs"] if org(s, o).genre in ("reseau", "etat", "onu", *ENTREPRISES)]:
        if r.random() < (0.55 if org(s, o).genre == "reseau" else 0.4 * _envie_de_cacher(s, m, o)) and (ou := _choisir_une_cache(s, r, o, 100)):
            h = fonder(s, m, r, ou[0].id, ou[1], o, r.uniform(0.2, 0.9), objectif="cacher", budget=cout(*ou) * r.uniform(0.7, 1.8))
            s["habitats"][h] |= {"ne": -r.randint(12, 240), "loge": round(max(1.0, s["habitats"][h]["loge"]), 1)}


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
        h["pieces"] = programme(c, h["nature"], h["valeurs"], h["population"], ici, h["auto"], h["objectif"])
        voulus, tient = equipements_voulus(c, h["nature"], h["pieces"], ici), min(0.97, soin_du_sejour(h["valeurs"]) + h["soin"])
        h["equipements"] = {k: r.randint(40, 95) for k in voulus if r.random() < (0.85 if k in TRAVAIL else tient)}
        h["sante"], h["use"] = sejour(h["equipements"], voulus, c, h["nature"])
    bilan(s)


