"""Le trafic : qui va d'un lieu à l'autre, et pourquoi.

Les longues routes portent ce dont chaque lieu a besoin (factions.py). Ce sont des voyages ordinaires de navires.py : une cargaison perdue
manque vraiment au bout de la route. Les courtes, d'un astre à son voisin, sont si denses qu'on ne les garde pas : navettes, taxis, yachts,
caboteurs et rondes se recalculent à toute date, toujours les mêmes, et n'entrent au registre que s'il leur arrive quelque chose.
Escortes, convois et escadres dépendent de la peur, des moyens et de la politique du moment.
"""

from functools import lru_cache
from math import dist
from random import Random

from chantier import histoire as H

from . import coques as Q
from . import doctrines as DO
from . import factions as F
from . import habitats as B
from . import orbites as R
from .catalogue import FACTION, LIEUX, OU, au, de_ville, jours, org
from .habitats import generer

CADENCE = 6                # mois entre deux grosses livraisons d'un même fournisseur
PERTE = 60                 # jours de réserve, au plus, que porte une livraison
DANGER = 45                # au-delà, les propriétaires prudents demandent une escorte
GUERRE = 70                # hostilité à partir de laquelle on part en escadre
HABITEE = 7                # jours : au-dessous, un équipage coûte moins cher qu'une machine qui décide seule
SUIVEURS = 3               # cargos qui se joignent, au plus, à celui que l'on escorte
# genre : (pause à quai en jours, armateurs, ce qu'il porte)
COURTS = {
    "navette": (0.5, ("cite", "etat", "syndicat", "corporation"), "{n} passagers"),
    "taxi": (1.0, ("corporation", "syndicat", "reseau"), "{n} passagers"),
    "yacht": (18.0, ("banque", "corporation", "parti", "media"), None),
    "cargo": (2.0, ("corporation", "syndicat", "cite"), "{quoi}"),
    "patrouille": (4.0, ("etat", "onu", "cite"), None),
}
REGULIERS = ("navette", "taxi", "yacht")
PLACES = {"navette": (30, 160), "taxi": (1, 6)}
SOURCES = {
    "ia": "une intelligence à bord, qui décide seule",
    "base": "des ordres venus {de}",
    "mere": "un vaisseau qui l'accompagne : {de}",
    "detourne": "quelqu'un d'autre que son propriétaire : {de}",
}


# --- Les longues routes ------------------------------------------------------------------------
def partants(s, m, mois, lancer):
    """Les grosses livraisons du mois. lancer : navires._lancer, déjà lié au tirage du mois."""
    r, liste = Random(f"trafic|{s['graine']}|{mois}"), []
    for h, x in F.etat(s)["lieux"].items():
        if h not in s["habitats"]:
            continue
        lots = {}
        for i, forme, source in x["lignes"]:
            if source is not None and (mois + H.tirage(s["graine"], h, source)) % CADENCE == 0 and F._tient(s, source):
                lots.setdefault(source, []).append((i, tuple(F.FORMES)[forme]))
        for source, lot in lots.items():
            if R.distance(s, F.corps_de(s, source), h, mois) >= F.COURT:
                liste.append(_livraison(s, r, h, source, lot, mois, lancer))
    return liste


def _region(s, x):
    return x if x in LIEUX else (s["habitats"].get(x) or s["astres"].get(x) or {}).get("region")


def _livraison(s, r, h, source, lot, mois, lancer):
    y, forme = s["habitats"][h], lot[0][1]
    corps = F.corps_de(s, source)
    de = source if source in LIEUX else s["habitats"][source]["region"] if source in s["habitats"] else generer(s["graine"])[corps].region
    cache = bool(y.get("secret")) or forme == "contrebande"
    if forme in ("soutien", "filiale", "contrebande"):
        o = F.tutelle(s, h)
    elif source in s["habitats"]:
        o = F.tutelle(s, source)
    else:
        ici = [o for o in au(s, de) if org(s, o).genre in ("corporation", "syndicat", "cite")] or au(s, de)
        o = r.choice(ici) if ici else F.tutelle(s, h)
    plus = {"charge": ", ".join(F.RESSOURCES[i] for i, _ in lot), "quais": [source if source in LIEUX or source in s["habitats"] else corps, h], "livre": [h, [i for i, _ in lot]]}
    if cache:
        plus |= {"clandestin": True, "annonce": r.choice([l for l in LIEUX if l not in (de, y["region"])])}
    return lancer("cargo", o, de, y["region"], **plus)


