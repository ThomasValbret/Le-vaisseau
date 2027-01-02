"""Ce qui circule entre les organisations, mois après mois.

Trois flux se tiennent. Les ressources font voyager des gens. Les gens servent de témoins.
Les témoins rendent l'information fiable, et sans information fiable, ni contrat, ni secours, ni technique.

L'état est un simple dictionnaire, sauvegardé tel quel. Les cinq factions restent à chantier/histoire.py :
ici on les lit, et l'on n'agit sur elles que par H.modifier et H.ajouter.
"""

from functools import lru_cache, partial
from math import ceil, sqrt
from random import Random

from chantier import histoire as H
from technologies.catalogue import TECHNOS
from technologies.monde import DIFFUSION
from technologies.monde import LIEUX as PORTS

from . import arsenal as W
from . import apprentissage as AP
from . import sillages as SI
from . import communautes as C
from . import doctrines as DO
from . import entorses as EN
from . import depeches as D
from . import marches as M
from . import navires as N
from . import ondes as O
from . import politiques as P
from . import programmes as PG
from . import factions as F
from . import servitude as SV
from . import populations as G
from . import querelles as Q
from . import recherche as E
from . import volontes as V
from .ames import verbe
from .catalogue import ACCORD, AFFINITES, BESOINS, FACTION, GENRES, LIEUX, OU, au, distance, jours, org, pretendants

BORD = H.PAROLE        # le vaisseau écoute comme les autres
MEMOIRE = 12           # mois pendant lesquels une nouvelle circule encore
RELAIS = 2             # mois pendant lesquels chacun la répète
SILENCE = 0.12         # en dessous, le message n'est pas écouté
CROIRE = 35            # fiabilité à partir de laquelle on engage des secours
EXACTE, GROSSIE, NIEE = range(3)
RYTHME = {1: 0.3, 2: 0.24, 3: 0.2, 4: 0.18, 5: 0.22}  # chance par mois qu'un port cherche à apprendre une technique, selon son palier
AIDABLES = ("penurie", "accident", "refugies")
GENANTES = ("penurie", "revelation", "chute", "greve", "dementi", "faux_message")  # on préfère les taire chez soi
SUITES = {"accident": "On parle de centaines de morts.", "penurie": "Il y aurait déjà des émeutes.", "refugies": "Ils seraient dix fois plus nombreux.", "accusation": "La guerre serait déclarée.",
          "embargo": "Des vaisseaux auraient ouvert le feu.", "chute": "La rue aurait pris les armes.", "traite": "Une clause secrète livrerait un port.", "aide": "Le convoi cacherait des armes.",
          "secours": "Le convoi cacherait des armes.", "greve": "Tous les ports seraient fermés.", "majorite": "Le vote aurait été truqué.",
          "catastrophe": "On cacherait dix fois plus de morts.", "germe": "Des gens vivraient déjà là, et l'on n'en dirait rien.", "silence": "Les machines auraient reçu un autre ordre.", "independance": "On y aurait déjà distribué des armes.",
          "fondation": "Les habitants n'auraient pas choisi d'y aller.", "ecart": "Tout serait à refaire.", "gisement": "Il y en aurait pour mille ans.", "deuil": "Ce ne serait pas une mort naturelle.",
          "depeche": "Le garant aurait lu autre chose.", "depeche_perdue": "On l'aurait fait disparaître.", "faux_pli": "Tous les plis seraient faux.", "piratage": "Toutes les lignes seraient écoutées.", "detournement": "Toutes les lignes seraient triées.",
          "vol_arme": "Une ville aurait déjà reçu des menaces.", "titre_arme": "Il y en aurait dix fois plus que promis.", "proliferation": "Elles seraient déjà pointées sur une ville.", "programme_arme": "Tout serait prêt depuis des mois.",
          "essai": "L'essai aurait tué.", "demantelement": "On en aurait caché la moitié.", "traite_armes": "Personne ne compterait le respecter.", "traite_rompu": "On en construirait déjà partout.", "frappe": "D'autres frappes suivraient dans l'heure.",
          "scandale": "Il y en aurait d'autres, partout.", "entorse": "Tous les autres en feraient autant.", "cache": "Des gens y seraient encore enfermés.", "loi": "Une clause secrète irait bien plus loin.", "mesure": "On y aurait mis des vies en gage.", "abrogation": "On l'aurait fait sous la menace.",
          "soulevement": "On aurait tiré sur la foule.", "emeute": "On compterait des dizaines de morts.", "purge": "Certains ne seraient jamais revenus.", "epidemie": "Le mal serait sorti d'un laboratoire.", "exode": "Il ne resterait presque personne.",
          "panique": "On se battrait pour de l'eau.", "fuite_cerveaux": "On les aurait enlevés.", "renouveau": "Tout serait payé par quelqu'un qui n'en dit rien.", "querelle": "La technique aurait déjà tué.", "interdiction": "On fouillerait les maisons.",
          "attentat": "D'autres bombes attendraient.", "communaute": "On n'en sortirait pas quand on veut.", "essaim": "Presque plus personne de vrai ne parlerait."}


