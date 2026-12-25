"""Qui occupe le système solaire en 2155, ce que l'on y produit et ce qui y manque.

La table donne les organisations écrites à la main. Chaque partie en garde une partie, en invente d'autres
(voir inventer), et le monde en fait naître ou disparaître : on lit donc org(s, id) et au(s, lieu).
Toutes sont inventées. Leur camp politique est l'un des huit camps de l'arbre
des technologies : une découverte qui donne raison à un camp renforce donc ses organisations.
"""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, dist, pi, radians, sin, sqrt
from unicodedata import combining, normalize

from technologies.catalogue import CAMPS

# Lieu : (rayon de l'orbite en unités astronomiques, période en années, position en 2145 en tours, habitants en millions).
LIEUX = {
    "Terre": (1.0, 1.0, 0.0, 9800), "Lune": (1.0, 1.0, 0.0, 3), "Vénus": (0.72, 0.62, 0.3, 0.4),
    "Mars": (1.52, 1.88, 0.6, 12), "Ceinture": (2.77, 4.6, 0.15, 1.5), "Confins": (5.2, 11.9, 0.45, 0.05),
}
FACTION = {"Terre": "ONU", "Lune": "Lune", "Vénus": "Vénus", "Mars": "Mars", "Ceinture": "Ceinture"}  # les Confins n'en ont pas
OU = {"Terre": "sur Terre", "Lune": "sur la Lune", "Vénus": "sur Vénus", "Mars": "sur Mars", "Ceinture": "dans la Ceinture", "Confins": "dans les Confins"}
DEPUIS = {"Terre": "de la Terre", "Lune": "de la Lune", "Vénus": "de Vénus", "Mars": "de Mars", "Ceinture": "de la Ceinture", "Confins": "des Confins"}
TERRE_LUNE = 0.00257
PLANS = {"Vénus": (3.39, 76.7), "Mars": (1.85, 49.6), "Ceinture": (10.59, 80.3), "Confins": (1.30, 100.5)}  # inclinaison de l'orbite sur celle de la Terre, et où elle la croise, en degrés
UA_M, POUSSEE = 1.496e11, 0.0981  # un centième de la pesanteur terrestre, comme docs/monde.md


def distance(a, b, mois):
    """Unités astronomiques entre deux lieux ; elle change avec les orbites."""
    if a == b:
        return 0
    if {a, b} == {"Terre", "Lune"}:
        return TERRE_LUNE
    return dist(place(a, mois), place(b, mois))


def incliner(x, y, i, noeud):
    """Un point (x, y) du plan de son orbite, remis dans l'espace : plan de l'orbite terrestre, z vers le nord. Angles en radians."""
    c, s = cos(noeud), sin(noeud)
    u, v = x * c + y * s, y * c - x * s  # depuis la ligne où les deux plans se croisent
    return u * c - v * cos(i) * s, u * s + v * cos(i) * c, v * sin(i)


def place(lieu, mois):
    """(x, y, z) d'un lieu sur son orbite ronde, le Soleil en (0, 0, 0)."""
    a, ans, phase, _ = LIEUX[lieu]
    t = 2 * pi * (phase + mois / 12 / ans)
    return incliner(a * cos(t), a * sin(t), *map(radians, PLANS.get(lieu, (0, 0))))


def minutes(ua):
    """Délai d'un message à la vitesse de la lumière."""
    return ua * 8.317


def jours(ua):
    """Durée d'un voyage à poussée continue, en se retournant à mi-chemin."""
    return 2 * sqrt(ua * UA_M / POUSSEE) / 86400


@dataclass(frozen=True)
class Genre:
    nom: str
    franchise: int  # dit-elle la vérité ? de 0 à 100
    voix: int       # partenaires prévenus chaque mois
    savoir: int     # aptitude à comprendre et à refaire une technique, de 0 à 100
    ouverture: int  # partage-t-elle ce qu'elle sait faire ? de 0 à 100


