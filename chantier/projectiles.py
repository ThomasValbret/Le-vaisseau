"""Projectile persistant du monde : sa fiche SI est son état physique.

La propagation sans nouvelles mesures ne dépend ni d'une scène ni de
l'existence d'un solveur tactique. La date d'échantillonnage empêche deux
moteurs de faire vivre la même seconde à la même salve.
"""
from . import horloge as H, registre_spatial as RS
from .salves import Salve
from . import charges_vol as CV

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

    def memoriser_piste(self, cible):
        """Une observation estimée, non un deuxième état physique de la cible."""
        r = self.mobile.repere
        self.fiche["piste"] = {"p": list(r.place(cible.x, cible.y, getattr(cible, "z", 0))),
                             "v": list(r.vecteur(cible.vx, cible.vy, getattr(cible, "vz", 0))),
                             "instant": H.instant_du_pas(self.mobile.c)}


def avancer_sans_guidage(c, fiche, fin, avant_cible):
    """La dernière piste guide le vol ; seul le contact réel peut produire des dégâts.

    Un passage au large ne fige plus la salve sur sa piste. Le contact est
    enregistré à la fin du pas puis résolu par les services du monde.
    """
    from chantier.impacts import distance_segment
    from chantier.spatial3d import sub, norme
    if fiche.get("terminal") or fiche["instant"] >= fin:
        return
    if fiche["instant"] != fin - 1:
        raise ValueError("Échantillon de projectile désaccordé de l'horloge mondiale.")
    r = RS.Repere.importer(fiche["repere"])
    s = SalveRegistre(c, r, fiche, {})
    avant = tuple(fiche["p"])
    piste = fiche.get("piste")
    if piste:
        cible = RS.Projection(r, lambda: RS.etat_a(c, piste, fin))
        s.voler(cible)
    else:
        s.avancer()
    if s.minuterie(fin):
        RS.retirer(c, fiche)
        return
    ident = RS.cible_projectile(fiche)
    apres_cible = RS.etat_cible(c, ident, fin) if avant_cible else None
    if apres_cible:
        distance = distance_segment(sub(avant, avant_cible[0]), sub(fiche["p"], apres_cible[0]))
        rayon = RS.rayon_cible(c, ident)
        if rayon is not None and distance <= rayon + 1000 * s.eclate:
            nav = RS.navire_cible(c, ident) if ident != "bord" else None
            fiche["terminal"] = {"instant": fin, "motif": "contact physique", "cible": ident,
                                 "coque": nav.get("coque") if nav else None,
                                 "distance": distance, "elan": norme(sub(fiche["v"], apres_cible[1])) / 1000}
