"""Avant un combat : ceux qui passent près de nous nous remarquent, nous reconnaissent, décident, et viennent, ou non.

Il n'y a qu'un espace. Un combat commence quand quelqu'un tire, et celui qui tire était déjà quelque part. Chaque jour de route, dans l'ordre :

1. remarquer : un vaisseau abrégé (societe/coques.py) a une zone passive, une zone active et une finesse, voir societe/guet.py ;
2. reconnaître : un écho n'est pas un nom. Notre transpondeur le donne ; sans lui, il faut approcher ou être savant ;
3. décider : il lui faut une raison, voir motifs.py. S'il ne sait pas qui nous sommes, c'est la politique des siens qui parle. Tant qu'il n'a rien décidé, il reste abrégé ;
4. être dessiné : alors seulement on regarde ses tuiles, ses moteurs, ses ergols et ses missiles, pour savoir ce qu'il peut faire ;
5. attaquer comme il le peut : tirer de loin, venir couper notre route, ou renoncer.

Celui qui vient change vraiment de route, et la carte le montre à qui le voit. S'il nous joint sans être vu, nous l'apprenons par ses missiles.
Ce que nous pouvons y faire : ne plus nous annoncer, éclairer autour de nous, changer d'élan, ou tirer les premiers (tirs.py).
"""
from math import dist, inf, log
from random import Random

from societe import coques as Q
from societe import guet as G
from societe import navires as N
from societe import orbites as R
from societe import trafic
from societe.catalogue import FACTION, org

from . import carte as CA
from . import contenu as C
from . import detours as DT
from . import escortes as EC
from . import histoire as H
from . import identite as ID
from . import motifs as MO
from . import propulsions as PR
from . import tirs as TI
from . import tirs_recus as TR
from .transferts import joindre
from .vaisseau import Interdit

PRESENCES = {"annonce": "transpondeur ouvert, comme la loi le veut", "silence": "transpondeur coupé, radiateurs tournés, aucun émetteur", "eclaire": "transpondeur ouvert, radar en balayage"}
OUBLI = 6                # jours sans nous revoir après lesquels il ne sait plus où nous sommes
RENONCE = 12             # jours avant qu'il refasse le calcul, s'il n'avait pas de quoi nous joindre
PART = 0.25              # part de ses ergols qu'il accepte d'y perdre : il doit encore rentrer
PLUS_TOT, PLUS_TARD = 0.5, 30.0      # jours d'une interception
PRES = 60_000.0          # km : où commence un combat, voir vaisseau/espace.py
SURPRISE = 25_000.0      # km : où il ouvre le feu si nous n'avons rien vu
VITESSES = (4.0, 40.0)   # km/s : plus lent, il aurait attendu ; plus vite, on se croise sans se toucher
SOUPCON = 0.15           # chance par jour qu'une patrouille interpelle un vaisseau qui ne dit pas son nom
GARDEE = 0.4             # ce que chaque vaisseau à nos côtés laisse de l'envie de nous prendre quelque chose
FUITE = 0.25             # part d'un réservoir que l'on brûle au plus pour lui échapper


AIDE = """\
APPROCHES approches                           qui nous entoure, qui vient, et ce que nous montrons
          approches annonce                   transpondeur ouvert : tous savent où nous sommes
          approches silence                   transpondeur coupé, radiateurs tournés : on nous voit de moins loin, et les patrouilles s'en offusquent
          approches eclaire                   radar en balayage : nous voyons ce qui se cache, et l'on nous entend de plus loin
          approches fuir NAVIRE               changer d'élan pour qu'il ne puisse plus nous joindre"""


# --- Ce que nous montrons, et ce que nous voyons ------------------------------------------------------------
def presence(c):
    """Un pirate et un vaisseau sans pavillon n'annoncent rien, quoi qu'ils fassent d'autre."""
    p = c.vie.get("presence", "annonce")
    return "silence" if p == "annonce" and c.allegeance["statut"] in ("pirate", "libre") else p


