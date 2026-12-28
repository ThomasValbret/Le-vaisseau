"""Combat spatial en temps réel avec pause active : une seconde par pas, des distances en kilomètres.

Rien ici ne freine tout seul. Deux vaisseaux se croisent sur leur élan ; pousser déplace le point de
croisement, jamais le rendez-vous lui-même. Un missile brûle, puis court sur sa lancée, et garde ou non
de quoi corriger sa course. On vit de l'arrivée groupée des salves, des couches de défense, de la chaleur.

Chaque système a son pupitre, chaque pupitre son officier. L'officier propose, le capitaine valide, refuse
ou force ; il peut aussi confier un pupitre à l'officier, ou à l'IA si elle en est capable.

Bataille hérite de Combat : mêmes modules, même équipage, mêmes issues, donc mêmes conséquences.
"""

from math import atan2, ceil, cos, degrees, exp, hypot, radians, sin, sqrt

from chantier import liaisons as CO
from chantier import munitions as MU
from chantier.contenu import TUILES
from chantier.propulsions import G
from objets import armes as A
from objets import detection as D
from objets.catalogue import OBJETS

from . import pesee as P
from . import scenario as S
from . import missiles as MI
from .adversaires import Adversaires
from .arsenal import DEGATS, JET, CONTACT, FUSEE, MISSILE, MISSILES, SERIE, TOURNER, arme, charger, choisir_tourelles, conduite, eclatement, elan_missile, elan_obus, monture, permis
from .batiments import NEUTRE, NOUS, tenir_place
from .combat import BROUILLE, CYBERS, IAS, MISSIONS, PIRATAGES, Combat
from .escadrille import GROUPES, Escadrille
from .identification import Identification
from .melee import Melee
from .mobile import Mobile
from .moteur import ECHELLE, OrdreInvalide, clamp, pct
from .liaisons import ORDRES as ORDRES_ONDES, Liaisons
from .regards import GENRES_LEURRES, Regards, equipement
from .sauvegarde import TUILE_DU_MODULE, est_du_module, tir_muet
from .veille import BROUILLAGES, SUIVIS, Veille, force_jet, viser

LUMIERE = 299_792        # km/s
PAS = 120                # secondes d'un pas du combat par tableaux : ses cadences servent encore ici
DEPART, CROISEMENT, VITESSE = 60_000, 5_000, 25.0    # km, km, km/s
ECART = 30_000           # au-delà, et en s'éloignant, on ne se peut plus rien
LIMITE = 6_000           # secondes
SALLE = 6.0              # mètres de côté d'une salle
PLEIN_FOUET = round(1000 * .7 / SALLE ** 2)   # chance qu'un blessé soit sur la trajectoire même : un corps de 0,7 m² dans une salle
ECLATS = ("eclats", "percant", "canon", "rail", "grenaille", "guide")   # ce qui blesse par des éclats, qu'une doublure peut retenir
POUSSEE_MAX = 60          # m/s², sans pesee.py pour dire ce que valent les corps et la structure
DEMI_TOUR = 600          # s : un vaisseau sans tuyères finit toujours par tourner, sur ses gyroscopes
ALIGNE = 15              # degrés : en deçà, le débattement des tuyères suffit
POUSSEE_COMBAT = 30      # le régime de combat, rapporté à la poussée de route
RAYON = 0.4              # km : ce qu'un missile rattrape en arrivant
SILENCE = 600             # secondes : ce que tient un ordre de silence, si rien ne le rompt
CADENCE_LUI = 2           # il tire deux fois moins vite que l'arme ne le permet : lui aussi a chaud
LARGAGE = 8              # s : le temps de s'écarter du bord avant d'allumer
TUBES_AFFUT = 2          # tubes d'un lanceur orientable : lui se tourne vers la cible, quelle que soit la proue
AXE = 20                 # degrés : un tube fixe ne tire droit que ce qui passe devant la proue
SANS_NOUS = 600          # sur 1000 : ce que vaut un missile tiré entre deux autres vaisseaux, avant ce que les capteurs y ajoutent ou en retirent
FROID_VU = 5000          # km : là où l'autre peut remarquer un missile éteint, s'il n'est pas furtif
ATTENTE = 600            # s : ce qu'un missile éteint attend un ordre, la liaison coupée
GARDE = 60               # secondes pendant lesquelles un ordre forcé du capitaine prime sur le pupitre

# part de la réserve brûlée au départ.
REGIMES = {
    "sprint": {"nom": "sprint", "part": 95, "texte": "tout brûler d'un coup : vite sur place, mais plus rien pour corriger. De loin, il se laisse éviter."},
    "croisiere": {"nom": "croisière", "part": 55, "texte": "brûler la moitié au plus, courir sur l'élan, garder de quoi le suivre s'il s'écarte."},
    "direct": {"nom": "tir direct", "part": 55, "texte": "chauffer dans le tube et partir droit devant, sans largage ni demi-tour. Il faut que la proue le regarde, ou un lanceur orientable."},
    "froid": {"nom": "à froid", "part": 0, "texte": "sortir sans allumer, dériver sans se montrer, et partir sur ordre ou avec la salve suivante."},
}
EMPLOIS = {"attaque": "sur lui", "defense": "contre les missiles", "cesse": "cesse le feu"}
CONTRE = {"portee": 8000, "vitesse": 8, "cadence": 8}      # contre-missiles
CAPS = {
    "ecart": {"nom": "ouvrir la distance", "texte": "pousser en travers pour passer plus loin de lui"},
    "approche": {"nom": "resserrer", "texte": "pousser en travers pour passer au plus près"},
    "freiner": {"nom": "accorder les vitesses", "texte": "pousser contre l'élan : le croisement dure plus longtemps"},
    "fuite": {"nom": "s'éloigner", "texte": "pousser dos à lui"},
    "balistique": {"nom": "moteurs coupés", "texte": "courir sur l'élan : froid et discret, mais facile à viser"},
    "cap": {"nom": "au cap", "texte": "pousser dans une direction choisie"},
}
POSTURES = {
    "batteries": {"nom": "batteries battantes", "texte": "tout ce qui tire voit la cible, et la cible voit tout"},
    "profil": {"nom": "de profil", "texte": "on offre la tranche : 45 % d'impacts en moins, deux fois moins de tirs et de guidages"},
}
# seuil : compétence de l'IA de bord, sur 1000, qu'il faut pour lui laisser ce pupitre.
PUPITRES = {
    "manoeuvre": {"nom": "Manœuvre", "poste": "navigation", "competence": "pilotage", "seuil": 800},
    "tir": {"nom": "Tir", "poste": "armement", "competence": "signal", "seuil": 700},
    "defense": {"nom": "Défense rapprochée", "poste": "securite", "competence": "signal", "seuil": 300},
    "electronique": {"nom": "Guerre électronique", "poste": "transmissions", "competence": "signal", "seuil": 500},
    "machines": {"nom": "Machines", "poste": "machines", "competence": "technique", "seuil": 400},
    "drones": {"nom": "Drones", "poste": "hacker", "competence": "pilotage", "seuil": 600},
}
MODES = {"valider": "propose, vous validez", "officier": "décide seul", "ia": "confié à l'IA", "capitaine": "vous seul"}
DEFAUT = {"manoeuvre": "valider", "tir": "valider", "defense": "officier", "electronique": "officier", "machines": "officier", "drones": "officier"}

# Ce que sont les adversaires de Combat, en vrai. masse : tonnes, d'où la force de son jet ; acc : m/s² ; tubes ; recharge : s ; rapprochee : tourelles antimissiles.
FICHES = {
    "chasseur": {"masse": 400, "acc": 9, "missiles": 16, "tubes": 4, "recharge": 300, "contre": 14, "canaux": 3, "rapprochee": 1, "montures": ("canon_rail",), "cap": "approche"},
    "corsaire": {"masse": 2500, "acc": 3, "missiles": 14, "tubes": 3, "recharge": 300, "contre": 12, "canaux": 2, "rapprochee": 1, "montures": ("faisceau_ions",), "cap": "approche"},
    "drones": {"masse": 100, "acc": 20, "missiles": 15, "tubes": 4, "recharge": 320, "contre": 6, "canaux": 2, "rapprochee": 1, "montures": ("canon_court",), "cap": "approche"},
    "pirate": {"masse": 2500, "acc": 2, "missiles": 12, "tubes": 3, "recharge": 340, "contre": 10, "canaux": 2, "rapprochee": 1, "montures": ("canon_court",), "cap": "balistique"},
    "barrage": {"masse": 1500, "acc": 1, "missiles": 24, "tubes": 6, "recharge": 320, "contre": 20, "canaux": 4, "rapprochee": 2, "montures": ("canon_rail", "canon_rail"), "cap": "balistique"},
}
JET_LUI = 10             # km/s : ce que rejettent les moteurs d'un adversaire qui manœuvre
OUVERTURE = 45_000       # km : il ne tire pas avant
BLINDAGE = {"chasseur": 800, "corsaire": 650, "drones": 900, "pirate": 650, "barrage": 600}  # part des dégâts qui passe ; les autres vaisseaux portent le leur, voir batiments.py


def connues(d):
    """Technologies que le bord utilise, d'après une carrière exportée."""
    etats = d.get("savoir", {}).get("etats", {})
    return {k for k, v in etats.items() if isinstance(v, int) and v >= 1} if isinstance(etats, dict) else set()


def armement(d):
    """Ce que le capitaine a demandé de monter et de charger : {tourelles: [armes], soute: {missile: nombre}}."""
    a = ((d.get("vie") or {}).get("quarts") or {}).get("armement") or {}
    return {"tourelles": a.get("tourelles", []), "soute": a.get("soute", {})}


def armes_du_bord(d, titres=()):
    """Ce que les tuiles, les technologies, les titres et les choix du capitaine donnent à la bataille."""
    v = d.get("vaisseau", d)
    n = {}
    for t in v["tuiles"]:
        if t["etat"] >= 300:
            n[t["type"]] = n.get(t["type"], 0) + 1
    sues = connues(d)
    lanceurs, tourelles = n.get("lance_missiles", 0), n.get("arme", 0)
    # Sans soute à munitions, un ancien vaisseau garde deux tubes dans sa coque.
    tubes = 3 * lanceurs + (0 if any(t["type"] == "magasin_munitions" for t in v["tuiles"]) else 2)
    affuts = TUBES_AFFUT * n.get("affut_missiles", 0)
    if tir_muet(v["tuiles"]):
        tubes = tourelles = affuts = 0
    voulu = armement(d)
    note = (d.get("vie") or {}).get("munitions") or {}
    soute = MU.charge(d.get("vie"), int(note.get("missiles", 0))) or voulu["soute"]
    masse = sum(1 for _ in v["tuiles"])
    siens = MI.propres(d, sues, titres)
    poussee = sum(TUILES[k]["poussee"] * n.get(k, 0) for k in ("moteur", "moteur_plasma"))
    return {"tubes": tubes + affuts, "orientables": affuts, "montures": choisir_tourelles(tourelles, sues, titres, voulu["tourelles"]), "soute": soute, "sues": sorted(sues), "titres": sorted(titres), "canaux": 2 + 2 * n.get("antimissile", 0) + n.get("capteur", 0) // 2,
            "rapprochee": n.get("antimissile", 0), "charges": [k for k in MISSILES if permis(k, sues, titres) or k in siens],
            "acc": d.get("acceleration") or poussee / max(1, 5 * masse), "vision": equipement(sues, n.get("capteur", 0)), "tolere": d.get("tolere", 34), "translation": d.get("translation", 0),
            "demi_tour": d.get("demi_tour", 0), "proue": d.get("proue", 0), "jet": d.get("jet"), "capteurs": n.get("capteur", 0), "pesee": d.get("pesee")}


def croisement(a, b):
    """(secondes, km) du plus proche passage si personne ne pousse ; 0 s'il est passé."""
    dx, dy, vx, vy = a.vers(b)
    v2 = vx * vx + vy * vy
    t = max(0.0, -(dx * vx + dy * vy) / v2) if v2 else 0.0
    return t, hypot(dx + vx * t, dy + vy * t)


DEROBE = .7               # part de l'élan que la cible peut se donner et que le missile doit rattraper, car il corrige toujours en retard
VOLS = tuple(60 * 1.05 ** i for i in range(93))        # secondes : les durées de vol essayées, d'une minute à une heure et demie


def besoin(tireur, cible, acc):
    """km/s qu'il faut à un missile pour toucher : ce qui manque à l'élan du tireur pour aller où sera la cible, et ce qu'elle
    peut faire pour n'y être pas. acc : sa poussée, km/s². De trop loin elle a le temps de s'écarter ; de trop près, c'est l'angle qui coûte."""
    return min(depart + suite for depart, suite in plans(tireur, cible, acc))


def plans(tireur, cible, acc):
    """[(km/s à donner en partant, km/s à garder pour le suivre)], du vol le plus court au plus long."""
    dx, dy, vx, vy = tireur.vers(cible)
    return [(hypot(dx / t + vx, dy / t + vy), DEROBE * acc * t) for t in sorted((*VOLS, max(VOLS[0], croisement(tireur, cible)[0])))]


def bon_moment(tireur, cible, acc, dv, attente):
    """Tirer maintenant, ou se laisser porter `attente` secondes de plus ? Vrai si le missile a de quoi, ou si ce sera pire après."""
    n = besoin(tireur, cible, acc)
    dx, dy, vx, vy = tireur.vers(cible)
    return n <= .8 * dv or n <= besoin(tireur, Mobile(tireur.x + dx + vx * attente, tireur.y + dy + vy * attente, cible.vx, cible.vy), acc)


def trop_pres(tireur, cible, acc, dv):
    """Tout brûler d'un coup, est-ce sans risque ? Oui si la cible n'a pas le temps de s'écarter de plus que ce qui restera pour corriger."""
    dx, dy, vx, vy = tireur.vers(cible)
    d, part = hypot(dx, dy) or 1e-6, REGIMES["sprint"]["part"] / 100
    v = part * dv - (dx * vx + dy * vy) / d
    return v > 0 and DEROBE * acc * d / v <= (1 - part) * dv


