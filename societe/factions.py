"""À qui obéit chaque lieu habité, ce qu'il pense des autres, ce qu'il veut, ce qu'il a en réserve et d'où cela vient.

Une faction est une organisation, avec tous ses lieux, ou bien un seul lieu qui n'obéit plus vraiment à son propriétaire :
celui-là parle en son nom, même s'il n'a que cent habitants. Les mêmes fonctions valent pour toutes.

Les attitudes se calculent : idées, tutelle, voisinage, tensions. Seul ce qui s'est passé entre deux factions se garde (« liens »).
Les réserves se comptent par lieu, en jours. Ce qu'un lieu produit dépend de son sol, de ses gens, de ce qu'ils savent faire et de
ses installations ; ce qui manque vient d'ailleurs, sous une forme que décident ses idées : soutien, filiale, commerce, entraide,
contrebande ou rapine.
"""

from random import Random

from chantier import histoire as H

from . import ames as A
from . import habitats as B
from .catalogue import BESOINS, FACTION, LIEUX, OU, a_ville, de, de_ville, org
from .orbites import CENTRES
from .plans import NATURES, OBJECTIFS
from .systeme import generer

RESSOURCES = tuple(BESOINS)
VITALES = ("vivres", "eau", "énergie", "médicaments")
LIBRE, SOUMIS = 55, 40     # autonomie à partir de laquelle un lieu parle en son nom ; en dessous de laquelle il rentre dans le rang
MOIS = 30                  # jours de réserve consommés en un mois
COURT = 0.05               # unités astronomiques : au-delà, un trajet n'est plus une affaire de quelques jours
REVOIR = 12                # mois entre deux révisions des approvisionnements d'un lieu
ALERTE = 45                # jours de réserve sous lesquels un lieu change de fournisseur sans attendre
RAPPEL = 60                # mois avant qu'un même lieu ne refasse parler de sa faim
VENDRE = 1.12              # production, pour un besoin de 1, à partir de laquelle on a de quoi céder

# D'où vient ce qu'un lieu ne produit pas : (nom, ce qu'on en dit)
FORMES = {
    "soutien": ("soutien", "envoyé {de} par ceux à qui le lieu appartient"),
    "filiale": ("exploitation à distance", "tiré de ses propres installations {de}"),
    "commerce": ("commerce", "acheté {a}"),
    "entraide": ("entraide", "venu {de}, sans rien demander en échange"),
    "contrebande": ("contrebande", "venu {de} sans passer par un registre"),
    "rapine": ("rapine", "pris à d'autres, sur les routes"),
}
_FORME = {k: i for i, k in enumerate(FORMES)}

# Ce que l'on fait d'un vaisseau que personne ne connaît : (ce qu'on en dit, bonus à qui demande un quai)
INCONNU = {
    "ouvrir": ("on lui ouvre un quai, et l'on pose les questions ensuite", 20),
    "commercer": ("on lui demande ce qu'il a à vendre", 10),
    "identifier": ("on exige un nom, un port et une charge avant d'approcher", 0),
    "ecarter": ("on lui dit de passer au large", -20),
    "taire": ("on coupe les feux et l'on ne répond pas", -35),
    "ranconner": ("on le laisse approcher, puis on lui réclame un péage", -10),
    "tirer": ("on tire une salve devant lui, puis on ne prévient plus", -40),
}


# --- Qui -----------------------------------------------------------------------------------
def etat(s):
    return s.setdefault("factions", {"lieux": {}, "liens": {}})


def tutelle(s, h):
    """L'organisation à qui ce lieu appartient, qu'il l'écoute ou non."""
    return B.maison(s, s["habitats"][h]["proprio"])


def faction(s, h):
    """La faction de ce lieu : l'identifiant de son organisation, ou le sien s'il parle en son nom."""
    x = etat(s)["lieux"].get(h)
    return h if x and x["libre"] else tutelle(s, h)


def lieux(s, f):
    """Les lieux habités de cette faction."""
    return [h for h in s["habitats"] if faction(s, h) == f]


def visibles(s, f):
    """Ceux de ses lieux que l'on peut nommer."""
    return [h for h in lieux(s, f) if not s["habitats"][h].get("secret")]


def toutes(s):
    return [*s["orgs"], *(h for h in s["habitats"] if faction(s, h) == h)]