def priver(s, n, part=1.0):
    """La livraison n'arrive pas, ou pas entière : le lieu comptait dessus, et ses réserves s'en ressentent."""
    if n and n.get("livre") and n["livre"][0] in s["habitats"]:
        h, quoi = n["livre"]
        for i in quoi:
            F.ravitailler(s, h, F.RESSOURCES[i], -PERTE * part)
        if part >= 1:
            del n["livre"]


# --- Voyager ensemble ----------------------------------------------------------------------------
def danger(s, m, n):
    """De 0 à 100 : ce que le propriétaire craint sur cette route. Ses vaisseaux pillés comptent plus que les discours."""
    f, g = FACTION.get(n["de"]), FACTION.get(n["vers"])
    haine = m["hostilite"].get(H.paire(f, g), 30) if f and g and f != g else 25
    pilles = sum(m["mois"] - quand <= 12 for c in s.get("coques", {}).values() if c["proprio"] == n["proprio"] for quand, quoi, _ in c["vecu"] if quoi in ("pille", "attaque", "capture", "repousse"))
    return min(100, haine + 12 * min(3, pilles) + 15 * (n["genre"] == "exil"))


def _gardien(s, n):
    """Qui envoie l'escorte : le propriétaire s'il est armé, sinon le pouvoir du port de départ, s'il s'entend avec lui."""
    o = n["proprio"]
    if org(s, o).genre in ("etat", "onu", "cite", "reseau"):
        return None if B.pacifique(s, o) else o
    if org(s, o).genre == "corporation" and s["orgs"][o]["caisse"] > 40 and not B.pacifique(s, o):
        return o
    p = s["pouvoir"].get(FACTION.get(n["de"]))
    return p if p in s["orgs"] and not B.pacifique(s, p) and s["ententes"].get(H.paire(p, o), 0) > -10 else None


def _accompagner(s, r, n, genre, proprio, lancer):
    """Un vaisseau qui fait la même route, au même moment, aux ordres du premier."""
    x = lancer(genre, proprio, n["de"], n["vers"], avec=n["id"])
    return {**x, **{k: n[k] for k in ("depart", "arrivee", "quais") if k in n}}


def grouper(s, m, r, liste, lancer):
    """Escortes, convois et escadres du mois. Rend les vaisseaux à ajouter ; ceux de la liste qui se joignent à un autre prennent sa route."""
    plus, routes = [], {}
    for n in liste:
        routes.setdefault((n["de"], n["vers"]), []).append(n)
    for (de, vers), ceux in routes.items():
        if de == vers:
            continue
        for n in ceux:
            if n["genre"] == "patrouille" and "avec" not in n:                                # une escadre, quand la guerre approche
                haine = m["hostilite"].get(H.paire(FACTION.get(de) or "", FACTION.get(vers) or ""), 0)
                zele = DO.niveau(s, n["proprio"], "flotte") or 0
                plus += [_accompagner(s, r, n, "patrouille", n["proprio"], lancer) for _ in range(min(3, int(max(0, haine - GUERRE) / 12 + zele / 2)) if haine > GUERRE else 0)]
            elif n["genre"] == "rodeur" and r.random() < 0.15:
                plus.append(_accompagner(s, r, n, "rodeur", n["proprio"], lancer))
        civils = sorted((n for n in ceux if n["genre"] in ("cargo", "passagers", "exil") and not n["clandestin"]), key=lambda n: (-danger(s, m, n), n["id"]))
        if not civils or danger(s, m, civils[0]) <= DANGER:
            continue
        tete, garde = civils[0], _gardien(s, civils[0])
        if not garde or r.random() * 100 > 20 + danger(s, m, tete) + 8 * (DO.niveau(s, garde, "flotte") or 0):
            continue
        for n in [n for n in civils[1:] if n["genre"] == "cargo" and tete["genre"] == "cargo" and s["ententes"].get(H.paire(n["proprio"], tete["proprio"]), 0) > -10][:SUIVEURS]:
            n.update(depart=tete["depart"], arrivee=tete["arrivee"], avec=tete["id"])
        plus += [_accompagner(s, r, tete, "patrouille", garde, lancer) for _ in range(1 + (danger(s, m, tete) > 80))]
    return plus


