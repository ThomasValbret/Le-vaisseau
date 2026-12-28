"""Tirer sur un vaisseau que l'on n'atteindra que dans des jours, ou des semaines.

Rien n'est réglé à la main : le missile part avec l'élan du vaisseau, le Soleil courbe sa route (transferts.py), la cible avance pendant
ce temps, et la réserve du missile est celle de objets/munitions.py. Ce qui décide du coup :

- le calcul : une erreur de quelques mètres par seconde au départ devient des milliers de kilomètres en trois semaines ;
- la correction : elle remet l'erreur à zéro, coûte du carburant, et demande une liaison que l'on peut entendre ;
- la discrétion : un moteur qui s'allume se voit de loin. Largué à froid, le missile n'a que ses jets de gaz et l'élan du bord. S'il est vu, la cible s'écarte ;
- l'attente : sans cœur de veille, il s'éteint au bout de quelques jours.

Les salves sont dans le registre spatial de la société, des nombres simples. Un missile qui manque son but se détruit une minute après l'heure prévue.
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
from societe import trafic

from . import allegeance as A
from . import carte as CA
from . import chantier_naval as CN
from . import fautes as F
from . import histoire as H
from . import horloge as HEURE
from . import registre_spatial as RS
from . import identite as ID
from . import munitions as MU
from .transferts import UA, joindre, norme, propager
from .vaisseau import SEUIL_MARCHE, Interdit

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
ARRET = {"patrouille": 0.55, "cargo": 0.1, "passagers": 0.1, "exil": 0.05, "rodeur": 0.4, "navette": 0.05, "taxi": 0, "yacht": 0.15}      # chance d'arrêter chaque missile
TIENT = {"patrouille": 420, "cargo": 160, "passagers": 220, "exil": 120, "rodeur": 320, "navette": 90, "taxi": 40, "yacht": 90}        # dégâts qui suffisent à le perdre
GRAVITE = {"patrouille": 60, "cargo": 70, "passagers": 100, "exil": 100, "rodeur": 40, "navette": 100, "taxi": 90, "yacht": 90}
CHOC = 27.0              # km/s : la vitesse des dégâts écrits, comme dans vaisseau/arsenal.py
TABLE, FAISCEAU = "table_tir_lointain", "faisceau_salve"

AIDE = """\
TIRS      tirs                                les missiles en route, et les vaisseaux que l'on peut atteindre
          tirs viser NAVIRE [MODELE]          les façons de l'atteindre : vite, sobre, à froid
          tirs lancer NAVIRE FACON [N] [MODELE]   tire N missiles ; FACON : vite, sobre ou froid
          tirs corriger TIR                   remet la salve sur sa route ; la liaison peut s'entendre
          tirs detruire TIR                   ordonne à la salve de se détruire
          tirs esquiver SALVE                 s'écarte d'une salve qui vient sur nous
          tirs intercepter SALVE [N]          envoie N missiles à sa rencontre"""
FACONS = {"vite": "au plus vite", "sobre": "avec le moins de carburant", "froid": "à froid, sans rien allumer"}


# --- Ce que le bord sait faire --------------------------------------------------------------------------
def _a_bord(c, id_):
    from .amenagement import _support
    return id_ in c.vaisseau.amenagements and _support(c.vaisseau, id_)


def precision(tuiles, connues, competence, table):
    """(erreur de calcul, erreur de suivi) en m/s d'un tireur, quel qu'il soit. competence : celle de son navigateur, sur 1000 ; table : a-t-il une table de tir lointain ?"""
    tuiles = list(tuiles)
    calcul = CALCUL * (1 - 0.5 * (MU.pointage(tuiles) == 1000)) * (1 - 0.4 * competence / 1000) * (0.3 if table else 1)
    calcul *= 0.75 ** len(connues & {"trajets_continus", "ia_navigation", "mecanique_orbitale"})
    yeux = sum(t["type"] == "capteur" and t["etat"] >= SEUIL_MARCHE for t in tuiles)
    return calcul, SUIVI / sqrt(1 + yeux) * 0.75 ** len(connues & {"fusion_donnees", "antenne_reseau", "detecteurs_quantiques"})


def erreurs(c):
    """Celles de notre bord. Les pièces, les gens et les technologies les réduisent."""
    nav = c.equipage.get(c.postes.get("navigation"))
    return precision((t for _, t in c.vaisseau.tuiles()), connues_a_bord(c.bord), nav["competence"] if nav else 0, _a_bord(c, TABLE))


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
    if solaire.get("vol_solaire") and getattr(getattr(c, "bord3d", None), "vol", None):
        return c.bord3d.vol.position, c.bord3d.vol.vitesse
    if DT.en_vol(c) and solaire.get("vitesse"):
        return tuple(solaire["position"]), tuple(solaire["vitesse"])
    return _m(CA.notre_position(c, HEURE.dans_le_jour(c) / JOUR)), _elan(lambda d: CA.notre_position(c, d + HEURE.dans_le_jour(c) / JOUR))


def cible(c, n, jour):
    """(place, vitesse) du navire n ce jour-là, en m et m/s."""
    return _m(CA.situer(c, n, R.mois_du_jour(c.societe, jour))), _elan(lambda d: CA.situer(c, n, R.mois_du_jour(c.societe, jour + d)))


def _navire(c, id_):
    n = next((n for n in trafic.en_route(c.societe, c.monde, R.mois_du_jour(c.societe, HEURE.date(c))) if n["id"].lower() == id_.lower()), None)
    if not n or not any(x["id"] == n["id"] for x in CA.carte(c, HEURE.dans_le_jour(c) / JOUR)["navires"]):
        raise Interdit("Nous ne savons pas où est ce vaisseau. Tapez carte.")
    if n.get("avec") == Q.AVEC_NOUS:
        raise Interdit("Il est à côté de nous : à cette distance, on tire à vue, pas pour dans plusieurs jours.")
    return n


def chance(sigma, vue, approche, reste):
    """Chance qu'un missile rattrape son erreur à l'arrivée. sigma : erreur en km ; vue : d'où son nez voit la cible, en km ;
    approche : vitesse relative, reste : réserve, en km/s. Plus il arrive vite, moins il a de temps pour corriger."""
    rattrape = 0.4 + max(0.0, reste) * vue / max(0.1, approche) / 2
    return 1 - exp(-(rattrape / max(0.01, sigma)) ** 2 / 2)


def _nez(m):
    return m.objet.valeurs["vue"]


def vols(depart, but, jour, fin, m, erreur):
    """[{jours, elan, approche, reste, sigma, chance, gaz}] : tous les vols qui mènent ce missile à son but avant le jour `fin`.

    depart : (place, vitesse) du tireur ; but(jour) : celles de la cible, comme il la connaît ; erreur : ses m/s de calcul et de suivi."""
    p, v = depart
    r = []
    for jours in DELAIS:
        if jours > m.veille or jour + jours > fin:
            break
        q, u = but(jour + jours)
        x = joindre(p, q, jours * JOUR, (0.0, 0.0, 1.0))
        if x is None:
            continue
        elan, approche = dist(x[0], v) / 1000, dist(x[1], u) / 1000
        sigma = sqrt(erreur[0] ** 2 + erreur[1] ** 2) * jours * JOUR / 1000
        for gaz in (True, False):
            if elan > (m.gaz if gaz else m.reserve - GARDE):
                continue
            reste = m.reserve - (0 if gaz else elan)
            r.append({"jours": jours, "elan": elan, "approche": approche, "reste": reste, "sigma": sigma, "gaz": gaz, "depart": x[0], "chance": chance(sigma, _nez(m), approche, reste)})
    return r


def solutions(c, n, m):
    """Nos vols possibles vers ce navire, avant qu'il soit au port."""
    return vols(nous(c), lambda jour: cible(c, n, jour), HEURE.date(c), R.jour_du_mois(c.societe, n["arrivee"]) - 0.5, m, erreurs(c))


