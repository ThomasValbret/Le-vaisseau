"""Ce que La Parole garantit : le texte d'une dépêche, ou l'identité d'une personne.

Les ondes sont saturées, piratées, détournées. Un acte de premier ordre voyage donc avec un humain qui en
répond : le garant. Tout le monde sait à peu près ce que le vaisseau porte. Ceux que l'acte gêne veulent
qu'il n'arrive jamais, ou qu'il dise autre chose.

Le contenu des dépêches, ceux qu'elles gênent et leurs suites sur le monde viennent de `societe/depeches.py`.
Ici, on en fait un voyage : des étapes sur le quai, en route et à l'arrivée. Les étapes marquées « scene »
s'écrivent au moment d'être jouées, car elles dépendent de ce qui est arrivé au pli.
"""

from societe import catalogue as O
from societe import depeches as D
from societe import habitats as B
from societe import reseau as SO

from . import allegeance as A
from . import contenu as C
from . import histoire as H
from . import temoignages as TEM
from . import personnel as P
from . import travaux as T
from .conversions import choix as _c
from .vaisseau import Interdit

COGITATEUR = "cogitateur"
FOI = 95           # ce que vaut la parole d'un cogitateur
PART = 0.15        # de l'indemnité, pour le cogitateur
SURS = 500         # confiance à partir de laquelle un membre d'équipage ne se laisse pas acheter
FAMILLES = {       # titre, crédits et influence au niveau 0
    "diplomatie": ("Dépêche diplomatique", 900, 6), "marche": ("Ordre d'un marché protégé", 1500, 3), "armee": ("Décision militaire", 1300, 5),
    "technologie": ("Avis sur une technologie", 1100, 4), "etat_civil": ("Actes d'état civil", 700, 5), "justice": ("Décision de justice", 900, 6),
}
PERSONNE = ("Une personne à garantir", 1300, 5)
PERDU = ("volee", "detruite")
VEUT = {"arreter": "que l'acte n'arrive jamais", "changer": "que l'acte dise autre chose", "retarder": "que l'acte arrive trop tard"}


# --- Le garant ------------------------------------------------------------------------
def garant(c):
    """Qui répond du prochain acte : le nom du capitaine, d'une personne formée du bord, ou « cogitateur »."""
    g = c.garant
    if g == COGITATEUR and c.onu and c.vaisseau.somme("passagers"):
        return g
    return g if g in c.equipage and _forme(c.equipage[g]) else c.capitaine["nom"]


def _forme(fiche):
    return "temoin" in P.vie(fiche)["diplomes"]


def foi(c, g):
    """De 0 à 100 : ce que vaut la parole de ce garant."""
    return FOI if g == COGITATEUR else P.parole(c, c.equipage.get(g, c.capitaine))


def par_coeur(c, g):
    """Seule une mémoire formée peut réciter un acte entier, au mot près."""
    return g == COGITATEUR or _forme(c.equipage.get(g, c.capitaine))


def nommer(c, qui):
    c._a_quai()
    if qui.lower() == COGITATEUR:
        if not c.onu:
            raise Interdit("L'ONU ne prête ses cogitateurs qu'à ses vaisseaux.")
        if not c.vaisseau.somme("passagers"):
            raise Interdit("Un cogitateur voyage dans une cabine de passager. Il n'y en a pas à bord.")
        c.garant = COGITATEUR
    else:
        nom, fiche = P.trouver(c, "" if qui.lower() == "capitaine" else qui)
        if fiche is not c.capitaine and not _forme(fiche):
            raise Interdit(f"{nom} n'a pas suivi l'école du témoin. Tapez formations.")
        c.garant = "" if fiche is c.capitaine else nom
    if c.choisie and c.choisie["type"] == "depeche":
        c.choisie["passagers"] = int(c.garant == COGITATEUR)
    return garant(c)


def _dit(g):
    return "le cogitateur" if g == COGITATEUR else g


def temoignage(c):
    """Comme pour toute nouvelle, sauf si quelqu'un d'autre que le capitaine s'est porté garant."""
    g = c.mission["contenu"].get("garant")
    if g is None or g == c.capitaine["nom"] or c.mission.get("garant_mort") or g != COGITATEUR and g not in c.equipage:
        return P.temoignage(c)
    f = foi(c, g)
    return (1, None) if f >= P.TEMOIN else (max(0.4, f / 100), f"On doute de {_dit(g)} : une machine a touché sa mémoire. On paie moins un acte dont on doute.")