def annonce(c):
    """Notre transpondeur dit-il où nous sommes ?"""
    return presence(c) != "silence" and c.allegeance["statut"] not in ("pirate", "libre")


def _pousse(c):
    if vol := DT.en_vol(c) and DT.position(c):
        return vol["phase"] not in ("moteurs coupés", "sur l'erre")
    plan = (c.mission or {}).get("plan")
    return not plan or "vol" not in plan or PR.situer(plan, min(c.mission["jours"], plan["jours"]))["acceleration"] > 0


def _montre(c):
    p = presence(c)
    return G.montre(_pousse(c), p == "eclaire", p == "silence", [k for k in ("coque_peinte",) if k in c.vaisseau.effets], TI.connues_a_bord(c.bord))


def nos_zones(c):
    return G.zones(c.vaisseau.nombre("capteur"), presence(c) == "eclaire")


def _nous(c, dans=0.0):
    return CA.notre_position(c, dans)


def _lui(c, n, dans=0.0):
    return CA.situer(c, n, R.mois_du_jour(c.societe, c.jour + dans))


def _hasard(c, q, quoi):
    return Random(f"{c.graine}|approche|{q['id']}|{c.jour}|{quoi}").random()


def visible(c, n):
    """Nos capteurs le tiennent-ils ? La même loi que pour lui."""
    q = Q.coque(c.societe, n)
    return dist(_nous(c), _lui(c, n)) <= G.porte(nos_zones(c), G.montre_de(q) if q else (1.0, 1.0))


# --- Lui : remarquer, reconnaître ---------------------------------------------------------------------------
def echos(c):
    """{coque: {vu, su}} : le dernier jour où elle nous a vus, et celui où elle a compris qui nous sommes."""
    return c.vie.setdefault("echos", {})


def remarquer(c, n, q, montre):
    """Nous voit-il aujourd'hui, et sait-il qui il voit ? Rend son écho, ou None s'il ne sait rien de nous."""
    e, d, portee = echos(c).get(q["id"]), dist(_nous(c), _lui(c, n)), G.porte(G.zones_de(q), montre)
    if annonce(c):
        echos(c)[q["id"]] = {"vu": c.jour, "su": (e and e["su"]) or c.jour}
    elif d <= portee and _hasard(c, q, "vu") < G.finesse(q):
        su = (e and e["su"]) or (_hasard(c, q, "su") < G.discernement(q, d / portee) and c.jour) or None
        echos(c)[q["id"]] = {"vu": c.jour, "su": su}
    elif e and c.jour - e["vu"] > OUBLI:
        del echos(c)[q["id"]]
    return echos(c).get(q["id"])


# --- Lui, dessiné : ce que ses moteurs permettent -----------------------------------------------------------
def moteurs(v):
    """[(m/s², km/s)] : ce que donne chacun de ses moteurs, et l'élan que valent ses réservoirs."""
    m, pleins, r = v.bilan()["masse"], v.carburants(), []
    for k in sorted({t["type"] for _, t in v.tuiles()}):
        t = C.TUILES[k]
        champ = "poussee" if "poussee" in t else "jet"
        gaz = pleins.get(t.get("carburant"), 0)
        if t.get(champ) and t.get("ejection") and 0 < gaz < m:
            r.append((t[champ] * v.nombre(k) * v.facteur(k, champ) / m, t["ejection"] * v.facteur(k, "ejection") * log(m / (m - gaz))))
    return r


def pouvoir(machines, jours):
    """km/s qu'il peut ajouter pour être quelque part dans tant de jours. Une poussée étalée sur tout le trajet n'en vaut que la moitié au départ."""
    return max((min(PART * dv, a * jours * TI.JOUR / 2000) for a, dv in machines), default=0.0)


def _but(c):
    vol = DT.en_vol(c) and DT.position(c)
    return (lambda jour: CA._sur_la_route(c, vol, jour)) if vol else (lambda jour: CA.notre_position(c, jour - c.jour))