# --- Lecture -----------------------------------------------------------------------------
def entente(s, a, b):
    """De -100 (ennemis) à 100 (alliés)."""
    return 100 if a == b else s["ententes"][H.paire(a, b)]


def temoins(s, a, b):
    """De 0 à 1 : passe-t-il assez de monde entre deux lieux pour que quelqu'un ait vu ?"""
    if a == b:
        return 1
    g = s["gens"][H.paire(a, b)]
    return g / (g + 3)


def _doute(m):
    """La tension Vérité de l'époque pèse sur tous les réseaux."""
    v = m.get("ere", {}).get("verite", 0)
    return 1 - 0.25 * v / (abs(v) + 100)


def fiabilite(s, m, a, b):
    """De 0 à 1 : ce que vaut une information envoyée par a, reçue par b, sans témoin pour la porter."""
    la, lb = org(s, a).lieu, org(s, b).lieu
    relation = 0.25 + 0.75 * (entente(s, a, b) + 100) / 200
    relais = min(3, s["effets"].get(la, {}).get("relais", 0), s["effets"].get(lb, {}).get("relais", 0))
    portee = 1 / (1 + distance(la, lb, m["mois"]) / (5.5 + relais))
    vus = 0.7 + 0.3 * temoins(s, la, lb)
    parole = 0.6 + 0.4 * s["orgs"][a]["franchise"] / 100
    return min(0.95, relation * portee * vus * parole * _doute(m) * O.nettete(s, la, lb))


def credit(lien):
    """Part de la fiabilité qui survit à un relais. Même un inconnu lointain transmet quelque chose."""
    return 0.4 + 0.6 * lien


def acces(s, id_, lieu, mois):
    """Pour technologies/monde.py : ce port a-t-il reçu de quoi refaire cette technique ? mois : sa découverte."""
    if Q.interdite(s, id_, lieu):
        return bool(EN.fautifs(s, "technique", f"{lieu}|{id_}"))  # quelqu'un en vend sous le comptoir
    if id_ not in s["savoirs"]:
        return mois < s["mois_techno"]  # assez ancienne pour être partout, ou encore inconnue de tous
    return any(org(s, o).lieu == lieu for o in maitres(s, id_))


def seuil(id_):
    """Plus une technique est avancée, plus sa description doit être exacte."""
    return 20 + 9 * TECHNOS[id_].palier


def maitres(s, id_):
    return [o for o, f in s["savoirs"].get(id_, {}).items() if f >= seuil(id_)]


def brancher(s, monde):
    monde.acces, monde.elan, monde.berceau = partial(acces, s), partial(E.elan, s), partial(E.berceau, s)


# --- Création ----------------------------------------------------------------------------
@lru_cache(maxsize=65536)
def _affinite(graine, a, b):
    """Ce qui ne s'explique pas entre deux organisations, et ne change jamais."""
    return H.tirage(graine, "entente", a, b) % 31 - 15


def _base(s, m, a, b):
    """L'entente vers laquelle deux organisations reviennent : idées, métier, lieu, factions."""
    x, y = org(s, a), org(s, b)
    v = 45 * ACCORD[x.camp, y.camp] + AFFINITES.get(tuple(sorted((x.genre, y.genre))), 0) + _affinite(s["graine"], *sorted((a, b)))
    fa, fb = FACTION.get(x.lieu), FACTION.get(y.lieu)
    if x.lieu == y.lieu:
        v += 8
    elif fa and fb:
        v -= 0.7 * (m["hostilite"][H.paire(fa, fb)] - 35)
    return round(max(-100, min(100, v)))


def origines(graine, monde=None):
    """Création seule. Les institutions participent au semestre précédant le départ."""
    m = H.nouveau(graine, jusqu_a=max(H.INCIDENT, H.MOIS_DE_DEPART - 6))
    return m, nouveau(m, monde, avant_depart=True)


