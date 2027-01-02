"""Ce que dit le capitaine, et à qui.

Le capitaine tient la radio : accoster, transmettre, acheter, vendre, prendre ou remettre des détenus, parler à des preneurs
d'otages, demander une reddition, faire un discours. Chaque sujet a une condition, une chance et des suites dans le monde.
La chance dépend de ce que l'interlocuteur pense de nous, et de la meilleure voix du bord : négociation, charisme, politique,
communication (voir fautes.aptitude).

`interlocuteurs(c)`, `sujets(c, id)`, `parler(c, id, cle, choix)`. La réponse met le temps de la lumière à revenir : `attend`,
en minutes. De loin, rien n'est joué à l'envoi : `recevoir(c)`, que l'horloge du bord appelle, tire la réponse et applique ses
effets quand elle arrive. Avant, on ne sait rien, et rien n'a changé. Sans horloge (au terminal, à la journée), tout tient dans le jour.

Un corsaire ou un pirate ne parle à ses ennemis que de loin et sous un prétexte (voir `pretexter`).
"""

from math import ceil, dist
from random import Random

from societe import catalogue as O
from societe import factions as FA
from societe import habitats as B
from societe import orbites as R
from societe import reseau as SO
from societe import servitude as SV
from technologies.bord import Refus
from technologies.catalogue import TECHNOS

from . import detours as DT
from . import allegeance as A
from . import carte as CA
from . import contenu as C
from . import fautes as F
from . import histoire as H
from . import horloge as HOR
from . import identifiants as IDS
from . import savoir as S
from . import travaux as T
from . import prises as PR
from .vaisseau import Interdit

PRIX = {"eau": 8, "azote": 12, "métaux": 15, "carburant": 18, "vivres": 20, "pièces": 60, "médicaments": 150}  # crédits par tonne, au cours 100
TONNES_PAR_POINT_STOCK = 25
PAR_SOUTE, SANS_SOUTE = 8, 4     # tonnes de marchandises
QUANTITES = (5, 20, 50)
MARGE = 0.12                     # ce que garde le marchand, avant négociation
ACCES = 180                      # jours d'un droit d'accostage
REPOS = {"discours": 60, "accostage": 15, "donnees": 20, "vendre_techno": 10, "acheter_techno": 5, "prendre_detenus": 45, "otages": 3, "reddition": 3, "abordage": 5}
VOISINS = 5
PALIERS_CHANCE = ((25, "peu probable"), (50, "incertain"), (75, "probable"), (101, "presque acquis"))
HUMEURS = ((-40, "hostile"), (-10, "froide"), (15, "neutre"), (45, "cordiale"), (999, "amicale"))
SECRET_TECHNO = 2                # palier à partir duquel l'ONU n'aime pas que l'on vende
CONNU = 10            # contact à partir duquel on n'est plus un inconnu pour les gens de cet organisme
PEINES = ("un pirate", "une passeuse", "un faussaire", "un déserteur", "une saboteuse", "un comptable en fuite", "une journaliste recherchée", "un prédicateur interdit")


# --- Qui l'on peut joindre -----------------------------------------------------------------
def ennemi(c, f):
    """Un pavillon que les autorités de cette faction arrêteraient à vue."""
    if c.onu or f == c.allegeance["camp"]:
        return False
    camp = c.allegeance["camp"]
    return c.relations[f] <= A.RANCUNE or c.allegeance["statut"] == "pirate" and f != "Ceinture" or camp and c.allegeance["statut"] == "corsaire" and c.monde["hostilite"][H.paire(camp, f)] >= 40


def _faction(c, o):
    return O.FACTION.get(O.org(c.societe, o).lieu, "ONU") if o in c.societe["orgs"] else "ONU"


def _humeur(n):
    return next(nom for seuil, nom in HUMEURS if n < seuil)


