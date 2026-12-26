"""Ce qu'il faut autour d'un moteur : de l'énergie, des gens, de la place derrière la tuyère, et une coque qui le tient au bon endroit.

La fiche de chaque machine complète C.TUILES :
  source      d'où vient sa puissance. « propre » : elle est son propre réacteur, ou brûle son carburant ; « reseau » : le réacteur du bord,
              qui lui laisse ce que le reste ne prend pas ; « chambre » : une tuile dédiée à l'intérieur ; « externe » : un émetteur ou le Soleil.
  chambre     la tuile exigée à bord.
  servants    personnes des machines pour la première ; chaque suivante en demande 15 % de plus. Un automate en vaut une.
  angle       débattement de la poussée, en degrés : il tourne le vaisseau et rattrape un moteur mal placé.
  resistance  part d'un choc que la machine encaisse sans dommage, en %.
  usure       état perdu, en pour mille, par cent heures de poussée.
  rayonnement cases autour desquelles on ne dort pas sans risque.
Puissance du jet, en MW : poussée (kN) x éjection (km/s) / 2. Une unité d'énergie du bord vaut 5 MW.
"""
from functools import lru_cache
from math import cos, hypot, inf, pi, radians, sin, sqrt

from . import contenu as C
from . import personnes as PE
from .histoire import tirage
from .vaisseau import COTE, HAUTEUR, SEUIL_MARCHE, VOISINS, contact, decaler, dire, etage

MW = 5
MONTAGE = 0.15       # part d'une équipe pour chaque moteur de plus
JEU = 0.05           # écart au centre que les volants et les petites tuyères tiennent seuls, en cases
PENCHE = 0.85        # part de la poussée gardée quand les tuyères se penchent à fond pour passer par le centre de masse
SEUL = 0.4           # part gardée au pire : les petites tuyères tiennent le cap d'un moteur seul et mal placé
SOURCES = {"propre": "son propre réacteur", "reseau": "le réacteur du bord", "chambre": "une chambre dédiée", "externe": "une force venue du dehors"}
POSITIONS = ("poupe", "proue", "flanc")


def _m(source, servants, angle, resistance, usure, rayonnement=0, chambre=None):
    return {"source": source, "servants": servants, "angle": angle, "resistance": resistance, "usure": usure, "rayonnement": rayonnement, **({"chambre": chambre} if chambre else {})}


FICHES = {
    "moteur": _m("propre", 1, 8, 20, 0.3, 1), "moteur_plasma": _m("propre", 1.5, 6, 10, 0.5, 1),
    "moteur_chimique": _m("propre", 0, 10, 30, 400), "propulseur_solide": _m("propre", 0, 3, 40, 0),
    "moteur_nucleaire": _m("propre", 2, 5, 20, 60, 3),
    "moteur_hall": _m("reseau", 0.3, 0, 0, 2), "moteur_ionique": _m("reseau", 0.3, 2, 0, 1), "moteur_magnetoplasma": _m("reseau", 1.5, 6, 10, 2),
    "moteur_fragments": _m("propre", 2, 2, 10, 3, 4), "voile_solaire": _m("externe", 0.5, 0, 0, 0), "voile_laser": _m("externe", 0.5, 0, 0, 0),
    "moteur_pulse": _m("chambre", 3, 4, 20, 6, 2, "condensateurs"), "moteur_antimatiere": _m("chambre", 4, 4, 10, 4, 4, "coeur_antimatiere"),
    "moteur_sel": _m("propre", 2, 3, 20, 20, 5), "plateau_impulsion": _m("propre", 3, 0, 60, 15, 3), "voile_fragments": _m("propre", 1, 0, 0, 1, 2),
    "miroir_photons": _m("externe", 1, 1, 0, 1), "magnetovoile": _m("externe", 1, 0, 0, 0), "anneau_projectiles": _m("externe", 2, 0, 20, 3),
    "ramasseur": _m("propre", 2, 2, 10, 4, 1), "miroir_annihilation": _m("chambre", 5, 1, 0, 4, 5, "coeur_antimatiere"),
    "tuyeres_froides": _m("propre", 0, 90, 30, 0), "tuyeres_liquides": _m("propre", 0.3, 90, 30, 0), "tuyeres_electriques": _m("reseau", 0, 90, 10, 0),
    "reacteur": _m("propre", 0, 0, 20, 0, 1), "reacteur_fission": _m("propre", 0, 0, 20, 0, 2), "centrale": _m("propre", 1, 0, 20, 0, 2), "condensateurs": _m("reseau", 0, 0, 0, 0), "coeur_antimatiere": _m("propre", 2, 0, 0, 0, 3),
}
# Ce que fait un réservoir percé. Poudre et ergols liquides se commandent du poste de pilotage, sans personne à côté : on les garde loin des cabines.
EXPLOSE = {"reservoir_liquide": 500, "reservoir_hydrogene": 350, "propulseur_solide": 400}
CREVE = 600          # état sous lequel il explose, si un choc vient de le toucher
for _t, _f in FICHES.items():
    C.TUILES[_t].update(_f)


