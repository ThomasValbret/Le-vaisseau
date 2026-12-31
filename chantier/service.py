"""Qui travaille combien, et ce qu'il en reste : quarts, repos, loisirs, promiscuité, et le sexisme de quelques-uns.

On ne règle pas l'horaire de chacun. L'effectif d'un service dit déjà le quart possible : seul, 1x12 ; à deux, 2x12 ;
à trois, 3x8 ; à quatre et plus, 4x8 si le travail le permet. Quand il manque du monde, l'officier fait tenir les postes
quand même et prend les heures sur les loisirs, puis sur le sommeil, sans rien demander. Sauf s'il est paresseux,
indiscipliné, ou en froid avec vous : alors des postes restent vides, et il ne vous le dit pas.

Le capitaine peut ménager ou pousser un service, prêter quelqu'un à un autre, donner relâche, ranger les dortoirs, ou
descendre travailler (voir presence.py). Rien n'est gratuit.

Tout tient dans c.vie["service"], et le prêt dans la fiche de chacun.
"""
from . import detours as DT
from . import contenu as C
from . import histoire as H
from . import infirmerie as INF
from . import personnes as PE
from . import vie as V
from .vaisseau import Interdit

CONSIGNES = {"normal": "Sans consigne", "menager": "Ménager ses hommes", "pousser": "Les faire travailler plus"}
# Un poste que quelqu'un doit tenir à toute heure, et ce que l'on dit quand il reste vide.
POSTES = {"navigation": "la passerelle", "machines": "le réacteur", "transmissions": "la radio"}
DORTOIRS = {"service": "Par service", "affinites": "Par affinités", "separes": "Femmes et hommes séparés"}
PLAFOND = 14             # heures de service par jour que nul ne dépasse
LONGUE = 11              # au-delà, le service mord sur le sommeil
VIE = 2                  # repas et toilette, en heures
RELACHE, ENTRE_RELACHES = 4, 20   # heures travaillées ce jour-là, et jours avant d'en redonner une
FROID = 350              # confiance sous laquelle un officier vous laisse découvrir les choses seul
SEXISTES = {"homme": 16, "femme": 5}   # pour cent du bord
PARLE = 400              # confiance à partir de laquelle on vient se plaindre à vous


def _neuf():
    return {"plus": {}, "consignes": {}, "dortoirs": "service", "relache": -ENTRE_RELACHES, "tus": [], "plaintes": []}


def etat(c):
    return c.vie.setdefault("service", _neuf())


def _lu(c):
    """Le même, pour les écrans : regarder ne crée rien."""
    return c.vie.get("service") or _neuf()


# --- Les heures ----------------------------------------------------------------------------------
def service_de(c, nom):
    """Le service où cette personne travaille : le sien, ou celui auquel on l'a prêtée."""
    f = c.equipage[nom]
    return f.get("prete") or f["specialite"]


def heures(c, nom):
    """Heures de service de cette personne, aujourd'hui."""
    base, e = V.RYTHMES[c.vie["rythme"]], _lu(c)
    from . import protection_personnes as PP, familles as FAM
    if FAM.travail(c,nom):return 0
    if PP.repos_protection(c,nom):return min(base,RELACHE)
    if nom not in c.equipage:
        return base
    if c.mission and c.jour == e["relache"]:
        return RELACHE
    return max(RELACHE, min(PLAFOND, base + e["plus"].get(service_de(c, nom), 0))) if c.mission else base


def sommeil(h):
    """Ce qu'il reste pour dormir quand on travaille h heures."""
    return 8 - max(0, h - LONGUE) * 2 / 3


def loisirs(h):
    return max(0, 24 - VIE - h - sommeil(h))


def presents(c, s):
    """Ceux qui peuvent travailler dans ce service, prêtés compris."""
    return [n for n in c.equipage if service_de(c, n) == s and not INF.malade(c, n)]


def quart(n, h):
    """Le nom du roulement, comme on le dit à bord."""
    return f"{min(4, n)}x{8 if h <= 10 else 12}" if n else "personne"


