"""Les vaisseaux des autres. Chaque cargaison, chaque foule et chaque menace du mois prend la route pour de bon.

Un navire part à une date, vise l'endroit où son port sera, et disparaît de la liste une fois arrivé.
Chaque voyage est fait par une coque de coques.py, qui garde son nom, son histoire et ses cicatrices d'un voyage à l'autre.
Les comptes entre régions restent ceux de reseau.py : une cargaison y est livrée le mois de son départ, le voyage ne fait que la montrer.
Celles qui ravitaillent un lieu habité comptent vraiment : perdues, elles lui manquent. Voir trafic.py, qui ajoute aussi escortes et convois.
"""

from random import Random

from chantier import histoire as H

from . import coques as Q
from . import orbites as R
from . import trafic as TR
from .catalogue import BESOINS, LIEUX, au, jours, org

NOMS = ("Aubaine", "Bon-Retour", "Constance", "Demi-Tour", "Embellie", "Fidèle", "Grande-Ourse", "Hirondelle", "Indulgence", "Juste-Prix", "Kermesse", "Longue-Vue", "Marraine", "Nonchalante", "Obstinée", "Patiente",
        "Quatre-Vents", "Revenante", "Sans-Souci", "Tenace", "Une-Fois", "Vieille-Dame", "Wagon-Lit", "Yeux-Ouverts", "Zélée", "Bonne-Mère", "Clandestine", "Dernière-Chance", "Étourdie", "Fringale")
GENRES = {"cargo": "cargo", "passagers": "paquebot", "exil": "convoi de réfugiés", "patrouille": "patrouille", "rodeur": "vaisseau de course", "navette": "navette", "taxi": "taxi", "yacht": "yacht"}
DISCRETS = ("patrouille", "rodeur")   # sans transpondeur
FOULE = 0.4       # milliers de voyageurs du mois à partir desquels un paquebot se remarque
MENACE = 45       # hostilité au-delà de laquelle on envoie des patrouilles
ALLURE = {"cargo": 1.0, "passagers": 0.8, "exil": 1.2, "patrouille": 0.6, "rodeur": 0.8}  # durée, pour une poussée d'un centième de g


def _lancer(s, r, genre, proprio, de, vers, mois, **plus):
    depart = mois + r.random()
    v = R.rendez_vous(s, *plus.get("quais", (de, vers)), depart, lambda ua: jours(ua) * ALLURE[genre])
    s["numero"] = s.get("numero", 0) + 1
    return {"id": f"n{s['numero']}", "nom": f"{r.choice(NOMS)} {r.randint(2, 99)}", "genre": genre, "proprio": proprio, "de": de, "vers": vers, "depart": round(depart, 4), "arrivee": round(v["arrivee"], 4),
            "charge": None, "clandestin": False, **plus}


def tracer(s, n):
    """Le navire avec sa trace et ses élans. Ils se déduisent de ses bouts et de ses dates : les garder doublerait la place qu'il prend."""
    if "trace" in n:                    # une partie d'avant, ou une route que l'on a déplacée
        return n
    a, b = n.get("quais", (n["de"], n["vers"]))
    return {**n, "trace": [list(p) for p in R.tracer(R.position(s, a, n["depart"]), R.position(s, b, n["arrivee"]))[1]], "elans": [R.vitesse(s, a, n["depart"]), R.vitesse(s, b, n["arrivee"])]}


def _partants(s, m, mois):
    """Ceux qui prennent la route ce mois-là."""
    r, liste = Random(f"navires|{s['graine']}|{mois}"), []
    for c in s["cargaisons"]:
        plus = {"charge": f"{c['quoi']}, {c['tonnes']:g} kt".replace(".", ",")}
        if c["clandestin"]:
            ports = [l for l in LIEUX if l not in (c["depuis"], c["vers"])]
            plus |= {"clandestin": True, "annonce": r.choice(ports)}
        liste.append(_lancer(s, r, "cargo", c["de"], c["depuis"], c["vers"], mois, **plus))
    foules = {}
    for motif, de, vers, n in s["voyages"]:
        cle = ("exil" if motif == "exil" else "passagers", de, vers)
        foules[cle] = foules.get(cle, 0) + n
    for (genre, de, vers), n in foules.items():
        if n < FOULE and genre != "exil":
            continue
        ici = [o for o in au(s, de) if org(s, o).genre in (("ong", "onu") if genre == "exil" else ("corporation", "syndicat", "etat", "cite"))] or au(s, de)
        liste.append(_lancer(s, r, genre, r.choice(ici), de, vers, mois, charge=f"{round(n * 1000):_} personnes".replace("_", " ")))
    for cle, n in m["hostilite"].items():
        if n > MENACE:
            f, g = cle.split("|")[::r.choice((1, -1))]
            liste.append(_lancer(s, r, "patrouille", s["pouvoir"][f], H.LIEU[f], H.LIEU[g], mois))
    lancer = lambda genre, proprio, de, vers, **plus: _lancer(s, r, genre, proprio, de, vers, mois, **plus)
    liste += TR.partants(s, m, mois, lancer) + _rodeurs(s, m, mois)
    return liste + TR.grouper(s, m, r, liste, lancer)