GENRES = {
    "etat": Genre("État", 50, 2, 40, 30),
    "parti": Genre("parti", 45, 3, 0, 0),
    "corporation": Genre("corporation", 45, 2, 70, 25),
    "banque": Genre("banque", 55, 2, 0, 0),
    "ong": Genre("ONG", 80, 3, 30, 80),
    "laboratoire": Genre("laboratoire", 80, 2, 100, 80),
    "media": Genre("média", 55, 6, 0, 0),
    "syndicat": Genre("syndicat", 65, 3, 20, 50),
    "culte": Genre("culte", 60, 3, 0, 0),
    "reseau": Genre("réseau clandestin", 20, 2, 40, 45),
    "onu": Genre("organisme de l'ONU", 70, 3, 40, 70),
    "cite": Genre("cité libre", 60, 2, 25, 50),
}
# Ce que deux genres pensent l'un de l'autre avant de se connaître.
AFFINITES = {("etat", "reseau"): -30, ("onu", "reseau"): -30, ("banque", "reseau"): -10, ("corporation", "syndicat"): -30, ("banque", "syndicat"): -15, ("ong", "onu"): 20,
             ("laboratoire", "laboratoire"): 20, ("banque", "corporation"): 15, ("corporation", "corporation"): -10, ("laboratoire", "ong"): 10, ("ong", "syndicat"): 10,
             ("corporation", "ong"): -10, ("etat", "onu"): 5, ("parti", "parti"): -15, ("culte", "laboratoire"): -5, ("media", "reseau"): 5}


@dataclass(frozen=True)
class Organisation:
    id: str
    nom: str          # avec son article
    genre: str
    lieu: str
    camp: str
    influence: int    # de 0 à 100
    vend: tuple = ()     # ressources
    domaines: tuple = () # champs de l'arbre des technologies
    but: str = ""


