"""Registre physique de carrière. Une entité, un état, une date du monde.

Les voyages restent dans societe.navires ; le bord détaillé tient sa vraie
position dans Vol3D. Les mobiles de calcul ne sont que des projections de ces
états ou des objets spatiaux persistants. Les projectiles, longs ou détaillés,
occupent la même collection sérialisable de la société.
"""
from math import hypot
from . import horloge as H
from .spatial3d import add, sub, mul, dot, cross, unit, norme, ZERO
from .transferts import UA, RAYON, propager, soleil
from societe import orbites as R
from . import histoire as HI


def projectiles(c):
    """Migration en place des anciennes sauvegardes, sans en garder de copie."""
    registre = c.societe.get("projectiles")
    if registre is None:
        if not any(c.vie.get(k) for k in ("tirs", "recus")):
            return {}
        registre = c.societe.setdefault("projectiles", {})
    for cle, sens in (("tirs", "emis"), ("recus", "recu")):
        for p in c.vie.pop(cle, ()):
            if p["id"] in registre:
                raise ValueError("Deux projectiles portent la même identité : " + p["id"])
            p.update(mode="route", sens=sens)
            registre[p["id"]] = p
    return registre


def enregistrer(c, p):
    projectiles(c)
    r = c.societe.setdefault("projectiles", {})
    if p["id"] in r:
        raise ValueError("Identité de projectile déjà utilisée : " + p["id"])
    r[p["id"]] = p
    return p


def retirer(c, p):
    r = projectiles(c)
    if r.get(p["id"]) is p:
        del r[p["id"]]


def routes(c, sens=None):
    return [p for p in projectiles(c).values() if p["mode"] == "route" and (sens is None or p["sens"] == sens)]


def identifiant(c, prefixe):
    n = c.societe.get("numero_spatial", 0) + 1
    c.societe["numero_spatial"] = n
    return f"{prefixe}{n}"


def date_mois(c, instant=None):
    return R.debut(c.societe) + (H.instant_du_pas(c) if instant is None else instant) / (HI.MOIS * H.JOUR)


def instant_mois(c, mois):
    return round((mois - R.debut(c.societe)) * HI.MOIS * H.JOUR)


def _position_bord(c, instant=None):
    """Le volume de vol fait foi quand il a été placé dans le système solaire."""
    v = getattr(getattr(c, "bord3d", None), "vol", None)
    if v and (c.vie.get("solaire") or {}).get("vol_solaire"):
        return v.position, v.vitesse
    from . import carte as CA
    dans = (H.dans_le_jour(c) + (instant - H.instant(c) if instant is not None else 0)) / H.JOUR
    p = mul(CA.notre_position(c, dans), UA)
    vitesse = sub(mul(CA.notre_position(c, dans + 1 / H.JOUR), UA), p)
    return add(p, v.position) if v else p, add(vitesse, v.vitesse) if v else vitesse


class Repere:
    """Projection locale fixe et galiléenne : km, km/s pour la tactique.

    La composante normale est toujours conservée dans le registre SI. Une
    lecture d'écran ne transforme jamais la trajectoire.
    """
    def __init__(self, origine, ex, ey):
        self.origine, self.ex, self.ey = tuple(origine), tuple(ex), tuple(ey)
        self.ez = unit(cross(ex, ey))

    def exporter(self):
        return {k: list(getattr(self, k)) for k in ("origine", "ex", "ey")}

    @classmethod
    def importer(cls, d):
        return cls(**d)

    def vecteur(self, x, y, z=0):
        return mul(add(add(mul(self.ex, x), mul(self.ey, y)), mul(self.ez, z)), 1000)

    def place(self, x, y, z=0):
        return add(self.origine, self.vecteur(x, y, z))

    def coordonnees(self, p, v):
        d = sub(p, self.origine)
        return tuple(dot(x, a) / 1000 for x in (d, v) for a in (self.ex, self.ey, self.ez))


class Projection:
    """Interface du calcul tactique historique, sans état spatial local."""
    def __init__(self, repere, lire):
        self.repere, self._lire = repere, lire

    def _coord(self, k):
        return self.repere.coordonnees(*self._lire())[k]

    x = property(lambda s: s._coord(0))
    y = property(lambda s: s._coord(1))
    z = property(lambda s: s._coord(2))
    vx = property(lambda s: s._coord(3))
    vy = property(lambda s: s._coord(4))
    vz = property(lambda s: s._coord(5))

    def vers(self, autre):
        return autre.x - self.x, autre.y - self.y, autre.vx - self.vx, autre.vy - self.vy

    def distance(self, autre):
        return hypot(autre.x - self.x, autre.y - self.y, getattr(autre, "z", 0) - self.z)


