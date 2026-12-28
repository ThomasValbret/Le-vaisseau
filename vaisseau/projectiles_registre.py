"""Le solveur de salves détaillées agit sur les enregistrements du monde.

La vue d'un engagement est une sélection d'identifiants, pas une liste de
projectiles propriétaire. Seuls les liens vers les opérateurs du calcul sont
transitoires. Les positions et états physiques sont sérialisables en SI.
"""
from chantier import horloge as H, registre_spatial as RS
from .espace import Salve, ATTENTE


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


class SalvesRegistre:
    """Une collection vue par le solveur ; aucune copie de ses éléments."""
    def __init__(self, b, repere):
        self.b, self.c, self.repere = b, b.carriere.c, repere
        self.identifiant = RS.identifiant(self.c, "engagement-")
        self.acteurs = {"bord": b.bord}
        self.acteurs.update({b.ancrage.acteurs.get(a, self.identifiant + ":" + a.id): a for a in b.batiments})
        self._vues = {}  # identité Python des vues, aucune donnée physique

    def __iter__(self):
        for p in RS.projectiles(self.c).values():
            if p.get("engagement") == self.identifiant and p["mode"] == "detail":
                yield self.vue(p)

    def __len__(self):
        return sum(1 for _ in self)

    def __getitem__(self, i):
        return list(self)[i]

    def vue(self, p):
        if p["id"] not in self._vues:
            self._vues[p["id"]] = SalveRegistre(self.c, self.repere, p, self.acteurs)
        return self._vues[p["id"]]

    def inscrire(self, s, source):
        instant = H.instant_du_pas(self.c)
        p = {"id": RS.identifiant(self.c, "salve-"), "mode": "detail", "engagement": self.identifiant,
             "repere": self.repere.exporter(), "p": list(self.repere.place(s.x, s.y, getattr(source, "z", 0))),
             "v": list(self.repere.vecteur(s.vx, s.vy, getattr(source, "vz", 0))), "instant": instant, "naissance": instant,
             "allumage": instant + s.attend, "liens": {},
             "etat": {k: v for k, v in vars(s).items() if k not in SalveRegistre._coordonnees | SalveRegistre._liens | {"id", "attend"}}}
        RS.enregistrer(self.c, p)
        vue = self.vue(p)
        for k in SalveRegistre._liens:
            setattr(vue, k, getattr(s, k))
        return vue

    def remove(self, s):
        RS.retirer(self.c, s.fiche)
        self._vues.pop(s.id, None)

    def liberer(self):
        """Fin de la prise en charge détaillée : les objets restent dans le monde."""
        for s in list(self):
            # Une salve sans opérateur ne reçoit pas de nouvelles mesures.
            if s.limite is None:
                s.limite = H.instant(self.c) + ATTENTE
            s.fiche["engagement"] = None
        self._vues.clear()


def hors_engagement(c, fiche, fin, avant_cible):
    """La dernière piste guide le vol ; seul le contact réel peut produire des dégâts.

    Un passage au large ne fige plus la salve sur sa piste. Le contact est
    enregistré à la fin du pas puis résolu par les services du monde.
    """
    from chantier.impacts import distance_segment
    from chantier.spatial3d import sub, norme
    if fiche.get("terminal") or fiche.get("engagement") is not None or fiche["instant"] >= fin:
        return
    r = RS.Repere.importer(fiche["repere"])
    s = SalveRegistre(c, r, fiche, {})
    if s.limite is not None and fin > s.limite:
        RS.retirer(c, fiche)
        return
    avant = tuple(fiche["p"])
    piste = fiche.get("piste")
    if piste:
        cible = RS.Projection(r, lambda: RS.etat_a(c, piste, fin))
        s.voler(cible)
    else:
        s.avancer()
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
