"""Comment vont les gens : neuf mesures par région et par habitat, et ce qui arrive quand elles se dégradent.

Chaque mesure va de 0 à 100 et suit lentement ses causes : les politiques de ceux qui décident, l'argent, les stocks,
les réseaux, les murs, l'époque. La colère s'en déduit. Les évènements ne sont pas tirés au sort dans une liste :
une émeute vient de la colère, une épidémie de la mauvaise santé, un exode de l'espoir perdu.
"""

from chantier import histoire as H

from . import ames as A
from . import doctrines as DO
from . import habitats as B
from . import ondes as O
from . import politiques as P
from .catalogue import FACTION, LIEUX, OU, a_ville, au, org
from .plans import NATURES
from .systeme import generer

CLES = tuple(x[0] for x in P.STATS.values())
REPOS = 60  # mois entre deux évènements de même sorte au même endroit
LENTEUR = 0.05
PUBLIC = 2  # milliers d'habitants : en dessous, ce qui arrive ne fait pas une nouvelle


def colere(p):
    return round(A.borne(38 - 0.7 * (p["bonheur"] - 50) - 0.35 * (p["espoir"] - 50) + 0.3 * (p["repression"] - 45) + 0.35 * (p["inegalites"] - 50), 0, 100), 1)


def _douce(m, cle, plafond):
    n = m.get("ere", {}).get(cle, 0)
    return plafond * n / (abs(n) + 60)


def _lois(s, bilans, l, o=None, rebelle=False):
    """Ce que les politiques font ici : celles du maître des lieux, de ceux qui gouvernent la région, et des employeurs."""
    tete = s["pouvoir"].get(FACTION.get(l))
    parts = [(bilans[o], 0.8)] if o else []
    if tete and tete != o and not rebelle:
        parts.append((bilans[tete], 0.35 if o else 0.8))
    patrons = [bilans[x] for x in au(s, l) if org(s, x).genre in P.ENTREPRISES]
    parts += [(b, 0.3 / len(patrons)) for b in patrons]
    regle = DO.bilan(s, tete or o or DO.maitre(s, l))
    return {k: sum(b[k] * n for b, n in parts) + regle[k] for k in P.STATS}


def _causes(s, m, l, y=None):
    """Vers quoi vont les neuf mesures, sans compter les politiques."""
    corps = generer(s["graine"])
    c = corps[y["corps"] if y else B.CENTRES[l]]
    o = B.maison(s, y["proprio"]) if y else s["pouvoir"].get(FACTION.get(l)) or max(au(s, l), key=lambda x: s["orgs"][x]["influence"])
    e, v = s["orgs"][o], y["valeurs"] if y else s["orgs"][o]["culture"]
    stock = s["stocks"].get(l, {})
    plein = sum(stock.values()) / len(stock) if stock else 60
    peur, ici = max(0, B.menace(m, l) - 50), s["effets"].get(l, {})
    crise = 8 * (s["marche"]["krach"] is not None and m["mois"] - s["marche"]["krach"] < 18)
    passe = 1 if l == "Terre" else O.lien(s, l, "Terre")["passe"]
    p = y["peuple"] if y else s["peuples"][l]
    x = {
        "sante": (8 + 0.62 * y["sante"] + 0.15 * y["etat"] if y else 48 + 4 * min(3, ici.get("hopital", 0))) + _douce(m, "sante", 12),
        "aisance": 22 + 0.32 * plein + 0.16 * (B.bourse(s, y["proprio"]) if y else e["caisse"]) + _douce(m, "prosperite", 12) - crise,
        "technique": 40 + 5 * min(3, ici.get("laboratoire", 0)) + _douce(m, "prosperite", 8) + 0.05 * v["corps"] - 2.5 * c.ua ** 0.5,
        "information": 82 - 25 * max(0, s["ondes"]["lieux"][l]["charge"] - 0.75) - 26 * (1 - passe) + 0.08 * v["verite"],
        "repression": 40 - 0.22 * v["liberte"] + 0.3 * peur + _douce(m, "surveillance", 9) + (0.25 * max(0, y["autonomie"] - 50) + 14 * (y["objectif"] == "garder") if y else 0),
        "inegalites": 48 - 0.2 * v["partage"] + _douce(m, "inegalites", 14),
    }
    ecoles = 5 * (("atelier_ecole" in y["equipements"]) + ("metiers" in y["equipements"])) if y else 6
    if y and "convention_ecole" in y:
        from . import apprentissage
        acte = H.fait(m, y["convention_ecole"])
        if acte["type"] == "apprentissage" and apprentissage.ouverte(s, y, acte):
            # L'enseignement pratique améliore la formation collective au rythme
            # démographique habituel, selon l'état des établis encore en service.
            ecoles += 5 * y["equipements"]["metiers"] / 100
    x["education"] = 36 + ecoles + 2 * min(3, ici.get("laboratoire", 0)) + 0.15 * (p["aisance"] - 50) + 0.1 * (p["information"] - 50) + 0.05 * v["verite"] + 0.04 * v["temps"] + s.get("recherche", {}).get("acquis", 0)
    x["technique"] += 0.2 * (p["education"] - 50)
    commun = 9 if y and y.get("communaute") else 0  # on a choisi ses voisins
    x["bonheur"] = 50 + 0.3 * (p["sante"] - 50) + 0.3 * (p["aisance"] - 50) + 0.15 * (p["information"] - 50) - 0.3 * (p["repression"] - 42) - 0.2 * (p["inegalites"] - 48) + commun + (0.15 * (NATURES[y["nature"]].confort - 55) if y else 0)
    x["espoir"] = 50 + 0.35 * (p["bonheur"] - 50) + 0.2 * (p["technique"] - 50) + 0.06 * v["essor"] - 0.35 * peur + commun - crise
    return x


