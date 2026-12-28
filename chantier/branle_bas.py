"""Aux postes de combat : un ordre de la vie du bord, que l'on donne quand on veut, ennemi ou pas.

Rien ne change de règles quand il tombe. Chacun lâche ce qu'il faisait, s'habille s'il dormait, et marche jusqu'à son poste dans le vrai vaisseau.
Tant qu'il tient, personne ne travaille, ne mange à table ni ne dort : le retard, la faim et la fatigue s'accumulent comme pour n'importe quel ordre.

Un bord qui s'exerce s'habille et court plus vite. Un bord que l'on appelle pour rien, trop souvent, finit par traîner.
Un combat commence là où sont les gens : voir retards(), que lit vaisseau/espace.py.
"""
from math import ceil

from . import infirmerie as INF
from . import vie as V
from .vaisseau import Interdit

# pupitre du combat : (son nom, officier, métiers qui s'en approchent, tuiles où on le tient)
PUPITRES = {
    "manoeuvre": ("manœuvre", "navigation", ("navigation",), ("pilotage",)),
    "tir": ("tir", "armement", ("armement", "combat"), ("poste_tir", "pilotage")),
    "defense": ("défense rapprochée", "securite", ("securite", "combat"), ("poste_tir", "pilotage")),
    "electronique": ("guerre électronique", "transmissions", ("transmissions", "piratage"), ("transmissions", "pilotage")),
    "machines": ("machines", "machines", ("machines",), ("reacteur", "reacteur_fission", "centrale", "pilotage")),
    "drones": ("drones", "hacker", ("piratage", "navigation"), ("poste_drones", "hangar", "pilotage")),
}
# Tous les autres : métier -> (nom du poste, tuiles).
EQUIPES = {"medecine": ("infirmerie", ("medical", "cuisine")), "combat": ("sas", ("sas", "vestiaire")), "securite": ("sas", ("sas", "vestiaire"))}
AVARIES = ("avaries", ("atelier", "vestiaire", "soute"))
CHEF = ("passerelle", ("commandement", "pilotage"))

SOMMEIL = (5.0, 2.0)     # minutes pour se lever et s'habiller : d'un bord qui n'a jamais répété, d'un bord rompu à l'exercice
VEILLE = (1.0, 0.25)     # et pour lâcher ce que l'on faisait
COURSE = 0.6             # ce qu'un bord exercé gagne en allure
PRATIQUE = 20            # sur 100 : ce qu'un équipage formé à terre sait déjà faire
GAIN, OUBLI = 8, 0.3     # par appel, une fois par jour ; perdu chaque jour
TENUE = 60               # minutes que l'on tient à son poste sans y laisser de forces
FATIGUE = 0.8            # par heure au-delà
LASSITUDE = 240          # minutes après lesquelles on en veut au commandant, encore plus à chaque heure
MEMOIRE = 10             # jours pendant lesquels une alerte pour rien se retient
TOLERE = 1               # alertes pour rien que l'on pardonne sur cette durée
AVANCE = 300             # secondes : l'officier de quart appelle dès qu'il voit quelqu'un venir


def etat(c):
    """{debut, prets, ordre} tant que l'ordre tient, sinon None."""
    return c.vie["quarts"].get("postes") if "quarts" in c.vie else None


def _maintenant(c):
    return c.jour * 1440 + c.vie["quarts"]["minute"]


def pratique(c):
    """De 0 à 100."""
    p = (c.vie.get("quarts") or {}).get("pratique")
    return PRATIQUE if p is None else max(0.0, p[0] - OUBLI * max(0, c.jour - p[1]))


def progresser(c, gain=GAIN):
    """Une fois par jour : le même jour, on ne fait que se fatiguer."""
    q = c.vie["quarts"]
    if q.get("exerce") == c.jour:
        return False
    q["exerce"], q["pratique"] = c.jour, [min(100.0, pratique(c) + gain), c.jour]
    return True


def _entre(bornes, c):
    return bornes[0] + (bornes[1] - bornes[0]) * pratique(c) / 100


def allure(c):
    """Combien de fois plus vite on va à son poste qu'à son travail."""
    return 1 + COURSE * pratique(c) / 100


def danger(c):
    """Quelqu'un, dehors, donne-t-il une raison d'être aux postes ? Seulement ce que le bord en sait."""
    p = c.vie.get("poursuite")
    return bool(p and p["vu"]) or any(t["reperee"] for t in c.vie.get("recus", ())) or bool(c.vie.get("rencontre"))


def _pour_rien(c):
    return [j for j in c.vie["quarts"].get("fausses", ()) if c.jour - j < MEMOIRE]