class Salve(Mobile):
    """Des missiles qui volent ensemble. Ils gardent leur élan, s'allègent en brûlant, et ne poussent que là où pointe leur nez."""

    def __init__(self, id_, camp, source, charge, regime, chance, guides, nez=None):
        """nez : où pointait le tube, en degrés ; None s'ils regardent déjà leur but."""
        super().__init__(source.x, source.y, source.vx, source.vy)
        self.nez, self.attend = nez, 0 if nez is None or regime == "direct" else LARGAGE
        self.gaz, self.reperee, self.retour, self.limite = min(MISSILES[k].get("gaz", JET) for k in charge), False, False, None
        self.tourner = max(MISSILES[k].get("tourner", TOURNER) for k in charge)
        self.id, self.camp, self.charge, self.regime, self.chance, self.guides = id_, camp, dict(charge), regime, chance, guides
        n = max(1, sum(charge.values()))
        self.eclate = sum(MISSILES[k]["eclate"] * q for k, q in charge.items()) / n
        lent = min(charge, key=lambda k: MISSILES[k]["dv"])          # tous s'accordent sur celui qui va le moins vite
        self.etages, self.dv = MISSILES[lent]["etages"], MISSILES[lent]["dv"]
        self.reserve = self.dv
        self.bruler = self.dv * REGIMES[regime]["part"] / 100
        self.vivants = [k for k, q in charge.items() if MISSILES[k]["tetes"] for _ in range(q)]
        self.faux = sum(MISSILES[k].get("faux", 0) * q for k, q in charge.items())
        self.gene = min(500, sum(MISSILES[k].get("gene", 0) * q for k, q in charge.items()))
        self.furtif = max((MISSILES[k].get("furtif", 0) for k in self.vivants), default=0)
        self.zem = 0.0
        self.adv, self.but = None, None              # celui qu'elle vise, ou qui l'a tirée ; pour les leurs, le vaisseau qu'elle vise
        self.sciemment = False                       # tirée sur quelqu'un que l'on savait ne pas être un ennemi
        self.tireur = None                           # celui de l'escorte qui l'a tirée ; None pour les nôtres et les leurs

    @property
    def objets(self):
        return len(self.vivants) + self.faux

    @property
    def acc(self):
        """km/s². La même poussée porte une masse qui fond avec ses ergols : plus il a brûlé, plus il accélère. Puis l'étage vide se décroche."""
        brule = self.dv - self.reserve
        for reserve, depart, jet in self.etages[:-1]:
            if brule < reserve - 1e-6:
                return depart * exp(brule / jet)
            brule -= reserve
        _, depart, jet = self.etages[-1]
        return depart * exp(max(0, brule) / jet)

    def allumee(self):
        return self.bruler > 0.01 or self.retour

    def allumer(self, regime):
        self.regime, self.attend = regime, 0
        self.bruler = min(self.reserve, self.dv * REGIMES[regime]["part"] / 100)

    def doser(self, cible, acc):
        """Ne pas brûler au départ ce qu'il faudra pour suivre une cible qui peut pousser de acc km/s² : le plan le plus rapide qui laisse de quoi, sinon le moins cher."""
        if self.regime in ("croisiere", "direct"):
            p = plans(self, cible, acc)
            self.bruler = min(self.bruler, next((depart for depart, suite in p if depart + suite <= .8 * self.reserve), min(p, key=sum)[0]))

    def ecarter(self, cible, cote):
        """Un souffle de gaz froid, en travers : de quoi se poster ailleurs que le vaisseau. Rien ne s'allume."""
        dx, dy, _, _ = self.vers(cible)
        d = hypot(dx, dy) or 1
        self.vx += -dy / d * cote * self.gaz
        self.vy += dx / d * cote * self.gaz
        self.gaz = 0.0

    def _tourner(self, ax, ay):
        """Vrai si le nez est dans l'axe voulu ; sinon il tourne, et rien ne pousse."""
        voulu = degrees(atan2(ay, ax))
        if self.nez is None:
            self.nez = voulu
        ecart = (voulu - self.nez + 180) % 360 - 180
        pas = 180 / self.tourner
        self.nez = (self.nez + max(-pas, min(pas, ecart))) % 360
        return abs(ecart) <= pas

    def peut_revenir(self, cible):
        """Il a passé la cible : lui reste-t-il de quoi annuler son élan, et revenir ?"""
        _, _, vx, vy = self.vers(cible)
        return not self.retour and self.regime != "froid" and self.reserve > 1.5 * hypot(vx, vy)

    def _revenir(self, cible):
        dx, dy, vx, vy = self.vers(cible)
        d = hypot(dx, dy) or 1e-6
        rejoint = max(.5, (self.reserve - hypot(vx, vy)) / 2)       # ce qu'il gardera comme vitesse d'approche
        wx, wy = vx + dx / d * rejoint, vy + dy / d * rejoint
        w = hypot(wx, wy)
        if w < .2 or not self.reserve:
            self.retour, self.bruler = False, 0.0
            return self.avancer()
        a = min(self.acc, self.reserve, w)
        if not self._tourner(wx, wy):
            return self.avancer()
        self.reserve -= a
        self.avancer(wx / w * a, wy / w * a)

    def arrivee(self, cible):
        """Secondes avant l'impact, si rien ne change ; None si elle n'approche pas."""
        dx, dy, vx, vy = self.vers(cible)
        d = hypot(dx, dy)
        v = -(dx * vx + dy * vy) / d if d else 0
        if v + self.bruler <= 0.05:
            return None
        # Le temps de poussée restant, puis la course.
        tb = self.bruler / self.acc
        course = v * tb + self.acc * tb * tb / 2
        return (sqrt(v * v + 2 * self.acc * d) - v) / self.acc if course >= d else tb + (d - course) / (v + self.bruler)

    def voler(self, cible):
        if self.attend:
            self.attend -= 1
            return self.avancer()
        if self.retour:
            return self._revenir(cible)
        dx, dy, vx, vy = self.vers(cible)
        d = hypot(dx, dy) or 1e-6
        t = self.arrivee(cible)
        if t is None:  # elle s'éloigne : plus rien à corriger
            return self.avancer()
        t = max(t, .01)
        # Où il sera par rapport à nous, sur nos élans : c'est cet écart qu'il faut annuler.
        zx, zy = dx + vx * t, dy + vy * t
        ux, uy = dx / d, dy / d
        le_long = zx * ux + zy * uy
        px, py = zx - le_long * ux, zy - le_long * uy
        self.zem = hypot(px, py)
        ax = ay = 0.0
        if self.allumee():
            a = min(self.acc, self.bruler)
            lateral = min(.7, self.zem / t / a) if self.zem else 0
            ax, ay = ux * a * sqrt(1 - lateral ** 2), uy * a * sqrt(1 - lateral ** 2)
            if self.zem:
                ax, ay = ax + px / self.zem * a * lateral, ay + py / self.zem * a * lateral
            if self._tourner(ax, ay):
                self.bruler -= a
                self.reserve -= a
            else:
                ax = ay = 0.0
        elif self.regime != "froid" and self.zem > RAYON / 2 and self.reserve > 0:
            a = min(self.acc, self.reserve, self.zem / t * 1.5)
            ax, ay = px / self.zem * a, py / self.zem * a
            if self._tourner(ax, ay):
                self.reserve -= a
            else:
                ax = ay = 0.0
        self.avancer(ax, ay)