def lire(v, type_, champ):
    """Une valeur de la fiche, technologies du bord comprises."""
    return max(0.0, C.TUILES[type_].get(champ, 0) * v.facteur(type_, champ))


def angle(v, type_):
    """Débattement de cette tuyère sur ce vaisseau, en degrés. Certaines coques les montent fixes."""
    return min(90.0, lire(v, type_, "angle") * (1 if "lateral" in C.TUILES[type_] else v.debattement))


def avancee(v, nom):
    """Une avancée théorique de propulsion dont le bord dispose, même à moitié comprise."""
    return v.effets.get(f"agencement.{nom}", 0) > 0


# --- La place ------------------------------------------------------------------------------
def _coque(v, c):
    d = v.cases.get(c)
    return bool(d and d["structure"])


def position(v, c):
    """« poupe » : il pousse vers l'avant. « proue » : il freine sans que l'on se retourne. « flanc » : sa tuyère est rabattue vers l'arrière."""
    if v.axe[2]:  # une tour : la poupe est en bas
        haut, bas = _coque(v, decaler(c, 0, 0, 1)), _coque(v, decaler(c, 0, 0, -1))
        return "poupe" if haut else "proue" if bas else "flanc"
    if _coque(v, decaler(c, 1, 0)) and not _coque(v, decaler(c, -1, 0)):
        return "proue"
    if _coque(v, decaler(c, 0, -1)) or _coque(v, decaler(c, 0, 1)):
        return "poupe" if _coque(v, decaler(c, -1, 0)) else "flanc"
    return "poupe"


def _bouche(v, c, ou):
    """Une tuile juste derrière la tuyère."""
    n = 1 if ou == "poupe" else -1
    d = v.cases.get(decaler(c, 0, 0, -n) if v.axe[2] else decaler(c, n, 0)) if ou != "flanc" else None
    return bool(d and (d["structure"] or d["equipement"]))


def montes(v, types):
    """[(case, tuile, position)] des machines de ces types en état de marche, tuyère dégagée."""
    r = []
    for c, t in v.tuiles():
        if t["type"] in types and t["etat"] >= SEUIL_MARCHE:
            ou = position(v, c)
            if not _bouche(v, c, ou):
                r.append((c, t, ou))
    return r


def _travers(v):
    """Les axes en travers de la poussée : [(axe, milieu, demi-largeur)], en cases."""
    r = []
    for i in (0, 1) if v.axe[2] else (1, 2):
        ns = [c[i] if i < 2 else etage(c) for c, d in v.cases.items() if d["structure"]] or [0]
        r.append((i, (min(ns) + max(ns)) / 2, max(1, (max(ns) - min(ns) + 1) / 2)))
    return r


def _longueur(v):
    """En mètres, le long de la poussée."""
    if v.axe[2]:
        return HAUTEUR * v.niveaux()
    xs = [c[0] for c, d in v.cases.items() if d["structure"]] or [0]
    return COTE * (max(xs) - min(xs) + 1)


def _centres(v):
    """Le centre de masse des tuiles, en cases, sur les axes en travers de la poussée."""
    r = {}
    for i, milieu, demi in _travers(v):
        pesees = [(x, v.masse_tuile(t)) for c, t in v.tuiles() if abs((x := c[i] if i < 2 else etage(c)) - milieu) <= demi + 2]   # ce qui flotte loin de la coque ne compte pas
        total = sum(m for _, m in pesees)
        r[i] = sum(x * m for x, m in pesees) / total if total else milieu
    return r


