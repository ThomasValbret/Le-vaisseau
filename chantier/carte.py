"""La carte du système, telle que notre vaisseau peut la dresser.

Les astres et les ports sont publics. Pour les vaisseaux, on ne dispose que de trois sources : ce que leur transpondeur déclare,
ce que nos amis nous disent de leurs patrouilles, et ce que nos capteurs voient. Un transpondeur peut mentir. Rien ici ne change la partie.
Unités astronomiques, Soleil en (0, 0, 0), z au nord du plan de l'orbite terrestre, dates en jours de la partie.
"""
from math import cos, dist, hypot, sin, sqrt

from societe import coques as Q
from societe import guet as G
from societe import navires as N
from societe import orbites as R
from societe import reseau as SO
from societe import trafic as TR
from societe.catalogue import minutes, org
from societe.habitats import escales
from societe.systeme import generer

from . import allegeance as A
from . import chantier_naval as CN
from . import contenu as C
from . import detours as DT
from . import histoire as H
from . import identite as ID
from . import navigation as NAV
from . import propulsions as PR
from .transferts import UA
from .vaisseau import Interdit

PORT = 0.05                             # ua : ce que l'on voit de plus loin, à quai
ECART = 2e-6                            # ua, 300 km : ce qui nous sépare d'un vaisseau qui voyage avec nous
KM_S = R.UA_KM / 86400                  # une ua par jour, en km/s


def _nom(s, a):
    return s["ames"][a]["nom"] if a in s["ames"] else org(s, a).nom


def _xyz(p):
    return {"x": p[0], "y": p[1], "z": p[2]}


def portee(c):
    return round(G.zones(c.vaisseau.nombre("capteur"))["passive"] + (0 if c.mission else PORT), 3)


# --- Nous --------------------------------------------------------------------------------
def route(c):
    """Notre voyage : [tronçon], chacun lisible comme un navire de societe/navires.py. Vide à quai."""
    if not c.mission:
        return []
    m, s, debut = c.mission["contenu"], c.societe, c.jour - c.mission["jours"]
    fin, derive = debut + max(1, c.mission["duree"], c.mission["jours"]), c.mission.get("plan", {}).get("derive", 0)
    t0, t1 = R.mois_du_jour(c.societe, debut), R.mois_du_jour(c.societe, fin)
    p, q = R.position(s, m["de"], t0), R.position(s, m["vers"], t1)
    if "etape" in m and (m["etape"]["id"] in s["habitats"]):
        a, b = (sqrt(x) for x in m["troncons"])
        tm = t0 + (t1 - t0) * a / (a + b)
        bouts = [(m["de"], m["etape"]["id"], t0, tm, p, R.position(s, m["etape"]["id"], tm)), (m["etape"]["id"], m["vers"], tm, t1, R.position(s, m["etape"]["id"], tm), q)]
    elif m.get("ua"):  # une escorte : on s'éloigne du Soleil, puis on revient
        tm, n = (t0 + t1) / 2, hypot(*p)
        loin = tuple(x * (1 + m["ua"] / n) for x in p)
        bouts = [(m["de"], None, t0, tm, p, loin), (None, m["vers"], tm, t1, loin, q)]
    else:
        bouts = [(m["de"], m["vers"], t0, t1, p, q)]
    return [{"de": a, "vers": b, "depart": x, "arrivee": y, "trace": [list(z) for z in R.tracer(u, v)[1]], "elans": [R.vitesse(s, a, x) if a else (0, 0, 0), R.vitesse(s, b, y) if b else (0, 0, 0)], "derive": derive} for a, b, x, y, u, v in bouts]


def notre_position(c, dans=0):
    """(x, y, z) du vaisseau dans tant de jours : sa vraie place si le pilote le mène, sinon selon son plan de vol."""
    vol = DT.en_vol(c) and DT.position(c)
    if vol:
        return _sur_la_route(c, vol, c.jour + dans)
    quand = R.mois_du_jour(c.societe, c.jour + dans)
    for n in route(c):
        if quand < n["arrivee"]:
            return N.situer(n, quand)
    return R.position(c.societe, c.mission["contenu"]["vers"] if c.mission else c.lieu, quand)


