"""Ce que fait l'IA d'un engin quand plus personne ne la commande.

Tant que la liaison tient, le contrôle direct prime et l'IA ne fait qu'assister. Coupée, elle suit une conduite réglée
avant le combat. La conduite de série vient du camp : l'ONU protège et retient ses coups, les autres suivent ce que
leur doctrine dit des armes autonomes et des droits de la personne. Le capitaine peut en décider autrement à quai.

Un engin dont le noyau d'IA est détruit n'a pas de conduite : sans liaison, il dérive ; avec elle, il obéit mal.
"""

from societe import doctrines as DO
from objets.catalogue import OBJETS, sues

from . import allegeance as AL
from .spatial3d import C, norme, sub

CONDUITES = {
    "proteger": {"nom": "protéger", "texte": "couvrir le vaisseau d'où ils viennent tant qu'il y reste des signes de vie, sinon tenir l'ennemi à distance"},
    "rentrer": {"nom": "rentrer", "texte": "cesser le feu et revenir au hangar"},
    "poursuivre": {"nom": "poursuivre", "texte": "finir le dernier ordre reçu"},
    "achever": {"nom": "achever", "texte": "attaquer jusqu'à la destruction"},
}
SELON = ("rentrer", "proteger", "poursuivre", "achever")   # par cran de la doctrine « armes autonomes », de 0 à 3
DELAI, DELAIS = 60, (10, 900)                               # s après l'impact prévu avant qu'un missile perdu se détruise


def portee_radio(c):
    """Portée SI d'une transmission radio du bord effectivement alimentée."""
    machines = getattr(getattr(c, 'bord3d', None), 'machines', {})
    if any(m.capable and m.objet.type == 'transmissions' for m in machines.values()):
        return OBJETS['poste_radio'].ameliorees(sues(c.bord))['portee'] * 1000
    return 0


def etat_onde_radio(message, position, instant):
    """Front lumineux examiné sur l'échantillon du récepteur à la date du monde."""
    if instant <= message['instant']:
        return 'en vol'
    rayon = C * (instant - message['instant'])
    if position is not None and norme(sub(position, message['p'])) <= min(rayon, message['portee']):
        return 'reçue'
    return 'expirée' if rayon >= message['portee'] else 'en vol'


def du_camp(s, camp):
    """{mode, epargner} que les engins de ce camp portent en sortant d'usine."""
    if camp == "ONU":
        return {"mode": "proteger", "epargner": True}
    qui = s["pouvoir"].get(camp)
    n, personne = (DO.niveau(s, qui, axe) if qui else None for axe in ("autonomes", "personne"))
    return {"mode": SELON[1 if n is None else n], "epargner": (1 if personne is None else personne) >= 2}


def reglee(c):
    """La conduite des engins du bord : celle du camp, puis ce que le capitaine a décidé."""
    voulu = c.vie.get("conduite") or {}
    return {**du_camp(c.societe, AL.servi(c)), "delai": DELAI, **voulu}


def regler(c, **choix):
    """Change la conduite, ou la rend au camp si rien n'est donné. Lève ValueError avec une phrase à montrer."""
    if not choix:
        c.vie.pop("conduite", None)
        return
    if choix.get("mode", "proteger") not in CONDUITES:
        raise ValueError("Conduites : " + ", ".join(CONDUITES) + ".")
    if not isinstance(choix.get("epargner", True), bool):
        raise ValueError("Épargner : oui ou non.")
    n = choix.get("delai", DELAI)
    if isinstance(n, bool) or not isinstance(n, int) or not DELAIS[0] <= n <= DELAIS[1]:
        raise ValueError(f"Le délai va de {DELAIS[0]} à {DELAIS[1]} secondes.")
    c.vie["conduite"] = {**(c.vie.get("conduite") or {}), **choix}


def dire(r):
    return f"{CONDUITES[r['mode']]['nom']}, " + ("en évitant les parties vitales" if r["epargner"] else "sans retenue") + f" ; missiles perdus détruits {r['delai']} s après l'impact prévu"


def vue(c):
    return {**reglee(c), "camp": du_camp(c.societe, AL.servi(c)), "change": bool(c.vie.get("conduite")), "bornes": DELAIS,
            "choix": [{"cle": k, **x} for k, x in CONDUITES.items()], "texte": dire(reglee(c))}


def commande(c, args):
    """liaison ; liaison proteger ; liaison epargner non ; liaison delai 120 ; liaison camp."""
    if args and args[0] == 'rappeler':
        from . import drones_monde as DM
        if len(args) != 2:
            raise ValueError('Tapez : liaison rappeler IDENTIFIANT.')
        return DM.ordonner_retour(c, args[1])
    if args and args[0] == "camp":
        regler(c)
    elif len(args) > 1 and args[0] == "delai" and args[1].isdigit():
        regler(c, delai=int(args[1]))
    elif len(args) > 1 and args[0] == "epargner" and args[1] in ("oui", "non"):
        regler(c, epargner=args[1] == "oui")
    elif args:
        regler(c, mode=args[0])
    return (f"Sans liaison, vos drones ont pour conduite : {dire(reglee(c))}." + ("" if c.vie.get("conduite") else " C'est celle de votre camp.")
            + "\nTapez : liaison " + "|".join(CONDUITES) + ", liaison epargner oui|non, liaison delai 120, liaison camp ou liaison rappeler IDENTIFIANT.")