def nouveau(m, monde=None, *, avant_depart=False):
    """Le système solaire au début de la partie, tiré au sort, posé sur un monde de histoire.py (et sur celui des technologies)."""
    s = {"graine": m["graine"], "ententes": {}, "gens": {}, "population": {l: float(x[1]) for l, x in LIEUX.items()}, "cargaisons": [], "voyages": [], "greves": {},
         "nouvelles": [], "vus": len(m["faits"]), "depart": len(m["faits"]), "savoirs": {}, "inventeurs": {}, "mois_techno": 0, "pouvoir": {}, "debut": m["mois"]}
    r = Random(f"societe|depart|{s['graine']}")
    V.choisir_les_organismes(s, r)
    noms = list(s["orgs"])
    s["ententes"] = {H.paire(a, b): _base(s, m, a, b) for i, a in enumerate(noms) for b in noms[i + 1:]}
    s["stocks"] = {l: {r_: 60.0 for r_, b in BESOINS.items() if l in b} for l in LIEUX}
    lieux = list(LIEUX)
    s["gens"] = {H.paire(a, b): 0.0 for i, a in enumerate(lieux) for b in lieux[i + 1:]}
    for f in H.LIEU:
        s["pouvoir"][f] = max(pretendants(s, f), key=lambda o: s["orgs"][o]["influence"])
    V.animer(s, m, r)
    if avant_depart:
        # Les techniques du jour de départ ne sont pas encore disponibles ici.
        F.ouvrir_entrepots(s)
        while m["mois"] < H.MOIS_DE_DEPART:
            faits = H.avancer(m)
            # Les chutes et les scrutins sont datés. L'influence de fond
            # est déjà tirée au départ. Sans histoire des techniques, ne
            # pas lui appliquer six mois d'une tendance supposée neutre.
            _scrutins(s, m, Random(f"societe|{s['graine']}|{m['mois']}"), faits)
            AP.avancer(s, m)
            # Ces archives locales ont des dépositaires. Le bord ne les a
            # encore ni consultées au port ni reçues par radio.
            _ecouter_l_histoire(s, m, ateliers_seuls=True)
        s["debut"] = m["mois"]
        s["vus"] = s["depart"] = len(m["faits"])
    E.appris(s, monde)
    C.nouveau(s, m, r)
    P.nouveau(s, r)
    DO.nouveau(s, m)
    O.nouveau(s, m, r)
    s["regles"] = {}  # évènements déjà réglés par le vaisseau : voir evenements.py
    M.nouveau(s, r)
    G.nouveau(s, m)
    G.poser(s, m)
    E.mesurer(s, m)
    s["programmes"] = PG.former(s)
    Q.nouveau(s, m, r, monde)
    W.nouveau(s, m, r)
    SI.etat(s)
    EN.nouveau(s, m, monde)
    for _ in range(30):  # assez de voyages passés pour que des témoins existent
        _voyager(s, m, [])
    s["population"] = {l: float(x[1]) for l, x in LIEUX.items()}
    F.avancer(s, m)
    N.nouveau(s, m)
    if monde:
        s["mois_techno"] = monde.mois
        for id_, (mois, lieu) in monde.connues.items():
            if monde.mois - mois < DIFFUSION[TECHNOS[id_].palier]:
                _inventer(s, id_, lieu)
        for _ in range(12):  # les plus récentes avaient déjà commencé à circuler
            _enseigner(s, m, Random(f"societe|avant|{s['graine']}|{_}"))
        brancher(s, monde)
    s["depeches"], s["scelles"] = {}, []
    D.avancer(s, m, r)
    from . import enjeux as J
    J.nouveau(s, m)
    return s


# --- Les nouvelles -----------------------------------------------------------------------
def _publier(s, m, texte, origine, faits=None, type_="", vrai=True, **plus):
    """Une nouvelle part de ceux qui l'ont vécue."""
    n = {"id": s.get("compteur", 0), "mois": m["mois"], "type": type_, "texte": texte, "fait": faits, "vrai": vrai, "recues": {o: [m["mois"], 95, EXACTE, None] for o in origine}, "route": [], **plus}
    s["compteur"] = n["id"] + 1
    s["nouvelles"].append(n)
    return n


def _fait(s, m, type_, f, texte, cles=(), causes=(), **plus):
    return H.ajouter(m, type_, f, None, [*H.causes_de(m, cles), *causes], texte=texte, **plus)


def _ecouter_l_histoire(s, m, *, ateliers_seuls=False):
    """Tout fait du monde devient une nouvelle, qui doit encore voyager."""
    for n in m["faits"][s["vus"]:]:
        if ateliers_seuls and n["type"] not in AP.FAITS:
            continue
        if n["f"] == BORD:
            continue  # le vaisseau porte lui-même sa parole : voir temoigner
        if n["type"] == "rumeur" and not {n["auteur"], n["cible"]} <= set(s["orgs"]):
            continue
        lieu = n.get("ou") or H.LIEU[n["g"] if n["type"] == "faux_message" else n["f"]]
        tete = s["pouvoir"][FACTION[lieu]] if lieu in FACTION else max(au(s, lieu), key=lambda o: s["orgs"][o]["influence"])
        origine = {tete, *(o for o in au(s, lieu) if org(s, o).genre == "media")}
        if n["type"] in AP.FAITS:
            if n.get("secret"):
                continue
            origine = {o for o in (n["qui"], n["partenaire"]) if o in s["orgs"]}
        plus = {"cible": n["cible"], "auteur": n["auteur"]} if n["type"] == "rumeur" else {}
        if n["type"] == "rumeur":
            origine = {n["auteur"]}
        neuve = _publier(s, m, H.texte(m, n), sorted(origine), n["id"], n["type"], n["type"] != "rumeur", lieu=lieu, **plus)
        if n.get("garanti"):  # dite en personne par un garant : tout le lieu la croit
            neuve["recues"] |= {o: [m["mois"], 95, EXACTE, None] for o in au(s, lieu)}
        if n["type"] == "rumeur":  # on juge aussi celui qui parle
            neuve["recues"][n["auteur"]][1] = round(45 + 0.4 * s["orgs"][n["auteur"]]["franchise"])
    s["vus"] = len(m["faits"])