def _rodeurs(s, m, mois):
    """Ceux qui vivent des autres : un réseau clandestin toujours, un gouvernement ou une compagnie quand la haine monte."""
    r, haine = Random(f"rodeurs|{s['graine']}|{mois}"), max(m["hostilite"].values(), default=0)
    if r.random() * 100 > 35 + haine / 2:
        return []
    armateurs = [o for o in s["orgs"] if org(s, o).genre == "reseau" or haine > 60 and org(s, o).genre in ("etat", "parti", "corporation") and s["orgs"][o]["culture"]["vie"] < -20]
    if not armateurs:
        return []
    o = r.choice(armateurs)
    base = org(s, o).lieu if org(s, o).lieu in LIEUX else r.choice(list(LIEUX))
    return [_lancer(s, r, "rodeur", o, base, r.choice([l for l in LIEUX if l != base]), mois)]


def nouveau(s, m):
    """Ceux qui sont déjà en route au premier jour : un cargo par besoin, comme les mois d'avant."""
    s["navires"], r = [], Random(f"navires|{s['graine']}")
    for mois in range(m["mois"] - 3, m["mois"] + 1):
        s["cargaisons"] = []
        for q, besoins in BESOINS.items():
            for lieu, besoin in besoins.items():
                sites = [x.split("@") for x in s["vendeurs"][q] if x.split("@")[1] != lieu]
                if sites:
                    o, depuis = r.choice(sites)
                    s["cargaisons"].append({"quoi": q, "de": o, "depuis": depuis, "vers": lieu, "tonnes": round(besoin * r.uniform(0.3, 1), 2), "clandestin": r.random() < 0.05})
        s["navires"] += _embarquer(s, m, mois)
    _arriver(s, m)


def _embarquer(s, m, mois):
    partants = _partants(s, m, mois)
    Q.affecter(s, m, partants, mois)
    return partants


def _arriver(s, m):
    finis = [n for n in s["navires"] if not en_derive(n) and n["arrivee"] <= m["mois"]]
    Q.accoster(s, finis)
    s["navires"] = [n for n in s["navires"] if en_derive(n) or n["arrivee"] > m["mois"]]


def avancer(s, m):
    """Le mois passe : les arrivés rentrent au port, les autres vivent leur mois, d'autres partent."""
    s.setdefault("navires", [])
    _arriver(s, m)
    Q.avancer(s, m)
    for n in s["navires"]:
        if c := Q.coque(s, n):          # la coque a pu changer de mains pendant le voyage
            n["proprio"] = c["proprio"]
    s["navires"] = [n for n in s["navires"] if n["proprio"] in s["orgs"]]
    s["navires"] += _embarquer(s, m, m["mois"])


def en_derive(n):
    return (n.get("deviation") or {}).get("origine") == "engagement"


def en_route(s, mois):
    return [tracer(s, n) for n in s.get("navires", ()) if n["depart"] <= mois and (mois < n["arrivee"] or en_derive(n))]


def voyage(s, coque):
    """Le voyage en cours de cette coque, tel que en_route le donne, ou None."""
    n = next((n for n in s.get("navires", ()) if n.get("coque") == coque), None)
    return n and tracer(s, n)


def au_registre(s, n):
    """Ce même navire dans le registre : en_route ne rend que des copies, et ce que l'on y écrirait serait perdu. None s'il n'y est pas."""
    return next((x for x in s.get("navires", ()) if x["id"] == n["id"]), None)


def situer(n, mois):
    """(x, y, z) d'un navire de en_route à une date. Avant le départ et après l'arrivée, il est au bout de sa route.

    deviation : il l'a quittée pour aller couper celle d'un autre, voir chantier/approches.py. Il tombe alors autour du Soleil avec l'élan qu'il a pris, puis regagne sa route peu à peu."""
    x = n.get("deviation")
    if en_derive(n) and mois >= x["depuis"]:
        from chantier.transferts import UA, propager
        return tuple(k / UA for k in propager(tuple(x["p"]), tuple(x["v"]), (mois-x["depuis"]) * H.MOIS * 86400)[0])
    ici = R.suivre(n, mois)
    if not x or mois < x["depuis"] or mois >= n["arrivee"]:
        return ici
    if mois == x["depuis"] and x.get("origine") != "engagement":
        return ici  # compatibilité des anciennes déviations
    from chantier.transferts import UA, propager
    t = min(mois, x["jusque"])
    dt = (t - x["depuis"]) * H.MOIS * 86400
    la = [k / UA for k in propager(tuple(x["p"]), tuple(x["v"]), max(0.0 if x.get("origine") == "engagement" else 1.0, dt))[0]]
    if mois <= x["jusque"]:
        return tuple(la)
    reste = (n["arrivee"] - mois) / (n["arrivee"] - x["jusque"])
    return tuple(a + (b - k) * reste for a, b, k in zip(ici, la, R.suivre(n, x["jusque"])))
