"""Les programmes de propulsion : qui s'allie avec qui pour trouver un moteur, et ce que l'alliance laisse derrière elle.

Rien n'est écrit d'avance. Chaque mois, tout laboratoire du métier compte ce qu'il peut réunir autour de lui, d'après les lois en vigueur,
les ententes, les caisses et les écoles du moment. Ce qu'il réunit décide de ce qu'il cherche bien : l'argent privé veut des moteurs qui se
vendent, une armée veut de la poussée, une école réservée à quelques-uns donne des théoriciens. La même technique naît donc d'un programme
public dans une partie, d'une alliance d'armateurs dans une autre, et le monde n'en hérite pas de la même façon.
"""
from functools import lru_cache

from chantier import histoire as H
from technologies.catalogue import TECHNOS
from technologies.filiere import allegent, liees
from technologies.monde import LIEUX as PORTS
from technologies.principes import heurts

from . import habitats as B
from . import politiques as P
from .catalogue import FACTION, GENRES, OU, de, org

METIERS = ("propulsion", "interstellaire")   # un programme naît chez qui fait des moteurs, ou des nefs
ENTENTE = 25          # en dessous, on ne met rien en commun
RICHE = 45            # caisse à partir de laquelle on finance les autres
APPORTS = 2           # il faut au moins deux apports, dont un venu d'ailleurs
PART = 0.25           # ce que chaque apport qui convient ajoute à l'élan
AU_PLUS = 2.0
COUT = 0.25           # ce que chaque membre verse par mois
# apport : comment on le dit, {} étant celui qui l'apporte
APPORTE = {
    "laboratoire": "son propre laboratoire", "public": "la recherche publique {de}", "ecole": "les écoles gratuites {de}", "elite": "les écoles payantes {de}", "maison": "les apprentis qu'il forme lui-même",
    "argent": "l'argent {de}", "onu": "l'accord {de}", "armee": "les bancs d'essai militaires {de}", "ouvert": "les plans ouverts {de}", "usine": "les ateliers {de}",
}
SUITES = {
    "elite": "les places du chantier vont à ceux qui sortent des mêmes écoles", "armee": "les plans restent sous clé, et les voisins s'arment", "ouvert": "les plans sont publiés le jour même",
    "onu": "chaque partenaire reçoit les plans, à égalité", "public": "la découverte appartient à tous ceux qui ont payé l'impôt", "ecole": "des enfants de partout veulent en être", "argent": "ceux qui ont payé se remboursent d'abord",
}


def _entente(s, x, y):
    return 100 if x == y else s["ententes"].get(H.paire(x, y), 0)


def _amis(s, o):
    """Ceux avec qui l'on s'entend assez pour partager, les meilleurs d'abord."""
    return sorted((x for x in s["orgs"] if x != o and _entente(s, o, x) >= ENTENTE), key=lambda x: (-_entente(s, o, x), x))


def _apports(s, o):
    """{apport: qui l'apporte}. Chacun vient d'une loi, d'une mesure, d'une caisse ou d'une entente qui existe ce mois-ci."""
    e, x, amis = s["orgs"][o], org(s, o), _amis(s, o)
    sien, r = set(e.get("politiques", ())), {}
    if x.genre == "laboratoire" or "recherche_maison" in sien:
        r["laboratoire"] = o
    if "ecole_maison" in sien:
        r["maison"] = o
    lois = {q: set(s["orgs"][q].get("politiques", ())) for q in (o, *amis)}
    decideurs = [q for q in (o, *amis) if P.gouverne(s, q)]
    maitre = s["pouvoir"].get(FACTION.get(x.lieu))
    if maitre in s["orgs"] and maitre not in decideurs and _entente(s, o, maitre) > -ENTENTE:   # chez soi, il suffit de ne pas être en froid
        decideurs.append(maitre)
        lois[maitre] = set(s["orgs"][maitre].get("politiques", ()))
    for q in decideurs:
        for loi, apport in (("recherche", "public"), ("ecole", "ecole"), ("ecole_payante", "elite"), ("garde_civile", "armee"), ("brevets_ouverts", "ouvert")):
            if loi in lois[q]:
                r.setdefault(apport, q)
    if "licences" in sien:
        r.setdefault("ouvert", o)
    for q in amis:
        y = org(s, q)
        if y.genre in ("banque", "corporation", "etat") and s["orgs"][q]["caisse"] >= RICHE:
            r.setdefault("argent", q)
        if y.genre == "onu":
            r.setdefault("onu", q)
        if "armement" in y.domaines and y.genre != "reseau":
            r.setdefault("armee", q)
        if y.genre == "ong" and "calcul" in y.domaines:
            r.setdefault("ouvert", q)
        if y.genre == "corporation" and {"structure", "fabrication"} & set(y.domaines):
            r.setdefault("usine", q)
    if "secret" in sien or "armee" in r and "licences" not in sien:
        r.pop("ouvert", None)      # on ne publie pas ce que l'on cache
    return r


