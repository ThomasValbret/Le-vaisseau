"""La vue tactique, à toute heure : ce qui est assez près de nous pour que l'on compte en kilomètres.

Il n'y a qu'un espace. La carte du système montre des unités astronomiques, la vue tactique des kilomètres ; les vaisseaux sont les mêmes, à la même
place, et l'on n'en sait pas plus ici que là. Un combat n'ouvre pas une autre scène : il commence quand quelqu'un tire, et l'on peut être ce quelqu'un.
"""
from math import hypot

from societe import coques as Q
from societe import navires as N
from societe import orbites as R
from societe import trafic as TR

from . import allegeance as A
from . import approches as AP
from . import carte as CA
from . import escortes as EC
from . import identite as ID
from .vaisseau import Interdit

CHAMP = 5_000_000.0      # km : au-delà, on regarde la carte du système
A_VUE = 200_000.0        # km : où l'on peut ouvrir le feu tout de suite, et non pour dans plusieurs jours
PAS = 0.01               # jour : pour lire un élan sur deux places
AU_PLUS = 40             # contacts montrés, les plus proches d'abord
SUITE = 3                # vaisseaux qui prennent sa défense, au plus

AIDE = """\
ALENTOURS alentours                           ce qui passe à moins de cinq millions de kilomètres
          attaquer NAVIRE                     ouvrir le feu à vue, sur n'importe qui ; cela se saura"""


def heure(c):
    """Part du jour écoulée à bord, y compris les secondes du vol détaillé."""
    solaire = c.vie.get("solaire") or {}
    if c.mission and solaire.get("vol_solaire"):
        return solaire["jour0"] + solaire["secondes"] / 86400 - c.jour
    return (c.vie.get("quarts") or {}).get("minute", 0) / 1440


def _km(p, q):
    return [(a - b) * R.UA_KM for a, b in zip((p["x"], p["y"], p["z"]), (q["x"], q["y"], q["z"]))]


def contacts(c, dans=0.0, ici=None):
    """[{id, nom, x, y, z, vx, vy, distance, vitesse, avis}] en km et km/s, vus de nous, le plus proche d'abord."""
    ici, apres = ici or CA.carte(c, dans), CA.carte(c, dans + PAS)
    suite = {n["id"]: n for n in apres["navires"]}
    routes = {n["id"]: n for n in TR.en_route(c.societe, c.monde, R.mois_du_jour(c.societe, c.jour + dans))}
    r = []
    for n in ici["navires"]:
        x, y, z = _km(n, ici["bord"])
        if (loin := hypot(x, y, z)) > CHAMP:
            continue
        v = [(b - a) / (PAS * 86400) for a, b in zip((x, y, z), _km(suite[n["id"]], apres["bord"]))] if n["id"] in suite else [0.0, 0.0, 0.0]
        r.append({"id": n["id"], "nom": n["nom"], "genre": n["nom_genre"], "proprio": n["nom_proprio"], "trajet": n["trajet"], "vu": n["vu"], "x": round(x, 1), "y": round(y, 1), "z": round(z, 1), "vx": round(v[0], 3), "vy": round(v[1], 3),
                  "distance": round(loin), "vitesse": round(hypot(*v), 2), "avis": _avis(c, routes[n["id"]]), "a_vue": loin <= A_VUE})
    return sorted(r, key=lambda n: (n["distance"], n["id"]))[:AU_PLUS]


def _avis(c, n):
    """Ce que le bord croit de lui, dans les mots de la vue de combat."""
    if n.get("avec") == Q.AVEC_NOUS:
        return "ami"
    if not ID.connu(c, n):
        return "poursuivant" if (AP.poursuite(c) or {}).get("navire") == n["id"] else "inconnu"
    q = Q.coque(c.societe, n)
    return "hostile" if q and A.hostile(c, q) else "neutre"


def vue(c, dans=0.0):
    """Pour la page : les contacts, les corps que l'on voit, et ce que nous montrons."""
    x = CA.carte(c, dans)
    vus = contacts(c, dans, x)
    corps = [{"nom": a["nom"], "rayon": a["rayon"], "x": d[0], "y": d[1]} for a in x["astres"] if hypot(*(d := _km(a, x["bord"]))) <= CHAMP]
    return {"contacts": vus, "corps": corps, "champ": CHAMP, "a_vue": A_VUE, "a_quai": not c.mission, "approches": AP.vue(c)}


def inscrire(c, id_, dans):
    """Le voyage de ce contact, désormais au registre : quelque chose va lui arriver."""
    n = next(n for n in TR.en_route(c.societe, c.monde, R.mois_du_jour(c.societe, c.jour + dans)) if n["id"] == id_)
    TR.inscrire(c.societe, c.monde, n)
    return n


def cible(c, id_):
    """(voyage, contact) de celui que l'on désigne, s'il est assez près pour que l'on tire à vue."""
    if not c.mission:
        raise Interdit("On ne tire pas depuis un quai.")
    if c.etape():
        raise Interdit("On attend votre décision.")
    x = next((x for x in contacts(c, heure(c)) if id_.lower() in (x["id"].lower(), x["nom"].lower())), None)
    if not x:
        raise Interdit("Personne de ce nom autour de nous. Tapez : alentours.")
    if not x["a_vue"]:
        raise Interdit(f"Il est à {x['distance']:_} km : trop loin pour ouvrir le feu à vue. Pour un tir lointain, tapez : tirs viser {x['id']}.".replace("_", " "))
    n = inscrire(c, x["id"], heure(c))
    if not Q.coque(c.societe, n):
        raise Interdit("Nos armes ne trouvent rien à cet endroit.")
    return n, x


def camps(c, n):
    """(ceux qui le défendent, ceux qui se battent avec nous, ceux qui refusent) : des coques du registre. Chacun choisit selon ses liens, pas selon un rôle."""
    q, nos = Q.coque(c.societe, n), EC.compagnons(c)
    if n.get("avec") == Q.AVEC_NOUS:
        siens = [x for x in nos if x is not q and x["proprio"] == q["proprio"]]
        return siens[:SUITE], [], [x for x in nos if x is not q and x not in siens]
    lies = [k for v in TR.groupe(c.societe, n) if v["id"] != n["id"] and v["genre"] in N.DISCRETS and (k := Q.coque(c.societe, v)) and not k.get("fin")]
    defend, avec, refuse = lies[:SUITE], [], []
    for x in EC.escorte(c):          # un cargo que nous gardons ne se bat pour personne
        (avec if x["proprio"] != q["proprio"] and A.hostile(c, q) else refuse).append(x)
    return defend, avec, refuse


def ecran(c):
    x = contacts(c, heure(c))
    if not x:
        return f"Rien à moins de {CHAMP / 1e6:.0f} millions de kilomètres que nos capteurs ou un transpondeur nous montrent."
    dits = {"ami": "avec nous", "neutre": "neutre", "hostile": "hostile", "poursuivant": "vient sur nous", "inconnu": "inconnu"}
    return "\n".join(["AUTOUR DE NOUS", *(f"  {n['nom']:20} {n['genre']:20} {n['distance']:>10_} km  {n['vitesse']:6.1f} km/s  {dits[n['avis']]}".replace("_", " ") for n in x), "attaquer NAVIRE : ouvrir le feu, à moins de 200 000 km."])


def commande(c, cmd, args):
    return ecran(c) if cmd == "alentours" else None
