"""Les autres aussi tirent de très loin, avec les lois de tirs.py : même élan, même Soleil, mêmes erreurs, mêmes corrections.

Ici, seulement ce qui change quand la cible, c'est nous : qui tire et pourquoi, ce que nous en voyons, ce que nous pouvons faire, et l'impact.

- Celui qui tire est un vaisseau du registre (societe/coques.py). Il porte les missiles que son port sait faire, et ce qu'il tire lui manque ensuite.
- Il lui faut une raison : ce que l'on a fait aux siens, une guerre avec son camp, ou le métier de prendre.
- Il doit nous situer. Notre transpondeur le fait pour lui, tant que nous naviguons au grand jour.
- Pour corriger sa salve, il doit être encore là, et sa liaison peut s'entendre chez nous aussi.

Tout tient dans c.vie["recus"], comme c.vie["tirs"]. Une salve que personne n'a vue n'est montrée nulle part.
"""
from math import dist, exp, log
from random import Random

from objets.catalogue import OBJETS
from objets.drones import Refus
from objets.munitions import COMMUN, MODELES, SERIE, assemblables, modele
from societe import coques as Q
from societe import habitats as B
from societe import navires as N
from societe import orbites as R
from societe.catalogue import FACTION, org

from . import allegeance as A
from . import carte as CA
from . import chantier_naval as CN
from . import detours as DT
from . import fautes as F
from . import munitions as MU
from . import propulsions as PR
from . import tirs as TI
from .transferts import UA
from .vaisseau import Interdit

# Chances par jour qu'un vaisseau qui nous situe prenne la décision, selon sa raison. Encore faut-il qu'un de ses missiles puisse nous atteindre.
ENVIE = {"riposte": 0.5, "guerre": 0.3, "proie": 0.1}
DIRE = {"riposte": "il venge les siens", "guerre": "son camp est en guerre avec nous", "proie": "il vit de ce qu'il désempare"}
VAUT = 0.25              # chance par missile, corrections comprises, sous laquelle on garde ses missiles
REPIT = 60               # jours sans autre salve lointaine contre nous
IMPACT = 3.5             # choc sur la coque par point de dégâts : 200 points font 700, comme dans vaisseau/campagne.py
LARGE = 3000.0           # km : l'écart que l'on se donne en esquivant
VIF = 300.0              # m/s : au plus, pour une esquive
ELAN = 80.0              # km/s : rien ne va plus vite d'une route à l'autre ; plus loin que cela pendant sa veille, inutile de calculer
PART = 0.5               # part d'un réservoir que l'on accepte d'y brûler
GUIDE = 3 * 3600.0       # s : le dernier bout de chemin qu'un de nos missiles fait seul, à la rencontre d'une salve
PETIT = 4                # un missile est une cible bien plus petite qu'un vaisseau : on ne le vise que de si près


def en_route(c):
    return c.vie.get("recus", [])


def connues(c):
    """Celles que nous avons vues."""
    return [t for t in en_route(c) if t["reperee"]]


def nous_a_vises(c, coque):
    """Ce vaisseau nous a-t-il tiré dessus de loin, à notre connaissance ?"""
    return bool(coque) and coque in c.vie.get("agresseurs", ())


# --- Celui qui tire -------------------------------------------------------------------------------------
def au_grand_jour(c):
    """Notre transpondeur dit-il où nous sommes ? Un pirate et un vaisseau sans pavillon coupent le leur."""
    return c.allegeance["statut"] not in ("pirate", "libre")


def raison(c, q):
    """« riposte », « guerre », « proie », ou None s'il n'a rien contre nous."""
    if q["proprio"] not in c.societe["orgs"]:
        return None
    if any(f["envers"] == q["proprio"] and f["sue"] is not None and f["sorte"] in ("arme", "tir_neutre", "violence") and c.jour - f["jour"] < 720 for f in F.etat(c)["fautes"]):
        return "riposte"
    if not A.hostile(c, q):
        return None
    if q["metier"] == "rodeur":
        return "proie"
    return "guerre" if c.relations.get(FACTION.get(org(c.societe, q["proprio"]).lieu), 0) <= A.RANCUNE else None