def _recevoir(s, m, n, o, fiab, ecart, par):
    """Une version arrive. Deux sources concordantes se renforcent ; sinon la plus fiable l'emporte."""
    avant = n["recues"].get(o)
    if avant and avant[2] == ecart:
        haut, bas, doutait = max(avant[1], fiab), min(avant[1], fiab), avant[1] < CROIRE
        avant[1] = min(95, round(haut + 0.3 * bas * (1 - haut / 100)))
        if o != BORD and doutait and avant[1] >= CROIRE:
            _reagir(s, m, n, o, avant[1], ecart)
        return
    if avant and avant[1] >= fiab:
        return
    n["recues"][o] = [m["mois"], round(fiab), ecart, par]
    if o != BORD:
        _reagir(s, m, n, o, fiab, ecart)


def _reagir(s, m, n, o, fiab, ecart):
    x, e = org(s, o), s["orgs"][o]
    if n["type"] in AIDABLES and x.genre in ("ong", "onu", "banque") and fiab >= CROIRE and ecart < NIEE and e["caisse"] >= 20 and n.get("aides", 0) < 2:
        # On ne secourt que ce dont on a entendu parler, et selon la version entendue.
        f = FACTION[n["lieu"]]
        n["aides"] = n.get("aides", 0) + 1
        e["caisse"] -= 15 * (1 + ecart)
        geste = f"{verbe(s, o, 'prête', 'prêtent')} de quoi tenir {H.A[f]}" if x.genre == "banque" else f"{verbe(s, o, 'envoie', 'envoient')} des secours {OU[n['lieu']]}"
        H.modifier(m, f"{f}.reserve", 5 + 2 * ecart)
        _fait(s, m, "aide", f, f"{x.nom} {geste}", causes=[n["fait"]])
        ajuster(s, o, s["pouvoir"][f], 10)
    if n["type"] == "rumeur" and n["cible"] != o and n["cible"] in s["orgs"] and fiab >= CROIRE:
        ajuster(s, o, n["cible"], -4)
        s["orgs"][n["cible"]]["influence"] = max(1, s["orgs"][n["cible"]]["influence"] - 0.3)
        fa, fb = FACTION.get(x.lieu), FACTION.get(org(s, n["cible"]).lieu)
        if fa and fb and fa != fb and s["pouvoir"][fa] == o:
            H.modifier(m, H.paire(fa, fb), 2, n["fait"])


def ajuster(s, a, b, delta):
    if a != b:
        cle = H.paire(a, b)
        s["ententes"][cle] = max(-100, min(100, s["ententes"][cle] + delta))


def _circuler(s, m, r):
    """Chacun répète à quelques autres. Rien ne garantit que tous sauront, ni qu'ils sauront la même chose."""
    mois, noms = m["mois"], list(s["orgs"])
    for n in s["nouvelles"]:
        arrivent, n["route"] = [x for x in n["route"] if x[0] <= mois], [x for x in n["route"] if x[0] > mois]
        for _, o, fiab, ecart, par in arrivent:
            if fiab >= 10:  # sinon, ce n'est plus qu'un bruit
                _recevoir(s, m, n, o, fiab, ecart, par)
        for a, (quand, fiab, ecart, _) in list(n["recues"].items()):
            if a == BORD or mois - quand >= RELAIS:
                continue
            x, franc = org(s, a), s["orgs"][a]["franchise"]
            if n["type"] in GENANTES and x.lieu == n.get("lieu") and r.random() * 100 > franc + 20:
                continue  # elle garde pour elle ce qui l'embarrasse
            for i in range(GENRES[x.genre].voix):
                b = r.choice(au(s, x.lieu) if i % 2 else noms)
                if b == a or n["recues"].get(b, (0, 0))[1] >= fiab:
                    continue
                lien = fiabilite(s, m, a, b)
                if lien < SILENCE or r.random() > 1.2 * lien:  # pas écoutée, ou perdue dans le bruit
                    continue
                y = org(s, b)
                quand_b = mois + 1
                if x.lieu != y.lieu and r.random() < 0.35 * temoins(s, x.lieu, y.lieu):
                    lien = max(lien, 0.6 + 0.3 * franc / 100)  # quelqu'un fait le voyage : plus lent, plus sûr
                    quand_b = mois + ceil(jours(distance(x.lieu, y.lieu, mois)) / 30)
                elif x.lieu != y.lieu:
                    p = O.passe(s, a, b)
                    if r.random() > p:
                        if r.random() > 0.3:
                            continue  # noyée parmi tout ce qui voulait passer
                        quand_b += 2  # ou renvoyée plus tard
                    pirate = O.lien(s, x.lieu, y.lieu)["pirate"]
                    if pirate and pirate["qui"] in s["orgs"] and pirate["qui"] not in (a, b):
                        n["route"].append([mois + 1, pirate["qui"], fiab * 0.9, ecart, a])  # il l'a lue avant tout le monde
                        if r.random() < 0.25 and entente(s, pirate["qui"], a) < 0:
                            n["route"].append([quand_b, b, fiab * credit(lien), min(NIEE, ecart + 1), a])  # et réécrite
                            continue
                haine = n.get("lieu") and FACTION.get(n["lieu"]) and entente(s, a, s["pouvoir"][FACTION[n["lieu"]]]) < -30 and franc < 60
                version = min(NIEE, ecart + 1) if r.random() < (1 - lien) * (0.45 if haine else 0.25) else ecart
                n["route"].append([quand_b, b, fiab * credit(lien), version, a])
    s["nouvelles"] = [n for n in s["nouvelles"] if mois - n["mois"] < MEMOIRE or n["route"]]


