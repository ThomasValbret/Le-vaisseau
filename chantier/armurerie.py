"""Les armes politiques à bord de La Parole : les obtenir, les charger, les montrer, les rendre.

Ni la technique ni l'argent n'y suffisent. On vise une famille d'armes ; les ports proposent alors les démarches qui y mènent :
une audience, une garde partagée avec un allié, un parrain, ou un vol. Les règles communes à tous sont dans societe/arsenal.py.
Ici, ce que le vaisseau vit : la mission, la soute, le secret, la dette, et ce que les autres en pensent.
"""
from random import Random

from objets.catalogue import OBJETS, accessibles
from societe import arsenal as W
from societe import habitats as B
from societe.catalogue import OU, de, org
from societe.reseau import entente

from . import allegeance as A
from . import contenu as C
from . import fautes as F
from . import histoire as H
from . import travaux as T
from .conversions import choix as _c
from .vaisseau import Interdit

CREDITS = 150            # crédits du bord pour une unité de la caisse d'un organisme
PLACES = 2               # charges que l'on garde sans tourelle ; chaque tourelle en ajoute autant
NEUVES = 2               # charges livrées avec un titre
DEGATS = 5               # crédits par point de dégâts
RARE = {"nucleaire": 1, "antimatiere": 4, "relativiste": 3, "autonome": 1}
PREMIERE = {"nucleaire": "torpille_fission", "antimatiere": "charge_antimatiere", "relativiste": "canon_relativiste", "autonome": "voix_affranchie", "chimique": "charge_toxique", "biologique": "charge_pathogene"}
FRAPPE = ("nucleaire", "antimatiere", "relativiste")  # celles que l'on peut montrer, ou tirer
RAPPEL, PATIENCE = 8, 10  # mois avant que le parrain réclame son dû, puis avant qu'il parle
DEFENSES, DETOUR = 250, 300

AIDE = """\
ARMES     armurerie                           les armes politiques : vos titres, vos charges, ce qui manque
          viser FAMILLE | viser rien          les ports proposent alors de quoi obtenir un titre
          armer OBJET N                       achète ou fabrique des charges, une fois le titre obtenu
          desarmer FAMILLE                    y renonce, et vide la soute"""


# --- Lire --------------------------------------------------------------------------------
def soute(c):
    """{objet: nombre} : les charges à bord."""
    return c.societe["armes"].setdefault("soute", {})


def regime(id_):
    return OBJETS[id_].details["politique"]


def places(c):
    return PLACES * (1 + c.vaisseau.nombre("arme"))