def former(s):
    """Les programmes du mois, les mieux entourés d'abord."""
    v = []
    for o in s["orgs"]:
        x = org(s, o)
        if not GENRES[x.genre].savoir or not set(METIERS) & set(x.domaines):
            continue
        apports = _apports(s, o)
        if len(apports) >= APPORTS and set(apports.values()) - {o}:
            v.append({"porteur": o, "lieu": x.lieu, "apports": apports})
    return sorted(v, key=lambda p: (-len(p["apports"]), p["porteur"]))


def avancer(s):
    """Une fois par mois : on se compte, et chacun verse sa part. Sans caisse, l'élan retombe."""
    s["programmes"] = former(s)
    for p in s["programmes"]:
        for q in {p["porteur"], *p["apports"].values()}:
            B.bourse(s, q, -COUT)


@lru_cache(maxsize=None)
def _attraits(id_):
    """Les apports qui conviennent à une technologie, d'après ce qu'elle est."""
    if id_ not in liees():
        return frozenset()
    t, m = TECHNOS[id_], TECHNOS[id_].monde
    danger = heurts(id_).get("danger", 0) >= 2 or m.get("conflits", 0) >= 3
    r = {"laboratoire"}
    if t.palier >= 3:                                    # une théorie se paie longtemps avant de servir
        r |= {"public", "elite"}
    if t.palier <= 2:
        r |= {"maison", "ecole"}
    if m.get("couts", 0) < 0 or m.get("prosperite", 0) > 0 and t.palier <= 3:
        r.add("argent")
    if id_ in allegent() or t.installation in ("equipement", "carlingue") and t.palier <= 3:
        r.add("usine")
    if danger or t.vaisseau.get("poussee", 0) >= 15:
        r.add("armee")
    if not danger:
        r |= {"onu", "ouvert"} if m.get("autonomie", 0) > 0 or t.palier <= 2 else {"onu"}
    return frozenset(r)


def force(p, id_):
    """De 1 à AU_PLUS : ce que ce programme fait à cette recherche. Un apport qui ne convient pas ne sert à rien."""
    return min(AU_PLUS, 1 + PART * len(_attraits(id_) & p["apports"].keys())) if _attraits(id_) else 1.0


def meilleur(s, id_, lieu=None):
    """Le programme qui pousse le plus cette technologie, ici ou n'importe où, ou None."""
    v = [p for p in s.get("programmes", ()) if lieu in (None, p["lieu"]) and force(p, id_) > 1]
    return max(v, key=lambda p: (force(p, id_), p["porteur"]), default=None)


def elan(s, id_):
    p = meilleur(s, id_)
    return force(p, id_) if p else 1.0


def poids(s, id_):
    """Par port : là où un programme cherche, on trouve plus volontiers."""
    return [force(p, id_) ** 2 if (p := meilleur(s, id_, l)) else 1.0 for l in PORTS]


def _voie(p, id_):
    """Les apports qui ont vraiment compté."""
    return [k for k in p["apports"] if k in _attraits(id_)]


