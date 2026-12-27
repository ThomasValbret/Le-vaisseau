"""Tirer sur un vaisseau que l'on n'atteindra que dans des jours, ou des semaines.

Rien n'est réglé à la main : le missile part avec l'élan du vaisseau, le Soleil courbe sa route (transferts.py), la cible avance pendant
ce temps, et la réserve du missile est celle de objets/munitions.py. Ce qui décide du coup :

- le calcul : une erreur de quelques mètres par seconde au départ devient des milliers de kilomètres en trois semaines ;
- la correction : elle remet l'erreur à zéro, coûte du carburant, et demande une liaison que l'on peut entendre ;
- la discrétion : un moteur qui s'allume se voit de loin. Largué à froid, le missile n'a que ses jets de gaz et l'élan du bord. S'il est vu, la cible s'écarte ;
- l'attente : sans cœur de veille, il s'éteint au bout de quelques jours.

Tout tient dans c.vie["tirs"], des nombres simples. Un missile qui manque son but se détruit une minute après l'heure prévue.
"""
from functools import lru_cache
from math import dist, exp, sqrt
from random import Random

from objets.catalogue import OBJETS
from objets.catalogue import sues as connues_a_bord
from objets.drones import Refus
from objets.munitions import COMMUN, SERIE, Munition
from societe import coques as Q
from societe import habitats as B
from societe import navires as N
from societe import orbites as R

from . import allegeance as A
from . import carte as CA
from . import chantier_naval as CN
from . import fautes as F
from . import histoire as H
from . import munitions as MU
from .transferts import UA, joindre, norme, propager
from .vaisseau import Interdit

JOUR = 86400.0
DELAIS = tuple(round(0.25 * 1.12 ** i, 2) for i in range(56))   # jours de vol essayés, de six heures à quatre mois
GARDE = 0.5              # km/s que l'on garde toujours pour l'arrivée
CALCUL = 4.0             # m/s : l'erreur d'un tir calculé à la main, sans personne pour vérifier
SUIVI = 3.0              # m/s : ce que l'on ignore de la vitesse de la cible, avec un seul transpondeur pour la suivre
ESQUIVE = 60.0           # m/s : ce qu'elle se donne dès qu'elle se sait visée
CORRIGER = 1.5           # on ne sait jamais tout à fait où est l'erreur : la corriger coûte moitié plus
DERNIERS = 2.5           # jours avant l'impact où l'on recale chaque jour, si la liaison est discrète
ECLAIR = 0.03            # ua : d'où l'on a une chance sur deux de voir s'allumer un missile
FROID = 0.0015           # ua : d'où l'on a une chance sur deux par jour de voir un missile éteint et tiède
ENTENDU = {"radio": 0.15, "faisceau": 0.01}      # chance qu'une correction s'entende
ARRET = {"patrouille": 0.55, "cargo": 0.1, "passagers": 0.1, "exil": 0.05}      # chance d'arrêter chaque missile
TIENT = {"patrouille": 420, "cargo": 160, "passagers": 220, "exil": 120}        # dégâts qui suffisent à le perdre
GRAVITE = {"patrouille": 60, "cargo": 70, "passagers": 100, "exil": 100}
CHOC = 27.0              # km/s : la vitesse des dégâts écrits, comme dans vaisseau/arsenal.py
TABLE, FAISCEAU = "table_tir_lointain", "faisceau_salve"

AIDE = """\
TIRS      tirs                                les missiles en route, et les vaisseaux que l'on peut atteindre
          tirs viser NAVIRE [MODELE]          les façons de l'atteindre : vite, sobre, à froid
          tirs lancer NAVIRE FACON [N] [MODELE]   tire N missiles ; FACON : vite, sobre ou froid
          tirs corriger TIR                   remet la salve sur sa route ; la liaison peut s'entendre
          tirs detruire TIR                   ordonne à la salve de se détruire"""
FACONS = {"vite": "au plus vite", "sobre": "avec le moins de carburant", "froid": "à froid, sans rien allumer"}


# --- Ce que le bord sait faire --------------------------------------------------------------------------
def _a_bord(c, id_):
    from .amenagement import _support
    return id_ in c.vaisseau.amenagements and _support(c.vaisseau, id_)


