"""Programme des salves inscrites au monde et contact avec les coques."""
from math import atan2, cos, degrees, radians, sin

from . import horloge as H, registre_spatial as RS
from . import pistes_spatiales as PS
from . import chercheurs as CH
from .histoire import tirage
from .impacts import distance_segment
from .liaisons import DELAI
from .salves import FROID_VU, RAYON, Salve
from .spatial3d import norme, sub
from . import charges_vol as CV

BALAYAGE_FROID = 30


class SalveRegistre(Salve):
    """Adaptation de l'interface du solveur à un enregistrement unique."""
    _coordonnees = frozenset(("x", "y", "z", "vx", "vy", "vz"))
    _liens = frozenset(("adv", "but", "tireur"))

    def __init__(self, c, repere, fiche, acteurs):
        object.__setattr__(self, "fiche", fiche)
        object.__setattr__(self, "mobile", RS.MobileRegistre(c, repere, fiche))
        object.__setattr__(self, "acteurs", acteurs)

    def __getattr__(self, k):
        if k in self._coordonnees:
            return getattr(self.mobile, k)
        if k in self._liens:
            return self.acteurs.get(self.fiche["liens"].get(k))
        if k == "id":
            return self.fiche["id"]
        if k == "attend":
            return max(0, self.fiche["allumage"] - max(self.fiche["naissance"], H.instant(self.mobile.c)))
        try:
            return self.fiche["etat"][k]
        except KeyError:
            raise AttributeError(k) from None

    def __setattr__(self, k, v):
        if k in self._coordonnees:
            setattr(self.mobile, k, v)
        elif k in self._liens:
            self.fiche["liens"][k] = next((i for i, a in self.acteurs.items() if a is v), None)
        elif k == "attend":
            self.fiche["allumage"] = H.instant_du_pas(self.mobile.c) + v
        else:
            self.fiche["etat"][k] = v

    def munition(self, cle):
        return CV.caracteristiques(self.fiche["etat"], cle)

    def _attente_allumage(self):
        # Le pas couvre [date précédente, date suivante]. Aucun compteur local
        # ne décrémente ni ne réécrit la date d'allumage.
        return self.fiche["instant"] < self.fiche["allumage"]

    def voler(self, cible):
        fin = H.instant_du_pas(self.mobile.c)
        if self.fiche["instant"] > fin:
            raise ValueError("L'échantillon du projectile est dans le futur du monde.")
        if self.fiche["instant"] == fin:
            return
        if fin - self.fiche["instant"] != 1:
            raise ValueError("La propulsion doit suivre les pas de l'horloge mondiale.")
        return super().voler(cible)

    def avancer(self, ax=0., ay=0., dt=1):
        self.mobile.avancer(ax, ay, dt)

    def distance(self, autre):
        return self.mobile.distance(autre)

    @property
    def froid_a_reperer(self):
        return self.camp == 'nous' and self.regime == 'froid'

    def piste_froide(self, observateur):
        piste = PS.estimer(self.mobile.c, observateur, self.id)
        if piste and piste['age'] < 3 * BALAYAGE_FROID:
            return piste
        return None

    def charger_piste_de_depart(self, lanceur):
        """Le lanceur transmet sa mesure au chargement du programme de vol."""
        cible = RS.cible_projectile(self.fiche)
        if lanceur is None or cible is None:
            return
        piste = PS.lire(self.mobile.c, lanceur, cible)
        if piste and piste['instant'] <= self.fiche['naissance']:
            self.fiche['piste'] = piste
            if self.nez is None:
                x, y, *_ = self.mobile.repere.coordonnees(piste['p'], (0, 0, 0))
                self.nez = degrees(atan2(y - self.y, x - self.x))

    def visee(self, t):
        piste = self.fiche.get('piste')
        if piste and piste['v'] is not None and piste['instant'] <= t:
            etat = RS.etat_a(self.mobile.c, piste, t)
            return RS.Projection(self.mobile.repere, lambda: etat)
        return None

    def doser_sur_piste(self, delai=DELAI):
        t = H.instant_du_pas(self.mobile.c)
        visee = self.visee(t)
        if visee is not None:
            self.doser(visee, 0.)
            self.minuterie(t, tenue=True, cible=visee, delai=delai)

    def voler_sans_piste(self):
        """Une poussée programmée part sur l'orientation déjà acquise."""
        if (self._attente_allumage() or self.nez is None or self.reserve <= 0
                or self.bruler <= 0.01):
            return self.avancer()
        a = min(self.acc, self.bruler, self.reserve)
        angle = radians(self.nez)
        self.bruler -= a
        self.reserve -= a
        self.avancer(cos(angle) * a, sin(angle) * a)