def reaction(c, dort):
    """Minutes entre l'appel et le premier pas. À force de crier au loup, chacun prend son temps."""
    return _entre(SOMMEIL if dort else VEILLE, c) + max(0, len(_pour_rien(c)) - TOLERE)


# --- Qui va où ------------------------------------------------------------------------------------------
def attributions(c):
    """{nom: (pupitre ou None, nom du poste, tuiles)}. Les officiers d'abord, puis les métiers les plus proches, puis les équipes."""
    valides = [n for n in c.equipage if not INF.malade(c, n)]
    r = {}
    for k, (nom, poste, _, tuiles) in PUPITRES.items():
        if (n := c.postes.get(poste)) in valides and n not in r:
            r[n] = k, nom, tuiles
    pris = {k for k, _, _ in r.values()}
    for k, (nom, _, metiers, tuiles) in PUPITRES.items():
        libres = [n for n in valides if n not in r]
        if k not in pris and libres:
            n = max(libres, key=lambda n: (c.equipage[n]["specialite"] in metiers, c.equipage[n]["competence"], n))
            r[n] = k, nom, tuiles
    for n in valides:
        if n not in r:
            r[n] = None, *EQUIPES.get(c.equipage[n]["specialite"], AVARIES)
    if not INF.malade(c, c.capitaine["nom"]):
        r[c.capitaine["nom"]] = None, *CHEF
    return r


def ordre(c, plan, nom, qui=None):
    """L'ordre qui envoie cette personne à son poste. La case ne change plus ensuite, même après minuit."""
    k, poste, tuiles = (qui or attributions(c))[nom]
    cases = plan.postes(tuiles)
    if not cases:
        raise Interdit("Il n'y a nulle part où tenir ce poste.")
    rang = [n for n, x in (qui or attributions(c)).items() if x[1] == poste].index(nom)
    return {"quoi": "poste", "reste": None, "case": list(cases[rang % len(cases)]), "pupitre": k, "poste": poste, "arrive": False}


# --- L'ordre --------------------------------------------------------------------------------------------
def sonner(c, exercice=False):
    """Tout le monde à son poste. Renvoie le nombre de ceux que l'appel atteint. exercice : une vraie séance, que personne ne prend pour une fausse alerte."""
    from . import quarts as Q
    q = Q.activer(c)
    if q.get("postes"):
        raise Interdit("L'équipage est déjà aux postes de combat.")
    plan, qui, dormeurs = Q.Plan(c), attributions(c), []
    for nom, g in q["gens"].items():
        if nom not in qui:
            continue
        dort = nom in c.equipage and Q.moment(c, nom) == "dormir" and not g["ordre"]
        dormeurs += [nom] * dort
        delai = reaction(c, dort) + Q.canal(c, nom, plan)[1]
        g["messages"] = [*g["messages"], {"dans": ceil(delai), "ordre": ordre(c, plan, nom, qui), "ensuite": False}]
    q["postes"] = {"debut": _maintenant(c), "prets": None, "danger": danger(c), "dormeurs": len(dormeurs)}
    if exercice:
        V._confiance(c, dormeurs, -1)
    elif not danger(c):
        q["fausses"] = [*_pour_rien(c), c.jour]
        V._confiance(c, dormeurs, -3)
        if (n := len(q["fausses"]) - TOLERE) > 0:
            V._confiance(c, c.equipage, -2 * n)
    c.noter("Aux postes de combat." + ("" if danger(c) else " Personne n'est en vue : c'est pour s'exercer."))
    return len(qui)


def rompre(c):
    """Chacun reprend ce qu'il faisait."""
    from . import quarts as Q
    q = Q.activer(c)
    x = q.pop("postes", None)
    renvoyes = [n for n, g in q["gens"].items() if (g["ordre"] or {}).get("quoi") == "poste" or any(m["ordre"]["quoi"] == "poste" for m in g["messages"])]
    if not x and not renvoyes:
        raise Interdit("Personne n'est aux postes de combat.")
    for n in renvoyes:
        liberer(q["gens"][n])
    c.noter("Fin des postes de combat. Chacun retourne à ses occupations.")
    return len(renvoyes)


def liberer(g):
    avant = [o for o in g.pop("avant", ()) if o["quoi"] != "poste"] + [o for o in g["file"] if o["quoi"] != "poste"]
    g["messages"] = [m for m in g["messages"] if m["ordre"]["quoi"] != "poste"]
    if (g["ordre"] or {}).get("quoi") in (None, "poste"):
        g["ordre"], avant = (avant[0], avant[1:]) if avant else (None, [])
    g.update(file=avant, chemin=[])