def choisir(x):
    """{façon: solution} : au plus vite, au plus sobre, et à froid quand l'élan du bord suffit."""
    chauds, froids, r = [s for s in x if not s["gaz"]], [s for s in x if s["gaz"]], {}
    if chauds:
        r["vite"], r["sobre"] = min(chauds, key=lambda s: s["jours"]), min(chauds, key=lambda s: s["elan"])
    if froids:
        r["froid"] = max(froids, key=lambda s: s["chance"])
    return r


def facons(c, n, m):
    return choisir(solutions(c, n, m))


def salve(id_, modele, m, nombre, facon, s, jour, place, erreur, **plus):
    """Une salve en vol, la nôtre ou celle d'un autre : des nombres simples."""
    return {"id": id_, "modele": modele, "nombre": nombre, "facon": facon, "jour": jour, "arrive": jour + s["jours"], "p": list(place), "v": list(s["depart"]), "reste": s["reste"], "fixe": jour, "calcul": erreur[0], "suivi": erreur[1],
            "approche": s["approche"], "vue": _nez(m), "furtif": m.objet.valeurs.get("furtif", 0), "degats": m.objet.valeurs["degats"], "tetes": m.tetes, "alerte": False, "signe": False, **plus}


# --- Tirer ----------------------------------------------------------------------------------------------
def en_route(c):
    return RS.routes(c, "emis")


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