def _bras(v, actifs):
    """Distance entre les tuyères et le centre de masse, le long de la poussée, en cases."""
    k = 2 if v.axe[2] else 0
    lieu = lambda c: etage(c) * HAUTEUR / COTE if k else c[0]
    pesees = [(lieu(c), v.masse_tuile(t)) for c, t in v.tuiles()]
    total = sum(m for _, m in pesees)
    return min(abs(lieu(c) - sum(x * m for x, m in pesees) / total) for c, _ in actifs) if total else 0.0


@lru_cache(maxsize=512)
def part_centree(ecarts, rattrape=0.0):
    """Part de la poussée que des moteurs peuvent donner ensemble sans faire tourner le vaisseau.
    ecarts : ((x, y, poussée), ...), place de chaque moteur autour du centre de masse ; rattrape : ce que le débattement rattrape, dans la même unité.

    Chaque moteur donne entre rien et tout, et les couples doivent s'annuler. Le meilleur total est aussi le plus petit, sur (a, b), de la somme
    des poussées × max(0, 1 − a x − b y + rattrape × |(a, b)|) : une seule cuvette, où l'on descend pas à pas."""
    total = sum(n for _, _, n in ecarts)
    if not total:
        return 1.0

    def borne(a, b):
        fixe = 1 + rattrape * hypot(a, b)
        return sum(n * max(0.0, fixe - a * x - b * y) for x, y, n in ecarts)
    a = b = 0.0
    mieux, pas, tour = total, 1 / max(1e-6, max(hypot(x, y) for x, y, _ in ecarts)), 0
    for _ in range(120):
        essais = [(borne(a + pas * cos(t), b + pas * sin(t)), t) for t in (tour + k * pi / 4 for k in range(8))]
        valeur, t = min(essais)
        if valeur < mieux - 1e-9 * total:
            mieux, a, b = valeur, a + pas * cos(t), b + pas * sin(t)
        else:
            pas, tour = pas / 2, tour + 0.6
            if pas < 1e-4 * 1 / max(1e-6, max(hypot(x, y) for x, y, _ in ecarts)):
                break
    return min(1.0, mieux / total)


def part_tenue(ecarts, debattement, jeu=JEU):
    """Comme part_centree, au mieux de deux façons de voler : pencher les tuyères à moitié et brider les plus écartées, ou les pencher à fond et pousser un peu de travers."""
    return max(SEUL, part_centree(ecarts, jeu + debattement / 2), PENCHE * part_centree(ecarts, jeu + debattement))


def equilibre(v, actifs):
    """Part de la poussée gardée quand les moteurs ne sont pas centrés. actifs : [(case, kN)].
    Le vaisseau ne file droit que si les couples s'annulent autour du centre de masse : les moteurs les plus écartés du côté lourd se brident, comme le pilote le fait en vol. Leur débattement en rattrape une partie."""
    total = sum(n for _, n in actifs)
    if not total or avancee(v, "orientable"):  # le jet se courbe : il passe toujours par le centre
        return 1.0
    types = {v.cases[c]["equipement"]["type"] for c, _ in actifs if v.cases.get(c) and v.cases[c]["equipement"]}
    if types and not any(C.TUILES[t].get("ejection") for t in types):  # une voile tire par ses câbles, dans l'axe du centre de masse
        return 1.0
    centres, travers = _centres(v), _travers(v)
    jeu = min(angle(v, v.cases[c]["equipement"]["type"]) if v.cases.get(c) and v.cases[c]["equipement"] else 0.0 for c, _ in actifs)
    place = lambda c, i: c[i] if i < 2 else etage(c)
    if any(abs(place(c, i) - milieu) > demi + 2 for i, milieu, demi in travers for c, _ in actifs):
        return 1.0  # posé loin de la coque : un plan d'essai
    i, j = (t[0] for t in travers)
    return part_tenue(tuple((place(c, i) - centres[i], place(c, j) - centres[j], n) for c, n in actifs), _bras(v, actifs) * sin(radians(jeu)))


