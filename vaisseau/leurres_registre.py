"""Sélection et projection des leurres connus du bord, sans état physique propre."""
from math import cos, radians, sin
from chantier import horloge as H, leurres as L, registre_spatial as RS
from chantier.spatial3d import add, sub, mul, dot


class SosieRegistre:
    def __init__(self, bataille, fiche):
        self.b, self.fiche = bataille, fiche

    @property
    def c(self):
        return self.b.carriere.c

    id = property(lambda s: s.fiche["id"])
    lot = property(lambda s: s.fiche["lot"])
    t = property(lambda s: s.fiche["naissance"])
    fin = property(lambda s: s.fiche["fin_emission"])
    thermique = property(lambda s: s.fiche["thermique"])

    def _coord(self, vitesse, axe, bord):
        p, v = L.position(self.c, self.fiche)
        bp, bv = RS._position_bord(self.c, H.instant_du_pas(self.c))
        return bord + dot(sub(v, bv) if vitesse else sub(p, bp), axe) / 1000

    x = property(lambda s: s._coord(False, s.b.ex, s.b.nous.x))
    y = property(lambda s: s._coord(False, s.b.ey, s.b.nous.y))
    vx = property(lambda s: s._coord(True, s.b.ex, s.b.nous.vx))
    vy = property(lambda s: s._coord(True, s.b.ey, s.b.nous.vy))

    def vers(self, autre):
        return autre.x - self.x, autre.y - self.y, autre.vx - self.vx, autre.vy - self.vy

    def distance(self, autre):
        from math import hypot
        return hypot(autre.x - self.x, autre.y - self.y)

    def glisser(self, instant):
        L.avancer(self.c, self.fiche, instant)


class SosiesRegistre:
    def __init__(self, bataille):
        self.b, self.c, self._vues = bataille, bataille.carriere.c, {}

    def __iter__(self):
        t = H.instant_du_pas(self.c)
        for f in RS.projectiles(self.c).values():
            # Le bord connaît ses propres objets, pas tous les leurres de l'univers.
            if f["mode"] == "leurre" and f["proprietaire"] == "bord" and L.emet(f, t):
                yield self.vue(f)

    def __len__(self):
        return sum(1 for _ in self)

    def __getitem__(self, i):
        return list(self)[i]

    def vue(self, f):
        if f["id"] not in self._vues:
            self._vues[f["id"]] = SosieRegistre(self.b, f)
        return self._vues[f["id"]]

    def lancer(self, lot, cote):
        angle = radians(self.b.nez)
        direction = mul(add(mul(self.b.ex, -sin(angle)), mul(self.b.ey, cos(angle))), cote)
        return self.vue(L.lancer(self.c, direction, lot))

    def detruire(self, s, cause):
        return L.detruire(self.c, s.fiche, cause)

    def actualiser(self):
        t = H.instant_du_pas(self.c)
        for f in RS.projectiles(self.c).values():
            if f["mode"] == "leurre":
                L.avancer(self.c, f, t)
        # Un émetteur éteint ne trompe plus, mais son objet demeure au registre.
        for a in self.b.batiments:
            if isinstance(a.dupe, SosieRegistre) and not L.emet(a.dupe.fiche, t):
                a.dupe = None