# identifiant | nom | genre | lieu | camp | influence | ressources vendues | champs de savoir | ce qu'elle veut
TABLE = """
atlantique | l'Union atlantique | etat | Terre | Fédéralistes | 70 | | defense diplomatie | garder l'ONU au centre du monde
guinee | la Fédération du golfe de Guinée | etat | Terre | Essaimeurs | 66 | énergie | energie agronomie | envoyer sa jeunesse vers l'espace
est | le Concert de l'Est | etat | Terre | Sécuritaires | 74 | pièces | robotique calcul armement | la stabilité avant tout
indus | la Confédération de l'Indus au Gange | etat | Terre | Fédéralistes | 68 | médicaments | medecine calcul | nourrir et soigner deux milliards de personnes
andes | l'Alliance andine | etat | Terre | Gardiens | 48 | | geologie agronomie | protéger l'eau et les forêts
sahel | la Ligue du Sahel | etat | Terre | Gardiens | 44 | énergie | energie survie | vendre son soleil au juste prix
arctique | le Conseil arctique | etat | Terre | Compagnies | 46 | | extraction structure | ouvrir les routes du Nord
insulaires | les Nations insulaires | etat | Terre | Humanistes | 34 | | transmissions | ne pas être oubliées
levant | le Pacte du Levant | etat | Terre | Sécuritaires | 45 | | guerre_electronique cryptographie | se défendre seul
garantie | le Bureau des garants | onu | Terre | Humanistes | 52 | | temoignage diplomatie | envoyer des témoins humains, comme La Parole
vivres_onu | l'Office mondial des vivres | onu | Terre | Fédéralistes | 50 | vivres | agronomie | qu'aucune station ne meure de faim
sante_onu | l'Agence des épidémies | onu | Terre | Gardiens | 47 | médicaments | medecine genetique | voir venir les maladies
orbites | l'Autorité des orbites | onu | Lune | Fédéralistes | 42 | | transmissions colonies | décider qui passe, et quand
refugies_onu | le Haut-Office des déplacés | onu | Terre | Humanistes | 38 | | | un toit pour chaque famille
helion | Hélion | corporation | Terre | Compagnies | 58 | énergie | energie propulsion | vendre la fusion à tous
semence | Semence et Fils | corporation | Terre | Compagnies | 50 | vivres | agronomie genetique | posséder les graines
asclepe | Asclépios | corporation | Terre | Transhumanistes | 52 | médicaments | medecine corps genetique | vendre des corps qui durent
miroir | Miroir | corporation | Terre | Compagnies | 56 | | ia calcul societe | connaître chacun mieux que ses proches
tessel | Tessel | corporation | Terre | Sécuritaires | 47 | | armement drones guerre_electronique | des guerres sans soldats
ponant | les Chantiers du Ponant | corporation | Terre | Essaimeurs | 45 | pièces | structure propulsion fabrication | construire la prochaine nef
compensation | la Banque de compensation | banque | Terre | Compagnies | 55 | | | que toute dette soit payée
mutuelle | la Mutuelle des équipages | banque | Terre | Humanistes | 33 | | | assurer ceux que personne n'assure
mains | Mains nues | ong | Terre | Humanistes | 38 | | medecine survie | secourir sans demander de quel camp
sources | Sources ouvertes | ong | Terre | Autonomistes | 34 | | calcul cryptographie | que tout savoir soit public
veilleurs | les Veilleurs | ong | Terre | Humanistes | 32 | | temoignage | vérifier sur place, en personne
oceans | le Front des océans | ong | Terre | Gardiens | 33 | | geologie survie | rendre la mer aux poissons
frontieres | Équipages sans pavillon | ong | Terre | Humanistes | 31 | | medecine eva | répondre à tout appel de détresse
nairobi | l'Institut de Nairobi | laboratoire | Terre | Transhumanistes | 40 | | genetique medecine corps | comprendre le vieillissement
geneve | le Collège du Léman | laboratoire | Terre | Fédéralistes | 42 | | physique materiaux energie | la physique d'abord
kyoto | l'Atelier de Kyoto | laboratoire | Terre | Humanistes | 36 | | robotique ia societe | des machines qui savent se taire
proxima | la Société Proxima | laboratoire | Terre | Essaimeurs | 39 | | interstellaire propulsion chaleur | arriver, un jour
fil | le Fil | media | Terre | Compagnies | 50 | | | être le premier, vrai ou non
gazette | la Gazette des témoins | media | Terre | Humanistes | 34 | | | ne publier que ce qu'un humain a vu
canal | le Canal du peuple | media | Terre | Sécuritaires | 44 | | | rassurer
dockers | la Fraternité des ports | syndicat | Terre | Humanistes | 37 | | | des quais tenus par des gens
semblables | l'Église des Semblables | culte | Terre | Humanistes | 40 | | | garder le corps tel qu'il est né
ascension | la Voie de l'Ascension | culte | Terre | Transhumanistes | 30 | | | quitter le corps
echo | Écho | reseau | Terre | Autonomistes | 29 | | cryptographie equipe_rouge ia | vendre des vérités et des faux au même prix
selene | la Régie de la Lune | etat | Lune | Compagnies | 48 | carburant | structure transmissions | taxer chaque passage
libre_port | Port-Libre | parti | Lune | Autonomistes | 34 | | | ne plus dépendre de la Terre
quai | la Ligue des quais | parti | Lune | Fédéralistes | 32 | | | rester le port de tous
regolithe | les Fonderies de Régolithe | corporation | Lune | Compagnies | 42 | carburant pièces | fabrication materiaux structure | faire les coques de tout le monde
copernic | l'Observatoire de Copernic | laboratoire | Lune | Essaimeurs | 31 | | capteurs physique transmissions | écouter le ciel
marees | les Marées | reseau | Lune | Compagnies | 24 | | abordage | faire passer ce qui ne passe pas
nuages | l'Assemblée des nuages | parti | Vénus | Humanistes | 40 | | | une cité savante et sobre
haut_ciel | Haut Ciel | parti | Vénus | Transhumanistes | 36 | | | adapter les corps à Vénus
ishtar | l'École d'Ishtar | laboratoire | Vénus | Transhumanistes | 42 | | materiaux ia chaleur physique | chercher loin des lois de la Terre
aphrodite | Azote et Acides | corporation | Vénus | Compagnies | 39 | azote | materiaux chaleur | vendre l'air de Mars
vent | la Radio du vent | media | Vénus | Humanistes | 24 | | | parler à voix humaine
premiers | les Premiers-Nés | parti | Mars | Autonomistes | 46 | | | une planète qui décide seule
concorde | la Concorde martienne | parti | Mars | Fédéralistes | 40 | | | rester liés à la Terre
usines | la Compagnie de Tharsis | corporation | Mars | Compagnies | 48 | pièces | energie propulsion fabrication | produire plus que la Terre
serres | les Serres de Hellas | corporation | Mars | Gardiens | 38 | vivres | agronomie survie colonies | verdir, dôme après dôme
arsia | l'Université d'Arsia | laboratoire | Mars | Essaimeurs | 36 | | colonies geologie survie | faire de Mars un monde
rouille | Rouille | syndicat | Mars | Autonomistes | 40 | | extraction | pas d'usine sans ceux qui y vivent
sol | Sol 1 | media | Mars | Autonomistes | 34 | | | dire Mars aux Martiens
poussiere | la Poussière | reseau | Mars | Autonomistes | 25 | | armement equipe_rouge | l'indépendance, par tous les moyens
stations | la Table des stations | parti | Ceinture | Autonomistes | 36 | | | une voix par station
ordre | l'Ordre de Cérès | parti | Ceinture | Sécuritaires | 32 | | | des lois, enfin
ceres | les Mines de Cérès | corporation | Ceinture | Compagnies | 46 | métaux eau | extraction geologie drones | creuser
glaciers | la Coopérative des glaciers | syndicat | Ceinture | Gardiens | 34 | eau | extraction eva | partager la glace
pallas | les Familles de Pallas | ong | Ceinture | Humanistes | 30 | | temoignage | savoir qui a donné l'ordre
derive | la Dérive | reseau | Ceinture | Autonomistes | 28 | métaux | abordage eva equipe_rouge | vivre hors des registres
callisto | la Station de Callisto | laboratoire | Confins | Essaimeurs | 26 | | interstellaire capteurs survie | préparer les hivers à venir
titan | Titan Hydrocarbures | corporation | Confins | Compagnies | 32 | carburant | energie extraction chaleur | arriver avant les autres
silence | l'Ermitage du Silence | culte | Confins | Humanistes | 18 | | | vivre là où aucune nouvelle ne vient
"""


