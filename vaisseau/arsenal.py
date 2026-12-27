"""Les armes de la bataille, lues dans le catalogue objets/ : rien n'est inventé ici, sauf ce que porte un vaisseau sans aucune technologie.

Le catalogue parle en kilowatts et en points ; la bataille en millièmes de vaisseau. DEGATS, MISSILE et CHAUFFE font la conversion.
"""

from functools import lru_cache
from math import ceil, sqrt, pi

from objets import armes as A
from objets.catalogue import OBJETS
from objets.munitions import JET, SERIE as DE_SERIE, TOURNER

EXPANSION = 2.5          # km/s : à quoi s'écartent les gaz et les éclats d'une charge chimique
SILHOUETTE = 160.0       # m² qu'un vaisseau offre au nuage
FUSEE = (-.1, 2.0)       # ms : l'erreur de la fusée, d'un dixième de milliseconde trop tard à deux trop tôt. Choix d'équilibre
DEGATS, MISSILE = .35, .62     # millièmes de vaisseau par point de dégâts : armes pointées, têtes de missiles
CHAUFFE = .45                  # millièmes de chaleur par kilowatt, en deux minutes de tir continu
PLACE = 7000                   # kg qu'une tuile de tourelle porte ; une arme plus lourde en prend plusieurs
MUR = "canon_court"            # ce que toute tourelle sait porter
# Ce que vaut chaque famille contre un missile, sur 1000.
ARRETE = {"canon": 330, "grenaille": 300, "laser": 420, "micro_ondes": 250, "guide": 150, "rail": 150, "particules": 100, "neutre": 100}
VITE, LENT = 1.5, .75          # ce qu'un autre missile du catalogue donne de plus ou de moins, selon sa portée
SEC = DE_SERIE.seche           # kg d'un missile de série, tous étages vides et largués
CHOC = 27                      # km/s : la vitesse d'arrivée ordinaire, celle des dégâts du catalogue. Les vaisseaux se croisent à 25, le missile ajoute le reste
CONTACT = ("missile", "percant")                    # ces têtes frappent : leur élan compte ; les autres agissent par ce qu'elles rayonnent
OBUS = ("canon", "rail", "grenaille", "guide")
PROPRE = "bord:"               # début de la clé des missiles dessinés à bord, voir missiles.py
COULEURS = {"coque": "la coque", "modules": "un module", "electronique": "l'électronique", "equipage": "l'équipage"}


def etages(vol, fois=1.0):
    """((réserve en km/s, accélération au départ en km/s², vitesse du jet en km/s), ...) pour la bataille. fois : plus ou moins de poudre."""
    return tuple((dv * fois, a / 1000 / fois, jet) for dv, a, jet in vol)


def _vol(e):
    return {"etages": e, "acc": round(e[0][1], 4), "dv": round(sum(x[0] for x in e), 2)}


PLEIN = _vol(etages(DE_SERIE.vol))
# etages : voir la fonction ; acc : km/s² au départ ; dv : réserve de vitesse, km/s ; eclate : distance où la tête agit, km ; faux : échos qu'il ajoute ;
# gene : part de la défense qu'il égare. Ces trois-là n'attendent pas le catalogue.
SERIE = {
    "penetrant": {"nom": "Missile de série", "techno": None, **PLEIN, "eclate": 0, "degats": 200, "tetes": 1, "famille": "missile", "chercheur": ["thermique"], "texte": "il doit toucher : la défense a toute la course pour l'arrêter"},
    "leurre": {"nom": "Porte-échos", "techno": None, **PLEIN, "eclate": 0, "degats": 0, "tetes": 1, "faux": 4, "famille": "missile", "texte": "aucune charge, quatre échos : il use la défense d'en face"},
    "brouilleur": {"nom": "Porte-brouilleur", "techno": "brouillage_cible", **PLEIN, "eclate": 0, "degats": 0, "tetes": 1, "gene": 180, "famille": "missile", "texte": "il part avec la salve et aveugle ce qui la vise"},
    "sosie": {"nom": "Sosie", "techno": "leurres_actifs", **_vol(((4, .02, 3.7),)), "eclate": 0, "degats": 0, "tetes": 0, "sosie": True, "famille": "missile", "texte": "un faux vaisseau : il s'écarte et se laisse suivre à votre place. Il part seul de son tube"},
}


def _missile(id_, munition=None, fiche=None):
    """fiche : la munition assemblée d'où vient cet objet ; ses pièces disent alors sa poussée, sa réserve et ce qu'elle brûle."""
    f, o = A.fiche(munition or id_), A.objet(munition or id_)
    # Un modèle du catalogue n'a pas de plan : plus il porte loin, plus ses étages sont grands.
    vol = etages(fiche.vol) if fiche else etages(DE_SERIE.vol, min(VITE, max(LENT, sqrt(f["vitesse"] / 83))))
    jets = {"gaz": fiche.gaz, "tourner": fiche.tourner} if fiche else {}
    return {"nom": o.nom, **_vol(vol), "eclate": 900 if f["famille"] == "tete_laser" else 0, "degats": round(f["degats"] * MISSILE),
            "tetes": f["tetes"], "faux": f["leurres"], "passes": f["passes"], "furtif": f["furtif"], "famille": f["famille"], "chercheur": f["chercheur"], "politique": o.details.get("politique"), "sec": fiche.seche if fiche else SEC, "texte": o.usage, **jets}