def existe(s, f):
    return f in s["orgs"] or f in s["habitats"] or f == H.PAROLE


def nom(s, f):
    if f in s["orgs"]:
        return org(s, f).nom
    y = s["habitats"][f]
    return ("l'assemblée " if y["valeurs"]["liberte"] >= 0 else "le conseil ") + de_ville(y["nom"])


def region(s, f):
    return s["habitats"][f]["region"] if f in s["habitats"] else org(s, f).lieu


def valeurs(s, m, f):
    return s["habitats"][f]["valeurs"] if f in s["habitats"] else A.conduite(s, m, f)


def cachee(s, f):
    """Une faction dont personne ne doit connaître l'existence."""
    return f in s["habitats"] and bool(s["habitats"][f].get("secret"))


# --- Les liens -----------------------------------------------------------------------------
def marquer(s, a, b, n):
    """a se souviendra de ce que b lui a fait. Entre deux organisations, ce sont leurs ententes qui changent."""
    if a == b or not existe(s, a) or not existe(s, b):
        return
    if a in s["orgs"] and b in s["orgs"]:
        s["ententes"][H.paire(a, b)] = max(-100, min(100, s["ententes"][H.paire(a, b)] + n))
        return
    liens, cle = etat(s)["liens"], f"{a}|{b}"
    liens[cle] = max(-100, min(100, liens.get(cle, 0) + n))


def attitude(s, m, a, b):
    """De -100 à 100 : ce que a pense de b. L'inverse n'est pas toujours vrai."""
    if a == b:
        return 100
    if a in s["orgs"] and b in s["orgs"]:
        return s["ententes"][H.paire(a, b)]
    ta, tb = (x if x in s["orgs"] else tutelle(s, x) for x in (a, b))
    libre = max(s["habitats"][x]["autonomie"] for x in (a, b) if x in s["habitats"]) / 100
    maison = 60 if ta == tb else s["ententes"][H.paire(ta, tb)]
    soi = 60 * A.accord(valeurs(s, m, a), valeurs(s, m, b)) + 8 * (region(s, a) == region(s, b))
    if a == tb or b == ta:
        soi -= 45 * libre                                          # celui dont on ne veut plus, ou que l'on ne tient plus
    fa, fb = FACTION.get(region(s, a)), FACTION.get(region(s, b))
    if fa and fb and fa != fb:
        soi -= 0.4 * (m["hostilite"][H.paire(fa, fb)] - 35)
    return round(max(-100, min(100, (1 - libre) * maison + libre * soi + etat(s)["liens"].get(f"{a}|{b}", 0))))


def fournit(s, a, b):
    """a compte-t-il sur b pour vivre ?"""
    return any(existe(s, x) or x in LIEUX for h in lieux(s, a) for x in [fournisseur(s, l) for l in etat(s)["lieux"].get(h, {}).get("lignes", ())] if x == b)


def connait(s, a, b):
    """a sait-il que b existe ? Un lieu perdu n'est connu que de ses voisins, des siens et de ceux qui ont l'oreille partout."""
    if a == b or a in s["orgs"] and b in s["orgs"]:
        return True
    if any(x in s["habitats"] and tutelle(s, x) == y for x, y in ((a, b), (b, a))) or fournit(s, a, b) or fournit(s, b, a):
        return True
    if cachee(s, b):
        return False
    if region(s, a) == region(s, b):
        return True
    renom = min(45, s["habitats"][b]["population"] ** 0.5) if b in s["habitats"] else s["orgs"][b]["influence"]
    oreille = s["orgs"][a]["influence"] if a in s["orgs"] else 15 * min(3, s["effets"].get(region(s, a), {}).get("relais", 0))
    return H.tirage(s["graine"], "connaît", a, b) % 100 < 10 + renom + oreille


def connues(s, f):
    return [x for x in toutes(s) if x != f and connait(s, f, x)]


def relations(s, m, f):
    """[(attitude, faction)] pour toutes celles que f connaît, de la plus aimée à la plus haïe."""
    return sorted(((attitude(s, m, f, x), x) for x in connues(s, f)), key=lambda x: (-x[0], x[1]))


# --- Ce que l'on fait d'un inconnu ------------------------------------------------------------
def accueil(s, m, h):
    """La politique de ce lieu devant un inconnu. Une cache se tait, quoi qu'en pense sa maison."""
    return "taire" if s["habitats"][h].get("secret") else inconnu(s, m, faction(s, h))