def _mettre_a_jour(s, m, bilans, l, y=None, vite=LENTEUR):
    p = y["peuple"] if y else s["peuples"][l]
    lois = _lois(s, bilans, l, B.maison(s, y["proprio"]) if y else None, y is not None and y["origine"].get("statut") == "rebelle")
    vers = _causes(s, m, l, y)
    for k, (cle, *_) in P.STATS.items():
        p[cle] = round(A.borne(p[cle] + vite * (vers[cle] + 0.8 * lois[k] - p[cle]), 0, 100), 1)
    p["colere"] = colere(p)


def _neuf():
    return dict.fromkeys(CLES, 50.0) | {"colere": 40.0, "dits": {}}


def nouveau(s, m):
    s["peuples"] = {l: _neuf() for l in LIEUX}


def poser(s, m):
    """Après les politiques : chacun part de ce que des années de causes ont donné."""
    bilans = {o: P.bilan(s, o) for o in s["orgs"]}
    for y in s["habitats"].values():
        y["peuple"] = _neuf()
    for _ in range(6):
        for l in LIEUX:
            _mettre_a_jour(s, m, bilans, l, None, 0.5)
        for y in s["habitats"].values():
            _mettre_a_jour(s, m, bilans, y["region"], y, 0.5)


# --- Ce qui arrive -----------------------------------------------------------------------
def _pertes(s, l, y, part):
    """Une part des gens s'en va ou meurt. Rend leur nombre."""
    if y:
        n = y["population"] * part
        y["population"] = round(y["population"] - n, 3)
        s["population"][l] -= n / 1000 if l != "Terre" else 0
        return round(n * 1000)
    n = min(s["population"][l] * part, 0.4)
    s["population"][l] -= n
    return round(n * 1e6)


def _gens(n):
    return f"{n:,}".replace(",", " ")


