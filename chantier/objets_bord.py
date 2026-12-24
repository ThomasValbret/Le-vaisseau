"""Les choses que l'on range, porte, use, perd et voit brûler.

Une pile est un tas d'objets pareils sur une case : {id, objet, case, nombre, etat}. Son poids, son volume, ce
qu'elle craint viennent de objets/physique.py. L'état tient dans q["objets"] = {suite, piles, feux} ; un feu est
[x, y, force], la force allant de 0 à 1000.
"""

from .contenu import TUILES
from .histoire import tirage
from .vaisseau import VOISINS, Interdit

try:
    from objets.physique import physique
except ImportError:  # le module arrive avec une autre branche
    def physique(id_):
        return None

LITRES = 1500            # ce qu'une case range
CHARGE = 30              # kg que l'on porte d'un coup, ou un seul objet s'il pèse plus
SEUIL = 300
# Repli : nom, masse, litres, inflammable, usure (jours d'usage), garde (jours au mauvais endroit), mains.
_BASE = {
    "rations": ("Rations", 0.9, 2, 30, 0, 120, 1), "medicaments": ("Médicaments", 0.2, 1, 20, 0, 40, 1), "composants": ("Pièces de rechange", 2, 3, 10, 0, 400, 1),
    "outils": ("Caisse à outils", 12, 30, 5, 120, 900, 1), "extincteur": ("Extincteur", 9, 15, 0, 1, 0, 1), "combinaison": ("Combinaison", 40, 180, 20, 60, 500, 2),
    "livres": ("Livres", 0.5, 1, 90, 900, 200, 1), "tissus": ("Linge et couvertures", 1.5, 8, 80, 300, 300, 1), "dechets": ("Déchets", 1, 4, 50, 0, 0, 1),
}
NOMS = {k: v[0] for k, v in _BASE.items()}
# Où chaque chose a sa place, du meilleur endroit au pire ; la soute accepte tout.
PLACES = {"rations": ("soute", "cuisine"), "medicaments": ("medical",), "composants": ("atelier",), "outils": ("atelier",), "extincteur": ("recycleur", "pilotage", "cuisine"),
          "combinaison": ("armurerie",), "livres": ("couchette", "dortoir"), "tissus": ("couchette", "dortoir"), "dechets": ()}
PRIX = {"medicaments": 4, "composants": 6, "outils": 20, "extincteur": 10, "combinaison": 60, "livres": 1, "tissus": 1}


def fiche(id_):
    """{nom, masse, litres, inflammable, usure, garde, craint, mains, danger} pour une unité."""
    p = physique(id_)
    b = _BASE.get(id_)
    if p is None and b is None:
        raise Interdit("Objet inconnu.")
    r = {"nom": b[0] if b else id_, "danger": "", "craint": ("vide",), **(dict(zip(("masse", "litres", "inflammable", "usure", "garde", "mains"), b[1:])) if b else {})}
    return {**r, **{k: v for k, v in (p or {}).items() if v is not None}}


def etat(c):
    return c.vie["quarts"].setdefault("objets", {"suite": 1, "piles": [], "feux": []})