def souvenir(s, f, navire):
    """De -100 à 100 : ce que les lieux de f gardent en mémoire de ce vaisseau, sous quelque pavillon qu'il passe."""
    liens = etat(s)["liens"]
    return max(-100, min(100, sum(liens.get(f"{x}|{navire}", 0) for x in {f, *lieux(s, f)})))


def devant(s, m, f, b=None, navire=None):
    """(attitude, politique) de f devant un vaisseau : celui de la faction b, ou de l'on ne sait qui si b est None.

    Reconnu, on le juge sur son camp et sur ce qu'il a fait : la politique est None. Sinon elle décide : une clé d'INCONNU."""
    passe = souvenir(s, f, navire) if navire else 0
    if passe or b and connait(s, f, b):
        return max(-100, min(100, (attitude(s, m, f, b) if b else 0) + passe)), None
    return 0, inconnu(s, m, f)


def inconnu(s, m, f):
    """La politique de cette faction devant un vaisseau qu'elle ne connaît pas : une clé d'INCONNU. Rien n'y trahit ses caches."""
    v, l, siens = valeurs(s, m, f), region(s, f), visibles(s, f)
    x = org(s, f if f in s["orgs"] else tutelle(s, f))
    peur = B.menace(m, l) + 30 * any(m["mois"] - s["habitats"][h].get("attaque", -999) < 24 for h in siens)
    buts = {s["habitats"][h]["objectif"] for h in siens}
    armee = any(s["habitats"][h]["defenses"] or s["habitats"][h]["garnison"] for h in siens) or f in s["orgs"] and x.genre in ("etat", "onu", "reseau")
    notes = {
        "ouvrir": 35 + 0.4 * v["partage"] + 0.3 * v["vie"] - 0.35 * max(0, peur - 40) + 25 * ("accueillir" in buts),
        "commercer": 32 - 0.25 * v["partage"] + 0.15 * v["liberte"] - 0.2 * max(0, peur - 50) + 20 * ("commercer" in buts or x.genre in ("corporation", "banque")),
        "identifier": 28 + 0.3 * peur - 0.2 * v["liberte"] + 12 * (x.genre in ("etat", "onu")),
        "ecarter": 12 + 0.35 * peur - 0.2 * v["partage"] - 0.15 * v["essor"] + 25 * bool(buts & {"prier", "etudier"}),
        "taire": 5 - 0.15 * v["verite"] + 0.2 * peur + 90 * cachee(s, f),
        "ranconner": 5 - 0.35 * v["vie"] - 0.2 * v["verite"] + 45 * (x.genre == "reseau") if armee else 0,
        "tirer": 0.45 * peur - 0.6 * v["vie"] - 25 + 20 * ("garder" in buts) if armee and not B.pacifique(s, x.id if f in s["orgs"] else tutelle(s, f)) else 0,
    }
    return max(notes, key=lambda k: (notes[k] + H.tirage(s["graine"], "inconnu", f, k) % 9, k))


