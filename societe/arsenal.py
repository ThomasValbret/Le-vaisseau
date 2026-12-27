"""Les armes politiques : celles qu'aucun marchand ne suffit à vendre.

Une technique dit comment les faire, un vendeur peut les livrer. Il faut encore un titre : une autorisation, un traité,
un parrain, un vol, ou des années de programme. En détenir change ce que les autres osent faire, et ce qu'ils acceptent encore.
« qui » est un organisme, ou "Parole" pour le vaisseau. Les objets concernés portent « politique=régime » dans objets/.
"""

from chantier import histoire as H

from . import ames as A
from . import habitats as B
from .catalogue import FACTION, OU, au, de, org
from .ondes import que
from .plans import OBJECTIFS

BORD = H.PAROLE
REGIMES = {  # nom, technologies dont l'une suffit pour un programme, mois de programme, horreur (0 à 100), morts d'une frappe (part des habitants)
    "nucleaire": ("armes nucléaires", (), 48, 80, 0.5),  # on sait les faire depuis 1945
    "antimatiere": ("charges à antimatière", ("arme_antimatiere",), 84, 95, 0.8),
    "relativiste": ("projectiles relativistes", ("projectiles_relativistes",), 72, 85, 0.6),
    "autonome": ("armes qui tuent sans demander", ("decision_machine",), 24, 55, 0.12),
    "chimique": ("armes chimiques", ("missiles_chimiques",), 18, 70, 0.08),
    "biologique": ("armes biologiques", ("genie_microbien",), 36, 90, 0.35),
}
# Interdites partout, et pourtant répandues dans la Ceinture : on y vit sous coque, et un poison y vaut une flotte.
REPANDUS = ("chimique", "biologique")
CEINTURE = 0.45          # part des organisations de la Ceinture qui en détiennent au départ
AVOUE = 0.2              # part de celles qui ne s'en cachent pas
VOIES = {  # ce que chaque voie laisse derrière elle
    "autorisation": "au grand jour, retirée si l'on en fait mauvais usage", "partage": "couvert par un traité, sous le contrôle de l'allié", "parrain": "en secret, contre une dette que l'on vous rappellera",
    "vol": "en secret, et le propriétaire cherchera", "programme": "bâti soi-même, en des années", "heritage": "détenu depuis toujours",
}
DIT = {"autorisation": "autorisé", "partage": "partagé par un allié", "parrain": "fourni en secret", "vol": "volé", "programme": "fabriqué hors de tout accord", "heritage": "détenu de longue date", "frappe": "a déjà frappé"}
EN_REGLE = ("autorisation", "partage", "heritage")  # un traité ferme la porte derrière ceux qui étaient déjà entrés
PIRE = 300000  # morts d'une seule frappe, au plus
ETATS = ("etat", "onu", "parti", "cite")


# --- Lire --------------------------------------------------------------------------------
def titre(s, qui, regime):
    """Le titre de détention, ou None : {voie, aupres, depuis, secret}."""
    return s["armes"]["detenteurs"].get(regime, {}).get(qui)


def detenteurs(s, regime, publics=True):
    return [q for q, x in s["armes"]["detenteurs"].get(regime, {}).items() if not (publics and x["secret"])]


def titres(s, qui):
    """Les régimes auxquels qui a accès : ce que objets/ attend pour vendre ou fabriquer."""
    return tuple(g for g in REGIMES if titre(s, qui, g))


def ports_fermes(s, qui):
    """Les régions qui refusent d'accueillir ce détenteur : elles ont signé, elles savent, et il n'est pas en règle."""
    fautes = [g for g in REGIMES if (x := titre(s, qui, g)) and not x["secret"] and x["voie"] not in EN_REGLE]
    return sorted({l for g in fautes for l, f in FACTION.items() if s["pouvoir"][f] in s["armes"]["traites"].get(g, ()) and s["pouvoir"][f] != qui})


def _credit(s, qui, credit):
    """Ce que chacun pense de qui. Le vaisseau n'a pas d'entente dans le monde : l'appelant fournit la sienne."""
    if credit:
        return credit
    return lambda o: 0 if qui == BORD else s["ententes"][H.paire(qui, o)] if qui != o else 100