def estime(c, o):
    """Ce que cet organisme pense de nous, de -100 à 100 : son contact, et sa faction."""
    if o not in c.societe["orgs"]:
        return 0
    pretexte = F.etat(c)["pretexte"]
    if pretexte and ennemi(c, _faction(c, o)):  # il parle à quelqu'un d'autre
        return PRETEXTES[pretexte]["estime"]
    f = _faction(c, o)
    return max(-100, min(100, T.contact(c, o) + max(-40, min(30, c.relations[f] // 2))))


def _delai(place, nous):
    return round(O.minutes(dist(nous, place)), 1)


def interlocuteurs(c, aussi=None):
    """[{id, nom, lieu, camp, genre, delai_min, humeur, org}], du plus utile au moins utile.

    aussi : quelqu'un que l'on garde en ligne, même si une parole vient de changer l'ordre de la liste."""
    s, quand = c.societe, R.mois_du_jour(c.societe, c.jour)
    nous, r, m = CA.notre_position(c), [], c.mission and c.mission["contenu"]
    port = None if m else c.lieu

    def ajouter(id_, nom, lieu, genre, o, place):
        camp = O.org(s, o).camp if o in s["orgs"] else ""
        r.append({"id": id_, "nom": nom, "lieu": lieu, "camp": camp, "genre": genre, "delai_min": 0.0 if place is None else _delai(place, nous), "humeur": _humeur(estime(c, o)), "org": o})

    if m and _combat(c):
        o = _adverse(c)
        ajouter("adversaire", m["etapes"][_combat(c)[0]].get("opposant") or "celui qui vous barre la route", "tout près", "adversaire", o, None)
        ajouter("bord", "votre équipage", "à bord", "equipage", "", None)
    ports = [port] if port else [m["vers"], m["de"]]
    for l in [*ports, *(l for l in C.LIEUX if l not in ports)]:
        ajouter(f"port:{l}", f"l'autorité du port, {l}", l, "port", s["pouvoir"][C.LIEUX[l]["faction"]], None if l == port else R.position(s, l, quand))
    if m and m.get("client") in s["orgs"]:
        l = O.org(s, m["client"]).lieu
        ajouter(f"org:{m['client']}", O.org(s, m["client"]).nom, l, O.org(s, m["client"]).genre, m["client"], None if l == port else R.position(s, l, quand))
    voisins = sorted(B.escales(s), key=lambda h: (dist(nous, R.position(s, h["corps"], quand)), h["id"]))[:VOISINS]
    voisins += [h for h in B.escales(s) if f"hab:{h['id']}" == aussi and h not in voisins]
    for h in voisins:
        o = B.maison(s, h["proprio"])
        ajouter(f"hab:{h['id']}", h["nom"], h["region"], "habitat", o, None if port and h["region"] == port else R.position(s, h["corps"], quand))
    vus = {x["id"] for x in r}
    connus = sorted((o for o in c.contacts if o in s["orgs"] and f"org:{o}" not in vus), key=lambda o: (-abs(c.contacts[o]), o))[:VOISINS]
    ici = sorted(O.au(s, port), key=lambda o: (-s["orgs"][o]["influence"], o))[:VOISINS] if port else []
    en_ligne = [aussi[4:]] if aussi and aussi.startswith("org:") and aussi[4:] in s["orgs"] else []
    for o in dict.fromkeys([*connus, *ici, *en_ligne]):
        l = O.org(s, o).lieu
        if f"org:{o}" not in vus:
            ajouter(f"org:{o}", O.org(s, o).nom, l, O.org(s, o).genre, o, None if l == port else R.position(s, l, quand))
    navires = [n for n in CA.carte(c)["navires"] if n.get("proprio") in s["orgs"]]
    for n in sorted(navires, key=lambda n: (dist(nous, (n["x"], n["y"], n["z"])), n["id"]))[:3]:
        ajouter(f"nav:{n['id']}", n["nom"], "en route", "navire", n["proprio"], (n["x"], n["y"], n["z"]))
    return r


def _trouver(c, id_):
    x = next((x for x in interlocuteurs(c, id_) if x["id"] == id_), None)
    if not x:
        raise Interdit("Personne ne répond à ce nom. Tapez radio.")
    return x


# --- La voix -------------------------------------------------------------------------------
def chance(c, o, *competences, base=45):
    """De 3 à 97 : ce que vaut une demande, selon l'estime et la meilleure voix du bord."""
    voix = sum(F.aptitude(c, k) for k in competences) / len(competences) if competences else 0.5
    parole = 6 if c.onu else 0
    return round(max(3, min(97, base + 0.45 * estime(c, o) + 45 * (0.6 * voix + 0.4 * F.aptitude(c, "charisme") - 0.4) + parole)))


def mot(n):
    return next(nom for seuil, nom in PALIERS_CHANCE if n < seuil)


def _tirer(c, *cles):
    return H.tirage(c.graine, "radio", c.jour, *cles) % 100


def _repos(c, id_, cle):
    """Jours avant de pouvoir reparler de cela à la même personne."""
    return max(0, F.etat(c)["paroles"].get(f"{id_}|{cle}", -999) + REPOS.get(cle, 0) - c.jour)


def _option(cle, nom, texte="", refus="", n=None):
    return {"cle": str(cle), "nom": nom, "texte": texte, "refus": refus, **({"chance": mot(n)} if n is not None else {})}


# --- Accoster ------------------------------------------------------------------------------
def acces(c, lieu):
    """Ce port, ou cet habitat, nous a-t-il donné le droit de venir ?"""
    return F.etat(c)["acces"].get(lieu, -1) >= c.jour


def _cible(x):
    return x["id"].split(":", 1)[1]


def _droits(c):
    return 150 + 100 * c.rang


def _accueil(c, x):
    """(bonus, phrase) : ce qu'un lieu habité fait de nous. S'il ne nous connaît pas, sa politique envers les inconnus décide."""
    h = _cible(x)
    if x["genre"] != "habitat" or h not in FA.etat(c.societe)["lieux"]:
        return 0, ""
    souvenir = FA.etat(c.societe)["liens"].get(f"{h}|{H.PAROLE}", 0)
    if souvenir:
        return souvenir // 2, "Ils se souviennent de vous."
    if abs(T.contact(c, x["org"])) >= CONNU:
        return 0, ""
    dit, bonus = FA.INCONNU[FA.accueil(c.societe, c.monde, h)]
    return bonus, f"Un vaisseau inconnu, ici : {dit}."


def _s_accostage(c, x):
    if x["genre"] not in ("port", "habitat"):
        return None
    lieu, o = _cible(x), x["org"]
    ouvert = acces(c, lieu) or x["genre"] == "port" and not A.refuse(c, lieu)
    if A.arme_refusee(c, lieu) and x["genre"] == "port":
        return "Demander à accoster", "", [_option("demander", "Demander", refus="ce que vous avez en soute vous ferme ce port")], ""
    bonus, dit = _accueil(c, x)
    n = chance(c, o, "negociation", "communication", base=50 + bonus)
    return "Demander à accoster", f"Un quai, et la promesse que l'on ne vous y attendra pas avec des menottes. {dit}".strip(), [
        _option("demander", "Demander simplement", n=n), _option("payer", f"Proposer de payer le quai : {_droits(c)} crédits", refus="" if c.credits >= _droits(c) else "caisse insuffisante", n=min(97, n + 25)),
        _option("urgence", "Parler d'une avarie", "Un port ne refuse pas une avarie. Il la vérifie.", n=min(97, n + 15))], "ce lieu vous est déjà ouvert" if ouvert else ""


def _p_accostage(c, x, choix):
    lieu, n = _cible(x), {"demander": 0, "payer": 25, "urgence": 15}[choix] + chance(c, x["org"], "negociation", "communication", base=50 + _accueil(c, x)[0])
    if choix == "payer":
        c.credits -= _droits(c)
    if _tirer(c, x["id"], "accostage") >= n:
        if choix == "urgence":
            T.lier(c, x["org"], -4)
            return "Un remorqueur vient regarder votre avarie. Il ne la trouve pas.", ["On se souviendra de cette panne-là."]
        return "« Restez à distance. » La phrase est enregistrée, pas la voix.", []
    F.etat(c)["acces"][lieu] = c.jour + ACCES
    T.lier(c, x["org"], 1)
    return "« Quai sept. Vous avez de la lumière à bâbord. »", [f"{x['nom']} vous est ouvert pendant {ACCES} jours."]


# --- Transmettre ---------------------------------------------------------------------------
def _nouvelles(c, lieu):
    """Les faits sûrs que ce lieu n'a pas encore bien entendus : [nouvelle]."""
    s, ici = c.societe, O.au(c.societe, lieu)
    return [n for n in reversed(s["nouvelles"]) if n["vrai"] and SO.BORD in n["recues"] and n["recues"][SO.BORD][1] >= SO.CROIRE and n.get("lieu") != lieu and sum(o in n["recues"] and n["recues"][o][1] >= 60 for o in ici) < len(ici) / 2][:3]


def _region(c, x):
    return x["lieu"] if x["lieu"] in O.LIEUX else c.lieu


def _s_donnees(c, x):
    if x["genre"] in ("adversaire", "equipage"):
        return None
    lieu = _region(c, x)
    n = chance(c, x["org"], "communication", "negociation", base=40)
    r = [_option("journal", "Envoyer votre journal de bord", "Dates, positions, visages : rien de secret, et rien d'arrangé.")]
    r += [_option(f"fait{n_['fait']}", "Raconter ce que vous savez", n_["texte"]) for n_ in _nouvelles(c, lieu) if n_.get("fait") is not None]
    r.append(_option("demander", "Demander leurs registres", "Ce qui s'est vraiment passé chez eux, d'après eux.", n=n))
    return "Transmettre ou demander des données", "Par les ondes, on peut être entendu par d'autres. À quai, non.", r, ""


def _p_donnees(c, x, choix):
    s, lieu, o = c.societe, _region(c, x), x["org"]
    if choix == "journal":
        s["peuples"][lieu]["information"] = F._borne(s["peuples"][lieu]["information"] + 1.5)
        T.lier(c, o, 2)
        c.service += 1
        return "« Reçu. Vous écrivez l'heure de vos repas ? » Oui. C'est à cela que l'on reconnaît un vrai journal.", [f"{H.maj(O.OU[lieu])}, on sait un peu mieux ce qui est vrai."]
    if choix.startswith("fait"):
        fait = int(choix[4:])
        SO.temoigner(s, c.monde, fait, lieu, True)
        s["peuples"][lieu]["information"] = F._borne(s["peuples"][lieu]["information"] + 2)
        T.lier(c, o, 2)
        c.service += 2
        return "On vous fait répéter une fois, lentement. Puis on vous croit.", [f"{H.maj(O.OU[lieu])}, tout le monde tient désormais cette nouvelle pour sûre."]
    if _tirer(c, x["id"], "donnees") >= chance(c, o, "communication", "negociation", base=40):
        return "« Nos registres sont en cours de vérification. » Ils le sont depuis neuf ans.", []
    from . import receptions_evenements as REC
    lus = []
    for n in s["nouvelles"]:
        if n.get("lieu") == lieu and (SO.BORD not in n["recues"] or n["recues"][SO.BORD][1] < 90):
            n["recues"][SO.BORD] = [c.monde["mois"], 92, SO.EXACTE, o]
            REC.attester_reception(c, n, lieu, canal="registre transmis")
            lus.append(n["texte"])
    return "Un fichier long, mal rangé, plein de fautes. Il a l'air vrai.", [f"Confirmé : {t}" for t in lus[-3:]] or ["Rien que vous ne sachiez déjà."]


# --- Marchandises --------------------------------------------------------------------------
def soute(c):
    return F.etat(c)["soute"]


def capacite(c):
    return SANS_SOUTE + PAR_SOUTE * c.vaisseau.nombre("soute")


def tonnage(c):
    return round(sum(soute(c).values()), 1)


def cours(c, lieu, q, achat):
    """Crédits par tonne, ici, dans ce sens. Bien négocier efface la marge du marchand."""
    marge = MARGE * (1 - F.aptitude(c, "negociation"))
    return PRIX[q] * c.societe["marche"]["prix"][lieu].get(q, 100) / 100 * (1 + marge if achat else 1 - marge)


def _ventes(c, lieu):
    """Ce qui se fabrique dans cette région, donc s'y achète : [ressource]."""
    s = c.societe
    ici = {q for q, vendeurs in s["vendeurs"].items() if any(v.split("@")[1] == lieu for v in vendeurs)}
    return sorted(q for q in ici | set(s["stocks"].get(lieu, {})) if q in PRIX)


def _au_quai(c, x):
    if c.mission:
        return "il faut être à quai pour charger"
    return "" if _region(c, x) == c.lieu else f"il faut être à quai {O.OU.get(_region(c, x), '')}".strip()


def _s_acheter(c, x):
    if x["genre"] in ("adversaire", "equipage", "navire"):
        return None
    lieu, refus, r = _region(c, x), _au_quai(c, x), []
    for q in _ventes(c, lieu):
        p = cours(c, lieu, q, True)
        for n in QUANTITES:
            manque = "soute pleine" if tonnage(c) + n > capacite(c) else "caisse insuffisante" if p * n > c.credits else ""
            if n == QUANTITES[0] or not manque:
                r.append(_option(f"{q}|{n}", f"{n} t, {q}", f"{round(p * n)} crédits, {round(p)} la tonne", manque))
    return "Acheter des marchandises", f"Soute : {tonnage(c)} t sur {capacite(c)}.", r, refus or ("" if r else "rien à vendre ici")


def _p_acheter(c, x, choix):
    q, n = choix.split("|")
    n, lieu = int(n), _region(c, x)
    prix = round(cours(c, lieu, q, True) * n)
    c.credits -= prix
    soute(c)[q] = round(soute(c).get(q, 0) + n, 1)
    _bouger(c, lieu, q, -n)
    return "Des bras, un treuil, une signature. La soute sent autre chose, maintenant.", [f"{n} t en soute ({q}), {prix} crédits."]


def _bouger(c, lieu, q, n):
    """Cent tonnes ne nourrissent pas une planète, mais un port les remarque."""
    stock = c.societe["stocks"].get(lieu, {})
    if q in stock:
        stock[q] = F._borne(stock[q] + n / TONNES_PAR_POINT_STOCK)


def _interdite(c, lieu, q):
    """Vendre ici ce que l'embargo défend."""
    f = O.FACTION.get(lieu)
    return f in c.monde["embargos"] and H.BESOINS[f][0] == q


def _s_vendre(c, x):
    if x["genre"] in ("adversaire", "equipage", "navire"):
        return None
    lieu, refus, r = _region(c, x), _au_quai(c, x), []
    for q, n in soute(c).items():
        if n > 0:
            p = cours(c, lieu, q, False)
            for k in dict.fromkeys([*(k for k in QUANTITES if k < n), n]):
                r.append(_option(f"{q}|{k}", f"{k} t, {q}", f"{round(p * k)} crédits" + (", malgré l'embargo" if _interdite(c, lieu, q) else "")))
    return "Vendre des marchandises", "Ce que vous avez en soute, au cours du jour.", r, refus or ("" if r else "votre soute est vide")


def _p_vendre(c, x, choix):
    q, n = choix.split("|")
    n, lieu, r = float(n), _region(c, x), []
    prix = round(cours(c, lieu, q, False) * n * (1.4 if _interdite(c, lieu, q) else 1))
    if _interdite(c, lieu, q):
        f = O.FACTION[lieu]
        if c.onu:
            F.commettre(c, "contrebande", 30, "avoir vendu des marchandises sous embargo", envers=c.societe["pouvoir"]["ONU"], complice=x["org"], preuve=35)
        c.relations[f] += 1 + round(n / 20)
        r.append(f"{H.maj(O.OU[lieu])}, on n'oubliera pas qui a forcé l'embargo.")
    soute(c)[q] = round(soute(c)[q] - n, 1)
    if soute(c)[q] <= 0:
        del soute(c)[q]
    c.encaisser(prix)
    _bouger(c, lieu, q, n)
    T.lier(c, x["org"], 1)
    return "On compte les caisses deux fois, et les crédits une seule.", [f"{prix} crédits.", *r]


# --- Techniques ----------------------------------------------------------------------------
def _prix_techno(c, t, vente):
    p = max(1, TECHNOS[t].palier)
    rare = 1 + 1 / (1 + len(SO.maitres(c.societe, t)))
    return round(700 * p ** 1.5 * rare * ((0.6 + 0.6 * F.aptitude(c, "negociation")) if vente else (1.7 - 0.5 * F.aptitude(c, "negociation"))) / 10) * 10


def _technos_a_vendre(c, o):
    s = c.societe
    return sorted((t for t, e in c.bord.etats.items() if e >= C.COMPRIS and TECHNOS[t].palier and not TECHNOS[t].generique and s["savoirs"].get(t, {}).get(o, 0) < 60), key=lambda t: (-TECHNOS[t].palier, t))[:5]


def _acheteur_de_techno(c, x):
    return x["org"] in c.societe["orgs"] and x["genre"] not in ("adversaire", "equipage", "navire")


def _s_vendre_techno(c, x):
    if not _acheteur_de_techno(c, x):
        return None
    o, r = x["org"], []
    caisse = c.societe["orgs"][o]["caisse"]
    for t in _technos_a_vendre(c, o):
        peur = min([0, *TECHNOS[t].camps().values()])
        texte = f"{_prix_techno(c, t, True)} crédits" + (". L'ONU ne vous l'a pas permis." if c.onu and TECHNOS[t].palier >= SECRET_TECHNO else "") + (" D'autres camps la craignent." if peur <= -4 else "")
        r.append(_option(t, TECHNOS[t].nom, texte, "ils n'ont pas de quoi payer" if caisse < 12 else "", chance(c, o, "negociation", "recherche", base=60)))
    return "Vendre une technique", "Ce que l'équipage comprend assez bien pour l'expliquer.", r, "" if r else "vous ne savez rien qu'ils ignorent"


def _p_vendre_techno(c, x, t):
    s, o, prix = c.societe, x["org"], _prix_techno(c, t, True)
    if _tirer(c, x["id"], "techno", t) >= chance(c, o, "negociation", "recherche", base=60):
        return "On vous remercie pour l'exposé. On n'achète pas. On a pris beaucoup de notes.", []
    c.encaisser(prix)
    B.bourse(s, o, -8)
    connus = s["savoirs"].setdefault(t, {})
    connus[o] = max(connus.get(o, 0), 70)
    T.lier(c, o, 6)
    r = [f"{prix} crédits. {H.maj(O.org(s, o).nom)} {'maîtriseront' if O.pluriel(O.org(s, o)) else 'maîtrisera'} bientôt cette technique."]
    for autre in [a for a in c.contacts if a in s["orgs"] and a != o and TECHNOS[t].camps().get(O.org(s, a).camp, 0) <= -4]:
        c.contacts[autre] = max(-100, c.contacts[autre] - 6)
        r.append(f"{H.maj(O.org(s, autre).nom)} l'{'apprennent' if O.pluriel(O.org(s, autre)) else 'apprend'}, et vous en {'veulent' if O.pluriel(O.org(s, autre)) else 'veut'}.")
    if c.onu and TECHNOS[t].palier >= SECRET_TECHNO:
        F.commettre(c, "fuite", 18 + 9 * TECHNOS[t].palier, f"avoir vendu une technique sans autorisation ({TECHNOS[t].nom.lower()})", envers=s["pouvoir"]["ONU"], complice=o, preuve=45)
    return "Trois heures de questions. À la fin, ils en savent un peu plus que vous sur ce que vous vendiez.", r


def _s_acheter_techno(c, x):
    if not _acheteur_de_techno(c, x):
        return None
    s, o, refus, r = c.societe, x["org"], _au_quai(c, x), []
    for t in [t for t in S.offre(c.bord, c.lieu) if s["savoirs"].get(t, {}).get(o, 0) >= 60][:5]:
        prix = _prix_techno(c, t, False)
        r.append(_option(t, TECHNOS[t].nom, f"{prix} crédits", "caisse insuffisante" if prix > c.credits else "", chance(c, o, "negociation", "recherche", base=50)))
    return "Acheter une technique", "Le vendeur seul saura la réparer, tant que l'équipage ne l'aura pas étudiée.", r, refus or ("" if r else "ils ne savent rien que vous puissiez employer")


def _p_acheter_techno(c, x, t):
    o, prix = x["org"], _prix_techno(c, t, False)
    if _tirer(c, x["id"], "achat", t) >= chance(c, o, "negociation", "recherche", base=50):
        return "« Nous vendons des machines, pas des secrets. » On vous fait visiter les machines.", []
    try:
        c.bord.acquerir(t, c.lieu)
    except Refus as e:
        raise Interdit(str(e)) from None
    c.credits -= prix
    B.bourse(c.societe, o, min(6, prix / 800))
    T.lier(c, o, 4)
    c._actualiser()
    return "Une mallette, un manuel, et une personne qui parle trop vite pendant deux heures.", [f"À bord : {TECHNOS[t].nom}. {prix} crédits."]


# --- Détenus -------------------------------------------------------------------------------
def places(c):
    return 2 + c.vaisseau.somme("passagers")


def _refus_garde(c, x):
    """L'autorisation radio, la région et le lieu de départ ne prouvent aucun passage."""
    lieu = _cible(x) if x["genre"] == "habitat" else x["lieu"]
    if x["genre"] not in ("port", "habitat") and x["id"] != f"org:{x['org']}":
        return "aucun dépositaire local"
    if x["org"] not in c.societe["orgs"]:
        return "autorité indisponible"
    if x["genre"] == "habitat":
        habitat = c.societe["habitats"].get(lieu)
        if not habitat or B.maison(c.societe, habitat["proprio"]) != x["org"]:
            return "la garde de cet habitat a changé"
    elif x["genre"] == "port":
        if lieu not in C.LIEUX or c.societe["pouvoir"][C.LIEUX[lieu]["faction"]] != x["org"]:
            return "l'autorité du port a changé"
    elif O.org(c.societe, x["org"]).lieu != lieu:
        return "l'organisme a changé de lieu"
    return PR.refus(c, lieu)


def _recu_garde(c, x, d, acte):
    """Un reçu par mouvement du dossier. Seul le détenteur conserve la personne."""
    from . import flotte, temoignages as TEM

    bord = flotte.assurer_coque(c)
    personne = IDS.assurer_personne(c, d)
    entree = acte == "embarquer"
    source = x["org"] if entree else bord
    destination = bord if entree else personne if acte == "liberer" else x["org"]
    reference = f"garde-{d['id']}-{'entree' if entree else 'sortie'}"
    TEM.verser_document(c, "garde", reference, acte, {
        "source": source, "destination": destination, "personne": personne, "nom": d["nom"],
        "quantite": 1, "interlocuteur": x["id"], "lieu": DT.port_amarrage(c),
        "moyen": "sas", "case": list(PR.sas(c)),
    }, destinataire=IDS.personne(c))
    return reference


def ecrouer(c, sorte, pour, valeur, nom=None, *, de=None):
    """Matérialiser le dossier confié par l'autorité locale à la remise effective."""
    if de is None:
        raise Interdit("La remise exige un dépositaire identifié.")
    refus = _refus_garde(c, de)
    e = F.etat(c)
    if refus or len(e["detenus"]) >= places(c):
        raise Interdit(refus or "vos cellules sont pleines")
    i = F.numero(c)
    n = H.tirage(c.graine, "detenu", i)
    d = {"id": i, "nom": nom or f"{C.PRENOMS[n % len(C.PRENOMS)]} {C.NOMS[n // 100 % len(C.NOMS)]}", "sorte": sorte, "pour": pour, "valeur": valeur, "jour": c.jour}
    d["entree"] = _recu_garde(c, de, d, "embarquer")
    e["detenus"].append(d)
    if c.mission:
        c.mission.setdefault("remises_garde", []).append(d["entree"])
    return d


def _reclame(s, o):
    x = O.org(s, o)
    return f"{H.maj(x.nom)} {'attendent' if O.pluriel(x) else 'attend'} cette personne {O.OU[x.lieu]}."


def _valeur(c):
    return 300 + 150 * c.rang


def _s_prendre(c, x):
    if x["genre"] not in ("port", "habitat") and not x["id"].startswith("org:"):
        return None
    refus = _refus_garde(c, x) or ("vos cellules sont pleines" if len(F.etat(c)["detenus"]) >= places(c) else "")
    r = [_option("transferer", "Conduire un détenu à ceux qui le réclament", f"{_valeur(c)} crédits à la remise, ailleurs."),
         _option("reclamer", "Réclamer quelqu'un au nom de l'ONU" if c.onu else "Réclamer un des vôtres", "On le tient sans jugement.", n=chance(c, x["org"], "negociation", "droit", base=35))]
    return "Prendre un détenu en charge", f"Cellules : {len(F.etat(c)['detenus'])} sur {places(c)}.", r, refus


def _p_prendre(c, x, choix):
    s, r = c.societe, Random(f"{c.graine}|ecrou|{c.jour}|{x['id']}")
    if choix == "reclamer":
        if _tirer(c, x["id"], "reclamer") >= chance(c, x["org"], "negociation", "droit", base=35):
            T.lier(c, x["org"], -2)
            return "« Quel détenu ? » Derrière la vitre, quelqu'un vous fait signe, puis cesse.", []
        d = ecrouer(c, "un détenu sans jugement", s["pouvoir"]["ONU"], round(_valeur(c) * 0.6), de=x)
        T.lier(c, x["org"], -4)
        c.service += 3
        return "Une porte, un couloir, une autre porte. On vous rend quelqu'un, et ses lacets dans un sachet.", [f"À bord : {d['nom']}."]
    ailleurs = sorted(o for o in s["orgs"] if O.org(s, o).genre in ("etat", "cite", "onu", "corporation") and O.org(s, o).lieu not in (c.lieu, "Confins"))
    pour = r.choice(ailleurs)
    d = ecrouer(c, r.choice(PEINES), pour, _valeur(c), de=x)
    return "On vous remet une personne, un dossier, et la clé des menottes. Le dossier est plus lourd.", [f"À bord : {d['nom']}, {d['sorte']}. {_reclame(s, pour)}"]


def _s_remettre(c, x):
    detenus = F.etat(c)["detenus"]
    if not detenus or x["org"] not in c.societe["orgs"] or x["genre"] in ("adversaire", "navire"):
        return None
    o, r = x["org"], []
    esclave = SV.degre(c.societe, o) >= SV.ACHETE and not c.onu
    for d in detenus:
        if d["pour"] == o:
            r.append(_option(f"rendre|{d['id']}", f"Remettre {d['nom']}", f"{d['valeur']} crédits, comme convenu"))
        else:
            r.append(_option(f"liberer|{d['id']}", f"Laisser descendre {d['nom']}, libre", "Ceux qui l'attendent ne vous paieront pas."))
            if esclave:  # à l'ONU, il faut qu'une occasion se présente : voir occasions.py
                r.append(_option(f"vendre|{d['id']}", f"Vendre {d['nom']}", f"{d['valeur'] * 4} crédits"))
    return "Remettre un détenu", "Une cellule de moins, une signature de plus.", r, _refus_garde(c, x)


def _p_remettre(c, x, choix):
    quoi, i = choix.split("|")
    e, o, s = F.etat(c), x["org"], c.societe
    d = next((d for d in e["detenus"] if d["id"] == int(i)), None)
    refus = _refus_garde(c, x)
    if refus or not d:
        raise Interdit(refus or "cette personne n'est plus sous votre garde")
    _recu_garde(c, x, d, quoi)
    e["detenus"].remove(d)
    if quoi != "liberer":
        s["orgs"][o].setdefault("detenus", []).append(d)
    if quoi == "rendre":
        c.encaisser(d["valeur"])
        T.lier(c, o, 6)
        c.relations[_faction(c, o)] += 1
        c.service += 3
        sort = s["orgs"][o]["culture"]["vie"]
        return "On signe. On l'emmène. " + ("Un médecin l'attendait." if sort > 20 else "Personne ne lui a demandé son nom." if sort > -20 else "On baisse les stores avant votre départ."), [f"{d['valeur']} crédits."]
    if quoi == "vendre":
        c.encaisser(d["valeur"] * 4)
        T.lier(c, o, 4)
        F.commettre(c, "traite", 85, "avoir vendu un prisonnier", envers=d["pour"], complice=o, preuve=55)
        for p in c.equipage.values():
            p["confiance"] = max(0, p["confiance"] - 50)
        return "On lui demande d'ouvrir la bouche, comme à un cheval. Vous signez avant la fin.", [f"{d['valeur'] * 4} crédits. À bord, on ne vous parle plus à table."]
    if d["pour"] in s["orgs"]:
        T.lier(c, d["pour"], -8)
        F.commettre(c, "trahison", 26, "avoir laissé partir un détenu confié", envers=d["pour"], preuve=50)
    for p in c.equipage.values():
        p["confiance"] = min(1000, p["confiance"] + 8)
    return f"{d['nom']} reste un moment au bas de la passerelle, à attendre que vous changiez d'avis.", []


def captures(c, m):
    """Bilan de la traversée. Une issue de contrat ne place personne en cellule."""
    if not c.mission or c.mission["contenu"] is not m:
        return None
    remises = c.mission.get("remises_garde")
    if not remises:
        return None
    noms = [d["nom"] for d in F.etat(c)["detenus"] if d.get("entree") and d["entree"] in remises]
    return "Toujours sous votre garde : " + ", ".join(noms) + "." if noms else None


def garder(c):
    """Chaque mois en cellule pèse sur le bord, et finit par trouver une porte. Rend des phrases."""
    r, e = [], F.etat(c)
    for d in list(e["detenus"]):
        if c.jour - d["jour"] < 60:
            continue
        for p in c.equipage.values():
            p["confiance"] = max(0, p["confiance"] - 4)
        if H.tirage(c.graine, "evasion", d["id"], c.monde["mois"]) % 100 < 12 * (1 - 0.6 * c.talent("securite")):
            e["detenus"] = [z for z in e["detenus"] if z is not d]
            r.append(f"La cellule de {d['nom']} est vide. La porte n'a pas été forcée.")
            if d["pour"] in c.societe["orgs"]:
                T.lier(c, d["pour"], -5)
    return r


# --- Avant de se battre --------------------------------------------------------------------
def _combat(c):
    """(rang, étape) de la prochaine scène où l'on peut se battre, ou None."""
    if not c.mission:
        return None
    etapes = c.mission["contenu"]["etapes"]
    return next(((i, etapes[i]) for i in range(max(0, c.mission["etape"]), len(etapes)) if etapes[i] and any("combat" in y for y in etapes[i].get("choix", ()))), None)


def _otages(c):
    m = c.mission and c.mission["contenu"]
    return bool(m) and (m.get("type") == "otages" or any(e and e.get("otages") for e in m["etapes"]))


def _adverse(c):
    """L'organisme derrière l'adversaire, quand on le connaît."""
    m = c.mission["contenu"]
    o = m.get("aupres") if m.get("voie") == "vol" else m.get("contre")
    return o if o in c.societe["orgs"] else ""


def _affaiblir(c, part, force=0):
    """Une parole bien dite rend le combat qui vient moins dur. part : de 0 à 1."""
    i, e = _combat(c)
    e["force"] = max(0, e.get("force", 0) - force)
    for y in e["choix"]:
        if "choc" in y["effets"]:
            y["effets"]["choc"] = max(20, round(y["effets"]["choc"] * (1 - part)))


def _s_otages(c, x):
    if x["genre"] != "adversaire" or not _otages(c):
        return None
    n = chance(c, "", "negociation", "communication", base=42)
    return "Négocier pour les otages", "Quelqu'un tient des gens. Quelqu'un d'autre l'écoute respirer.", [
        _option("echanger", "Proposer de l'air et des vivres contre des gens", "Deux jours, et une part de vos réserves.", n=min(97, n + 15)), _option("ecouter", "Le laisser parler", "Une nuit entière, sans rien promettre.", n=n),
        _option("promettre", "Promettre qu'il repartira libre", "Vous ne pourrez pas tenir les deux paroles.", n=min(97, n + 25)), _option("payer", f"Payer : {_valeur(c) * 3} crédits", refus="" if c.credits >= _valeur(c) * 3 else "caisse insuffisante", n=90)], ""


def _p_otages(c, x, choix):
    n = chance(c, "", "negociation", "communication", base=42) + {"echanger": 15, "ecouter": 0, "promettre": 25, "payer": 0}[choix]
    n = 90 if choix == "payer" else n
    if choix == "payer":
        c.credits -= _valeur(c) * 3
    if choix == "echanger":
        DT.retarder(c, 2)
    if _tirer(c, x["id"], "otages", choix) >= n:
        i, e = _combat(c)
        e["force"] = min(3, e.get("force", 0) + 1)
        return "La liaison se coupe. Quand elle revient, il y a une voix de moins derrière lui.", ["Il se méfie, et se retranche."]
    _affaiblir(c, 0.5, 1)
    c.mission["otages_sortis"] = c.mission.get("otages_sortis", 0) + 3 + _tirer(c, "sortis") % 9
    c.service += 4
    r = [f"{c.mission['otages_sortis']} personnes sont dehors."]
    if choix == "ecouter":
        c.mission["eclat"] = True
    if choix == "promettre":
        F.commettre(c, "mensonge", 16, "avoir promis la liberté à un preneur d'otages", preuve=60)
        r.append("Tout est enregistré, votre promesse aussi.")
    return "Une porte s'ouvre. Ils sortent en file, les mains sur les épaules de celui de devant.", r


def _s_reddition(c, x):
    if x["genre"] != "adversaire":
        return None
    n = chance(c, x["org"], "communication", "politique", base=25 + 8 * c.vaisseau.nombre("arme") - 10 * (_combat(c)[1].get("force") or 0))
    return "Demander qu'il se rende", "On ne demande cela qu'une fois. La deuxième, ce n'est plus une demande.", [
        _option("honneur", "Promettre un traitement décent", "Des noms sur une liste, et un médecin.", n=min(97, n + 8)), _option("menace", "Montrer vos armes", n=n + 5 if c.vaisseau.nombre("arme") else 5, refus="" if c.vaisseau.nombre("arme") else "vous n'en avez pas"),
        _option("verite", "Lui dire ce que ses chefs lui cachent", "Il faut quelqu'un qui connaisse son affaire.", n=n)], ""


def _p_reddition(c, x, choix):
    n = chance(c, x["org"], "communication", "politique", base=25 + 8 * c.vaisseau.nombre("arme") - 10 * (_combat(c)[1].get("force") or 0)) + {"honneur": 8, "menace": 5, "verite": 0}[choix]
    h = _tirer(c, x["id"], "reddition")
    if h >= n:
        return "Pas de réponse. Puis une seule phrase : « Nous avons des enfants, nous aussi. »", []
    if h < n / 2:
        _affaiblir(c, 0.9, 3)
        c.mission["eclat"] = True
        c.service += 5
        return "Ses feux s'éteignent un par un. Le dernier reste allumé longtemps.", ["Il ne se battra presque pas."]
    _affaiblir(c, 0.4, 1)
    return "On entend une dispute, puis une porte. Une partie des siens s'en va.", ["Ils seront moins nombreux."]


TONS = {"verite": ("Dire ce qui les attend, exactement", "Personne n'applaudit. On vérifie son casque deux fois.", 0.25, 25), "fierte": ("Leur dire ce qu'ils valent", "On se redresse. Même ceux qui n'y croient pas.", 0.3, 15),
        "colere": ("Leur dire ce qu'ont fait ceux d'en face", "Le bruit des culasses vous répond. Il faudra les retenir, ensuite.", 0.35, -10), "silence": ("Ne rien dire, et y aller le premier", "On vous suit. C'était cela, le discours.", 0.2, 30)}


def _s_abordage(c, x):
    if x["genre"] != "equipage":
        return None
    n = round(30 + 60 * F.aptitude(c, "charisme"))
    return "Parler avant l'abordage", "Ils sont dans le sas. Ils vous regardent.", [_option(k, t[0], n=n) for k, t in TONS.items()], ""


def _p_abordage(c, x, choix):
    _, suite, part, confiance = TONS[choix]
    reussi = _tirer(c, "abordage") < 30 + 60 * F.aptitude(c, "charisme")
    if not reussi and choix != "silence":
        for p in c.equipage.values():
            p["confiance"] = max(0, p["confiance"] - 8)
        return "Votre voix se casse sur le dernier mot. Quelqu'un tousse.", []
    _affaiblir(c, part)
    for p in c.equipage.values():
        p["confiance"] = min(1000, max(0, p["confiance"] + confiance))
    if choix == "colere":
        F.commettre(c, "violence", 12, "avoir excité ses gens avant un assaut", preuve=20)
    return suite, ["Ils entreront mieux préparés."]


# --- Discours ------------------------------------------------------------------------------
THEMES = {  # valeur défendue, ce que cela change pour les gens, mots
    "verite": ("verite", "information", 3, "Dire que l'on vous ment, et comment le vérifier"), "liberte": ("liberte", "repression", -3, "Parler de ceux que l'on enferme"), "partage": ("partage", "inegalites", -2, "Parler de ce que coûte l'air"),
    "vie": ("vie", "espoir", 3, "Demander que l'on arrête de compter les morts en pour cent"), "essor": ("essor", "espoir", 2, "Parler de ceux qui partent, et de ce qu'ils trouveront"), "ordre": ("liberte", "espoir", 1, "Demander du calme"),
}


def _s_discours(c, x):
    if x["genre"] not in ("port", "habitat"):
        return None
    n = chance(c, x["org"], "politique", base=35)
    r = [_option(k, t[3], n=n) for k, t in THEMES.items()]
    if x["genre"] == "habitat" and SV.d_un_habitat(c.societe, _cible(x)):
        r.insert(0, _option("abolition", "Lire à voix haute les contrats que l'on signe ici", "Ceux qui les ont signés écoutent aussi.", n=chance(c, "", "politique", "communication", base=30)))
    return "Faire un discours", "On vous donne la place, un micro, et dix minutes. " + ("Un officier de l'ONU n'est pas censé avoir d'avis." if c.onu else "Personne ne vous relira avant."), r, ""


def _p_discours(c, x, choix):
    s, m, lieu, o = c.societe, c.monde, _region(c, x), x["org"]
    h = _cible(x) if x["genre"] == "habitat" else None
    p = s["habitats"][h]["peuple"] if h else s["peuples"][lieu]
    if choix == "abolition":
        reussi = _tirer(c, x["id"], "discours") < chance(c, "", "politique", "communication", base=30)
        T.lier(c, o, -20)
        F.commettre(c, "reserve", 20, "avoir appelé des gens à ne plus obéir à leur contrat", envers=o, preuve=90) if c.onu else None
        p["colere"], p["espoir"] = F._borne(p["colere"] + 12), F._borne(p["espoir"] + 8)
        s["orgs"][o]["opinion"] = F._borne(s["orgs"][o]["opinion"] - 8)
        if reussi and s["orgs"][o]["opinion"] < 45:
            n = SV.abolir(s, m, o, "après un discours que tout le monde a entendu", lieu)
            return "Au milieu de la page six, quelqu'un commence à lire avec vous. Puis toute la place.", [f"{H.maj(n['texte'])}."] if n else []
        return "On coupe le micro. Vous finissez sans. Ceux du premier rang répètent pour ceux du fond.", ["Rien n'a changé ce soir. On parlera demain."]
    valeur, mesure, n, _ = THEMES[choix]
    sens = -1 if choix == "ordre" else 1
    if _tirer(c, x["id"], "discours") >= chance(c, o, "politique", base=35):
        return "On écoute poliment. Un haut-parleur répète votre dernière phrase, un ton trop bas.", []
    p[mesure] = F._borne(p[mesure] + n * (2 if h else 1))
    pour, contre = [], []
    for a in O.au(s, lieu):
        accord = sens * s["orgs"][a]["culture"][valeur]
        if abs(accord) > 25:
            T.lier(c, a, 3 if accord > 0 else -3)
            (pour if accord > 0 else contre).append(O.org(s, a).nom)
            s["orgs"][a]["influence"] = F._borne(s["orgs"][a]["influence"] + (0.6 if accord > 0 else -0.6), 1, 95)
    B.fait(s, m, "discours", lieu, f"La Parole prend la parole {O.OU[lieu]} : on en discute encore dans les files d'attente", du_bord=True)
    if c.onu and estime(c, o) < 20 and contre:
        F.commettre(c, "reserve", 9, "avoir fait un discours politique en uniforme", envers=o, preuve=95)
    return "Un silence, puis un bruit de chaises : on s'est levé.", [f"{nom} : {', '.join(l[:3])}." for nom, l in (("Vous approuvent", pour), ("Vous en veulent", contre)) if l]


SUJETS = {  # clé : (ce que l'on peut dire, ce qui s'ensuit)
    "accostage": (_s_accostage, _p_accostage), "donnees": (_s_donnees, _p_donnees), "acheter": (_s_acheter, _p_acheter), "vendre": (_s_vendre, _p_vendre), "acheter_techno": (_s_acheter_techno, _p_acheter_techno),
    "vendre_techno": (_s_vendre_techno, _p_vendre_techno), "prendre_detenus": (_s_prendre, _p_prendre), "remettre_detenus": (_s_remettre, _p_remettre), "otages": (_s_otages, _p_otages), "reddition": (_s_reddition, _p_reddition),
    "discours": (_s_discours, _p_discours), "abordage": (_s_abordage, _p_abordage),
}


def _face(c, x):
    """Pourquoi l'on ne peut pas parler à visage découvert, ou une chaîne vide."""
    if x["genre"] in ("adversaire", "equipage") or not ennemi(c, _faction(c, x["org"])):
        return ""
    if x["delai_min"] <= 0:
        return "ils vous arrêteraient : de près, aucun prétexte ne tient"
    return "" if F.etat(c)["pretexte"] else "ils vous reconnaîtraient : il faut un prétexte"


def _sujets(c, x):
    r, face = [], _face(c, x)
    for cle, (lire, _) in SUJETS.items():
        y = lire(c, x)
        if y is None:
            continue
        nom, texte, choix, refus = y
        attente = _repos(c, x["id"], cle)
        r.append({"cle": cle, "nom": nom, "texte": texte, "choix": choix, "refus": face or refus or (f"on vient d'en parler, attendez {attente} jours" if attente else "")})
    return r


def sujets(c, id_):
    """Ce que l'on peut dire à cette personne : [{cle, nom, texte, choix: [{cle, nom, texte, refus, chance}], refus}]."""
    return _sujets(c, _trouver(c, id_))


GARDES = 12          # derniers échanges gardés


def _minute(c):
    return c.jour * 1440 + c.vie["quarts"]["minute"]


def _dire(c, x, cle, choix):
    """Ce que l'on répond, et ce que cela change : (réponse, suites)."""
    demasque = _demasquer(c, x)
    if demasque:
        return demasque[0], demasque[1:]
    return SUJETS[cle][1](c, x, choix)


def _ranger(c, echange):
    r = [*c.vie.get("radio", ()), echange]
    c.vie["radio"] = [y for i, y in enumerate(r) if not y["lue"] or i >= len(r) - GARDES]


def _repondre(c, y):
    """La réponse à un message parti de loin. Le monde a pu changer pendant le trajet."""
    x, s = y["qui"], c.societe
    if x["org"] and x["org"] not in s["orgs"] or x["genre"] == "habitat" and _cible(x) not in s["habitats"]:
        return "Personne ne répond plus à ce nom.", []
    lu = SUJETS[y["sujet"]][0](c, x)
    option = lu and next((o for o in lu[2] if o["cle"] == y["choix"]), None)
    if not option or lu[3] or option["refus"]:
        return f"Votre demande arrive trop tard : {lu and (lu[3] or option and option['refus']) or 'cela ne se propose plus'}.", []
    e, nom = F.etat(c), F.etat(c)["pretexte"]
    e["pretexte"] = y["pretexte"]                # on a parlé sous ce nom-là, même si l'on en a changé depuis
    r = _dire(c, x, y["sujet"], y["choix"])
    if nom != y["pretexte"]:
        e["pretexte"] = nom
    return r


def recevoir(c):
    """Remet les réponses arrivées, et applique alors leurs effets. Rend les échanges, chacun une seule fois."""
    if not c.vie.get("radio"):
        return []
    r, maintenant = [], _minute(c)
    for y in [y for y in c.vie["radio"] if not y["lue"] and y["arrive"] <= maintenant]:
        y["lue"] = True
        if y.get("capitaine_id") != IDS.personne(c):
            y["perte"] = HOR.instant_du_pas(c)
            for k in ("qui", "sujet", "choix", "pretexte"):
                y.pop(k, None)
            continue
        if "reponse" not in y:                   # une ancienne sauvegarde a déjà la réponse, et ses effets
            y["reponse"], suites = _repondre(c, y)
            y["suites"] = list(suites)
            for k in ("qui", "sujet", "choix", "pretexte"):
                del y[k]
            c.noter(f"Réponse de {y['nom']} : {y['reponse']}")
        _archiver_reponse(c, y)
        r.append(y)
    return r


def parler(c, id_, cle, choix):
    """Dit cela. Rend {reponse, suites, attend}. De loin, reponse vaut None : elle viendra par recevoir."""
    x = _trouver(c, id_)
    sujet = next((y for y in _sujets(c, x) if y["cle"] == cle), None)
    if not sujet:
        raise Interdit("On ne peut pas lui parler de cela. Tapez radio, puis le numéro.")
    option = next((y for y in sujet["choix"] if y["cle"] == str(choix)), None)
    if sujet["refus"] or not option or option["refus"]:
        raise Interdit(f"Impossible : {sujet['refus'] or option and option['refus'] or 'cette réponse n’existe pas'}.")
    F.etat(c)["paroles"][f"{id_}|{cle}"] = c.jour
    attend, horloge = round(2 * x["delai_min"], 1), bool(c.vie.get("quarts"))
    echange = {"nom": x["nom"], "dit": option["nom"], "lue": attend < 1,
               "capitaine_id": IDS.personne(c), "interlocuteur": x["id"],
               "emission": HOR.instant_du_pas(c)}
    dit = f"Radio, {x['nom']} : {option['nom'][0].lower() + option['nom'][1:]}."
    if horloge and attend >= 1:
        c.noter(dit)
        _ranger(c, {**echange, "arrive": _minute(c) + ceil(attend), "qui": x, "sujet": cle, "choix": str(choix), "pretexte": F.etat(c)["pretexte"]})
        return {"reponse": None, "suites": [], "attend": attend}
    reponse, suites = _dire(c, x, cle, str(choix))
    c.noter(dit)
    echange.update(lue=True, reponse=reponse, suites=list(suites))
    _archiver_reponse(c, echange)
    if horloge:
        _ranger(c, {**echange, "arrive": _minute(c)})
    return {"reponse": reponse, "suites": suites, "attend": attend}


def _archiver_reponse(c, y):
    from . import temoignages as TEM
    TEM.verser_document(c, "radio", y.get("interlocuteur"), "reponse",
                        {"texte": y["reponse"], "source": y["nom"], "canal": "radio",
                         "emission_demande": y.get("emission"), "fondement": "réponse de l'interlocuteur",
                         "demande": y["dit"]}, destinataire=TEM.adresse_personnelle(c))


# --- Le double jeu ---------------------------------------------------------------------------
PRETEXTES = {  # estime : ce que l'on pense de vous sous ce nom ; risque : chance d'être percé à chaque appel
    "avarie": {"nom": "un cargo en panne", "estime": 5, "risque": 14, "texte": "On vous plaint, et l'on pose peu de questions."},
    "hopital": {"nom": "un navire-hôpital", "estime": 25, "risque": 24, "texte": "Toutes les portes s'ouvrent. On ne pardonnera pas ce mensonge-là."},
    "onu": {"nom": "un vaisseau garant de l'ONU", "estime": 18, "risque": 30, "texte": "Vous connaissez les formules. Eux aussi."},
    "marchand": {"nom": "un marchand sans histoires", "estime": 8, "risque": 18, "texte": "Il faut connaître les prix, et se plaindre des droits de quai."},
}


def pretexter(c, cle):
    """Choisit sous quel nom on parle à ceux qui nous arrêteraient ; « rien » pour redevenir soi-même."""
    if cle == "rien":
        F.etat(c)["pretexte"] = None
        return "Vous parlez de nouveau sous votre nom."
    if c.onu:
        raise Interdit("Un vaisseau garant ne parle que sous son nom.")
    if cle not in PRETEXTES:
        raise Interdit("Prétextes : " + ", ".join(PRETEXTES) + ", rien.")
    F.etat(c)["pretexte"] = cle
    return f"À la radio, vous êtes désormais {PRETEXTES[cle]['nom']}. {PRETEXTES[cle]['texte']}"


def risque_pretexte(c):
    """Chance, sur 100, d'être percé à chaque appel."""
    e = F.etat(c)
    if not e["pretexte"]:
        return 0
    adresse = (F.aptitude(c, "communication") + F.aptitude(c, "furtivite")) / 2
    return round(PRETEXTES[e["pretexte"]]["risque"] * (1.5 - adresse) + 2 * e.get("usage", 0))


def _demasquer(c, x):
    e = F.etat(c)
    if not e["pretexte"] or not ennemi(c, _faction(c, x["org"])):
        return None
    if _tirer(c, x["id"], "masque") >= risque_pretexte(c):
        e["usage"] = e.get("usage", 0) + 1  # plus la même voix sert, plus on la reconnaît
        return None
    f, nom = _faction(c, x["org"]), PRETEXTES[e["pretexte"]]["nom"]
    e["pretexte"], e["usage"] = None, 0
    c.relations[f] -= 6
    T.lier(c, x["org"], -12)
    F.apprendre(c, F.commettre(c, "usurpation", 40, f"avoir trompé un port, sous le nom d'emprunt : {nom}", envers=x["org"], preuve=80), x["nom"])
    return ["« Votre voix, La Parole. Nous l'avons reconnue à la première phrase. Nous voulions entendre la suite. »", f"Le prétexte ne vaut plus rien. {H.maj(H.LE[f])} vous cherche."]


AIDE = """\
RADIO     radio | radio N                     qui l'on peut joindre, et ce que l'on peut lui dire
          dire N SUJET CHOIX                  parle : accoster, transmettre, commercer, négocier, haranguer
          soute | detenus                     vos marchandises, et ceux que vous gardez
          pretexte NOM                        sous quel nom parler à ceux qui vous arrêteraient, si vous êtes corsaire"""


def partie(r):
    return f"Votre message est parti. Réponse dans {ceil(r['attend'])} minutes."


def ecran(c):
    lignes = ["Qui vous pouvez joindre :"]
    lignes += [f"  {i:2}. {x['nom']}, {x['lieu']} : {x['humeur']}" + (f", réponse dans {2 * x['delai_min']:.0f} min" if x["delai_min"] >= 0.5 else ", sans délai") for i, x in enumerate(interlocuteurs(c), 1)]
    p = F.etat(c)["pretexte"]
    return "\n".join(lignes + ([f"À la radio, vous êtes {PRETEXTES[p]['nom']}."] if p else []) + ["radio N, puis dire N SUJET CHOIX."])


def ecran_sujets(c, i, x):
    lignes = [f"{H.maj(x['nom'])}, {x['lieu']}. Humeur : {x['humeur']}."]
    for y in _sujets(c, x):
        lignes.append(f"{y['cle'].upper()} : {y['nom']}" + (f"  [{y['refus']}]" if y["refus"] else ""))
        if not y["refus"]:
            lignes += ([f"  {y['texte']}"] if y["texte"] else []) + [f"    {k}. {o['nom']}" + (f" : {o['texte']}" if o["texte"] else "") + (f" ({o['chance']})" if "chance" in o else "") + (f"  [{o['refus']}]" if o["refus"] else "") for k, o in enumerate(y["choix"], 1)]
    return "\n".join(lignes + [f"Exemple : dire {i} donnees 1"])


def ecran_soute(c):
    return "\n".join([f"Marchandises : {tonnage(c)} t sur {capacite(c)}.", *(f"  {n:6.1f} t  {q:12} achetée {round(cours(c, c.lieu, q, False))} crédits la tonne {O.OU[c.lieu]}" for q, n in soute(c).items()), "Acheter et vendre : radio."])


def ecran_detenus(c):
    s = c.societe
    return "\n".join([f"Cellules : {len(F.etat(c)['detenus'])} sur {places(c)}.", *(f"  {d['nom']}, {d['sorte']}, depuis {c.jour - d['jour']} jours. " + (f"{_reclame(s, d['pour'])} {d['valeur']} crédits à la remise." if d["pour"] in s["orgs"] else "Plus personne ne le réclame.") for d in F.etat(c)["detenus"])])


def commande(c, cmd, args):
    if cmd in ("soute", "detenus"):
        return ecran_soute(c) if cmd == "soute" else ecran_detenus(c)
    if cmd == "pretexte":
        return pretexter(c, args[0].lower() if args else "")
    if cmd not in ("radio", "dire"):
        return None
    if cmd == "radio" and not args:
        return ecran(c)
    liste = interlocuteurs(c)
    if not args or not args[0].isdigit() or not 1 <= int(args[0]) <= len(liste):
        raise Interdit("Ce numéro n'est pas dans la liste. Tapez radio.")
    x = liste[int(args[0]) - 1]
    if cmd == "radio":
        return ecran_sujets(c, int(args[0]), x)
    if len(args) != 3 or not args[2].isdigit():
        raise Interdit("Exemple : dire 1 donnees 1.")
    y = next((y for y in _sujets(c, x) if y["cle"] == args[1].lower()), None)
    if not y or not 1 <= int(args[2]) <= len(y["choix"]):
        raise Interdit(f"On ne peut pas dire cela. Tapez radio {args[0]}.")
    r = parler(c, x["id"], y["cle"], y["choix"][int(args[2]) - 1]["cle"])
    if r["reponse"] is None:
        return partie(r)
    return "\n".join(([f"Réponse {r['attend']:.0f} minutes plus tard."] if r["attend"] >= 1 else []) + [r["reponse"], *r["suites"]])