def elan_missile(m, vitesse):
    """Ce que valent les dégâts d'un missile à cette vitesse d'arrivée (km/s), 1 pour l'ordinaire. La moitié vient de la charge,
    l'autre de la masse sèche fois le carré de la vitesse ; au-delà du double, il traverse sans rien donner de plus."""
    return min(2.0, .5 + .5 * m.get("sec", SEC) / SEC * (vitesse / CHOC) ** 2) if m["famille"] in CONTACT else 1.0


def eclatement(vitesse, avance):
    """(part du nuage que nous recevons, vitesse du choc en km/s, rayon du nuage en m) pour une charge partie `avance` ms avant le contact.

    Dans le vide, rien ne freine ni ne porte le souffle : gaz et éclats s'écartent à EXPANSION tout en gardant l'élan du missile.
    vitesse : norme du vecteur entre le missile et sa cible, km/s. Partie trop tard, la charge a déjà dépassé la cible : ses éclats
    ne reviennent que s'ils vont plus vite qu'elle ne s'éloigne, ce qui n'arrive jamais aux vitesses de croisière."""
    if avance >= 0:
        rayon, choc = EXPANSION * avance, vitesse
    elif EXPANSION > vitesse:
        choc = EXPANSION - vitesse
        rayon = EXPANSION * vitesse * -avance / choc
    else:
        return 0.0, 0.0, 0.0
    return min(1.0, SILHOUETTE / (pi * rayon * rayon)) if rayon else 1.0, choc, rayon


def elan_obus(a, rapproche):
    """La même chose pour un obus : sa vitesse, plus celle à laquelle la cible vient à sa rencontre. a : voir arme()."""
    return max(.25, min(2.0, (max(0, a["vitesse"] + rapproche) / a["vitesse"]) ** 2)) if a["famille"] in OBUS and a["vitesse"] else 1.0


def enregistrer(id_, plan):
    """La munition assemblée que porte un drone, rangée avec les autres ; rend sa clé. Même pièces, même munition."""
    if id_ not in MISSILES:
        m = next(x for p in plan.pieces for x in p["emports"] if getattr(x, "objet", None) and x.objet.id == id_)
        fiche = next((x for p in plan.pieces for x in p["emports"] if getattr(x, "objet", None) is m), None)
        MISSILES[id_] = {**_missile(id_, m, fiche), "objet": m}
    return id_


def inscrire(cle, munition):
    """Range un missile dessiné à bord sous sa clé. Les technologies ont pu l'améliorer depuis : la dernière fiche compte."""
    MISSILES[cle] = {**_missile(munition.objet.id, munition.objet, munition), "nom": munition.nom, "objet": munition.objet}


def _seme(o):
    return o.type == "arme" and o.sur("bord") and "chercheur" in o.details and o.valeurs["portee"] >= 8000


def _pointe(o):
    return o.type == "arme" and o.sur("bord") and o.details["famille"] in A.TIRS


MISSILES = {**SERIE, **{k: _missile(k) for k, o in sorted(OBJETS.items(), key=lambda x: x[1].palier) if _seme(o)}}
CANONS = [k for k, o in sorted(OBJETS.items(), key=lambda x: x[1].palier) if _pointe(o)]


@lru_cache(maxsize=512)
def arme(id_, monture="fixe", conduite=0, sues=frozenset()):
    """Une arme pointée, prête pour la bataille. « fiche » est celle du catalogue."""
    f = A.fiche(id_, monture, conduite, sues)
    return {"nom": f["nom"], "portee": f["portee"], "cadence": max(1, round(f["recharge"])), "vitesse": f["vitesse"] or None, "degats": round(f["degats"] * DEGATS), "famille": f["famille"],
            "chaleur": f["chaleur"] * CHAUFFE, "defense": ARRETE.get(f["famille"], 0), "charge": A.FAMILLES[f["famille"]]["bouclier"] > 1000, "vise": COULEURS[A.FAMILLES[f["famille"]]["vise"]],
            "places": places(id_), "texte": OBJETS[id_].usage, "fiche": f}


def places(id_):
    return max(1, ceil(OBJETS[id_].valeurs["masse"] / PLACE))


def permis(id_, sues, titres=()):
    if id_ in SERIE:
        return SERIE[id_]["techno"] is None or SERIE[id_]["techno"] in sues
    return id_ == MUR or id_ in OBJETS and not A.manque(id_, sues=sues, titres=titres)


def monture(id_, sues):
    """La meilleure façon de monter cette arme avec ce que l'on sait : une tourelle suit mieux qu'un affût fixe."""
    return "tourelle" if not A.manque(id_, "tourelle", 0, sues, A.REGIMES) else "fixe"


