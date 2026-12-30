"""Les vivres : ce que l'on charge, ce que l'intendant en dit, et ce qui en disparaît.

Le stock réel est celui des piles (objets_bord.py). Le capitaine n'en voit que le compte de l'intendance : ce qui a été
chargé, moins ce qui a été servi. Une perte ou un vol n'y paraît qu'au prochain inventaire bien tenu, ou quand le
capitaine va compter lui-même, ce que tout le monde n'apprécie pas.
"""
from math import ceil

from . import contenu as C
from . import personnes as PE
from . import vie as V
from .presence import TRACE as DERANGE
from .histoire import tirage
from .vaisseau import Interdit

MARGE = {"sorte": "pourcent", "nombre": 25}
SORTES = {"pourcent": 200, "rations": 5000}    # ce que l'on peut demander au plus
INVENTAIRE = 10                                # jours entre deux inventaires de l'intendance
PERTE = 0.02                                   # part du stock qu'une négligence égare
AIME = {"travailleur": 14, "discipline": 10, "protecteur": 6}
N_AIME_PAS = {"indiscipline": -14, "paresseux": -8, "ambitieux": -4}
INDEPENDANTS = ("libertaire", "autonomiste")
SOUPCON = -14                                  # celui qui s'est servi réagit comme un indépendant : un indice, jamais une preuve
MEMOIRE = 60                                   # jours où un vol laisse mal à l'aise


# Ce que l'on embarque pour une personne et un jour : (nom, technologie, part du poids, part du volume, dégoût à la longue, repas sautés sur cent, ce qu'on en dit).
# Serrer davantage fait gagner beaucoup de place et peu de poids : un corps demande toujours autant de sucres, de graisses et de protéines,
# et l'on n'enlève que l'eau, l'air et l'emballage. Les repas sautés et l'humeur suivent les essais de barres de la NASA (docs/vivres-et-equite.md).
TYPES = {
    "ordinaire": ("rations ordinaires", None, 1.0, 1.0, 0.0, 0, "Un plat, du pain, un dessert. Personne n'en parle."),
    "seche": ("repas lyophilisés", "lyophilisation", 0.85, 0.7, 0.03, 3, "On ajoute l'eau du bord. Le goût ne revient pas tout à fait."),
    "barres": ("barres complètes", "barres_completes", 0.74, 0.5, 0.12, 14, "Une journée dans une poche. On s'en lasse vite."),
    "pate": ("pâte nutritive", "pate_nutritive", 0.65, 0.42, 0.22, 26, "Un tube gris par repas, le même chaque jour."),
}
LASSITUDE = 20                                 # jours de route pour s'en dégoûter tout à fait


def _lire(c):
    return c.vie.get("vivres") or {}


def _etat(c):
    return c.vie.setdefault("vivres", {})


def reel(c):
    from . import objets_bord as OB
    return OB.nombre(c, "rations") if "objets" in c.vie.get("quarts", {}) else 0    # rien n'est chargé avant la mise en service


def compte(c):
    """Ce que l'intendance croit avoir."""
    return max(0, reel(c) + _lire(c).get("ecart", 0))


def bouches(c, mission=None):
    return max(0, c.personnes(mission) - c.vaisseau.somme("nourrit"))


# --- Choisir ce que l'on mange ----------------------------------------------------------------
def type_(c):
    return _lire(c).get("type", "ordinaire")


def kilos(c, masse):
    """Poids d'une ration à bord, emballage compris."""
    return masse * TYPES[type_(c)][2] * (1 + c.vaisseau.effets.get("vivres.masse", 0) / 100)


def litres(c, volume):
    return volume * TYPES[type_(c)][3]


def effets(c):
    """Des vivres plus serrés tiennent plus nombreux dans la même soute."""
    n = round(100 * (1 / TYPES[type_(c)][3] - 1))
    return {"soute.rations": n} if n else {}


def _las(c):
    """De 0, le jour du départ, à 1. Ce que la serre donne de frais se partage, et console d'autant."""
    if not c.mission:
        return 0.0                 # au port, on mange en ville
    return min(1.0, c.mission.get("jours", 0) / LASSITUDE) * bouches(c) / max(1, c.personnes())


def lassitude(c):
    """Ce que la confiance perd à la longue, en part. Lu par vie.journee."""
    return TYPES[type_(c)][4] * _las(c)


def saute(c, nom, jour, creneau):
    """Vrai si cette personne laisse son repas dans l'emballage. Elle aura plus faim au suivant."""
    chance = TYPES[type_(c)][5] * _las(c)
    return bool(chance) and tirage(c.graine, "degout", nom, jour, creneau) % 100 < chance


def refus_type(c, quoi):
    """Pourquoi l'on ne peut pas embarquer cela ici, ou None."""
    techno = TYPES[quoi][1]
    if techno and not (c.bord.etats.get(techno) or c.bord.monde.disponible(techno, c.lieu)):
        return "Personne n'en vend à ce port."
    return "Cela se décide à quai." if c.mission else None