def _fin(c, n):
    """Le dernier jour où il peut nous joindre : après, l'un des deux est au port."""
    return min(c.jour + c.mission["duree"] - c.mission["jours"], R.jour_du_mois(c.societe, n["arrivee"])) - 1


def couper(c, n, v, fuite=0.0):
    """Le plus tôt qu'il puisse couper notre route : {jours, prix, marge, depart, vitesse}, ou None. fuite : l'élan que nous avons pris depuis, en km/s."""
    (p, u), ou, jours, fin, machines = TI.cible(c, n, c.jour), _but(c), PLUS_TOT, min(PLUS_TARD, _fin(c, n) - c.jour), moteurs(v)
    while jours <= fin:
        la = TI._m(ou(c.jour + jours))
        x = joindre(p, la, jours * TI.JOUR, (0.0, 0.0, 1.0))
        if x:
            prix, peut = dist(x[0], u) / 1000 + fuite, pouvoir(machines, jours)
            if prix <= peut:
                notre = TI._elan(lambda d: ou(c.jour + jours + d))
                return {"jours": jours, "prix": prix, "marge": peut - prix, "depart": x[0], "place": p, "vitesse": dist(x[1], notre) / 1000}
        jours *= 1.2
    return None


# --- Il décide ----------------------------------------------------------------------------------------------
def poursuite(c):
    return c.vie.get("poursuite")


def _novice(c):
    return not c.acte and not c.courriers


def prevue(m):
    """L'histoire de ce voyage contient déjà son combat : personne ne vient s'y ajouter."""
    return m.get("type") in ("depeche", "personnalite", "evenement") or any("combat" in x for e in m.get("etapes", ()) if e for x in e.get("choix", ()))


def attaquer(c, n, q, pourquoi):
    """Il a décidé. On le dessine, et ses tuiles disent comment il s'y prend : « tir », « approche », ou None s'il n'a pas de quoi."""
    x = TR.Tireur(c, q)
    veut = ("approche", "tir") if pourquoi[0] in MO.PRENDRE else ("tir", "approche")
    for facon in veut:
        if facon == "tir" and min(x.tubes, x.missiles) >= 1 and not TR.en_route(c) and c.jour - c.vie.get("dernier_recu", -TR.REPIT) >= TR.REPIT:
            if trouve := TR.etudier(c, n, x):
                TR.tirer(c, n, q, x, pourquoi, *trouve[:4])
                return "tir"
        if facon == "approche" and not poursuite(c) and not _novice(c) and not prevue(c.mission["contenu"]) and _arme(x.v):
            if s := couper(c, n, x.v):
                c.vie["poursuite"] = {"coque": q["id"], "navire": n["id"], "nom": n["nom"], "sorte": pourquoi[0], "raison": pourquoi[1], "depuis": c.jour, "arrive": c.jour + s["jours"], "vitesse": round(s["vitesse"], 1), "vu": None, "fuite": 0.0}
                _devier(c, n, s)
                return "approche"
    return None


def _arme(v):
    return v.nombre("lance_missiles") + v.nombre("affut_missiles") + v.nombre("arme") > 0


def _devier(c, n, s):
    """Sa route change pour de bon : voir navires.situer."""
    mois = R.mois_du_jour(c.societe, c.jour)
    for x in _escadre(c, n):
        x["deviation"] = {"p": [round(k, 1) for k in s["place"]], "v": [round(k, 3) for k in s["depart"]], "depuis": mois, "jusque": R.mois_du_jour(c.societe, c.jour + s["jours"])}


def _escadre(c, n):
    """Au registre, ce vaisseau d'abord, puis ceux de son bord, armés, qui voyagent avec lui : ils le suivent où il va."""
    lui = N.au_registre(c.societe, n)
    return [lui, *(x for x in trafic.groupe(c.societe, lui) if x is not lui and x["genre"] in N.DISCRETS and x["proprio"] == lui["proprio"] and x["arrivee"] == lui["arrivee"])] if lui else []


