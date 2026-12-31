"""Vol et programme embarqué des salves, indépendants du calcul tactique.

Le catalogue d'armement reste la seule source des caractéristiques. Ce
module conserve les approximations de guidage et les coefficients du jeu
déjà utilisés, sans créer de seconde loi pour les projectiles hors vue.
"""
from math import atan2, degrees, exp, hypot, sqrt
from .mobile import Mobile
from . import charges_vol as CV
from vaisseau.arsenal import JET, MISSILES, TOURNER

RAYON = 0.4              # km : ce qu'un missile rattrape en arrivant
LARGAGE = 8              # s : le temps de s'écarter du bord avant d'allumer
ATTENTE = 600            # s : ce qu'un missile éteint attend un ordre, la liaison coupée
FROID_VU = 5000          # km : portée passive de référence sur une salve froide

# part de la réserve brûlée au départ.
REGIMES = {
    "sprint": {"nom": "sprint", "part": 95, "texte": "tout brûler d'un coup : vite sur place, mais plus rien pour corriger. De loin, il se laisse éviter."},
    "croisiere": {"nom": "croisière", "part": 55, "texte": "brûler la moitié au plus, courir sur l'élan, garder de quoi le suivre s'il s'écarte."},
    "direct": {"nom": "tir direct", "part": 55, "texte": "chauffer dans le tube et partir droit devant, sans largage ni demi-tour. Il faut que la proue le regarde, ou un lanceur orientable."},
    "froid": {"nom": "à froid", "part": 0, "texte": "sortir sans allumer, dériver sans se montrer, et partir sur ordre ou avec la salve suivante."},
}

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


def acceleration_etages(etages, initial, restant):
    """Accélération à la masse restante ; mêmes unités pour dv et jet.
    Commun aux missiles et intercepteurs ; la réserve reste dans l'objet.
    """
    brule = initial - restant
    for reserve, depart, jet in etages[:-1]:
        if brule < reserve - 1e-6:
            return depart * exp(brule / jet)
        brule -= reserve
    _, depart, jet = etages[-1]
    return depart * exp(max(0, brule) / jet)


class Salve(Mobile):
    """Des missiles qui volent ensemble. Ils gardent leur élan, s'allègent en brûlant, et ne poussent que là où pointe leur nez."""

    def __init__(self, id_, camp, source, charge, regime, chance, guides, nez=None):
        """nez : où pointait le tube, en degrés ; None s'ils regardent déjà leur but."""
        super().__init__(source.x, source.y, source.vx, source.vy)
        self.modeles = {k: CV.figer(k) for k in charge}
        self.nez, self.attend = nez, 0 if nez is None or regime == "direct" else LARGAGE
        self.gaz, self.reperee, self.retour, self.limite = min(self.modeles[k].get("gaz", JET) for k in charge), False, False, None
        self.tourner = max(self.modeles[k].get("tourner", TOURNER) for k in charge)
        self.id, self.camp, self.charge, self.regime, self.chance, self.guides = id_, camp, dict(charge), regime, chance, guides
        n = max(1, sum(charge.values()))
        self.eclate = sum(self.modeles[k]["eclate"] * q for k, q in charge.items()) / n
        lent = min(charge, key=lambda k: self.modeles[k]["dv"])          # tous s'accordent sur celui qui va le moins vite
        self.etages, self.dv = self.modeles[lent]["etages"], self.modeles[lent]["dv"]
        self.reserve = self.dv
        self.bruler = self.dv * REGIMES[regime]["part"] / 100
        self.vivants = [k for k, q in charge.items() if self.modeles[k]["tetes"] for _ in range(q)]
        self.faux = sum(self.modeles[k].get("faux", 0) * q for k, q in charge.items())
        self.gene = min(500, sum(self.modeles[k].get("gene", 0) * q for k, q in charge.items()))
        self.furtif = max((self.modeles[k].get("furtif", 0) for k in self.vivants), default=0)
        self.zem = 0.0
        self.adv, self.but = None, None              # celui qu'elle vise, ou qui l'a tirée ; pour les leurs, le vaisseau qu'elle vise
        self.sciemment = False                       # tirée sur quelqu'un que l'on savait ne pas être un ennemi
        self.tireur = None                           # celui de l'escorte qui l'a tirée ; None pour les nôtres et les leurs

    def munition(self, cle):
        return CV.caracteristiques({"modeles": self.modeles}, cle)

    @property
    def objets(self):
        return len(self.vivants) + self.faux

    @property
    def acc(self):
        """km/s². La même poussée porte une masse qui fond avec ses ergols : plus il a brûlé, plus il accélère. Puis l'étage vide se décroche."""
        return acceleration_etages(self.etages, self.dv, self.reserve)

    def allumee(self):
        return self.bruler > 0.01 or self.retour

    def minuterie(self, instant, *, tenue=False, cible=None, delai=0):
        """Échéance du programme embarqué à la date du monde.

        Un guidage effectif peut la renouveler. Sans guidage, la dernière
        échéance subsiste ; une perte de guidage sans échéance en crée une
        seule. L'existence d'une vue ou d'un engagement n'entre pas en jeu.
        """
        if tenue:
            a = self.arrivee(cible) if self.regime != "froid" else None
            if a is not None:
                self.limite = instant + round(a) + delai
            elif self.regime == "froid" or self.retour:
                self.limite = instant + ATTENTE
        elif self.limite is None:
            self.limite = instant + ATTENTE
        return self.limite is not None and instant > self.limite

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

    def _attente_allumage(self):
        if not self.attend:
            return False
        self.attend -= 1  # banc autonome ; la carrière lit une échéance absolue
        return True

    def voler(self, cible):
        if self._attente_allumage():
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