def _dire(s, apport, q, porteur):
    texte = APPORTE[apport]
    if q == porteur:                # ce qu'il apporte lui-même : « ses écoles payantes »
        for article, sien in (("les ", "ses "), ("la ", "sa "), ("l'", "son ")):
            if texte.startswith(article):
                return sien + texte[len(article):].replace(" {de}", "")
    return texte.replace("{de}", de(org(s, q)) if q in s["orgs"] else "de gens partis depuis")


def raconter(s, voie):
    """« le programme de la Société Proxima, avec l'argent de… et l'accord de… »"""
    if voie["porteur"] not in s["orgs"]:
        return "un programme dont les membres se sont séparés depuis"
    morceaux = [_dire(s, k, q, voie["porteur"]) for k, q in voie["apports"].items() if k not in ("laboratoire", "maison")]
    return f"le programme {de(org(s, voie['porteur']))}" + (", avec " + (morceaux[0] if len(morceaux) == 1 else ", ".join(morceaux[:-1]) + " et " + morceaux[-1]) if morceaux else "")


def attribuer(s, id_, lieu, savant=None):
    """Le programme à qui revient une découverte faite ici, ou None. savant : l'organisme de celui qui l'a trouvée ; un étranger au programme ne lui doit rien."""
    p = meilleur(s, id_, lieu)
    if p and savant in (None, p["porteur"], *p["apports"].values()):
        utiles = _voie(p, id_)
        s.setdefault("voies", {})[id_] = {"porteur": p["porteur"], "lieu": lieu, "apports": {k: p["apports"][k] for k in utiles}, "suite": pese[H.tirage(s["graine"], "voie", id_) % len(pese)] if (pese := [k for k in utiles if k in SUITES]) else None}
        return p
    return None


def recolter(s, m, id_):
    """Ce que la voie suivie laisse au monde : qui reçoit les plans, et qui reste dehors."""
    voie = s.get("voies", {}).get(id_)
    if not voie or TECHNOS[id_].generique or not TECHNOS[id_].palier:
        return
    n, k, lieu = TECHNOS[id_].palier, voie["suite"], voie["lieu"]
    p, connus = s["peuples"][lieu], s["savoirs"][id_]
    if k in ("onu", "ouvert"):
        for q in sorted({*voie["apports"].values()} - {voie["porteur"]}):     # sans ordre, un ensemble change d'un lancement à l'autre
            if q in s["orgs"] and GENRES[org(s, q).genre].savoir:
                connus[q] = max(connus.get(q, 0), 90)
    if k == "ouvert":
        for q in s["orgs"]:
            if org(s, q).genre == "laboratoire":
                connus[q] = max(connus.get(q, 0), 75)
    elif k == "elite":
        p["inegalites"], p["technique"] = min(100, p["inegalites"] + 0.8 * n), min(100, p["technique"] + 0.5 * n)
    elif k in ("ecole", "public"):
        p["espoir"] = min(100, p["espoir"] + 0.6 * n)
    elif k == "argent":
        B.bourse(s, voie["apports"]["argent"], 1.5 * n)
    elif k == "armee" and FACTION.get(lieu):
        for paire in m["hostilite"]:
            if FACTION[lieu] in paire.split("|"):
                H.modifier(m, paire, 0.4 * n)


def dire_suite(voie):
    return SUITES.get(voie["suite"], "")


def ecran(s, lieu=None):
    """Les alliances du moment et ce qu'elles ont déjà trouvé."""
    lignes = []
    for p in s.get("programmes", ()):
        if lieu in (None, p["lieu"]):
            lignes.append(f"  {H.maj(raconter(s, p))}, {OU[p['lieu']]}.")
    if lignes:
        lignes = ["ILS CHERCHENT ENSEMBLE DES MOTEURS", *lignes[:8]]
    trouvees = [(t, v) for t, v in s.get("voies", {}).items() if not TECHNOS[t].generique and lieu in (None, v["lieu"])][-6:]
    if trouvees:
        lignes.append("PAR QUELLE VOIE C'EST VENU")
        lignes += [f"  {TECHNOS[t].nom} : {raconter(s, v)}" + (f" ; {dire_suite(v)}" if dire_suite(v) else "") + "." for t, v in reversed(trouvees)]
    return lignes