def conduite(sues, ia, titres=()):
    """La meilleure conduite de tir : elle demande des technologies, une IA assez capable, et un titre pour tirer sans personne."""
    return max(n for n, m in enumerate(A.MEDIATIONS) if set(m["technos"]) <= set(sues) and m["ia"] <= ia and m.get("regime") in (None, *titres))


def choisir_tourelles(nombre, sues, titres=(), voulu=()):
    """Les armes montées sur ces tuiles de tourelle : celles que le capitaine a choisies, puis un mélange de portées."""
    r, reste = [], nombre
    for k in voulu:
        if k in CANONS and permis(k, sues, titres) and places(k) <= reste:
            r.append(k)
            reste -= places(k)
    types = sorted((k for k in CANONS if permis(k, sues, titres)), key=lambda k: (-OBJETS[k].valeurs["portee"], k))
    while reste:
        k = next((k for k in types if places(k) <= reste and k not in r), None) or min((k for k in types if places(k) <= reste), key=r.count)
        r.append(k)
        reste -= places(k)
    return r


def verifier(choix, nombre, total, sues, titres, propres=()):
    """{tourelles, soute} demandés par le capitaine, vérifiés. Lève ValueError avec une phrase à lui montrer."""
    tourelles, soute = choix.get("tourelles", []), choix.get("soute", {})
    if not isinstance(tourelles, list) or not isinstance(soute, dict):
        raise ValueError("Armement illisible.")
    for k in [*tourelles, *soute]:
        if k not in (CANONS if k in tourelles else MISSILES):
            raise ValueError("Arme inconnue.")
        if k not in propres and not permis(k, sues, titres):
            raise ValueError("Ce dessin n'est plus à nous." if k.startswith(PROPRE) else " ".join(A.manque(k, sues=sues, titres=titres)) or "Technologie inconnue.")
    if sum(places(k) for k in tourelles) > nombre:
        raise ValueError(f"Ces armes demandent {sum(places(k) for k in tourelles)} tourelles, il y en a {nombre}.")
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in soute.values()) or sum(soute.values()) > total:
        raise ValueError(f"La soute porte {total} missiles.")
    return {"tourelles": tourelles, "soute": {k: n for k, n in soute.items() if n}}


def vitrine(nombre, total, sues, titres, voulu, ia=0, propres=()):
    """Ce que la page d'armement montre : armes possibles, ce qui est monté, et les armes politiques que l'on saurait servir sans y avoir droit."""
    def carte(k):
        a = arme(k, monture(k, sues), conduite(sues, ia, titres), frozenset(sues))
        return {"cle": k, "nom": a["nom"], "places": a["places"], "portee": a["portee"], "cadence": a["cadence"], "degats": a["degats"], "chaleur": round(a["chaleur"]), "vise": a["vise"], "texte": a["texte"]}
    charges = [k for k in MISSILES if permis(k, sues, titres) or k in propres]
    return {"places": nombre, "total": total, "montees": choisir_tourelles(nombre, sues, titres, voulu["tourelles"]), "canons": [carte(k) for k in CANONS if permis(k, sues, titres)],
            "missiles": [{"cle": k, "nombre": charger(total, charges, voulu["soute"]).get(k, 0), **{c: MISSILES[k][c] for c in ("nom", "degats", "tetes", "dv", "texte")}, "politique": A.REGIMES.get(MISSILES[k].get("politique"))} for k in charges],
            "interdites": [{"nom": OBJETS[k].nom, "manque": A.REGIMES[r]} for k in [*MISSILES, *CANONS] if k in OBJETS and (r := OBJETS[k].details.get("politique")) and r not in titres and OBJETS[k].ouvert(sues)]}


def charger(total, charges, voulu=None):
    """Répartit la soute : d'abord ce que le capitaine demande, puis un porte-échos sur six et le reste entre les charges connues.

    Une arme politique ne se charge jamais d'elle-même."""
    r, reste = {}, total
    for k, n in (voulu or {}).items():
        if k in charges and isinstance(n, int) and n > 0 and reste:
            r[k] = min(n, reste)
            reste -= r[k]
    if not r:
        r["leurre"] = total // 6
        if "sosie" in charges:
            r["sosie"] = min(2, total // 10)
        if "brouilleur" in charges:
            r["brouilleur"] = total // 8
        reste = total - sum(r.values())
        utiles = [k for k in charges if MISSILES[k]["degats"] and not k.startswith(PROPRE) and not MISSILES[k].get("politique")]
        utiles = utiles[:1] + utiles[1:][-3:]   # ceux de série, et les trois plus récents
        for i, k in enumerate(utiles):
            r[k] = r.get(k, 0) + reste // len(utiles) + (i < reste % len(utiles))
    elif reste:
        r["penetrant"] = r.get("penetrant", 0) + reste
    return {k: n for k in MISSILES if (n := r.get(k, 0))}
