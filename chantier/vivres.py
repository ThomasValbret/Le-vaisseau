"""Les vivres : ce que l'on charge, ce que l'intendant en dit, et ce qui en disparaît.

Le stock réel est celui des piles (objets_bord.py). Le capitaine n'en voit que le compte de l'intendance : ce qui a été
chargé, moins ce qui a été servi. Une perte ou un vol n'y paraît qu'au prochain inventaire bien tenu, ou quand le
capitaine va compter lui-même, ce que tout le monde n'apprécie pas.
"""
from math import ceil

from . import contenu as C
from . import personnes as PE
from . import vie as V
from .histoire import tirage
from .vaisseau import Interdit

MARGE = {"sorte": "pourcent", "nombre": 25}
SORTES = {"pourcent": 200, "rations": 5000}    # ce que l'on peut demander au plus
INVENTAIRE = 10                                # jours entre deux inventaires de l'intendance
PERTE = 0.02                                   # part du stock qu'une négligence égare
DERANGE = 2                                    # jours où les officiers de la passerelle s'en ressentent
PASSERELLE = ("navigation", "transmissions", "armement")
AIME = {"travailleur": 14, "discipline": 10, "protecteur": 6}
N_AIME_PAS = {"indiscipline": -14, "paresseux": -8, "ambitieux": -4}
INDEPENDANTS = ("libertaire", "autonomiste")
SOUPCON = -14                                  # celui qui s'est servi réagit comme un indépendant : un indice, jamais une preuve
MEMOIRE = 60                                   # jours où un vol laisse mal à l'aise


def _lire(c):
    return c.vie.get("vivres") or {}


def _etat(c):
    return c.vie.setdefault("vivres", {})


def reel(c):
    from . import objets_bord as OB
    return OB.nombre(c, "rations")


def compte(c):
    """Ce que l'intendance croit avoir."""
    return max(0, reel(c) + _lire(c).get("ecart", 0))


def bouches(c, mission=None):
    return max(0, c.personnes(mission) - c.vaisseau.somme("nourrit"))


# --- Charger ----------------------------------------------------------------------------------
def marge(c):
    return dict(_lire(c).get("marge") or MARGE)


def regler_marge(c, sorte, nombre):
    if sorte not in SORTES:
        raise Interdit("La marge se donne en pourcent ou en rations.")
    if not isinstance(nombre, int) or not 0 <= nombre <= SORTES[sorte]:
        raise Interdit(f"Marge attendue : de 0 à {SORTES[sorte]}.")
    _etat(c)["marge"] = {"sorte": sorte, "nombre": nombre}


def chargement(c):
    """{jours, route, marge, total, place} pour la prochaine route, ou None si l'on ne sait pas où l'on va."""
    try:
        m = c.mission_suivante()
        plan = m and c.plan(m)
    except Interdit:
        return None
    if not plan:
        return None
    place, route, r = c.vaisseau.somme("rations"), ceil(plan["jours"] * bouches(c, m)), marge(c)
    plus = ceil(route * r["nombre"] / 100) if r["sorte"] == "pourcent" else r["nombre"]
    return {"jours": plan["jours"], "route": route, "marge": plus, "total": min(place, route + plus), "place": place}


def voulu(c):
    """Rations que le port doit mettre à bord."""
    prevu = None if c.mission else chargement(c)
    return c.vaisseau.somme("rations") if prevu is None else prevu["total"]


# --- Compter ----------------------------------------------------------------------------------
def responsable(c):
    """Le sous-officier, à défaut l'officier, qui tient les comptes."""
    from . import commandement as COM
    d = COM.domaine(c, "intendance")
    return d["sous_officier"] or d["officier"]


def egarer(c):
    """Un inventaire négligé perd de vraies rations. Le compte n'en dit rien."""
    from . import objets_bord as OB
    perdu = OB.consommer(c, "rations", max(1, round(PERTE * reel(c))))
    _etat(c)["ecart"] = _lire(c).get("ecart", 0) + perdu
    return perdu