def _a_bord(s, m, lieu):
    """Ce que le vaisseau apprend : à quai par les gens du port, en route par la radio des médias."""
    lignes = []
    voix = au(s, lieu) if lieu else [o for o in s["orgs"] if org(s, o).genre == "media"]
    for n in s["nouvelles"]:
        versions = [(v[1] * (0.95 if lieu else 0.6), -v[2], o) for o, v in n["recues"].items() if o in voix and v[0] <= m["mois"]]
        if not versions:
            continue
        fiab, ecart, par = max(versions)
        avant = n["recues"].get(BORD)
        if avant and (avant[2] == -ecart or fiab < avant[1] + 10):
            continue
        n["recues"][BORD] = [m["mois"], round(fiab), -ecart, par]
        if n["fait"] is not None:
            s.setdefault("bord", {})[str(n["fait"])] = n["recues"][BORD]
        lignes.append((n, ("Autre version" if avant else "Nouvelle") + (f" [{n['fait']}]" if n["fait"] is not None else "") + f", fiabilité {fiab:.0f} % : {version(m, n, -ecart)}"))
    return lignes


def version(m, n, ecart):
    """Le texte tel qu'on l'entend, sans dire qu'il est faux."""
    if ecart == GROSSIE:
        return f"{n['texte']} {SUITES.get(n['type'], 'Ce ne serait que le début.')}"
    return f"Tout serait faux : « {n['texte'][:-1]} »." if ecart == NIEE else n["texte"]


def vu_du_bord(s, m, fait):
    """(texte entendu, fiabilité) d'un fait de histoire.py, ou None si le bord n'en sait rien."""
    ancienne = fait["id"] < s["depart"] and fait["type"] not in AP.FAITS
    if ancienne or fait["f"] == BORD or fait.get("porte"):
        return H.texte(m, fait), 95
    v = s.get("bord", {}).get(str(fait["id"]))
    return v and (version(m, {"texte": H.texte(m, fait), "type": fait["type"]}, v[2]), v[1])


def entendues(s, m, depuis=12):
    """Ce que le bord a entendu ces derniers mois : [(mois, texte, fiabilité, source)], du plus récent au plus ancien."""
    v = [(n["recues"][BORD][0], version(m, n, n["recues"][BORD][2]), n["recues"][BORD][1], n["recues"][BORD][3]) for n in s["nouvelles"] if BORD in n["recues"]]
    return sorted((x for x in v if m["mois"] - x[0] < depuis), key=lambda x: -x[0])


def liaison(s, m, de_, vers):
    """Fiabilité moyenne, de 0 à 1, de ce qui part d'un lieu vers les organisations d'un autre."""
    v = [credit(fiabilite(s, m, a, b)) for a in au(s, de_) for b in au(s, vers) if a != b]
    return sum(v) / len(v)


def temoigner(s, m, fait, lieu, vrai):
    """La Parole parle en personne : tout le port la croit, qu'elle dise vrai ou non."""
    n = next((n for n in s["nouvelles"] if n["fait"] == fait), None)
    if not n:
        f = H.fait(m, fait)
        n = _publier(s, m, H.texte(m, f), (), fait, f["type"], lieu=H.LIEU.get(f["f"]))
    n["mois"] = m["mois"]  # elle circule de nouveau
    for o in au(s, lieu):
        n["recues"][o] = [m["mois"], 95, EXACTE if vrai else NIEE, BORD]
    n["recues"][BORD] = [m["mois"], 95, EXACTE, BORD]  # le bord, lui, sait ce qu'il a fait


# --- Les techniques ----------------------------------------------------------------------
def _inventer(s, id_, lieu):
    r = Random(f"societe|{s['graine']}|inventeur|{id_}")
    candidats = [o for o in au(s, lieu) if GENRES[org(s, o).genre].savoir]
    poids = [GENRES[org(s, o).genre].savoir * (6 if TECHNOS[id_].domaine in org(s, o).domaines else 1) for o in candidats]
    auteur = s["inventeurs"].get(id_, (0, 0, None))[2]
    p = PG.attribuer(s, id_, lieu, auteur if auteur in s["orgs"] else None)
    if p and auteur not in s["orgs"]:
        auteur = p["porteur"]
    s["savoirs"][id_] = {auteur if auteur in s["orgs"] else r.choices(candidats, poids)[0]: 100}