def _depot(s, o):
    """(habitat, force) là où un détenteur garde ses armes ; (None, 700) pour une base ancienne."""
    siens = [k for k, y in s["habitats"].items() if B.maison(s, y["proprio"]) == o]
    k = max(siens, key=lambda k: (s["habitats"][k]["objectif"] == "garder", OBJECTIFS[s["habitats"][k]["objectif"]].parts[3], B.defense(s, k)["force"], k), default=None)
    return (k, B.defense(s, k)["force"]) if k else (None, 700)


def voies(s, m, qui, regime, credit=None):
    """Toutes les façons d'en obtenir. manque : ce qu'il faudrait encore ; vide, la voie est ouverte."""
    if titre(s, qui, regime):
        return []
    pense, liste, onu = _credit(s, qui, credit), [], s["pouvoir"]["ONU"]
    autorite = [onu] + ([] if qui == BORD else [t for t in [s["pouvoir"].get(FACTION.get(org(s, qui).lieu))] if t and t != onu])
    for o in autorite:
        if o != qui:
            manque = [f"la confiance {de(org(s, o))} (70)"] if pense(o) < 70 else []
            manque += ["un traité l'interdit à qui n'est pas un État"] if o in s["armes"]["traites"].get(regime, ()) and qui != BORD and org(s, qui).genre not in ETATS else []
            manque += ["un pays qui a choisi le désarmement n'en donne pas"] if "desarmement" in s["orgs"][o].get("politiques", ()) else []
            liste.append(_voie("autorisation", o, manque, 20))
    for o in detenteurs(s, regime):
        if o in (qui, BORD):
            continue
        if org(s, o).genre in ETATS:
            liste.append(_voie("partage", o, [f"une alliance avec {org(s, o).nom} (55)"] if pense(o) < 55 else [], 30))
        rival = min(s["orgs"], key=lambda b: (100 if b == o else s["ententes"][H.paire(o, b)], b))
        manque = ([f"être utile {B.a_qui(s, o)} (25)"] if pense(o) < 25 else []) + ([f"{org(s, o).nom} {A.verbe(s, o, 'respecte', 'respectent')} sa parole"] if s["orgs"][o]["franchise"] > 65 else [])
        liste.append(_voie("parrain", o, manque, 45, contre=rival))
    for o in detenteurs(s, regime, qui == BORD):
        if o not in (qui, BORD):
            k, garde = _depot(s, o)
            if not (k and s["habitats"][k].get("secret")):
                liste.append(_voie("vol", o, [], 0, habitat=k, force=garde))
    return sorted(liste, key=lambda v: (len(v["manque"]), v["voie"], v["aupres"]))


def _voie(voie, aupres, manque, prix, **plus):
    return {"voie": voie, "aupres": aupres, "manque": manque, "prix": prix, "suite": VOIES[voie], **plus}


# --- Agir --------------------------------------------------------------------------------
def _nom(s, qui):
    return "la Parole" if qui == BORD else org(s, qui).nom


def _lieu(s, qui):
    return "Terre" if qui == BORD else org(s, qui).lieu


def _verbe(s, qui, un, plusieurs):
    return un if qui == BORD else A.verbe(s, qui, un, plusieurs)