# --- Ce que l'on produit, ce qui manque ---------------------------------------------------------
def production(s, h):
    """{ressource: part de ses besoins que ce lieu tire de chez lui}. Au-dessus de 1, il a de quoi céder."""
    y, c = s["habitats"][h], generer(s["graine"])[s["habitats"][h]["corps"]]
    p, sol, but, o = y.get("peuple", {}), s["astres"][c.id]["annonce"], y["objectif"], tutelle(s, h)
    savoir = (0.6 * p.get("technique", 50) + 0.4 * p.get("education", 50)) / 100      # ce que l'on sait faire, et combien le savent
    bras = min(1, 0.55 + savoir * 0.4 + y["auto"] / 250) * (0.6 + 0.4 * y["etat"] / 100)
    ici = {}
    for i in s["infras"].values():
        if i["corps"] == c.id and B.maison(s, i["proprio"]) == o:
            cle = i["ressource"] or i["type"]
            ici[cle] = ici.get(cle, 0) + i["taille"] * i["etat"] / 100
    poids = (100 / (100 + y["population"])) ** 0.5                                      # une mine nourrit un village, pas un million de gens
    part = {
        "vivres": 0.72 + 0.4 * savoir - 0.25 * (but in ("extraire", "garder", "etudier", "cacher")) - 0.2 * (y["manque"] == "ferme") + 0.1 * (c.id == "terre"),
        "eau": 0.7 + 0.006 * sol.get("eau", 0) + 0.15 * (c.id in ("terre", "mars")),
        "énergie": 0.75 + 0.35 * savoir + (0.12 if c.ua < 1.6 else -0.08) + 0.15 * (y["nature"] in ("cratere", "orbitale", "anneau")),
        "médicaments": 0.15 + 0.7 * savoir + 0.2 * (but == "etudier") + 0.2 * (c.id == "terre"),
        "pièces": 0.2 + 0.7 * savoir + 0.45 * (but == "produire"),
        "métaux": 0.35 + 0.008 * sol.get("métaux", 0) + 0.4 * (but == "extraire"),
        "azote": 0.55 + 0.01 * sol.get("azote", 0) + 0.4 * (c.region in ("Terre", "Vénus")),
        "carburant": 0.3 + 0.01 * sol.get("carburant", 0) + 0.004 * sol.get("eau", 0) + 0.3 * (c.id == "terre"),
    }
    return {q: round(part[q] * bras + 0.5 * ici.get(q, 0) * poids, 3) for q in RESSOURCES}


def capacite(s, h):
    """Jours de réserve que ce lieu peut entasser : les prudents et les places fortes voient loin."""
    y = s["habitats"][h]
    return round(max(75, 130 + y["valeurs"]["temps"] + 0.6 * y["valeurs"]["vie"] + 150 * (y["objectif"] in ("garder", "cacher")) + 60 * (y["region"] in ("Ceinture", "Confins"))))


def reserves(s, h):
    """{ressource: jours de réserve}."""
    return dict(zip(RESSOURCES, etat(s)["lieux"][h]["stock"]))


def survie(s, h):
    """(jours, ressource) : ce qui manquera d'abord à ceux qui vivent là."""
    return min((n, q) for q, n in reserves(s, h).items() if q in VITALES)


def exporte(part):
    return [q for q in RESSOURCES if part[q] >= VENDRE]


# --- D'où cela vient ---------------------------------------------------------------------------
def fournisseur(s, ligne):
    """La faction, ou la région d'un port, au bout d'une ligne. None pour la rapine."""
    x = ligne[2]
    return x if x in LIEUX or x is None else faction(s, x) if x in s["habitats"] else B.maison(s, s["infras"][x]["proprio"]) if x in s["infras"] else None


def corps_de(s, x):
    """L'astre d'où part une ligne : celui d'un port, d'un lieu habité ou d'une installation."""
    return CENTRES[x] if x in CENTRES else (s["habitats"].get(x) or s["infras"][x])["corps"]


def _tient(s, x):
    return x is None or x in LIEUX or x in s["habitats"] or x in s["infras"]


def _offres(s, m, h, q, produits):
    """[(note, forme, source)] : tous ceux qui peuvent donner à ce lieu ce qui lui manque."""
    y, f, o = s["habitats"][h], faction(s, h), tutelle(s, h)
    v, secret, monnaie = y["valeurs"], y.get("secret"), 6 * min(3, len(exporte(produits[h]))) + 8 * (y["objectif"] == "commercer")
    loin = lambda x: 9 * B.distance(s, y["corps"], corps_de(s, x), m["mois"]) ** 0.5
    reseau, r = org(s, o).genre == "reseau", []
    if s["orgs"][o]["caisse"] > 6 and y["autonomie"] < 75:
        paie = 44 + 0.15 * s["orgs"][o]["culture"]["partage"] + 14 * (org(s, o).genre in ("etat", "onu", "ong", "cite")) - 0.4 * y["autonomie"]
        port = org(s, o).lieu
        r.append((paie - loin(port), "soutien", port))
    for id_, i in s["infras"].items():
        if i["ressource"] == q and i["corps"] != y["corps"] and B.maison(s, i["proprio"]) == o and f == o:
            r.append((58 + 3 * i["taille"] - loin(id_), "filiale", id_))
    for x, part in produits.items():
        if x == h or part[q] < VENDRE or s["habitats"][x].get("secret") and tutelle(s, x) != o:
            continue
        if s["habitats"][x]["population"] * (part[q] - 1) < 0.1 * y["population"] * (1 - produits[h][q]):
            continue                                                                    # trop petit pour en nourrir un autre
        g = faction(s, x)
        note = attitude(s, m, g, f)
        if g == f:
            r.append((62 - loin(x), "soutien", x))
        elif note > 25 and min(v["partage"], s["habitats"][x]["valeurs"]["partage"]) > 0 and not secret:
            r.append((40 + 0.3 * note - loin(x), "entraide", x))
        elif note > -30:
            r.append((30 + 0.2 * note - 0.1 * v["partage"] + monnaie - loin(x), "contrebande" if secret else "commerce", x))
    for l in LIEUX:
        dispo = s["stocks"][l].get(q, 65)                                               # ce dont une région ne manque jamais s'y trouve toujours
        note = 26 + 0.25 * (dispo - 60) + monnaie - 0.1 * v["partage"] - loin(l)
        fa, fb = FACTION.get(l), FACTION.get(y["region"])
        ferme = fa and fb and fa != fb and m["hostilite"][H.paire(fa, fb)] > 70 or fb in m["embargos"] and H.BESOINS[fb][:2] == (q, fa)
        r.append((note - 25 * bool(ferme), "contrebande" if secret or ferme else "commerce", l))
    if (reseau or y["autonomie"] >= 70) and (y["defenses"] or y["drones"] or y["garnison"]):
        r.append((14 - 0.35 * v["vie"] - 0.15 * v["partage"] + 26 * reseau, "rapine", None))
    return r