def _enseigner(s, m, r):
    """Une technique passe à un autre port quand quelqu'un là-bas en a une description assez exacte."""
    for id_ in list(s["savoirs"]):
        t, connus = TECHNOS[id_], s["savoirs"][id_]
        savants = maitres(s, id_)
        presents = {org(s, o).lieu for o in savants}
        for lieu in PORTS:
            if lieu in presents or r.random() > RYTHME[t.palier]:
                continue
            a = r.choice(savants)
            candidats = [o for o in au(s, lieu) if GENRES[org(s, o).genre].savoir]
            b = max(r.sample(candidats, min(2, len(candidats))), key=lambda o: (connus.get(o, 0), t.domaine in org(s, o).domaines, GENRES[org(s, o).genre].savoir))
            if org(s, b).genre == "reseau":
                if r.random() < 0.5:
                    ajuster(s, a, b, -10)  # volée, et parfois cela se sait
            elif r.random() * 100 > GENRES[org(s, a).genre].ouverture + max(0, entente(s, a, b)):
                continue  # gardée secrète, ou trop chère
            gain = fiabilite(s, m, a, b) * (0.6 + 0.4 * GENRES[org(s, b).genre].savoir / 100) * (1.2 if t.domaine in org(s, b).domaines else 1)
            connus[b] = round(100 - (100 - connus.get(b, 0)) * (1 - min(0.9, gain)))


def _decouvertes(s, m, r, monde):
    for id_, (mois, lieu) in list(monde.connues.items()):
        if mois >= s["mois_techno"] and id_ not in s["savoirs"] and DIFFUSION[TECHNOS[id_].palier]:
            _inventer(s, id_, lieu)
            Q.ouvrir(s, m, r, id_, next(iter(s["savoirs"][id_])))
            E.recolter(s, m, id_, next(iter(s["savoirs"][id_])))
            PG.recolter(s, m, id_)
            if TECHNOS[id_].palier >= 3 and not TECHNOS[id_].generique:
                o = next(iter(s["savoirs"][id_]))
                qui = s["inventeurs"][id_][1] if id_ in s["inventeurs"] else org(s, o).nom
                _publier(s, m, H.maj(f"{qui} {verbe(s, o, 'annonce', 'annoncent') if id_ not in s['inventeurs'] else 'annonce'} une découverte : {TECHNOS[id_].nom[0].lower() + TECHNOS[id_].nom[1:]}.") + (f" Derrière elle, {PG.raconter(s, voie)}." if (voie := s.get("voies", {}).get(id_)) and voie["suite"] else ""), [o], None, "technique", lieu=lieu, techno=id_)
    for id_ in list(s["savoirs"]):
        if monde.connues[id_][0] < monde.mois and {org(s, o).lieu for o in maitres(s, id_)} >= set(PORTS):
            del s["savoirs"][id_]  # devenue banale
    s["mois_techno"] = monde.mois


# --- Les ressources ----------------------------------------------------------------------
def _embargo(m, source, lieu, ressource):
    f = FACTION.get(lieu)
    return f in m["embargos"] and H.BESOINS[f][0] == ressource and H.BESOINS[f][1] == FACTION.get(source)


def _commercer(s, m, r):
    s["cargaisons"] = []
    fermes = {o: W.ports_fermes(s, o) for g in s["armes"]["detenteurs"].values() for o in g if o in s["orgs"]}
    for ressource, besoins in BESOINS.items():
        for lieu, besoin in besoins.items():
            f = FACTION.get(lieu)
            demande = (s["population"][lieu] / LIEUX[lieu][1]) ** 0.7  # un lieu qui grandit demande davantage
            acheteur = s["pouvoir"][f] if f else max(au(s, lieu), key=lambda o: s["orgs"][o]["influence"])
            offres = []
            for site, puissance in s["vendeurs"][ressource].items():
                v, source = site.split("@")
                x = org(s, v)
                if source == lieu:
                    continue
                part = min(1.4, 0.75 + 0.9 * fiabilite(s, m, v, acheteur))  # on commande peu à qui l'on ne croit pas
                clandestin = _embargo(m, source, lieu, ressource)
                if clandestin:
                    part = 0.35 if x.genre == "reseau" or EN.enfreint(s, v, "embargo", f) else 0
                if s["greves"].get(source, 0) > m["mois"]:
                    part *= 0.5
                if lieu in fermes.get(v, ()):
                    part *= 0.4  # on n'achète guère à qui détient une arme hors la loi
                offres.append((part, min(1.0, 0.42 * puissance / demande), v, clandestin, source))
            livre, voulu = 0, M.appetit(s["stocks"][lieu][ressource])
            for part, force, v, clandestin, source in sorted(offres, reverse=True):  # les plus sûrs d'abord, d'autres pour compléter
                pris = min(part * force, voulu - livre)
                if pris < 0.05:
                    continue
                if r.random() < 0.04 / part:
                    continue  # livraison fantôme : le bon de commande était faux
                livre += pris
                s["cargaisons"].append({"quoi": ressource, "de": v, "depuis": source, "vers": lieu, "tonnes": round(besoin * demande * pris, 2), "clandestin": clandestin})
            stock = s["stocks"][lieu]
            stock[ressource] = min(100, max(0, stock[ressource] + 7 * (livre - s["marche"]["demande"][lieu][ressource]) + (60 - stock[ressource]) * 0.05))
            if f and H.BESOINS[f][0] == ressource and f not in m["embargos"]:
                H.modifier(m, f"{f}.reserve", (stock[ressource] > 75) - (stock[ressource] < 35))