def obtenir(s, m, qui, regime, voie, aupres=None, credit=None):
    """Inscrit la détention. Rend le fait public qui en naît, ou None (secret, ou voie fermée : voir titre).
    Pour un vol, c'est à l'appelant de jouer le coup ; ici, il a réussi."""
    if voie != "programme":
        v = next((v for v in voies(s, m, qui, regime, credit) if v["voie"] == voie and v["aupres"] == aupres and not v["manque"]), None)
        if not v or qui != BORD and B.bourse(s, qui) < v["prix"]:
            return None
        if qui != BORD:
            B.bourse(s, qui, -v["prix"])
        if voie in ("partage", "parrain"):
            B.bourse(s, aupres, v["prix"])
    s["armes"]["detenteurs"].setdefault(regime, {})[qui] = {"voie": voie, "aupres": aupres, "depuis": m["mois"], "secret": voie in ("parrain", "vol", "programme")}
    nom = REGIMES[regime][0]
    if voie == "vol":
        if s["armes"]["detenteurs"][regime][aupres]["secret"]:
            return None  # on ne se plaint pas du vol de ce que l'on n'avoue pas
        k, _ = _depot(s, aupres)
        return B.fait(s, m, "vol_arme", _lieu(s, aupres), f"il manque des {nom} dans les dépôts {de(org(s, aupres))} ; personne ne sait qui les a", contre=aupres, regime=regime, **({"habitat": k} if k else {}))
    if voie in ("autorisation", "partage"):
        _inquieter(s, m, qui, regime, 0.4)
        geste = "l'autorisation de détenir" if voie == "autorisation" else "la garde partagée"
        return B.fait(s, m, "titre_arme", _lieu(s, qui), f"{_nom(s, qui)} {_verbe(s, qui, 'reçoit', 'reçoivent')} {de(org(s, aupres))} {geste} : {nom}", regime=regime, **({} if qui == BORD else {"qui": qui}))
    return None


def detourner(s, m, qui, regime, aupres):
    """Quelqu'un repart avec ce qui était confié à un transport : un vol, sans dépôt à forcer. Rien n'en est public. Sans effet s'il en détenait déjà."""
    if not titre(s, qui, regime):
        s["armes"]["detenteurs"].setdefault(regime, {})[qui] = {"voie": "vol", "aupres": aupres, "depuis": m["mois"], "secret": True}


def _inquieter(s, m, qui, regime, force=1.0, cause=None):
    """Chacun se méfie davantage, surtout ceux qui ont signé et ceux qui tiennent à la vie."""
    if qui == BORD:
        return  # le vaisseau tient ses propres comptes : voir reactions
    for o, n in reactions(s, qui, regime).items():
        c = H.paire(qui, o)
        s["ententes"][c] = max(-100, s["ententes"][c] - round(n * force))
    fa = FACTION.get(org(s, qui).lieu)
    if fa and s["pouvoir"][fa] == qui:
        for f in H.LIEU:
            if f != fa:
                H.modifier(m, H.paire(fa, f), round(6 * force), cause)


def reactions(s, qui, regime):
    """{organisme: points d'entente perdus} si l'on apprend que qui en détient. Sert aussi à la Parole."""
    signataires, horreur = s["armes"]["traites"].get(regime, ()), REGIMES[regime][3]
    return {o: round(horreur / 100 * (6 + max(0, e["culture"]["vie"]) / 8 + 10 * (o in signataires))) for o, e in s["orgs"].items() if o != qui}


def reveler(s, m, qui, regime, par=None):
    """Le secret tombe. Rend le fait."""
    x = titre(s, qui, regime)
    if not x or not x["secret"]:
        return None
    x["secret"] = False
    x.pop("entorse", None)
    _quitter(s, qui, regime)
    parrain = x["aupres"] if x["voie"] == "parrain" and x["aupres"] in s["orgs"] else None
    suite = f", fournies par {org(s, parrain).nom}" if parrain else f", volées {B.a_qui(s, x['aupres'])}" if x["voie"] == "vol" and x["aupres"] in s["orgs"] else ""
    quoi = f"{H.maj(_nom(s, par)) if par else 'On'} {_verbe(s, par, 'découvre', 'découvrent') if par else 'découvre'} {que(_nom(s, qui))} {_verbe(s, qui, 'détient', 'détiennent')} des {REGIMES[regime][0]}{suite}"
    n = B.fait(s, m, "proliferation", _lieu(s, qui), quoi, regime=regime, **({} if qui == BORD else {"qui": qui}), **({"contre": x["aupres"]} if x["voie"] == "vol" and x["aupres"] in s["orgs"] else {}))
    _inquieter(s, m, qui, regime, 1, n["id"])
    if parrain:
        s["orgs"][parrain]["franchise"] = max(5, s["orgs"][parrain]["franchise"] - 15)
        _inquieter(s, m, parrain, regime, 0.6, n["id"])
    return n


def _quitter(s, qui, regime):
    """On ne reste pas signataire d'un traité que l'on vient de trahir au grand jour."""
    signes = s["armes"]["traites"].get(regime, [])
    if qui in signes:
        signes.remove(qui)