def groupe(s, n):
    """Tous ceux qui voyagent avec ce navire, lui compris."""
    tete = n.get("avec") or n["id"]
    return [x for x in s.get("navires", ()) if x["id"] == tete or x.get("avec") == tete]


def gardes(s, n):
    """Les coques armées qui veillent sur ce navire."""
    if n["genre"] in ("patrouille", "rodeur"):
        return []
    return [c for x in groupe(s, n) if x["genre"] == "patrouille" and x is not n and (c := Q.coque(s, x)) and not c.get("fin")]


# --- Les courtes routes --------------------------------------------------------------------------
def _poids(s, x):
    """Ce qu'un lieu attire de voyageurs, de 0 à 10."""
    n = s["population"][x] if x in LIEUX else s["habitats"][x]["population"]
    return min(10, max(0.3, n ** 0.3)) if n > 0 else 0


def _aise(s, x):
    p = (s["habitats"][x].get("peuple") if x in s["habitats"] else None) or {}
    return p.get("aisance", 50)


_tirage = lru_cache(maxsize=16384)(H.tirage)        # les mêmes tirages reviennent à chaque regard sur la carte


def _armateur(s, a, b, genre, connus):
    """Toujours le même tant qu'il existe : chaque prétendant tire une fois pour toutes son rang sur cette ligne. connus : les prétendants déjà cherchés."""
    cle = _region(s, a), genre
    if cle not in connus:
        tous = au(s, cle[0])
        connus[cle] = [o for o in tous if org(s, o).genre in COURTS[genre][1]] or list(tous)
    return max(connus[cle], key=lambda o: (_tirage(s["graine"], "ligne", a, b, genre, o), o), default=None)


def _ouverte(s, m, a, b):
    """Les voyageurs passent-ils ? Une guerre, ou deux factions qui se haïssent, ferment la ligne."""
    f, g = FACTION.get(_region(s, a)), FACTION.get(_region(s, b))
    if f and g and f != g and m["hostilite"].get(H.paire(f, g), 0) > 80:
        return False
    fa, fb = (F.faction(s, x) if x in s["habitats"] else None for x in (a, b))
    return not (fa and fb and F.attitude(s, m, fa, fb) <= -55)


def _voisins(s, mois):
    """[(a, b, distance)] : les lignes courtes. Un lieu habité vise les ports des astres voisins, puis le lieu le plus proche s'il n'y a pas de port."""
    lieux, r = [h for h, y in s["habitats"].items() if not y.get("secret") and y["population"] > 0], []
    astres = {x: R.position(s, x, mois) for x in {R.astre_de(s, y) for y in (*LIEUX, *lieux)}}
    ou = {x: astres[R.astre_de(s, x)] for x in (*LIEUX, *lieux)}
    ecart = lambda a, b: dist(ou[a], ou[b])
    ports = list(LIEUX)
    for i, a in enumerate(ports):
        r += [(a, b, ecart(a, b)) for b in ports[i + 1:] if ecart(a, b) < F.COURT]
    for h in lieux:
        pres = [(p, h, ecart(p, h)) for p in ports if ecart(p, h) < F.COURT]
        r += pres or [(min(h, x), max(h, x), d) for d, x in sorted((ecart(h, x), x) for x in lieux if x != h)[:1] if d < F.COURT]
    return list(dict.fromkeys(r))