def voler(c, nom, nombre, objet="rations", raison=None):
    """Quelqu'un se sert. Renvoie ce qui a vraiment disparu."""
    from . import objets_bord as OB
    if "objets" not in c.vie.get("quarts", {}):
        return 0                    # sans stock tenu, il n'y a rien à prendre
    pris = OB.consommer(c, objet, nombre)
    if pris:
        e = _etat(c)
        e["larcins"] = [x for x in e.get("larcins", []) if c.jour - x["jour"] <= MEMOIRE] + [{"nom": nom, "jour": c.jour, "nombre": pris, "objet": objet, "raison": raison}]
        if objet == "rations":
            e["ecart"] = e.get("ecart", 0) + pris
            p = c.vie.get("repas", {}).get("gens", {}).get(nom)
            if p:  # celui qui vole mange
                p["dette"] = p.get("dette", 0) - 100 * min(2, pris)
    return pris


# --- Surveiller -------------------------------------------------------------------------------
INFLUENCE = 3        # ce que coûte la place, auprès de ceux que l'on sert
ESTIME = -12         # ce qu'en pensent la plupart des hommes, le premier jour


def surveillant(c):
    nom = _lire(c).get("surveillant")
    return nom if nom in c.equipage else None


def surveiller(c, nom):
    """Confie les caméras à un sous-officier, à plein temps. Une place facultative, et mal vue. None y met fin."""
    if nom is None:
        _etat(c).pop("surveillant", None)
        return "Plus personne ne surveille les caméras."
    nom = c._personne(nom)
    if c.equipage[nom]["grade"] != C.SOUS_OFFICIER:
        raise Interdit(f"{nom} n'est pas sous-officier.")
    if surveillant(c) == nom:
        raise Interdit(f"{nom} surveille déjà les caméras.")
    camp = "ONU" if c.onu else c.allegeance.get("camp")
    if camp in c.relations:
        if c.relations[camp] < INFLUENCE:
            raise Interdit(f"Il faut {INFLUENCE} crédits relationnels ({camp}), vous en avez {c.relations[camp]}.")
        c.relations[camp] -= INFLUENCE
    _etat(c)["surveillant"] = nom
    for n in c.equipage:
        if n != nom:
            _juger_surveillance(c, n, ESTIME)
    texte = f"{nom} surveille désormais les caméras. La plupart des hommes n'aiment pas cela."
    c.noter(texte)
    return texte