def dotation(c):
    """Ce qu'un port remet à bord, pour cet équipage et ces soutes."""
    n = len(c.equipage) + 1
    return {"rations": c.vaisseau.somme("rations"), "medicaments": 2 * n, "composants": 10 + 2 * n, "outils": 1 + n // 6, "extincteur": 2 + n // 10, "combinaison": 2 + n // 12, "livres": 2 * n, "tissus": 2 * n}


def nombre(c, objet):
    return sum(p["nombre"] for p in etat(c)["piles"] if p["objet"] == objet)


def poids(c):
    """Tonnes de choses à bord."""
    return round(sum(p["nombre"] * fiche(p["objet"])["masse"] for p in etat(c)["piles"]) / 1000, 2)


# --- Ranger -----------------------------------------------------------------------------------
def peut_ranger(vaisseau, objet, case):
    """None si cet objet a sa place sur cette case, sinon pourquoi. Règle provisoire, en attendant chantier/rangements."""
    t = (vaisseau.cases.get(tuple(case)) or {}).get("equipement")
    if not t:
        return "Il n'y a rien ici pour ranger."
    if t["etat"] < SEUIL:
        return "Ce rangement est hors d'usage."
    if t["type"] != "soute" and t["type"] not in PLACES.get(objet, ()):
        return f"{TUILES[t['type']]['nom']} : ce n'est pas la place de ça."
    return None


def libre(c, case, objet):
    """Unités de cet objet qui tiennent encore sur cette case."""
    pris = sum(p["nombre"] * fiche(p["objet"])["litres"] for p in etat(c)["piles"] if tuple(p["case"]) == tuple(case))
    return max(0, int((LITRES - pris) // fiche(objet)["litres"]))


def places(c, plan, objet):
    """Rangements où il reste de la place, les meilleurs d'abord."""
    return [k for type_ in dict.fromkeys((*PLACES.get(objet, ()), "soute")) for k, _ in plan.tuiles.get(type_, ()) if not peut_ranger(c.vaisseau, objet, k) and libre(c, k, objet)]


def range_(c, pile):
    return peut_ranger(c.vaisseau, pile["objet"], pile["case"]) is None


def trouver(c, id_):
    p = next((p for p in etat(c)["piles"] if p["id"] == id_), None)
    if not p:
        raise Interdit("Cet objet n'est plus là.")
    return p


def poser(c, objet, n, case, etat_=1000):
    """Pose n unités sur une case ; elles rejoignent la pile semblable qui s'y trouve."""
    o = etat(c)
    if n <= 0:
        return
    p = next((p for p in o["piles"] if p["objet"] == objet and tuple(p["case"]) == tuple(case)), None)
    if p:
        p["etat"] = (p["etat"] * p["nombre"] + etat_ * n) // (p["nombre"] + n)
        p["nombre"] += n
    else:
        o["piles"].append({"id": o["suite"], "objet": objet, "case": list(case), "nombre": n, "etat": etat_})
        o["suite"] += 1


def retirer(c, pile, n):
    n = min(n, pile["nombre"])
    pile["nombre"] -= n
    if pile["nombre"] <= 0:
        etat(c)["piles"].remove(pile)
    return n


def consommer(c, objet, n):
    """Prend n unités où elles se trouvent. Renvoie ce que l'on a vraiment eu."""
    eu = 0
    for p in sorted((p for p in etat(c)["piles"] if p["objet"] == objet), key=lambda p: (p["etat"], p["id"])):
        if eu >= n:
            break
        eu += retirer(c, p, n - eu)
    return eu


def une_charge(objet):
    return max(1, int(CHARGE // fiche(objet)["masse"]))


def ravitailler(c, plan, payer=True):
    """Le port complète ce qui manque et reprend les déchets. L'ONU paie pour les siens. Renvoie le prix."""
    o, cout = etat(c), 0
    o["piles"] = [p for p in o["piles"] if p["objet"] != "dechets"]
    for objet, voulu in dotation(c).items():
        manque = voulu - nombre(c, objet)
        if payer and not c.onu and PRIX.get(objet):
            manque = min(manque, max(0, c.credits - cout) // PRIX[objet])
            cout += max(0, manque) * PRIX[objet]
        cases = places(c, plan, objet)
        par = {"rations": TUILES["soute"]["rations"], "extincteur": 1}.get(objet, voulu)
        while manque > 0 and cases:
            for k in list(cases):
                n = min(manque, par, libre(c, k, objet))
                if n <= 0:
                    cases.remove(k)
                    continue
                poser(c, objet, n, k)
                manque -= n
                if manque <= 0:
                    break
    c.credits -= cout
    return cout


# --- S'user, se gâter ----------------------------------------------------------------------------
def user(c, porte, jours):
    """Use ce que quelqu'un tient. Vrai si l'objet vient de rendre l'âme."""
    u = fiche(porte["objet"])["usure"]
    if u:
        porte["use"] = porte.get("use", 0) + 1000 * jours / u
        n = int(porte["use"])
        porte["use"] -= n
        porte["etat"] = max(0, porte["etat"] - n)
    return porte["etat"] <= 0


def nuit(c, plan):
    """Une journée de plus : on mange, on jette, et ce qui traîne se gâte. Renvoie [(texte, pause)]."""
    r, bouches = [], len(c.equipage) + 1
    if c.mission:
        bouches -= min(bouches, c.vaisseau.somme("nourrit"))
        eu = consommer(c, "rations", bouches)
        if eu < bouches:
            c.vie["fatigue"] = min(100, c.vie["fatigue"] + 6)
            r.append((f"Il n'y a plus à manger pour tout le monde : {eu} rations pour {bouches} personnes.", True))
        if eu and (cases := places(c, plan, "dechets") or plan.libres):
            poser(c, "dechets", max(1, eu // 4), cases[-1])
    for p in list(etat(c)["piles"]):
        f = fiche(p["objet"])
        dehors = tuple(p["case"]) not in plan.air
        if f["garde"] and (dehors and "vide" in f["craint"] or not range_(c, p)):
            p["etat"] -= 1000 // f["garde"] * (5 if dehors else 1) or 1
            if p["etat"] <= 0:
                r.append((f"{f['nom']} : {p['nombre']} de perdus, à traîner au mauvais endroit.", False))
                etat(c)["piles"].remove(p)
                poser(c, "dechets", max(1, round(p["nombre"] * f["masse"])), p["case"])
    # Une machine abîmée peut prendre feu.
    for k, t in plan.tuiles_electriques():
        if k in plan.air and SEUIL // 3 < t["etat"] < 500 and tirage(c.graine, "feu", *k, c.jour) % 1000 < (500 - t["etat"]) // 12:
            r.append((allumer(c, k), True))
    return r


# --- Le feu --------------------------------------------------------------------------------------------
def allumer(c, case, force=150):
    feux = etat(c)["feux"]
    if not any(f[:2] == list(case) for f in feux):
        feux.append([*case, force])
    t = c.vaisseau.dessus(tuple(case))
    return "Au feu : " + (TUILES[t["type"]]["nom"].lower() if t else "à bord") + "."


def combustible(c, case):
    """Ce qu'il y a à brûler ici, de 0 à 100 et plus."""
    t = (c.vaisseau.cases.get(tuple(case)) or {}).get("equipement")
    return (25 if t and t["etat"] > 0 else 0) + min(150, sum(fiche(p["objet"])["inflammable"] * min(1, p["nombre"] * fiche(p["objet"])["masse"] / 20) for p in etat(c)["piles"] if tuple(p["case"]) == tuple(case)))


def bruler(c, plan):
    """Une minute de feu : il grandit, abîme, gagne les cases voisines. Renvoie [(texte, case)]."""
    o, r, minute = etat(c), [], c.vie["quarts"]["minute"]
    for f in list(o["feux"]):
        case = f[0], f[1]
        reste = combustible(c, case)
        f[2] += -200 if case not in plan.air else round(reste / 4) - 4
        if f[2] <= 0:
            o["feux"].remove(f)
            continue
        f[2] = min(1000, f[2])
        for tuile in (c.vaisseau.cases.get(case) or {}).values():
            if tuile and tirage(c.graine, "brule", *case, c.jour, minute) % 1000 < f[2]:
                tuile["etat"] = max(0, tuile["etat"] - 4)
        for p in [p for p in o["piles"] if tuple(p["case"]) == case]:
            x = fiche(p["objet"])
            if x["danger"] == "explosif" and f[2] > 500:
                r.append((f"{x['nom']} : ça explose !", case))
                o["piles"].remove(p)
                f[2] = 1000
                for tuile in (c.vaisseau.cases.get(case) or {}).values():
                    if tuile:
                        tuile["etat"] = max(0, tuile["etat"] - 400)
                continue
            p["etat"] -= x["inflammable"] * f[2] // 8000
            if p["etat"] <= 0:
                o["piles"].remove(p)
                r.append((f"{x['nom']} : {p['nombre']} partis en fumée.", case))
        n = tirage(c.graine, "gagne", *case, c.jour, minute)
        dx, dy = VOISINS[n // 1000 % 4]
        b = case[0] + dx, case[1] + dy
        if n % 1000 < f[2] // 12 and b in plan.sol and combustible(c, b) and not any((x, y) == b for x, y, _ in o["feux"]):
            o["feux"].append([*b, 60])
            r.append(("Le feu gagne.", b))
    return r


def purger(c, plan, case):
    """Ouvrir une pièce sur le vide : plus d'air, plus de feu. Ce qui craint le vide en souffre."""
    n = plan.piece.get(tuple(case))
    if n is None:
        raise Interdit("Cette pièce ne se vide pas.")
    cases = {k for k, i in plan.piece.items() if i == n}
    dedans = [x for x, g in c.vie["quarts"]["gens"].items() if tuple(g["case"]) in cases]
    if dedans:
        raise Interdit(f"Il y a encore quelqu'un dedans : {', '.join(dedans)}.")
    o = etat(c)
    o["feux"] = [f for f in o["feux"] if (f[0], f[1]) not in cases]
    for p in list(o["piles"]):
        if tuple(p["case"]) in cases and fiche(p["objet"])["garde"] and "vide" in fiche(p["objet"])["craint"]:
            p["etat"] -= 250
            if p["etat"] <= 0:
                o["piles"].remove(p)


def vue(c, plan):
    """Ce que la page montre."""
    o = etat(c)
    piles = []
    for p in o["piles"]:
        f = fiche(p["objet"])
        piles.append({"id": p["id"], "objet": p["objet"], "nom": f["nom"], "case": p["case"], "nombre": p["nombre"], "kg": round(p["nombre"] * f["masse"], 1), "litres": round(p["nombre"] * f["litres"]), "etat": p["etat"],
                      "inflammable": f["inflammable"], "danger": f["danger"], "range": range_(c, p)})
    return {"piles": piles, "feux": o["feux"], "tonnes": poids(c), "jours": nombre(c, "rations") // max(1, len(c.equipage) + 1 - c.vaisseau.somme("nourrit")), "litres": LITRES}