class Bataille(Adversaires, Liaisons, Identification, Melee, Veille, Regards, Escadrille, Combat):
    """Un combat joué seconde par seconde. Les ordres simples de Combat (flanc, radiateurs, drones…) y gardent leur sens."""

    def __init__(self, partie, techno="fusion", ia="militaire", adversaire="chasseur", cyber="aucun", bord=None, noms=None, autres=(), allies=(), neutres=(), cargos=0, geometrie=None, horloge=None, **options):
        """bord : voir armes_du_bord. noms : {poste: nom} des officiers nommés. autres : les adversaires qui accompagnent le premier, voir adversaires.py.
        allies, neutres : notre escorte, et ceux qui passaient par là. Chacun est un nom ou un gabarit, voir batiments.py.
        cargos : ceux que nous protégeons, un nombre ou une liste de gabarits.
        geometrie : {distance (km), vitesse (km/s)} de la rencontre, si la carte du système l'a calculée."""
        self._horloge = horloge
        self.debut = horloge() if horloge is not None else 0
        if horloge is None:
            self._t_banc = 0
        cargos = ["cargo"] * cargos if isinstance(cargos, int) else list(cargos)
        self._ouvrir_la_liste()
        super().__init__(partie, techno, ia, adversaire if isinstance(adversaire, str) else "chasseur", cyber, cargos=len(cargos), **options)
        self.__dict__.pop("_pas", None)  # seul le Combat abstrait conserve son compteur
        renfort = self.renfort
        self._habiller(adversaire, self.armes)
        self.renfort = renfort
        bord = bord or {"tubes": 5, "montures": ["laser_lourd"] * max(1, self.tourelles), "canaux": 4, "rapprochee": 1, "charges": ["penetrant", "leurre"], "acc": .1}
        self.journal, self.vols = [], []
        self._atteintes = {}                         # {personne: famille de l'arme qui vient de la toucher}
        cote = 1 if self._de("cote") % 2 else -1
        passe = CROISEMENT * (600 + self._de("passe") % 800) / 1000
        v, loin = VITESSE * (850 + self._de("vitesse") % 300) / 1000, DEPART
        if geometrie:
            v, loin = geometrie["vitesse"], geometrie["distance"]
            passe = min(passe, loin * .4)            # tout près, il n'a pas la place de passer au large
        self.nous = Mobile(0.0, 0.0, v * .5, 0.0)
        self._dresser(self._a.gabarit["fiche"], Mobile(sqrt(loin ** 2 - passe ** 2), passe * cote, -v * .5, 0.0))
        self.pesee = bord.get("pesee")               # les corps et la structure sous l'accélération, voir pesee.py
        self.moteur = bord["acc"] * POUSSEE_COMBAT * self._part("poussee", "manoeuvre") / ECHELLE      # m/s² : ce que les machines savent donner
        self.acc = max(.5, self.moteur if self.pesee else min(bord.get("tolere", 34), POUSSEE_MAX, self.moteur)) / 1000    # km/s²
        self.arret = False                           # quelqu'un vient de tomber : on rend la main au capitaine
        self.cote = bord.get("translation", 0) / 1000   # ce que les tuyères ajoutent pour s'écarter d'un tir, moteurs coupés ou non
        self.demi_tour, self.proue = min(DEMI_TOUR, bord.get("demi_tour", 0)), min(1, bord.get("proue", 0))   # secondes pour présenter la poupe à l'avant ; part de la poussée que donnent les moteurs de proue
        self.nez = 0.0                               # degrés : où pointe la proue
        self.tourne = 0                              # secondes avant de pouvoir pousser dans la direction voulue
        self.cap = {"mode": "balistique", "poussee": 0, "angle": 0}
        self.posture = "batteries"
        self.soute = charger(self.stocks["missiles"], bord["charges"], bord.get("soute"))
        self.tubes = [0] * bord["tubes"]             # seconde où chaque tube sera prêt
        self.orientables = min(len(self.tubes), bord.get("orientables", 0))      # les derniers de la liste : ils se pointent sans tourner le vaisseau
        self.recharge = 90
        self.canaux, self.rapprochee = bord["canaux"], bord["rapprochee"]
        self.sues, self.titres = frozenset(bord.get("sues", ())), tuple(bord.get("titres", ()))
        self.montures = [{"id": i, "type": k, "emploi": "cesse", "pret": 0, "etat": ECHELLE, "monture": monture(k, self.sues)} for i, k in enumerate(bord["montures"])]
        self.salves, self.contres = [], []           # contres : (seconde d'arrivée, salve, camp, chance)
        self.par_missile, self.engage, self.reserve_contre = 1, CONTRE["portee"], 0
        self.leurres_jusqu = -1
        self.pret_contre = self.pret_proche = 0
        self.brouiller = False                       # les capteurs, actifs et passifs, sont dans veille.py
        self.eclaire = False
        self._ouvrir_les_ondes(bord)
        self._ouvrir_les_yeux(bord)
        self._monter_capteurs(bord)
        self._armer_flotte(bord)
        self._amener(autres, self.armes)
        self._accompagner(allies, neutres, cargos)
        self.force = {}                              # {pupitre: seconde jusqu'à laquelle l'ordre du capitaine prime}
        self.propositions, self._n, self._refus = [], 0, {}
        self.reflexion = {k: self.instant + 5 + i for i, k in enumerate(PUPITRES)}
        self.nommes = None if noms is None else set(noms.values())   # les officiers ; None : on n'en sait rien, chacun décide
        self.postes = self._armer_pupitres(noms or {})
        self.prise = {}                              # {pupitre: seconde où celui qui le tient y arrive}, voir gagner_les_postes
        self._placer_veilleurs()
        self.modes = {k: m if m != "officier" or self.delegue(k) else "ia" if self.ia_sait(k) else "valider" for k, m in DEFAUT.items()}
        self._tirees = 0
        self.conduite_ia = {"mode": "proteger", "epargner": True, "delai": CO.DELAI, **(bord.get("conduite") or {})}
        self.coupee = False                          # la liaison avec les drones ; coupée, ils suivent leur conduite
        self.passes = {}                             # points de vie des réparations entamées
        self._annoncer_les_postes()

    @property
    def instant(self):
        """Seconde absolue du monde (ou seconde du banc explicitement autonome)."""
        return self._horloge() if self._horloge is not None else self._t_banc

    @property
    def t(self):
        """Durée depuis l'engagement, projection d'affichage, jamais une date."""
        return self.instant - self.debut

    @t.setter
    def t(self, n):
        if self._horloge is not None:
            raise AttributeError("L'horloge du monde est seule à pouvoir avancer.")
        self._t_banc = n

    @property
    def pas(self):
        return self.t // PAS

    def _pas_du_banc(self):
        if self._horloge is None:
            self._t_banc += 1

    def _annoncer_les_postes(self):
        loin = lambda k: f", dans {self.prise[k] - self.instant} s" if self.instant < self.prise.get(k, 0) else ""
        self._noter("Branle-bas. Chacun gagne son poste : " + ", ".join(f"{PUPITRES[k]['nom'].lower()}, {self.p.nom(u)}{loin(k)}" for k, u in self.postes.items() if u) + ".")

    def gagner_les_postes(self, retards):
        """retards : {pupitre: (nom, secondes)}. Le combat commence là où sont les gens : jusqu'à ce que quelqu'un y arrive, un pupitre est vide, ou l'IA le garde si elle en est capable."""
        uids = {self.p.nom(u): u for u in self.p.vivants()}
        siens = {k: uids[nom] for k, (nom, _) in retards.items() if k in PUPITRES and nom in uids}
        if not siens:
            return
        self.prise = {k: self.instant + retards[k][1] for k in siens if retards[k][1] > 0}
        self.postes = siens
        for k in PUPITRES:                           # un pupitre que personne ne rejoint va au meilleur de ceux qui restent
            self.postes.setdefault(k, None)
            libres = [u for u in self.p.vivants() if u not in self.postes.values()]
            if not self.postes[k] and libres:
                self.postes[k] = max(libres, key=lambda u: self.p.efficacite(u, PUPITRES[k]["competence"]))
        self.modes = {k: m if m != "officier" or self.delegue(k) else "ia" if self.ia_sait(k) else "valider" for k, m in DEFAUT.items()}
        for x in self.appareils:
            x["qui"] = None
        self._placer_veilleurs()
        self.journal = [x for x in self.journal if not x[1].startswith("Branle-bas")]
        self._annoncer_les_postes()

    def vide(self, k):
        """Personne n'est encore à ce pupitre, et l'IA ne sait pas le garder."""
        return self.instant < self.prise.get(k, 0) and not self.ia_sait(k)

    def _dresser(self, f, lieu):
        """Met en place celui dont on parle, d'après sa fiche."""
        self.eux, self.cap_lui, self.sourd, self.pret_lui = lieu, f["cap"], 0, 0       # sourd : ce que son électronique a perdu, sur 1000
        self.f = {**f, "tubes": f["tubes"] + self.renfort, "missiles": f["missiles"] + 4 * self.renfort, "contre": f["contre"] + 4 * self.renfort,
                  "canaux": f["canaux"] + self.renfort // 2}
        self.tubes_lui = [self.instant + self._de("tube", i) % 60 for i in range(self.f["tubes"])]
        self.montures_lui = [{"type": k, "pret": 0} for k in f["montures"]]
        if self.armes == "faisceaux":
            self.montures_lui.append({"type": "laser_lourd", "pret": 0})
        self.acc_lui = self.f["acc"] / 1000
        self.jet_lui = force_jet(self.f["masse"] * self.f["acc"] * JET_LUI / 2 / 1000)      # t x m/s² = kN ; kN x km/s / 2 = MW

    # --- Armes ----------------------------------------------------------------------------------
    def conduite(self):
        """Qui calcule le tir : rien qu'un œil, ou une machine. Sans IA à bord, à la main."""
        return conduite(self.sues, IAS[self.ia]["competence"] if self.ia_active() else 0, self.titres)

    def arme(self, x):
        """L'arme d'une de nos montures, telle qu'elle tire maintenant."""
        return arme(x["type"], x["monture"], self.conduite(), self.sues)

    def arme_lui(self, x):
        return arme(x["type"])

    # --- Postes --------------------------------------------------------------------------------
    def _armer_pupitres(self, noms):
        """Les officiers nommés prennent leur poste ; les autres pupitres vont aux plus capables encore libres."""
        par_nom = {q["nom"]: u for u, q in self.p.equipage.items() if q["sante"] > 0}
        r = {k: par_nom.get(noms.get(f["poste"])) for k, f in PUPITRES.items()}
        pris = {u for u in r.values() if u}
        for k, f in PUPITRES.items():
            libres = [u for u in self.p.vivants() if u not in pris]
            if not r[k] and libres:
                r[k] = max(libres, key=lambda u: self.p.efficacite(u, f["competence"]))
                pris.add(r[k])
        return r

    def delegue(self, k):
        """Celui qui tient ce pupitre peut-il décider seul ? Il faut un officier nommé ; les autres proposent."""
        return self.nommes is None or bool(self.postes.get(k)) and self.p.nom(self.postes[k]) in self.nommes

    def aisance(self, k):
        """Ce que vaut celui qui tient ce pupitre, sur 1000."""
        if self.modes[k] == "ia" and self.ia_active():
            return IAS[self.ia]["competence"]
        if self.instant < self.prise.get(k, 0):
            return IAS[self.ia]["competence"] if self.ia_sait(k) else 100
        u = self.postes.get(k)
        if not u or self.p.equipage[u]["sante"] <= 0:
            return 100
        return self.p.efficacite(u, PUPITRES[k]["competence"]) * (self.pesee.capacite(self.p.nom(u)) if self.pesee else ECHELLE) // ECHELLE

    def ia_sait(self, k):
        return self.ia_active() and IAS[self.ia]["competence"] >= PUPITRES[k]["seuil"]

    def affecter(self, k, uid):
        """Change qui tient un pupitre. Les deux échangent s'il le faut."""
        self._en_cours()
        if k not in PUPITRES or uid not in self.p.vivants():
            raise OrdreInvalide("Il faut un pupitre, et quelqu'un pour le tenir.")
        ancien = next((x for x, u in self.postes.items() if u == uid), None)
        if ancien:
            self.postes[ancien] = self.postes[k]
        self.postes[k] = uid
        if self.instant < self.prise.get(k, 0):            # il est plus près, ou il marche encore
            self.prise[k] = max(self.instant + 30, self.prise.get(ancien, 0))
        for x in {k, ancien} & set(PUPITRES):
            if self.modes[x] == "officier" and not self.delegue(x):
                self.modes[x] = "valider"
        self.reflexion[k] = self.instant + 30
        self._noter(f"{self.p.nom(uid)} prend le pupitre : {PUPITRES[k]['nom'].lower()}.")

    def confier(self, k, mode):
        self._en_cours()
        if k not in PUPITRES or mode not in MODES:
            raise OrdreInvalide("Pupitre ou consigne inconnus.")
        if mode == "ia" and not self.ia_sait(k):
            raise OrdreInvalide("L'IA est isolée." if self.ia_muette else "Aucune IA à bord." if self.ia == "aucune" else "Cette IA n'en est pas capable.")
        if mode == "officier" and not self.delegue(k):
            raise OrdreInvalide(f"{self._qui(k)} n'est pas officier : il faut valider ses propositions, ou nommer un officier avant le départ.")
        self.modes[k] = mode
        self.force.pop(k, None)
        self.reflexion[k] = self.instant + 2
        self.propositions = [p for p in self.propositions if p["pupitre"] != k]

    def _en_cours(self):
        if self.fin:
            raise OrdreInvalide("Le combat est terminé.")

    # --- Ordres du capitaine : ils priment --------------------------------------------------------
    def forcer(self, pupitre, ordre):
        """Un ordre direct du capitaine. L'officier s'y tient une minute avant de reprendre la main."""
        self._en_cours()
        self._present()
        if self.vide(pupitre):
            raise OrdreInvalide(f"Personne n'est encore à ce pupitre. {self._qui(pupitre)} y sera dans {self.prise[pupitre] - self.instant} s.")
        self._appliquer(pupitre, ordre)
        self.force[pupitre] = self.instant + (SILENCE if "silence" in ordre else GARDE)
        self.propositions = [p for p in self.propositions if p["pupitre"] != pupitre]
        self.repartis_a_la_main |= "repartir" in ordre
        self.vise_a_la_main |= "viser" in ordre and pupitre == "tir"
        if "monture" in ordre and "contre" in ordre:
            self.montures[ordre["monture"]]["choisie"] = ordre["contre"] is not None

    def valider(self, id_):
        p = self._trouver(id_)
        self.propositions.remove(p)
        self._appliquer(p["pupitre"], p["ordre"])

    def refuser(self, id_):
        p = self._trouver(id_)
        self.propositions.remove(p)
        self._refus[p["pupitre"]] = (self.instant + 120, p["ordre"])
        self.reflexion[p["pupitre"]] = self.instant + 20

    def _trouver(self, id_):
        self._en_cours()
        p = next((p for p in self.propositions if p["id"] == id_), None)
        if not p:
            raise OrdreInvalide("Cette proposition n'est plus d'actualité.")
        return p

    def _appliquer(self, pupitre, o):
        """Tout ordre passe par ici, d'où qu'il vienne : capitaine, officier ou IA. Vérifie tout avant de rien changer."""
        if pupitre not in PUPITRES or not isinstance(o, dict) or not o:
            raise OrdreInvalide("Ordre inconnu.")

        def parmi(cle, choix):
            if o[cle] not in choix:
                raise OrdreInvalide(f"Choix pour « {cle} » : " + ", ".join(map(str, choix)) + ".")
            return o[cle]

        def entier(cle, bas, haut):
            v = o[cle]
            if isinstance(v, bool) or not isinstance(v, int) or not bas <= v <= haut:
                raise OrdreInvalide(f"« {cle} » : un nombre entre {bas} et {haut}.")
            return v
        permis = {"manoeuvre": {"mode", "poussee", "angle", "posture", "flanc", "de"}, "tir": {"charge", "regime", "monture", "emploi", "allumer", "salve", "ecarter", "delai", "suivi", "viser", "contre"},
                  "defense": {"par_missile", "engage", "leurres", "reserve", "monture", "emploi"}, "electronique": {"actif", "brouiller", "piratage", "brouillage", "capteur", "marche", "servant"} | ORDRES_ONDES,
                  "machines": {"radiateurs", "bouclier", "reparer", "silence"}, "drones": {"drones", "repartir", "viser"}}[pupitre]
        if set(o) - permis:
            raise OrdreInvalide("Ce pupitre ne commande pas cela.")
        if pupitre == "manoeuvre":
            mode = parmi("mode", CAPS) if "mode" in o else self.cap["mode"]
            poussee = entier("poussee", 0, 120) if "poussee" in o else self.cap["poussee"]
            angle = entier("angle", 0, 359) if "angle" in o else self.cap["angle"]
            posture = parmi("posture", POSTURES) if "posture" in o else self.posture
            flanc = parmi("flanc", S.MODULES) if "flanc" in o else self.ordres["flanc"]
            de = o.get("de", None if "mode" in o else self.cap.get("de"))
            if "de" in o and de is not None:
                self._adverse(de)
            self.cap = {"mode": mode, "poussee": 0 if mode == "balistique" else poussee, "angle": angle} | ({"de": de} if de else {})
            self.posture, self.ordres["flanc"] = posture, flanc
        elif "monture" in o:
            i = entier("monture", 0, len(self.montures) - 1)
            x = self.montures[i]
            emploi = parmi("emploi", EMPLOIS) if "emploi" in o or "contre" not in o else x["emploi"]
            if "contre" in o:
                x["contre"] = None if o["contre"] is None else self._adverse(o["contre"])
            x["emploi"] = emploi
        elif pupitre == "tir" and "viser" in o:
            self._changer_de_cible(o["viser"])
        elif pupitre == "tir" and "suivi" in o:
            self.suivi = parmi("suivi", SUIVIS)
            self._noter(f"Suivi des armes : {SUIVIS[self.suivi]['nom']}.")
        elif pupitre == "tir" and "delai" in o:
            self.conduite_ia["delai"] = entier("delai", *CO.DELAIS)
        elif pupitre == "tir" and "salve" in o and "contre" in o:
            s, a = next((s for s in self.salves if s.camp == "nous" and not s.tireur and s.id == o["salve"]), None), self._adverse(o["contre"])
            if not s:
                raise OrdreInvalide("Cette salve n'est plus là.")
            if not self._tenue(s):
                raise OrdreInvalide("Plus personne ne guide cette salve.")
            self._reorienter([s], a, True)
        elif pupitre == "tir" and "salve" in o:
            s = next((s for s in self.salves if s.camp == "nous" and not s.tireur and s.id == o["salve"] and s.regime == "froid"), None)
            if not s:
                raise OrdreInvalide("Cette salve n'attend pas d'ordre.")
            if not self._tenue(s):
                raise OrdreInvalide("La liaison est coupée : elle ne vous entend plus.")
            if "ecarter" in o:
                cote = parmi("ecarter", ("gauche", "droite"))
                if not s.gaz:
                    raise OrdreInvalide("Ses jets de gaz froid sont vides.")
                s.ecarter(self._cible_de_salve(s), 1 if cote == "gauche" else -1)
                self._noter(f"Salve {s.id} : un souffle de gaz froid, elle dérive par la {cote}.")
            else:
                self._partir(s, "croisiere")
                self._noter(f"Salve {s.id} : allumée de là où elle est.")
        elif pupitre == "tir" and o.get("allumer"):
            if not any(s.camp == "nous" and s.regime == "froid" for s in self.salves):
                raise OrdreInvalide("Aucune salve n'attend.")
            self._allumer(None)
        elif pupitre == "tir":
            with self._sur(self._adverse(o["contre"]) if o.get("contre") is not None else self.vise):
                self._tirer(o)
        elif pupitre == "defense":
            par, eng = entier("par_missile", 1, 3) if "par_missile" in o else self.par_missile, entier("engage", 500, CONTRE["portee"]) if "engage" in o else self.engage
            res = entier("reserve", 0, 200) if "reserve" in o else self.reserve_contre
            if o.get("leurres"):
                genre = "complet" if o["leurres"] is True else parmi("leurres", GENRES_LEURRES)
                if not self.stocks["leurres"]:
                    raise OrdreInvalide("Il n'y a plus de leurres.")
                self.stocks["leurres"] -= 1
                self.leurres_genre, duree = genre, GENRES_LEURRES[genre]["duree"] or self.duree_leurres()
                self.leurres_jusqu = self.instant + duree
                self._noter(f"Leurres largués : pendant {duree // 60} minute{'s' if duree >= 120 else ' et demie'}, nous sommes plusieurs." if genre == "complet" else f"{GENRES_LEURRES[genre]['nom'].capitalize()} : {duree} secondes d'écran.")
            self.par_missile, self.engage, self.reserve_contre = par, eng, res
        elif pupitre == "electronique" and set(o) & ORDRES_ONDES:
            self._commander_ondes(o)
        elif pupitre == "electronique" and "capteur" in o:
            self.regler_capteur(o["capteur"], o.get("marche"), o.get("servant", ...))
        elif pupitre == "electronique":
            if set(o) & {"marche", "servant"}:
                raise OrdreInvalide("Quel appareil ?")
            if "brouillage" in o:
                parmi("brouillage", self.brouillages_connus())
            if (o.get("actif") or o.get("brouiller")) and self.a_plat:
                raise OrdreInvalide("Batterie vide : rien ne peut émettre.")
            if "piratage" in o:
                if parmi("piratage", PIRATAGES) != "rien" and self.cyber == "aucun":
                    raise OrdreInvalide("Il faut un hacker à bord.")
                self.ordres["piratage"] = o["piratage"]
            self.brouillage_mode = o.get("brouillage", self.brouillage_mode)
            for cle in ("actif", "brouiller"):
                if cle in o:
                    setattr(self, cle, bool(o[cle]))
        elif pupitre == "machines" and "silence" in o:
            self._faire_silence()
        elif pupitre == "machines":
            orienter = o.get("radiateurs") == "orientes"
            if orienter and not self.peut_orienter():
                raise OrdreInvalide("Nos radiateurs ne s'orientent pas : il faut la technologie des radiateurs orientables.")
            for cle, valeur in o.items():
                if cle != "radiateurs" or not orienter:
                    self.ordonner(cle, valeur)
            if orienter:
                self.ordres["radiateurs"] = "orientes"
        else:
            self._commander_drones(o)

    def _faire_silence(self):
        """Tout ce qui nous trahit, coupé d'un seul mot. La chaleur, elle, reste à bord."""
        self.cap = {**self.cap, "mode": "balistique", "poussee": 0}
        self.posture, self.actif, self.brouiller, self.ordres["bouclier"] = "profil", False, False, False
        self.ordres["radiateurs"] = "rentres"
        self.masque = False
        self._fermer_liaison("Plus un mot à l'escorte.")
        for k in ("manoeuvre", "electronique", "machines"):
            self.force[k] = self.instant + SILENCE
        self.propositions = [p for p in self.propositions if p["pupitre"] not in ("manoeuvre", "electronique", "machines")]
        self._noter("Silence à bord : moteurs coupés, radiateurs rentrés, plus rien n'émet. La chaleur monte.")

    def _tirer(self, o):
        charge, regime = o.get("charge"), o.get("regime", "croisiere")
        if not isinstance(charge, dict) or regime not in REGIMES:
            raise OrdreInvalide("Il faut une charge et un régime.")
        charge = {k: n for k, n in charge.items() if n}
        if not charge or any(k not in MISSILES or isinstance(n, bool) or not isinstance(n, int) or n < 0 for k, n in charge.items()):
            raise OrdreInvalide("Il faut au moins un missile.")
        if self.surchauffe():
            raise OrdreInvalide("Surchauffe : les tubes sont verrouillés.")
        if self.piste_lui:
            raise OrdreInvalide("Nous l'avons perdu : il n'y a rien à viser.")
        for k, n in charge.items():
            if n > self.soute.get(k, 0):
                raise OrdreInvalide(f"{MISSILES[k]['nom']} : il en reste {self.soute.get(k, 0)}.")
        if "sosie" in charge:
            if charge != {"sosie": 1}:
                raise OrdreInvalide("Un sosie part seul : il ne trompe que s'il est unique.")
        nb, prets = sum(charge.values()), [i for i, t in enumerate(self.tubes) if t <= self.instant]
        if nb > len(prets):
            raise OrdreInvalide(f"{len(prets)} tubes prêts sur {len(self.tubes)}.")
        pointe = regime == "direct" and "sosie" not in charge and self._hors_axe() > AXE
        if pointe:                                  # seuls les lanceurs orientables voient la cible
            prets = [i for i in prets if i >= len(self.tubes) - self.orientables]
            if nb > len(prets):
                raise OrdreInvalide(f"Il est à {self._hors_axe():.0f} degrés de la proue : "
                                    + (f"seuls {self.orientables} tubes orientables le voient, dont {len(prets)} prêts." if self.orientables else "nos tubes sont fixes.") + " Tournez le vaisseau, ou larguez.")
        for i in prets[:nb]:
            self.tubes[i] = self.instant + self.recharge
        for k, n in charge.items():
            self.soute[k] -= n
        self.stocks["missiles"] = sum(self.soute.values())
        if "sosie" in charge:                       # ce n'est pas un tir : il ne vise personne, et ne nous trahit pas
            return self._lancer_sosie()
        self._tirees += 1
        self.tirs += 1
        self.chaleur = clamp(self.chaleur + (40 if regime == "direct" else 25) * nb)      # chauffé dans le tube, il nous en laisse une part
        s = Salve(f"V{self._tirees}", "nous", self.nous, charge, regime, self.chances()["missile"], self._guides(), None if pointe else self.nez)
        s.adv, s.sciemment = self._a, self._sciemment(self._a)
        s.doser(self._cible_de_salve(s), self.acc_lui)
        s = self._inscrire_salve(s, self.nous)
        if hasattr(s, "memoriser_piste"):
            s.memoriser_piste(self._pour(s))
        self._noter(f"Salve {s.id} : {nb} missile{'s' if nb > 1 else ''}, {REGIMES[regime]['nom']}" + (f", vers {self._avec('le', self._a)}." if self.plusieurs else "."))
        if regime != "froid":
            self._allumer(s)
            self._etre_vus(True)  # un départ de missiles se voit de partout

    def _inscrire_salve(self, s, source):
        """Le banc utilise ses objets locaux ; la carrière ancrée écrit au registre."""
        if hasattr(self.salves, "inscrire"):
            return self.salves.inscrire(s, source)
        self.salves.append(s)
        return s

    def _cible_de_salve(self, s):
        a = self._de_preference(s.adv)
        return a.piste_lui or a.eux

    def _hors_axe(self):
        """Degrés entre la proue et la cible."""
        dx, dy, _, _ = self.nous.vers(self.cible())
        return abs((degrees(atan2(dy, dx)) - self.nez + 180) % 360 - 180)

    def _tenue(self, s):
        """Quelqu'un guide-t-il encore cette salve ? Sinon sa minuterie court."""
        if s.tireur:
            return not s.tireur.fin and not s.tireur.pistes[s.adv].perdue
        if s.camp == "nous":
            return not self.piste_lui and self.p.modules["com"] >= 200 and bool(self.pointage)
        return not self._a.pistes[s.but].perdue and self.ennemi > 0 and not self._a.fin

    def _minuterie(self, s):
        """Un missile que plus personne ne guide ne reste pas dans le ciel. Vrai s'il vient de se détruire."""
        if self._tenue(s):
            a = s.arrivee(self._pour(s)) if s.regime != "froid" else None
            s.limite = self.instant + round(a) + self.conduite_ia["delai"] if a is not None else self.instant + ATTENTE if s.regime == "froid" or s.retour else s.limite
        elif s.limite is None:
            s.limite = self.instant + ATTENTE
        if s.limite is None or self.instant <= s.limite:
            return False
        if self.vue(s):
            self._noter(f"Salve {s.id} : plus personne ne la guide, elle se détruit.")
        return True

    def _partir(self, s, regime):
        s.allumer(regime)
        with self._sur(s.adv or self._a):
            s.doser(self._cible_de_salve(s), self.acc_lui)

    def _allumer(self, avec):
        """Les salves qui attendaient à froid partent, réglées pour arriver avec la plus lente."""
        attente = [s for s in self.salves if s.camp == "nous" and s.regime == "froid" and (s.gaz or not avec)]     # celle qu'on a postée à l'écart attend son propre ordre
        if not attente:
            return
        base = avec or attente.pop()
        ailleurs = [s for s in attente if s.adv is not base.adv]                 # celles-là visent quelqu'un d'autre
        attente = [s for s in attente if s.adv is base.adv]
        if not avec:
            self._partir(base, "croisiere")
        for s in [s for s in attente if s.distance(base) > 300 or not s.gaz]:   # postée ailleurs : elle part de là où elle est
            self._partir(s, base.regime if base.regime != "direct" else "croisiere")
            attente.remove(s)
            self._noter(f"Salve {s.id} : elle s'allume de son côté.")
        for s in attente:  # une seule salve pour la défense d'en face, et pour nos guidages
            base.vivants += s.vivants
            base.faux += s.faux
            base.gene = min(500, base.gene + s.gene)
            for k, n in s.charge.items():
                base.charge[k] = base.charge.get(k, 0) + n
            self.salves.remove(s)
        if attente:
            self._noter(f"Salve {base.id} : {' et '.join(s.id for s in attente)} s'y joi{'nt' if len(attente) == 1 else 'gnent'}, {len(base.vivants)} missiles ensemble.")
        if ailleurs and not avec:
            self._allumer(None)

    def _guides(self):
        """Missiles que nous guidons ensemble. Au-delà, ils volent seuls."""
        n = round((4 + 2 * self.canaux) * SUIVIS[self.suivi]["guides"])
        return n // 2 if self.posture == "profil" else n

    def _arrets(self):
        """Échos que nos contre-missiles suivent ensemble."""
        return (1 + self.canaux) * SUIVIS[self.suivi]["arrets"]

    # --- Conseils : la même tête pour l'officier et pour l'IA ---------------------------------------
    def menaces(self):
        """[(secondes avant arrivée, salve)] de ce qui vient sur nous ou sur le convoi, de la plus proche à la plus lointaine."""
        r = [(t, s) for s in self.salves if s.camp == "ennemi" and self.vue(s) and (t := s.arrivee(s.but)) is not None]
        return sorted(r, key=lambda e: e[0])

    def vue(self, s):
        """Une salve se voit tant qu'elle brûle ; froide, il faut qu'elle soit proche, ou nos capteurs actifs."""
        portee = 12_000 * self.mesures()["niveau"] * (2 if self.actif else 1) * self._part("capteurs") / ECHELLE
        return s.camp == "nous" and not s.tireur or s.allumee() and not s.furtif or s.distance(self.nous) < portee

    def _conseiller(self, k):
        """(ordre, texte, raison) ou None si rien n'est à changer."""
        if k == "manoeuvre" and self.plusieurs and self._a is self.vise and not self._pile:
            return self._conseiller_a_plusieurs()
        d, (t, passe), m = self.nous.distance(self.cible()), croisement(self.nous, self.cible()), self.menaces()
        proche = next((a for a, s in m if s.but is self.bord), 1e9)
        if k == "manoeuvre":
            portees = [self.arme(x)["portee"] for x in self.montures if x["etat"] >= 300]
            danger = max((self.arme_lui(x)["portee"] for x in self.montures_lui), default=0)
            faible = sum(self.p.modules.values()) < 3500 or self.ennemi > 700
            mode = "balistique" if not t else "approche" if portees and max(portees) > danger and not faible and passe > max(portees) / 2 else "ecart" if passe < danger * 1.5 else "balistique"
            poussee = 0 if mode == "balistique" else 100
            if mode == "balistique" and proche < 600 and self.chaleur < 700:
                mode, poussee = "ecart", 60
            posture = "profil" if proche < 60 else "batteries"
            flanc = max(("infirmerie", "com", "vie"), key=self.p.modules.get)
            voulu = {"mode": mode, "poussee": poussee, "posture": posture, "flanc": flanc}
            if all(v == x for v, x in ((mode, self.cap["mode"]), (poussee, self.cap["poussee"]), (posture, self.posture))) and self.p.modules[self.ordres["flanc"]] >= self.p.modules[flanc] - 200:
                return None
            raison = ("Une salve arrive : offrons-lui la tranche." if posture == "profil" and self.posture != "profil" else
                      f"Nous passerions à {passe:,.0f} km de lui. ".replace(",", " ") + {"ecart": "C'est trop près de ses armes.", "approche": "Nos armes portent plus loin que les siennes.", "balistique": "Inutile de pousser."}[mode] if mode != self.cap["mode"] else "On peut lui rendre nos batteries.")
            return voulu, f"{CAPS[mode]['nom']}, poussée {poussee} %, {POSTURES[posture]['nom']}", raison
        if k == "tir":
            mieux = self._meilleure_cible()
            if mieux is not self.vise and self._refus.get(k, (0, None))[1] != {"viser": mieux.id}:
                return {"viser": mieux.id}, f"viser {self._avec('le', mieux)}", "Il est plus pressant."
            for x in self.montures:
                a = self.arme(x)
                sur = self.vise if not self.plusieurs else self._de_preference(x["contre"]) if x.get("choisie") else self._a_portee(a["portee"])
                contre = sur if sur is not self.vise else None
                emploi = "defense" if proche < 240 and a["defense"] >= 300 else "attaque" if self.nous.distance(sur.piste_lui or sur.eux) < a["portee"] and not sur.piste_lui and self._tirable(sur, bool(x.get("choisie"))) and not self.surchauffe() else "defense" if a["defense"] >= 300 else "cesse"
                ordre = {"monture": x["id"], "emploi": emploi} | ({"contre": contre and contre.id} if self.plusieurs else {})
                if (x["emploi"] != emploi or emploi == "attaque" and self._de_preference(x.get("contre")) is not sur) and x["etat"] >= 300 and self._refus.get(k, (0, None))[1] != ordre:
                    return ordre, f"{a['nom']} {x['id'] + 1} : " + (f"sur {self._avec('le', sur)}" if emploi == "attaque" and self.plusieurs else EMPLOIS[emploi]), "Il est à portée." if emploi == "attaque" else "Des missiles arrivent." if proche < 240 else "Rien à sa portée."
            for a in self._ou_tirer():
                with self._sur(a):
                    avis = self._conseiller_salve()
                if avis:
                    return avis if not self.plusieurs else (avis[0] | ({} if a is self.vise else {"contre": a.id}), f"{avis[1]}, vers {self._avec('le', a)}", avis[2])
            return None
        if k == "defense":
            objets = sum(s.objets for _, s in m)
            par = 2 if objets and self.stocks["antimissiles"] >= 2 * objets + 4 else 1
            if proche < 50 and self.stocks["leurres"] and self.leurres_jusqu < self.instant:
                return {"leurres": True}, "larguer des leurres", f"Impact dans {proche:.0f} secondes."
            if par != self.par_missile:
                return {"par_missile": par}, f"{par} contre-missile{'s' if par > 1 else ''} par écho", "Nous en avons assez." if par == 2 else "Il faut que cela dure."
            return None
        if k == "electronique":
            if (avis := self._conseiller_ondes(m)) and avis[0] != self._refus.get(k, (0, None))[1]:
                return avis
            face = self.inquietants()
            perdu, pres = any(a.piste_lui for a in face), min(self.nous.distance(a.piste_lui or a.eux) for a in face)
            chaud = self.chaleur > 800 and not perdu               # ce qu'un radar chauffe, les armes ne peuvent plus le chauffer
            v = {"actif": (pres < 40_000 or bool(m) or perdu) and not chaud, "brouiller": bool(m) and proche < 200}
            v["piratage"] = "rien" if self.cyber == "aucun" else "proteger" if self.intrusion > 300 or self.cyber == "hacker" else "attaquer"
            if v == {"actif": self.actif, "brouiller": self.brouiller, "piratage": self.ordres["piratage"]}:
                return None
            return v, f"capteurs {'actifs' if v['actif'] else 'passifs'}" + (", brouillage" if v["brouiller"] else "") + (f", {PIRATAGES[v['piratage']]} les liaisons" if v["piratage"] != "rien" else ""), "Nous l'avons perdu : éclairons." if v["actif"] and perdu else "Il sait déjà où nous sommes." if v["actif"] and not self.actif else "Aveuglons ce qui arrive." if v["brouiller"] else "Nous chauffons trop : je coupe le radar." if chaud and self.actif else "Moins de bruit."
        if k == "machines":
            abime = min(self.p.modules, key=self.p.modules.get)
            danger = any(self.nous.distance(a.piste_lui or a.eux) < 1.3 * self.arme_lui(x)["portee"] for a in self.inquietants() for x in a.montures_lui if self.arme_lui(x)["charge"])
            v = {"radiateurs": "rentres" if proche < 25 and self.chaleur < 700 else "sortis", "bouclier": self.bouclier and danger,
                 "reparer": abime if self.p.modules[abime] < 800 else None}
            if all(self.ordres[c] == x for c, x in v.items()):
                return None
            texte = f"radiateurs {'rentrés' if v['radiateurs'] == 'rentres' else 'sortis'}" + (", bouclier levé" if v["bouclier"] else "") + (f", réparer {S.MODULES[abime].lower()}" if v["reparer"] else "")
            return v, texte, "Un impact les arracherait." if v["radiateurs"] == "rentres" else f"{S.MODULES[abime]} à {pct(self.p.modules[abime])}." if v["reparer"] else "Il faut évacuer."
        return self._conseiller_drones(proche, d)

    def _conseiller_salve(self):
        """Ce qu'il faut tirer sur celui dont on parle, et comment ; None s'il n'y a rien à tirer."""
        d, (t, _) = self.nous.distance(self.cible()), croisement(self.nous, self.cible())
        prets = sum(x <= self.instant for x in self.tubes)
        utiles = {c: n for c, n in self.soute.items() if n and MISSILES[c]["degats"] and not MISSILES[c].get("politique")}  # celles-là, le capitaine seul
        if not prets or not utiles or not self._tirable(self._a) or self.piste_lui or self.chaleur > 800 or d > OUVERTURE or (t == 0 and d > 25_000):
            return None
        if not bon_moment(self.nous, self.cible(), self.acc_lui, min(MISSILES[c]["dv"] for c in utiles), self.recharge):
            return None                          # il aurait le temps de se dérober
        attente = [s for s in self.salves if s.camp == "nous" and s.regime == "froid" and s.adv is self._a]
        deja = sum(len(s.vivants) for s in attente)
        besoin = self.defense() + 2
        suffit = self._un_coup_suffit(self._a) and self.plusieurs
        if suffit:                               # inutile de vider les tubes sur un petit engin
            prets = min(prets, besoin - deja - sum(len(s.vivants) for s in self.salves if s.camp == "nous" and not s.tireur and s.adv is self._a and s.regime != "froid"))
            if prets <= 0:
                return None
        charge, reste = {}, prets
        for aide in ("brouilleur", "leurre"):  # un peu de fumée dans chaque salve
            if self.soute.get(aide) and reste > 1:
                charge[aide] = 1
                reste -= 1
        while reste and any(utiles.values()):
            c = max(utiles, key=lambda c: (utiles[c], MISSILES[c]["degats"]))
            charge[c] = charge.get(c, 0) + 1
            utiles[c] -= 1
            reste -= 1
        n = sum(charge.values())
        encore = sum(utiles.values()) >= prets and t > 2 * self.recharge
        if not suffit and n + deja < besoin and encore and len(attente) < 3:
            return {"charge": charge, "regime": "froid"}, f"{_dire(charge)}, à froid", f"Sa défense en arrête {self.defense()} à la fois. Je les garde dehors, pour partir à plus nombreux."
        regime = "sprint" if trop_pres(self.nous, self.cible(), self.acc_lui, min(MISSILES[c]["dv"] for c in charge)) else "croisiere"
        return {"charge": charge, "regime": regime}, f"{_dire(charge)}, {REGIMES[regime]['nom']}" + (f", avec les {deja} qui attendent" if deja else ""), "De si près, il n'aura pas le temps d'esquiver." if regime == "sprint" else "La salve est assez grosse pour déborder sa défense."

    def _conseiller_a_plusieurs(self):
        """La manœuvre se règle sur le plus dangereux, qui n'est pas toujours celui que l'on vise."""
        pire = self._le_plus_dangereux()
        with self._sur(pire):
            avis = self._conseiller("manoeuvre")
        if not avis:
            return None if self._repere() is pire or not self.cap["poussee"] else ({**self.cap, "de": pire.id}, f"manœuvrer par rapport {self._avec('au', pire)}", "C'est de lui que nous passerons le plus près.")
        return {**avis[0], "de": pire.id}, f"{avis[1]}, par rapport {self._avec('au', pire)}", avis[2]

    def _reflechir(self):
        for k in PUPITRES:
            mode = self.modes[k]
            if mode == "ia" and not self.ia_active():
                self.modes[k] = mode = "officier" if self.delegue(k) else "valider"
                self.reflexion[k] = self.instant + 25
                self._noter(f"L'IA ne répond plus. {self._qui(k)} reprend : {PUPITRES[k]['nom'].lower()}.")
            if self.instant == self.prise.get(k):
                self._noter(f"{self._qui(k)} est à son pupitre : {PUPITRES[k]['nom'].lower()}.")
            if mode == "capitaine" or self.vide(k) or self.instant < self.reflexion[k] or self.instant < self.force.get(k, -1):
                continue
            aise = self.aisance(k)
            self.reflexion[k] = self.instant + (1 if mode == "ia" else 4 + (ECHELLE - aise) // 60)
            avis = self._conseiller(k)
            deja = next((p for p in self.propositions if p["pupitre"] == k), None)
            if not avis:
                if deja:
                    self.propositions.remove(deja)
                continue
            ordre, texte, raison = avis
            if mode != "ia" and k == "tir" and "regime" in ordre and self._de("juger", k, self.instant) % 2500 > 1500 + aise:
                ordre = {**ordre, "regime": "sprint"}      # la main tremble : on brûle tout, trop tôt
                texte, raison = f"{_dire(ordre['charge'])}, sprint" + (f", vers {self._avec('le', self._adverse(ordre.get('contre', self.vise.id)))}" if self.plusieurs else ""), "Tirons tout de suite."
            limite, refuse = self._refus.get(k, (-1, None))
            if self.instant < limite and refuse == ordre:
                continue
            if mode == "valider" and ordre.get("emploi") not in ("defense", "cesse"):  # se protéger ne demande pas d'accord
                if deja and deja["ordre"] == ordre:
                    continue
                if deja:
                    self.propositions.remove(deja)
                self._n += 1
                self.propositions.append({"id": self._n, "pupitre": k, "qui": self._qui(k), "texte": texte, "raison": raison, "ordre": ordre, "t": self.instant})
                continue
            try:
                self._appliquer(k, ordre)
            except OrdreInvalide:
                continue
            if k != "tir" or "monture" in ordre:
                self._noter(f"{self._qui(k)} : {texte}.")

    def _qui(self, k):
        if self.modes[k] == "ia" and self.ia_active():
            return "L'IA"
        u = self.postes.get(k)
        return self.p.nom(u) if u and (self.p.capacite(u) > 0 if getattr(self.p, "carriere_reelle", False) else self.p.equipage[u]["sante"] > 0) else "Personne"

    # --- Le temps ------------------------------------------------------------------------------------------
    def distance(self, pas=None):
        return self.nous.distance(self.eux) if hasattr(self, "eux") else super().distance(pas)

    def _tir_ennemi(self):
        """Le croisement par tableaux tire ses salves d'avance ; ici, il tire quand il peut."""

    def _noter(self, texte):
        self.journal.append((getattr(self, "t", 0), texte))

    def _pousser(self, moi, lui, mode, acc, angle=0):
        dx, dy, vx, vy = moi.vers(lui)
        d = hypot(dx, dy) or 1
        if mode == "balistique" or not acc:
            return 0.0, 0.0
        if mode == "cap":
            return acc * cos(radians(angle)), acc * sin(radians(angle))
        if mode == "fuite":
            return -dx / d * acc, -dy / d * acc
        if mode == "freiner":
            v = hypot(vx, vy) or 1
            return vx / v * min(acc, v), vy / v * min(acc, v)
        t = max(1.0, -(dx * vx + dy * vy) / ((vx * vx + vy * vy) or 1))
        zx, zy = dx + vx * t, dy + vy * t       # où il sera au plus près
        z = hypot(zx, zy)
        if z < 1:
            zx, zy, z = -dy, dx, d
        signe = 1 if mode == "approche" else -1
        if mode == "approche":
            acc = min(acc, 2 * z / t / t + z / t / 60)
        return signe * zx / z * acc, signe * zy / z * acc

    def autoriser(self, g):
        """Le capitaine valide g de plus que la limite de l'IA de bord, un par un."""
        self._en_cours()
        if not self.pesee:
            raise OrdreInvalide("Rien à valider ici.")
        self._present()
        try:
            self.pesee.valider(g)
        except ValueError as e:
            raise OrdreInvalide(str(e))
        self._noter(f"Vous autorisez {g} g au-delà de la limite de l'IA de bord." if g else "L'IA de bord reprend sa limite d'accélération.")

    def _present(self):
        if self.pesee and self.pesee.capitaine_absent():
            raise OrdreInvalide("Vous avez perdu connaissance. Vos officiers et l'IA de bord tiennent le vaisseau.")

    def _peser(self, g):
        """Les corps, puis le vaisseau. Vrai si le combat s'arrête là."""
        p, groupes = self.pesee, {}
        for nom, s in p.subir(g, P.PAS):
            if s["rang"] >= 2:
                groupes.setdefault(s["texte"], []).append(nom)
            self.arret |= s["rang"] >= P.INCONSCIENT
            if s["nom"] == "mort":
                for u, q in self.p.equipage.items():
                    if q["nom"] == nom:  # la carrière compte cette mort à part, voir pesee.solder
                        q["sante"] = self.depart["sante"][u] = 0
        for texte, noms in groupes.items():
            self._noter(", ".join(noms[:5]) + (f" et {len(noms) - 5} autres" if len(noms) > 5 else "") + f" : {texte[0].lower() + texte[1:]}")
        if p.capitaine_absent():
            if p.plus:
                p.valider(0)
                self._noter("Vous perdez connaissance. L'IA de bord ramène la poussée à sa limite.")
            for x in list(self.propositions):
                self.valider(x["id"])
        etats = lambda: {m: [t["etat"] for _, t in p.c.vaisseau.tuiles() if est_du_module(t["type"], m)] for m in TUILE_DU_MODULE}
        avant = etats()
        r = p.contraindre(g, P.PAS)
        if not r["abimees"] and not r["arrachees"]:
            return False
        for m, l in etats().items():  # les dégâts sont déjà sur les tuiles : le compte de départ baisse d'autant
            if avant[m]:
                perte = (sum(avant[m]) - sum(l)) // len(avant[m])
                self.p.modules[m], self.depart["modules"][m] = clamp(self.p.modules[m] - perte), self.depart["modules"][m] - perte
        noms = list(dict.fromkeys(TUILES[k]["nom"] for _, k in r["arrachees"]))
        if noms:
            self.arret = True
            self._noter(f"À {g:.1f} g, le vaisseau perd des morceaux : ".replace(".", ",", 1) + ", ".join(noms[:4]).lower() + (f", et {len(noms) - 4} autres" if len(noms) > 4 else "") + ".")
        elif self.instant % 60 == 0:
            self._noter(f"La structure gémit : {len(r['abimees'])} éléments souffrent.")
        if r["rupture"]:
            for u, q in self.p.equipage.items():
                q["sante"] = clamp(q["sante"] - 400 - self._de("rupture", u) % 600)
            self._finir("perdu", "La coque se déchire. Le vaisseau se disloque ; seul le plus gros morceau garde son air.")
        return bool(self.fin)

    def _orienter(self, ax, ay):
        """On ne pousse que dans l'axe : il faut d'abord tourner la coque. Des moteurs de proue assez forts freinent sans se retourner."""
        self.tourne = 0
        if not (ax or ay):
            return ax, ay
        voulu = degrees(atan2(ay, ax))
        ecart = (voulu - self.nez + 180) % 360 - 180
        if not self.demi_tour:
            self.nez = voulu
            return ax, ay
        if self.proue >= .5 and abs(ecart) > 180 - ALIGNE:
            return ax * self.proue, ay * self.proue
        pas = 180 / self.demi_tour
        self.nez = (self.nez + max(-pas, min(pas, ecart))) % 360
        if abs(ecart) <= ALIGNE:
            return ax, ay
        self.tourne = ceil((abs(ecart) - ALIGNE) / pas)
        return 0.0, 0.0

    def avancer(self, secondes=1):
        """Joue le temps. Renvoie les évènements ; s'arrête s'il y en a un qui demande le capitaine."""
        if self.fin:
            raise OrdreInvalide("Le combat est terminé.")
        debut, connus = len(self.journal), {p["id"] for p in self.propositions}
        vues = {s.id for s in self.salves if self.vue(s)}
        for _ in range(secondes):
            self._seconde()
            nouvelles = [p for p in self.propositions if p["id"] not in connus]
            arrivees = [s for s in self.salves if s.camp == "ennemi" and s.id not in vues and self.vue(s)]
            for s in arrivees:
                self._noter(f"Départ de missiles : {s.id}, {self._estime(s)} échos.")
            if self.fin or nouvelles or arrivees or self.arret:
                break
        arret, self.arret = self.arret, False
        return {"journal": self.journal[debut:], "pause": bool(self.fin or arret or [p for p in self.propositions if p["id"] not in connus]) or any(x.startswith("Départ de missiles") for _, x in self.journal[debut:])}

    def _seconde(self):
        self._pas_du_banc()
        self._suivre_liaison()
        self._suivre_ondes()
        self._alimenter_capteurs()
        self._reflechir()
        # Mouvements : seules les poussées changent les élans.
        pousse = min(self.cap["poussee"], 120) * self.p.modules["reacteur"] / ECHELLE / 100
        acc = self.acc * pousse * (1 if self.p.modules["passerelle"] >= 200 else .3)
        if self.pesee:  # l'IA de bord retient les moteurs à la limite, plus ce que le capitaine a validé
            acc = min(acc, self.pesee.permise / 1000)
        elan = self._orienter(*self._pousser(self.nous, self._repere().eux, self.cap["mode"], acc, self.cap["angle"]))
        self.acc_nous = acc = min(acc, hypot(*elan)) if self.demi_tour else acc
        self._mouvement_bord(elan)
        # Le volume, s'il porte le combat, a déjà remplacé acc_nous par la poussée obtenue.
        acc = self.acc_nous
        if self.pesee and self.instant % P.PAS == 0 and self._peser(acc * 1000 / G):
            return
        for a in self.batiments:
            with self._sur(a):
                self._mouvement_lui()
        self._voler_drones()
        self._voler_sosies()
        self._regarder()
        for s in list(self.salves):
            if s.adv in (None, self.vise):           # le cas courant, sans détour
                self._voler_salve(s)
            else:
                with self._sur(s.adv):
                    self._voler_salve(s)
            if self.fin:
                return
        self._defendre()
        self._tirer_montures()
        self._drones_combattent()
        for a in self.presents:
            with self._sur(a):
                self._lui()
        self._chauffer(acc)
        if self.instant % PAS == 0:
            self._toutes_les_deux_minutes()
        self._juger()

    def _mouvement_lui(self):
        if self._a.fin:                              # il ne se bat plus : il court sur son élan
            return self.eux.avancer()
        if self._a.camp == NEUTRE:                   # il suit sa route ; seul son élan le mène
            self.acc_lui = 0
            return self.eux.avancer()
        force = 0 if self.controle >= BROUILLE and self.lui["piratable"] == ECHELLE else self.f["acc"] / 1000 * (.3 + .7 * self.ennemi / ECHELLE)
        if self._a.camp == NOUS and self._a.consigne != "repli":
            avant = self.eux.vx, self.eux.vy
            tenir_place(self.eux, self.nous, *self._a.place, force)
            self.acc_lui = hypot(self.eux.vx - avant[0], self.eux.vy - avant[1])
            return
        if self._a.camp == NOUS:                     # il se retire dos au plus proche
            self.acc_lui = force
            devant = min((a.eux for a in self.vifs), key=self.eux.distance, default=self.nous)
            return self.eux.avancer(*self._pousser(self.eux, devant, "fuite", force))
        self.acc_lui = force if self.cap_lui != "balistique" else force * .3
        self.eux.avancer(*self._pousser(self.eux, self.piste_nous or self.nous, "fuite" if self.ennemi < 500 and self.lui["rupture"] == 0 and self.cap_lui != "balistique" else self.cap_lui, force))

    def _voler_salve(self, s):
        if s.sciemment and s.allumee():              # la flamme se voit, et il voit vers qui elle va
            self._offenser(s.adv)
        cible = self._pour(s)
        if hasattr(s, "memoriser_piste"):
            s.memoriser_piste(cible)
        avant = s.distance(cible)
        s.voler(cible)
        if self._minuterie(s):
            self.salves.remove(s)
            return
        if s.regime == "froid" and s.camp == "nous" and not s.reperee and self.instant % 30 == 0:
            portee = FROID_VU * (1 - s.furtif / 1250) * (2 if self._il_eclaire() else 1)
            s.reperee = s.distance(self.eux) < portee and self._reussit(500, "froid", s.id, self.instant)
        if s.retour:
            return
        if self._arrive(s, cible, avant) and s.distance(cible) > RAYON * 5 + s.eclate and s.zem > RAYON * 5 and s.peut_revenir(cible):
            s.retour = True
            self._noter(f"Salve {s.id} : passée au large, elle se retourne.")
            return
        if self._arrive(s, cible, avant) and (s.regime != "froid" or s.distance(cible) > 2 * ECART):
            self.salves.remove(s)
            self._impact(s)

    def _mouvement_bord(self,elan):
        """Le mouvement historique ; le client 3D fournit le sien par cette interface."""
        self.nous.avancer(*elan)

    def _arrive(self, s, cible, avant):
        d = s.distance(cible)
        dx, dy, vx, vy = s.vers(cible)
        return d <= max(s.eclate, hypot(vx, vy)) or (d > avant and not s.allumee() and dx * vx + dy * vy > 0)

    # --- Défense, des deux côtés ---------------------------------------------------------------------------------
    def _defendre(self):
        t = self.instant
        for c in [c for c in self.contres if c[0] <= t]:
            self.contres.remove(c)
            _, s, camp, chance, i = c
            if s in self.salves:
                self._abattre(s, chance, "contre", i)
        # Nous.
        menaces = [(s.distance(self.nous), s) for s in self.salves if s.camp == "ennemi" and self.vue(s)]
        menaces.sort(key=lambda e: e[0])
        aise = self.aisance("defense") * self.p.modules["com"] // ECHELLE
        canaux = max(1, int(self._arrets()) // (2 if self.posture == "profil" else 1))
        if menaces and self.pret_contre <= t and self.stocks["antimissiles"] > self.reserve_contre:
            for d, s in menaces:
                en_vol = sum(c[1] is s for c in self.contres)
                vise = s.objets * self.par_missile - en_vol
                if d < self.engage and vise > 0:
                    n = min(vise, canaux, self.stocks["antimissiles"] - self.reserve_contre)
                    self._lancer_contres(s, "nous", n, min(850, 380 + aise * 350 // ECHELLE) * self._part("tir") // ECHELLE * (ECHELLE - self.gene()) // ECHELLE * self.pointage // ECHELLE, self.nous)
                    self.stocks["antimissiles"] -= n
                    self.pret_contre = t + CONTRE["cadence"]
                    break
        if menaces and self.rapprochee and self.pret_proche <= t and menaces[0][0] < 2000:
            for i in range(self.rapprochee):
                self._abattre(menaces[0][1], min(800, 250 + aise // 3) * self.pointage // ECHELLE, "proche", i)
            self.pret_proche = t + 4
        if menaces and t % 20 == 0:
            self._drones_interceptent([s for _, s in menaces])
        # Eux, avec les mêmes règles : chacun tire sur ce qui passe à sa portée, même destiné à un autre.
        for a in self.presents:
            with self._sur(a):
                self._se_defendre()

    def _se_defendre(self):
        t = self.instant
        for d, s in sorted(((s.distance(self.eux), s) for s in self._salves_a_arreter()), key=lambda e: e[0]):
            if self.pret_lui <= t and d < CONTRE["portee"] and self.f["contre"] > 0:
                en_vol = sum(c[1] is s for c in self.contres)
                n = min(s.objets * 2 - en_vol, max(1, self.defense() * (1500 - self.sourd) // 1500), self.f["contre"])
                if n > 0:
                    self._lancer_contres(s, "nous" if self._a.camp == NOUS else "ennemi", n, 480 * (1500 - self.sourd) // 1500 * self._de_face(s), self.eux)
                    self.f["contre"] -= n
                    self.pret_lui = t + CONTRE["cadence"] * 2
            if d < 1500 and t % 5 == 0:
                for i in range(self.f["rapprochee"]):
                    self._abattre(s, 400 * self._de_face(s), "proche", i)
            break

    def _de_face(self, s):
        """Part de sa défense qu'une salve trouve devant elle. Il fait face à sa proie : ce qui vient d'ailleurs le prend de côté, ou à revers."""
        if not self._a.proie:                        # il ne regarde personne en particulier
            return 1
        nous, elle = self.eux.vers(self._a.proie), self.eux.vers(s)
        ecart = abs((degrees(atan2(elle[1], elle[0])) - degrees(atan2(nous[1], nous[0])) + 180) % 360 - 180)
        return 1 - .5 * min(1, max(0, ecart - 15) / 105)

    def _lancer_contres(self, s, camp, n, chance, d_ou):
        dx, dy, vx, vy = d_ou.vers(s)
        d = hypot(dx, dy)
        v = -(dx * vx + dy * vy) / d if d else 0
        # Plus il arrive vite, plus il est dur à croiser ; plus il lui reste de réserve, plus il se dérobe.
        chance = chance * (ECHELLE - s.gene) / ECHELLE * min(1, 55 / max(20, v)) * (1 - .25 * min(1, s.reserve / 3.3))
        for i in range(n):
            self.contres.append((self.instant + max(2, round(d / (CONTRE["vitesse"] + max(0, v)))), s, camp, int(chance), f"{self.instant}:{i}" if d_ou is self.nous or not self._a.n else f"{self._a.id}{self.instant}:{i}"))

    def _abattre(self, s, chance, *adresse):
        """Un tir sur un écho de la salve : vrai ou faux, on ne choisit qu'autant qu'on y voit clair."""
        if not s.objets or not self._reussit(int(chance), "abattre", s.id, self.instant, *adresse):
            return
        tri = {1: 0, 2: 400, 3: 1000}[self.mesures()["niveau"]] if s.camp == "ennemi" else 400
        n = self._de("lequel", s.id, self.instant, *adresse)
        if s.vivants and (n % ECHELLE < tri or n // ECHELLE % s.objets < len(s.vivants)):
            s.vivants.pop(n // 7 % len(s.vivants))
        else:
            s.faux = max(0, s.faux - 1)

    def _impact(self, s):
        vrais = [k for k in s.vivants if MISSILES[k]["degats"]]
        vise = self._pour(s)
        touche = self._a if s.camp == "nous" else s.but
        vrai, sig = touche.eux, touche.signature(self)
        elan = hypot(*s.vers(vise)[2:])              # km/s : à cette vitesse, la masse compte autant que la charge
        trouve = self._tete(vrai, vise, sig)
        if trouve < ECHELLE:
            vrais = [k for i, k in enumerate(vrais) if self._reussit(trouve, "tete", s.id, i)]
            if not vrais:
                if vise is self.dupe:
                    self._perdre_sosie(vise, f"pris pour nous par la salve {s.id}, il est détruit")
                else:
                    self._noter(f"Salve {s.id} : elle cherche une cible qui n'est plus là.")
                return
        if s.zem > RAYON * 5 and not s.eclate and s.reserve <= .05 or s.zem > 400:
            self._noter(f"Salve {s.id} : à bout de réserve, elle passe à " + f"{s.distance(vise):,.0f} km.".replace(",", " "))
            return
        if not vrais:
            self._noter(f"Salve {s.id} : rien ne passe.")
            return
        if touche is self.bord:                      # chez nous, un coup arrive sur une salle, ses machines et ses gens
            return self._recevoir(s, vrais, elan, sig)
        sol = self.solution if s.camp == "nous" and not s.tireur else (s.tireur or self._a).pistes[touche].solution
        with self._sur(touche):
            touches = self._frapper_lui(s, vrais, elan, sig, sol)
        if touche.apercu:
            self._noter(f"Salve {s.id} : {_arrivent(vrais)}{f' sur {touche.id}' if self.plusieurs or s.camp != 'nous' else ''}, {touches} au but.")

    def _frapper_lui(self, s, vrais, elan, sig, sol):
        """Des missiles arrivent sur celui dont on parle, d'où qu'ils viennent. sol : ce que valait la visée de qui les guidait."""
        touches = 0
        for i, k in enumerate(k for k in vrais for _ in range(MISSILES[k]["tetes"])):
            m = MISSILES[k]
            guidee = viser(sol) if i < s.guides else 600         # seule, elle n'a que son nez
            chance = s.chance * guidee // ECHELLE * (ECHELLE - self.leurre_lui()) // ECHELLE * self._nez(k, sig) // ECHELLE
            if any(self._reussit(chance, "touche", s.id, i, n) for n in range(m.get("passes", 1))):
                part, choc, _ = self._eclater(m, elan, s.id, i)
                if not part:
                    continue
                touches += 1
                if s.camp == "nous" and not s.tireur:
                    self._notre_coup(s.sciemment)
                self._blesser_lui(_effets(m["famille"], m["degats"] * part * elan_missile(m, choc) / MISSILE, 0, 0, ECHELLE - self._a.gabarit["blindage"], MISSILE))
        return touches

    def _recevoir(self, s, vrais, elan, sig):
        c, o, touches = self.chances()["impact"], self.ordres, 0
        chance = c * (55 if self.posture == "profil" else 100) // 100 * (BROUILLAGES[self.brouillage_mode]["impact"] if self.brouiller else ECHELLE) // ECHELLE * viser(self.solution_lui) // ECHELLE
        for i, k in enumerate(k for k in vrais for _ in range(MISSILES[k]["tetes"])):
            if self._reussit(self.leurre(k), "leurre", s.id, i) or self._drone_leurre(s.id, i):
                continue
            m = MISSILES[k]
            if not any(self._reussit(chance * self._nez(k, sig) // ECHELLE, "impact", s.id, i, n) for n in range(m.get("passes", 1))):
                continue
            part, choc, rayon = self._eclater(m, elan, s.id, i)
            if not part:
                self._noter(f"Salve {s.id} : une charge part trop tard, ses éclats s'éloignent avec elle.")
                continue
            touches += 1
            exposes = sorted(S.MODULES)
            module = o["flanc"] if self._reussit(650, "ou", s.id, i) else exposes[self._de("autre", s.id, i) % len(exposes)]
            self._subir(_effets(m["famille"], m["degats"] * part * elan_missile(m, choc) / MISSILE, 0, 200 if o["bouclier"] else 0, self._paroi(module), MISSILE), module, "Impact", self.lui.get("impact", 200) / 200)
            self._degats_annexes(s.id, i, famille=self._blesse_par(m["famille"], rayon, s.id, i), module=module, part=part)
        self.impacts += touches
        self._noter(f"Salve {s.id} : {_arrivent(vrais)}, {touches} nous touche{'nt' if touches > 1 else ''}." if touches else f"Salve {s.id} : {_arrivent(vrais)}, aucun ne touche.")

    def _paroi(self, module):
        """Ce que la coque épargne à ce module, sur 1000. Ici elle est nue ; combat3d.py lit la vraie."""
        return 0

    def _doublure(self, module):
        """Chance, sur 1000, que la doublure antiéclat des plaques arrête un éclat devant ce module."""
        return 0

    def _eclater(self, m, elan, *a):
        """Où part cette charge, et ce que la cible en reçoit : voir arsenal.eclatement. Une tête nucléaire ou à faisceau ne vise pas le contact."""
        if m["famille"] not in CONTACT:
            return 1.0, elan, 0.0
        tard, tot = FUSEE
        return eclatement(elan, tard + (tot - tard) * (self._de("fusee", *a) % 1000) / 1000)

    def _blesse_par(self, famille, rayon, *a):
        """Au contact, un missile blesse par le souffle que la coque transmet ou par ses éclats ; de plus loin, il ne reste que les éclats."""
        if famille in ("toxique", "contagion"):
            return famille
        return "eclats" if famille == "missile" and (rayon > SALLE / 2 or self._reussit(500, "eclats", *a)) else famille

    def _degats_annexes(self, *a, famille="missile", module=None, part=1.0):
        """famille : ce qui blesse. module : ce qui est touché, et sa paroi. part : ce que le vaisseau a reçu de la charge."""
        o = self.ordres
        if o["radiateurs"] != "rentres" and self._reussit(300 if o["radiateurs"] == "sortis" else 150, "radiateur", *a):
            self.radiateurs = clamp(self.radiateurs - 300)
            self._noter(f"Un radiateur est arraché : évacuation à {pct(self.radiateurs)}.")
        self._toucher_capteur(*a)
        valides = [x for x in self.montures if x["etat"] >= 300]
        if valides and self._reussit(200, "monture", *a):
            x = valides[self._de("laquelle", *a) % len(valides)]
            x["etat"] = clamp(x["etat"] - 500)
            self._noter(f"{self.arme(x)['nom']} {x['id'] + 1} : {pct(x['etat'])}.")
        vivants = self.p.vivants()
        if vivants and self._reussit(350, "blesse", *a) and not self._arreter_eclats(famille, module, *a):
            uid = vivants[self._de("qui", *a) % len(vivants)]
            perce = A.FAMILLES["missile" if famille == "eclats" else famille]["perce"]
            passe = int((ECHELLE - (self._paroi(module) if module else 0) * (ECHELLE - perce) // ECHELLE) * part)     # ce qui reste du coup derrière la paroi
            direct = famille != "impulsion" and self._reussit(PLEIN_FOUET * passe // ECHELLE, "plein_fouet", *a)
            perte = ECHELLE if direct else (150 + self._de("gravite", *a) % 500) * passe // ECHELLE
            self._atteindre_personne(uid, perte, direct, famille)

    def _atteindre_personne(self, uid, perte, direct, famille, *, releve=True):
        """Les exercices ont leurs figurants ; la carrière écrit dans le corps réel."""
        q = self.p.equipage[uid]
        vivants = self.p.vivants()
        q["sante"] = 0 if direct else clamp(q["sante"] - perte)
        if not releve:
            return
        self._atteintes[uid] = famille
        self._noter(f"{self.p.nom(uid)} est touché·e" + (" de plein fouet : mort·e sur le coup." if direct else f" : santé {pct(q['sante'])}." if q["sante"] else " : mort·e."))
        k = next((k for k, u in self.postes.items() if u == uid), None)
        if k and q["sante"] < 300:
            self.prise.pop(k, None)
            self.postes[k] = None
            self.postes = {**self.postes, k: self._armer_pupitres({}).get(k) if len(vivants) > len(PUPITRES) else None}
            libres = [u for u in self.p.vivants() if u not in self.postes.values()]
            self.postes[k] = max(libres, key=lambda u: self.p.efficacite(u, PUPITRES[k]["competence"])) if libres else None
            if self.modes[k] == "officier" and not self.delegue(k):
                self.modes[k] = "valider"          # la relève n'est pas officier : le capitaine reprend la main
            self.reflexion[k] = self.instant + 40
            self._noter(f"{PUPITRES[k]['nom']} : {self._qui(k)} prend la relève.")

    def _arreter_eclats(self, famille, module, *a):
        if famille not in ECLATS or not module or not self._reussit(self._doublure(module), "doublure", *a):
            return False
        self._noter(f"Des éclats restent dans la doublure du blindage ({S.MODULES[module]}).")
        return True

    def _nez(self, k, sig):
        """Ce que la tête chercheuse de ce missile voit de sa cible, sur 1000. Celle qui suit les émissions ne voit pas qui se tait."""
        if k in SERIE:
            return ECHELLE
        return min(ECHELLE, D.chance_impact(MISSILES[k].get("objet", k), sig) * ECHELLE // D.PISTAGE)

    def _blesser_lui(self, e):
        """e : effets d'un coup, voir _effets. Son électronique abîmée le rend sourd et lent, pas mort."""
        if isinstance(e, int):
            e = {"coque": e * self._a.gabarit["blindage"] // ECHELLE}
        self.sourd = clamp(self.sourd + e.get("electronique", 0) * 2)
        self.ennemi = clamp(self.ennemi - sum(e.get(k, 0) for k in ("coque", "modules", "equipage")) - e.get("electronique", 0) // 2)

    def _subir(self, e, module, cause, force=1.0):
        """Un coup chez nous : la coque ou un module, l'électronique, les gens."""
        physique = int((e["coque"] + e["modules"]) * force)
        if physique:
            self._abimer(module, physique, cause)
        if e["electronique"]:
            self._abimer("com", int(e["electronique"] * force), cause)
        vivants = self.p.vivants()
        if e["equipage"] and vivants:
            for uid in vivants:
                self._atteindre_personne(uid, int(e["equipage"] * force) // 3, False, "particules", releve=False)
            self._noter("Le rayonnement traverse la coque : tout le monde en prend sa part.")

    # --- Armes à vue ----------------------------------------------------------------------------------------------------
    def _travers(self, entre=None):
        """Vitesse, en km/s, à laquelle la cible traverse le ciel : ce qu'une tourelle doit suivre."""
        a, b = entre or (self.nous, self.eux)
        dx, dy, vx, vy = a.vers(b)
        return abs(dx * vy - dy * vx) / (hypot(dx, dy) or 1)

    def _rapproche(self, entre=None):
        """Vitesse, en km/s, à laquelle nous venons l'un vers l'autre ; négative quand on s'éloigne."""
        a, b = entre or (self.nous, self.eux)
        dx, dy, vx, vy = a.vers(b)
        return -(dx * vx + dy * vy) / (hypot(dx, dy) or 1)

    def _toucher(self, a, d, acc, aise, gene=0, entre=None):
        """Chance de toucher à cette distance une cible qui accélère de acc km/s². a : voir arsenal.arme."""
        esquive = min(ECHELLE, acc * 1e3 / 30 * ECHELLE)
        return int(A.chance_toucher(a["fiche"], d, self._travers(entre), esquive, gene) * (500 + aise // 2) // ECHELLE)

    def _chance_monture(self, a, d):
        """Pointée avec ce que les capteurs donnent de lui : sans distance, on arrose."""
        return self._toucher(a, d, self.acc_lui, self.aisance("tir")) * self.pointage // ECHELLE * viser(self.solution) // ECHELLE

    def _tirer_montures(self):
        for x in self.montures:
            if x["emploi"] == "cesse" or x["etat"] < 300 or x["pret"] > self.instant:
                continue
            with self._sur(self._de_preference(x.get("contre"))):
                self._tirer_monture(x)

    def _tirer_monture(self, x):
        d, moitie, a = self.distance(), self.posture == "profil", self.arme(x)
        if (moitie and x["id"] % 2) or self.surchauffe():
            return
        if x["emploi"] == "attaque" and d < a["portee"] and not self.piste_lui:
            if not self._tirable(self._a, bool(x.get("choisie"))):      # tenir le doigt tant qu'on ne sait pas
                return
            chance = self._chance_monture(a, d)
            if chance < 60:
                return
            self.tirs += 1
            self._etre_vus(True)
            if self._reussit(chance * self._part("energie_tir") // ECHELLE, "monture", x["id"], self.instant):
                self._notre_coup()
                self._blesser_lui(_effets(a["famille"], a["fiche"]["degats"] * elan_obus(a, self._rapproche()), d / a["portee"], 0, ECHELLE - self._a.gabarit["blindage"], DEGATS))
                self._noter(f"{a['nom']} {x['id'] + 1} touche {a['vise']}{f" {self._avec('du', self._a)}" if self.plusieurs else ""} : {self._etat_lui()}.")
        elif x["emploi"] == "defense" and a["defense"]:
            cible = min((s for s in self.salves if s.camp == "ennemi" and self.vue(s) and s.distance(self.nous) < min(3000, a["portee"])), key=lambda s: s.distance(self.nous), default=None)
            if not cible:
                return
            self._abattre(cible, a["defense"] * (500 + self.aisance("tir") // 2) // ECHELLE * self.pointage // ECHELLE, "monture", x["id"])
        else:
            return
        x["pret"] = self.instant + (a["cadence"] if x["emploi"] == "attaque" else max(3, a["cadence"] // 3))
        self._chaud = getattr(self, "_chaud", 0.0) + a["chaleur"] * a["cadence"] / PAS / (1 if x["emploi"] == "attaque" else 3)

    def _son_missile(self):
        """Ses missiles changent avec ce que la partie a montré : d'abord de série, puis ceux qui cherchent notre point faible."""
        if self.armes == "essaim":
            return "missile_grappe"
        n = self.vision_lui["etape"]
        if self._a.proie is not self.bord:
            return "penetrant" if n < 3 else "missile_multimode"
        return "penetrant" if n < 3 else "missile_silence" if self.actif or self.brouiller else "missile_multimode" if n > 3 else "missile_chaleur"

    def _lui(self):
        moi, proie = self._a, self._a.proie
        repos = 400 + 2 * (100 if self.acc_lui > self.f["acc"] / 2000 else 0)
        self.chaud_lui += (repos - self.chaud_lui) / 300        # ses radiateurs l'y ramènent en cinq minutes
        venue = [a for s in self._salves_contre(moi) if (a := s.arrivee(self.eux))]
        self._leurrer_lui(min(venue, default=1e9))
        if not proie or moi.trompe:
            return
        but = proie.eux                              # nous, ou celui de l'escorte qui le gêne le plus
        d = self.eux.distance(but)
        perdue, sol = self._sa_piste()
        dupe = self.dupe and proie is self.bord
        if perdue and not dupe:  # il ne tire pas sur ce qu'il a perdu
            return
        for i, x in enumerate(self.montures_lui):
            a = self.arme_lui(x)
            if dupe or x["pret"] > self.instant or d >= a["portee"] or not self.ennemi:
                continue
            x["pret"] = self.instant + a["cadence"] * CADENCE_LUI
            self.chaud_lui += 25
            self._tirer_a_vue(a, i, d, proie, sol)
        prets = [i for i, t in enumerate(self.tubes_lui) if t <= self.instant]
        t, _ = croisement(self.eux, but)
        if len(prets) < len(self.tubes_lui) or self.f["missiles"] <= 0 or d > OUVERTURE or (not t and d > 20_000):
            return
        # Des salves pleines, des échos au milieu : ce qu'il a de mieux à faire, et rien qu'il sache de nous en secret.
        vise, acc = perdue or but, proie.acc_lui
        if not bon_moment(self.eux, vise, acc, MISSILES[self._son_missile()]["dv"], self.f["recharge"]):
            return
        n = min(len(prets), self.f["missiles"]) - (self.controle >= BROUILLE)
        if n <= 0:
            return
        self._salves_lui = getattr(self, "_salves_lui", 0) + 1
        leurres = min(1, n // 3)
        charge = {self._son_missile(): n - leurres} | ({"leurre": leurres} if leurres else {})
        if self.armes == "brouilleurs" and n > 2:
            charge["brouilleur"] = 1
        for i in prets:
            self.tubes_lui[i] = self.instant + self.f["recharge"] * (ECHELLE + self.sourd) // ECHELLE
        self.f["missiles"] -= n
        self.chaud_lui += 30 * n
        s = Salve(f"{moi.id}{self._salves_lui}", "nous" if moi.camp == NOUS else "ennemi", self.eux, charge, "sprint" if trop_pres(self.eux, vise, acc, min(MISSILES[c]["dv"] for c in charge)) else "croisiere", SANS_NOUS, 99)
        s.adv = moi
        if moi.camp == NOUS:
            s.adv, s.tireur = proie, moi
        else:
            self._choisir_but(s)
        s.doser(self._pour(s), acc)
        s = self._inscrire_salve(s, self.eux)
        if hasattr(s, "memoriser_piste"):
            s.memoriser_piste(self._pour(s))
        self._voir_tirer(moi, s)
        self._le_revoir()

    def _tirer_a_vue(self, a, i, d, proie, sol):
        """Une arme à vue, de celui dont on parle sur sa proie : la même chance de toucher, que ce soit nous ou un autre."""
        entre = self.eux, proie.eux
        chance = self._toucher(a, d, proie.acc_lui, 500, self.sourd, entre) * viser(sol) // ECHELLE
        if chance < 60 or not self._reussit(chance * proie.tranche // ECHELLE, "lui", i, self.instant):
            return
        coup, part = a["fiche"]["degats"] * elan_obus(a, self._rapproche(entre)), d / a["portee"]
        if proie is self.bord:
            flanc = self.ordres["flanc"]
            e = _effets(a["famille"], coup, part, 200 if self.ordres["bouclier"] else 0, self._paroi(flanc), DEGATS)
            self._subir(e, flanc, a["nom"])
            if e["coque"] + e["modules"]:
                self._degats_annexes("lui", i, self.instant, famille=a["famille"], module=flanc)
            return
        with self._sur(proie):
            self._blesser_lui(_effets(a["famille"], coup, part, 0, ECHELLE - proie.gabarit["blindage"], DEGATS))

    # --- Chaleur, piratage, réparations, fin --------------------------------------------------------------------------------
    def bilan_chaleur(self, ordres=None):
        """(produite, évacuée) en deux minutes, sans compter les tirs."""
        o = ordres or self.ordres
        poussee = self.cap["poussee"] if hasattr(self, "cap") else 0
        return round(90 + 1.1 * poussee + (3 * max(0, poussee - 100)) + 110 * bool(o["bouclier"]) + (self.chaleur_capteurs() if hasattr(self, "appareils") else 0)), \
            {"sortis": 240, "orientes": 170}.get(o["radiateurs"], 0) * self.radiateurs // ECHELLE or 50

    def _chauffer(self, acc):
        produite, evacuee = self.bilan_chaleur()
        avant, self._chaud = self.surchauffe(), getattr(self, "_chaud", 0.0) + (produite - evacuee) / PAS
        entier = int(self._chaud)
        self._chaud -= entier
        self.chaleur = clamp(self.chaleur + entier)
        if self.surchauffe() and not avant:
            self._noter("SURCHAUFFE : tubes et tourelles verrouillés tant que la chaleur ne baisse pas.")
        if self.cap["poussee"] > 100 and self.instant % 60 == 0 and self._reussit(200, "forcer", self.instant):
            self._abimer("reacteur", 60, "Moteurs forcés")

    def _toutes_les_deux_minutes(self):
        self._jouer_drones(self.ordres)
        self._jouer_piratage(*self.bilan_piratage())
        self._harceler()
        uid, module = self.postes.get("machines"), self.ordres["reparer"]
        if module and uid:
            gain = self.p.efficacite(uid, "technique") * 80 // ECHELLE
            self.p.modules[module] = clamp(self.p.modules[module] + gain)
            self._noter(f"{self.p.nom(uid)} répare {S.MODULES[module].lower()} : +{pct(gain)}.")
        self._placer_veilleurs()
        for uid in {u for u in self.postes.values() if u} | {x["qui"] for x in self.appareils if x["marche"] and x["qui"] not in (None, "ia")}:
            self.p.equipage[uid]["fatigue"] = clamp(self.p.equipage[uid]["fatigue"] + 15)

    def _juger(self):
        if not self.p.vivants() or (self.p.modules["reacteur"] == 0 and self.p.modules["passerelle"] == 0):
            return self._finir("perdu", "Le vaisseau ne répond plus.")
        for a in list(self.presents):
            if not a.fin:
                with self._sur(a):
                    self._juger_lui()
        if not self.fin and (self.t >= LIMITE or all(self._au_large(a) for a in self.vifs)) and not any(s.camp == "ennemi" and s.arrivee(s.but) for s in self.salves):
            self._designer(max(self.vifs, key=lambda a: (not a.n, a.ennemi)))       # on retient le meneur, sinon celui qui s'en tire le mieux
            self._finir("croisement", "Les trajectoires s'écartent : vous êtes hors de portée.")

    def _au_large(self, a):
        return self.nous.distance(a.eux) > ECART and not croisement(self.nous, a.eux)[0]

    def _juger_lui(self):
        nom = self._nommer(self._a)
        if self.ennemi == 0:
            self._finir("detruit", f"Le {nom} se disloque.")
        elif self.controle == ECHELLE:
            self._finir("retourne", f"Le {nom} vous obéit : il coupe ses feux et attend vos ordres.")
        elif self.ennemi <= self.lui["rupture"]:
            self._finir("rupture", f"Le {nom}, trop abîmé, {self.lui.get('cede', "coupe ses feux et s'éloigne")}.")

    def jouer(self):
        """Deux minutes d'un coup, sans pause : ce que fait Combat, pour qui joue au clavier."""
        for _ in range(PAS):
            if not self.fin:
                self._seconde()

    # --- Ce que le capitaine voit -------------------------------------------------------------------------------------------------
    def _etat_lui(self):
        n = self.mesures()["niveau"]
        return pct(self.ennemi) if n == 3 else ("intact" if self.ennemi > 850 else "touché" if self.ennemi > 600 else "gravement touché") if n == 2 else "état inconnu"

    def _estime(self, s):
        if s.camp == "nous" and not s.tireur:
            return str(s.objets)
        bas, haut = self._intervalle(s.objets, "objets", s.id)
        return str(bas) if bas == haut else f"{bas} à {haut}"

    def _vue_visee(self, x, a):
        """Qui cette tourelle vise, à quelle distance, et ce qu'elle a de chances de toucher."""
        with self._sur(self._de_preference(x.get("contre"))):
            d = self.nous.distance(self.cible())
            return {"contre": self._a.id if self._a is not self.vise else None, "distance": round(d), "chance": self._chance_monture(a, d) if d < a["portee"] else 0}

    exercice = False                                 # charges inertes, sur une copie du bord : voir exercices.py

    def tableau(self):
        """Tout ce qu'une page montre, et rien que les capteurs ne sachent."""
        lui, su = self.cible(), self._reconnu(self._a)
        t, passe = croisement(self.nous, lui)
        dx, dy, vx, vy = self.nous.vers(lui)
        d = self.nous.distance(lui)
        niveau = self.mesures()["niveau"]
        flou = self.flou_lui() + (0 if niveau == 3 else round(d * self.mesures()["erreur"] / 20_000))
        salves = []
        for s in sorted(self.salves, key=lambda s: s.id):
            if not self.vue(s):
                continue
            sur = s.adv or self.vise
            a = s.arrivee((sur.piste_lui or sur.eux) if s.camp == "nous" else s.but) if s.regime != "froid" else None
            with self._sur(sur):
                guidee = self._tenue(s) if s.camp == "nous" else None
            ami = s.camp == "nous" and not s.tireur
            salves.append({"id": s.id, "camp": "nous" if ami else (s.tireur or s.adv).avis, "x": s.x, "y": s.y, "vx": s.vx, "vy": s.vy, "echos": self._estime(s),
                           "vrais": len(s.vivants) if ami or niveau == 3 else None, "arrivee": a and round(a), "allumee": s.allumee(), "froid": s.regime == "froid", "retour": s.retour, "reperee": s.reperee, "gaz": bool(s.gaz) and ami,
                           "nez": s.nez and round(s.nez), "guidee": guidee, "contre": sur.id if ami else s.but.id if s.but and s.but is not self.bord else None, "detruite": max(0, s.limite - self.instant) if ami and s.limite else None,
                           "distance": round(s.distance(self.nous)), "reserve": round(100 * s.reserve / s.dv) if ami else None,
                           "charge": _dire(s.charge) if ami else "missiles", "vises": sum(c[1] is s for c in self.contres)})
        produite, evacuee = self.bilan_chaleur()
        return {
            "t": self.t, "instant": self.instant, "fin": self.fin, "adversaire": self._nommer(self._a), "adverses": self.vue_adverses(), "convoi": self.vue_convoi(), "journal": self.journal[-80:],
            "nous": {"x": self.nous.x, "y": self.nous.y, "vx": self.nous.vx, "vy": self.nous.vy, "acc": round(min(self.acc * 1e3, self.pesee.permise if self.pesee else 1e9), 2), "cap": self.cap, "posture": self.posture, "flanc": self.ordres["flanc"],
                     "nez": round(self.nez) if self.demi_tour else None, "tourne": self.tourne, "demi_tour": round(self.demi_tour), "proue": round(100 * self.proue)},
            "pesee": self.pesee and self.pesee.vue(self.moteur),
            "lui": {"x": lui.x, "y": lui.y, "vx": lui.vx, "vy": lui.vy, "flou": flou, "etat": "perdu de vue" if self.piste_lui else self._etat_lui(), "perdu": bool(self.piste_lui), "controle": self.controle,
                    "portee": max((self.arme_lui(x)["portee"] for x in self.montures_lui), default=None) if niveau > 1 and su else None, "defense": self.defense() if niveau > 1 and su else None, "texte": self.lui["texte"] if su else "un vaisseau dont nous ne savons pas encore le camp", **self._vue_avis(self._a)},
            "distance": round(d), "vitesse": round(hypot(vx, vy), 1), "cap_lui": round(degrees(atan2(dy, dx))) % 360, "retard": round(d / LUMIERE, 2), "croisement": {"dans": round(t), "distance": round(passe)},
            "salves": salves, "capteurs": self.vue_capteurs(), "regards": self.vue_regards(), "ondes": self.vue_ondes(), "drones": {"g": round(self.g_drones, 1), "liste": self.vue_drones(), "groupes": self.vue_groupes(), "nombre": self.drones, "mission": self.ordres["drones"], "coupee": self.coupee, "conduite": {**self.conduite_ia, "texte": CO.dire(self.conduite_ia)}, "x": self.escadrille.x, "y": self.escadrille.y},
            "soute": [{"cle": k, "nom": MISSILES[k]["nom"], "nombre": n, "texte": MISSILES[k]["texte"], **{c: MISSILES[k][c] for c in ("acc", "dv", "eclate", "degats", "tetes")}} for k, n in self.soute.items()],
            "tubes": [max(0, x - self.instant) for x in self.tubes], "guides": self._guides(), "delai": self.conduite_ia["delai"], "hors_axe": round(self._hors_axe()), "axe": AXE, "orientables": sum(x <= self.instant for x in self.tubes[len(self.tubes) - self.orientables:]),
            "montures": [{**x, "nom": a["nom"], "texte": a["texte"], "vise": a["vise"], "attend": max(0, x["pret"] - self.instant), **self._vue_visee(x, a), "chaleur": round(a["chaleur"]),
                          **{c: a[c] for c in ("portee", "cadence", "degats")}} for x in self.montures for a in [self.arme(x)]], "conduite": A.MEDIATIONS[self.conduite()]["nom"], "pointage": self.pointage, "guidage": self.guidage,
            "defense": {"contres": self.stocks["antimissiles"], "leurres": self.stocks["leurres"], "par_missile": self.par_missile, "engage": self.engage, "reserve": self.reserve_contre,
                        "canaux": int(self._arrets()), "rapprochee": self.rapprochee, "leurres_actifs": max(0, self.leurres_jusqu - self.instant)},
            "electronique": {"actif": self.actif, "brouiller": self.brouiller, "piratage": self.ordres["piratage"], "intrusion": self.intrusion, "possible": self.cyber != "aucun", "cyber": CYBERS[self.cyber]["nom"]},
            "machines": {"chaleur": self.chaleur, "produite": produite, "evacuee": evacuee, "radiateurs": self.ordres["radiateurs"], "arraches": ECHELLE - self.radiateurs, "bouclier": self.ordres["bouclier"], "a_bouclier": self.bouclier, "reparer": self.ordres["reparer"]},
            "modules": [{"cle": k, "nom": n, "etat": self.p.modules[k]} for k, n in S.MODULES.items()], "cargos": [self.cargos, self.escorte],
            "exercice": self.exercice, "pupitres": [{"cle": k, "nom": f["nom"], "qui": self._qui(k), "uid": self.postes.get(k), "mode": self.modes[k], "officier": self.delegue(k), "aisance": self.aisance(k), "ia": self.ia_sait(k), "force": max(0, self.force.get(k, 0) - self.instant), "arrive": max(0, self.prise.get(k, 0) - self.instant)} for k, f in PUPITRES.items()],
            "gens": [{"uid": u, "nom": q["nom"], "metier": q["role"], "valide": q["sante"] > 0, **({} if getattr(self.p, "carriere_reelle", False) else {"sante": q["sante"]})} for u, q in self.p.equipage.items()],
            "propositions": self.propositions, "ia": {"nom": IAS[self.ia]["nom"], "competence": IAS[self.ia]["competence"], "muette": self.ia_muette}, "retour": self.retour() if self.fin else None}


def _effets(famille, points, course, bouclier, blindage, echelle):
    """Un coup au but, en millièmes de vaisseau : {coque, modules, electronique, equipage}. course : part de la portée parcourue."""
    e = A.degats({"famille": famille, "degats": points, "portee": 1}, course, bouclier, blindage)
    return {k: round(n * echelle) for k, n in e.items() if k != "bouclier"}


def _arrivent(vrais):
    return f"{len(vrais)} arrive{'nt' if len(vrais) > 1 else ''}"


def _dire(charge):
    def nom(k, n):
        x = MISSILES[k]["nom"].lower()
        if n < 2 or x.startswith("à"):
            return x
        return x.replace("missile", "missiles", 1) if x.startswith("missile") else x if x.endswith("s") else x + "s"
    return " et ".join(f"{n} {nom(k, n)}" for k, n in charge.items() if n) or "rien"


def choix():
    """Les tables que la page affiche une fois pour toutes."""
    def textes(t):
        return {k: {"nom": v["nom"], "texte": v.get("texte", "")} for k, v in t.items()}
    return {"caps": textes(CAPS), "postures": textes(POSTURES), "regimes": textes(REGIMES), "emplois": EMPLOIS, "modes": MODES, "modules": S.MODULES,
            "drones": {k: m["nom"] for k, m in MISSIONS.items()}, "groupes": list(GROUPES), "piratages": PIRATAGES, "leurres": textes(GENRES_LEURRES)}


def derouler(b, limite=LIMITE + 600):
    """Joue tout le combat sans capitaine : chaque officier décide à son pupitre."""
    b.modes = {k: "officier" if m != "ia" else m for k, m in b.modes.items()}
    while not b.fin and b.t < limite:
        b._seconde()
    if not b.fin:
        b._finir("croisement", "Les trajectoires s'écartent : vous êtes hors de portée.")
    return b