def tension(s, lieu, ressource):
    """De 0 (abondance) à 100 (rupture) ; pour les prix d'un port."""
    return round(100 - s["stocks"].get(lieu, {}).get(ressource, 60))


# --- Les gens ----------------------------------------------------------------------------
def _attrait(m, lieu):
    f = m["factions"].get(FACTION.get(lieu))
    return f["soutien"] + f["reserve"] if f else 90


def _voyager(s, m, nouveaux):
    """Travail, études, foi et exil. Les traces de ces voyages font les témoins de demain."""
    voyages, lieux = [], list(LIEUX)
    for i, a in enumerate(lieux):
        for b in lieux[i + 1:]:
            cle, fa, fb = H.paire(a, b), FACTION.get(a), FACTION.get(b)
            calme = 1 - m["hostilite"][H.paire(fa, fb)] / 130 if fa and fb else 0.7
            flux = 0.1 * sqrt(s["population"][a] * s["population"][b]) * calme / (1 + distance(a, b, m["mois"]))
            for de_, vers in ((a, b), (b, a)):
                penche = 1 + (_attrait(m, vers) - _attrait(m, de_)) / 200
                labos, cultes = (sum(org(s, o).genre == g for o in au(s, vers)) for g in ("laboratoire", "culte"))
                for motif, n in (("travail", flux * 0.4 * penche), ("études", flux * 0.05 * min(3, labos)), ("foi", flux * 0.03 * cultes)):
                    voyages.append([motif, de_, vers, n])
                depart = min(flux * 0.02 * penche / 1000, s["population"][de_] * 0.01)  # un voyageur sur cinquante reste
                s["population"][de_] -= depart
                s["population"][vers] += depart
            s["gens"][cle] = 0.9 * s["gens"][cle] + flux
    for n in nouveaux:
        if n["type"] == "refugies":
            de_, vers = H.LIEU[n["f"]], H.LIEU[n["g"]]
            partis = min(s["population"][de_] * 20, 3 + H.tirage(s["graine"], "exil", n["id"]) % 18)  # en milliers
            voyages.append(["exil", de_, vers, partis])
            s["population"][de_] -= partis / 1000
            s["population"][vers] += partis / 1000
            s["gens"][H.paire(de_, vers)] += partis
    s["voyages"] = [[x[0], x[1], x[2], round(x[3], 2)] for x in voyages if x[3] >= 0.01]


# --- La politique ------------------------------------------------------------------------
# Ce que change au monde un camp qui prend le pouvoir : hostilité envers (l'ONU, les autres).
VIRAGES = {"Fédéralistes": (-8, -3), "Autonomistes": (8, 0), "Essaimeurs": (0, 0), "Humanistes": (-3, -3), "Transhumanistes": (2, 0), "Compagnies": (-3, 0), "Gardiens": (0, -2), "Sécuritaires": (4, 6)}


def _gouverner(s, m, r, monde, nouveaux):
    elans = monde.camps() if monde else {}
    for o, x in s["orgs"].items():
        e = elans.get(org(s, o).camp, 0)
        x["influence"] += (org(s, o).influence + 25 * e / (abs(e) + 100) - x["influence"]) * 0.03  # l'époque donne raison à certains
        x["franchise"] += (x["franchise"] < GENRES[org(s, o).genre].franchise) * 0.2
    _scrutins(s, m, r, nouveaux)


def _scrutins(s, m, r, nouveaux):
    chutes = {n["f"]: n["id"] for n in nouveaux if n["type"] == "chute"}
    for i, f in enumerate(H.LIEU):
        if f not in chutes and (m["mois"] + 11 * i) % 48:
            continue
        ancien, prets = s["pouvoir"][f], pretendants(s, f)

        def voix(o):
            sortant = (m["factions"][f]["soutien"] - 50) / 3 + 3 - 30 * (f in chutes) if o == ancien else 0
            return s["orgs"][o]["influence"] + H.tirage(s["graine"], "vote", f, o, m["mois"]) % 21 - 10 + sortant

        elu = max(prets, key=voix)
        if elu == ancien:
            if f in chutes:
                V.au_pouvoir(s, m, r, f, elu, True)
            continue
        s["pouvoir"][f] = elu
        s["orgs"][elu]["influence"] += 4
        V.au_pouvoir(s, m, r, f, elu, f in chutes)
        quoi = "la présidence du Conseil" if f == "ONU" else "la majorité"
        n = _fait(s, m, "majorite", f, f"{org(s, elu).nom} {verbe(s, elu, 'prend', 'prennent')} {quoi} {H.SUR[f]}", [f"{f}.soutien"], [chutes[f]] if f in chutes else [])
        onu, autres = VIRAGES[org(s, elu).camp]
        for g in H.LIEU:
            if g != f:
                H.modifier(m, H.paire(f, g), onu if g == "ONU" or f == "ONU" else autres, n["id"])