class MobileRegistre(Projection):
    """Le solveur écrit directement l'état mondial, pas une copie à solder.

    'instant' est la date d'échantillonnage, jamais une horloge autonome.
    Le mouvement reçoit la date du pas par l'ordonnanceur commun.
    """
    def __init__(self, c, repere, etat):
        self.c, self.etat = c, etat
        super().__init__(repere, lambda: (self.etat["p"], self.etat["v"]))

    def _modifier(self, champ, axe, valeur):
        vec = self.etat[champ]
        ancien = dot(sub(vec, self.repere.origine) if champ == "p" else vec, axe)
        self.etat[champ] = list(add(vec, mul(axe, valeur * 1000 - ancien)))

    x = property(lambda s: s._coord(0), lambda s, v: s._modifier("p", s.repere.ex, v))
    y = property(lambda s: s._coord(1), lambda s, v: s._modifier("p", s.repere.ey, v))
    vx = property(lambda s: s._coord(3), lambda s, v: s._modifier("v", s.repere.ex, v))
    vy = property(lambda s: s._coord(4), lambda s, v: s._modifier("v", s.repere.ey, v))

    def avancer(self, ax=0., ay=0., dt=1):
        fin = H.instant_du_pas(self.c)
        # Un mobile né à la fin de ce pas n'est pas avancé une seconde fois.
        debut = self.etat["instant"]
        if fin <= debut:
            return
        if fin - debut != dt:
            raise ValueError("Un mobile doit être avancé à la date du pas mondial.")
        p, v = pas(self.etat["p"], self.etat["v"], self.repere.vecteur(ax, ay), dt)
        self.etat.update(p=list(p), v=list(v), instant=fin)
        if self.etat.get("origine") == "engagement":
            self.etat["depuis"] = date_mois(self.c, fin)


def pas(p, v, poussee, dt):
    """Même champ solaire que le voyage ; pas de retour imposé à une route."""
    if norme(p) > RAYON and not norme(poussee):
        return propager(tuple(p), tuple(v), dt)
    g = soleil().acceleration(p) if norme(p) > RAYON else ZERO
    a = add(g, poussee)
    q = add(add(p, mul(v, dt)), mul(a, dt * dt / 2))
    g2 = soleil().acceleration(q) if norme(q) > RAYON else ZERO
    return q, add(v, mul(add(a, add(g2, poussee)), dt / 2))


def etat_a(c, etat, instant):
    dt = instant - etat["instant"]
    if not dt:
        return tuple(etat["p"]), tuple(etat["v"])
    p, v = etat["p"], etat["v"]
    if norme(p) > RAYON:
        return propager(tuple(p), tuple(v), dt)
    return add(p, mul(v, dt)), tuple(v)


def navire_cible(c, ident):
    """L'identité du voyage, jamais celle d'un figurant tactique."""
    return next((n for n in c.societe.get("navires", ()) if n["id"] == ident), None)


def cible_projectile(p):
    return p["liens"].get("but" if p["etat"]["camp"] == "ennemi" else "adv")


def etat_cible(c, ident, instant):
    """État physique d'une cible à la date du pas, non sa piste observée."""
    if ident == "bord":
        return _position_bord(c, instant)
    from societe import navires as N
    from . import carte as CA
    n = navire_cible(c, ident)
    if n is None:
        return None
    if N.en_derive(n) and "instant" in n["deviation"]:
        return etat_a(c, n["deviation"], instant)
    n = N.tracer(c.societe, n)
    mois = date_mois(c, instant)
    p = mul(CA.situer(c, n, mois), UA)
    v = sub(mul(CA.situer(c, n, date_mois(c, instant + 1)), UA), p)
    return p, v


def rayon_cible(c, ident):
    from . import impacts as I, chantier_naval as CN
    if ident == "bord":
        return I.rayon(c.vaisseau)
    n = navire_cible(c, ident)
    q = c.societe.get("coques", {}).get(n.get("coque")) if n else None
    return I.rayon(CN.dessiner(c.societe, c.bord.monde, q)) if q and not q.get("fin") else None