def _approvisionner(s, m, h, produits):
    """Pour chaque chose qui manque, ce lieu choisit une source. La plupart produisent une part sur place et font venir le reste."""
    lignes, r = [], Random(f"appro|{s['graine']}|{h}|{m['mois']}")
    for i, q in enumerate(RESSOURCES):
        if produits[h][q] < 1:
            _, forme, source = max(((n + r.gauss(0, 4), forme, x) for n, forme, x in _offres(s, m, h, q, produits)), key=lambda x: (x[0], x[1], str(x[2])))
            lignes.append([i, _FORME[forme], source])
    etat(s)["lieux"][h].update(lignes=lignes, revu=m["mois"])


def _arrive(s, m, r, h, ligne):
    """De 0 à 1 : la part de la commande qui arrive ce mois-ci."""
    i, forme, x = ligne
    q, forme = RESSOURCES[i], tuple(FORMES)[forme]
    if not _tient(s, x):
        return 0
    if forme == "rapine":
        return r.uniform(0.2, 1.5)
    if x in LIEUX:
        plein = min(1, s["stocks"][x].get(q, 60) / 30) * (0.5 if s["greves"].get(x, 0) > m["mois"] else 1)
    elif x in s["habitats"]:
        plein = 1 if dict(zip(RESSOURCES, etat(s)["lieux"].get(x, {}).get("stock", ()))).get(q, 0) > MOIS else 0.2   # on se sert d'abord
    else:
        plein = min(1, 0.4 + s["infras"][x]["etat"] / 100)
    if forme == "soutien" and s["orgs"][tutelle(s, h)]["caisse"] < 3:
        plein *= 0.4                                                                    # celui qui payait ne peut plus
    if x in LIEUX or x in s["habitats"]:
        fa, fb = FACTION.get(x if x in LIEUX else s["habitats"][x]["region"]), FACTION.get(s["habitats"][h]["region"])
        if fa and fb and fa != fb and forme != "contrebande" and m["hostilite"][H.paire(fa, fb)] > 70:
            plein *= 0.3                                                                # peu de capitaines acceptent cette route
    return plein * (0 if r.random() < (0.12 if forme == "contrebande" else 0.03) else 1)


def _vivre(s, m, h, produits):
    """Un mois de réserves : ce que l'on fait pousser, ce qui arrive, ce que l'on mange."""
    x, y, haut, r = etat(s)["lieux"][h], s["habitats"][h], capacite(s, h), Random(f"reserves|{s['graine']}|{h}|{m['mois']}")
    recu = dict.fromkeys(RESSOURCES, 0)
    for ligne in x["lignes"]:
        q = RESSOURCES[ligne[0]]
        plein = x["stock"][ligne[0]] > 0.8 * haut                                       # un entrepôt plein commande moins
        recu[q] = _arrive(s, m, r, h, ligne) * max(0, 1 - produits[h][q]) * (0.9 if plein else 1.25)
    x["stock"] = [round(max(0, min(haut, n + MOIS * (produits[h][q] + recu[q] - 1))), 1) for q, n in zip(RESSOURCES, x["stock"])]
    jours, q = survie(s, h)
    if jours <= 0:
        _souffrir(s, m, h, q)
    elif "faim" in x and jours > ALERTE and m["mois"] - x["faim"] > RAPPEL:
        del x["faim"]