def _lire():
    orgs = {}
    for ligne in TABLE.strip().splitlines():
        id_, nom, genre, lieu, camp, influence, vend, domaines, but = (x.strip() for x in ligne.split("|"))
        orgs[id_] = Organisation(id_, nom, genre, lieu, camp, int(influence), tuple(vend.split()), tuple(domaines.split()), but)
    return orgs


ORGS = _lire()
AU = {lieu: tuple(o for o, x in ORGS.items() if x.lieu == lieu) for lieu in LIEUX}

# Ressource : (lieux qui en manquent et ce qu'il leur faut par mois, en milliers de tonnes). Qui vend est dans la table.
BESOINS = {
    "métaux": {"Terre": 90, "Lune": 30, "Vénus": 8}, "eau": {"Lune": 25, "Mars": 15, "Confins": 1}, "pièces": {"Vénus": 5, "Ceinture": 12, "Confins": 1},
    "azote": {"Mars": 20, "Lune": 6, "Ceinture": 3}, "vivres": {"Ceinture": 8, "Lune": 10, "Confins": 0.3}, "médicaments": {"Mars": 2, "Ceinture": 0.6, "Lune": 0.5, "Vénus": 0.2},
    "énergie": {"Lune": 6}, "carburant": {"Mars": 12, "Ceinture": 9, "Vénus": 4, "Terre": 20},
}
VENDEURS = {r: tuple(o for o, x in ORGS.items() if r in x.vend) for r in BESOINS}


def entente_des_camps(a, b):
    """De -1 à 1 : deux camps qui veulent la même époque s'entendent."""
    va, vb = CAMPS[a], CAMPS[b]
    norme = sqrt(sum(v * v for v in va.values()) * sum(v * v for v in vb.values()))
    return sum(v * vb.get(k, 0) for k, v in va.items()) / norme


ACCORD = {(a, b): entente_des_camps(a, b) for a in CAMPS for b in CAMPS}


def _fiche(x):
    """Une fiche, ou l'identifiant d'une organisation écrite à la main."""
    return ORGS[x] if isinstance(x, str) else x


def _article(nom, le, la, les, l_, sans):
    for article, mot in (("le ", le), ("la ", la), ("les ", les), ("l'", l_)):
        if nom.startswith(article):
            return mot + nom[len(article):]
    return sans(nom)


def de(x):
    return _article(_fiche(x).nom, "du ", "de la ", "des ", "de l'", lambda n: ("d'" if n[0] in "AEÉHIOUaeéiou" and not n.startswith("Haut") else "de ") + n)