def tubes(c):
    """Missiles que nos lanceurs peuvent envoyer d'un coup ; 0 si personne ne les commande."""
    tuiles = [t for _, t in c.vaisseau.tuiles()]
    n = 3 * c.vaisseau.nombre("lance_missiles") + 2 * c.vaisseau.nombre("affut_missiles") + (0 if any(t["type"] == "magasin_munitions" for t in tuiles) else 2)
    return n if MU.pointage(tuiles) else 0


def lancer(c, id_, facon, nombre=1, modele=None):
    if not c.mission:
        raise Interdit("On ne tire pas depuis un quai.")
    if facon not in FACONS:
        raise Interdit("Façons de tirer : " + ", ".join(FACONS) + ".")
    prets = tubes(c)
    if not prets:
        raise Interdit("Aucun tube, ou personne pour les commander.")
    cle, n = _modele(c, modele), _navire(c, id_)
    nom, m, soute = modeles(c)[cle]
    if not 1 <= nombre <= min(prets, soute):
        raise Interdit(f"De 1 à {min(prets, soute)} missiles à la fois.")
    s = facons(c, n, m).get(facon)
    if not s:
        raise Interdit("Ce missile ne peut pas l'atteindre ainsi. Tapez : tirs viser " + id_ + ".")
    trafic.inscrire(c.societe, c.monde, n)       # un vaisseau de ligne courte n'était pas au registre : il y entre, puisqu'il va lui arriver quelque chose
    c.vie["numero_tir"] = c.vie.get("numero_tir", 0) + 1
    t = salve(f"t{c.vie['numero_tir']}", nom, m, nombre, facon, s, HEURE.date(c), nous(c)[0], erreurs(c), cible=n["id"], nom=ID.nom(c, n))
    _debiter(c, cle, nombre)
    t.update(mode="route", sens="emis")
    RS.enregistrer(c, t)
    texte = f"Tir {t['id']} : {nombre} × {nom.lower()} vers {ID.nom(c, n)}, {FACONS[facon]}. Impact attendu dans {_jours(s['jours'])}."
    c.noter(texte)
    if facon != "froid":        # l'éclair trahit aussi celui qui tire
        _reperer(c, t, n, ECLAIR, "l'allumage", True)
    return texte


def visible(d, portee, capteurs):
    """Chance de remarquer une salve à d ua. portee : d'où deux capteurs ont une chance sur deux ; en avoir quatre fois plus double la distance."""
    return 1 / (1 + (d / (portee * sqrt(max(1, capteurs) / 2))) ** 2)


def _capteurs(c, n):
    """Ce que ce navire a pour nous voir venir. Sa commande suffit à le dire : inutile de le dessiner chaque jour."""
    q = Q.coque(c.societe, n)
    return CN.cahier(q, CN.sues(c.societe, c.bord.monde, q))["plus"].get("capteur", 1) if q else 2


def _reperer(c, t, n, portee, quoi, signe):
    """Le voit-il ? Vu, il s'écarte, et sait peut-être d'où cela vient."""
    d = dist(place(t, HEURE.date(c)), cible(c, n, HEURE.date(c))[0]) / UA
    if t["alerte"] or _hasard(c, t, quoi) >= visible(d, portee, _capteurs(c, n)):
        return False
    t["alerte"], t["signe"] = HEURE.date(c), t["signe"] or signe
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
    """L'erreur attendue à l'arrivée, en km, si personne ne corrige plus. Une esquive (en m/s) ne compte que depuis l'alerte."""
    total = sqrt(t["calcul"] ** 2 + t["suivi"] ** 2) * (t["arrive"] - t["fixe"])
    if t["alerte"]:
        total = sqrt(total ** 2 + (t.get("esquive", ESQUIVE) * (t["arrive"] - max(t["alerte"], t["fixe"]))) ** 2)
    return total * JOUR / 1000