def rendre(s, m, qui, regime):
    """On y renonce. L'opinion s'en souvient."""
    x = s["armes"]["detenteurs"].get(regime, {}).pop(qui, None)
    if not x or x["secret"]:
        return None
    if qui != BORD:
        s["orgs"][qui]["opinion"] = min(100, s["orgs"][qui]["opinion"] + 10)
    return B.fait(s, m, "demantelement", _lieu(s, qui), f"{_nom(s, qui)} {_verbe(s, qui, 'démonte ses', 'démontent leurs')} armes devant témoins : {REGIMES[regime][0]}", regime=regime, **({} if qui == BORD else {"qui": qui}))


def employer(s, m, qui, regime, habitat, r):
    """La frappe que tout devait empêcher. Rend le fait, ou None si l'on n'en a pas, ou plus."""
    y = s["habitats"].get(habitat)
    if not titre(s, qui, regime) or not y:
        return None
    victime = B.maison(s, y["proprio"])
    morts = round(min(PIRE, y["population"] * 1000 * REGIMES[regime][4]) * r.uniform(0.5, 1))
    reveler(s, m, qui, regime)
    s["armes"]["detenteurs"][regime][qui]["voie"] = "frappe"  # plus aucun titre ne couvre celui qui a frappé
    n = B.fait(s, m, "frappe", y["region"], f"{_nom(s, qui)} {_verbe(s, qui, 'frappe', 'frappent')} {y['nom']} : {REGIMES[regime][0]}, {morts:_} morts".replace("_", " "), habitat=habitat, morts=morts, contre=victime, regime=regime, **({} if qui == BORD else {"qui": qui}))
    B.endommager(s, m, habitat, {k: v // 2 + 1 for k, v in y["defenses"].items()}, 55, morts, y["drones"] // 2, y["automates"] // 2, y["garnison"] // 2, None if qui == BORD else qui)
    s["population"][y["region"]] = max(0.001, s["population"][y["region"]] - morts / 1e6)
    _inquieter(s, m, qui, regime, 3, n["id"])
    if FACTION.get(y["region"]):
        H.modifier(m, f"{FACTION[y['region']]}.soutien", -8, n["id"])
    return n


# --- Un mois -----------------------------------------------------------------------------
def nouveau(s, m, r):
    """Au départ, quelques États de la Terre détiennent des armes nucléaires depuis deux siècles."""
    s["armes"] = {"detenteurs": {g: {} for g in REGIMES}, "programmes": {}, "traites": {}}
    etats = sorted((o for o in au(s, "Terre") if org(s, o).genre == "etat"), key=lambda o: (-s["orgs"][o]["influence"], o))
    for o in etats[:6]:
        if "desarmement" not in s["orgs"][o].get("politiques", ()) and (r.random() < 0.6 or o == etats[0]):
            s["armes"]["detenteurs"]["nucleaire"][o] = {"voie": "heritage", "aupres": None, "depuis": -r.randint(600, 2400), "secret": r.random() < 0.15}
    for o in sorted(au(s, "Ceinture")):
        for g in REPANDUS:
            if s["orgs"][o]["culture"]["vie"] < 20 and r.random() < CEINTURE:
                s["armes"]["detenteurs"][g][o] = {"voie": "programme", "aupres": None, "depuis": -r.randint(12, 240), "secret": r.random() > AVOUE}


def _sait_faire(s, o, regime, monde):
    technos = REGIMES[regime][1]
    return not technos or bool(monde) and any(t in monde.connues and (t not in s["savoirs"] or o in s["savoirs"][t]) for t in technos)


def _vouloir(s, m, r, monde, o):
    """Un gouvernement qui a peur en veut une. Un voisin armé fait plus peur que tout."""
    x, e = org(s, o), s["orgs"][o]
    if x.genre not in ETATS or "desarmement" in e.get("politiques", ()) or any(p == o for p, _ in map(_couper, s["armes"]["programmes"])):
        return
    peur = 0.6 * B.menace(m, x.lieu) - 0.25 * e["culture"]["vie"] + (15 if o in s["pouvoir"].values() else -12)
    for g in sorted(REGIMES, key=lambda g: REGIMES[g][3]):
        if titre(s, o, g) or not _sait_faire(s, o, g, monde):
            continue
        ennemis = sum(s["ententes"][H.paire(o, b)] < -30 for b in detenteurs(s, g) if b in s["orgs"] and b != o)
        if r.random() * 100 > peur + 9 * min(3, ennemis) - 12 * (o in s["armes"]["traites"].get(g, ())) - 20:
            continue
        ouvertes = [v for v in voies(s, m, o, g) if not v["manque"] and v["voie"] != "vol" and v["prix"] <= B.bourse(s, o)]
        if ouvertes and r.random() < 0.4:
            v = r.choice(ouvertes)
            obtenir(s, m, o, g, v["voie"], v["aupres"])
        elif B.bourse(s, o) > 25:
            B.bourse(s, o, -20)
            s["armes"]["programmes"][f"{o}|{g}"] = {"fin": m["mois"] + round(REGIMES[g][2] * r.uniform(0.7, 1.5)), "connu": False}
        return


def _couper(cle):
    return cle.split("|")


def _programmes(s, m, r):
    for cle, p in list(s["armes"]["programmes"].items()):
        o, g = _couper(cle)
        if o not in s["orgs"] or "desarmement" in s["orgs"][o].get("politiques", ()) and "entorse" not in p:
            del s["armes"]["programmes"][cle]
            continue
        nom, l = REGIMES[g][0], org(s, o).lieu
        if not p["connu"] and r.random() < 0.012:  # des images, un transfuge, une livraison étrange
            p["connu"] = True
            n = B.fait(s, m, "programme_arme", l, f"{org(s, o).nom} {A.verbe(s, o, 'prépare', 'préparent')} en secret des {nom} {OU[l]} ; il reste peut-être le temps de l'empêcher", qui=o, regime=g)
            _inquieter(s, m, o, g, 0.5, n["id"])
        if m["mois"] >= p["fin"]:
            del s["armes"]["programmes"][cle]
            obtenir(s, m, o, g, "programme")
            if "entorse" in p:  # personne n'annonce une arme interdite : voir entorses.py
                s["armes"]["detenteurs"][g][o]["entorse"] = p["entorse"]
            elif p["connu"] or r.random() < 0.5:  # une arme que personne ne connaît ne fait peur à personne
                s["armes"]["detenteurs"][g][o]["secret"] = False
                _quitter(s, o, g)
                n = B.fait(s, m, "essai", l, f"{org(s, o).nom} {A.verbe(s, o, 'annonce', 'annoncent')} un premier essai réussi : {nom}", qui=o, regime=g)
                _inquieter(s, m, o, g, 1, n["id"])


def _traites(s, m, r):
    """Assez de gouvernements signent, et l'arme devient hors la loi pour qui n'a pas de titre. Un traité peut aussi mourir."""
    for g in REGIMES:
        tetes = list(dict.fromkeys(s["pouvoir"].values()))
        if g in s["armes"]["traites"]:
            s["armes"]["traites"][g] = [o for o in s["armes"]["traites"][g] if o in s["orgs"]]
            restent = [o for o in tetes if o in s["armes"]["traites"][g]]
            for o in tetes:
                if o not in restent and (not titre(s, o, g) or titre(s, o, g)["voie"] in EN_REGLE) and s["orgs"][o]["culture"]["vie"] > -10 and r.random() < 0.05:
                    s["armes"]["traites"][g].append(o)
            if not restent and r.random() < 0.05:
                del s["armes"]["traites"][g]
                B.fait(s, m, "traite_rompu", "Terre", f"plus aucun gouvernement ne se dit lié par le traité sur une famille d'armes : {REGIMES[g][0]}", regime=g)
        elif detenteurs(s, g) and r.random() < 0.006 * REGIMES[g][3] / 100 * min(4, len(detenteurs(s, g))):
            pour = [o for o in tetes if s["orgs"][o]["culture"]["vie"] > 0 or "desarmement" in s["orgs"][o].get("politiques", ())]
            if len(pour) >= 3:
                s["armes"]["traites"][g] = pour
                B.fait(s, m, "traite_armes", "Terre", f"{len(pour)} gouvernements signent un traité : hors de leur contrôle, nul ne détiendra plus une famille d'armes ({REGIMES[g][0]})", regime=g, qui=pour[0])


def _voler(s, m, r):
    """Un réseau clandestin tente un dépôt. Il échoue presque toujours, et cela se sait."""
    reseaux = [o for o in s["orgs"] if org(s, o).genre == "reseau" and s["orgs"][o]["influence"] > 25]
    if not reseaux:
        return
    o, g = r.choice(reseaux), r.choice(list(REGIMES))
    cibles = [v for v in voies(s, m, o, g) if v["voie"] == "vol"]
    if not cibles:
        return
    v = min(cibles, key=lambda v: (v["force"], v["aupres"]))
    if r.random() < 60 / (60 + v["force"]):
        obtenir(s, m, o, g, "vol", v["aupres"])
    else:
        s["orgs"][o]["influence"] = max(3, s["orgs"][o]["influence"] - 8)
        if not s["armes"]["detenteurs"][g][v["aupres"]]["secret"]:
            B.fait(s, m, "vol_arme", _lieu(s, v["aupres"]), f"{org(s, o).nom} {A.verbe(s, o, 'échoue', 'échouent')} devant un dépôt {de(org(s, v['aupres']))} ; il y avait là des {REGIMES[g][0]}", qui=o, contre=v["aupres"], regime=g, reussi=False)


def _heriter(s, m, r):
    """Quand un détenteur disparaît, on ne retrouve pas toujours tout."""
    for g, siens in s["armes"]["detenteurs"].items():
        for o in [o for o in siens if o != BORD and o not in s["orgs"]]:
            x = siens.pop(o)
            reseaux = [b for b in s["orgs"] if org(s, b).genre == "reseau" and b not in siens]
            if reseaux and r.random() < 0.3:
                siens[r.choice(reseaux)] = {"voie": "vol", "aupres": None, "depuis": m["mois"], "secret": True}
                x["secret"] or B.fait(s, m, "vol_arme", "Terre", f"un détenteur d'armes a disparu, et le compte n'y est pas : {REGIMES[g][0]}", regime=g)
            else:
                b = s["pouvoir"]["ONU"]
                siens.setdefault(b, {"voie": "autorisation", "aupres": b, "depuis": m["mois"], "secret": x["secret"]})


def avancer(s, m, r, monde=None):
    _heriter(s, m, r)
    _programmes(s, m, r)
    _traites(s, m, r)
    if r.random() < 0.05:
        _vouloir(s, m, r, monde, r.choice(sorted(o for o in s["orgs"] if org(s, o).genre in ETATS)))
    if r.random() < 0.006:
        _voler(s, m, r)
    for g, siens in s["armes"]["detenteurs"].items():
        for o, x in list(siens.items()):
            if x["secret"] and o != BORD and r.random() < 0.006:
                reveler(s, m, o, g)
            elif o != BORD and "entorse" not in x and "desarmement" in s["orgs"][o].get("politiques", ()) and r.random() < 0.1:
                rendre(s, m, o, g)
            elif x["voie"] == "partage" and o != BORD and x["aupres"] in s["orgs"] and s["ententes"][H.paire(o, x["aupres"])] < 10 and r.random() < 0.1:
                rendre(s, m, o, g)  # l'allié reprend ce qu'il avait confié
            elif o != BORD:
                _frapper(s, m, r, o, g)


def _frapper(s, m, r, o, g):
    """Presque jamais. Il faut une haine, peu de scrupules, et une cible qui ne peut pas répondre."""
    if s["orgs"][o]["culture"]["vie"] > 0 or r.random() > 0.0008 * (3 if org(s, o).genre == "reseau" else 1):
        return
    cibles = [k for k, y in s["habitats"].items() if not y.get("secret") and y["region"] != org(s, o).lieu and (b := B.maison(s, y["proprio"])) in s["orgs"] and b != o and s["ententes"][H.paire(o, b)] < -45
              and not any(titre(s, b, k2) for k2 in REGIMES)]
    if cibles:
        employer(s, m, o, g, r.choice(cibles), r)
