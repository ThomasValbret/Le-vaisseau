"""Les interdits, vus du bord : ce que quelqu'un y fait dans votre dos.

La règle est celle du monde (societe/entorses.py) : ce à quoi l'on tient, ce que l'on y gagne, le risque, et la loyauté. Ici, les
valeurs d'une personne viennent de ses idées et de son caractère, et sa loyauté de la confiance qu'elle vous porte.

Une fois par mois, quelqu'un peut profiter du vaisseau pour enfreindre une loi : un paquet dans la soute, un message, un passager.
Vous n'en savez rien. Un officier peut le découvrir, et vous décidez (occasion « secret_du_bord ») ; un port peut le découvrir
avant vous, et c'est au vaisseau qu'on le reproche. Ce que fait le commandant lui-même reste dans fautes.py.
"""

from random import Random

from societe import entorses as EN

from . import contenu as C
from . import histoire as H
from . import personnes as PE

SECRETS = 3             # à bord en même temps
OUBLI = 18              # mois au bout desquels il n'en reste aucune trace
FACHE = 3               # relations perdues dans le port qui découvre la chose avant vous
DES_IDEES = {
    "onusien": {"partage": 30, "liberte": -10, "vie": 15}, "souverainiste": {"liberte": -20, "partage": -10}, "autonomiste": {"liberte": 50}, "marchand": {"partage": -40, "liberte": 25},
    "pacifiste": {"vie": 60, "partage": 20}, "militariste": {"vie": -40, "liberte": -25}, "libertaire": {"liberte": 65, "verite": 10}, "indifferent": {},
}
DES_TRAITS = {
    "loyal": {"verite": 15}, "felon": {"verite": -45, "vie": -15}, "discipline": {"liberte": -20, "verite": 10}, "indiscipline": {"liberte": 25}, "deprave": {"vie": -15, "temps": -25, "verite": -15}, "sobre": {"temps": 15},
    "genereux": {"partage": 40, "vie": 10}, "avare": {"partage": -45}, "ambitieux": {"essor": 25, "partage": -15}, "modeste": {"partage": 10}, "protecteur": {"vie": 35}, "rancunier": {"vie": -20},
}
# (ce que la personne fait, ce qui en retient, tentation, risque)
ACTES = {
    "embargo": ("passer des colis vers un port sous embargo", {"partage": -0.5, "liberte": -0.6}, 52, 45),
    "presse": ("faire sortir des textes que la censure n'a pas lus", {"verite": -1, "liberte": -0.6}, 46, 35),
    "passager": ("cacher à bord quelqu'un qui n'a pas le droit de voyager", {"vie": -0.7, "liberte": -1}, 46, 50),
    "technique": ("revendre des pièces d'une technique interdite dans ce port", {"partage": 0.8, "temps": 0.4}, 50, 45),
    "remedes": ("vendre des remèdes de l'infirmerie hors de tout registre", {"vie": 1, "verite": 0.6}, 46, 45),
    "armes": ("convoyer pour un inconnu une caisse d'armes interdites", {"vie": 1.2}, 44, 60),
}


# --- Une personne devant un interdit ------------------------------------------------------------
def valeurs(c, nom):
    """{valeur: de -100 à 100}, les mêmes que celles des organisations."""
    f, r = PE.de(c, nom), {}
    for source in (DES_IDEES.get(f.get("idee"), {}), *(DES_TRAITS.get(t, {}) for t in f.get("traits", ()))):
        for v, n in source.items():
            r[v] = max(-100, min(100, r.get(v, 0) + n))
    return r


def loyaute(c, nom):
    """De 0 à 100 : la confiance, le caractère, et la discipline."""
    f = PE.de(c, nom)
    return max(0, min(100, (f.get("confiance", 500) + PE.somme(f, "loyaute") - PE.somme(f, "ecart")) / 10))


def chance(c, nom, ethique, tentation=50, risque=50):
    return EN.penchant(valeurs(c, nom), ethique, tentation, risque, loyaute(c, nom))


def ose(c, nom, ethique, tentation=50, risque=50, cle=""):
    """Vrai si cette personne passe à l'acte aujourd'hui. Même graine, même jour, même clé : même réponse. N'écrit rien."""
    return Random(f"{c.graine}|ose|{c.jour}|{nom}|{cle}").random() < chance(c, nom, ethique, tentation, risque)


# --- Ce qui se fait dans le dos du commandant ------------------------------------------------------
def secrets(c):
    """[{nom, acte, mois, lieu}] : la vérité, que l'écran ne montre pas."""
    return c.vie.get("entorses", [])


def _possibles(c):
    """Ce qui est défendu en ce moment, et peut donc se faire à bord."""
    s, m = c.societe, c.monde
    return [k for k, vrai in (("embargo", m["embargos"]), ("presse", any("censure" in s["orgs"][o].get("politiques", ()) for o in s["pouvoir"].values())),
                             ("technique", s["interdits"].get(c.lieu)), ("passager", True), ("remedes", True), ("armes", True)) if vrai]


def mois(c):
    """Quelqu'un ose, un officier trouve, un port trouve avant lui. Rend des phrases pour le journal."""
    r, lignes = Random(f"{c.graine}|entorses|{c.monde['mois']}"), []
    siens = [x for x in secrets(c) if x["nom"] in c.equipage and c.monde["mois"] - x["mois"] < OUBLI]
    if c.equipage and len(siens) < SECRETS:
        nom, acte = r.choice(sorted(c.equipage)), r.choice(_possibles(c))
        _, ethique, tentation, risque = ACTES[acte]
        if nom not in [x["nom"] for x in siens] and ose(c, nom, ethique, tentation, risque, acte):
            siens = [*siens, {"nom": nom, "acte": acte, "mois": c.monde["mois"], "lieu": c.lieu}]
    for x in list(siens):
        if x.get("trouve") or x["mois"] == c.monde["mois"]:
            continue
        if r.random() < 0.05 + 0.25 * c.talent("securite") and c.postes.get("securite") != x["nom"]:
            x["trouve"] = True
        elif not c.mission and r.random() < 0.05:
            siens.remove(x)
            f = C.LIEUX[c.lieu]["faction"]
            c.relations[f] -= FACHE
            c.equipage[x["nom"]]["confiance"] = max(0, c.equipage[x["nom"]]["confiance"] - 40)
            lignes.append(f"Le port l'a su avant vous : {x['nom']} se servait du vaisseau pour {ACTES[x['acte']][0]}. {-FACHE} auprès de {H.LE[f]}.")
    if siens or "entorses" in c.vie:
        c.vie["entorses"] = siens
    x = trouve(c)
    if x:
        from . import occasions as OC
        if OC.proposer(c, "secret_du_bord"):
            lignes.append(f"On vous signale ce que {x['nom']} fait dans votre dos. Tapez occasions.")
        clore(c, x["nom"])      # c'est maintenant à vous de décider
    return lignes


def trouve(c):
    """Le secret qu'un officier vient de découvrir, ou None."""
    return next((x for x in secrets(c) if x.get("trouve") and x["nom"] in c.equipage), None)


def clore(c, nom):
    """Ce n'est plus un secret."""
    c.vie["entorses"] = [x for x in secrets(c) if x["nom"] != nom]