def _tir(c, id_):
    t = next((t for t in en_route(c) if t["id"] == id_), None)
    if not t:
        raise Interdit("Aucune salve de ce nom : " + (", ".join(t["id"] for t in en_route(c)) or "rien n'est en route") + ".")
    return t


def recaler(t, jour, erreur):
    """Remet cette salve sur sa route et rend les km/s dépensés. Interdit s'il ne lui en reste pas assez."""
    reste = max(0.05, t["arrive"] - jour)
    # L'erreur grandit avec le temps passé depuis la dernière mesure ; la rattraper demande une vitesse, d'autant plus grande qu'il reste peu de temps.
    faite = ecart(t) * (jour - t["fixe"]) / (t["arrive"] - t["fixe"])
    cout = CORRIGER * (faite / (reste * JOUR) + ecart(t) / ((t["arrive"] - t["fixe"]) * JOUR))
    if cout > t["reste"] - GARDE / 2:
        raise Interdit(f"Il faudrait {_kms(cout)}, il lui reste {_kms(t['reste'])}.")
    t.update(reste=t["reste"] - cout, fixe=jour, calcul=erreur[0], suivi=erreur[1])
    return cout


def corriger(c, id_):
    """Remettre la salve sur sa route avec ce que l'on sait aujourd'hui. Plus on attend, plus il faut pousser ; trop tôt, l'erreur revient."""
    t, par = _tir(c, id_), liaison(c)
    if not par:
        raise Interdit("Nos transmissions sont muettes.")
    if t["fixe"] >= HEURE.date(c):
        raise Interdit("Rien n'a encore eu le temps de dériver.")
    _navire(c, t["cible"])                   # il faut encore savoir où elle est
    cout = recaler(t, HEURE.date(c), erreurs(c))
    if not t["alerte"] and _hasard(c, t, "liaison") < ENTENDU[par]:
        t["alerte"], t["signe"] = HEURE.date(c), True
    texte = f"Salve {t['id']} remise sur sa route pour {_kms(cout)}, par {'un faisceau étroit' if par == 'faisceau' else 'radio'}. " + (f"{t['nom']} change de cap : on nous a entendus." if t["alerte"] == HEURE.date(c) else "Rien ne dit qu'on nous ait entendus.")
    c.noter(texte)
    return texte


def detruire(c, id_):
    t = _tir(c, id_)
    if not liaison(c):
        raise Interdit("Nos transmissions sont muettes : elle ne vous entend plus.")
    RS.retirer(c, t)
    texte = f"Salve {t['id']} détruite sur votre ordre."
    c.noter(texte)
    return texte


# --- Le temps passe -------------------------------------------------------------------------------------
def echeances(c, date):
    """Les impacts ont une date physique, pas seulement un numéro de jour."""
    for t in list(en_route(c)):
        if date >= t["arrive"]:
            n = next((n for n in c.societe.get("navires", ()) if n["id"] == t["cible"]), None)
            if n is None:
                _finir(c, t, f"Salve {t['id']} : {t['nom']} n'est plus là. Elle se détruit.")
            else:
                _arriver(c, t, n)


def jour(c):
    """Veille macroscopique quotidienne ; l'échéancier continu résout aussi les impacts entre deux jours."""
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
    RS.retirer(c, t)
    c.noter(texte)


def reussite(t, n, arret=None):
    """Chance, pour un missile, d'arriver sur la cible et de passer sa défense. arret : ce qu'elle arrête ; à défaut, ce que l'on suppose d'un tel navire."""
    p = chance(ecart(t), t["vue"], t["approche"], t["reste"])
    return p * (1 - (ARRET[n["genre"]] * (1 if t["alerte"] else 0.5) if arret is None else arret))


def arret(antimissiles, leurres, prevenu):
    """Part des missiles qu'arrêtent des batteries et des leurres, chez nous comme chez les autres. Surpris, on en arrête deux fois moins."""
    return (1 - 0.75 ** antimissiles * 0.9 ** min(3, leurres)) * (1 if prevenu else 0.5)