class Tireur:
    """Un vaisseau du monde, dessiné une fois, avec ce qu'il faut pour tirer : les fonctions sont celles de notre bord."""
    def __init__(self, c, q):
        self.savoirs, self.v = CN.sues(c.societe, c.bord.monde, q), CN.dessiner(c.societe, c.bord.monde, q)
        tuiles, a = [t for _, t in self.v.tuiles()], Q.axes(q)
        monte = lambda x: a["militarisation"] >= 50 and OBJETS[x].ouvert(self.savoirs)
        self.erreur = TI.precision(tuiles, self.savoirs, 10 * a["technique"], monte(TI.TABLE))
        self.liaison = None if not self.v.nombre("transmissions") else "faisceau" if monte(TI.FAISCEAU) else "radio"
        self.tubes = 3 * self.v.nombre("lance_missiles") + 2 * self.v.nombre("affut_missiles") if MU.pointage(tuiles) else 0
        self.missiles, self.capteurs = CN.missiles(q, self.v), self.v.nombre("capteur")

    def modeles(self):
        """[(nom, Munition)] : le missile de série, et les modèles conventionnels que son port sait assembler."""
        r = [("Missile de série", SERIE)]
        for k in assemblables(self.savoirs | set(COMMUN)):
            try:
                r.append((MODELES[k][0], modele(k, self.savoirs | set(COMMUN))))
            except Refus:
                continue
        return r


def _trajectoire(c):
    """but(jour) : notre place et notre vitesse ce jour-là, telles que notre route les annonce."""
    vol = DT.en_vol(c) and DT.position(c)
    ou = (lambda jour: CA._sur_la_route(c, vol, jour)) if vol else (lambda jour: CA.notre_position(c, jour - c.jour))
    return lambda jour: (TI._m(ou(jour)), TI._elan(lambda d: ou(jour + d)))


def _finale(s, m, x, au_port):
    """Ce que vaudra ce tir une fois la salve recalée, la veille de l'impact, s'il en a les moyens et n'est pas arrivé avant. au_port : dans combien de jours."""
    if not x.liaison or s["jours"] < 1 or s["jours"] > au_port:
        return s["chance"]
    return max(s["chance"], TI.chance(s["sigma"] / s["jours"], TI._nez(m), s["approche"], s["reste"]))


def etudier(c, n, x):
    """(nom du modèle, Munition, façon, solution, chance) : son meilleur tir sur nous, ou None. À chances proches, il préfère ne pas être vu."""
    fin, but = c.jour + c.mission["duree"] - c.mission["jours"] - 0.5, _trajectoire(c)
    au_port, choix, depart = R.jour_du_mois(c.societe, n["arrivee"]) - c.jour, [], TI.cible(c, n, c.jour)
    loin = dist(depart[0], but(c.jour)[0]) / 1000
    for nom, m in x.modeles():
        if m.objet.details["genre"] == "missile" and loin < m.veille * TI.JOUR * ELAN:
            choix += [(_finale(s, m, x, au_port), k == "froid", nom, m, k, s) for k, s in TI.choisir(TI.vols(depart, but, c.jour, fin, m, x.erreur)).items()]
    if not choix:
        return None
    p, _, nom, m, k, s = max(choix, key=lambda y: (y[0] + 0.15 * y[1], -y[5]["jours"]))
    return (nom, m, k, s, p) if p >= VAUT else None


def _nous_situe(c, n, capteurs):
    return au_grand_jour(c) or dist(TI.nous(c)[0], TI.cible(c, n, c.jour)[0]) / UA <= CA.OEIL + CA.CAPTEUR * capteurs