def a(x):
    return _article(_fiche(x).nom, "au ", "à la ", "aux ", "à l'", lambda n: "à " + n)


def de_ville(nom):
    return "du " + nom[3:] if nom.startswith("Le ") else "de la " + nom[3:] if nom.startswith("La ") else ("d'" if nom[0] in "AEÉÈHIOU" else "de ") + nom


def a_ville(nom):
    return "au " + nom[3:] if nom.startswith("Le ") else "à la " + nom[3:] if nom.startswith("La ") else "à " + nom


def pluriel(x):
    return _fiche(x).nom.startswith("les ") or _fiche(x).nom in ("Mains nues", "Sources ouvertes", "Équipages sans pavillon")


def chercher(s, mots):
    """L'identifiant de l'organisation ou de la personnalité qui correspond, ou None si rien ou plusieurs correspondent."""
    return trouver({o: org(s, o).nom for o in s["orgs"]}, mots) or trouver({p: x["nom"] for p, x in s["ames"].items()}, mots)


def _simple(texte):
    return "".join(c for c in normalize("NFD", texte.lower()) if not combining(c)).strip()


def trouver(noms, mots):
    """noms : {identifiant: nom}. L'identifiant demandé, sans égard aux accents : le nom entier d'abord, puis un morceau s'il n'y a qu'un candidat."""
    m = _simple(mots)
    if not m or m in noms:
        return m or None
    exacts = [k for k, n in noms.items() if _simple(n) == m]
    trouves = exacts or [k for k, n in noms.items() if m in _simple(n)]
    return trouves[0] if len(trouves) == 1 else None


# --- Propre à chaque partie ----------------------------------------------------------------
@lru_cache(maxsize=4096)
def _nee(o, nom, genre, lieu, camp, influence, vend, domaines, but):
    return Organisation(o, nom, genre, lieu, camp, influence, tuple(vend.split()), tuple(domaines.split()), but)


def org(s, o):
    """La fiche d'une organisation, écrite ou née pendant la partie, même disparue."""
    return ORGS.get(o) or _nee(o, *s["nees"][o])


def au(s, lieu):
    """Les organisations vivantes d'un lieu."""
    return s["presentes"][lieu]


def pretendants(s, f):
    """Qui peut gouverner : les États se disputent la présidence du Conseil ; ailleurs, les partis et les cités."""
    lieu = next(l for l, x in FACTION.items() if x == f)
    return [o for o in au(s, lieu) if org(s, o).genre in (("etat",) if lieu == "Terre" else ("etat", "parti", "cite"))]


# Présentes dans toutes les parties : les missions écrites et les modèles de vaisseaux s'appuient dessus.
TOUJOURS = ("garantie", "regolithe", "glaciers", "frontieres", "pallas", "derive", "usines", "ishtar", "tessel", "selene", "callisto", "ceres", "aphrodite", "gazette", "veilleurs", "mains", "proxima", "titan")
# Combien d'organisations de chaque genre on invente au départ, au moins et au plus : (Terre, ailleurs).
INVENTEES = {"etat": ((3, 6), (0, 0)), "parti": ((0, 0), (3, 6)), "corporation": ((6, 11), (4, 8)), "banque": ((1, 3), (0, 1)), "ong": ((2, 5), (1, 3)), "laboratoire": ((3, 6), (2, 4)), "media": ((2, 4), (2, 4)),
             "syndicat": ((1, 3), (1, 3)), "culte": ((1, 4), (1, 3)), "reseau": ((1, 3), (1, 3)), "onu": ((1, 3), (0, 0))}
PENCHANTS = {"Terre": None, "Lune": ("Compagnies", "Fédéralistes", "Autonomistes"), "Vénus": ("Transhumanistes", "Humanistes", "Gardiens"), "Mars": ("Autonomistes", "Gardiens", "Fédéralistes", "Essaimeurs"),
             "Ceinture": ("Autonomistes", "Compagnies", "Sécuritaires", "Gardiens"), "Confins": ("Essaimeurs", "Compagnies", "Humanistes")}
PAYS = ("du Rift", "de la Caspienne", "du Mékong", "de la Baltique", "du Paraná", "des Grands Lacs", "du Danube", "de la mer Rouge", "du Bosphore", "de la Pampa", "de l'Oural", "des Rocheuses", "du Zambèze", "de la Volga", "des Balkans",
        "du Deccan", "de la mer de Corail", "du Maghreb", "de la Plata", "de Bornéo")