def erreurs(c):
    """(erreur de calcul, erreur de suivi) en m/s. Les pièces, les gens et les technologies les réduisent."""
    connues = connues_a_bord(c.bord)
    calcul = CALCUL * (1 - 0.5 * (MU.pointage([t for _, t in c.vaisseau.tuiles()]) == 1000))
    nav = c.equipage.get(c.postes.get("navigation"))
    calcul *= 1 - 0.4 * (nav["competence"] / 1000 if nav else 0)
    calcul *= 0.3 if _a_bord(c, TABLE) else 1
    calcul *= 0.75 ** len(connues & {"trajets_continus", "ia_navigation", "mecanique_orbitale"})
    suivi = SUIVI / sqrt(1 + c.vaisseau.nombre("capteur"))
    suivi *= 0.75 ** len(connues & {"fusion_donnees", "antenne_reseau", "detecteurs_quantiques"})
    return calcul, suivi


def liaison(c):
    """« faisceau », « radio », ou None si les transmissions sont muettes."""
    if not c.vaisseau.nombre("transmissions"):
        return None
    return "faisceau" if _a_bord(c, FAISCEAU) else "radio"


def _armement(c):
    return (c.vie.get("quarts") or {}).get("armement") or {}


def modeles(c):
    """{clé: (nom, Munition, nombre en soute)} : le missile de série, et les dessins du bord qui sont chargés."""
    total, connues = MU.reserve([t for _, t in c.vaisseau.tuiles()], c.vie, c.vaisseau.effets.get("missiles", 0))["missiles"], connues_a_bord(c.bord)
    soute = MU.charge(c.vie, total) or _armement(c).get("soute") or {}
    r, reste = {}, total
    for nom, pieces in (_armement(c).get("modeles") or {}).items():
        cle = "bord:" + "+".join(pieces)
        n = min(reste, soute.get(cle, 0))
        if n and all(x in OBJETS and OBJETS[x].ouvert(connues) and "politique" not in OBJETS[x].details for x in pieces):
            try:
                r[cle] = nom, Munition(pieces, connues, nom), n
            except Refus:
                continue
            reste -= n
    autres = sum(n for k, n in soute.items() if k != "penetrant" and k not in r)      # porte-échos et brouilleurs : rien à en faire ici
    if reste > autres:
        r["penetrant"] = "Missile de série", SERIE, reste - autres
    return r


def _modele(c, mot=None):
    x = modeles(c)
    if not x:
        raise Interdit("Aucun missile en soute.")
    if mot is None:
        return next(iter(sorted(x, key=lambda k: -x[k][1].veille)))
    for k, (nom, *_) in x.items():
        if mot.lower() in (k.lower(), nom.lower().replace(" ", "_"), nom.lower()):
            return k
    raise Interdit("Modèles en soute : " + ", ".join(nom.lower().replace(" ", "_") for nom, *_ in x.values()) + ".")


# --- Où l'on est, où il sera ------------------------------------------------------------------------------
def _m(p):
    return tuple(x * UA for x in p)


def _elan(ou, pas=0.01):
    """Vitesse en m/s, d'après la place en ua maintenant et un quart d'heure plus tard."""
    return tuple((b - a) * UA / (pas * JOUR) for a, b in zip(ou(0), ou(pas)))


def nous(c):
    """(place en m, vitesse en m/s) du vaisseau : le missile commence avec elles."""
    from . import detours as DT
    solaire = c.vie.get("solaire") or {}
    if DT.en_vol(c) and solaire.get("vitesse"):
        return tuple(solaire["position"]), tuple(solaire["vitesse"])
    return _m(CA.notre_position(c)), _elan(lambda d: CA.notre_position(c, d))


def cible(c, n, jour):
    """(place, vitesse) du navire n ce jour-là, en m et m/s."""
    return _m(N.situer(n, R.mois_du_jour(c.societe, jour))), _elan(lambda d: N.situer(n, R.mois_du_jour(c.societe, jour + d)))


def _navire(c, id_):
    n = next((n for n in N.en_route(c.societe, R.mois_du_jour(c.societe, c.jour)) if n["id"] == id_), None)
    if not n or not any(x["id"] == id_ for x in CA.carte(c)["navires"]):
        raise Interdit("Nous ne savons pas où est ce vaisseau. Tapez carte.")
    return n


def chance(sigma, vue, approche, reste):
    """Chance qu'un missile rattrape son erreur à l'arrivée. sigma : erreur en km ; vue : d'où son nez voit la cible, en km ;
    approche : vitesse relative, reste : réserve, en km/s. Plus il arrive vite, moins il a de temps pour corriger."""
    rattrape = 0.4 + max(0.0, reste) * vue / max(0.1, approche) / 2
    return 1 - exp(-(rattrape / max(0.01, sigma)) ** 2 / 2)