def _defense(c, t, n):
    q = Q.coque(c.societe, n)
    if not q:
        return None
    k = CN.capacites(CN.dessiner(c.societe, c.bord.monde, q))
    return arret(k["antimissiles"], k["leurres"], t["alerte"])


def choc(t):
    """Ce que sa vitesse ajoute, ou retire, aux dégâts écrits."""
    return min(2.0, 0.5 + 0.5 * (t["approche"] / CHOC) ** 2)


def _arriver(c, t, n):
    r = Random(f"{c.graine}|impact|{t['id']}")
    p = reussite(t, n, _defense(c, t, n))
    touches = sum(r.random() < p for _ in range(t["nombre"]))
    if not touches:
        return _finir(c, t, f"Salve {t['id']} : elle passe au large de {t['nom']}, et se détruit une minute après l'heure prévue.")
    elan = choc(t)
    detruit = touches * t["tetes"] * t["degats"] * elan >= TIENT[n["genre"]]
    genre = N.GENRES[n["genre"]]
    q = Q.coque(c.societe, n)
    if q:       # le vaisseau lui-même garde ses blessures, ou finit là, et son voyage avec lui
        reste = max(0, 1 - touches * t["tetes"] * t["degats"] * elan / TIENT[n["genre"]])
        CN.rendre(c.societe, c.bord.monde, q, R.mois_du_jour(c.societe, c.jour), "des missiles venus de très loin", etat=q["etat"] * reste, fin="detruit" if detruit else None, type_="frappe")
    elif detruit:                      # un voyage d'une vieille sauvegarde
        c.societe["navires"] = [x for x in c.societe["navires"] if x["id"] != n["id"]]
    B.fait(c.societe, c.monde, "frappe", n["vers"], f"{n['nom']} ({genre}) {'est perdu corps et biens' if detruit else 'arrive criblé'}, frappé par {'un missile venu' if touches == 1 else 'des missiles venus'} de très loin")
    _finir(c, t, f"Salve {t['id']} : {touches} missile{'s' if touches > 1 else ''} au but, à {t['approche']:.0f} km/s. {t['nom']} est {'détruit' if detruit else 'touché, mais il tient sa route'}.")
    from . import tirs_recus as TR
    riposte = TR.nous_a_vises(c, n.get("coque"))        # on lui rend la pareille : cela se reproche bien moins
    f = F.commettre(c, "arme", GRAVITE[n["genre"]] * (1 if detruit else 0.6) * (0.3 if riposte else 1), f"avoir tiré de très loin sur {n['nom']} ({genre})", envers=n["proprio"], preuve=60 if t["signe"] else 15)
    if not riposte:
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
    lignes = [f"{ID.nom(c, n)} ({N.GENRES[n['genre']] if ID.connu(c, n) else 'vaisseau inconnu'}), avec {nom.lower()} : {soute} en soute, {_kms(m.reserve)} de réserve, {m.veille} jours de veille."]
    x = facons(c, n, m)
    for k, s in x.items():
        lignes.append(f"  {k} : impact dans {_jours(s['jours'])}, {_kms(s['elan'])} au départ, {_kms(s['reste'])} pour la suite, erreur de {_km(s['sigma'])} sans correction, {_pct(s['chance'])} de toucher ainsi.")
    if not x:
        lignes.append("  Hors d'atteinte : trop loin pour sa réserve, ou pour le temps qu'il sait attendre.")
    elif c.mission:
        lignes.append(f"  Tapez : tirs lancer {id_} {next(iter(x))} 2")
    return "\n".join(lignes)


def vue(c, dans=None):
    """Ce que montre la carte : les salves en route, et leur place dans tant de jours."""
    dans = HEURE.dans_le_jour(c) / JOUR if dans is None else dans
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
    from . import tirs_recus as TR
    lignes += TR.dire(c)
    proches = sorted(CA.carte(c, HEURE.dans_le_jour(c) / JOUR)["navires"], key=lambda n: n["distance"])[:10]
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
    if quoi in ("esquiver", "intercepter") and reste:
        from . import tirs_recus as TR
        return TR.esquiver(c, reste[0]) if quoi == "esquiver" else TR.intercepter(c, reste[0], int(reste[1]) if len(reste) > 1 and reste[1].isdigit() else 1)
    return AIDE