def lignes(s, m, mois=None):
    """[{genre, a, b, ua, nombre, proprio, quoi}] : ce qui va et vient sans cesse entre lieux voisins."""
    r, connus, au_mois = [], {}, int(m["mois"] if mois is None else mois)
    for a, b, ua in _voisins(s, au_mois):
        poids, ouverte = (_poids(s, a) * _poids(s, b)) ** 0.5, _ouverte(s, m, a, b)
        riche = max(_aise(s, a), _aise(s, b)) / 100
        peur = max(B.menace(m, _region(s, a)), B.menace(m, _region(s, b)))
        quoi = sorted({F.RESSOURCES[l[0]] for h, x in ((b, a), (a, b)) if h in s["habitats"] for l in F.etat(s)["lieux"].get(h, {}).get("lignes", ()) if l[2] and F._tient(s, l[2]) and F.corps_de(s, l[2]) == R.astre_de(s, x)})
        combien = {"navette": max(1, round(poids / 2)) if ouverte else 0, "taxi": round(poids * riche / 1.5) if ouverte else 0, "yacht": round(max(0, riche - 0.35) * poids) if ouverte else 0,
                   "cargo": (1 + (poids > 4)) * bool(quoi), "patrouille": round(max(0, peur - 25) / 40) if a in LIEUX else 0}
        for genre, n in combien.items():
            if n and (o := _armateur(s, a, b, genre, connus)):
                r.append({"genre": genre, "a": a, "b": b, "ua": ua, "nombre": n, "proprio": o, "quoi": ", ".join(quoi)})
    return r


def _periode(s, l):
    """(jours de vol, jours à quai). La durée est celle du premier jour du monde : une ligne garde ses horaires."""
    ua = max(0.0003, min(F.COURT, R.distance(s, l["a"], l["b"], s["debut"])))
    return jours(ua), COURTS[l["genre"]][0]


def frequence(s, l):
    """Départs par jour, dans les deux sens."""
    vol, quai = _periode(s, l)
    return 2 * l["nombre"] / (2 * (vol + quai))


def _coque_id(s, l, k):
    cle = f"{l['genre']}-{l['a']}-{l['b']}-{k}"
    return f"c{s.get('remplaces', {}).get(cle, 0)}-{cle}"


def courts(s, m, quand):
    """Les vaisseaux des lignes courtes qui sont entre deux astres à cette date, décrits comme ceux de navires.py. Rien n'est enregistré."""
    from .navires import NOMS, tracer
    pris, r = {n.get("coque") for n in s.get("navires", ())}, []
    for l in lignes(s, m, quand):
        if R.astre_de(s, l["a"]) == R.astre_de(s, l["b"]):
            continue                                                                    # du sol au port de son astre : trop près pour une carte
        vol, quai = _periode(s, l)
        tour = 2 * (vol + quai)
        for k in range(l["nombre"]):
            id_ = _coque_id(s, l, k)
            if id_ in pris or id_ in s.get("coques", {}):
                continue
            n, t = divmod(quand * H.MOIS + _tirage(s["graine"], id_) % 1000 / 1000 * tour, tour)
            retour = t >= vol + quai
            t -= (vol + quai) * retour
            if t >= vol:
                continue
            a, b = (l["b"], l["a"]) if retour else (l["a"], l["b"])
            depart = quand - t / H.MOIS
            arrivee = depart + vol / H.MOIS
            hasard = Random(f"court|{s['graine']}|{id_}|{int(n)}|{retour}")
            dit = COURTS[l["genre"]][2]
            nom = f"{NOMS[_tirage(s['graine'], id_, 'nom') % len(NOMS)]} {2 + _tirage(s['graine'], id_, 'numero') % 98}"
            r.append(tracer(s, {"id": f"{id_}.{int(n)}{'r' if retour else 'a'}", "coque": id_, "nom": nom, "genre": l["genre"], "proprio": l["proprio"], "de": _region(s, a), "vers": _region(s, b), "quais": [a, b],
                      "depart": depart, "arrivee": arrivee, "charge": dit and dit.format(n=hasard.randint(*PLACES.get(l["genre"], (0, 0))), quoi=l["quoi"]), "clandestin": False}))
    return r