def equipes(c, s):
    """Combien d'équipes se relaient vraiment. Minute par minute, des gens levés à la même heure n'en font qu'une."""
    from . import quarts as Q
    noms = presents(c, s)
    if not Q.actif(c) or not c.mission:
        return len(noms)
    return len({c.vie["quarts"]["gens"][n]["quart"] for n in noms if n in c.vie["quarts"]["gens"]}) or len(noms)


def chef(c, s):
    """Qui répartit le travail de ce service : l'officier, le sous-officier, ou le second à défaut."""
    from . import commandement as COM
    if s in V.CHEFS:
        d = COM.domaine(c, s)
        if d["officier"] or d["sous_officier"]:
            return d["officier"] or d["sous_officier"]
    second = c.postes.get("second")
    return second if second in c.equipage and not INF.malade(c, second) else None


def attitude(c, nom):
    """« tient » les postes quoi qu'il en coûte, « protege » d'abord ses hommes, ou « laisse » aller."""
    f = PE.de(c, nom)
    if {"paresseux", "indiscipline"} & {*f["traits"]} or f["confiance"] < FROID or "felon" in f["traits"] and f["confiance"] < 500:
        return "laisse"
    return "protege" if "protecteur" in f["traits"] else "tient"


def _bilan(c):
    """{service: (heures demandées, heures utiles pour une heure de tous)}, puis la part du travail que personne ne peut prendre."""
    besoin, rend, base = {}, {}, V.RYTHMES[c.vie["rythme"]]
    for k, x in V.besoins(c).items():
        if V.priorite(c, k):
            besoin[V.TACHES[k]["service"]] = besoin.get(V.TACHES[k]["service"], 0) + x
    for s, r in V.rendements(c).values():
        rend[s] = rend.get(s, 0) + r
    manque = {s: max(0, x - base * rend.get(s, 0)) for s, x in besoin.items()}
    aide = 0.6 * sum(max(0, base * r - besoin.get(s, 0)) for s, r in rend.items())  # les autres services donnent un coup de main
    total = sum(manque.values())
    part = max(0, total - aide) / total if total else 0
    return besoin, rend, {s: x * part for s, x in manque.items()}, aide - total


def manque(c, s):
    """Vrai quand ce service n'a pas assez de bras aujourd'hui. Tout le bord le voit."""
    n = len(presents(c, s))
    if not n or _lu(c)["plus"].get(s, 0) >= 1:
        return True
    return _bilan(c)[2].get(s, 0) > 1 or any(V.TACHES[k]["service"] == s and x >= 25 for k, x in c.vie["retards"].items())


def repartir(c):
    """Chaque service fixe ses heures pour demain. C'est ici que le manque d'hommes se paie, sans que personne l'ait ordonné."""
    e, base = etat(c), V.RYTHMES[c.vie["rythme"]]
    besoin, rend, manques, reserve = _bilan(c)
    plus = {}
    for s, r in sorted(rend.items()):
        n, ordre, qui = len(presents(c, s)), e["consignes"].get(s, "normal"), chef(c, s)
        if ordre == "menager":
            h = min(base, 6 if n >= 4 else 8)
        else:
            tenir = max(base, base + manques.get(s, 0) / max(0.1, r), min(12, 24 / n) if s in POSTES else 0)
            facon = attitude(c, qui) if qui else "laisse"
            if ordre == "pousser":  # un officier qui vous laisse tomber le fait aussi pour cet ordre-là
                h = base + 1 if qui and facon == "laisse" else max(base + 2, tenir)
            else:
                h = {"tient": tenir, "protege": min(max(10, base), tenir), "laisse": base}[facon]
                if facon != "laisse" and h == base > 6 and n >= 4 and besoin.get(s, 0) <= 6 * r and reserve > 0.7 * (base - 6) * r and not any(V.TACHES[k]["service"] == s and x >= 25 for k, x in c.vie["retards"].items()):
                    h = 6   # assez de monde pour quatre équipes
        if ecart := round(min(PLAFOND, h) - base, 1):
            plus[s] = ecart
    e["plus"] = plus
    _placer(c)


