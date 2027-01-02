"""Raccord du service des repas au stock, aux quarts et aux journées sans affichage.

Le moteur des repas décide qui mange. Ici, on retire les paquets, on range la
récolte, et l'on évite de compter deux fois la ration du soir.
"""

from . import besoins as B
from . import objets_bord as OB
from . import repas as RP
from .vaisseau import Interdit

JOUR = RP.JOUR


def minute(c):
    """Minute absolue du bord. Le jour 1 commence à 0, comme les essais du moteur."""
    q = c.vie.get("quarts") or {}
    return (c.jour - 1) * JOUR + q.get("minute", 0)


def actif(c):
    """Vrai dès que le service a déjà avancé, y compris après une sauvegarde."""
    return "jusque" in c.vie.get("repas", {})


def _prendre(c):
    from . import allegeance as A, communications as CO, contenu as C, detours as DT

    lieu = DT.port_amarrage(c)
    reserves = {}
    if lieu in C.LIEUX and not A.refuse(c, lieu):
        reserves = c.societe.get("stocks", {}).get(lieu, {})
        vendeurs = c.societe.get("vendeurs", {}).get("vivres", {})
        organisations = c.societe.get("orgs", {})
        for site, production in vendeurs.items():
            vendeur, _, region = site.rpartition("@")
            if production > 0 and region == lieu and vendeur in organisations:
                # Service d'escale existant : les repas viennent de la station.
                return lambda n: n

    def prendre(n):
        if not n:
            return 0
        points = OB.fiche("rations").masse / (1000 * CO.TONNES_PAR_POINT_STOCK)
        de_la_reserve = min(n, int(max(0, reserves.get("vivres", 0)) / points))
        if de_la_reserve:
            reserves["vivres"] = max(0., reserves["vivres"] - de_la_reserve * points)
            n -= de_la_reserve
        if not n:
            return de_la_reserve
        if c.vie.get("quarts"):
            # Suivre les lots effectivement prélevés, sans dupliquer l’inventaire.
            lots = c.vie.setdefault("repas",{}).setdefault("lots_sanitaires",[])
            eu=0
            for pile in sorted((p for p in OB.etat(c)["piles"] if p["objet"]=="rations"),key=lambda p:(p["etat"],p["id"])):
                if eu>=n:
                    break
                case=list(pile["case"])
                k=OB.retirer(c,pile,n-eu)
                if k:
                    lots.append({"case":case,"nombre":k})
                    eu+=k
            return de_la_reserve + eu
        # L'ancien terminal paie ou se fait attribuer les vivres dans le plan
        # de départ. Le vol sans ce plan n'a pas cette provision abstraite.
        return de_la_reserve + (n if (c.mission or {}).get("plan") else 0)
    return prendre


def _deposer(c):
    def deposer(n):
        if n <= 0 or not c.vie.get("quarts"):
            return max(0, n) if not c.vie.get("quarts") else 0
        from .quarts import Plan
        plan, pose = Plan(c), 0
        cases = OB.places(c, plan, "rations") or list(plan.libres)
        while pose < n and cases:
            case = cases[0]
            libre = OB.libre(c, case, "rations") if (c.vaisseau.cases.get(tuple(case)) or {}).get("equipement") else n - pose
            k = min(n - pose, max(0, libre))
            if k <= 0:
                cases.pop(0)
                continue
            OB.poser(c, "rations", k, case)
            pose += k
        return pose
    return deposer


def _supplements(c):
    def prendre(nom, nutriment, n):
        if not c.vie.get("quarts"):
            return 0
        eu=OB.consommer(c,"supplements_nutritionnels",n)
        return eu+OB.consommer(c,"medicaments",n-eu)
    return prendre


def avancer(c, debut, minutes):
    """Même service que repas.avancer, branché sur le stock réel."""
    return RP.avancer(c, debut, minutes, _prendre(c), deposer_production=_deposer(c), prendre_supplements=_supplements(c))


def pas(c, debut, minutes):
    """Avance le service pendant un pas des quarts."""
    return avancer(c, debut, minutes)


def journee(c):
    """Un jour entier. Les quarts ont servi ce qu'ils ont joué ; un jour passé à quai d'un coup, c'est le port qui le sert."""
    if c.vie.get("quarts"):
        fin = minute(c)
        debut = max(c.vie.get("repas", {}).get("jusque", 0), fin - JOUR)
        if fin <= debut:
            return []
        return RP.avancer(c, debut, fin - debut, _prendre(c), deposer_production=lambda n: 0,
                          prendre_supplements=_supplements(c))
    jusque = c.vie.get("repas", {}).get("jusque", 0)
    return RP.journee(c, jusque // JOUR, _prendre(c), deposer_production=_deposer(c),
                     prendre_supplements=_supplements(c))


def accorder_faim(c, nom):
    """Une seule faim : l'envie de manger suit le calcul par créneau."""
    if nom not in (c.vie.get("quarts") or {}).get("gens", {}) and nom != c.capitaine["nom"] and nom not in c.equipage:
        return
    if "repas" not in c.vie:
        return
    B._envies(c, nom)["manger"] = RP.faim(c, nom, minute(c))


def couvert(c):
    """Vrai si le service a déjà compté le jour qui vient de s'achever."""
    return actif(c) and c.vie["repas"].get("jusque", 0) >= (c.jour - 1) * JOUR


def commande(c, args):
    return RP.commande(c, args, minute(c))


def vue(c):
    """Ce que la page peut montrer sans révéler le caractère de personne."""
    if not actif(c) and "repas" not in c.vie:
        return None
    b = RP.resume(c, minute(c))
    gens = b.pop("personnes")
    return {**b, "faims": {n: p["faim"] for n, p in gens.items()}}