# --- L'énergie -----------------------------------------------------------------------------
def energie(v, types, combat=False):
    """(demandée, disponible) pour ces moteurs, en unités du bord. Les autres moteurs sont éteints. En combat, les armes se servent avant."""
    demande = libre = dediee = 0.0
    for _, t in v.tuiles():
        if t["etat"] < SEUIL_MARCHE:
            continue
        f, n = C.TUILES[t["type"]], C.TUILES[t["type"]].get("energie", 0)
        dediee += lire(v, t["type"], "energie_moteurs") * v.facteur(t["type"], "energie")
        if n > 0:
            libre += n * v.facteur(t["type"], "energie")
        elif t["type"] in types:
            demande -= n * (1 + v.effets.get(f"{t['type']}.energie", 0) / 100)
        elif not f.keys() & {"poussee", "jet"} and (combat or t["type"] not in ("arme", "lance_missiles", "antimissile")):
            libre += n * (1 + v.effets.get(f"{t['type']}.energie", 0) / 100)
    return demande, dediee + max(0.0, libre)


def alimentation(v, types, combat=False):
    """Part de la puissance que ces moteurs reçoivent, de 0 à 1."""
    if any(C.TUILES[t].get("chambre") and not v.nombre(C.TUILES[t]["chambre"]) for t in types):
        return 0.0
    demande, disponible = energie(v, types, combat)
    return min(1.0, disponible / demande) if demande else 1.0


# --- Les gens ------------------------------------------------------------------------------
def equipe(c, types):
    """(demandés, tenus) : le poste des moteurs. Une personne très habile en vaut une et demie, une débutante une demie."""
    n = [lire(c.vaisseau, t["type"], "servants") for _, t in c.vaisseau.tuiles() if t["type"] in types and t["etat"] >= SEUIL_MARCHE]
    demande = max(n, default=0) + MONTAGE * (sum(n) - max(n, default=0))
    tenus = sum(0.5 + p["competence"] / 1000 for p in c.equipage.values() if p["specialite"] == "machines" and p.get("repos", 0) <= c.jour) + c.vaisseau.nombre("automate")
    return demande, tenus


def tenue(c, types):
    demande, tenus = equipe(c, types)
    return min(1.0, tenus / demande) if demande else 1.0


# --- Tourner ---------------------------------------------------------------------------------
def retournement(v, masse, kn=None):
    """Minutes pour présenter la poupe à l'avant : les tuyères et le débattement des moteurs font tourner la coque. inf si rien ne la fait tourner."""
    force = sum(C.TUILES[t["type"]]["lateral"] * v.facteur(t["type"], "lateral") for _, t in v.tuiles() if "lateral" in C.TUILES[t["type"]] and t["etat"] >= SEUIL_MARCHE)
    for _, t, _ in montes(v, [k for k, f in C.TUILES.items() if f.keys() & {"poussee", "jet"}]):
        f = C.TUILES[t["type"]]
        force += min(500, f.get("poussee") or f.get("jet", 0)) * sin(radians(90 if avancee(v, "orientable") else angle(v, t["type"])))
    return 2 * sqrt(pi * masse * _longueur(v) / 6 / force) / 60 if force else inf


def orientation(v):
    """Pour l'affichage : {"tuyeres": [{case, angle_max, sens}], "retrofusees": [{case, dir}]}. sens et dir : par où sort le jet."""
    r = {"tuyeres": [], "retrofusees": []}
    for c, t in v.tuiles():
        f = C.TUILES[t["type"]]
        if "lateral" in f:
            cote = next((d for d, k in zip((*((-x, -y, 0) for x, y in VOISINS), (0, 0, -1), (0, 0, 1)), contact(c)) if _coque(v, k)), (0, 0, 0))
            r["retrofusees"].append({"case": list(c), "dir": list(cote)})
        elif f.keys() & {"poussee", "jet"}:
            n = 1 if position(v, c) == "proue" else -1
            r["tuyeres"].append({"case": list(c), "angle_max": round(90.0 if avancee(v, "orientable") else angle(v, t["type"]), 1), "sens": [n * x for x in v.axe]})
    return r


