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
from .arsenal import DEGATS, EJECTION, JET, MISSILE, MISSILES, SERIE, TOURNER, arme, charger, choisir_tourelles, conduite, monture, permis
from .combat import BROUILLE, CYBERS, IAS, MISSIONS, PIRATAGES, Combat
from .escadrille import Escadrille
from .moteur import ECHELLE, OrdreInvalide, clamp, pct
from .regards import Regards, equipement
from .sauvegarde import TUILE_DU_MODULE, est_du_module, tir_muet

LUMIERE = 299_792        # km/s
PAS = 120                # secondes d'un pas du combat par tableaux : ses cadences servent encore ici
DEPART, CROISEMENT, VITESSE = 60_000, 5_000, 25.0    # km, km, km/s
ECART = 30_000           # au-delà, et en s'éloignant, on ne se peut plus rien
LIMITE = 6_000           # secondes
POUSSEE_MAX = 60          # m/s², sans pesee.py pour dire ce que valent les corps et la structure
DEMI_TOUR = 600          # s : un vaisseau sans tuyères finit toujours par tourner, sur ses gyroscopes
ALIGNE = 15              # degrés : en deçà, le débattement des tuyères suffit
POUSSEE_COMBAT = 30      # le régime de combat, rapporté à la poussée de route
RAYON = 0.4              # km : ce qu'un missile rattrape en arrivant
SILENCE = 600             # secondes : ce que tient un ordre de silence, si rien ne le rompt
CADENCE_LUI = 2           # il tire deux fois moins vite que l'arme ne le permet : lui aussi a chaud
LARGAGE = 8              # s : le temps de s'écarter du bord avant d'allumer
AXE = 20                 # degrés : un tube fixe ne tire droit que ce qui passe devant la proue
FROID_VU = 5000          # km : là où l'autre peut remarquer un missile éteint, s'il n'est pas furtif
ATTENTE = 600            # s : ce qu'un missile éteint attend un ordre, la liaison coupée
GARDE = 60               # secondes pendant lesquelles un ordre forcé du capitaine prime sur le pupitre

# part de la réserve brûlée au départ.
REGIMES = {
    "sprint": {"nom": "sprint", "part": 95, "texte": "tout brûler d'un coup : vite sur place, mais plus rien pour corriger. De loin, il se laisse éviter."},
    "croisiere": {"nom": "croisière", "part": 55, "texte": "brûler la moitié, courir sur l'élan, garder le reste pour l'arrivée."},
    "direct": {"nom": "tir direct", "part": 55, "texte": "chauffer dans le tube et partir droit devant, sans largage ni demi-tour. Il faut que la proue le regarde."},
    "froid": {"nom": "à froid", "part": 0, "texte": "sortir sans allumer, dériver sans se montrer, et partir sur ordre ou avec la salve suivante."},
}
EMPLOIS = {"attaque": "sur lui", "defense": "contre les missiles", "cesse": "cesse le feu"}
CONTRE = {"portee": 8000, "vitesse": 40, "cadence": 8}      # contre-missiles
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

# Ce que sont les adversaires de Combat, en vrai. acc : m/s² ; tubes ; recharge : s ; rapprochee : tourelles antimissiles.
FICHES = {
    "chasseur": {"acc": 9, "missiles": 16, "tubes": 4, "recharge": 300, "contre": 14, "canaux": 3, "rapprochee": 1, "montures": ("canon_rail",), "cap": "approche"},
    "corsaire": {"acc": 3, "missiles": 14, "tubes": 3, "recharge": 300, "contre": 12, "canaux": 2, "rapprochee": 1, "montures": ("faisceau_ions",), "cap": "approche"},
    "drones": {"acc": 20, "missiles": 15, "tubes": 4, "recharge": 320, "contre": 6, "canaux": 2, "rapprochee": 1, "montures": ("canon_court",), "cap": "approche"},
    "pirate": {"acc": 2, "missiles": 12, "tubes": 3, "recharge": 340, "contre": 10, "canaux": 2, "rapprochee": 1, "montures": ("canon_court",), "cap": "balistique"},
    "barrage": {"acc": 1, "missiles": 24, "tubes": 6, "recharge": 320, "contre": 20, "canaux": 4, "rapprochee": 2, "montures": ("canon_rail", "canon_rail"), "cap": "balistique"},
}
OUVERTURE = 45_000       # km : il ne tire pas avant
BLINDAGE = {"chasseur": 800, "corsaire": 650, "drones": 900, "pirate": 650, "barrage": 600}  # part des dégâts qui passe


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
    if tir_muet(v["tuiles"]):
        tubes = tourelles = 0
    voulu = armement(d)
    note = (d.get("vie") or {}).get("munitions") or {}
    soute = MU.charge(d.get("vie"), int(note.get("missiles", 0))) or voulu["soute"]
    masse = sum(1 for _ in v["tuiles"])
    siens = MI.propres(d, sues, titres)
    poussee = 20 * n.get("moteur", 0) + 34 * n.get("moteur_plasma", 0)
    return {"tubes": tubes, "montures": choisir_tourelles(tourelles, sues, titres, voulu["tourelles"]), "soute": soute, "sues": sorted(sues), "titres": sorted(titres), "canaux": 2 + 2 * n.get("antimissile", 0) + n.get("capteur", 0) // 2,
            "rapprochee": n.get("antimissile", 0), "charges": [k for k in MISSILES if permis(k, sues, titres) or k in siens],
            "acc": d.get("acceleration") or poussee / max(1, 5 * masse), "vision": equipement(sues, n.get("capteur", 0)), "tolere": d.get("tolere", 34), "translation": d.get("translation", 0),
            "demi_tour": d.get("demi_tour", 0), "proue": d.get("proue", 0), "pesee": d.get("pesee")}


class Mobile:
    """Ce qui a une position et un élan. Rien d'autre ne le fait changer que sa propre poussée."""

    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy

    def avancer(self, ax=0.0, ay=0.0, dt=1):
        self.x += self.vx * dt + ax * dt * dt / 2
        self.y += self.vy * dt + ay * dt * dt / 2
        self.vx += ax * dt
        self.vy += ay * dt

    def vers(self, autre):
        """(dx, dy, dvx, dvy) de l'autre par rapport à soi."""
        return autre.x - self.x, autre.y - self.y, autre.vx - self.vx, autre.vy - self.vy

    def distance(self, autre):
        return hypot(autre.x - self.x, autre.y - self.y)


def croisement(a, b):
    """(secondes, km) du plus proche passage si personne ne pousse ; 0 s'il est passé."""
    dx, dy, vx, vy = a.vers(b)
    v2 = vx * vx + vy * vy
    t = max(0.0, -(dx * vx + dy * vy) / v2) if v2 else 0.0
    return t, hypot(dx + vx * t, dy + vy * t)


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
        moyenne = {c: sum(MISSILES[k][c] * q for k, q in charge.items()) / n for c in ("acc", "dv", "eclate")}
        self.depart, self.dv, self.eclate = min(MISSILES[k]["acc"] for k in charge), min(MISSILES[k]["dv"] for k in charge), moyenne["eclate"]
        self.ejection = min(MISSILES[k].get("ejection", EJECTION) for k in charge)
        self.reserve = self.dv
        self.bruler = self.dv * REGIMES[regime]["part"] / 100
        self.vivants = [k for k, q in charge.items() if MISSILES[k]["tetes"] for _ in range(q)]
        self.faux = sum(MISSILES[k].get("faux", 0) * q for k, q in charge.items())
        self.gene = min(500, sum(MISSILES[k].get("gene", 0) * q for k, q in charge.items()))
        self.furtif = max((MISSILES[k].get("furtif", 0) for k in self.vivants), default=0)
        self.zem = 0.0

    @property
    def objets(self):
        return len(self.vivants) + self.faux

    @property
    def acc(self):
        """La même poussée porte une masse qui fond avec ses ergols : plus il a brûlé, plus il accélère."""
        return self.depart * exp((self.dv - self.reserve) / self.ejection)

    def allumee(self):
        return self.bruler > 0.01 or self.retour

    def allumer(self, regime):
        self.regime, self.attend = regime, 0
        self.bruler = min(self.reserve, self.dv * REGIMES[regime]["part"] / 100)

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