def _agir(s, m, r):
    """Grèves, rumeurs, démentis : ce que font les organisations quand on ne leur demande rien."""
    for o in s["orgs"]:
        x = org(s, o)
        f = FACTION.get(x.lieu)
        if f and x.genre == "syndicat" and s["greves"].get(x.lieu, -99) < m["mois"] - 18 and m["factions"][f]["soutien"] < 38 and r.random() < 0.15:
            s["greves"][x.lieu] = m["mois"] + 3
            _fait(s, m, "greve", f, f"{x.nom} {verbe(s, o, 'arrête', 'arrêtent')} le travail {OU[x.lieu]}", [f"{f}.soutien"])
    a = r.choice(list(s["orgs"]))
    cible = min((b for b in s["orgs"] if b != a), key=lambda b: entente(s, a, b))
    if s["orgs"][a]["franchise"] < 58 and FACTION.get(org(s, a).lieu) and entente(s, a, cible) < -40 and r.random() < 0.4:
        quoi = r.choice(("cache une épidémie", "vend des armes aux deux camps", "détourne les secours", "falsifie ses registres", "prépare un nouveau Pallas", "écoute tous les équipages"))
        if verbe(s, cible, "", "s"):
            quoi = {"cache": "cachent", "vend": "vendent", "détourne": "détournent", "falsifie": "falsifient", "prépare": "préparent", "écoute": "écoutent"}[quoi.split()[0]] + quoi[len(quoi.split()[0]):].replace(" ses ", " leurs ")
        _fait(s, m, "rumeur", FACTION[org(s, a).lieu], f"selon {org(s, a).nom}, {org(s, cible).nom} {quoi}", auteur=a, cible=cible)
    for n in s["nouvelles"]:
        # Il faut quelqu'un d'honnête, et des gens qui font le voyage, pour établir qu'une rumeur est fausse.
        if n["type"] != "rumeur" or n.get("dementi") or m["mois"] - n["mois"] < 2:
            continue
        verifie = [o for o in n["recues"] if o != BORD and s["orgs"][o]["franchise"] >= 70]
        lieu = org(s, n["cible"]).lieu
        chance = sum(0.02 * temoins(s, org(s, o).lieu, lieu) for o in verifie)
        if r.random() < chance:
            o, auteur = r.choice(verifie), n["auteur"]
            n["dementi"] = True
            s["orgs"][auteur]["franchise"] = max(5, s["orgs"][auteur]["franchise"] - 10)
            s["orgs"][auteur]["influence"] = max(1, s["orgs"][auteur]["influence"] - 5)
            s["orgs"][o]["influence"] += 2
            ajuster(s, auteur, n["cible"], -10)
            _fait(s, m, "dementi", FACTION[org(s, auteur).lieu], f"{org(s, o).nom} {verbe(s, o, 'prouve', 'prouvent')} que la rumeur lancée par {org(s, auteur).nom} était fausse", causes=[n["fait"]], qui=auteur)


# --- Un mois -----------------------------------------------------------------------------
def avancer(s, m, monde=None, lieu=None):
    """Après H.avancer. lieu : où le vaisseau est à quai, None en route.
    Rend ce que le bord apprend : [(nouvelle, texte)]."""
    r = Random(f"societe|{s['graine']}|{m['mois']}")
    nouveaux = m["faits"][s["vus"]:]
    _gouverner(s, m, r, monde, nouveaux)
    _agir(s, m, r)
    V.avancer(s, m, r, monde)
    P.decider(s, m, r)
    DO.decider(s, m)
    G.avancer(s, m, r)
    Q.avancer(s, m, r)
    C.avancer(s, m, r)
    W.avancer(s, m, r, monde)
    SI.avancer(s, m)
    EN.avancer(s, m, monde)
    M.avancer(s, m, r)
    SV.avancer(s, m)
    F.avancer(s, m)
    AP.avancer(s, m)
    O.avancer(s, m, r)
    D.avancer(s, m, r)
    if m["mois"] % 3 == 0:
        for cle, v in s["ententes"].items():
            but = _base(s, m, *cle.split("|"))
            s["ententes"][cle] = v + (v < but) - (v > but)
    _commercer(s, m, r)
    _voyager(s, m, nouveaux)
    N.avancer(s, m)
    _ecouter_l_histoire(s, m)
    _circuler(s, m, r)
    if monde:
        _enseigner(s, m, r)
        _decouvertes(s, m, r, monde)
        E.appris(s, monde)
    E.mesurer(s, m)
    PG.avancer(s)
    from . import enjeux as J  # lit ce module
    J.avancer(s, m)
    return _a_bord(s, m, lieu)
