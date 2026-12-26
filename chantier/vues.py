"""Les vues thermique et électrique du plan. Elles n'existent qu'au chantier : en route, c'est l'équipage qui dit ce qu'il ressent."""
from . import climat as CLI
from . import contenu as C
from . import pieces as PI
from .vaisseau import SEUIL_MARCHE, Interdit
from .vaisseau import case as en_case

NOMS = ("thermique", "electrique")
TEINTES = ((0, "*"), (10, "-"), (17, "."), (27, "="), (33, "+"), (45, "#"))   # en dessous de


def vue(c, quoi, v=None):
    """{"cases": [...], "lignes": [...]}. `v` : le vaisseau tel qu'il sera, si des travaux attendent."""
    if c.mission:
        raise Interdit("Les vues du chantier se lisent à quai. En route, l'équipage vous dira où il fait froid ou trop chaud.")
    return _thermique(c, v) if quoi == "thermique" else _electrique(c, v)


def _thermique(c, v):
    cases = CLI.vue(c, v)
    b = (v or c.vaisseau).bilan(c.charge(), c.personnes())
    pires = sorted(cases, key=lambda x: x["seul"])
    lignes = [f"À pleine charge, le bord dégage {b['chaleur']} et ses radiateurs peuvent en jeter {b['evacuation']}."]
    if cases:
        bas, haut = round(min(x["t"] for x in cases)), round(max(x["t"] for x in cases))
        lignes.append(f"Il fait de {bas} à {haut} °C." if bas != haut else f"Il fait {bas} °C partout.")
        lignes.append(f"Un jour après l'arrêt du circuit de chaleur : de {pires[0]['seul']:.0f} °C {_ou(c, v, pires[0])} à {pires[-1]['seul']:.0f} °C {_ou(c, v, pires[-1])}.")
    return {"cases": cases, "lignes": lignes}


def _ou(c, v, x):
    return CLI.nom_lieu(c, x["case"]) if v is None else "en " + ",".join(map(str, x["case"]))


def _electrique(c, v):
    plan, sim, cases = v or c.vaisseau, None if v is not None else getattr(c, "bord3d", None), []
    services = {}
    if sim is not None:
        for m in sim.machines.values():
            services[c.cases_chantier.get(tuple(m.case)), m.objet.type] = (m.service, m.motif)
    produit = moteurs = consomme = reglable = garde = 0.0
    for case, t in plan.tuiles():
        fiche, f = C.TUILES[t["type"]], PI.exemplaire(t)
        n = f.electricite * (plan.facteur(t["type"], "energie") if f.electricite > 0 else 1 + plan.effets.get(f"{t['type']}.energie", 0) / 100)
        if not n and not f.accumule:
            continue
        marche = t["etat"] >= SEUIL_MARCHE
        service, motif = services.get((case, t["type"]), (t["etat"] / 1000 if marche else 0.0, "en service" if marche else "endommagé"))
        moteur = n < 0 and fiche.get("source") == "reseau"
        if marche:
            garde += f.accumule
            if n > 0:
                produit, moteurs = (produit, moteurs + n) if fiche.get("energie_moteurs") else (produit + n, moteurs)
            elif moteur:
                reglable -= n
            else:
                consomme -= n
        cases.append({"case": list(case), "n": round(n, 1), "garde": f.accumule, "marche": bool(service > 0 or not n and marche), "moteur": moteur, "motif": motif})
    lignes = [f"Le bord produit {produit:.0f} et demande {consomme:.0f}." + (f" Les moteurs prennent jusqu'à {reglable:.0f} sur le reste." if reglable else ""),
              f"Il manque {consomme - produit:.0f} : des machines seront délestées." if consomme > produit else f"Si toutes les sources s'arrêtent, les batteries tiennent {_duree(garde * 0.85 / consomme) if consomme else 'sans limite'}." if garde else "Aucune batterie : si les sources s'arrêtent, tout s'éteint aussitôt."]
    if moteurs:
        lignes.append(f"La centrale des moteurs fournit {moteurs:.0f}, et dépanne le bord s'il en manque.")
    plus = next((x for x in sorted(cases, key=lambda x: x["n"]) if not x["moteur"] and x["n"] < 0), None)
    if plus:
        lignes.append(f"Le plus gourmand : {plan.dessus(tuple(plus['case'])) and C.TUILES[plan.dessus(tuple(plus['case']))['type']]['nom'].lower()}, {-plus['n']:g}.")
    return {"cases": cases, "lignes": lignes}


def _duree(heures):
    return f"{heures * 60:.0f} minutes" if heures < 1 else f"{heures:.1f} heures".replace(".", ",")


def ecran(c, quoi, z=None):
    """La même vue en lettres, pour le terminal."""
    v = c.prevu() if c.travaux else c.vaisseau
    d = vue(c, quoi, v if c.travaux else None)
    ici = {tuple(x["case"]): x for x in d["cases"]}
    lignes = []
    for n in ([z] if z is not None else range(v.niveaux())):
        lignes.append(f"Étage {n}")
        for y in range(v.hauteur):
            rangee = ""
            for x in range(v.largeur):
                k = en_case(x, y, n)
                rangee += _signe(quoi, ici.get(k), v.dessus(k))
            if rangee.strip():
                lignes.append(f"{y:3} {rangee.rstrip()}")
    legende = "* sous 0 °C   - froid   . frais   = bon   + chaud   # trop chaud   | paroi" if quoi == "thermique" else "S produit   B garde   o consomme   m moteur   x sans courant   | le reste"
    return "\n".join([*lignes, "", legende, *d["lignes"]])


def _signe(quoi, x, tuile):
    if not x:
        return "|" if tuile else " "
    if quoi == "thermique":
        return next((s for seuil, s in TEINTES if x["t"] < seuil), "#")
    return "x" if not x["marche"] else "S" if x["n"] > 0 else "B" if x["garde"] else "m" if x["moteur"] else "o"