def _juger_surveillance(c, nom, points):
    V._confiance(c, [nom], -points // 3 if "discipline" in PE.de(c, nom)["traits"] else points)


def temoin(c, voleur, t):
    """(qui, preuve sur cent), ou (None, 0). Un officier peut passer là ; les caméras ne servent que si quelqu'un les regarde."""
    chefs = sorted({n for n in (*c.postes.values(), responsable(c)) if n in c.equipage and n != voleur})
    for i, n in enumerate(chefs):
        if tirage(c.graine, "ronde", n, c.jour, t) % 100 < 7:
            return n, 90
    qui = surveillant(c)
    if qui and qui != voleur:
        from . import cameras as CAM
        vues = {tuple(k) for k in CAM.regard(c)[0]}
        soutes = {tuple(p["case"]) for p in c.vie["quarts"]["objets"]["piles"] if p["objet"] == "rations"}
        part = len(soutes & vues) / len(soutes) if soutes else 0
        if t % 100 < 80 * part * (0.4 + 0.6 * adresse_compte(c, qui)):
            return f"{qui}, aux caméras,", 60
    return None, 0


def _voleurs(c):
    return {x["nom"] for x in _lire(c).get("larcins", ()) if c.jour - x["jour"] <= MEMOIRE and x["nom"] in c.equipage}


def journee(c):
    """L'intendance refait son inventaire, plus ou moins bien."""
    if "quarts" not in c.vie or "objets" not in c.vie["quarts"]:
        return
    e = _etat(c)
    if surveillant(c) and c.jour % 30 == 0:
        for n in c.equipage:
            if n != surveillant(c):
                _juger_surveillance(c, n, ESTIME // 3)
    if c.jour - e.setdefault("inventaire", c.jour) < INVENTAIRE or c.vie["retards"].get("inventaire", 0) >= V.ALERTE:
        return
    e["inventaire"], qui, ecart = c.jour, responsable(c), e.get("ecart", 0)
    if qui in _voleurs(c):
        return                      # il connaît la différence, et ne l'écrit pas
    adresse = 0.3 if qui is None else min(1.0, 0.25 + adresse_compte(c, qui))
    trouve = round(ecart * adresse)
    faute = round((1 - adresse) * 0.03 * reel(c) * (tirage(c.graine, "inventaire", c.jour) % 201 - 100) / 100)
    e.update(ecart=ecart - trouve + faute, compte_par=qui, compte_jour=c.jour)
    if trouve - faute >= 3:
        c.noter(f"Inventaire{f' de {qui}' if qui else ''} : il manque {trouve - faute} rations sur le compte.")


def adresse_compte(c, nom):
    """Adresse d'un comptable, de 0 à 1."""
    f = PE.de(c, nom)
    return (f["competence"] + f["competences"].get("gestion_equipage", 0)) / 2000


def compter(c):
    """Le capitaine compte lui-même. Le chiffre est juste ; le geste se remarque."""
    if "quarts" not in c.vie:
        raise Interdit("Le bord n'est pas encore en service.")
    e = _etat(c)
    if e.get("recompte") == c.jour:
        raise Interdit("Vous avez déjà compté aujourd'hui.")
    ecart, voleurs = e.get("ecart", 0), _voleurs(c)
    pour, contre, aide = [], [], manque_de_bras(c)
    for nom in sorted(c.equipage):
        f = PE.de(c, nom)
        points = sum(AIME.get(t, 0) + N_AIME_PAS.get(t, 0) for t in f["traits"]) + (SOUPCON if f["idee"] in INDEPENDANTS or nom in voleurs else 0)
        if aide:                    # personne ne dit pourquoi il est descendu : on juge à ce que la soute avait besoin de bras
            points = max(6, points) if nom not in voleurs else points // 2
        if points:
            V._confiance(c, [nom], points)
        if points >= 6:
            pour.append(nom)
        elif points <= -6:
            contre.append(nom)
    e.update(ecart=0, recompte=c.jour, inventaire=c.jour, compte_par=c.capitaine["nom"], compte_jour=c.jour)
    juste = "Le compte est bon" if not ecart else f"Il en manque {ecart}" if ecart > 0 else f"Il y en a {-ecart} de plus que prévu"
    texte = f"Vous comptez vous-même : {reel(c)} rations. {juste}."
    if pour:
        texte += f" {_noms(pour)} {'apprécie' if len(pour) == 1 else 'apprécient'} de vous voir au travail."
    if contre:
        texte += f" {_noms(contre)} {'le prend' if len(contre) == 1 else 'le prennent'} mal."
    c.noter(texte)
    return texte


def manque_de_bras(c):
    """Vrai quand l'intendance n'y suffit plus : un capitaine en soute passe alors pour une paire de bras, pas pour un surveillant."""
    return any(c.vie["retards"].get(k, 0) >= V.ALERTE for k in ("inventaire", "cuisine", "menage"))


def _noms(noms):
    return noms[0] if len(noms) == 1 else ", ".join(noms[:-1]) + " et " + noms[-1]


def derange(c, domaine):
    """Vrai quand la passerelle se passe de son capitaine, parti compter les caisses."""
    jour = _lire(c).get("recompte")
    return jour is not None and domaine in PASSERELLE and 0 <= c.jour - jour < DERANGE


def selon_le_compte(c, piles):
    """Les piles telles que l'intendance les écrit : l'écart se cache dans la plus grosse."""
    ecart, rations = _lire(c).get("ecart", 0), [p for p in piles if p["objet"] == "rations"]
    if not ecart or not rations:
        return piles
    grosse = max(rations, key=lambda p: p["nombre"])
    return [{**p, "nombre": max(0, p["nombre"] + ecart), "kg": round(p["kg"] * max(0, p["nombre"] + ecart) / max(1, p["nombre"]), 1)} if p is grosse else p for p in piles]


def vue(c):
    e, n = _lire(c), compte(c)
    return {"compte": n, "jours": int(n / max(1, bouches(c))), "par": e.get("compte_par") or responsable(c), "jour": e.get("compte_jour"),
            "surveillant": surveillant(c), "candidats": sorted(n for n, f in c.equipage.items() if f["grade"] == C.SOUS_OFFICIER), "influence": INFLUENCE,
            "possible": e.get("recompte") != c.jour, "marge": marge(c), "chargement": None if c.mission else chargement(c)}