def _placer(c):
    """Minute par minute, l'officier décale aussi les levers pour que ses postes ne soient jamais seuls ensemble."""
    from . import quarts as Q
    if not Q.actif(c):
        return
    gens = c.vie["quarts"]["gens"]
    for s in POSTES:
        noms, qui = sorted(n for n in presents(c, s) if n in gens), chef(c, s)
        if len(noms) < 2 or not qui or attitude(c, qui) == "laisse":
            continue
        avant, vide = {n: gens[n]["quart"] for n in noms}, vides(c, s)
        roulement = {2: ("matin", "veille"), 3: ("matin", "soir", "nuit")}.get(len(noms), ("matin", "midi", "veille", "nuit"))
        for i, n in enumerate(x for x in noms if not gens[x].get("fixe")):
            gens[n]["quart"] = roulement[i % len(roulement)]
        if vides(c, s) >= vide:
            for n, q in avant.items():
                gens[n]["quart"] = q


def vides(c, s):
    """Heures par jour où personne de ce service n'est à son poste."""
    from . import quarts as Q
    noms = presents(c, s)
    if Q.actif(c):
        gens, tenues = c.vie["quarts"]["gens"], set()
        for n in noms:
            if n in gens:
                debut = Q.QUARTS[gens[n]["quart"]] // 30 + 1
                tenues |= {(debut + i) % 48 for i in range(round(2 * heures(c, n)) + 1)}
        return (48 - len(tenues)) / 2
    return max(0, 24 - sum(heures(c, n) for n in noms))


def tenue(c, s):
    """De 0 à 1 : la part du jour où le poste est tenu."""
    return 1 - vides(c, s) / 24


def surcroit(c):
    """Ce que les heures en plus ajoutent chaque jour à la fatigue du bord."""
    base = V.RYTHMES[c.vie["rythme"]]
    return sum(heures(c, n) - base for n in c.equipage) / max(1, len(c.equipage)) / 2


# --- La place et le temps libre ------------------------------------------------------------------
def promiscuite(c):
    """De 0 à 100 : les uns sur les autres. 50 quand chacun a tout juste sa couchette."""
    n, v = c.personnes(), c.vaisseau
    sol = sum(1 for d in v.cases.values() if d["structure"] and C.TUILES[d["structure"]["type"]].get("passage"))
    return max(0, min(100, 70 * min(2, n / max(1, v.somme("couchages"))) + 30 * min(2, 8 * n / max(1, sol)) - 50))


def agrement(c):
    """De 0 à 1 : ce que le bord offre à qui a du temps : un endroit où se retrouver, une salle de repos, du vert, un établi, un coin à soi."""
    v, n = c.vaisseau, max(1, c.personnes())
    return min(1, 0.45 * min(1, v.somme("reunit") / n) + 0.25 * min(1, v.somme("loisir") / n) + 0.2 * bool(v.nombre("serre")) + 0.15 * bool(v.nombre("atelier")) + 0.2 * min(1, v.somme("intimite") / n))


def compagnie(c, s):
    """De -1 à 1 : comment on s'entend dans ce service, donc avec qui l'on passe ses heures libres."""
    noms = presents(c, s)
    liens = [c.vie["liens"].get(V._cle(a, b), 0) for i, a in enumerate(noms) for b in noms[:i]]
    return sum(liens) / len(liens) / 100 if liens else 0


def ennui(c):
    """Le manque de loisirs commun à tout le bord, avant ce que chaque service y ajoute."""
    mois = c.mission["jours"] / 30 if c.mission else 0
    return 30 - 25 * agrement(c) + min(15, 1.5 * mois)


def ajouts(c, s):
    """{besoin: ce que ce service ressent en plus} : ses heures, sa compagnie, et la place qu'on lui laisse."""
    noms = presents(c, s)
    h = heures(c, noms[0]) if noms else V.RYTHMES[c.vie["rythme"]]
    d, serre = _lu(c)["dortoirs"], promiscuite(c) - 50
    return {"loisirs": 9 * (6 - loisirs(h)) - 10 * compagnie(c, s), "repos": 12 * (8 - sommeil(h)) + max(0, serre) / 5,
            "intimite": 0.4 * serre - 5 * (d == "affinites"), "compagnie": -5 * (d == "affinites") + 8 * (d == "separes")}