def _souffrir(s, m, h, q):
    """Plus rien en réserve : on se rationne, on s'use, et l'on en veut à ceux qui devaient aider."""
    x, y, o = etat(s)["lieux"][h], s["habitats"][h], tutelle(s, h)
    y["sante"] = round(max(0, y["sante"] - 0.4), 2)
    y["autonomie"] = round(min(100, y["autonomie"] + 0.3), 2)
    for cle, n in (("sante", 0.4), ("espoir", 0.5), ("aisance", 0.5)):
        if "peuple" in y:
            y["peuple"][cle] = round(max(0, y["peuple"][cle] - n), 1)
    if "faim" not in x:
        x["faim"] = m["mois"]
        if faction(s, h) != o:
            marquer(s, h, o, -10)
        if not y.get("secret") and y["population"] >= 2:
            manque = {"vivres": "on n'a plus rien à manger d'avance", "eau": "on rationne l'eau", "énergie": "on éteint des quartiers pour garder l'air", "médicaments": "on opère sans médicaments"}[q]
            B.fait(s, m, "disette", y["region"], f"{a_ville(y['nom'])}, {manque}", qui=o, habitat=h, ressource=q)


def piller(s, h):
    """Un raid vide les entrepôts avant les coffres. Rend les jours de vivres emportés."""
    ravitailler(s, h, "énergie", -40)
    return -ravitailler(s, h, "vivres", -60)


def ravitailler(s, h, q, jours):
    """Quelqu'un apporte, ou emporte, de quoi tenir tant de jours. Rend ce qui a vraiment changé."""
    x = etat(s)["lieux"].get(h)
    if not x or q not in RESSOURCES:
        return 0
    i, avant = RESSOURCES.index(q), x["stock"][RESSOURCES.index(q)]
    x["stock"][i] = round(max(0, min(capacite(s, h), avant + jours)), 1)
    return round(x["stock"][i] - avant, 1)


# --- Ce que l'on veut --------------------------------------------------------------------------
def objectifs(s, m, f):
    """[(urgence de 0 à 100, ce que l'on veut)]. La survie d'abord, toujours, même quand rien ne presse."""
    siens = [h for h in ([f] if f in s["habitats"] else visibles(s, f)) if h in etat(s)["lieux"]]
    if siens:
        h = min(siens, key=lambda h: (survie(s, h)[0], h))
        jours, q = survie(s, h)
        premier = (round(max(5, min(100, 100 - jours * 0.6))), f"survivre : {f'plus {_de(q)}' if jours <= 0 else f'{jours:.0f} jours {_de(q)}'}" + (f" {a_ville(s['habitats'][h]['nom'])}" if f != h else ""))
    else:
        caisse = s["orgs"][f]["caisse"]
        premier = (round(max(5, 100 - 3 * caisse)), "survivre : " + ("les caisses sont vides" if caisse < 5 else "payer les siens, mois après mois"))
    if f in s["orgs"]:
        e, x = s["orgs"][f], org(s, f)
        autres = [(35 + round(e["influence"] / 3), x.but)] + ([(45, e["volonte"])] if e["volonte"] != "survivre" else [])
    else:
        y, v = s["habitats"][f], s["habitats"][f]["valeurs"]
        autres = [(round(y["autonomie"]), f"ne plus dépendre {B.de_qui(s, y['proprio'])}"), (40, OBJECTIFS[y["objectif"]].idee)]
        if y["population"] > 0.95 * y["loge"]:
            autres.append((round(40 + v["essor"] / 4), "bâtir de quoi loger tout le monde"))
    peur = max((B.menace(m, l) for l in {region(s, f), *(s["habitats"][h]["region"] for h in siens)}), default=0)
    if peur > 60:
        autres.append((round(peur * 0.7), "tenir si la guerre vient"))
    return [premier, *sorted(autres, key=lambda x: (-x[0], x[1]))[:3]]