def _nez(m):
    return m.objet.valeurs["vue"]


def solutions(c, n, m):
    """[{jours, elan, approche, reste, sigma, chance, gaz}] : tous les vols qui mènent ce missile à ce navire avant qu'il soit au port."""
    p, v = nous(c)
    fin = R.jour_du_mois(c.societe, n["arrivee"]) - 0.5
    calcul, suivi = erreurs(c)
    r = []
    for jours in DELAIS:
        if jours > m.veille or c.jour + jours > fin:
            break
        q, u = cible(c, n, c.jour + jours)
        x = joindre(p, q, jours * JOUR, (0.0, 0.0, 1.0))
        if x is None:
            continue
        elan, approche = dist(x[0], v) / 1000, dist(x[1], u) / 1000
        sigma = sqrt(calcul ** 2 + suivi ** 2) * jours * JOUR / 1000
        for gaz in (True, False):
            if elan > (m.gaz if gaz else m.reserve - GARDE):
                continue
            reste = m.reserve - (0 if gaz else elan)
            r.append({"jours": jours, "elan": elan, "approche": approche, "reste": reste, "sigma": sigma, "gaz": gaz, "depart": x[0], "chance": chance(sigma, _nez(m), approche, reste)})
    return r


def facons(c, n, m):
    """{façon: solution} : au plus vite, au plus sobre, et à froid quand l'élan du bord suffit."""
    x = solutions(c, n, m)
    chauds, froids, r = [s for s in x if not s["gaz"]], [s for s in x if s["gaz"]], {}
    if chauds:
        r["vite"], r["sobre"] = min(chauds, key=lambda s: s["jours"]), min(chauds, key=lambda s: s["elan"])
    if froids:
        r["froid"] = max(froids, key=lambda s: s["chance"])
    return r


# --- Tirer ----------------------------------------------------------------------------------------------
def en_route(c):
    return c.vie.get("tirs", [])


def _debiter(c, cle, n):
    """Les missiles partis quittent la soute, comme après un combat."""
    tuiles = [t for _, t in c.vaisseau.tuiles()]
    reste = MU.reserve(tuiles, c.vie, c.vaisseau.effets.get("missiles", 0))
    note = dict(MU.charge(c.vie, reste["missiles"]))
    if note:
        note[cle] = max(0, note.get(cle, 0) - n)
    c.vie["munitions"] = {**reste, "missiles": reste["missiles"] - n, "soute": {k: x for k, x in note.items() if x}}
    voulu = _armement(c).get("soute")
    if voulu and cle.startswith("bord:"):
        c.vie["quarts"]["armement"]["soute"] = {k: x for k, y in voulu.items() if (x := y - n if k == cle else y) > 0}


def lancer(c, id_, facon, nombre=1, modele=None):
    if not c.mission:
        raise Interdit("On ne tire pas depuis un quai.")
    if facon not in FACONS:
        raise Interdit("Façons de tirer : " + ", ".join(FACONS) + ".")
    tuiles = [t for _, t in c.vaisseau.tuiles()]
    tubes = 3 * c.vaisseau.nombre("lance_missiles") + 2 * c.vaisseau.nombre("affut_missiles") + (0 if any(t["type"] == "magasin_munitions" for t in tuiles) else 2)
    if not tubes or not MU.pointage(tuiles):
        raise Interdit("Aucun tube, ou personne pour les commander.")
    cle, n = _modele(c, modele), _navire(c, id_)
    nom, m, soute = modeles(c)[cle]
    if not 1 <= nombre <= min(tubes, soute):
        raise Interdit(f"De 1 à {min(tubes, soute)} missiles à la fois.")
    s = facons(c, n, m).get(facon)
    if not s:
        raise Interdit("Ce missile ne peut pas l'atteindre ainsi. Tapez : tirs viser " + id_ + ".")
    c.vie["numero_tir"] = c.vie.get("numero_tir", 0) + 1
    calcul, suivi = erreurs(c)
    p, _ = nous(c)
    t = {"id": f"t{c.vie['numero_tir']}", "cible": id_, "nom": n["nom"], "modele": nom, "nombre": nombre, "facon": facon, "jour": c.jour, "arrive": c.jour + s["jours"], "p": list(p), "v": list(s["depart"]), "reste": s["reste"], "fixe": c.jour,
         "calcul": calcul, "suivi": suivi, "approche": s["approche"], "vue": _nez(m), "furtif": m.objet.valeurs.get("furtif", 0), "degats": m.objet.valeurs["degats"], "tetes": m.tetes, "alerte": False, "signe": False}
    _debiter(c, cle, nombre)
    c.vie["tirs"] = [*en_route(c), t]
    texte = f"Tir {t['id']} : {nombre} × {nom.lower()} vers {n['nom']}, {FACONS[facon]}. Impact attendu dans {_jours(s['jours'])}."
    c.noter(texte)
    if facon != "froid":        # l'éclair trahit aussi celui qui tire
        _reperer(c, t, n, ECLAIR, "l'allumage", True)
    return texte