COINS = {"Terre": PAYS, "Lune": ("d'Imbrium", "de Tycho", "de Shackleton", "des Apennins", "de Tranquillité"), "Vénus": ("d'Aphrodite", "de Maxwell", "de Lada", "du Haut Vent"),
         "Mars": ("de Tharsis", "d'Elysium", "de Valles", "d'Argyre", "d'Utopia", "de Gale"), "Ceinture": ("de Vesta", "de Cérès", "d'Hygie", "de Psyché", "des Troyens"), "Confins": ("de Ganymède", "de Titan", "d'Encelade", "de Triton")}
RACINES = ("Orme", "Vantor", "Kestrel", "Sable", "Meridian", "Tyche", "Borée", "Novak", "Ambre", "Quartz", "Lumen", "Ferro", "Zénith", "Okoye", "Halden", "Mirador", "Cobalt", "Sirius", "Delta", "Onyx", "Arkhè", "Vasco", "Perle", "Talos", "Nérée", "Ilium")
MOTS = {  # patrons : {x} un pays ou un coin, {r} une racine
    "etat": ("l'Union {x}", "la Ligue {x}", "la République {x}", "le Pacte {x}", "les Cantons {x}"), "parti": ("le Front {x}", "l'Assemblée {x}", "la Voix {x}", "le Parti {x}", "les Libres {x}"),
    "corporation": ("{r} Industries", "{r} et Associés", "la Compagnie {r}", "les Ateliers {r}", "{r} Systèmes", "la Société {r}"), "banque": ("le Crédit {x}", "la Banque {r}"),
    "ong": ("les Secouristes {x}", "la Main tendue {x}", "Vigilance {r}", "les Amis {x}"), "laboratoire": ("l'Institut {x}", "le Collège {x}", "le Laboratoire {r}", "l'Académie {x}"),
    "media": ("le Courrier {x}", "la Tribune {x}", "Radio {r}", "l'Écho {x}"), "syndicat": ("l'Entraide {x}", "la Fédération des métiers {x}", "les Compagnons {x}"),
    "culte": ("les Enfants {x}", "le Cercle {r}", "la Congrégation {x}", "les Gardiens du Seuil {x}"), "reseau": ("les Ombres {x}", "la Filière {x}", "le Réseau {r}", "la Main {r}"),
    "cite": ("la Commune libre {x}", "la Cité {x}"),
    "onu": ("la Commission {x}", "l'Agence {x}", "le Comité {x}"),
}
CHARGES_ONU = ("de l'air et de l'eau", "des machines pensantes", "des orbites mortes", "du travail lointain", "des langues", "des mondes intacts", "de la mémoire")
BUTS = {"Fédéralistes": "tenir le système ensemble", "Autonomistes": "n'obéir qu'aux siens", "Essaimeurs": "habiter plus loin", "Humanistes": "garder l'humain au centre", "Transhumanistes": "dépasser le corps",
        "Compagnies": "gagner plus que l'an dernier", "Gardiens": "laisser les mondes intacts", "Sécuritaires": "que rien ne bouge sans permission"}


def decrire(s, r, genre, lieu, camp=None, nom=None, influence=None, domaines=None):
    """La fiche d'une organisation qui n'existait pas. Rend un tableau, rangé dans s["nees"]."""
    from technologies.catalogue import DOMAINES
    pris = {org(s, o).nom for o in s["orgs"]}
    while nom is None or nom in pris:
        x = r.choice(CHARGES_ONU) if genre == "onu" else r.choice(COINS[lieu])
        nom = r.choice(MOTS[genre]).format(x=x, r=r.choice(RACINES))
        if nom in pris:
            nom = None
    camp = camp or r.choice(PENCHANTS[lieu] or list(CAMPS))
    if domaines is None:
        domaines = r.sample([d for d in DOMAINES if d not in ("equipage", "commerce")], r.randint(1, 3)) if genre in ("etat", "corporation", "laboratoire", "reseau", "onu") else []
    return [nom, genre, lieu, camp, influence or r.randint(22, 50) + 14 * (genre == "etat"), "", " ".join(domaines), BUTS[camp]]