def situer(c, n, quand):
    """(x, y, z) d'un navire à une date, en mois. Qui voyage avec nous est où nous sommes, à quelques centaines de kilomètres près."""
    if N.en_derive(n) or n.get("avec") != Q.AVEC_NOUS or not c.mission:
        return N.situer(n, quand)
    h = H.tirage(n["id"])
    angle, loin = h % 6283 / 1000, (2 + h // 6283 % 300 / 100) * ECART
    x, y, z = notre_position(c, R.jour_du_mois(c.societe, quand) - c.jour)
    return x + loin * cos(angle), y + loin * sin(angle), z


def _ua(p):
    return tuple(x / UA for x in p)


def _sur_la_route(c, vol, jour):
    """Entre deux points de la route, on suit la ligne. Après l'arrivée, on suit le port."""
    solaire = c.vie["solaire"]
    points = [*vol["trace"], (solaire["jour0"] + solaire["secondes"] / 86400, tuple(solaire["position"])), *vol["route"]]
    if jour >= points[-1][0] and not vol["but"]:
        return R.position(c.societe, c.mission["contenu"]["vers"], R.mois_du_jour(c.societe, jour))
    for (t0, p), (t1, q) in zip(points, points[1:]):
        if jour <= t1:
            f = max(0.0, min(1.0, (jour - t0) / max(t1 - t0, 1e-9)))
            return _ua(tuple(a + (b - a) * f for a, b in zip(p, q)))
    return _ua(points[-1][1])


def _bord_en_vol(c, dans, vol):
    m, solaire = c.mission["contenu"], c.vie["solaire"]
    return {**_xyz(_sur_la_route(c, vol, c.jour + dans)), "vitesse": round(hypot(*solaire["vitesse"]) / 1000, 1), "port": None, "de": m["de"], "vers": m["vers"], "etape": m.get("etape"),
            "trace": [list(_ua(p)) for _, p in [*vol["trace"], (0, tuple(solaire["position"])), *vol["route"]]], "depart": solaire["jour0"], "arrivee": vol["arrivee"], "portee": portee(c),
            "vol": {"distance": vol["distance"] / 1000, "vitesse": round(vol["vitesse"] / 1000, 2), "phase": vol["phase"], "vers": vol["but"] or m["vers"], "ergols": {PR.nom_carburant(k): round(n, 1) for k, n in vol["ergols"].items()}}}


def _bord(c, dans):
    vol = DT.en_vol(c) and DT.position(c)
    if vol:
        return _bord_en_vol(c, dans, vol)
    ici = notre_position(c, dans)
    suite, troncons = notre_position(c, dans + 0.01), route(c)
    m = c.mission and c.mission["contenu"]
    return {**_xyz(ici), "vitesse": round(dist(ici, suite) * 100 * KM_S, 1), "port": None if m else c.lieu, "de": m and m["de"], "vers": m and m["vers"], "etape": m and m.get("etape"),
            "trace": [p for n in troncons for p in R.dessiner(n)],
            "depart": troncons and R.jour_du_mois(c.societe, troncons[0]["depart"]) or None, "arrivee": troncons and R.jour_du_mois(c.societe, troncons[-1]["arrivee"]) or None, "portee": portee(c)}


# --- Les autres --------------------------------------------------------------------------
def _parole(c, o):
    """Ce que vaut, sur 100, ce que déclare ce propriétaire."""
    return round(100 * (0.5 + c.societe["orgs"][o]["franchise"] / 200) * SO._doute(c.monde))


def _vu(c, n, quand, nous, oeil, radar=0.0, suivi=None):
    """Relèvement à portée, identification acquise et déclaration publique."""
    s = c.societe
    vrai = situer(c, n, quand)
    q = Q.coque(s, n)
    capteurs = n["id"] == suivi or dist(vrai, nous) <= G.porte(
        {"passive": oeil, "active": radar}, G.montre_de(q) if q else (1.0, 1.0))
    vu = "capteurs" if capteurs else "transpondeur"
    if n["genre"] in N.DISCRETS:
        if not capteurs:
            return None
        note = ID.identification(c, n)
        genre = note["genre"] if note else "inconnu"
        loin, va = dist(vrai, nous), [(b - a) * 100 for a, b in zip(vrai, situer(c, n, quand + 0.01 / H.MOIS))]
        return {"id": n["id"], "nom": note["nom"] if note else ID.echo(n["id"]), "genre": genre,
                "proprio": note["proprio"] if note else None, "charge": None, "de": None, "vers": None,
                "trajet": None, "trace": [list(vrai), [a + 5 * v for a, v in zip(vrai, va)]],
                "nom_genre": N.GENRES[genre] if note else "vaisseau inconnu",
                "nom_proprio": _nom(s, note["proprio"]) if note else None, **_xyz(vrai),
                "vitesse": round(hypot(*va) * KM_S, 1), "distance": round(loin, 4), "delai": round(minutes(loin), 2), "depart": None, "arrivee": None, "vu": vu, "fiabilite": 95, "douteux": False}
    dit = n
    if n["clandestin"]:  # le transpondeur continue d'annoncer le même trajet
        dit = {**n, "vers": n["annonce"], "trace": [list(x) for x in R.tracer(R.position(s, n["de"], n["depart"]), R.position(s, n["annonce"], n["arrivee"]))[1]], "elans": [n["elans"][0], R.vitesse(s, n["annonce"], n["arrivee"])]}
    de, vers = TR.bouts(s, n) if dit is n else (n["de"], n["annonce"])
    declaree = N.situer(dit, quand) if dit is not n else situer(c, dit, quand)
    la = vrai if capteurs else declaree
    ecart = capteurs and dist(vrai, declaree) > 0.0001  # résolution du relevé de carte, en UA
    suite = situer(c, n, quand + 0.01 / H.MOIS) if capteurs else N.situer(dit, quand + 0.01 / H.MOIS)
    loin = dist(la, nous)
    return {**{k: dit[k] for k in ("id", "nom", "genre", "proprio", "charge", "de", "vers")}, "trajet": f"{de} vers {vers}", "trace": R.dessiner(dit, 8 if n["genre"] in TR.REGULIERS else 24), "nom_genre": N.GENRES[n["genre"]], "nom_proprio": _nom(s, n["proprio"]), **_xyz(la),
            "vitesse": round(dist(la, suite) * 100 * KM_S, 1), "distance": round(loin, 4), "delai": round(minutes(loin), 2), "depart": R.jour_du_mois(c.societe, n["depart"]), "arrivee": R.jour_du_mois(c.societe, n["arrivee"]),
            "vu": vu, "fiabilite": 95 if capteurs else _parole(c, n["proprio"]), "douteux": ecart, "avec_nous": n.get("avec") == Q.AVEC_NOUS}


def carte(c, dans=0):
    """Tout ce que l'on peut placer sur la carte dans tant de jours, fractions comprises. Voir docs/carte.md."""
    s, quand, corps = c.societe, R.mois_du_jour(c.societe, c.jour + dans), generer(c.societe["graine"])
    places = {k: R.position(s, k, quand) for k in corps}
    bord, oeil = _bord(c, dans), portee(c)
    radar = G.zones(c.vaisseau.nombre("capteur"), c.vie.get("presence") == "eclaire")["active"]
    nous = bord["x"], bord["y"], bord["z"]
    p = c.vie.get("poursuite")
    suivi = p["navire"] if p and p["vu"] else None
    vus = [_vu(c, n, quand, nous, oeil, radar, suivi) for n in TR.en_route(s, c.monde, quand)]
    return {
        "date": f"{int(quand % 1 * H.MOIS + 1e-6) + 1} {H.date(int(quand))}", "jour": c.jour + dans,
        "astres": [{"id": k, "nom": x.nom, "genre": x.genre, "region": x.region, "rayon": x.rayon, **_xyz(places[k]), "parent": R.parent(k), "orbite": R.orbite(x), "sonde": bool(s["astres"][k]["annonce"]), "gisements": dict(s["astres"][k]["annonce"])} for k, x in corps.items()],
        "habitats": [{**{k: h[k] for k in ("id", "nom", "corps", "nature", "population", "proprio")}, "nom_proprio": _nom(s, h["proprio"]), **_xyz(places[h["corps"]])} for h in escales(s)],
        "ports": [{"nom": l, "corps": R.CENTRES[l], **_xyz(places[R.CENTRES[l]]), "ferme": A.refuse(c, l)} for l in C.LIEUX],
        "navires": [n for n in vus if n], "bord": bord, "etapes": NAV.reperes(c),
    }


def ecran(c):
    """La carte en mots : les ports, puis les navires les plus proches."""
    x = carte(c)
    b, nous = x["bord"], (x["bord"]["x"], x["bord"]["y"], x["bord"]["z"])
    lignes = [f"{x['date']}, " + (f"à quai : {b['port']}" if b["port"] else f"en route de {b['de']} vers {b['vers']}, {b['vitesse']:.0f} km/s, encore {max(0, b['arrivee'] - x['jour']):.0f} jours") + f". Nos capteurs portent à {b['portee']:g} ua."]
    for p in x["ports"]:
        d = dist(nous, (p["x"], p["y"], p["z"]))
        lignes.append(f"  {p['nom']:9} {d:6.2f} ua   message : {minutes(d):5.1f} min" + ("   port fermé" if p["ferme"] else ""))
    lignes.append(f"{len(x['navires'])} NAVIRES CONNUS, les plus proches d'abord")
    proches, courts = [], {}
    for n in sorted(x["navires"], key=lambda n: (n["distance"], n["id"])):
        if n["genre"] in TR.REGULIERS:       # les lignes courtes passent sans cesse : on les compte
            courts[n["nom_genre"]] = courts.get(n["nom_genre"], 0) + 1
        else:
            proches.append(n)
    if courts:
        lignes.append("  Sur les lignes courtes : " + ", ".join(f"{k} {n}" for k, n in sorted(courts.items())) + ". Le détail : trafic.")
    for n in proches[:14]:
        lignes.append(f"  {n['nom']:20} {n['nom_genre']:20} {n['distance']:5.2f} ua  {n['vitesse']:4.0f} km/s  {n['trajet'] or 'route inconnue'}, {n['charge'] or 'rien de déclaré'}  [{n['vu']}, {n['fiabilite']} %{', écart au trajet annoncé' if n['douteux'] else ', avec nous' if n.get('avec_nous') else ''}]")
    return "\n".join(lignes)


def oreille(c):
    """De 0 à 100 : ce que nos appareils saisissent des ordres que reçoit un autre."""
    return min(100, 30 + 8 * c.vaisseau.nombre("capteur") + 30 * c.vaisseau.nombre("baie_intrusion"))


def dossier(c, nom):
    """Ce que l'on sait d'un navire de la carte, désigné par son nom. De loin, sa route et sa réputation ; à portée des capteurs, sa silhouette.

    C'est là que le vaisseau entier est dessiné, pour la première fois. Ce que ses parois cachent n'est pas dit."""
    connus = carte(c)["navires"]
    x = next((n for n in connus if nom.strip().lower() in (n["nom"].lower(), n["id"].lower())), None)
    if not x:
        raise Interdit("Aucun navire connu ne porte ce nom. La liste : carte.")
    s = c.societe
    voyage = next(n for n in TR.en_route(s, c.monde, R.mois_du_jour(s, c.jour)) if n["id"] == x["id"])
    q = TR.coque(s, c.monde, voyage)
    lignes = [f"{x['nom']}, {x['nom_genre']}, {x['nom_proprio']}. {x['trajet']}, à {x['distance']:.2f} ua. {H.maj(x['charge'] or 'rien de déclaré')}."]
    if not q:
        return "\n".join([*lignes, "On ne sait rien de plus de ce vaisseau."])
    if x["genre"] == "inconnu":
        lignes = [f"{x['nom']}, à {x['distance']:.2f} ua. Personne à bord ne sait encore qui c'est."]
    else:
        lignes.append(f"Construit en {H.date(q['ne']).split()[-1]}, port d'attache : {q['chantier']}." + (f" Dernier passage au chantier : {H.date(q['refonte'])}." if q["refonte"] > q["ne"] else ""))
        lignes += ["CE QUE L'ON RACONTE", *([f"  {H.date(mois)} : il {phrase}" for mois, phrase in Q.raconter(s, q, x["vu"] == "allié")] or ["  Rien. C'est parfois bon signe."])]
    if x["vu"] != "capteurs":
        return "\n".join([*lignes, "Trop loin pour juger de ce qu'il porte."])
    if ecoute := TR.ecoute(s, q, voyage, oreille(c)):
        lignes.append(ecoute)
    v = CN.dessiner(s, c.bord.monde, q)
    k, parois = CN.capacites(v), next(t["materiau"] for _, t in v.tuiles() if t["type"] == "coque")
    dehors = [f"{k[cle]} {un if k[cle] == 1 else plusieurs}" for cle, un, plusieurs in (("tourelles", "tourelle", "tourelles"), ("lanceurs", "lance-missiles", "lance-missiles"), ("antimissiles", "batterie antimissile", "batteries antimissiles"), ("capteurs", "mât de capteurs", "mâts de capteurs")) if k[cle]]
    use = "coque propre" if q["etat"] >= 850 else "coque marquée" if q["etat"] >= 500 else "coque très abîmée"
    return "\n".join([*lignes, "CE QUE L'ON VOIT", f"  Environ {round(k['masse'], -2)} t, {v.etages} étage{'s' if v.etages > 1 else ''}, {C.MATERIAUX[parois]['nom'].lower()}, {use}.", f"  Dehors : {', '.join(dehors) or 'aucune arme visible'}."])