def etat_projectile(c, f, instant):
    """Echantillon physique privé, jamais une observation.

    Une salve de route reste agrégée : on n'invente pas les positions de ses
    charges individuelles. En dehors de sa durée de vol elle n'est pas une
    cible de collision, même si sa fiche est encore en attente de résolution.
    """
    if f["mode"] == "detail" and f["instant"] == instant:
        return tuple(f["p"]), tuple(f["v"])
    if f["mode"] == "route" and f["nombre"] > 0:
        jour = 1 + instant / H.JOUR
        if f["jour"] <= jour <= f["arrive"]:
            from . import tirs as TI
            return TI.etat_vol(f, jour)
    return None


def preparer_projectiles(c):
    """Positions au début du pas. Mémoire transitoire de calcul, non sauvegardée."""
    ids = {cible_projectile(p) for p in projectiles(c).values()
           if p["mode"] == "detail" and not p.get("terminal")}
    tirs = [p for p in projectiles(c).values() if p['mode'] == 'tir_direct' and not p.get('terminal')]
    if tirs:
        from . import tirs_directs as TD
        ids.update(TD.candidats(c))
        ids.update(p['cible'] for p in tirs if not TD.vers_salve(p))
    avant = {i: etat_cible(c, i, H.instant(c)) for i in ids if i is not None}
    # Échantillons temporaires pour les collisions, pas un état sauvegardé.
    cibles = {p["cible"] for p in projectiles(c).values() if p["mode"] == "contre" and p["etat"] == "actif"}
    if tirs:
        cibles.update(p['cible'] for p in tirs if TD.vers_salve(p))
    for ident in cibles:
        f = projectiles(c).get(ident)
        if f and (etat := etat_projectile(c, f, H.instant(c))) is not None:
            avant["projectile", ident] = etat
    return avant


def avancer_projectiles(c, avant):
    """Tout projectile non encore avancé vit ce pas dans le monde.

    Un solveur détaillé peut avoir avancé la fiche à la date du pas, avec
    guidage et interception. On ne la rejoue pas. L'identifiant de sélection
    tactique n'est pas un droit de propriété sur la vie du projectile.
    """
    fin = H.instant_du_pas(c)
    for p in list(projectiles(c).values()):
        if p["mode"] == "leurre":
            from . import leurres as L
            L.avancer(c, p, fin)
        elif p['mode'] == 'ecran_leurres':
            from . import contre_mesures as CM
            CM.expirer(c, p, fin)
        elif p["mode"] == "detail" and not p.get("terminal") and p["instant"] < fin:
            from .projectiles import avancer_sans_guidage
            ident = cible_projectile(p)
            avancer_sans_guidage(c, p, fin, avant.get(ident))
    # Les tirs directs lisent les salves après leur déplacement. Le lecteur
    # actif peut avoir déjà traité un tir au même instant, sans le rejouer.
    from . import tirs_directs as TD
    for p in list(projectiles(c).values()):
        if p['mode'] == TD.MODE:
            TD.avancer(c, p, fin, avant)
    # Toutes les cibles ont vécu le pas. La date de chaque contre protège
    # d'une seconde application si le solveur détaillé l'a déjà traité.
    from . import interceptions as IN
    for p in list(projectiles(c).values()):
        if p["mode"] == "contre":
            IN.avancer(c, p, fin, avant.get(("projectile", p["cible"])))
    from . import drones_monde as DM
    DM.avancer(c)


def resoudre_contacts(c):
    """Après engagement de la date, appliquer les contacts établis une fois."""
    from . import impacts as I
    for p in list(projectiles(c).values()):
        if p["mode"] == "detail" and p.get("terminal"):
            I.resoudre(c, p)
        elif p["mode"] == "tir_direct" and p.get("terminal"):
            from . import tirs_directs as TD
            TD.resoudre(c, p)


def pas_detail(c):
    from . import leurres as L, drones_monde as DM
    t = H.instant(c)
    return DM.pas_detail(c) or any((p["mode"] in ("detail", "tir_direct") and not p.get("terminal")) or
               (p["mode"] == "leurre" and L.a_avancer(p, t)) or
               (p["mode"] == "contre" and p["etat"] == "actif") for p in projectiles(c).values())