def avancer(c, fiche, fin, avant_cible):
    """Une instruction par pas, puis un contact sur le mouvement physique."""
    if fin != H.instant_du_pas(c) or fiche['instant'] > fin:
        raise ValueError("Échantillon de projectile désaccordé de l'horloge mondiale.")
    if fiche.get("terminal") or fiche["instant"] == fin:
        return
    if fiche["instant"] != fin - 1:
        raise ValueError("Échantillon de projectile désaccordé de l'horloge mondiale.")
    r = RS.Repere.importer(fiche["repere"])
    s = SalveRegistre(c, r, fiche, {})
    avant = tuple(fiche["p"])
    acquis = CH.chercher(c, fiche, s, avant_cible)
    visee = s.visee(fiche['instant'])
    if visee is not None:
        avant_visee = s.distance(visee)
        s.voler(visee)
        # Le demi-tour découle du passage estimé par le programme, sans
        # consultation de la cible physique ni renouvellement de sa piste.
        visee = s.visee(fin)
        dx, dy, vx, vy = s.vers(visee)
        d = s.distance(visee)
        if (d > avant_visee and dx * vx + dy * vy > 0 and not s.allumee()
                and d > RAYON * 5 + s.eclate and s.zem > RAYON * 5 and s.peut_revenir(visee)):
            s.retour = True
    else:
        s.voler_sans_piste()
    arrivee_radio = fiche.get('reception_piste', {}).get('instant') == fin - 1
    if s.minuterie(fin, tenue=bool(acquis or arrivee_radio), cible=visee, delai=DELAI):
        RS.retirer(c, fiche)
        return
    ident = RS.cible_projectile(fiche)
    apres_cible = RS.etat_cible(c, ident, fin) if avant_cible else None
    if apres_cible:
        if s.froid_a_reperer and s.objets and fin % BALAYAGE_FROID == 0:
            _reperer_froid(c, s, ident, apres_cible[0], fin)
        distance = distance_segment(sub(avant, avant_cible[0]), sub(fiche["p"], apres_cible[0]))
        rayon = RS.rayon_cible(c, ident)
        if rayon is not None and distance <= rayon + 1000 * s.eclate:
            nav = RS.navire_cible(c, ident) if ident != "bord" else None
            fiche["terminal"] = {"instant": fin, "motif": "contact physique", "cible": ident,
                                 "coque": nav.get("coque") if nav else None,
                                 "distance": distance, "elan": norme(sub(fiche["v"], apres_cible[1])) / 1000}


def _reperer_froid(c, s, observateur, position, fin):
    """Un balayage donne au navire visé une mesure de la salve."""
    from societe import coques, guet
    from . import chantier_naval as CN, tirs_directs as TD

    p = s.fiche['p']
    distance = norme(sub(p, position))
    portee = FROID_VU * 1000 * (1 - s.furtif / 1250)
    if distance >= 2 * portee:
        return
    coque = TD.coque(c, observateur)
    if coque is None:
        return
    actif = guet.eclaire(coque)
    if not actif and distance >= portee:
        return
    capteurs = CN.dessiner(c.societe, c.bord.monde, coque).nombre('capteur')
    if not capteurs:
        return
    fraction = min(1., capteurs / coques.capteurs(coque))
    if tirage(c.graine, 'froid', observateur, s.id, fin) % 1000 < 500 * fraction:
        qualite = round(1000 * guet.finesse(coque) * fraction)
        PS.relever(c, observateur, s.id, p, distance, qualite,
                   'radar de veille' if actif else 'veille passive')