def en_route(s, m, quand):
    """Tous les vaisseaux entre deux astres : ceux du registre, puis ceux des lignes courtes."""
    from .navires import en_route as longs
    return longs(s, quand) + courts(s, m, quand)


def coque(s, m, n):
    """La coque de ce voyage. Celle d'une ligne courte est façonnée à la demande, toujours la même, sans entrer au registre."""
    if c := Q.coque(s, n):
        return c
    if not str(n.get("coque", "")).startswith("c"):
        return None
    return Q.faconner(s, m, n["coque"], n["nom"], n["proprio"], n["genre"], n["de"], s["debut"] + 120 * ((m["mois"] - s["debut"]) // 120), trajet=(n["arrivee"] - n["depart"]) * H.MOIS)


def inscrire(s, m, n):
    """Il va lui arriver quelque chose : ce vaisseau entre au registre, avec son voyage."""
    if any(x["id"] == n["id"] for x in s["navires"]):
        return
    c = coque(s, m, n)
    c["lieu"] = None
    s.setdefault("coques", {})[c["id"]] = c
    s["navires"].append({k: x for k, x in n.items() if k not in ("trace", "elans")})


def remplacer(s, id_):
    """Perdu : sa ligne continue avec un autre, qui a son nom et son histoire."""
    if id_.startswith("c"):
        generation, cle = id_[1:].split("-", 1)
        s.setdefault("remplaces", {})[cle] = int(generation) + 1


# --- Qui commande un vaisseau vide ---------------------------------------------------------------
def controle(s, c, n=None):
    """(source, nom de celui qui commande) pour un vaisseau sans équipage ; None s'il y a quelqu'un à bord."""
    if Q.axe(c, "automatisation") < Q.SEUL or c["proprio"] not in s["orgs"]:
        return None
    o, r = c["proprio"], Random(f"controle|{s['graine']}|{c['id']}|{c['proprio']}")
    ia = DO.niveau(s, o, "ia")
    tete = next((x for x in s.get("navires", ()) if n and x["id"] == n.get("avec")), None)
    guide = tete and Q.coque(s, tete)
    reseaux = sorted(x for x in s["orgs"] if org(s, x).genre == "reseau" and x != o)
    notes = {
        "ia": 40 + Q.axe(c, "technique") / 2 - 15 * (0 if ia is None else ia),                # moins on encadre les machines, plus elles décident
        "base": 45, "mere": 90 if guide and Q.axe(guide, "automatisation") < Q.SEUL else 0,
        "detourne": 2 * bool(reseaux) * (12 if c["metier"] == "rodeur" else 1),
    }
    source = r.choices(list(notes), [max(0, x) for x in notes.values()])[0]
    if source == "ia":
        return source, None
    if source == "mere":
        return source, guide["nom"]
    if source == "detourne":
        return source, org(s, r.choice(reseaux)).nom
    siens = sorted(F.lieux(s, o))
    return source, s["habitats"][r.choice(siens)]["nom"] if siens and any(s["habitats"][h].get("secret") for h in siens) and c["metier"] == "rodeur" else f"du port, {OU.get(c['chantier'], c['chantier'])}"


def dire_controle(x):
    source, qui = x
    if source == "base":
        qui = qui if qui.startswith("du port") else de_ville(qui)
    return SOURCES[source].format(de=qui)


def ecoute(s, c, n, oreille):
    """Ce que l'on devine de celui qui commande un vaisseau vide. oreille : de 0 à 100, ce que valent nos appareils contre sa discrétion."""
    vrai = controle(s, c, n)
    if not vrai:
        return None
    marge = oreille - Q.axe(c, "discretion")
    if marge >= 10:
        return f"Personne à bord. Ce qui le commande : {dire_controle(vrai)}."
    if marge >= -25:
        autre = next(k for k in sorted(SOURCES, key=lambda k: H.tirage(s["graine"], c["id"], k)) if k != vrai[0])
        court = {"ia": "une intelligence à bord", "base": "des ordres venus d'une base", "mere": "un vaisseau qui l'accompagne", "detourne": "quelqu'un qui l'a détourné"}
        return "Personne à bord. Ce qui le commande : " + " ou ".join(sorted((court[vrai[0]], court[autre]))) + ". Il faudrait mieux écouter."
    return "Personne à bord, et rien ne dit qui le commande."


# --- Dire ------------------------------------------------------------------------------------------
def nom_quai(s, x):
    """Le nom d'un bout de route. Un lieu caché n'en a pas."""
    if x in LIEUX:
        return x
    if x in s["habitats"]:
        return "un point sans nom" if s["habitats"][x].get("secret") else s["habitats"][x]["nom"]
    port = next((l for l, k in R.CENTRES.items() if k == x), None)
    if port:
        return port
    corps = generer(s["graine"]).get(x)
    return corps.nom if corps else x


def bouts(s, n):
    """(de, vers) tels qu'on les lit : le quai s'il est connu, sinon la région."""
    return tuple(nom_quai(s, x) for x in n["quais"]) if n.get("quais") else (n["de"], n["vers"])


def ecran(s, lieu=None, m=None):
    """Ce qui va et vient."""
    from .navires import GENRES
    dites = ["CE QUI VA ET VIENT. Détail d'un vaisseau : navire NOM, depuis le bord."]
    courtes = [l for l in lignes(s, m) if lieu in (None, _region(s, l["a"]), _region(s, l["b"]))]
    longs = [n for n in s.get("navires", ()) if lieu in (None, n["de"], n["vers"]) and n["genre"] not in ("patrouille", "rodeur") and not n["clandestin"]]
    paires = {}
    for l in courtes:
        paires.setdefault((l["a"], l["b"]), []).append(l)
    dites.append(f"LIGNES COURTES : {sum(frequence(s, l) for l in courtes):.0f} départs par jour")
    for (a, b), ls in sorted(paires.items(), key=lambda x: (-sum(frequence(s, l) for l in x[1]), x[0]))[:None if lieu else 12]:
        dites.append(f"  {nom_quai(s, a)} et {nom_quai(s, b)} : " + ", ".join(f"{GENRES[l['genre']]} ({_rythme(frequence(s, l))})" for l in ls) + ("" if _ouverte(s, m, a, b) else ". Les voyageurs ne passent plus") + ".")
    dites.append(f"LONGUES ROUTES : {len(longs)} vaisseaux déclarés")
    for n in sorted(longs, key=lambda n: (n["arrivee"], n["id"]))[:20 if lieu else 12]:
        de, vers = bouts(s, n)
        suite = [x for x in groupe(s, n) if x is not n]
        garde = sum(x["genre"] == "patrouille" for x in suite)
        dites.append(f"  {n['nom']}, {GENRES[n['genre']]} : {de} vers {vers}, {n['charge'] or 'rien de déclaré'}, attendu en {H.date(int(n['arrivee']))}" + (f", en convoi de {len(suite) - garde + 1}" if len(suite) > garde else "") + (f", {garde} vaisseau{'x' if garde > 1 else ''} d'escorte" if garde else "") + ".")
    return "\n".join(dites)


def _rythme(f):
    return f"{f:.0f} par jour" if f >= 1.5 else "un par jour" if f > 0.6 else f"un tous les {max(2, 1 / f):.0f} jours"