def credit(c):
    """Ce que chacun pense du vaisseau : le contact personnel, et un peu de ce qu'en pense la faction qu'il gouverne."""
    pouvoir = c.societe["pouvoir"]
    return lambda o: T.contact(c, o) + sum(max(-20, min(40, c.relations[f] // 4)) for f in C.FACTIONS if pouvoir.get(f) == o)


def existe(c, g):
    """Quelqu'un, quelque part, sait-il en faire ?"""
    technos = W.REGIMES[g][1]
    return not technos or any(x in c.bord.monde.connues for x in technos)


def voies(c, g):
    return [] if not existe(c, g) else W.voies(c.societe, c.monde, W.BORD, g, credit(c))


def charges(c):
    """Celles que l'on peut montrer ou tirer, la moins terrible d'abord."""
    return sorted((k for k, n in soute(c).items() if n and regime(k) in FRAPPE and W.titre(c.societe, W.BORD, regime(k))), key=lambda k: (OBJETS[k].valeurs.get("degats", 0), k))


def _prix(id_):
    return round(OBJETS[id_].valeurs.get("degats", 400) * DEGATS * RARE[regime(id_)])


def catalogue(c):
    """{objet: (« acheter » ou « fabriquer », crédits, ce qui l'empêche ici ou None)} pour les titres détenus."""
    r, titres = {}, W.titres(c.societe, W.BORD)
    for k, comment in accessibles(c.bord, titres).items():
        o = OBJETS[k]
        if "politique" not in o.details or o.type not in ("arme", "munition") and regime(k) != "autonome":
            continue
        cache, port = W.titre(c.societe, W.BORD, regime(k))["secret"], C.LIEUX[c.lieu]["niveau"] >= 3
        if comment == "fabriquer" and c.vaisseau.nombre("atelier"):
            r[k] = "fabriquer", _prix(k) // 2, None
        else:
            r[k] = "acheter", _prix(k), "aucun marchand ne vend à qui se cache" if cache else None if port else "il faut un port de niveau 3"
    return r


# --- Les démarches -----------------------------------------------------------------------
def _scenes(voie, prix):
    """[(texte, choix, plus)] : chacune garde une issue sans équipement ni crédits."""
    if voie == "autorisation":
        return [("La commission siège à huis clos. Onze personnes, une seule question : qui, à bord, dira non ?", (
            _c("Répondre : moi, et dire dans quel cas", "Un long silence. La présidente note quelque chose, puis souligne.", eclat=True),
            _c("Proposer deux clés, tenues par deux personnes", "On vous demande les noms. Vous les aviez.", poste="second", confiance_tous=10),
            _c("Répondre que la machine ne se trompe pas", "Onze stylos se posent en même temps.", manque=1, contact=-6))),
            ("Reste le cautionnement. Il paie les inspecteurs, et l'endroit où l'on démontera tout cela un jour.", (
                _c("Verser le cautionnement", "On vous remet un sceau, un registre vide, et une adresse où écrire si vous regrettez.", credits=-prix),
                _c("Accepter plutôt un inspecteur à bord, le temps du voyage", "Il dort devant la soute. L'équipage apprend à passer par ailleurs.", jours=6, confiance_tous=-25),
                _c("Retirer votre demande", "La présidente vous serre la main plus longtemps que prévu.", manque=1, contact=4)))]
    if voie == "partage":
        return [("L'allié envoie deux caisses, et un officier qui porte la moitié de la clé. L'autre moitié est pour vous.", (
            _c("Payer votre part de la garde", "Le reçu ne dit pas de quoi.", credits=-prix),
            _c("Offrir vos services en échange", "On vous confie trois courriers que personne d'autre ne voulait porter.", jours=8, contact=-2),
            _c("Refuser la moitié de clé", "L'officier repart avec les deux caisses. Il a l'air soulagé.", manque=1, contact=-5))),
            ("La nuit, l'officier vous réveille. Un ordre est arrivé, avec les bons codes : armer la première charge. Personne n'a parlé de guerre.", (
                _c("Garder votre moitié de clé, et rappeler de vive voix", "Un exercice, dit-on après quarante minutes. Puis on corrige : non, un faux.", eclat=True, contact=5),
                _c("Faire vérifier l'ordre par les transmissions", "Les codes sont bons. L'heure ne l'est pas.", poste="transmissions", contact=3),
                _c("Tourner la clé", "Rien ne part. C'était un essai, et vous ne l'avez pas réussi.", manque=1, contact=-15, confiance_tous=-40)))]
    if voie == "parrain":
        return [("Le rendez-vous est un point vide, loin de toute route. Un cargo sans nom vous attend, feux éteints. Il demande si vous êtes seul.", (
            _c("Payer, et ne rien demander", "On compte deux fois. On vous souhaite de ne jamais vous en servir.", credits=-prix),
            _c("Ne rien payer, et devoir davantage", "« Alors nous nous reverrons. » C'est dit sans méchanceté.", confiance_tous=-10, contact=-3),
            _c("Rallumer vos feux, et rentrer", "Le cargo n'était plus là avant vous.", manque=1, contact=-8, confiance_tous=10))),
            ("À bord, on a vu les caisses. Quelqu'un demande ce qu'elles contiennent, devant tout le monde.", (
                _c("Le dire", "On se tait. Plus tard, quelqu'un pose une couverture sur les caisses, comme sur un miroir.", confiance_tous=-15),
                _c("Dire que ce sont des pièces de moteur", "Le chef mécanicien vous regarde. Il ne dit rien, et n'oubliera pas.", confiance_tous=-30),
                _c("Les jeter dans le vide", "Elles tournent longtemps dans la lumière du sas.", manque=1, contact=-15, confiance_tous=25)))]
    if voie == "dette":
        return [("On vous rappelle ce que vous devez. Une caisse à déposer, un registre à ne pas remplir. Rien de plus, dit-on.", (
            _c("Payer pour être quitte", "Le montant était déjà écrit sur le reçu.", credits=-prix),
            _c("Déposer la caisse", "Vous n'avez pas demandé ce qu'elle contenait. Le navigateur, si.", rel={"ONU": -4}, confiance_tous=-20),
            _c("Refuser", "« Vous savez ce que nous savons. » La liaison se coupe proprement.", manque=1, contact=-10)))]
    return [("Le dépôt n'est sur aucune carte. Quatre gardes, dont un qui parle tout seul. Le reste est automatique, et ne dort pas.", (
        _c("Entrer par la force", "Le garde qui parlait se tait. Vous repartez avec deux caisses, et son visage.", exige="arme", combat="assaut", choc=500, confiance_tous=-20),
        _c("Endormir les machines avec le hacker de bord", "Pendant neuf minutes, le dépôt croit que rien ne bouge. C'est aussi ce que diront ses registres.", poste="hacker", eclat=True, jours=2),
        _c("Attendre la relève, et la soudoyer", "Il ne compte pas. Il demande seulement si c'est pour s'en servir.", credits=-prix, jours=4),
        _c("Renoncer", "Vous regardez les lumières du dépôt rapetisser. Personne à bord ne dit que c'est dommage.", manque=1, confiance_tous=10)))]


NOMS = {"autorisation": "Audience à huis clos", "partage": "Garde partagée", "parrain": "Rendez-vous sans nom", "vol": "Dépôt à ouvrir", "dette": "Ce que vous devez"}


def _demande(c, g, voie):
    s, o = c.societe, voie["aupres"]
    nom = W.REGIMES[g][0]
    return {
        "autorisation": f"{H.maj(org(s, o).nom)} peut vous autoriser à détenir des {nom}. Il faut l'en convaincre de vive voix.", "partage": f"{H.maj(org(s, o).nom)} accepte de partager la garde de ses {nom}. Un traité, deux moitiés de clé.",
        "parrain": f"Quelqu'un, chez {org(s, o).nom}, fournirait des {nom} sans rien écrire. Vous lui devriez quelque chose.", "vol": f"Des {nom} dorment dans un dépôt {de(org(s, o))}. Personne ne vous y a invité, sauf ses ennemis.",
        "dette": f"{H.maj(org(s, o).nom)} : ceux qui vous ont fourni des {nom} vous rappellent votre dette.",
    }[voie["voie"]]


def _mission(c, g, voie):
    """Une démarche, sous la forme d'une mission ordinaire ; None si ce port n'y mène pas."""
    s, o, k = c.societe, voie["aupres"], voie.get("habitat")
    ici = "Ceinture" if org(s, o).lieu == "Confins" else org(s, o).lieu
    ports = A.ouverts(c)
    if not ports or not k and ici != c.lieu:
        return None
    vers, detour, plus = ports[H.tirage(c.graine, "titre", g, voie["voie"], o, c.jour - c.quai) % len(ports)], {}, {}
    if k:
        h = s["habitats"][k]
        detour = {"etape": {"id": k, "nom": h["nom"]}, "troncons": [max(0.003, B.trajet(s, a, b, c.monde["mois"])) for a, b in ((c.lieu, k), (k, vers))]}
    prix = (voie["prix"] or 40) * CREDITS
    client = o
    if voie["voie"] == "vol":
        client = min((b for b in s["orgs"] if b != o), key=lambda b: (entente(s, o, b), b))
        plus = {"cible": s["habitats"][k]["nom"] if k else "le dépôt"}
    force = min(3, voie.get("force", 0) // DEFENSES)
    m = {"id": "contrat", "type": "titre", "regime": g, "voie": voie["voie"], "aupres": o, **detour, "client": client, "niveau": c.rang, "titre": NOMS[voie["voie"]], "de": c.lieu, "vers": vers, "delai": 60, "indemnite": 0, "influence": 0,
         "ordre": _demande(c, g, voie), "objet": _demande(c, g, voie), "etapes": [T._etape(t, x, c.rang, force, **(plus if any("combat" in y for y in x) else {})) for t, x in _scenes(voie["voie"], prix)]}
    return None if k and (c.trajet(m) or DETOUR + 1) > DETOUR else m


def offres(c):
    """Une démarche par voie ouverte vers l'arme visée, et les dettes à rendre."""
    if c.mission:
        return []
    a, r = c.societe["armes"], []
    for g in W.REGIMES:
        x = W.titre(c.societe, W.BORD, g)
        if x and _du(c, x):
            r.append(_mission(c, g, {"voie": "dette", "aupres": x["aupres"], "prix": 30}))
    g, vues = a.get("vise"), set()
    for v in voies(c, g) if g else ():
        if not v["manque"] and v["voie"] not in vues:
            m = _mission(c, g, v)
            if m:
                vues.add(v["voie"])
                r.append(m)
    return [m for m in r if m]


def _du(c, x):
    return x.get("rappel") is not None and c.monde["mois"] >= x["rappel"] and x["aupres"] in c.societe["orgs"]


def terminer(c, m):
    """La démarche est finie : le titre et ses premières charges, ou rien. Une phrase pour le journal, ou None."""
    if m.get("type") != "titre":
        return None
    s, g, reussi = c.societe, m["regime"], T.manque(c) <= 0.5
    if m["voie"] == "dette":
        x = W.titre(s, W.BORD, g)
        if not x:
            return None
        if reussi:
            x["rappel"] = None
            return "Vous ne devez plus rien à ceux qui vous ont armés. Ils savent toujours."
        return _reveler(c, g)
    if not reussi:
        return f"Vous repartez sans titre pour des {W.REGIMES[g][0]}."
    W.obtenir(s, c.monde, W.BORD, g, m["voie"], m["aupres"], lambda o: 100)
    x = W.titre(s, W.BORD, g)
    if not x:
        return "Entre-temps, le monde a changé : ce que l'on vous avait promis n'existe plus."
    s["armes"]["vise"] = None
    if m["voie"] == "parrain":
        x["rappel"] = c.monde["mois"] + RAPPEL
    n = max(0, min(NEUVES, places(c) - sum(soute(c).values())))
    if n:
        soute(c)[PREMIERE[g]] = soute(c).get(PREMIERE[g], 0) + n
    if not x["secret"]:
        _juger(c, g, 0.15)
    return f"À bord, désormais : {n} × {OBJETS[PREMIERE[g]].nom.lower()}. " + ("Personne d'autre ne le sait." if x["secret"] else "Tout le monde le sait.")


# --- Ce qu'il en coûte -------------------------------------------------------------------
def _juger(c, g, force, faction=0):
    """Chaque organisme revoit son opinion. faction : ce que perdent les gouvernements signataires d'un traité, et l'ONU."""
    for o, n in W.reactions(c.societe, W.BORD, g).items():
        c.contacts[o] = max(-100, min(100, T.contact(c, o) - round(n * force)))
    signes = c.societe["armes"]["traites"].get(g, ())
    for f in C.FACTIONS:
        if f == "ONU" or c.societe["pouvoir"].get(f) in signes:
            c.relations[f] -= faction


def _reveler(c, g):
    n = W.reveler(c.societe, c.monde, W.BORD, g)
    if not n:
        return None
    _juger(c, g, 0.5, 12)
    A.grief(c, "arme", f"vous avez caché des {W.REGIMES[g][0]} à bord")
    F.apprendre(c, F.commettre(c, "arme", 72, f"avoir caché des {W.REGIMES[g][0]} à bord"), "un contrôle de la soute", annoncer=False)
    fermes = [l for l in C.LIEUX if A.arme_refusee(c, l)]
    return f"{H.maj(n['texte'])}." + (f" Ports fermés : {', '.join(fermes)}. Pour y revenir : desarmer {g}." if fermes else "")


def preparer(c, m):
    """À la première scène où l'on se bat, avoir de telles armes à bord ajoute deux choix."""
    armes = charges(c)
    i = next((i for i, e in enumerate(m["etapes"]) if any("combat" in x for x in e.get("choix", ()))), None)
    if not armes or i is None or m.get("type") == "titre":
        return m
    k, e = armes[0], m["etapes"][i]
    habitat = m.get("etape", {}).get("id") if m.get("besoin") == "attaquer" else None
    suite = "Vous ne le reconnaissez plus sur aucune image." if habitat else "La lumière arrive avant le compteur. Il n'y a rien à secourir."
    plus = [_c("Montrer ce que vous avez en soute", "Tout s'arrête, y compris à votre bord. On vous laisse passer, et l'on vous laissera désormais toujours seul.", confiance_tous=-25, arme={"objet": k, "tir": False}),
            _c(f"Tirer : {OBJETS[k].nom.lower()}", suite, exige="arme", confiance_tous=-150, arme={"objet": k, "tir": True, "habitat": habitat})]
    return {**m, "etapes": [*m["etapes"][:i], {**e, "choix": [*e["choix"], *plus]}, *m["etapes"][i + 1:]]}


def appliquer(c, effets):
    """La suite d'un tel choix. Rend des phrases."""
    if "arme" not in effets:
        return []
    k, tir, habitat = effets["arme"]["objet"], effets["arme"]["tir"], effets["arme"].get("habitat")
    g, s = regime(k), c.societe
    if not W.titre(s, W.BORD, g) or not soute(c).get(k):
        return ["La soute est vide. On ne sait pas depuis quand."]
    lignes = [_reveler(c, g)]
    if tir:
        soute(c)[k] -= 1
        n = W.employer(s, c.monde, W.BORD, g, habitat, Random(f"{c.graine}|frappe|{c.jour}")) if habitat else None
        W.titre(s, W.BORD, g)["voie"] = "frappe"
        _juger(c, g, 3 if n else 1, 40 if n else 15)
        A.grief(c, "arme", f"vous avez tiré une arme que personne ne tire ({OBJETS[k].nom.lower()})")
        lignes.append(f"{H.maj(n['texte'])}." if n else "Personne n'a survécu en face. À bord, personne ne parle.")
    return [l for l in lignes if l]


def mois(c):
    """Le secret s'use, le parrain s'impatiente, l'allié reprend ce qu'il a confié. Rend des phrases."""
    lignes, s = [], c.societe
    for g in W.REGIMES:
        x = W.titre(s, W.BORD, g)
        if not x:
            continue
        aupres = x["aupres"] if x["aupres"] in s["orgs"] else None
        if x["secret"]:
            a_bord = sum(n for k, n in soute(c).items() if regime(k) == g)
            if H.tirage(c.graine, "secret", g, c.monde["mois"]) % 200 < 2 + a_bord:
                lignes.append(_reveler(c, g))
            elif _du(c, x) and c.monde["mois"] == x["rappel"]:
                lignes.append(f"Un message sans signature : « Il est temps de nous rendre service. » On vous attend {OU[org(s, aupres).lieu]}.")
            elif _du(c, x) and c.monde["mois"] > x["rappel"] + PATIENCE:
                x["rappel"] = None
                lignes.append(f"Votre parrain s'est lassé d'attendre. {_reveler(c, g)}")
        elif x["voie"] in ("autorisation", "partage") and aupres and credit(c)(aupres) < (0 if x["voie"] == "autorisation" else 15):
            lignes.append(f"{H.maj(org(s, aupres).nom)} {W.A.verbe(s, aupres, 'retire', 'retirent')} sa confiance : on vient chercher vos {W.REGIMES[g][0]}.")
            _vider(c, g)
    return [l for l in lignes if l]


# --- Les ordres du capitaine -------------------------------------------------------------
def _famille(mot):
    if mot not in W.REGIMES:
        raise Interdit("Familles : " + ", ".join(W.REGIMES) + ".")
    return mot


def viser(c, mot):
    """Fait savoir, à voix basse, ce que l'on cherche."""
    if mot != "rien" and W.titre(c.societe, W.BORD, _famille(mot)):
        raise Interdit("Vous avez déjà ce titre.")
    c.societe["armes"]["vise"] = None if mot == "rien" else mot


def armer(c, id_, nombre=1):
    c._a_quai()
    if id_ not in OBJETS or "politique" not in OBJETS[id_].details:
        raise Interdit("Cette arme n'est pas de celles-là. Tapez armurerie.")
    if not W.titre(c.societe, W.BORD, regime(id_)):
        raise Interdit(f"Il faut un titre pour des {W.REGIMES[regime(id_)][0]}. Pour en chercher un : viser {regime(id_)}.")
    if id_ not in catalogue(c):
        raise Interdit("Le bord ne connaît pas encore cette technologie.")
    comment, prix, obstacle = catalogue(c)[id_]
    if obstacle:
        raise Interdit(f"Impossible : {obstacle}.")
    if nombre < 1 or sum(soute(c).values()) + nombre > places(c):
        raise Interdit(f"La soute garde {places(c)} charges au plus, dans des conditions que l'on puisse avouer.")
    if prix * nombre > c.credits:
        raise Interdit(f"Il faut {prix * nombre} crédits, vous en avez {c.credits}.")
    c.credits -= prix * nombre
    soute(c)[id_] = soute(c).get(id_, 0) + nombre
    return comment, prix * nombre


def _vider(c, g):
    c.societe["armes"]["soute"] = {k: n for k, n in soute(c).items() if n and regime(k) != g}
    return W.rendre(c.societe, c.monde, W.BORD, g)


def desarmer(c, g):
    """Renoncer rouvre les ports, et rend une partie de l'estime perdue."""
    c._a_quai()
    x = W.titre(c.societe, W.BORD, _famille(g))
    if not x:
        raise Interdit("Vous n'en avez pas.")
    n = _vider(c, g)
    if n and x["voie"] != "frappe":  # ce que l'on a tiré ne se rend pas
        _juger(c, g, -0.25, -4)
    return f"{H.maj(n['texte'])}." if n else "Tout part dans un haut fourneau, la nuit. Personne n'aura su."


# --- L'écran -----------------------------------------------------------------------------
def ecran(c):
    s, vise = c.societe, c.societe["armes"].get("vise")
    lignes = ["Ces armes ne s'achètent pas avec de l'argent seul. Il faut un titre, et chaque façon de l'obtenir laisse une trace."]
    for g, (nom, *_) in W.REGIMES.items():
        x = W.titre(s, W.BORD, g)
        lignes.append(f"{g.upper()} : {nom}" + (" (visées)" if g == vise else ""))
        if x:
            lignes.append(f"  Titre : {W.DIT[x['voie']]}, depuis {H.date(x['depuis'])}, " + ("secret" if x["secret"] else "connu de tous") + (" ; une dette vous attend" if _du(c, x) else ""))
            continue
        liste = voies(c, g)
        if not liste:
            lignes.append("  Personne ne sait encore en faire, ou ne l'a dit.")
        vues = set()
        for v in liste:
            if v["voie"] not in vues:
                vues.add(v["voie"])
                manque = "il manque : " + ", ".join(v["manque"]) if v["manque"] else "possible, " + (f"depuis tout port assez proche de {s['habitats'][v['habitat']]['nom']}" if v.get("habitat") else OU[org(s, v["aupres"]).lieu])
                lignes.append(f"  {v['voie']:13} {org(s, v['aupres']).nom} : {manque}")
    lignes.append(f"EN SOUTE ({sum(soute(c).values())} sur {places(c)}) : " + (", ".join(f"{n} × {OBJETS[k].nom.lower()}" for k, n in soute(c).items() if n) or "rien"))
    for k, (comment, prix, obstacle) in catalogue(c).items():
        lignes.append(f"  {k:24} {OBJETS[k].nom:32} {comment}, {prix} crédits" + (f"  [{obstacle}]" if obstacle else ""))
    fermes = [l for l in C.LIEUX if A.arme_refusee(c, l)]
    return "\n".join(lignes + ([f"Ports fermés à cause d'elles : {', '.join(fermes)}."] if fermes else []) + ["viser FAMILLE | armer OBJET N | desarmer FAMILLE"])


def commande(c, cmd, args):
    """Le texte d'une commande de ce module, ou None."""
    if cmd not in ("armurerie", "viser", "armer", "desarmer"):
        return None
    if cmd == "armurerie":
        return ecran(c)
    if not args or cmd == "armer" and len(args) > 1 and not args[1].isdigit():
        raise Interdit("Exemples : viser nucleaire, armer torpille_fission 2, desarmer nucleaire.")
    mot = args[0].lower()
    if cmd == "viser":
        viser(c, mot)
        return "Vous ne cherchez plus rien." if mot == "rien" else f"On sait, à voix basse, ce que vous cherchez. Les démarches possibles apparaissent dans missions.\n{ecran(c)}"
    if cmd == "desarmer":
        return desarmer(c, mot)
    comment, prix = armer(c, mot, int(args[1]) if len(args) > 1 else 1)
    return f"{'Fabriqué' if comment == 'fabriquer' else 'Livré'} : {OBJETS[mot].nom.lower()}, {prix} crédits."