def choisir_type(c, quoi):
    """Le port reprend ce qui reste et charge l'autre sorte à la place."""
    if quoi not in TYPES:
        raise Interdit("Vivres attendus : " + ", ".join(TYPES) + ".")
    if quoi == type_(c):
        return f"C'est déjà ce que vous embarquez : {TYPES[quoi][0]}."
    if pourquoi := refus_type(c, quoi):
        raise Interdit(pourquoi)
    _etat(c)["type"] = quoi
    c._actualiser()
    if "objets" in c.vie.get("quarts", {}):
        from . import objets_bord as OB
        trop = reel(c) - voulu(c)
        if trop > 0:
            OB.consommer(c, "rations", trop)
    c.noter(f"L'intendance embarque des {TYPES[quoi][0]}.")
    return TYPES[quoi][6]


def commande(c, args):
    if args:
        return choisir_type(c, args[0].lower())
    v = vue(c)
    lignes = [f"Vous embarquez des {TYPES[v['type']][0]} : {str(v['tonnes']).replace('.', ',')} t à bord."]
    for k, t in v["types"].items():
        poids, place = f"{t['kilos']:g}".replace(".", ","), round(100 * TYPES[k][3])
        lignes.append(f"  {k} : {t['nom']}, {poids} kg par personne et par jour, {place} % de la place ordinaire. {t['dit']}" + (f" {t['refus']}" if t["refus"] and k != v["type"] else ""))
    return "\n".join(lignes)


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
        larcin = {"nom": nom, "jour": c.jour, "nombre": pris, "objet": objet, "raison": raison}
        e["larcins"] = [x for x in e.get("larcins", []) if c.jour - x["jour"] <= MEMOIRE] + [larcin]
        from . import temoignages as TEM
        TEM.fait(c, "vivres", nom, "larcin", larcin)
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
        # Le fournisseur conserve sa règle historique : pas de correction
        # du compte. Seule une différence réelle rend le silence matériel.
        if ecart:
            from . import temoignages as TEM
            larcins = [x for x in e.get("larcins", ())
                       if x["nom"] == qui and c.jour - x["jour"] <= MEMOIRE]
            TEM.fait(c, "vivres", qui, "inventaire_non_corrige",
                     {"acteur": qui, "occasion": "inventaire_echu",
                      "larcins_recents": larcins, "ecart": ecart,
                      "compte_maintenu": compte(c), "jour": c.jour})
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
    compte_avant = compte(c)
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
    from . import presence as PC
    PC.descendre(c)
    e.update(ecart=0, recompte=c.jour, inventaire=c.jour, compte_par=c.capitaine["nom"], compte_jour=c.jour)
    juste = "Le compte est bon" if not ecart else f"Il en manque {ecart}" if ecart > 0 else f"Il y en a {-ecart} de plus que prévu"
    texte = f"Vous comptez vous-même : {reel(c)} rations. {juste}."
    from . import temoignages as TEM
    TEM.verser_document(c, "vivres", "rations", "recomptage",
                        {"texte": texte, "source": c.capitaine["nom"],
                         "canal": "recomptage du stock", "compte_avant": compte_avant,
                         "quantite_comptee": reel(c), "ecart": ecart},
                        destinataire="personne:" + c.capitaine["nom"])
    if pour:
        texte += f" {_noms(pour)} {'apprécie' if len(pour) == 1 else 'apprécient'} de vous voir au travail."
    if contre:
        texte += f" {_noms(contre)} {'le prend' if len(contre) == 1 else 'le prennent'} mal."
    c.noter(texte)
    return texte


def manque_de_bras(c):
    """Vrai quand l'intendance n'y suffit plus : un capitaine en soute passe alors pour une paire de bras, pas pour un surveillant."""
    from . import service as SE
    return SE.manque(c, "intendance") or any(c.vie["retards"].get(k, 0) >= V.ALERTE for k in ("inventaire", "cuisine", "menage"))


def _noms(noms):
    return noms[0] if len(noms) == 1 else ", ".join(noms[:-1]) + " et " + noms[-1]


def derange(c, domaine):
    """Vrai quand la passerelle se passe de son capitaine, parti compter les caisses ou travailler ailleurs : voir presence.py."""
    from . import presence as PC
    return PC.gene(c, domaine)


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
            "type": type_(c), "types": {k: {"nom": x[0], "kilos": round(0.9 * x[2], 2), "dit": x[6], "refus": refus_type(c, k)} for k, x in TYPES.items()}, "tonnes": round(kilos(c, 0.9) * n / 1000, 2),
            "possible": e.get("recompte") != c.jour, "marge": marge(c), "chargement": None if c.mission else chargement(c)}