def _decider(c):
    """Quelqu'un, quelque part, choisit-il ce jour pour tirer ?"""
    if en_route(c) or c.jour - c.vie.get("dernier_recu", -REPIT) < REPIT:
        return
    if not {"de", "vers"} <= c.mission["contenu"].keys():       # un voyage sans ports n'a pas de place sur la carte : personne ne peut le viser
        return
    for n in N.en_route(c.societe, R.mois_du_jour(c.societe, c.jour)):
        q = Q.coque(c.societe, n) if n["genre"] in N.DISCRETS else None
        pourquoi = q and raison(c, q)
        if not pourquoi or Random(f"{c.graine}|envie|{q['id']}|{c.jour}").random() >= ENVIE[pourquoi]:
            continue
        x = Tireur(c, q)
        if min(x.tubes, x.missiles) < 1 or not _nous_situe(c, n, x.capteurs):
            continue
        if trouve := etudier(c, n, x):
            return tirer(c, n, q, x, pourquoi, *trouve[:4])


def tirer(c, n, q, x, pourquoi, nom, m, facon, s):
    """La salve part. Un pilleur ménage sa prise ; les autres tirent pour tuer."""
    nombre = max(1, min(x.tubes, x.missiles, 1 + Q.axe(q, "militarisation") // (60 if pourquoi == "proie" else 30)))
    CN.tirer(q, nombre)
    c.vie["numero_recu"] = c.vie.get("numero_recu", 0) + 1
    t = TI.salve(f"r{c.vie['numero_recu']}", nom, m, nombre, facon, s, c.jour, TI.cible(c, n, c.jour)[0], x.erreur, tireur=q["id"], nom=n["nom"], raison=pourquoi, reperee=False, esquive=0.0)
    c.vie["recus"], c.vie["dernier_recu"] = [*en_route(c), t], c.jour
    if facon != "froid" and _voir(c, t, TI.ECLAIR, "l'allumage", _ici(c)):
        _alarme(c, t, "un moteur s'est allumé au loin", qui=True)
    return t


# --- Ce que nous en voyons ------------------------------------------------------------------------------
def _ici(c, dans=0.0):
    return TI._m(CA.notre_position(c, dans))


def _voir(c, t, portee, quoi, nous, dans=0.0, part=1.0):
    p = TI.visible(dist(TI.place(t, c.jour + dans), nous) / UA, portee, c.vaisseau.nombre("capteur"))
    return TI._hasard(c, t, f"{quoi}|{dans}") < 1 - (1 - p) ** part


def _alarme(c, t, comment, qui=False):
    """Nous savons. qui : savons-nous aussi d'où cela vient ?"""
    t["reperee"], t["signe"] = t["reperee"] or c.jour, t["signe"] or qui
    if t["signe"]:
        c.vie["agresseurs"] = sorted({*c.vie.get("agresseurs", ()), t["tireur"]})
    c.noter(f"SALVE EN APPROCHE ({t['id']}) : {comment}. {t['nombre']} missile{'s' if t['nombre'] > 1 else ''}, impact dans {TI._jours(max(0.04, t['arrive'] - c.jour))}"
            + (f", tirés par {t['nom']} : {DIRE[t['raison']]}" if t["signe"] else ", tireur inconnu") + f". Tapez : tirs esquiver {t['id']}, ou tirs intercepter {t['id']}.")
    c.vie["alarme_salve"] = c.journal[-1][1]
    if "quarts" not in c.vie:            # personne ne peut nous arrêter en route : le pilote fait son métier
        try:
            esquiver(c, t["id"])
        except Interdit as e:
            c.noter(str(e))


def _guetter(c, t):
    """Une fois par jour de loin ; quatre fois le dernier jour, quand elle passe enfin à portée de vue."""
    reste, portee = t["arrive"] - c.jour, TI.FROID * (1 - t["furtif"] / 1000)
    if reste > 1:
        return _voir(c, t, portee, "froid", _ici(c))
    return any(_voir(c, t, portee, "froid", _ici(c, reste * k / 4), reste * k / 4, 0.25) for k in range(4))


# --- Le temps passe -------------------------------------------------------------------------------------
def jour(c):
    if not c.mission:
        for t in en_route(c):
            if t["reperee"]:
                c.noter(f"Salve {t['id']} : elle arrive trop tard, nous sommes au port.")
        c.vie.pop("recus", None)
        return
    for t in list(en_route(c)):
        if c.jour >= t["arrive"]:
            _arriver(c, t)
            continue
        _recaler(c, t)
        if not t["reperee"] and _guetter(c, t):
            _alarme(c, t, "nos capteurs suivent des points froids qui ne dévient pas")
    _decider(c)


def _recaler(c, t):
    """Lui aussi corrige les derniers jours : chaque jour par un faisceau, une seule fois par radio, la veille."""
    reste = t["arrive"] - c.jour
    if reste > TI.DERNIERS or c.jour - t["fixe"] < 1:
        return
    q, n = c.societe.get("coques", {}).get(t["tireur"]), Q.voyage(c.societe, t["tireur"])
    if not q or q.get("fin") or not n:             # au port ou disparu, il ne guide plus rien
        return
    x = Tireur(c, q)
    if not x.liaison or x.liaison == "radio" and reste > 1.5 or not _nous_situe(c, n, x.capteurs):
        return
    try:
        TI.recaler(t, c.jour, x.erreur)
    except Interdit:
        return
    if TI._hasard(c, t, "liaison") < TI.ENTENDU[x.liaison] and not (t["reperee"] and t["signe"]):
        _alarme(c, t, "nos transmissions ont surpris un ordre qui ne nous était pas destiné", qui=True)


def defense(c, t):
    """Part des missiles que nos batteries et nos leurres arrêtent : la même règle que pour les autres."""
    reste = MU.reserve([x for _, x in c.vaisseau.tuiles()], c.vie, c.vaisseau.effets.get("missiles", 0))
    return TI.arret(c.vaisseau.nombre("antimissile") if reste["antimissiles"] else 0, c.vaisseau.nombre("lance_leurres") if reste["leurres"] else 0, bool(t["reperee"]))


def _depenser(c, t):
    """Chaque missile qui arrive jusqu'à nous coûte un antimissile et un leurre, quand il y en a."""
    reste = MU.reserve([x for _, x in c.vaisseau.tuiles()], c.vie, c.vaisseau.effets.get("missiles", 0))
    for k, type_ in (("antimissiles", "antimissile"), ("leurres", "lance_leurres")):
        if c.vaisseau.nombre(type_):
            reste[k] = max(0, reste[k] - t["nombre"])
    c.vie["munitions"] = {**reste, "soute": dict(MU.charge(c.vie, reste["missiles"]))}


def _arriver(c, t):
    c.vie["recus"] = [x for x in en_route(c) if x is not t]
    p, r = TI.chance(TI.ecart(t), t["vue"], t["approche"], t["reste"]), Random(f"{c.graine}|recu|{t['id']}")
    viennent = sum(r.random() < p for _ in range(t["nombre"]))
    if not viennent:
        if t["reperee"]:
            c.noter(f"Salve {t['id']} : elle passe à {TI._km(max(1000, TI.ecart(t)))} de nous, et se détruit une minute plus tard.")
        return
    arret = defense(c, t)
    touches = sum(r.random() >= arret for _ in range(viennent))
    _depenser(c, t)
    q = c.societe.get("coques", {}).get(t["tireur"])
    if q:
        Q.noter(q, R.mois_du_jour(c.societe, c.jour), "attaque", "la Parole, de très loin")
    if not touches:
        c.noter(f"Salve {t['id']} : {viennent} missile{'s' if viennent > 1 else ''} sur nous, tous arrêtés par notre défense.")
        return
    d_ou = f"{t['nom']} : {DIRE[t['raison']]}" if t["signe"] else "un tireur que nous n'avons pas vu" + (f". Les débris sortent d'un chantier : {q['chantier']}" if q else "")
    c.noter(f"Frappés par {touches} missile{'s' if touches > 1 else ''} venu{'s' if touches > 1 else ''} de très loin, à {t['approche']:.0f} km/s" + ("" if t["reperee"] else ", sans que personne ne les ait vus venir") + f". Tiré par {d_ou}.")
    c.vie["alarme_salve"] = c.journal[-1][1]
    for i in range(touches):
        c._choc(IMPACT * t["degats"] * t["tetes"] * TI.choc(t), i)
    B.fait(c.societe, c.monde, "frappe", c.mission["contenu"]["vers"], "La Parole est frappée en pleine route par des missiles venus de très loin", du_bord=True)


# --- Ce que nous pouvons faire --------------------------------------------------------------------------
def _salve(c, id_):
    t = next((t for t in connues(c) if t["id"] == id_), None)
    if not t:
        raise Interdit("Aucune salve de ce nom ne vient sur nous" + (" : " + ", ".join(t["id"] for t in connues(c)) if connues(c) else "") + ".")
    return t


def _tonnes(x):
    return f"{x:g} t".replace(".", ",")


def _ergols(c, sorte):
    sim = getattr(c, "bord3d", None)
    if sim is not None:
        return sim.vol.ergols.get(sorte, 0) / 1000
    return PR.reste(c).get(sorte, 0) if c.mission.get("plan") else c.vaisseau.carburants().get(sorte, 0)


def prix_esquive(c, t):
    """(m/s de côté, ergol, tonnes) : l'écart qu'il faut dans le temps qui reste, ou ce qui s'en approche le plus, par le moteur le plus sobre. Tonnes comptées aller et retour."""
    reste = max(0.04, t["arrive"] - c.jour) * TI.JOUR
    m, voulu, choix = PR.masse(c), min(VIF, LARGE * 1000 / reste), []
    for k in PR.moteurs(c.vaisseau):
        x = PR.caracteristiques(c, k)
        if not x["tonnes"] or not x["poussee"] or not x["carburant"] or not x["ejection"]:
            continue
        jet, dispo = x["ejection"] * 1000, PART * _ergols(c, x["carburant"])
        dv = min(voulu, x["poussee"] / m * min(reste / 2, x["duree"] * 3600), -jet * log(max(1e-9, 1 - min(dispo / 2 / m, 0.9))))
        if dv >= 1:
            choix.append((-round(dv / voulu, 2), 2 * m * (1 - exp(-dv / jet)), dv, x["carburant"]))
    if not choix:
        raise Interdit("Plus de moteur ou plus d'ergols : nous ne pouvons pas nous écarter.")
    _, tonnes, dv, ergol = min(choix)
    return dv, ergol, round(tonnes, 1)


def esquiver(c, id_):
    """S'écarter de la route que la salve a apprise. S'il la recale ensuite, il faudra recommencer : mieux vaut tard que tôt."""
    t = _salve(c, id_)
    if t["alerte"] == c.jour and t["fixe"] < c.jour:
        raise Interdit("Nous nous écartons déjà.")
    dv, ergol, tonnes = prix_esquive(c, t)
    sim = getattr(c, "bord3d", None)
    if sim is not None:
        sim.vol.ergols[ergol] = max(0.0, sim.vol.ergols.get(ergol, 0.0) - tonnes * 1000)
    brule = c.mission.setdefault("brule", {})
    brule[ergol] = round(brule.get(ergol, 0) + tonnes, 3)
    t["alerte"], t["esquive"] = c.jour, dv
    texte = f"Nous nous écartons à {dv:.0f} m/s de la route prévue, pour {_tonnes(tonnes)} {PR.nom_carburant(ergol)} retour compris. La salve {id_} passerait à {TI._km(TI.ecart(t))}, si personne ne la recale."
    c.noter(texte)
    return texte


def chance_interception(c, t, m):
    """Pour un de nos missiles : se trouver sur le chemin d'un missile qui arrive, à mi-course."""
    calcul, suivi = TI.erreurs(c)
    croise = t["approche"] + m.reserve / 2                # km/s : ils foncent l'un vers l'autre
    temps = max(0.04, t["arrive"] - c.jour) * TI.JOUR * t["approche"] / croise
    if TI.liaison(c):
        temps = min(temps, GUIDE)                         # on le recale jusque-là, sur ce que voient nos capteurs
    vue = TI._nez(m) / PETIT * (1 - t["furtif"] / 1000)
    return TI.chance((calcul ** 2 + suivi ** 2) ** 0.5 * temps / 1000, vue, croise, m.reserve / 2)


def intercepter(c, id_, nombre=1):
    t = _salve(c, id_)
    tubes = TI.tubes(c)
    if not tubes:
        raise Interdit("Aucun tube, ou personne pour les commander.")
    cle = TI._modele(c)
    nom, m, soute = TI.modeles(c)[cle]
    if t.get("interceptee") == c.jour:
        raise Interdit("Nos missiles sont déjà partis à sa rencontre aujourd'hui.")
    if not 1 <= nombre <= min(tubes, soute):
        raise Interdit(f"De 1 à {min(tubes, soute)} missiles à la fois.")
    TI._debiter(c, cle, nombre)
    t["interceptee"], p, r = c.jour, chance_interception(c, t, m), Random(f"{c.graine}|rencontre|{t['id']}|{c.jour}")
    abattus = min(t["nombre"], sum(r.random() < p for _ in range(nombre)))
    t["nombre"] -= abattus
    if not t["nombre"]:
        c.vie["recus"] = [x for x in en_route(c) if x is not t]
    texte = f"{nombre} × {nom.lower()} à la rencontre de la salve {id_} : {abattus or 'aucun'} abattu{'s' if abattus > 1 else ''}, " + (f"il en reste {t['nombre']}." if t["nombre"] else "il n'en reste rien.")
    c.noter(texte)
    return texte


# --- Les écrans -----------------------------------------------------------------------------------------
def _risque(c, t):
    return round(100 * TI.chance(TI.ecart(t), t["vue"], t["approche"], t["reste"]) * (1 - defense(c, t)))


def vue(c, dans=0):
    """Pour la carte : seulement ce que nous avons vu. On calcule son erreur comme si c'était la nôtre."""
    r = []
    for t in connues(c):
        x, y, z = (k / UA for k in TI.place(t, c.jour + dans))
        try:
            dv, ergol, tonnes = prix_esquive(c, t)
            prix = f"{dv:.0f} m/s, {_tonnes(tonnes)} {PR.nom_carburant(ergol)}"
        except Interdit:
            prix = None
        r.append({"id": t["id"], "nombre": t["nombre"], "arrive": t["arrive"], "x": x, "y": y, "z": z, "trace": [[k / UA for k in TI.place(t, c.jour + (t["arrive"] - c.jour) * i / 24)] for i in range(25)],
                  "tireur": t["nom"] if t["signe"] else None, "raison": DIRE[t["raison"]] if t["signe"] else None, "ecart": round(TI.ecart(t)), "risque": _risque(c, t), "esquive": prix, "ecarte": bool(t["alerte"])})
    return r


def dire(c):
    return [f"  {t['id']} VIENT SUR NOUS : {t['nombre']} missile{'s' if t['nombre'] > 1 else ''}, {t['nom'] if t['signe'] else 'tireur inconnu'}, impact dans {TI._jours(max(0.04, t['arrive'] - c.jour))}, passerait à {TI._km(TI.ecart(t))}, {_risque(c, t)} % de risque par missile. tirs esquiver {t['id']}, tirs intercepter {t['id']} 2" for t in connues(c)]