def _arriver(s, m, r, l, id_=None):
    """Ce qui couve depuis des mois éclate parfois."""
    y = s["habitats"].get(id_)
    p = y["peuple"] if y else s["peuples"][l]
    if y and (y.get("secret") or y["population"] < PUBLIC):
        return
    ou = a_ville(y["nom"]) if y else OU[l]
    o = B.maison(s, y["proprio"]) if y else s["pouvoir"].get(FACTION.get(l)) or max(au(s, l), key=lambda x: s["orgs"][x]["influence"])
    f, k = FACTION.get(l), 0.5 if y else 1  # une ville est moins qu'un monde, mais il y en a beaucoup
    chances = {
        "soulevement": (p["colere"] - 68) / 700 * (p["repression"] > 62), "emeute": (p["colere"] - 62) / 650, "purge": (p["repression"] - 78) / 900,
        "epidemie": (46 - p["sante"]) / 900, "exode": (32 - p["espoir"]) / 700, "panique": (45 - p["information"]) / 900, "fuite_cerveaux": (38 - p["technique"]) / 1100,
        "renouveau": min(p["espoir"] - 68, p["bonheur"] - 66) / 900,
    }
    for type_, chance in chances.items():
        if chance <= 0 or r.random() > k * chance or m["mois"] - p["dits"].get(type_, -999) < REPOS:
            continue
        p["dits"][type_] = m["mois"]
        plus = {"qui": o} | ({"habitat": id_, "corps": y["corps"]} if y else {})
        if type_ in ("soulevement", "emeute"):
            pourquoi = max((("la répression", p["repression"] - 42), ("les inégalités", p["inegalites"] - 48), ("les prix", 50 - p["aisance"]), ("un avenir bouché", 50 - p["espoir"]), ("les malades que l'on ne soigne pas", 50 - p["sante"])), key=lambda x: x[1])[0]
            morts = r.randint(3, 90) if type_ == "soulevement" else r.randint(0, 9)
            texte = f"{ou}, on se soulève contre {pourquoi} ; {morts} morts" if type_ == "soulevement" else f"{ou}, une nuit d'émeute contre {pourquoi}"
            p["repression"] = min(100, p["repression"] + (10 if s["orgs"][o]["culture"]["liberte"] < 0 else -8))
            p["espoir"] = min(100, p["espoir"] + 5)
            if y:
                y["autonomie"], y["etat"] = min(100, y["autonomie"] + (18 if type_ == "soulevement" else 7)), max(0, y["etat"] - 5)
            plus["morts"] = morts
        elif type_ == "purge":
            texte = f"{ou}, {r.randint(2, 40) * 10} arrestations en une nuit ; les familles attendent devant les portes"
            p["espoir"], p["bonheur"] = p["espoir"] * 0.88, p["bonheur"] * 0.9
        elif type_ == "epidemie":
            n = _pertes(s, l, y, r.uniform(0.0005, 0.006) if y else 0.00002)
            texte = f"{ou}, une épidémie que l'on savait éviter ; {_gens(n)} morts"
            plus["morts"] = n
            p["sante"] = min(100, p["sante"] + 6)
        elif type_ == "exode":
            n = _pertes(s, l, y, r.uniform(0.03, 0.09) if y else 0.0001)
            texte = f"{ou}, on ne croit plus à demain ; {_gens(n)} personnes font leurs valises"
            s["population"]["Terre"] += n / 1e6 if l != "Terre" else 0
        elif type_ == "panique":
            texte = f"{ou}, faute de nouvelles sûres, une rumeur vide les magasins"
            for q in s["stocks"].get(l, {}):
                s["stocks"][l][q] = max(0, s["stocks"][l][q] - (3 if y else 8))
        elif type_ == "fuite_cerveaux":
            texte = f"{ou}, les ingénieurs partent là où l'on a des outils"
            s["orgs"][o]["influence"] = max(3, s["orgs"][o]["influence"] - 2)
            p["education"] *= 0.9
        else:
            texte = f"{ou}, on ouvre des écoles avant d'en avoir besoin ; les gens font des projets"
            s["orgs"][o]["opinion"] = min(100, s["orgs"][o]["opinion"] + 6)
            if y:
                y["loge"] = round(y["loge"] * 1.05, 1)
        n = B.fait(s, m, type_, l, texte, **plus)
        if f and type_ != "renouveau":
            H.modifier(m, f"{f}.soutien", {"soulevement": -7, "emeute": -4, "epidemie": -4}.get(type_, -2) if not y else -2, n["id"])
        return


def avancer(s, m, r):
    bilans = {o: P.bilan(s, o) if "politiques" in s["orgs"][o] else dict.fromkeys(P.STATS, 0) for o in s["orgs"]}
    for l in LIEUX:
        _mettre_a_jour(s, m, bilans, l)
        f, c = FACTION.get(l), s["peuples"][l]["colere"]
        if f and r.random() < abs(c - 42) / 250:  # la rue finit par compter pour ceux qui gouvernent
            H.modifier(m, f"{f}.soutien", -1 if c > 42 else 1)
        _arriver(s, m, r, l)
    for id_, y in list(s["habitats"].items()):
        if "peuple" not in y:
            y["peuple"] = _neuf()
        _mettre_a_jour(s, m, bilans, y["region"], y)
        y["autonomie"] = round(A.borne(y["autonomie"] + 0.004 * (y["peuple"]["colere"] - 40), 0, 100), 2)
        _arriver(s, m, r, y["region"], id_)