class Bataille(Regards, Escadrille, Combat):
    """Un combat joué seconde par seconde. Les ordres simples de Combat (flanc, radiateurs, drones…) y gardent leur sens."""

    def __init__(self, partie, techno="fusion", ia="militaire", adversaire="chasseur", cyber="aucun", bord=None, noms=None, **options):
        """bord : voir armes_du_bord. noms : {poste: nom} des officiers nommés."""
        super().__init__(partie, techno, ia, adversaire, cyber, **options)
        bord = bord or {"tubes": 5, "montures": ["laser_lourd"] * max(1, self.tourelles), "canaux": 4, "rapprochee": 1, "charges": ["penetrant", "leurre"], "acc": .1}
        self.t, self.journal, self.vols = 0, [], []
        f = FICHES[adversaire]
        self.f = {**f, "tubes": f["tubes"] + self.renfort, "missiles": f["missiles"] + 4 * self.renfort, "contre": f["contre"] + 4 * self.renfort,
                  "canaux": f["canaux"] + self.renfort // 2}
        cote = 1 if self._de("cote") % 2 else -1
        passe = CROISEMENT * (600 + self._de("passe") % 800) / 1000
        v = VITESSE * (850 + self._de("vitesse") % 300) / 1000
        self.nous = Mobile(0.0, 0.0, v * .5, 0.0)
        self.eux = Mobile(sqrt(DEPART ** 2 - passe ** 2), passe * cote, -v * .5, 0.0)
        self.pesee = bord.get("pesee")               # les corps et la structure sous l'accélération, voir pesee.py
        self.moteur = bord["acc"] * POUSSEE_COMBAT * self._part("poussee", "manoeuvre") / ECHELLE      # m/s² : ce que les machines savent donner
        self.acc = max(.5, self.moteur if self.pesee else min(bord.get("tolere", 34), POUSSEE_MAX, self.moteur)) / 1000    # km/s²
        self.arret = False                           # quelqu'un vient de tomber : on rend la main au capitaine
        self.cote = bord.get("translation", 0) / 1000   # ce que les tuyères ajoutent pour s'écarter d'un tir, moteurs coupés ou non
        self.demi_tour, self.proue = min(DEMI_TOUR, bord.get("demi_tour", 0)), min(1, bord.get("proue", 0))   # secondes pour présenter la poupe à l'avant ; part de la poussée que donnent les moteurs de proue
        self.nez = 0.0                               # degrés : où pointe la proue
        self.tourne = 0                              # secondes avant de pouvoir pousser dans la direction voulue
        self.cap = {"mode": "balistique", "poussee": 0, "angle": 0}
        self.cap_lui = f["cap"]
        self.posture = "batteries"
        self.soute = charger(self.stocks["missiles"], bord["charges"], bord.get("soute"))
        self.tubes = [0] * bord["tubes"]             # seconde où chaque tube sera prêt
        self.tubes_lui = [self._de("tube", i) % 60 for i in range(self.f["tubes"])]
        self.recharge = 90
        self.canaux, self.rapprochee = bord["canaux"], bord["rapprochee"]
        self.sues, self.titres = frozenset(bord.get("sues", ())), tuple(bord.get("titres", ()))
        self.montures = [{"id": i, "type": k, "emploi": "cesse", "pret": 0, "etat": ECHELLE, "monture": monture(k, self.sues)} for i, k in enumerate(bord["montures"])]
        self.sourd = 0                               # ce que son électronique a perdu, sur 1000
        self.montures_lui = [{"type": k, "pret": 0} for k in f["montures"]]
        if self.armes == "faisceaux":
            self.montures_lui.append({"type": "laser_lourd", "pret": 0})
        self.acc_lui = self.f["acc"] / 1000
        self.salves, self.contres = [], []           # contres : (seconde d'arrivée, salve, camp, chance)
        self.par_missile, self.engage, self.reserve_contre = 1, CONTRE["portee"], 0
        self.leurres_jusqu = -1
        self.pret_contre = self.pret_lui = self.pret_proche = 0
        self.actif = False                           # capteurs actifs : on voit mieux, et l'on est vu
        self.brouiller = False
        self.escadrille = Mobile(0.0, 0.0, v * .5, 0.0)
        self.eclaire = False
        self._ouvrir_les_yeux(bord)
        self._armer_flotte(bord)
        self.force = {}                              # {pupitre: seconde jusqu'à laquelle l'ordre du capitaine prime}
        self.propositions, self._n, self._refus = [], 0, {}
        self.reflexion = {k: 5 + i for i, k in enumerate(PUPITRES)}
        self.nommes = None if noms is None else set(noms.values())   # les officiers ; None : on n'en sait rien, chacun décide
        self.postes = self._armer_pupitres(noms or {})
        self.modes = {k: m if m != "officier" or self.delegue(k) else "ia" if self.ia_sait(k) else "valider" for k, m in DEFAUT.items()}
        self._tirees = 0
        self.conduite_ia = {"mode": "proteger", "epargner": True, "delai": CO.DELAI, **(bord.get("conduite") or {})}
        self.coupee = False                          # la liaison avec les drones ; coupée, ils suivent leur conduite
        self.passes = {}                             # points de vie des réparations entamées
        self._noter("Branle-bas. Chacun gagne son poste : " + ", ".join(f"{PUPITRES[k]['nom'].lower()}, {self.p.nom(u)}" for k, u in self.postes.items() if u) + ".")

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
        for x in {k, ancien} & set(PUPITRES):
            if self.modes[x] == "officier" and not self.delegue(x):
                self.modes[x] = "valider"
        self.reflexion[k] = self.t + 30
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
        self.reflexion[k] = self.t + 2
        self.propositions = [p for p in self.propositions if p["pupitre"] != k]

    def _en_cours(self):
        if self.fin:
            raise OrdreInvalide("Le combat est terminé.")

    # --- Ordres du capitaine : ils priment --------------------------------------------------------
    def forcer(self, pupitre, ordre):
        """Un ordre direct du capitaine. L'officier s'y tient une minute avant de reprendre la main."""
        self._en_cours()
        self._present()
        self._appliquer(pupitre, ordre)
        self.force[pupitre] = self.t + (SILENCE if "silence" in ordre else GARDE)
        self.propositions = [p for p in self.propositions if p["pupitre"] != pupitre]

    def valider(self, id_):
        p = self._trouver(id_)
        self.propositions.remove(p)
        self._appliquer(p["pupitre"], p["ordre"])

    def refuser(self, id_):
        p = self._trouver(id_)
        self.propositions.remove(p)
        self._refus[p["pupitre"]] = (self.t + 120, p["ordre"])
        self.reflexion[p["pupitre"]] = self.t + 20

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
        permis = {"manoeuvre": {"mode", "poussee", "angle", "posture", "flanc"}, "tir": {"charge", "regime", "monture", "emploi", "allumer", "salve", "ecarter", "delai"},
                  "defense": {"par_missile", "engage", "leurres", "reserve", "monture", "emploi"}, "electronique": {"actif", "brouiller", "piratage"},
                  "machines": {"radiateurs", "bouclier", "reparer", "silence"}, "drones": {"drones"}}[pupitre]
        if set(o) - permis:
            raise OrdreInvalide("Ce pupitre ne commande pas cela.")
        if pupitre == "manoeuvre":
            mode = parmi("mode", CAPS) if "mode" in o else self.cap["mode"]
            poussee = entier("poussee", 0, 120) if "poussee" in o else self.cap["poussee"]
            angle = entier("angle", 0, 359) if "angle" in o else self.cap["angle"]
            posture = parmi("posture", POSTURES) if "posture" in o else self.posture
            flanc = parmi("flanc", S.MODULES) if "flanc" in o else self.ordres["flanc"]
            self.cap = {"mode": mode, "poussee": 0 if mode == "balistique" else poussee, "angle": angle}
            self.posture, self.ordres["flanc"] = posture, flanc
        elif "monture" in o:
            i = entier("monture", 0, len(self.montures) - 1)
            self.montures[i]["emploi"] = parmi("emploi", EMPLOIS)
        elif pupitre == "tir" and "delai" in o:
            self.conduite_ia["delai"] = entier("delai", *CO.DELAIS)
        elif pupitre == "tir" and "salve" in o:
            s = next((s for s in self.salves if s.camp == "nous" and s.id == o["salve"] and s.regime == "froid"), None)
            if not s:
                raise OrdreInvalide("Cette salve n'attend pas d'ordre.")
            if not self._tenue(s):
                raise OrdreInvalide("La liaison est coupée : elle ne vous entend plus.")
            if "ecarter" in o:
                cote = parmi("ecarter", ("gauche", "droite"))
                if not s.gaz:
                    raise OrdreInvalide("Ses jets de gaz froid sont vides.")
                s.ecarter(self.cible(), 1 if cote == "gauche" else -1)
                self._noter(f"Salve {s.id} : un souffle de gaz froid, elle dérive par la {cote}.")
            else:
                s.allumer("croisiere")
                self._noter(f"Salve {s.id} : allumée de là où elle est.")
        elif pupitre == "tir" and o.get("allumer"):
            if not any(s.camp == "nous" and s.regime == "froid" for s in self.salves):
                raise OrdreInvalide("Aucune salve n'attend.")
            self._allumer(None)
        elif pupitre == "tir":
            self._tirer(o)
        elif pupitre == "defense":
            par, eng = entier("par_missile", 1, 3) if "par_missile" in o else self.par_missile, entier("engage", 500, CONTRE["portee"]) if "engage" in o else self.engage
            res = entier("reserve", 0, 200) if "reserve" in o else self.reserve_contre
            if o.get("leurres"):
                if not self.stocks["leurres"]:
                    raise OrdreInvalide("Il n'y a plus de leurres.")
                self.stocks["leurres"] -= 1
                self.leurres_jusqu = self.t + self.duree_leurres()
                self._noter(f"Leurres largués : pendant {self.duree_leurres() // 60} minute{'s' if self.duree_leurres() >= 120 else ' et demie'}, nous sommes plusieurs.")
            self.par_missile, self.engage, self.reserve_contre = par, eng, res
        elif pupitre == "electronique":
            if "piratage" in o:
                if parmi("piratage", PIRATAGES) != "rien" and self.cyber == "aucun":
                    raise OrdreInvalide("Il faut un hacker à bord.")
                self.ordres["piratage"] = o["piratage"]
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
            if (self.coupee or o["drones"] != "bord") and not self.liaison():
                raise OrdreInvalide("La liaison est coupée : les drones ne vous entendent plus.")
            self.ordonner("drones", o["drones"])

    def _faire_silence(self):
        """Tout ce qui nous trahit, coupé d'un seul mot. La chaleur, elle, reste à bord."""
        self.cap = {**self.cap, "mode": "balistique", "poussee": 0}
        self.posture, self.actif, self.brouiller, self.ordres["bouclier"] = "profil", False, False, False
        self.ordres["radiateurs"] = "rentres"
        for k in ("manoeuvre", "electronique", "machines"):
            self.force[k] = self.t + SILENCE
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
        nb, prets = sum(charge.values()), [i for i, t in enumerate(self.tubes) if t <= self.t]
        if nb > len(prets):
            raise OrdreInvalide(f"{len(prets)} tubes prêts sur {len(self.tubes)}.")
        if regime == "direct" and self._hors_axe() > AXE:
            raise OrdreInvalide(f"Les tubes sont fixes, et il est à {self._hors_axe():.0f} degrés de la proue. Tournez le vaisseau, ou larguez.")
        for i in prets[:nb]:
            self.tubes[i] = self.t + self.recharge
        for k, n in charge.items():
            self.soute[k] -= n
        self.stocks["missiles"] = sum(self.soute.values())
        self._tirees += 1
        self.tirs += 1
        self.chaleur = clamp(self.chaleur + (40 if regime == "direct" else 25) * nb)      # chauffé dans le tube, il nous en laisse une part
        s = Salve(f"V{self._tirees}", "nous", self.nous, charge, regime, self.chances()["missile"], self._guides(), self.nez)
        self.salves.append(s)
        self._noter(f"Salve {s.id} : {nb} missile{'s' if nb > 1 else ''}, {REGIMES[regime]['nom']}.")
        if regime != "froid":
            self._allumer(s)
            self._etre_vus()  # un départ de missiles se voit de partout

    def _hors_axe(self):
        """Degrés entre la proue et la cible."""
        dx, dy, _, _ = self.nous.vers(self.cible())
        return abs((degrees(atan2(dy, dx)) - self.nez + 180) % 360 - 180)

    def _tenue(self, s):
        """Quelqu'un guide-t-il encore cette salve ? Sinon sa minuterie court."""
        if s.camp == "nous":
            return not self.piste_lui and self.p.modules["com"] >= 200 and bool(self.pointage)
        return not self.piste_nous and self.ennemi > 0

    def _minuterie(self, s):
        """Un missile que plus personne ne guide ne reste pas dans le ciel. Vrai s'il vient de se détruire."""
        if self._tenue(s):
            a = s.arrivee(self._pour(s)) if s.regime != "froid" else None
            s.limite = self.t + round(a) + self.conduite_ia["delai"] if a is not None else self.t + ATTENTE if s.regime == "froid" or s.retour else s.limite
        elif s.limite is None:
            s.limite = self.t + ATTENTE
        if s.limite is None or self.t <= s.limite:
            return False
        if self.vue(s):
            self._noter(f"Salve {s.id} : plus personne ne la guide, elle se détruit.")
        return True

    def _allumer(self, avec):
        """Les salves qui attendaient à froid partent, réglées pour arriver avec la plus lente."""
        attente = [s for s in self.salves if s.camp == "nous" and s.regime == "froid" and (s.gaz or not avec)]     # celle qu'on a postée à l'écart attend son propre ordre
        if not attente:
            return
        base = avec or attente.pop()
        if not avec:
            base.allumer("croisiere")
        for s in [s for s in attente if s.distance(base) > 300 or not s.gaz]:   # postée ailleurs : elle part de là où elle est
            s.allumer(base.regime if base.regime != "direct" else "croisiere")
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

    def _guides(self):
        """Missiles que nous guidons ensemble. Au-delà, ils volent seuls."""
        n = 4 + 2 * self.canaux
        return n // 2 if self.posture == "profil" else n

    # --- Conseils : la même tête pour l'officier et pour l'IA ---------------------------------------
    def menaces(self):
        """[(secondes avant arrivée, salve)] de ce qui vient sur nous, de la plus proche à la plus lointaine."""
        r = [(t, s) for s in self.salves if s.camp == "ennemi" and self.vue(s) and (t := s.arrivee(self.nous)) is not None]
        return sorted(r, key=lambda e: e[0])

    def vue(self, s):
        """Une salve se voit tant qu'elle brûle ; froide, il faut qu'elle soit proche, ou nos capteurs actifs."""
        portee = 12_000 * self.mesures()["niveau"] * (2 if self.actif else 1) * self._part("capteurs") / ECHELLE
        return s.camp == "nous" or s.allumee() and not s.furtif or s.distance(self.nous) < portee

    def _conseiller(self, k):
        """(ordre, texte, raison) ou None si rien n'est à changer."""
        d, (t, passe), m = self.nous.distance(self.cible()), croisement(self.nous, self.cible()), self.menaces()
        proche = m[0][0] if m else 1e9
        if k == "manoeuvre":
            portees = [self.arme(x)["portee"] for x in self.montures if x["etat"] >= 300]
            danger = max(self.arme_lui(x)["portee"] for x in self.montures_lui)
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
            for x in self.montures:
                a = self.arme(x)
                emploi = "defense" if proche < 240 and a["defense"] >= 300 else "attaque" if d < a["portee"] and not self.piste_lui and not self.surchauffe() else "defense" if a["defense"] >= 300 else "cesse"
                ordre = {"monture": x["id"], "emploi": emploi}
                if x["emploi"] != emploi and x["etat"] >= 300 and self._refus.get(k, (0, None))[1] != ordre:
                    return ordre, f"{a['nom']} {x['id'] + 1} : {EMPLOIS[emploi]}", "Il est à portée." if emploi == "attaque" else "Des missiles arrivent." if proche < 240 else "Rien à sa portée."
            prets = sum(x <= self.t for x in self.tubes)
            utiles = {c: n for c, n in self.soute.items() if n and MISSILES[c]["degats"] and not MISSILES[c].get("politique")}  # celles-là, le capitaine seul
            if not prets or not utiles or self.piste_lui or self.chaleur > 800 or d > OUVERTURE or (t == 0 and d > 25_000):
                return None
            attente = [s for s in self.salves if s.camp == "nous" and s.regime == "froid"]
            deja = sum(len(s.vivants) for s in attente)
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
            besoin = self.defense() + 2
            encore = sum(utiles.values()) >= prets and t > 2 * self.recharge
            if n + deja < besoin and encore and len(attente) < 3:
                return {"charge": charge, "regime": "froid"}, f"{_dire(charge)}, à froid", f"Sa défense en arrête {self.defense()} à la fois. Je les garde dehors, pour partir à plus nombreux."
            regime = "sprint" if d < 12_000 else "croisiere"
            return {"charge": charge, "regime": regime}, f"{_dire(charge)}, {REGIMES[regime]['nom']}" + (f", avec les {deja} qui attendent" if deja else ""), "De si près, il n'aura pas le temps d'esquiver." if regime == "sprint" else "La salve est assez grosse pour déborder sa défense."
        if k == "defense":
            objets = sum(s.objets for _, s in m)
            par = 2 if objets and self.stocks["antimissiles"] >= 2 * objets + 4 else 1
            if proche < 50 and self.stocks["leurres"] and self.leurres_jusqu < self.t:
                return {"leurres": True}, "larguer des leurres", f"Impact dans {proche:.0f} secondes."
            if par != self.par_missile:
                return {"par_missile": par}, f"{par} contre-missile{'s' if par > 1 else ''} par écho", "Nous en avons assez." if par == 2 else "Il faut que cela dure."
            return None
        if k == "electronique":
            v = {"actif": d < 40_000 or bool(m) or bool(self.piste_lui), "brouiller": bool(m) and proche < 200}
            v["piratage"] = "rien" if self.cyber == "aucun" else "proteger" if self.intrusion > 300 or self.cyber == "hacker" else "attaquer"
            if v == {"actif": self.actif, "brouiller": self.brouiller, "piratage": self.ordres["piratage"]}:
                return None
            return v, f"capteurs {'actifs' if v['actif'] else 'passifs'}" + (", brouillage" if v["brouiller"] else "") + (f", {PIRATAGES[v['piratage']]} les liaisons" if v["piratage"] != "rien" else ""), "Nous l'avons perdu : éclairons." if v["actif"] and self.piste_lui else "Il sait déjà où nous sommes." if v["actif"] and not self.actif else "Aveuglons ce qui arrive." if v["brouiller"] else "Moins de bruit."
        if k == "machines":
            abime = min(self.p.modules, key=self.p.modules.get)
            lui = max((self.arme_lui(x)["portee"] for x in self.montures_lui if self.arme_lui(x)["charge"]), default=0)
            v = {"radiateurs": "rentres" if proche < 25 and self.chaleur < 700 else "sortis", "bouclier": self.bouclier and bool(lui) and d < lui * 1.3,
                 "reparer": abime if self.p.modules[abime] < 800 else None}
            if all(self.ordres[c] == x for c, x in v.items()):
                return None
            texte = f"radiateurs {'rentrés' if v['radiateurs'] == 'rentres' else 'sortis'}" + (", bouclier levé" if v["bouclier"] else "") + (f", réparer {S.MODULES[abime].lower()}" if v["reparer"] else "")
            return v, texte, "Un impact les arracherait." if v["radiateurs"] == "rentres" else f"{S.MODULES[abime]} à {pct(self.p.modules[abime])}." if v["reparer"] else "Il faut évacuer."
        mission = "bord" if not self.drones or self.intrusion > 700 else "interception" if proche < 500 else "eclairage" if d > 25_000 else "attaque"
        if self._construite and mission != "bord":  # de vrais tireurs : on ne les sort que pour s'en servir
            mission = "attaque" if any(self._armes) and d < 14_000 else "eclairage" if d > 25_000 and not any(self._armes) else mission if mission == "interception" else "bord"
        if mission == self.ordres["drones"]:
            return None
        return {"drones": mission}, f"drones : {MISSIONS[mission]['nom']}", {"bord": ("Leur liaison cède." if self.intrusion > 700 else "Il est trop loin pour eux.") if self.drones else "Il n'y en a plus.", "interception": "Des missiles arrivent.", "eclairage": "Allons voir de plus près.", "attaque": "Occupons sa défense."}[mission]

    def _reflechir(self):
        for k in PUPITRES:
            mode = self.modes[k]
            if mode == "ia" and not self.ia_active():
                self.modes[k] = mode = "officier" if self.delegue(k) else "valider"
                self.reflexion[k] = self.t + 25
                self._noter(f"L'IA ne répond plus. {self._qui(k)} reprend : {PUPITRES[k]['nom'].lower()}.")
            if mode == "capitaine" or self.t < self.reflexion[k] or self.t < self.force.get(k, -1):
                continue
            aise = self.aisance(k)
            self.reflexion[k] = self.t + (1 if mode == "ia" else 4 + (ECHELLE - aise) // 60)
            avis = self._conseiller(k)
            deja = next((p for p in self.propositions if p["pupitre"] == k), None)
            if not avis:
                if deja:
                    self.propositions.remove(deja)
                continue
            ordre, texte, raison = avis
            if mode != "ia" and k == "tir" and "regime" in ordre and self._de("juger", k, self.t) % 2500 > 1500 + aise:
                ordre = {**ordre, "regime": "sprint"}      # la main tremble : on brûle tout, trop tôt
                texte, raison = f"{_dire(ordre['charge'])}, sprint", "Tirons tout de suite."
            limite, refuse = self._refus.get(k, (-1, None))
            if self.t < limite and refuse == ordre:
                continue
            if mode == "valider" and ordre.get("emploi") not in ("defense", "cesse"):  # se protéger ne demande pas d'accord
                if deja and deja["ordre"] == ordre:
                    continue
                if deja:
                    self.propositions.remove(deja)
                self._n += 1
                self.propositions.append({"id": self._n, "pupitre": k, "qui": self._qui(k), "texte": texte, "raison": raison, "ordre": ordre, "t": self.t})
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
        return self.p.nom(u) if u and self.p.equipage[u]["sante"] > 0 else "Personne"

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
        elif self.t % 60 == 0:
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
        self.t += 1
        self.pas = self.t // PAS
        self._suivre_liaison()
        self._reflechir()
        # Mouvements : seules les poussées changent les élans.
        pousse = min(self.cap["poussee"], 120) * self.p.modules["reacteur"] / ECHELLE / 100
        acc = self.acc * pousse * (1 if self.p.modules["passerelle"] >= 200 else .3)
        if self.pesee:  # l'IA de bord retient les moteurs à la limite, plus ce que le capitaine a validé
            acc = min(acc, self.pesee.permise / 1000)
        elan = self._orienter(*self._pousser(self.nous, self.eux, self.cap["mode"], acc, self.cap["angle"]))
        self.acc_nous = acc = min(acc, hypot(*elan)) if self.demi_tour else acc
        self._mouvement_bord(elan)
        # Le volume, s'il porte le combat, a déjà remplacé acc_nous par la poussée obtenue.
        acc = self.acc_nous
        if self.pesee and self.t % P.PAS == 0 and self._peser(acc * 1000 / G):
            return
        force = 0 if self.controle >= BROUILLE and self.lui["piratable"] == ECHELLE else self.f["acc"] / 1000 * (.3 + .7 * self.ennemi / ECHELLE)
        self.acc_lui = force if self.cap_lui != "balistique" else force * .3
        self.eux.avancer(*self._pousser(self.eux, self.piste_nous or self.nous, "fuite" if self.ennemi < 500 and self.lui["rupture"] == 0 and self.cap_lui != "balistique" else self.cap_lui, force))
        self._voler_drones()
        self._regarder()
        for s in list(self.salves):
            cible = self._pour(s)
            avant = s.distance(cible)
            s.voler(cible)
            if self._minuterie(s):
                self.salves.remove(s)
                continue
            if s.regime == "froid" and s.camp == "nous" and not s.reperee and self.t % 30 == 0:
                portee = FROID_VU * (1 - s.furtif / 1250) * (2 if self._il_eclaire() else 1)
                s.reperee = s.distance(self.eux) < portee and self._reussit(500, "froid", s.id, self.t)
            if s.retour:
                continue
            if self._arrive(s, cible, avant) and s.distance(cible) > RAYON * 5 + s.eclate and s.zem > RAYON * 5 and s.peut_revenir(cible):
                s.retour = True
                self._noter(f"Salve {s.id} : passée au large, elle se retourne.")
                continue
            if self._arrive(s, cible, avant) and (s.regime != "froid" or s.distance(cible) > 2 * ECART):
                self.salves.remove(s)
                self._impact(s)
                if self.fin:
                    return
        self._defendre()
        self._tirer_montures()
        self._drones_combattent()
        self._lui()
        self._chauffer(acc)
        if self.t % PAS == 0:
            self._toutes_les_deux_minutes()
        self._juger()

    def _mouvement_bord(self,elan):
        """Le mouvement historique ; le client 3D fournit le sien par cette interface."""
        self.nous.avancer(*elan)

    def _arrive(self, s, cible, avant):
        d = s.distance(cible)
        dx, dy, vx, vy = s.vers(cible)
        return d <= max(s.eclate, hypot(vx, vy)) or (d > avant and not s.allumee() and dx * vx + dy * vy > 0)

    def _voler_drones(self):
        e, m = self.escadrille, self.ordres["drones"]
        if m == "bord" or not self.drones:
            e.x, e.y, e.vx, e.vy = self.nous.x, self.nous.y, self.nous.vx, self.nous.vy
            self.eclaire = False
            self._secouer_drones(0)
            return
        k = {"eclairage": .6, "attaque": 1.0}.get(m, .04)
        bx, by = self.nous.x + (self.eux.x - self.nous.x) * k, self.nous.y + (self.eux.y - self.nous.y) * k
        bvx, bvy = self.nous.vx + (self.eux.vx - self.nous.vx) * k, self.nous.vy + (self.eux.vy - self.nous.vy) * k
        dx, dy = bx - e.x, by - e.y
        d, a = hypot(dx, dy) or 1, self.poussee_drones()
        v = sqrt(a * d)                       # s'arrêter à temps : la moitié de la course pour freiner
        wx, wy = bvx + dx / d * v - e.vx, bvy + dy / d * v - e.vy
        w = hypot(wx, wy) or 1
        e.avancer(wx / w * min(a, w), wy / w * min(a, w))
        self._secouer_drones(min(a, w) * 1000 / 9.81)
        self.eclaire = m == "eclairage" and self.drones > 0 and e.distance(self.eux) < 30_000

    # --- Défense, des deux côtés ---------------------------------------------------------------------------------
    def _defendre(self):
        t = self.t
        for c in [c for c in self.contres if c[0] <= t]:
            self.contres.remove(c)
            _, s, camp, chance, i = c
            if s in self.salves:
                self._abattre(s, chance, "contre", i)
        # Nous.
        menaces = [(s.distance(self.nous), s) for s in self.salves if s.camp == "ennemi" and self.vue(s)]
        menaces.sort(key=lambda e: e[0])
        aise = self.aisance("defense") * self.p.modules["com"] // ECHELLE
        canaux = max(1, (1 + self.canaux) // (2 if self.posture == "profil" else 1))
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
        if menaces and self.ordres["drones"] == "interception" and self.drones and t % 20 == 0:
            s = min((s for _, s in menaces), key=lambda s: s.distance(self.escadrille))
            if s.distance(self.escadrille) < 4000:
                for i in range(self.drones):
                    self._abattre(s, self.chasse(), "drone", i)
        # Lui, avec les mêmes règles.
        for d, s in sorted(((s.distance(self.eux), s) for s in self.salves if s.camp == "nous" and (s.regime != "froid" or s.reperee)), key=lambda e: e[0]):
            if self.pret_lui <= t and d < CONTRE["portee"] and self.f["contre"] > 0:
                en_vol = sum(c[1] is s for c in self.contres)
                n = min(s.objets * 2 - en_vol, max(1, self.defense() * (1500 - self.sourd) // 1500), self.f["contre"])
                if n > 0:
                    self._lancer_contres(s, "ennemi", n, 480 * (1500 - self.sourd) // 1500 * self._de_face(s), self.eux)
                    self.f["contre"] -= n
                    self.pret_lui = t + CONTRE["cadence"] * 2
            if d < 1500 and t % 5 == 0:
                for i in range(self.f["rapprochee"]):
                    self._abattre(s, 400 * self._de_face(s), "proche", i)
            break

    def _de_face(self, s):
        """Part de sa défense qu'une salve trouve devant elle. Il nous fait face : ce qui vient d'ailleurs le prend de côté, ou à revers."""
        nous, elle = self.eux.vers(self.nous), self.eux.vers(s)
        ecart = abs((degrees(atan2(elle[1], elle[0])) - degrees(atan2(nous[1], nous[0])) + 180) % 360 - 180)
        return 1 - .5 * min(1, max(0, ecart - 15) / 105)

    def _lancer_contres(self, s, camp, n, chance, d_ou):
        dx, dy, vx, vy = d_ou.vers(s)
        d = hypot(dx, dy)
        v = -(dx * vx + dy * vy) / d if d else 0
        # Plus il arrive vite, plus il est dur à croiser ; plus il lui reste de réserve, plus il se dérobe.
        chance = chance * (ECHELLE - s.gene) / ECHELLE * min(1, 55 / max(20, v)) * (1 - .25 * min(1, s.reserve / 25))
        for i in range(n):
            self.contres.append((self.t + max(2, round(d / (CONTRE["vitesse"] + max(0, v)))), s, camp, int(chance), f"{self.t}:{i}"))

    def _abattre(self, s, chance, *adresse):
        """Un tir sur un écho de la salve : vrai ou faux, on ne choisit qu'autant qu'on y voit clair."""
        if not s.objets or not self._reussit(int(chance), "abattre", s.id, self.t, *adresse):
            return
        tri = {1: 0, 2: 400, 3: 1000}[self.mesures()["niveau"]] if s.camp == "ennemi" else 400
        n = self._de("lequel", s.id, self.t, *adresse)
        if s.vivants and (n % ECHELLE < tri or n // ECHELLE % s.objets < len(s.vivants)):
            s.vivants.pop(n // 7 % len(s.vivants))
        else:
            s.faux = max(0, s.faux - 1)

    def _impact(self, s):
        vrais = [k for k in s.vivants if MISSILES[k]["degats"]]
        vrai, sig = (self.eux, self.signature_lui()) if s.camp == "nous" else (self.nous, self.signature())
        vise = self._pour(s)
        trouve = self._tete(vrai, vise, sig)
        if trouve < ECHELLE:
            vrais = [k for i, k in enumerate(vrais) if self._reussit(trouve, "tete", s.id, i)]
            if not vrais:
                self._noter(f"Salve {s.id} : elle cherche une cible qui n'est plus là.")
                return
        if s.zem > RAYON * 5 and not s.eclate and s.reserve <= .05 or s.zem > 400:
            self._noter(f"Salve {s.id} : à bout de réserve, elle passe à {s.zem:,.0f} km.".replace(",", " "))
            return
        if not vrais:
            self._noter(f"Salve {s.id} : rien ne passe.")
            return
        if s.camp == "nous":
            touches = 0
            for i, k in enumerate(k for k in vrais for _ in range(MISSILES[k]["tetes"])):
                m = MISSILES[k]
                chance = (s.chance if i < s.guides else s.chance * 6 // 10) * (ECHELLE - self.leurre_lui()) // ECHELLE * self._nez(k, sig) // ECHELLE
                if any(self._reussit(chance, "touche", s.id, i, n) for n in range(m.get("passes", 1))):
                    touches += 1
                    self._blesser_lui(_effets(m["famille"], m["degats"] / MISSILE, 0, 0, ECHELLE - BLINDAGE[self.adversaire], MISSILE))
            self._noter(f"Salve {s.id} : {_arrivent(vrais)}, {touches} au but.")
            return
        self._recevoir(s, vrais)

    def _recevoir(self, s, vrais):
        c, o, touches, sig = self.chances()["impact"], self.ordres, 0, self.signature()
        chance = c * (55 if self.posture == "profil" else 100) // 100 * (800 if self.brouiller else ECHELLE) // ECHELLE
        for i, k in enumerate(k for k in vrais for _ in range(MISSILES[k]["tetes"])):
            if self._reussit(self.leurre(), "leurre", s.id, i):
                continue
            if self.cargos and self._reussit(self.couverture, "cargo", s.id, i):
                if self._reussit(600, "coule", s.id, i):
                    self.cargos -= 1
                    self._noter(f"Un cargo est perdu, il en reste {self.cargos}.")
                continue
            m = MISSILES[k]
            if not any(self._reussit(chance * self._nez(k, sig) // ECHELLE, "impact", s.id, i, n) for n in range(m.get("passes", 1))):
                continue
            touches += 1
            exposes = sorted(S.MODULES)
            module = o["flanc"] if self._reussit(650, "ou", s.id, i) else exposes[self._de("autre", s.id, i) % len(exposes)]
            self._subir(_effets(m["famille"], m["degats"] / MISSILE, 0, 200 if o["bouclier"] else 0, 0, MISSILE), module, "Impact", self.lui.get("impact", 200) / 200)
            self._degats_annexes(s.id, i)
        self.impacts += touches
        self._noter(f"Salve {s.id} : {_arrivent(vrais)}, {touches} nous touche{'nt' if touches > 1 else ''}." if touches else f"Salve {s.id} : {_arrivent(vrais)}, aucun ne touche.")

    def _degats_annexes(self, *a):
        o = self.ordres
        if o["radiateurs"] != "rentres" and self._reussit(300 if o["radiateurs"] == "sortis" else 150, "radiateur", *a):
            self.radiateurs = clamp(self.radiateurs - 300)
            self._noter(f"Un radiateur est arraché : évacuation à {pct(self.radiateurs)}.")
        valides = [x for x in self.montures if x["etat"] >= 300]
        if valides and self._reussit(200, "monture", *a):
            x = valides[self._de("laquelle", *a) % len(valides)]
            x["etat"] = clamp(x["etat"] - 500)
            self._noter(f"{self.arme(x)['nom']} {x['id'] + 1} : {pct(x['etat'])}.")
        vivants = self.p.vivants()
        if vivants and self._reussit(350, "blesse", *a):
            uid = vivants[self._de("qui", *a) % len(vivants)]
            q = self.p.equipage[uid]
            q["sante"] = clamp(q["sante"] - 150 - self._de("gravite", *a) % 500)
            self._noter(f"{self.p.nom(uid)} est touché·e : " + (f"santé {pct(q['sante'])}." if q["sante"] else "mort·e."))
            k = next((k for k, u in self.postes.items() if u == uid), None)
            if k and q["sante"] < 300:
                self.postes[k] = None
                self.postes = {**self.postes, k: self._armer_pupitres({}).get(k) if len(vivants) > len(PUPITRES) else None}
                libres = [u for u in self.p.vivants() if u not in self.postes.values()]
                self.postes[k] = max(libres, key=lambda u: self.p.efficacite(u, PUPITRES[k]["competence"])) if libres else None
                if self.modes[k] == "officier" and not self.delegue(k):
                    self.modes[k] = "valider"          # la relève n'est pas officier : le capitaine reprend la main
                self.reflexion[k] = self.t + 40
                self._noter(f"{PUPITRES[k]['nom']} : {self._qui(k)} prend la relève.")

    def _nez(self, k, sig):
        """Ce que la tête chercheuse de ce missile voit de sa cible, sur 1000. Celle qui suit les émissions ne voit pas qui se tait."""
        if k in SERIE:
            return ECHELLE
        return min(ECHELLE, D.chance_impact(MISSILES[k].get("objet", k), sig) * ECHELLE // D.PISTAGE)

    def _blesser_lui(self, e):
        """e : effets d'un coup, voir _effets. Son électronique abîmée le rend sourd et lent, pas mort."""
        if isinstance(e, int):
            e = {"coque": e * BLINDAGE[self.adversaire] // ECHELLE}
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
                q = self.p.equipage[uid]
                q["sante"] = clamp(q["sante"] - int(e["equipage"] * force) // 3)
            self._noter("Le rayonnement traverse la coque : tout le monde en prend sa part.")

    # --- Armes à vue ----------------------------------------------------------------------------------------------------
    def _travers(self):
        """Vitesse, en km/s, à laquelle la cible traverse le ciel : ce qu'une tourelle doit suivre."""
        dx, dy, vx, vy = self.nous.vers(self.eux)
        return abs(dx * vy - dy * vx) / (hypot(dx, dy) or 1)

    def _toucher(self, a, d, acc, aise, gene=0):
        """Chance de toucher à cette distance une cible qui accélère de acc km/s². a : voir arsenal.arme."""
        esquive = min(ECHELLE, acc * 1e3 / 30 * ECHELLE)
        return int(A.chance_toucher(a["fiche"], d, self._travers(), esquive, gene) * (500 + aise // 2) // ECHELLE)

    def _tirer_montures(self):
        d, moitie = self.distance(), self.posture == "profil"
        for x in self.montures:
            a = self.arme(x)
            if x["emploi"] == "cesse" or x["etat"] < 300 or x["pret"] > self.t or (moitie and x["id"] % 2) or self.surchauffe():
                continue
            if x["emploi"] == "attaque" and d < a["portee"] and not self.piste_lui:
                chance = self._toucher(a, d, self.acc_lui, self.aisance("tir")) * self.pointage // ECHELLE
                if chance < 60:
                    continue
                self.tirs += 1
                self._etre_vus()
                if self._reussit(chance * self._part("energie_tir") // ECHELLE, "monture", x["id"], self.t):
                    self._blesser_lui(_effets(a["famille"], a["fiche"]["degats"], d / a["portee"], 0, ECHELLE - BLINDAGE[self.adversaire], DEGATS))
                    self._noter(f"{a['nom']} {x['id'] + 1} touche {a['vise']} : {self._etat_lui()}.")
            elif x["emploi"] == "defense" and a["defense"]:
                cible = min((s for s in self.salves if s.camp == "ennemi" and self.vue(s) and s.distance(self.nous) < min(3000, a["portee"])), key=lambda s: s.distance(self.nous), default=None)
                if not cible:
                    continue
                self._abattre(cible, a["defense"] * (500 + self.aisance("tir") // 2) // ECHELLE * self.pointage // ECHELLE, "monture", x["id"])
            else:
                continue
            x["pret"] = self.t + (a["cadence"] if x["emploi"] == "attaque" else max(3, a["cadence"] // 3))
            self._chaud = getattr(self, "_chaud", 0.0) + a["chaleur"] * a["cadence"] / PAS / (1 if x["emploi"] == "attaque" else 3)

    def _son_missile(self):
        """Ses missiles changent avec ce que la partie a montré : d'abord de série, puis ceux qui cherchent notre point faible."""
        if self.armes == "essaim":
            return "missile_grappe"
        n = self.vision_lui["etape"]
        return "penetrant" if n < 3 else "missile_silence" if self.actif or self.brouiller else "missile_multimode" if n > 3 else "missile_chaleur"

    def _lui(self):
        d = self.distance()
        venue = [a for s in self.salves if s.camp == "nous" and s.regime != "froid" and (a := s.arrivee(self.eux))]
        self._leurrer_lui(min(venue, default=1e9))
        if self.piste_nous:  # il ne tire pas sur ce qu'il a perdu
            return
        for i, x in enumerate(self.montures_lui):
            a = self.arme_lui(x)
            if x["pret"] > self.t or d >= a["portee"] or not self.ennemi:
                continue
            x["pret"] = self.t + a["cadence"] * CADENCE_LUI
            chance = self._toucher(a, d, self.acc_nous + self.cote, 500, self.sourd)
            if chance < 60 or not self._reussit(chance * (6 if self.posture == "profil" else 10) // 10, "lui", i, self.t):
                continue
            e = _effets(a["famille"], a["fiche"]["degats"], d / a["portee"], 200 if self.ordres["bouclier"] else 0, 0, DEGATS)
            self._subir(e, self.ordres["flanc"], a["nom"])
            if e["coque"] + e["modules"]:
                self._degats_annexes("lui", i, self.t)
        prets = [i for i, t in enumerate(self.tubes_lui) if t <= self.t]
        t, _ = croisement(self.eux, self.nous)
        if len(prets) < len(self.tubes_lui) or self.f["missiles"] <= 0 or d > OUVERTURE or (not t and d > 20_000):
            return
        # Des salves pleines, des échos au milieu : ce qu'il a de mieux à faire, et rien qu'il sache de nous en secret.
        n = min(len(prets), self.f["missiles"]) - (self.controle >= BROUILLE)
        if n <= 0:
            return
        self._salves_lui = getattr(self, "_salves_lui", 0) + 1
        leurres = min(1, n // 3)
        charge = {self._son_missile(): n - leurres} | ({"leurre": leurres} if leurres else {})
        if self.armes == "brouilleurs" and n > 2:
            charge["brouilleur"] = 1
        for i in prets:
            self.tubes_lui[i] = self.t + self.f["recharge"] * (ECHELLE + self.sourd) // ECHELLE
        self.f["missiles"] -= n
        s = Salve(f"E{self._salves_lui}", "ennemi", self.eux, charge, "sprint" if d < 10_000 else "croisiere", 0, 99)
        self.salves.append(s)
        self._le_revoir()

    # --- Chaleur, piratage, réparations, fin --------------------------------------------------------------------------------
    def bilan_chaleur(self, ordres=None):
        """(produite, évacuée) en deux minutes, sans compter les tirs."""
        o = ordres or self.ordres
        poussee = self.cap["poussee"] if hasattr(self, "cap") else 0
        return round(90 + 1.1 * poussee + (3 * max(0, poussee - 100)) + 110 * bool(o["bouclier"]) + 30 * getattr(self, "actif", False) + 40 * getattr(self, "brouiller", False)), \
            {"sortis": 240, "orientes": 170}.get(o["radiateurs"], 0) * self.radiateurs // ECHELLE or 50

    def _chauffer(self, acc):
        produite, evacuee = self.bilan_chaleur()
        avant, self._chaud = self.surchauffe(), getattr(self, "_chaud", 0.0) + (produite - evacuee) / PAS
        entier = int(self._chaud)
        self._chaud -= entier
        self.chaleur = clamp(self.chaleur + entier)
        if self.surchauffe() and not avant:
            self._noter("SURCHAUFFE : tubes et tourelles verrouillés tant que la chaleur ne baisse pas.")
        if self.cap["poussee"] > 100 and self.t % 60 == 0 and self._reussit(200, "forcer", self.t):
            self._abimer("reacteur", 60, "Moteurs forcés")

    def _toutes_les_deux_minutes(self):
        self._jouer_drones(self.ordres)
        self._jouer_piratage(*self.bilan_piratage())
        if self.ordres["drones"] == "attaque" and self.drones and not self._construite and self.escadrille.distance(self.eux) < 1500:
            self._coup_porte(12 * self.drones * self.profil["attaque"] // 500 * (ECHELLE if self.coupee else self.guidage) // ECHELLE)
        uid, module = self.postes.get("machines"), self.ordres["reparer"]
        if module and uid:
            gain = self.p.efficacite(uid, "technique") * 80 // ECHELLE
            self.p.modules[module] = clamp(self.p.modules[module] + gain)
            self._noter(f"{self.p.nom(uid)} répare {S.MODULES[module].lower()} : +{pct(gain)}.")
        for uid in {u for u in self.postes.values() if u}:
            self.p.equipage[uid]["fatigue"] = clamp(self.p.equipage[uid]["fatigue"] + 15)

    def _juger(self):
        t, _ = croisement(self.nous, self.eux)
        if not self.p.vivants() or (self.p.modules["reacteur"] == 0 and self.p.modules["passerelle"] == 0):
            self._finir("perdu", "Le vaisseau ne répond plus.")
        elif self.ennemi == 0:
            self._finir("detruit", f"Le {self.lui['nom']} se disloque.")
        elif self.controle == ECHELLE:
            self._finir("retourne", f"Le {self.lui['nom']} vous obéit : il coupe ses feux et attend vos ordres.")
        elif self.ennemi <= self.lui["rupture"]:
            self._finir("rupture", f"Le {self.lui['nom']}, trop abîmé, {self.lui.get('cede', "coupe ses feux et s'éloigne")}.")
        elif (not t and self.distance() > ECART or self.t >= LIMITE) and not any(s.camp == "ennemi" and s.arrivee(self.nous) for s in self.salves):
            self._finir("croisement", "Les trajectoires s'écartent : vous êtes hors de portée.")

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
        if s.camp == "nous":
            return str(s.objets)
        bas, haut = self._intervalle(s.objets, "objets", s.id)
        return str(bas) if bas == haut else f"{bas} à {haut}"

    def tableau(self):
        """Tout ce qu'une page montre, et rien que les capteurs ne sachent."""
        lui = self.cible()
        t, passe = croisement(self.nous, lui)
        dx, dy, vx, vy = self.nous.vers(lui)
        d = self.nous.distance(lui)
        niveau = self.mesures()["niveau"]
        flou = self.flou_lui() + (0 if niveau == 3 else round(d * self.mesures()["erreur"] / 20_000))
        salves = []
        for s in sorted(self.salves, key=lambda s: s.id):
            if not self.vue(s):
                continue
            a = s.arrivee(lui if s.camp == "nous" else self.nous) if s.regime != "froid" else None
            salves.append({"id": s.id, "camp": s.camp, "x": s.x, "y": s.y, "vx": s.vx, "vy": s.vy, "echos": self._estime(s),
                           "vrais": len(s.vivants) if s.camp == "nous" or niveau == 3 else None, "arrivee": a and round(a), "allumee": s.allumee(), "froid": s.regime == "froid", "retour": s.retour, "reperee": s.reperee, "gaz": bool(s.gaz) and s.camp == "nous",
                           "nez": s.nez and round(s.nez), "guidee": self._tenue(s) if s.camp == "nous" else None, "detruite": max(0, s.limite - self.t) if s.camp == "nous" and s.limite else None,
                           "distance": round(s.distance(self.nous)), "reserve": round(100 * s.reserve / s.dv) if s.camp == "nous" else None,
                           "charge": _dire(s.charge) if s.camp == "nous" else "missiles", "vises": sum(c[1] is s for c in self.contres)})
        produite, evacuee = self.bilan_chaleur()
        return {
            "t": self.t, "fin": self.fin, "adversaire": self.lui["nom"], "journal": self.journal[-80:],
            "nous": {"x": self.nous.x, "y": self.nous.y, "vx": self.nous.vx, "vy": self.nous.vy, "acc": round(min(self.acc * 1e3, self.pesee.permise if self.pesee else 1e9), 2), "cap": self.cap, "posture": self.posture, "flanc": self.ordres["flanc"],
                     "nez": round(self.nez) if self.demi_tour else None, "tourne": self.tourne, "demi_tour": round(self.demi_tour), "proue": round(100 * self.proue)},
            "pesee": self.pesee and self.pesee.vue(self.moteur),
            "lui": {"x": lui.x, "y": lui.y, "vx": lui.vx, "vy": lui.vy, "flou": flou, "etat": "perdu de vue" if self.piste_lui else self._etat_lui(), "perdu": bool(self.piste_lui), "controle": self.controle,
                    "portee": max(self.arme_lui(x)["portee"] for x in self.montures_lui) if niveau > 1 else None, "defense": self.defense() if niveau > 1 else None, "texte": self.lui["texte"]},
            "distance": round(d), "vitesse": round(hypot(vx, vy), 1), "cap_lui": round(degrees(atan2(dy, dx))) % 360, "retard": round(d / LUMIERE, 2), "croisement": {"dans": round(t), "distance": round(passe)},
            "salves": salves, "regards": self.vue_regards(), "drones": {"g": round(self.g_drones, 1), "liste": self.vue_drones(), "nombre": self.drones, "mission": self.ordres["drones"], "coupee": self.coupee, "conduite": {**self.conduite_ia, "texte": CO.dire(self.conduite_ia)}, "x": self.escadrille.x, "y": self.escadrille.y},
            "soute": [{"cle": k, "nom": MISSILES[k]["nom"], "nombre": n, "texte": MISSILES[k]["texte"], **{c: MISSILES[k][c] for c in ("acc", "dv", "eclate", "degats", "tetes")}} for k, n in self.soute.items()],
            "tubes": [max(0, x - self.t) for x in self.tubes], "guides": self._guides(), "delai": self.conduite_ia["delai"], "hors_axe": round(self._hors_axe()), "axe": AXE,
            "montures": [{**x, "nom": a["nom"], "texte": a["texte"], "vise": a["vise"], "attend": max(0, x["pret"] - self.t),
                          "chance": self._toucher(a, d, self.acc_lui, self.aisance("tir")) * self.pointage // ECHELLE if d < a["portee"] else 0, "chaleur": round(a["chaleur"]),
                          **{c: a[c] for c in ("portee", "cadence", "degats")}} for x in self.montures for a in [self.arme(x)]], "conduite": A.MEDIATIONS[self.conduite()]["nom"], "pointage": self.pointage, "guidage": self.guidage,
            "defense": {"contres": self.stocks["antimissiles"], "leurres": self.stocks["leurres"], "par_missile": self.par_missile, "engage": self.engage, "reserve": self.reserve_contre,
                        "canaux": 1 + self.canaux, "rapprochee": self.rapprochee, "leurres_actifs": max(0, self.leurres_jusqu - self.t)},
            "electronique": {"actif": self.actif, "brouiller": self.brouiller, "piratage": self.ordres["piratage"], "intrusion": self.intrusion, "possible": self.cyber != "aucun", "cyber": CYBERS[self.cyber]["nom"]},
            "machines": {"chaleur": self.chaleur, "produite": produite, "evacuee": evacuee, "radiateurs": self.ordres["radiateurs"], "arraches": ECHELLE - self.radiateurs, "bouclier": self.ordres["bouclier"], "a_bouclier": self.bouclier, "reparer": self.ordres["reparer"]},
            "modules": [{"cle": k, "nom": n, "etat": self.p.modules[k]} for k, n in S.MODULES.items()], "cargos": [self.cargos, self.escorte],
            "pupitres": [{"cle": k, "nom": f["nom"], "qui": self._qui(k), "uid": self.postes.get(k), "mode": self.modes[k], "officier": self.delegue(k), "aisance": self.aisance(k), "ia": self.ia_sait(k), "force": max(0, self.force.get(k, 0) - self.t)} for k, f in PUPITRES.items()],
            "gens": [{"uid": u, "nom": q["nom"], "metier": q["role"], "valide": q["sante"] > 0, "sante": q["sante"]} for u, q in self.p.equipage.items()],
            "propositions": self.propositions, "ia": {"nom": IAS[self.ia]["nom"], "competence": IAS[self.ia]["competence"], "muette": self.ia_muette}, "retour": self.retour() if self.fin else None}


def _effets(famille, points, course, bouclier, blindage, echelle):
    """Un coup au but, en millièmes de vaisseau : {coque, modules, electronique, equipage}. course : part de la portée parcourue."""
    e = A.degats({"famille": famille, "degats": points, "portee": 1}, course, bouclier, blindage)
    return {k: round(n * echelle) for k, n in e.items() if k != "bouclier"}


def _arrivent(vrais):
    return f"{len(vrais)} arrive{'nt' if len(vrais) > 1 else ''}"


def _dire(charge):
    return " et ".join(f"{n} {MISSILES[k]['nom'].lower()}{'s' if n > 1 and not MISSILES[k]['nom'].startswith('À') else ''}" for k, n in charge.items() if n) or "rien"


def choix():
    """Les tables que la page affiche une fois pour toutes."""
    def textes(t):
        return {k: {"nom": v["nom"], "texte": v.get("texte", "")} for k, v in t.items()}
    return {"caps": textes(CAPS), "postures": textes(POSTURES), "regimes": textes(REGIMES), "emplois": EMPLOIS, "modes": MODES, "modules": S.MODULES,
            "drones": {k: m["nom"] for k, m in MISSIONS.items()}, "piratages": PIRATAGES}


def derouler(b, limite=LIMITE + 600):
    """Joue tout le combat sans capitaine : chaque officier décide à son pupitre."""
    b.modes = {k: "officier" if m != "ia" else m for k, m in b.modes.items()}
    while not b.fin and b.t < limite:
        b._seconde()
    if not b.fin:
        b._finir("croisement", "Les trajectoires s'écartent : vous êtes hors de portée.")
    return b