def _reperer(c, t, n, portee, quoi, signe):
    """Le voit-il ? Vu, il s'écarte, et sait peut-être d'où cela vient."""
    d = dist(place(t, c.jour), cible(c, n, c.jour)[0]) / UA
    if t["alerte"] or _hasard(c, t, quoi) >= 1 / (1 + (d / portee) ** 2):
        return False
    t["alerte"], t["signe"] = c.jour, t["signe"] or signe
    return True


def _hasard(c, t, quoi):
    return Random(f"{c.graine}|tir|{t['id']}|{c.jour}|{quoi}").random()


@lru_cache(maxsize=256)
def _suivre(p, v, dt):
    return propager(p, v, dt)


def place(t, jour):
    """Où est la salve ce jour-là, en m : elle tombe autour du Soleil comme tout le reste."""
    return _suivre(tuple(t["p"]), tuple(t["v"]), max(0.0, min(jour, t["arrive"]) - t["jour"]) * JOUR)[0]


def ecart(t):
    """L'erreur attendue à l'arrivée, en km, si personne ne corrige plus. Une esquive ne compte que depuis l'alerte."""
    total = sqrt(t["calcul"] ** 2 + t["suivi"] ** 2) * (t["arrive"] - t["fixe"])
    if t["alerte"]:
        total = sqrt(total ** 2 + (ESQUIVE * (t["arrive"] - max(t["alerte"], t["fixe"]))) ** 2)
    return total * JOUR / 1000


def _tir(c, id_):
    t = next((t for t in en_route(c) if t["id"] == id_), None)
    if not t:
        raise Interdit("Aucune salve de ce nom : " + (", ".join(t["id"] for t in en_route(c)) or "rien n'est en route") + ".")
    return t


def corriger(c, id_):
    """Remettre la salve sur sa route avec ce que l'on sait aujourd'hui. Plus on attend, plus il faut pousser ; trop tôt, l'erreur revient."""
    t, par = _tir(c, id_), liaison(c)
    if not par:
        raise Interdit("Nos transmissions sont muettes.")
    if t["fixe"] == c.jour:
        raise Interdit("Rien n'a encore eu le temps de dériver.")
    n = _navire(c, t["cible"])
    reste = max(0.05, t["arrive"] - c.jour)
    # L'erreur grandit avec le temps passé depuis la dernière mesure ; la rattraper demande une vitesse, d'autant plus grande qu'il reste peu de temps.
    faite = ecart(t) * (c.jour - t["fixe"]) / (t["arrive"] - t["fixe"])
    cout = CORRIGER * (faite / (reste * JOUR) + ecart(t) / ((t["arrive"] - t["fixe"]) * JOUR))
    if cout > t["reste"] - GARDE / 2:
        raise Interdit(f"Il faudrait {_kms(cout)}, il lui reste {_kms(t['reste'])}.")
    t["reste"], t["fixe"] = t["reste"] - cout, c.jour
    t["calcul"], t["suivi"] = erreurs(c)
    if not t["alerte"] and _hasard(c, t, "liaison") < ENTENDU[par]:
        t["alerte"], t["signe"] = c.jour, True
    texte = f"Salve {t['id']} remise sur sa route pour {_kms(cout)}, par {'un faisceau étroit' if par == 'faisceau' else 'radio'}. " + (f"{n['nom']} change de cap : on nous a entendus." if t["alerte"] == c.jour else "Rien ne dit qu'on nous ait entendus.")
    c.noter(texte)
    return texte