# --- Un mois ------------------------------------------------------------------------------------
def _parler(s, h):
    """Un lieu se met à parler en son nom, ou rentre dans le rang."""
    x, y = etat(s)["lieux"][h], s["habitats"][h]
    cite = org(s, tutelle(s, h)).genre == "cite" and y["autonomie"] < 90                 # une cité est déjà la faction de ceux qui y vivent
    x["libre"] = not cite and y["autonomie"] >= (SOUMIS if x["libre"] else LIBRE)


def ouvrir_entrepots(s):
    """Un seul stock de départ par habitat, avant ses premiers travaux ou échanges."""
    e = etat(s)
    for h in [h for h in e["lieux"] if h not in s["habitats"]]:
        del e["lieux"][h]
    neufs = [h for h in s["habitats"] if h not in e["lieux"]]
    for h in neufs:                                                                     # on ne fonde rien sans quelques mois d'avance
        r = Random(f"entrepots|{s['graine']}|{h}")
        e["lieux"][h] = {"stock": [round(capacite(s, h) * r.uniform(0.35, 0.85), 1) for _ in RESSOURCES], "lignes": [], "libre": False, "revu": -999}


def avancer(s, m):
    """Après les habitats : chacun mange, reçoit, et change de fournisseur quand il le faut."""
    ouvrir_entrepots(s)
    e = etat(s)
    for h in s["habitats"]:
        _parler(s, h)
    produits = {h: production(s, h) for h in s["habitats"]}
    for h in s["habitats"]:
        x = e["lieux"][h]
        rompue = any(not _tient(s, l[2]) for l in x["lignes"])
        presse = m["mois"] - x["revu"] >= 3 and survie(s, h)[0] < ALERTE
        if x["revu"] == -999 or rompue or presse or m["mois"] - x["revu"] >= REVOIR and (m["mois"] + int(h[1:])) % REVOIR == 0:
            _approvisionner(s, m, h, produits)
        _vivre(s, m, h, produits)
    if m["mois"] % 6 == 0:                                                              # nourrir quelqu'un finit par compter ; le reste s'oublie
        for h in s["habitats"]:
            for g in {fournisseur(s, l) for l in e["lieux"][h]["lignes"] if tuple(FORMES)[l[1]] in ("soutien", "entraide", "commerce")} - {None, *LIEUX}:
                if faction(s, h) == h:
                    marquer(s, h, g, 2)
        e["liens"] = {k: n - (n > 0) + (n < 0) for k, n in e["liens"].items() if abs(n) > 1 and all(existe(s, x) for x in k.split("|"))}


# --- Dire ---------------------------------------------------------------------------------------
def mot(n):
    return "alliée" if n >= 50 else "amie" if n >= 20 else "neutre" if n > -20 else "hostile" if n > -55 else "ennemie"


def _de(q):
    return ("d'" if q[0] in "aeiouéè" else "de ") + q


def _source(s, x):
    """{de, a} : comment nommer le bout d'une ligne. Une cache reste sans nom."""
    if x is None:
        return {"de": "", "a": ""}
    if x in LIEUX:
        return {"de": f"du port, {OU[x]}", "a": f"au port, {OU[x]}"}
    if x in s["habitats"]:
        y = s["habitats"][x]
        return {"de": "d'un endroit que l'on ne nomme pas", "a": "à des gens que l'on ne nomme pas"} if y.get("secret") else {"de": de_ville(y["nom"]), "a": a_ville(y["nom"])}
    ou = B.lieu(generer(s["graine"])[s["infras"][x]["corps"]])
    return {"de": ou, "a": ou}


def approvisionnement(s, h):
    """[(ressource, part produite sur place, nom de la forme, phrase)] pour tout ce qui manque à ce lieu."""
    part, dites = production(s, h), []
    for i, forme, x in etat(s)["lieux"][h]["lignes"]:
        if _tient(s, x):
            nom_, phrase = FORMES[tuple(FORMES)[forme]]
            dites.append((RESSOURCES[i], min(1, part[RESSOURCES[i]]), nom_, phrase.format(**_source(s, x))))
    return dites