def attendus(c):
    """Ceux qui ne sont pas encore à leur poste."""
    gens = c.vie["quarts"]["gens"].items()
    return [n for n, g in gens if any(m["ordre"]["quoi"] == "poste" for m in g["messages"]) or (g["ordre"] or {}).get("quoi") == "poste" and not g["ordre"]["arrive"]]


def passer(c, dt):
    """Le temps que l'on tient. Renvoie [(texte, arrête le jeu)]."""
    x = etat(c)
    if not x:
        return []
    r, tenu = [], _maintenant(c) - x["debut"]
    if x["prets"] is None:
        if attendus(c):
            return []
        x["prets"] = tenu
        appris = progresser(c)
        r.append((f"Tout le monde est à son poste en {max(1, tenu)} minute{'s' if tenu > 1 else ''}" + (f", dont {x['dormeurs']} qui dormaient" if x["dormeurs"] else "") + "." + (" La prochaine fois, ils iront plus vite." if appris and pratique(c) < 100 else ""), True))
    if tenu + dt > TENUE:
        c.vie["fatigue"] = min(100, c.vie["fatigue"] + FATIGUE * min(dt, tenu + dt - TENUE) / 60)
    heures = lambda m: max(0, m - LASSITUDE) // 60
    if n := heures(tenu + dt) - heures(tenu):
        V._confiance(c, c.equipage, -1 * n if danger(c) else -3 * n)
        if tenu < LASSITUDE + 60 <= tenu + dt:
            r.append((f"Cinq heures aux postes de combat. Personne n'a mangé à table ni dormi, et {'chacun serre les dents' if danger(c) else 'l’on commence à se demander pourquoi'}.", not danger(c)))
    return r


# --- Ce qu'en lit un combat --------------------------------------------------------------------------------
def retards(c, surprise=False):
    """{pupitre: (nom, secondes)} : qui le tient, et dans combien de temps il y est, d'où qu'il parte. Vide si le bord ne suit pas ses gens."""
    from . import quarts as Q
    if not Q.actif(c):
        return {}
    q, plan, r = Q.activer(c), Q.Plan(c), {}
    for nom, (k, _, _) in (qui := attributions(c)).items():
        if not k:
            continue
        g, o = q["gens"][nom], None
        if (g["ordre"] or {}).get("quoi") == "poste":
            o, attente = g["ordre"], 0
        elif m := next((m for m in g["messages"] if m["ordre"]["quoi"] == "poste"), None):
            o, attente = m["ordre"], m["dans"]
        if o and o["pupitre"] == k:
            avance = 0
        else:
            o, avance = ordre(c, plan, nom, qui), 0 if surprise else AVANCE
            attente = reaction(c, nom in c.equipage and Q.moment(c, nom) == "dormir" and not g["ordre"])
        route = [] if o["arrive"] else plan.chemin(tuple(g["case"]), [tuple(o["case"])], nom) or []
        r[k] = nom, max(0, round(60 * (attente + len(route) / (Q.PAS * allure(c))) - avance))
    return r


# --- Commandes ---------------------------------------------------------------------------------------------
AIDE = """\
POSTES    branlebas                           où en est l'équipage, et ce que valent ses exercices
DE COMBAT branlebas sonner                    tout le monde à son poste de combat, à toute heure, ennemi ou pas
          branlebas rompre                    chacun reprend ce qu'il faisait"""


def vue(c):
    """Pour la page."""
    x = etat(c)
    return {"tenus": bool(x), "depuis": x and _maintenant(c) - x["debut"], "attendus": len(attendus(c)) if x else 0, "prets": x and x["prets"], "pratique": round(pratique(c)), "pour_rien": len(_pour_rien(c)),
            "reveil": round(reaction(c, True), 1)}


def ecran(c):
    v = vue(c)
    return "\n".join([f"L'équipage est aux postes de combat depuis {v['depuis']} minutes" + (f" ; {v['attendus']} n'y sont pas encore." if v["attendus"] else ".") if v["tenus"] else "L'équipage vit selon l'horaire.",
                      f"Exercice : {v['pratique']} %. Un dormeur met {str(v['reveil']).replace('.', ',')} minutes à se mettre en route."] + ([f"Alertes sans personne en vue depuis {MEMOIRE} jours : {v['pour_rien']}. Au-delà d'une, on traîne et on murmure."] if v["pour_rien"] else []))


def commande(c, cmd, args):
    if cmd != "branlebas":
        return None
    if args[:1] == ["sonner"]:
        return f"Aux postes de combat : {sonner(c)} personnes se mettent en route."
    if args[:1] == ["rompre"]:
        return f"{rompre(c)} personnes reprennent leurs occupations."
    return AIDE if args else ecran(c)