# --- Avertir ---------------------------------------------------------------------------------
def _pres(a, b):
    """Distance en cases, étages compris."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(etage(a) - etage(b)))


def irradies(v):
    """Couchages trop près d'une source, sans blindage. Un bouclier magnétique en arrête la moitié."""
    sources = [(c, lire(v, t["type"], "rayonnement") / (2 if v.nombre("bouclier") else 1)) for c, t in v.tuiles() if C.TUILES[t["type"]].get("rayonnement") and t["etat"] >= SEUIL_MARCHE]
    return sum(C.TUILES[t["type"]]["couchages"] for c, t in v.tuiles() if C.TUILES[t["type"]].get("couchages") and any(_pres(c, a) <= r for a, r in sources))


def avis(c):
    """Ce qu'un bon mécanicien ferait remarquer sur l'agencement."""
    v, r = c.vaisseau, []
    types = {k for k, f in C.TUILES.items() if f.keys() & {"poussee", "jet"}}
    for p, t in v.tuiles():
        if t["type"] in types and t["etat"] >= SEUIL_MARCHE and _bouche(v, p, position(v, p)):
            r.append(f"{C.TUILES[t['type']]['nom']} en {dire(p)} : quelque chose bouche la tuyère. Il ne pousse pas.")
    for k in sorted({t["type"] for _, t in v.tuiles()} & types):
        f = C.TUILES[k]
        if f.get("chambre") and not v.nombre(f["chambre"]):
            r.append(f"{f['nom']} : il faut {C.TUILES[f['chambre']]['nom'].lower()} à bord.")
        elif alimentation(v, [k]) < 0.98:
            r.append(f"{f['nom']} : l'énergie ne suffit qu'à {100 * alimentation(v, [k]):.0f} % de la poussée.")
        elif alimentation(v, [k], True) < 0.98:
            r.append(f"{f['nom']} : armes en marche, il ne reste que {100 * alimentation(v, [k], True):.0f} % de la poussée.")
        if tenue(c, [k]) < 0.98:
            r.append(f"{f['nom']} : le poste n'est tenu qu'à {100 * tenue(c, [k]):.0f} %.")
        actifs = [(p, f.get("poussee") or f["jet"]) for p, _, ou in montes(v, [k]) if ou != "proue"]
        if equilibre(v, actifs) < 0.98:
            r.append(f"{f['nom']} : la poussée n'est pas centrée. {100 * (1 - equilibre(v, actifs)):.0f} % se perdent à garder le cap.")
    if retournement(v, 1) == inf and types & {t["type"] for _, t in v.tuiles()}:
        r.append("Tuyères fixes et aucune rétrofusée : le vaisseau ne peut pas se retourner pour freiner.")
    lits = [p for p, t in v.tuiles() if C.TUILES[t["type"]].get("couchages") or C.TUILES[t["type"]].get("passagers")]
    for p, t in v.tuiles():
        if t["type"] in EXPLOSE and any(_pres(p, a) <= 2 for a in lits):
            r.append(f"{C.TUILES[t['type']]['nom']} en {dire(p)} : trop près des cabines. S'il est touché, il explose.")
    n = irradies(v)
    if n:
        r.append(f"{n} couchages trop près d'une source de rayonnement.")
    return r


def exploser(v, touchees):
    """Les réservoirs qu'un choc vient de crever emportent leurs voisines. touchees : cases frappées. Rend le nombre d'explosions."""
    n, file, faits = 0, list(touchees), set()
    while file:
        c = file.pop()
        t = (v.cases.get(c) or {}).get("equipement")
        if not t or c in faits or t["type"] not in EXPLOSE or t["etat"] >= CREVE:
            continue
        faits.add(c)
        n, t["etat"] = n + 1, 0
        for voisine in contact(c):
            v.frapper(voisine, EXPLOSE[t["type"]])
            file.append(voisine)
    return n


# --- En route --------------------------------------------------------------------------------
def user(c, types, jours, part=1.0):
    """L'état que perdent ces moteurs en poussant tant de jours."""
    for i, (_, t, _) in enumerate(montes(c.vaisseau, types)):
        perte = lire(c.vaisseau, t["type"], "usure") * jours * 24 / 100 * part * (1.1 - 0.2 * PE.aptitude(c, "propulsion_spatiale"))
        reste = perte - int(perte)
        t["etat"] = max(0, t["etat"] - int(perte) - (tirage(c.graine, "usure", c.jour, i) % 1000 < reste * 1000))