def tension(c):
    """Ce que le manque de place ajoute aux frottements entre deux personnes."""
    return (promiscuite(c) - 50) / 4


# --- Le sexisme de quelques-uns --------------------------------------------------------------------
def sexiste(c, nom):
    """Une façon d'être de quelques-uns, surtout des hommes. Elle ne dit rien de ce que valent les autres."""
    return PE._t(c, nom, "sexisme") % 100 < SEXISTES[PE.de(c, nom)["genre"]]


def _bouger(c, nom, points):
    if nom in c.equipage:
        c.equipage[nom]["confiance"] = min(1000, max(0, c.equipage[nom]["confiance"] + points))


def _incidents(c):
    e, n = etat(c), len(c.equipage)
    genre = {x: PE.de(c, x)["genre"] for x in c.equipage}
    for a in sorted(c.equipage):
        autres = sorted(x for x in genre if genre[x] != genre[a])
        if not sexiste(c, a) or INF.malade(c, a) or not autres:
            continue
        f, chef_ = c.equipage[a], a in c.postes.values()
        chance = (4 + 10 * (n - len(autres)) / n + 6 * chef_) * (1.5 - c.vie.get("discipline", 50) / 100)  # plus on est entre soi, plus on se permet
        chance *= (0.4 if e["dortoirs"] == "separes" else 1) * (0.3 if c.jour - f.get("puni", -999) < 360 else 1)
        from . import protection_personnes as PP
        if PP.lire(c).get("prevention"):chance*=.6
        t = PE._t(c, a, "sexisme", c.jour)
        if t % 1000 >= 10 * chance:
            continue
        proches = [x for x in autres if service_de(c, x) == service_de(c, a)] or autres
        v = proches[t // 1000 % len(proches)]
        parle = c.equipage[v]["confiance"] >= PARLE or any({"courageux", "protecteur"} & {*PE.de(c, x)["traits"]} and c.equipage[x]["confiance"] >= PARLE for x in presents(c, service_de(c, v)) if x != a)
        _bouger(c, v, -40 if chef_ else -25)
        cle = V._cle(a, v)
        c.vie["liens"][cle] = max(-100, c.vie["liens"].get(cle, 0) - 15)
        fait = {"nom": a, "victime": v, "jour": c.jour}
        from . import protection_personnes as PP
        PP.reprendre_service(c,fait)
        if parle:
            _signaler(c, fait)
        else:
            e["tus"].append(fait)


def _signaler(c, fait):
    a, v = fait["nom"], fait["victime"]
    femme = PE.de(c, v)["genre"] == "femme"
    texte = f"{a} a rabaissé {v} devant les autres, parce que c'est {'une femme' if femme else 'un homme'}"
    from . import protection_personnes as PP
    PP.reprendre_service(c,fait,communique=True)
    PE.manquements(c).append({"nom": a, "sorte": "sexisme", "texte": texte, "jour": c.jour, "victime": v,"protection_id":fait.get("protection_id")})
    etat(c)["plaintes"].append({**fait, "jour": c.jour})
    c.noter(texte + ". On attend de voir ce que vous ferez.")


def confier(c, nom):
    """Ce que quelqu'un n'osait pas dire, s'il se sent enfin écouté. None s'il n'a rien à dire."""
    tus = _lu(c)["tus"]
    fait = next((t for t in tus if t["victime"] == nom and t["nom"] in c.equipage), None)
    if not fait or c.equipage[nom]["confiance"] < PARLE // 2:
        return None
    etat(c)["tus"].remove(fait)
    _signaler(c, fait)
    texte = f"{nom} hésite, puis raconte. {fait['nom']} s'en est pris à sa personne, et pas à son travail."
    from . import temoignages as TEM
    TEM.recevoir_document_prive(c, "confidences", nom, "plainte_confiee",
                               texte, nom, "entretien individuel")
    return texte


def repare(c, faute):
    """Une faute vient d'être punie ou jugée : sa victime le voit."""
    v, e = faute.get("victime"), _lu(c)
    if v:
        from . import protection_personnes as PP
        PP.repare_service(c,faute)
        _bouger(c, v, 45)
        e["plaintes"] = [p for p in e["plaintes"] if (p["nom"], p["victime"]) != (faute["nom"], v)]


def mois(c):
    e = etat(c)
    restent = []
    for p in e["plaintes"]:
        if p["nom"] not in c.equipage or p["victime"] not in c.equipage:
            _bouger(c, p["victime"], 20)   # l'un des deux est parti
            continue
        if c.jour - p["jour"] <= PE.OUBLI:
            restent.append(p)
            continue
        genre = PE.de(c, p["victime"])["genre"]  # rien n'a été fait
        _bouger(c, p["victime"], -40)
        for n in c.equipage:
            if n != p["victime"] and n != p["nom"] and PE.de(c, n)["genre"] == genre:
                _bouger(c, n, -10)
        c.noter(f"{p['victime']} ne vous parle plus que du service. Vous n'aviez rien fait.")
    e["plaintes"] = restent
    e["tus"] = [t for t in e["tus"] if t["nom"] in c.equipage and t["victime"] in c.equipage and c.jour - t["jour"] <= 360]
    for s, ordre in e["consignes"].items():
        if ordre == "pousser":
            for n in presents(c, s):
                _bouger(c, n, -4 - 8 * ("paresseux" in PE.de(c, n)["traits"]) + 4 * ("travailleur" in PE.de(c, n)["traits"]))
    _incidents(c)


# --- Chaque jour ---------------------------------------------------------------------------------
def jour(c):
    if not c.mission:
        if "service" in c.vie:
            etat(c)["plus"] = {}
        return
    for s, lieu in POSTES.items():
        vide = vides(c, s)
        t = H.tirage(c.graine, "poste vide", c.jour, s)
        if t % 2400 >= vide:
            continue
        if s == "machines":
            cibles = sorted(p for p, x in c.vaisseau.tuiles() if x["type"] in ("reacteur", "reacteur_fission", "moteur", "moteur_ionique", "moteur_magnetoplasma"))
            if not cibles:
                continue
            tuile = c.vaisseau.dessus(cibles[t // 2400 % len(cibles)])
            tuile["etat"] = max(0, tuile["etat"] - 100)
            c.noter(f"Il n'y avait personne devant {lieu} à cette heure-là. L'alarme a sonné longtemps : {C.TUILES[tuile['type']]['nom'].lower()} abîmé.")
        elif s == "navigation":
            cout = DT.retarder(c, 1)
            c.noter(f"Il n'y avait personne à {lieu}. Une dérive a duré des heures" + (f". {cout}" if cout else ", et coûte un jour."))
        elif t // 2400 % 2 and c.onu:
            c.relations["ONU"] -= 1
            c.noter(f"Il n'y avait personne à {lieu}. L'ONU a appelé trois fois.")
    repartir(c)


# --- Les leviers du capitaine ----------------------------------------------------------------------
def consigner(c, s, ordre):
    """Demander à un service de souffler, ou d'en faire plus. L'officier transmet, à sa façon."""
    if s not in C.SPECIALITES or not presents(c, s):
        raise Interdit("Personne à bord ne travaille dans ce service.")
    if ordre not in CONSIGNES:
        raise Interdit("Consignes : " + ", ".join(CONSIGNES) + ".")
    e = etat(c)
    if e["consignes"].get(s, "normal") == ordre:
        return "C'est déjà la consigne."
    e["consignes"].pop(s, None)
    if ordre != "normal":
        e["consignes"][s] = ordre
    qui = chef(c, s)
    if ordre == "pousser":
        for n in presents(c, s):
            _bouger(c, n, -10 + 10 * ("travailleur" in PE.de(c, n)["traits"]) - 10 * ("paresseux" in PE.de(c, n)["traits"]))
        if qui and "protecteur" in PE.de(c, qui)["traits"]:
            _bouger(c, qui, -15)
    if c.mission:
        repartir(c)
    voix = f"{qui} transmet" if qui else "Vous l'annoncez vous-même"
    return f"{voix} : {CONSIGNES[ordre][0].lower() + CONSIGNES[ordre][1:]}."


def preter(c, nom, s):
    """Envoyer quelqu'un travailler dans un autre service, ou l'en faire revenir (s vaut None, ou son propre service)."""
    nom = c._personne(nom)
    f = c.equipage[nom]
    if s in (None, "", f["specialite"]):
        if not f.pop("prete", None):
            raise Interdit(f"{nom} travaille déjà dans son service.")
        texte = f"{nom} reprend sa place."
    else:
        if s not in C.SPECIALITES:
            raise Interdit("Services : " + ", ".join(C.SPECIALITES) + ".")
        if nom in c.postes.values():
            raise Interdit(f"{nom} tient un poste d'officier. Retirez-le d'abord.")
        if f.get("prete") == s:
            raise Interdit(f"{nom} y travaille déjà.")
        utile = manque(c, s)
        f["prete"] = s
        if not utile:   # personne ne comprend ce qu'il va y faire
            _bouger(c, nom, -15)
        texte = f"{nom} part travailler ailleurs : {H.maj(s)}. " + ("On lui fait de la place, vite." if utile else "On s'y demande pourquoi.")
    if c.mission:
        repartir(c)
    return texte


def relacher(c):
    """Un jour presque sans service. Les postes se tiennent à tour de rôle, le reste attend."""
    from . import besoins as B
    from . import quarts as Q
    e = etat(c)
    if not c.mission:
        raise Interdit("À quai, chacun a déjà sa soirée.")
    if c.jour - e["relache"] < ENTRE_RELACHES:
        raise Interdit(f"La dernière relâche est trop proche. Il faut {ENTRE_RELACHES} jours entre deux.")
    e["relache"] = c.jour + (not Q.actif(c))
    c.vie["fatigue"] = max(0, c.vie["fatigue"] - 3)
    m = B._etat(c)
    m["manques"] = {s: {**x, **{k: max(0, x[k] - 25) for k in ("loisirs", "compagnie")}} for s, x in B.manques(c).items()}
    V._confiance(c, c.equipage, 5)
    c.noter("Jour de relâche. Quelqu'un a retrouvé des cartes, et l'on entend rire jusqu'à la soute.")
    return c.journal[-1][1]


def loger(c, facon):
    if facon not in DORTOIRS:
        raise Interdit("Couchages : " + ", ".join(DORTOIRS) + ".")
    e = etat(c)
    if e["dortoirs"] == facon:
        return "C'est déjà ainsi."
    e["dortoirs"] = facon
    c.vie["fatigue"] = min(100, c.vie["fatigue"] + 3)   # on déménage tout un soir
    if facon == "separes":   # un couple se retrouve chacun de son côté
        for paire in (c.vie.get("besoins") or {}).get("couples", ()):
            for n in paire:
                _bouger(c, n, -20)
    c.noter({"service": "On dort de nouveau avec ceux de son quart.", "affinites": "Chacun choisit ses voisins de couchette. Certains n'ont pas été choisis.",
             "separes": "Les femmes d'un côté, les hommes de l'autre. Certains respirent, d'autres trouvent cela d'un autre siècle."}[facon])
    if facon == "affinites":
        for n in c.equipage:
            if all(c.vie["liens"].get(V._cle(n, x), 0) <= 0 for x in c.equipage if x != n):
                _bouger(c, n, -15)
    return c.journal[-1][1]


# --- Ce que l'on montre ----------------------------------------------------------------------------
def _mot(x):
    return "aucun" if x < 1 else f"{x:.0f} h"


def vue(c):
    """L'horaire de chaque service, tel qu'il est affiché dans la coursive. Regarder ne change rien."""
    from . import presence as PR
    e, r = _lu(c), []
    for s in C.SPECIALITES:
        noms = presents(c, s)
        if not noms:
            continue
        h, qui = heures(c, noms[0]), chef(c, s)
        vide = vides(c, s) if s in POSTES and c.mission else 0
        r.append({"service": s, "noms": noms, "chef": qui, "quart": quart(equipes(c, s), h), "heures": round(h, 1), "sommeil": round(sommeil(h), 1), "loisirs": round(loisirs(h), 1), "consigne": e["consignes"].get(s, "normal"),
                  "vide": f"{H.maj(POSTES[s])} reste sans personne {vide:.0f} h par jour." if vide >= 2.5 else None, "manque": bool(c.mission) and manque(c, s), "avec_vous": PR.ou(c) == s})
    genres = [PE.de(c, n)["genre"] for n in sorted(c.equipage)] if all("genre" in f for f in c.equipage.values()) else []
    p = promiscuite(c)
    return {"services": r, "consignes": CONSIGNES, "dortoirs": DORTOIRS, "dortoir": e["dortoirs"], "relache": bool(c.mission) and c.jour - e["relache"] >= ENTRE_RELACHES, "femmes": genres.count("femme"), "hommes": genres.count("homme"),
            "place": "On a de la place." if p < 30 else "Chacun a sa couchette, sans plus." if p < 60 else "On vit les uns sur les autres." if p < 85 else "On se marche dessus, on dort à tour de rôle."}


def personne(c, nom):
    """Dans le dossier : où cette personne travaille, et si l'on peut l'envoyer ailleurs."""
    f = c.equipage[nom]
    return {"prete": f.get("prete"), "pretable": nom not in c.postes.values()}


AIDE = """
SERVICE   service                             quarts, repos, loisirs et postes vides
          consigne SERVICE normal|menager|pousser
          preter NOM SERVICE | rappeler NOM   envoyer quelqu'un travailler ailleurs
          rejoindre SERVICE | passerelle      travailler vous-même avec eux, puis revenir
          relache                             un jour presque sans service
          dortoirs service|affinites|separes"""


def ecran(c):
    v = vue(c)
    lignes = [f"  {s['service']:14} {len(s['noms']):2} pers.  {s['quart']:5} {s['heures']:4.1f} h de service, {s['sommeil']:.1f} h de sommeil, {s['loisirs']:.1f} h à soi" + (f"  [{s['consigne']}]" if s["consigne"] != "normal" else "")
              + ("  manque de bras" if s["manque"] else "") + (f"  {s['vide']}" if s["vide"] else "") for s in v["services"]]
    return "\n".join([f"{v['femmes']} femmes, {v['hommes']} hommes. {v['place']} Couchages : {DORTOIRS[v['dortoir']].lower()}.", *lignes])


def agir(c, d):
    """Une demande de la page. Rend ce qu'il faut dire, ou None si elle n'est pas d'ici."""
    from . import presence as PR
    quoi = d["faire"]
    if quoi == "consigne":
        return consigner(c, d.get("service"), d.get("consigne"))
    if quoi == "preter":
        return preter(c, d.get("nom", ""), d.get("service"))
    if quoi == "relache":
        return relacher(c)
    if quoi == "dortoirs":
        return loger(c, d.get("dortoirs"))
    if quoi == "rejoindre":
        return PR.rejoindre(c, d.get("service"))
    if quoi == "passerelle":
        return PR.revenir(c)
    return None


def commande(c, cmd, args):
    if cmd == "service" and not args:
        return ecran(c)
    if cmd in ("relache", "passerelle") and not args:
        return agir(c, {"faire": cmd})
    exemples = {"consigne": (2, "consigne machines menager"), "preter": (2, "preter Jun intendance"), "rappeler": (1, "rappeler Jun"), "rejoindre": (1, "rejoindre machines"), "dortoirs": (1, "dortoirs affinites")}
    if cmd not in exemples:
        return None
    n, exemple = exemples[cmd]
    if len(args) < n:
        raise Interdit(f"Exemple : {exemple}.")
    if cmd == "consigne":
        return agir(c, {"faire": cmd, "service": args[0], "consigne": args[1]})
    if cmd == "preter":
        return agir(c, {"faire": cmd, "nom": " ".join(args[:-1]), "service": args[-1]})
    if cmd == "rappeler":
        return agir(c, {"faire": "preter", "nom": " ".join(args), "service": None})
    return agir(c, {"faire": cmd, "service": args[0], "dortoirs": args[0]})