def lignes_du_lieu(s, m, h):
    """Pour la fiche d'un habitat : sa faction, ses réserves, et d'où vient ce qu'il ne fait pas."""
    if h not in etat(s)["lieux"]:
        return []
    f, stock, part = faction(s, h), reserves(s, h), production(s, h)
    dit = [f"  Faction : {nom(s, f)}" + (f", sous la tutelle contestée {de(org(s, tutelle(s, h)))}" if f == h and tutelle(s, h) in s["orgs"] else "") + f". Devant un inconnu : {INCONNU[accueil(s, m, h)][0]}.",
           "  Réserves : " + ", ".join(f"{q} {n:.0f} j" for q, n in stock.items()) + "."]
    groupes = {}
    for q, _, forme, phrase in approvisionnement(s, h):
        groupes.setdefault((forme, phrase), []).append(q)
    dit += [f"    {H.maj(forme)} ({', '.join(q)}) : {phrase}." for (forme, phrase), q in groupes.items()]
    if vend := exporte(part):
        dit.append(f"    Produit plus qu'il ne lui faut : {', '.join(vend)}.")
    return dit


def ecran(s, lieu=None, m=None):
    """Les factions qui tiennent au moins un lieu connu."""
    lignes = ["Détail : factions LIEU, faction NOM."]
    for l in [lieu] if lieu else LIEUX:
        ici = {}
        for h, y in s["habitats"].items():
            if y["region"] == l and not y.get("secret") and h in etat(s)["lieux"]:
                ici.setdefault(faction(s, h), []).append(h)
        lignes.append(f"{l.upper()} : {len(ici)} factions y tiennent un lieu")
        for f, siens in sorted(ici.items(), key=lambda x: (-sum(s["habitats"][h]["population"] for h in x[1]), x[0]))[:None if lieu else 6]:
            pire = min(survie(s, h)[0] for h in siens)
            lignes.append(f"  {H.maj(nom(s, f))} : {', '.join(s['habitats'][h]['nom'] for h in siens)}. {pire:.0f} jours de réserve" + (f". Inconnu : {INCONNU[inconnu(s, m, f)][0]}" if m else "") + ".")
        if not lieu and len(ici) > 6:
            lignes.append(f"  … et {len(ici) - 6} autre{'s' if len(ici) > 7 else ''} : factions {l}.")
    return "\n".join(lignes)


def noms_connus(s):
    """{faction: nom} : celles dont on peut lire la fiche. Une ville qui parle en son nom se trouve aussi par le sien."""
    return {o: org(s, o).nom for o in s["orgs"]} | {h: s["habitats"][h]["nom"] for h in s["habitats"] if faction(s, h) == h and not cachee(s, h)}


def fiche(s, m, f):
    """Une faction : ses lieux, ce qu'elle veut, ce qu'elle pense des autres."""
    siens = visibles(s, f)
    tous = [(n, x) for n, x in relations(s, m, f) if not cachee(s, x)]
    lignes = [H.maj(nom(s, f)) + (f", {B.org(s, f).camp}" if f in s["orgs"] else f", {OU[region(s, f)]} : une faction d'un seul lieu, que {org(s, tutelle(s, f)).nom} dit encore posséder") + "."]
    lignes.append("  Lieux : " + (", ".join(f"{s['habitats'][h]['nom']} ({NATURES[s['habitats'][h]['nature']].nom}, {OU[s['habitats'][h]['region']]})" for h in siens) or "aucun que l'on connaisse") + ".")
    lignes.append("  CE QU'ELLE VEUT")
    lignes += [f"    {n:3} {texte}" for n, texte in objectifs(s, m, f)]
    lignes.append(f"  Devant un inconnu : {INCONNU[inconnu(s, m, f)][0]}.")
    lignes.append(f"  Elle connaît {len(tous)} factions : " + ", ".join(f"{k} {n}" for k in ("alliée", "amie", "neutre", "hostile", "ennemie") if (n := sum(mot(x) == k for x, _ in tous))) + ".")
    for titre, choix in (("Les plus proches", tous[:4]), ("Les plus détestées", tous[:-5:-1])):
        lignes.append(f"  {titre} : " + ", ".join(f"{nom(s, x)} ({n:+})" for n, x in choix) + ".")
    for h in siens:
        lignes.append(f"  {s['habitats'][h]['nom'].upper()}")
        lignes += ["  " + l for l in lignes_du_lieu(s, m, h)[1:]]
    return "\n".join(lignes)