def detruire(c, id_):
    t = _tir(c, id_)
    if not liaison(c):
        raise Interdit("Nos transmissions sont muettes : elle ne vous entend plus.")
    c.vie["tirs"] = [x for x in en_route(c) if x is not t]
    texte = f"Salve {t['id']} détruite sur votre ordre."
    c.noter(texte)
    return texte


# --- Le temps passe -------------------------------------------------------------------------------------
def jour(c):
    """Chaque jour : la cible peut voir la salve, puis vient l'heure de l'impact."""
    for t in list(en_route(c)):
        n = next((n for n in c.societe.get("navires", ()) if n["id"] == t["cible"]), None)
        if n is None:           # arrivé, ou disparu
            _finir(c, t, f"Salve {t['id']} : {t['nom']} n'est plus là. Elle se détruit.")
        elif c.jour >= t["arrive"]:
            _arriver(c, t, n)
        elif _reperer(c, t, n, FROID * (1 - t["furtif"] / 1000), "froid", False):
            c.noter(f"{t['nom']} change de cap : la salve {t['id']} a été vue.")
        elif t["arrive"] - c.jour <= DERNIERS and c.jour - t["fixe"] >= 1:
            _suivre_de_pres(c, t)


def _suivre_de_pres(c, t):
    """Les derniers jours décident de tout : l'officier corrige de lui-même s'il peut le faire sans bruit ; sinon il demande."""
    if liaison(c) == "faisceau":
        try:
            corriger(c, t["id"])
        except Interdit as e:
            c.noter(f"Salve {t['id']} : {e}")
    elif t["arrive"] - c.jour <= 1.5:
        c.noter(f"Salve {t['id']} : impact dans {_jours(t['arrive'] - c.jour)}, erreur de {_km(ecart(t))}. La recaler se ferait par radio, et pourrait s'entendre : tirs corriger {t['id']}.")


def _finir(c, t, texte):
    c.vie["tirs"] = [x for x in en_route(c) if x is not t]
    c.noter(texte)


def reussite(t, n):
    """Chance, pour un missile, d'arriver sur la cible et de passer sa défense."""
    p = chance(ecart(t), t["vue"], t["approche"], t["reste"])
    return p * (1 - ARRET[n["genre"]] * (1 if t["alerte"] else 0.5))


def _arriver(c, t, n):
    r = Random(f"{c.graine}|impact|{t['id']}")
    p = reussite(t, n)
    touches = sum(r.random() < p for _ in range(t["nombre"]))
    if not touches:
        return _finir(c, t, f"Salve {t['id']} : elle passe au large de {t['nom']}, et se détruit une minute après l'heure prévue.")
    elan = min(2.0, 0.5 + 0.5 * (t["approche"] / CHOC) ** 2)
    detruit = touches * t["tetes"] * t["degats"] * elan >= TIENT[n["genre"]]
    genre = N.GENRES[n["genre"]]
    q = Q.coque(c.societe, n)
    if q:       # le vaisseau lui-même garde ses blessures, ou finit là, et son voyage avec lui
        reste = max(0, 1 - touches * t["tetes"] * t["degats"] * elan / TIENT[n["genre"]])
        CN.rendre(c.societe, c.monde, q, R.mois_du_jour(c.societe, c.jour), "des missiles venus de très loin", etat=q["etat"] * reste, fin="detruit" if detruit else None, type_="frappe")
    elif detruit:                      # un voyage d'une vieille sauvegarde
        c.societe["navires"] = [x for x in c.societe["navires"] if x is not n]
    B.fait(c.societe, c.monde, "frappe", n["vers"], f"{n['nom']} ({genre}) {'est perdu corps et biens' if detruit else 'arrive criblé'}, frappé par {'un missile venu' if touches == 1 else 'des missiles venus'} de très loin")
    _finir(c, t, f"Salve {t['id']} : {touches} missile{'s' if touches > 1 else ''} au but, à {t['approche']:.0f} km/s. {n['nom']} est {'détruit' if detruit else 'touché, mais il tient sa route'}.")
    f = F.commettre(c, "arme", GRAVITE[n["genre"]] * (1 if detruit else 0.6), f"avoir tiré de très loin sur {n['nom']} ({genre})", envers=n["proprio"], preuve=60 if t["signe"] else 15)
    A.grief(c, "arme", f"vous avez tiré sur {n['nom']} ({genre}), qui ne vous voyait pas")
    if t["signe"]:              # on a vu d'où venait l'éclair, ou entendu qui parlait
        c.noter(F.apprendre(c, f, "la trace du missile"))