def _lacher(c, n):
    c.vie.pop("poursuite", None)
    for x in filter(None, (k.get("deviation") for k in (_escadre(c, n) if n else ()))):      # il cesse de venir ici et reprend peu à peu sa route
        x["jusque"] = min(x["jusque"], R.mois_du_jour(c.societe, c.jour))


def _suivre(c, montre):
    """Un jour de poursuite : nous voit-il encore, peut-il encore, est-il arrivé ? Et nous, le voyons-nous ?"""
    p = poursuite(c)
    q, n = c.societe.get("coques", {}).get(p["coque"]), N.voyage(c.societe, p["coque"])
    if not q or q.get("fin") or not n:
        return _lacher(c, n)
    e = remarquer(c, n, q, montre)
    if not p["vu"] and visible(c, n):
        p["vu"] = c.jour
        nom, raison = _su(c, n, p)
        _alarme(c, f"{nom} a changé de route et vient couper la nôtre, dans {TI._jours(max(0.04, p['arrive'] - c.jour))}" + (f". Sans doute parce que : {raison}" if raison else f" ; {ID.IGNORE}") + ". Tapez : approches.", observe=True)
    if not e:
        if p["vu"]:
            c.noter(f"{ID.nom(c, n)} cherche où nous sommes passés. Il ne nous tient plus.")
        return _lacher(c, n)
    if c.jour >= p["arrive"]:
        return _joindre(c, p, q, n)
    if e["vu"] == c.jour and p["fuite"]:
        s = couper(c, n, TR.CN.dessiner(c.societe, c.bord.monde, q), p["fuite"])
        p["fuite"] = 0.0                      # il a refait son calcul avec notre nouvel élan
        if not s:
            if p["vu"]:
                c.noter(f"{ID.nom(c, n)} n'a plus de quoi nous rejoindre : il reprend sa route.")
            echos(c)[q["id"]]["renonce"] = c.jour
            return _lacher(c, n)
        p.update(arrive=c.jour + s["jours"], vitesse=round(s["vitesse"], 1))
        _devier(c, n, s)


def _joindre(c, p, q, n):
    """Il est là. Le combat commence quand il tire, à la distance où nous l'avons vu."""
    ici = R.mois_du_jour(c.societe, c.jour)
    siens = {x.get("coque") for x in _escadre(c, n)}
    autres = [x["coque"] for x in N.en_route(c.societe, ici) if x["genre"] in N.DISCRETS and x.get("coque") not in (None, q["id"]) and x.get("avec") != Q.AVEC_NOUS and x["proprio"] == n["proprio"] and (x["coque"] in siens or dist(N.situer(x, ici), _nous(c)) < 0.002)]
    c.vie["rencontre"] = {"coque": q["id"], "autres": autres[:2], "surprise": not p["vu"], "connu": bool(p["vu"]) and ID.connu(c, n), "sorte": p["sorte"], "raison": p["raison"], "geometrie": {"distance": PRES if p["vu"] else SURPRISE, "vitesse": max(VITESSES[0], min(VITESSES[1], p["vitesse"]))}}
    _lacher(c, n)
    _alarme(c, f"{ID.nom(c, n)} coupe notre route.", observe=bool(p["vu"]) and visible(c, n))


def _alarme(c, texte, *, observe=False):
    """Une poursuite physique n'est pas une information reçue.

    Le producteur atteste ici une détection, jamais la seule échéance de la
    rencontre. Une information cachée n'écrase pas une alarme déjà attestée.
    """
    c.noter(texte)
    if observe:
        c.vie["alarme_salve"] = texte
        c.vie["preuve_alarme_salve"] = {"source": "Veille instrumentale", "canal": "capteurs", "type": "approche"}