# --- Ce que le port confie --------------------------------------------------------------
def _mission(c, type_, bareme, client, niveau, vers, ordre, **plus):
    titre, credits_, influence = bareme
    argent, credit = T.gain(credits_, influence, niveau, C.DISTANCES.get((c.lieu, vers)) or C.DISTANCES[vers, c.lieu])
    return {"id": "contrat", "type": type_, "client": client, "niveau": niveau, "titre": titre, "de": c.lieu, "vers": vers, "delai": 60,
            "indemnite": round(argent * c.statut()["indemnite"]), "influence": credit, "ordre": ordre, "etapes": [], **plus}


def depeches(c):
    """Les dépêches qui attendent ici et que ce vaisseau peut porter. L'ONU ne confie rien d'infaisable."""
    if not c.onu:
        return []
    r = []
    for d in D.a_porter(c.societe, c.monde, c.lieu):
        if d["vers"] == c.lieu or d["vers"] not in A.ouverts(c):
            continue
        niveau = min(c.rang, d["enjeu"] // 25)
        m = _mission(c, "depeche", FAMILLES[d["famille"]], d["emetteur"], niveau, d["vers"],
                     f"{d['objet']}. {_public(d['connue'])}", pli=d["id"], famille=d["famille"], objet=d["objet"], passagers=int(garant(c) == COGITATEUR))
        if not T.obstacles(c, m):
            r.append(m)
    return r


def _public(connue):
    return ("Le contenu est secret, en principe." if connue < 25 else "Des rumeurs en circulent déjà." if connue < 60 else "Tout le monde sait que vous le portez.")


def personnalite(c):
    """Quelqu'un à conduire, et dont il faudra répondre. Une escale sur trois environ."""
    n = T._tirage(c, "personnalite")
    ports = [l for l in A.ouverts(c) if l != c.lieu]
    if n % 3 or not ports:
        return []
    ici = set(O.au(c.societe, c.lieu))
    gens = sorted((i for i, a in c.societe["ames"].items() if a["org"] in ici and a["org"] in c.societe["orgs"] and T.contact(c, a["org"]) > -15), key=lambda i: (-c.societe["ames"][i]["renom"], i))[:12]
    if not gens:
        return []
    a = gens[n // 3 % len(gens)]
    ame = c.societe["ames"][a]
    onu = O.org(c.societe, ame["org"]).genre == "onu"
    niveau = T.niveau(c, "personnalite", onu)
    m = _mission(c, "personnalite", PERSONNE, ame["org"], niveau, ports[n // 100 % len(ports)],
                 f"{ame['nom']}, {O.org(c.societe, ame['org']).nom}. À l'arrivée, vous direz devant témoins que c'est bien la même personne, et que ce vaisseau est bien le vôtre.",
                 passagers=1 + max(0, niveau - 1), personne={"id": a, "nom": ame["nom"], "faux": n // 1000 % 4 == 0, "double": False})
    m["titre"] = f"Conduire {ame['nom']}"
    T.exiger(c, m)
    return [] if onu and T.obstacles(c, m) else [m]


def offres(c):
    """Ce qui passe avant le reste du travail du port : deux actes au plus, et parfois quelqu'un."""
    return [] if c.mission or not A.ouverts(c) else [*depeches(c)[:2], *personnalite(c)]


# --- Le voyage --------------------------------------------------------------------------
def embarquer(c, m):
    """Au départ : le pli et son garant montent à bord, et ceux que l'acte gêne préparent la suite."""
    if m.get("type") == "personnalite":
        return {**m, "garant": garant(c) if garant(c) != COGITATEUR else c.capitaine["nom"], "etapes": _etapes_personne(c, m)}
    if m.get("type") != "depeche":
        return m
    g = garant(c)
    m = {**m, "garant": g}
    if g == COGITATEUR:
        m["indemnite"] = round(m["indemnite"] * (1 - PART))
    genes = D.opposants(c.societe, c.monde, m["pli"])
    d = D.confier(c.societe, c.monde, m["pli"])
    TEM.fait(c, "depeches", m["pli"], "prise_en_charge", {"acte": d, "garant": g})
    # L'objet annoncé est connu ; le contenu secret et la véracité restent privés.
    TEM.recevoir_document_prive(c, "depeches", m["pli"], "prise_en_charge",
                               f"Pli confié : {m['objet']}. Garant : {_dit(g)}.",
                               d["emetteur"], "remise à quai")
    return {**m, "genes": genes[:3], "etapes": _etapes_pli(c, m, genes)}


ORDRE = ("pression", "corruption", "faux_ordre", "substitution", "piratage", "interception")  # du quai jusqu'à l'approche


def _etapes_pli(c, m, genes):
    """Chaque opposant agit une fois, à sa manière. Plus l'acte pèse, plus ils sont nombreux."""
    actes, pris = [], set()
    for i, o in enumerate(genes[:1 + min(2, m["niveau"])]):
        libres = [k for k in ORDRE if k in o["moyens"] and k not in pris]
        if libres:
            k = libres[H.tirage(c.graine, "moyen", m["pli"], i) % len(libres)]
            pris.add(k)
            actes.append((ORDRE.index(k), k, o))
    etapes = [ETAPES[k](c, m, o) for _, k, o in sorted(actes, key=lambda x: x[0])]
    return [*etapes, {"moment": "arrivee", "scene": "relecture", "texte": "", "choix": []}, {"moment": "arrivee", "scene": "lecture", "texte": "", "choix": []}]


def _de(c, o):
    return B.de_qui(c.societe, o["qui"])


def _force(c, m, o):
    return min(T.force(c, m["niveau"], True), o["force"] // 25)


def _somme(m, o):
    return round((300 + 12 * o["force"]) * (1 + T.PAR_NIVEAU * m["niveau"]) / 10) * 10


def _pression(c, m, o):
    return {"moment": "depart", "texte": f"On vous attend au pied de la passerelle, de la part {_de(c, o)}. On sait ce que vous portez. Le mobile, dit-on au port : {o['raison']}. « Des gens que vous aimez vivent dans ce port, capitaine. »", "choix": [
        _c("Monter à bord sans répondre", "On vous suit du regard jusqu'à la fermeture du sas.", confiance_tous=-10, service=2, hostile=o["qui"]),
        _c("Faire raccompagner l'importun par la sécurité", "Deux personnes, une main sur chaque épaule. Tout le quai a vu.", poste="securite", confiance_tous=10, service=4, hostile=o["qui"]),
        _c("Dire que vous ferez ce qu'on attend de vous", "Un sourire. On vous rappelle ce que l'on veut : " + VEUT[o["veut"]] + ".", confiance_tous=-10, promis=o["qui"], rel={"ONU": -1})]}


def _corruption(c, m, o):
    somme, g = _somme(m, o), m["garant"]
    but = VEUT[o["veut"]]
    if g in c.equipage:  # on vise celui qui répondra du texte
        fidele = c.equipage[g]["confiance"] >= SURS
        return {"moment": "depart", "texte": f"On a offert {somme} crédits à {g}, qui se porte garant de l'acte. L'argent vient {_de(c, o)}, et le but est {but}. {g} vous le raconte, sans vous dire ce que fut sa réponse.", "choix": [
            _c(f"Dire à {g} que vous lui faites confiance", f"{g} hoche la tête, et retourne à son poste.", confiance=[g, 40], service=2, **({} if fidele else {"pli": "changee", "par": o["qui"]})),
            _c("Compter la même somme, de votre caisse", f"{g} la refuse, puis en garde la moitié pour l'école d'un enfant.", credits=-somme // 2, confiance=[g, 80], service=3),
            _c("Vous porter garant à sa place", f"{g} vous rend le pli du bout des doigts.", confiance=[g, -120], garant=c.capitaine["nom"])]}
    return {"moment": "depart", "texte": f"Une enveloppe vous attend dans votre cabine : {somme} crédits, et quelques lignes de la part {_de(c, o)}. Le but : {but}.", "choix": [
        _c("Renvoyer l'enveloppe", "Elle revient deux fois. La troisième, on ne la rapporte plus.", service=3, hostile=o["qui"]),
        _c("Garder l'argent", "Personne ne vous a vu. C'est ce que vous vous répétez.", credits=somme, promis=o["qui"]),
        _c("La remettre à l'ONU devant l'équipage", "On compte les billets à voix haute. Le nom de l'expéditeur fait le tour du port.", eclat=o["force"] >= 60, service=5, confiance_tous=20, hostile=o["qui"])]}


def _faux_ordre(c, m, o):
    return {"moment": "route", "texte": "Un ordre de l'ONU arrive par radio, avec la bonne voix et la bonne clé : remettre le pli à un autre bâtiment, qui vous attend à deux jours de votre route.", "choix": [
        _c("Continuer : un acte scellé ne change de mains qu'en main propre", "L'autre bâtiment insiste une heure, puis se tait.", service=3),
        _c("Vérifier la clé dans l'archive", f"La clé a été retirée il y a huit mois. La faute de frappe, elle, mène tout droit vers {o['nom']}.", eclat=True, exige="archive", jours=2, service=5, hostile=o["qui"]),
        _c("Obéir", "Le bâtiment prend le pli, vous remercie, et ne répond plus jamais à ce nom.", jours=2, pli="volee", par=o["qui"])]}


def _substitution(c, m, o):
    vrai = H.tirage(c.graine, "douane", m["pli"]) % 3 == 0  # une fois sur trois, c'est une vraie inspection
    return {"moment": "route", "texte": "Un poste de contrôle vous arrête. Une inspectrice demande à examiner le sceau, seule, cinq minutes. Ses papiers sont en règle.", "choix": [
        _c("Refuser, et attendre qu'elle appelle ses chefs", "Un jour entier à quai, moteurs froids. On vous laisse repartir." + (" L'inspection était réelle : on s'en souviendra." if vrai else " Personne, au poste, ne connaît cette inspectrice."),
           jours=1, service=3, **({"contact": -2} if vrai else {})),
        _c("Accepter, avec quelqu'un de la sécurité dans la pièce", "Elle regarde le sceau, puis la porte, puis le sceau. Elle signe.", poste="securite", service=4),
        _c("La laisser faire", "Cinq minutes, montre en main. Le sceau est intact.", **({} if vrai else {"pli": "changee", "par": o["qui"]}))]}


def _piratage(c, m, o):
    return {"moment": "route", "texte": "Les réseaux du bord ralentissent. Quelque chose lit les caméras, une par une, en se rapprochant du coffre où repose l'acte.", "choix": [
        _c("Couper les réseaux et veiller le coffre à la lampe", "Deux jours à l'aveugle. Le coffre n'a pas bougé.", jours=2, service=3),
        _c("Laisser le hacker de bord lui montrer un faux coffre", f"L'intrus emporte une recette de soupe. La piste mène tout droit vers {o['nom']}.", poste="hacker", eclat=o["force"] >= 50, service=5, hostile=o["qui"]),
        _c("Continuer comme si de rien n'était", "Le lendemain, le texte de l'acte circule sur tous les réseaux, avec onze variantes.", pli="lue", manque=0.2, contact=-3)]}


def _interception(c, m, o):
    but = "detruire" if o["veut"] == "arreter" else "changer" if o["veut"] == "changer" else "voler"
    force = _force(c, m, o)
    texte = {"detruire": "Il ne demande rien. Il accélère.", "changer": "Il veut monter à bord, une heure, et promet que personne ne sera blessé.", "voler": "Il exige le pli, et vous laissera repartir ensuite."}[but]
    sas = [] if but == "detruire" else [
        _c("Le laisser s'amarrer, et tenir le sas", "Ils entrent à huit. Ils ressortent à trois, sans le coffre.", poste="securite", combat="abordage", eclat=True, choc=120 + 60 * force, confiance_tous=10, service=5 + 2 * m["niveau"], hostile=o["qui"])]
    fin = "detruite" if but == "detruire" else "volee" if but == "voler" else "changee"
    return {"moment": "route", "but": but, "force": force, "opposant": o["nom"],
            "texte": f"Un vaisseau sans équipage quitte l'ombre d'un astéroïde et se place sur votre route. {texte} Derrière lui, il y a {o['nom']}. Le but : {VEUT[o['veut']]}. Le mobile : {o['raison']}.", "choix": [
                _c("Tenir le cap, et se défendre", "Quatre minutes de feu. Quand le silence revient, il est derrière vous.", combat="interception", eclat=True, choc=250 + 150 * force, service=5 + 2 * m["niveau"], hostile=o["qui"]),
                *sas,
                _c("Changer de route, tous feux éteints", "Cinq jours de détour, à parler bas, comme si cela servait à quelque chose.", jours=5, service=2),
                _c("Livrer le pli" if but != "changer" else "Le laisser monter", {"detruite": "Un éclair, au loin. L'acte n'existe plus.", "volee": "Un bras mécanique prend le coffre avec une grande douceur.", "changee": "Une heure plus tard, le coffre est à sa place. Trop exactement à sa place."}[fin],
                   confiance_tous=-20, pli=fin, par=o["qui"])]}


ETAPES = {"pression": _pression, "corruption": _corruption, "faux_ordre": _faux_ordre, "substitution": _substitution, "piratage": _piratage, "interception": _interception}


# --- Les scènes, écrites au moment d'être jouées -------------------------------------------
def scene(c, etape):
    """L'étape complète. None : elle n'a plus lieu d'être."""
    return {"relecture": _relecture, "lecture": _lecture, "cabine": _cabine, "examen": _examen, "garantie": _garantie, "reddition": _reddition}[etape["scene"]](c, etape)


def _etat(c):
    return c.mission.get("depeche", "intacte")


def _reddition(c, etape):
    """Un assaut repoussé n'a pas de suite."""
    if c.mission.get("assaut") in ("repoussee", "abandonnee"):
        return None
    return etape


def _relecture(c, etape):
    """Personne ne vous dira que le texte a changé : il faut aller voir."""
    m = c.mission["contenu"]
    g = m["garant"]
    if _etat(c) in PERDU:
        return None
    if g == COGITATEUR and not c.mission.get("garant_mort"):
        c.mission["sait"] = True
        return None  # il connaît l'acte par cœur, et le compare sans qu'on le lui demande
    return {**etape, "texte": f"{m['vers']}. La salle se remplit, et on vous attend. Le pli est sur la table, sceau intact.", "choix": [
        _c("Entrer tout de suite", "On fait silence."),
        _c("Relire d'abord l'acte, ligne à ligne, devant témoin", "On vous attendra une journée. Vous comparez chaque ligne à vos notes du départ.", jours=1, sait=True),
        _c("Le confronter à l'archive du bord", "Trois jours de recoupements : les dates, les signatures, ce que chacun avait intérêt à écrire.", exige="archive", jours=3, sait=True, juge=True)]}


def _lecture(c, etape):
    m, etat = c.mission["contenu"], _etat(c)
    g, sait, niveau = m["garant"], c.mission.get("sait"), m["niveau"]
    seul = c.mission.get("garant_mort")
    if seul or g != COGITATEUR and g not in c.equipage:
        g = c.capitaine["nom"]
    genes = [o for o in m["genes"] if o["veut"] == "changer"]
    promis = next((o for o in m["genes"] if o["qui"] == c.mission.get("promis")), None)
    autre = promis if promis and promis["veut"] == "changer" else next(iter(genes), None)
    par = c.mission.get("par") or autre and autre["qui"]  # à qui profite un texte changé
    lu = "Vous lisez" if g == c.capitaine["nom"] else f"{_dit(g).capitalize() if g == COGITATEUR else g} lit"
    cote = _c("Dire que l'acte est perdu", "Un murmure, puis des calculs. Chacun écrira le sien.", livrer=["perdue", c.mission.get("par") if etat in PERDU else promis and promis["qui"]], tenir=True, manque=1, contact=-6)
    if etat in PERDU:
        reciter = [_c("Réciter l'acte de mémoire, mot pour mot", f"{lu} pendant vingt minutes, sans une feuille. Personne ne demande le papier.", eclat=True, livrer=["exacte", None], manque=0.1, contact=4, service=5 + 2 * niveau)] if par_coeur(c, g) else [
            _c("Dire ce que vous en savez, et ce que vous avez oublié", "On vous croit pour l'essentiel. Le reste sera plaidé pendant des années.", livrer=["exacte", None], manque=0.5, contact=-2)]
        return {**etape, "texte": f"{m['vers']}. La salle est pleine, et le coffre est vide. Il reste ce que l'on a retenu.", "choix": [*reciter, cote]}
    if etat == "changee" and not sait:
        # Le bord l'ignore : rien ne le signale, et ce qu'il lit n'est plus l'acte.
        exact = _c("Lire l'acte tel qu'il est", f"{lu}. Au troisième rang, quelqu'un sourit un peu trop tôt.", livrer=["changee", par], manque=0.3, contact=-6)
    else:
        exact = _c("Lire l'acte tel qu'il a été écrit", f"{lu} jusqu'au bout, sans lever les yeux. On ne vous remercie pas, mais on se lève.", livrer=["exacte", None], contact=3, service=3 + niveau)
    info = ""
    if sait:
        info = " Trois lignes ne sont plus celles du départ : on a changé l'acte. Vous avez vos notes pour le rétablir." if etat == "changee" else " Le texte est bien celui du départ."
    if c.mission.get("juge"):
        info += " L'archive ne le contredit pas." if _vrai(c, m) else " Mais l'archive est formelle : l'acte lui-même ment. Ceux qui l'ont écrit le savaient."
    choix = [exact,
             _c("Le lire, puis dire que vous n'y croyez pas", "Le silence dure. Vous venez de peser plus lourd que le sceau." if g != COGITATEUR else "Le cogitateur récite, puis vous prenez la parole. Il vous regarde comme une erreur de calcul.",
                livrer=["doute", None], contact=-6, service=2, **({"eclat": True} if c.mission.get("juge") and not _vrai(c, m) else {}))]
    if etat == "changee" and sait:
        choix.append(_c("Lire le texte changé", "Les mots des autres sortent de votre bouche. Ils sont bien écrits.", livrer=["changee", par], contact=-4, confiance_tous=-20))
    elif autre and g != COGITATEUR:  # un cogitateur ne récite que l'acte
        somme = 0 if autre is promis else _somme(m, autre)
        choix.append(_c(f"Lire la version voulue par {autre['nom']}", "Personne ne bronche. L'équipage, lui, avait lu l'autre.", livrer=["changee", autre["qui"]], tenir=True, confiance_tous=-25, **({"credits": somme} if somme else {})))
    return {**etape, "texte": f"{m['vers']}. La salle est pleine. « {m['objet']} » : c'est ce que l'on attend de vous.{info}", "choix": choix if c.onu and not promis and etat == "intacte" else [*choix, cote]}  # un garant ne ment que si on le lui a demandé


def _vrai(c, m):
    return c.societe["depeches"][m["pli"]]["vrai"]


# --- Conduire quelqu'un ----------------------------------------------------------------------
def _etapes_personne(c, m):
    p = m["personne"]
    nom = p["nom"]
    jumeau = {"moment": "route", "texte": f"Un vaisseau s'annonce à {m['vers']} sous votre nom, avec votre signal. Il dit porter {nom}, et il a deux jours d'avance.", "choix": [
        _c("Publier votre journal de bord signé, heure par heure", "Il n'y a qu'un vaisseau qui ait pu voir ce que vous avez vu. L'autre éteint son signal.", eclat=True, exige="transmissions", choc=100, service=5 + 2 * m["niveau"]),
        _c("L'aborder avant qu'il n'accoste", "À l'intérieur : personne. Une voix enregistrée, et un fauteuil chaud.", exige="sas", poste="securite", combat="abordage", choc=200, jours=1, service=4),
        _c("Continuer sans rien dire", "Il accoste sans vous. On l'applaudit.", double=True)]} | {"but": "voler", "force": T.force(c, m["niveau"], True), "opposant": "le faux vaisseau"}
    n = H.tirage(c.graine, "voyage", p["id"], c.jour)
    route = [{"moment": "route", "scene": "cabine", "texte": "", "choix": []}, jumeau]
    return [{"moment": "depart", "texte": f"{nom} arrive avec une escorte, et un visage que tout le monde connaît. C'est à vous de dire qui monte à bord.", "choix": [
        _c("Relever la voix, l'iris et le sang devant deux témoins", "Une journée d'aiguilles et de politesse.", jours=1, reconnaitre=True, service=3),
        _c("Poser une question dont seule cette personne connaît la réponse", "Le renseignement a trouvé la question en une heure.", poste="renseignement", reconnaitre=True, service=3),
        _c("Se fier au visage et aux papiers", "Les papiers sont parfaits.")]},
        *(route if m["niveau"] > 1 else route[n % 2:][:1]),
        {"moment": "arrivee", "scene": "examen", "texte": "", "choix": []}, {"moment": "arrivee", "scene": "garantie", "texte": "", "choix": []}]


def _cabine(c, etape):
    p = c.mission["contenu"]["personne"]
    echange = not p["faux"] and H.tirage(c.graine, "echange", p["id"], c.jour) % 2 == 0
    return {**etape, "texte": f"Escale technique. {p['nom']} demande à rester seul·e dans sa cabine avec un médecin du port, porte fermée.", "choix": [
        _c("Poster quelqu'un de l'équipage à l'intérieur", "On échange des banalités sur la météo de dix mondes. Le médecin repart comme il est venu.", contact=-1, service=2),
        _c("Proposer plutôt le médecin du bord", "L'examen dure six minutes. Tout va bien.", poste="medecin", service=3),
        _c("Respecter sa demande", "La porte s'ouvre au bout d'une heure. On vous remercie.", contact=1, **({"echange": True} if echange else {}))]}


def _examen(c, etape):
    m = c.mission["contenu"]
    if _etat(c) in PERDU:
        return None
    if _etat(c) == "changee":  # pendant l'abordage, on n'a pas pris la personne : on l'a remplacée
        m["personne"]["faux"] = True
    double = " Un vaisseau portant votre nom a déjà débarqué quelqu'un portant ce nom." if m["personne"]["double"] else ""
    return {**etape, "texte": f"{m['vers']}. On ouvre le registre.{double} « Garantissez-vous que cette personne est {m['personne']['nom']}, et que ce vaisseau est La Parole ? »", "choix": [
        _c("Répondre tout de suite", "On vous tend le stylo."),
        _c("Demander un examen devant les deux parties", "Deux jours, trois laboratoires, et beaucoup de cafés.", jours=2, reconnaitre=True)]}


def _garantie(c, etape):
    m = c.mission["contenu"]
    p, sait, niveau = m["personne"], c.mission.get("sait"), m["niveau"]
    if _etat(c) in PERDU:
        return {**etape, "texte": f"{m['vers']}. On ouvre le registre, et la cabine est vide.", "choix": [
            _c("Dire ce qui s'est passé, minute par minute", "On écrit tout. Les recherches partiront de votre récit.", manque=0.8, contact=-6, service=2),
            _c("Dire que personne n'est jamais monté à bord", "On referme le registre. À bord, plus personne ne parle.", manque=1, contact=-12, confiance_tous=-60)]}
    if sait and p["faux"]:
        return {**etape, "texte": f"Ce n'est pas {p['nom']}. Le visage est juste, le sang ne l'est pas. La personne en face de vous le sait, et sait que vous le savez.", "choix": [
            _c("Le dire, et livrer l'imposteur", "On retrouve la vraie personne neuf jours plus tard, vivante, dans une remise. Elle demande à vous voir.", eclat=True, contact=8, service=5 + 2 * niveau),
            _c("Garantir quand même, contre de l'argent", "Votre signature est nette. Une seule personne, dans la salle, évite votre regard.", credits=1000 + 500 * niveau, contact=-15, confiance_tous=-30, rel={"ONU": -4})]}
    faux = p["faux"]
    texte = "L'examen est formel : c'est bien la bonne personne." if sait else "Vous n'avez que votre conviction."
    prudence = 0.3 if p["double"] and not sait else 0
    return {**etape, "texte": f"{texte} Le stylo attend.", "choix": [
        _c("Garantir", "Vous signez. Trois semaines plus tard, on trouve la vraie personne au fond d'une remise. Votre signature fait le tour du système." if faux else
           "Vous signez. " + ("Il faudra six jours d'avocats pour que l'on vous croie contre l'autre vaisseau." if prudence else "On vous croit, puisque c'est votre métier."),
           **({"manque": 0.7, "contact": -12, "rel": {"ONU": -3}} if faux else {"manque": prudence, "contact": 4, "service": 3 + niveau})),
        _c("Refuser de garantir", "On suspend tout. L'enquête vous donnera raison." if faux else "On suspend tout. L'enquête dira que c'était la bonne personne, et qu'elle a manqué son rendez-vous.",
           **({"contact": 3, "service": 4} if faux else {"manque": 0.6, "contact": -5}))]}


# --- Les effets propres aux garanties -----------------------------------------------------------
def appliquer(c, e):
    """Les lignes à montrer au joueur. Le reste des effets est appliqué par la carrière."""
    r, m, etat = [], c.mission, c.mission
    if "pli" in e:
        avant = _etat(c)
        etat["depeche"] = e["pli"]
        if m["contenu"].get("type") == "depeche":
            TEM.fait(c, "depeches", m["contenu"]["pli"], "changement_du_pli",
                     {"avant": avant, "apres": e["pli"], "par": e.get("par")})
    for k in ("promis", "sait", "juge", "par"):
        if k in e:
            etat[k] = e[k]
    if m["contenu"].get("type") == "depeche" and e.get("sait"):
        # Le choix existant effectue le recoupement ; ouvrir le panneau
        # ou connaître l'état privé du pli n'est pas une consultation.
        contenu = m["contenu"]
        if _etat(c) not in PERDU:
            texte = ("Le texte diffère des notes du départ." if _etat(c) == "changee"
                     else "Le texte correspond aux notes du départ.")
            if e.get("juge"):
                texte += (" L'archive ne le contredit pas." if _vrai(c, contenu)
                          else " L'archive contredit l'acte.")
            TEM.recevoir_document_prive(c, "depeches", contenu["pli"], "recoupement",
                                       texte, _dit(contenu["garant"]),
                                       "archive du bord" if e.get("juge") else "relecture devant témoin")
    if "garant" in e:
        m["contenu"]["garant"] = e["garant"]
    if "hostile" in e:
        o = _org(c, e["hostile"])
        if o:
            T.lier(c, o, -4)
    if "double" in e:
        m["contenu"]["personne"]["double"] = True
    if "echange" in e:
        m["contenu"]["personne"]["faux"] = True
    if "reconnaitre" in e:
        p, quai = m["contenu"]["personne"], c.etape()["moment"] == "depart"
        if quai and p["faux"]:
            p["faux"] = False
            r.append("Le sang n'est pas le bon. L'imposteur s'enfuit par les cuisines, et la vraie personne arrive une heure plus tard, furieuse.")
            m["eclat"] = True
        elif not quai:
            m["sait"] = True
        else:
            r.append("C'est bien la bonne personne. Reste à ce que ce soit la même à l'arrivée.")
    if "livrer" in e:
        r += _livrer(c, *e["livrer"], e.get("tenir"))
    return r


def _org(c, qui):
    """L'organisme derrière un opposant, s'il existe encore."""
    if qui in c.societe["ames"]:
        qui = c.societe["ames"][qui]["org"]
    return qui if qui in c.societe["orgs"] else None


def _livrer(c, issue, par, tenir):
    """Le monde apprend ce que le bord a dit. Une promesse trahie se paie, une promesse tenue aussi."""
    contenu, r = c.mission["contenu"], []
    promis = c.mission.get("promis")
    o = promis and _org(c, promis)
    if o and tenir:
        T.lier(c, o, 10)
    elif o and issue in ("exacte", "doute"):
        T.lier(c, o, -20)
        r.append(f"On s'en souviendra, du côté {O.de(O.org(c.societe, o))} : vous aviez promis autre chose.")
    d = c.societe["depeches"][contenu["pli"]]
    # D.livrer retire l'acte de la collection active. Conserver le document
    # avant sa disparition, sans le remettre dans le monde ni dans le savoir.
    from copy import deepcopy
    acte = deepcopy(d)
    phrase = D.livrer(c.societe, c.monde, contenu["pli"], issue, par)
    c.mission["livree"] = issue
    TEM.fait(c, "depeches", contenu["pli"], "livraison",
             {"acte": acte, "issue": issue, "par": par, "garant": contenu["garant"]})
    if phrase:
        TEM.recevoir_document_prive(c, "depeches", contenu["pli"], "retour_de_livraison",
                                   phrase, acte["destinataire"], "remise au destinataire")
    return r + ([phrase] if phrase else [])