# --- Les écrans -----------------------------------------------------------------------------------------
def _jours(n):
    return f"{n:.0f} jours" if n >= 2 else f"{n * 24:.0f} heures"


def _kms(x):
    return f"{x:.2f} km/s".replace(".", ",") if x < 10 else f"{x:.0f} km/s"


def _km(x):
    return f"{x:,.0f} km".replace(",", "\u202f")


def _pct(p):
    return f"{100 * p:.0f} %" if p >= 0.01 else "moins de 1 %"


def viser(c, id_, modele=None):
    n, cle = _navire(c, id_), _modele(c, modele)
    nom, m, soute = modeles(c)[cle]
    lignes = [f"{n['nom']} ({N.GENRES[n['genre']]}), avec {nom.lower()} : {soute} en soute, {_kms(m.reserve)} de réserve, {m.veille} jours de veille."]
    x = facons(c, n, m)
    for k, s in x.items():
        lignes.append(f"  {k} : impact dans {_jours(s['jours'])}, {_kms(s['elan'])} au départ, {_kms(s['reste'])} pour la suite, erreur de {_km(s['sigma'])} sans correction, {_pct(s['chance'])} de toucher ainsi.")
    if not x:
        lignes.append("  Hors d'atteinte : trop loin pour sa réserve, ou pour le temps qu'il sait attendre.")
    elif c.mission:
        lignes.append(f"  Tapez : tirs lancer {id_} {next(iter(x))} 2")
    return "\n".join(lignes)


def vue(c, dans=0):
    """Ce que montre la carte : les salves en route, et leur place dans tant de jours."""
    r = []
    for t in en_route(c):
        n = next((n for n in c.societe.get("navires", ()) if n["id"] == t["cible"]), None)
        x, y, z = (k / UA for k in place(t, c.jour + dans))
        r.append({**{k: t[k] for k in ("id", "nom", "cible", "nombre", "modele", "arrive")}, "x": x, "y": y, "z": z, "trace": [[k / UA for k in place(t, t["jour"] + (t["arrive"] - t["jour"]) * i / 24)] for i in range(25)],
                  "reste": round(t["reste"], 2), "ecart": round(ecart(t)), "chance": round(100 * reussite(t, n)) if n else 0, "alerte": bool(t["alerte"]), "liaison": liaison(c)})
    return r


def ecran(c):
    calcul, suivi = erreurs(c)
    par = {"faisceau": "un faisceau étroit, presque muet", "radio": "la radio, qui s'entend", None: "rien : les transmissions sont muettes"}[liaison(c)]
    lignes = [f"Nos calculs se trompent de {calcul:.1f} m/s, et nous suivons les autres à {suivi:.1f} m/s près. On corrige par {par}.".replace(".", ",", 2)]
    for t in vue(c):
        lignes.append(f"  {t['id']} : {t['nombre']} × {t['modele'].lower()} vers {t['nom']}, impact dans {_jours(t['arrive'] - c.jour)}, reste {_kms(t['reste'])}, erreur de {_km(t['ecart'])}, {t['chance']} % par missile" + (", la cible s'écarte" if t["alerte"] else ""))
    proches = sorted(CA.carte(c)["navires"], key=lambda n: n["distance"])[:10]
    if modeles(c):
        lignes += ["VAISSEAUX CONNUS, les plus proches d'abord", *(f"  {n['id']:6} {n['nom']:20} {n['nom_genre']:20} {n['distance']:5.2f} ua" for n in proches), "tirs viser NAVIRE dit s'il est à portée."]
    else:
        lignes.append("Aucun missile en soute.")
    return "\n".join(lignes)


def commande(c, cmd, args):
    if cmd != "tirs":
        return None
    if not args:
        return ecran(c)
    quoi, reste = args[0], args[1:]
    if quoi == "viser" and reste:
        return viser(c, reste[0], "_".join(reste[1:]) or None)
    if quoi == "lancer" and len(reste) >= 2:
        nombre, *modele = reste[2:] if len(reste) > 2 and reste[2].isdigit() else ("1", *reste[2:])
        return lancer(c, reste[0], reste[1], int(nombre), "_".join(modele) or None)
    if quoi in ("corriger", "detruire") and reste:
        return {"corriger": corriger, "detruire": detruire}[quoi](c, reste[0])
    return AIDE