def _interpeller(c, q, n):
    """Une patrouille voit un vaisseau qui ne dit pas son nom : cela se raconte dans son camp."""
    camp = FACTION.get(org(c.societe, q["proprio"]).lieu) if q["proprio"] in c.societe["orgs"] else None
    if camp not in c.relations or c.jour - c.vie.get("interpelle", -30) < 30 or _hasard(c, q, "soupcon") >= SOUPCON:
        return
    c.vie["interpelle"] = c.jour
    ID.apprendre(c, n)                        # pour demander un nom, il faut donner le sien
    c.relations[camp] -= 1
    c.noter(f"{n['nom']}, patrouille {H.DE.get(camp, camp)}, nous a demandé notre nom sur toutes les fréquences. Un vaisseau sans transpondeur inquiète ({camp} : -1).")


def _su(c, n, p):
    """(nom, raison) de celui qui vient, tels que nous les savons."""
    return ID.nom(c, n), ID.pourquoi(p["sorte"], p["raison"]) if ID.connu(c, n) else None


def _etudier(c):
    """Nos officiers étudient chaque écho à portée. Un nom peut éclairer une attaque d'hier."""
    z, sait = nos_zones(c), None
    for n in trafic.en_route(c.societe, c.monde, R.mois_du_jour(c.societe, c.jour)):
        q = None if ID.connu(c, n) else trafic.coque(c.societe, c.monde, n)
        if not q:
            continue
        portee, d = G.porte(z, G.montre_de(q)), dist(_nous(c), _lui(c, n))
        sait = ID.savoir(c) if sait is None else sait
        if d > portee or not ID.etudier(c, n, d / portee, sait):
            continue
        p = poursuite(c)
        if p and p["vu"] and p["coque"] == q["id"]:
            sorte, phrase, fait = p["sorte"], p["raison"], "qui vient sur nous"
        elif t := next((t for t in reversed(TR.connues(c)) if t["signe"] and t["tireur"] == q["id"]), None):
            sorte, phrase, fait = t["sorte"], t["raison"], "qui nous a tiré dessus"
        elif q["id"] in c.vie.get("agresseurs", ()):
            (sorte, phrase), fait = MO.raison(c, q) or (None, ""), "qui nous avait tiré dessus"
        else:
            continue
        raison = ID.pourquoi(sorte, phrase)
        c.noter(f"{ID.echo(n['id'])}, {fait}, a un nom : {n['nom']}, {N.GENRES[n['genre']]}, {org(c.societe, q['proprio']).nom}. " + (f"Sans doute parce que : {raison}." if raison else ID.IGNORE[0].upper() + ID.IGNORE[1:] + "."))


def _hardiesse(c, sorte):
    """Une proie bien gardée en vaut moins la peine. Celui qui se venge ou fait la guerre, lui, ne compte pas."""
    return GARDEE ** len(EC.escorte(c)) if sorte in MO.PRENDRE else 1


def jour(c):
    situes = not c.mission or {"de", "vers"} <= c.mission["contenu"].keys()      # sinon la carte ne sait pas où nous sommes
    if situes:
        _etudier(c)
    if not c.mission or not situes:
        if p := poursuite(c):
            _lacher(c, N.voyage(c.societe, p["coque"]))
        c.vie.pop("echos", None)
        return
    if c.vie.get("rencontre"):
        return
    montre = _montre(c)
    if poursuite(c):
        _suivre(c, montre)
    for n in N.en_route(c.societe, R.mois_du_jour(c.societe, c.jour)):
        q = Q.coque(c.societe, n) if n["genre"] in N.DISCRETS else None
        if not q or n.get("avec") == Q.AVEC_NOUS or poursuite(c) and poursuite(c)["coque"] == q["id"]:
            continue
        e = remarquer(c, n, q, montre)
        if not e:
            continue
        if not e["su"] and q["metier"] == "patrouille" and MO.politique(c, q) in ("identifier", "ecarter"):
            _interpeller(c, q, n)
        pourquoi = MO.raison(c, q) if e["su"] else MO.raison_inconnu(c, q)
        if not pourquoi or c.jour - e.get("renonce", -RENONCE) < RENONCE or _hasard(c, q, "envie") >= MO.ENVIE[pourquoi[0]] * _hardiesse(c, pourquoi[0]):
            continue
        if not attaquer(c, n, q, pourquoi):
            e["renonce"] = c.jour


# --- Nous ---------------------------------------------------------------------------------------------------
def regler(c, quoi):
    if quoi == "annonce" and c.allegeance["statut"] in ("pirate", "libre"):
        raise Interdit("Sans pavillon, il n'y a aucun nom à annoncer.")
    c.vie["presence"] = quoi
    c.noter(f"Consigne : {PRESENCES[quoi]}.")
    return c.journal[-1][1]


def prix_fuite(c):
    """(km/s, ergol, tonnes) : l'élan que nous pouvons prendre d'ici son arrivée. Tonnes comptées aller et retour."""
    p = poursuite(c)
    dv, ergol, tonnes = TR.prix_ecart(c, max(0.04, p["arrive"] - c.jour) * TI.JOUR, inf, FUITE)
    return dv / 1000, ergol, tonnes


def fuir(c, id_):
    p = poursuite(c)
    if not p or not p["vu"] or p["navire"] != id_:
        raise Interdit("Personne de ce nom ne vient sur nous.")
    if p["fuite"]:
        raise Interdit("Nous changeons déjà d'élan. Attendons de voir ce qu'il fait.")
    dv, ergol, tonnes = prix_fuite(c)
    TR.bruler(c, ergol, tonnes)
    p["fuite"] = dv
    c.noter(f"Nous prenons {dv:.1f} km/s de côté, pour {TR._tonnes(tonnes)} {PR.nom_carburant(ergol)} retour compris. S'il nous voit toujours, il devra refaire son calcul.".replace(".", ",", 1))
    return c.journal[-1][1]


def vue(c):
    """Pour la carte : nos deux zones, ce que nous montrons, et celui qui vient si nous l'avons vu."""
    z, p = nos_zones(c), poursuite(c)
    r = {"presence": presence(c), "consignes": PRESENCES, "passive": z["passive"], "active": z["active"], "vus_de": None if annonce(c) else round(G.porte(G.zones(4), _montre(c)), 3), "vient": None}
    if p and p["vu"]:
        try:
            dv, ergol, tonnes = prix_fuite(c)
            prix = f"{dv:.1f} km/s, {TR._tonnes(tonnes)} {PR.nom_carburant(ergol)}".replace(".", ",", 1)
        except Interdit:
            prix = None
        nom, raison = _su(c, N.voyage(c.societe, p["coque"]), p)
        r["vient"] = {"navire": p["navire"], "nom": nom, "arrive": p["arrive"], "raison": raison, "vitesse": p["vitesse"], "fuite": prix, "fuit": bool(p["fuite"])}
    return r


def ecran(c):
    x = vue(c)
    lignes = [f"Nous naviguons ainsi : {PRESENCES[x['presence']]}.",
              f"Nos capteurs écoutent jusqu'à {x['passive']:g} ua" + (f", notre radar éclaire jusqu'à {x['active']:g} ua" if x["active"] else ", radar éteint") + ".",
              "Notre transpondeur dit à tous où nous sommes." if x["vus_de"] is None else f"Un bon patrouilleur nous remarquerait à {x['vus_de']:g} ua."]
    if v := x["vient"]:
        lignes.append(f"  {v['nom']} VIENT SUR NOUS, là dans {TI._jours(max(0.04, v['arrive'] - c.jour))} : {'sans doute parce que : ' + v['raison'] if v['raison'] else ID.IGNORE}. " + ("Nous changeons d'élan." if v["fuit"] else f"approches fuir {v['navire']} : {v['fuite']}." if v["fuite"] else "Rien à brûler pour fuir.") + f" tirs viser {v['navire']} pour tirer d'abord.")
    return "\n".join(lignes)


def commande(c, cmd, args):
    if cmd != "approches":
        return None
    if not args:
        return ecran(c)
    if args[0] in PRESENCES:
        return regler(c, args[0])
    return fuir(c, args[1]) if args[0] == "fuir" and len(args) > 1 else AIDE
