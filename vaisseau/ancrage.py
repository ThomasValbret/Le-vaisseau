"""Projection du registre des voyages dans le plan de calcul tactique.
Les positions et vitesses SI des contacts réels sont seules faisant autorité.
"""
from math import atan2, degrees

from chantier import alentours as AL, carte as CA, histoire as H
from chantier.spatial3d import add, cross, dot, mul, norme, qrot, sub, unit
from chantier.transferts import UA
from societe import navires as N, orbites as R


def date_bord(c):
    """Jour fractionnaire réel, y compris les secondes entre deux quarts."""
    return c.jour + AL.heure(c)


def capturer(c, n):
    """État mondial du contact avant une éventuelle rupture d'escorte."""
    if not (c.vie.get("solaire") or {}).get("vol_solaire"):
        return None
    from chantier import registre_spatial as RS, horloge as HEURE
    if N.en_derive(n) and "instant" in n["deviation"]:
        p, v = RS.etat_a(c, n["deviation"], HEURE.instant(c))
        return {"id": n["id"], "coque": n["coque"], "p": p, "v": v}
    n = N.tracer(c.societe, n)
    jour = date_bord(c)
    t = R.mois_du_jour(c.societe, jour)
    p = mul(CA.situer(c, n, t), UA)
    # Même interpolation de route que la carte, dérivée à une seconde.
    v = sub(mul(CA.situer(c, n, R.mois_du_jour(c.societe, jour + 1 / 86400)), UA), p)
    return {"id": n["id"], "coque": n["coque"], "p": p, "v": v}


class Ancrage:
    def __init__(self, bataille, etat):
        b = bataille
        v = b.sim.vol
        self.id = etat["id"]
        self.a = b.adversaires[0]
        dp, dv = sub(etat["p"], v.position), sub(etat["v"], v.vitesse)
        b.ex = unit(dp) if norme(dp) else b.ex
        transversal = sub(dv, mul(b.ex, dot(dv, b.ex)))
        if norme(transversal) > 1e-8:
            b.ey = unit(transversal)
        else:
            b.ey = unit(cross((0, 0, 1) if abs(b.ex[2]) < .9 else (0, 1, 0), b.ex))
        from chantier import registre_spatial as RS, horloge as HEURE
        self.repere = RS.Repere(v.position, b.ex, b.ey)
        c = b.carriere.c
        b.nous = RS.Projection(self.repere, lambda: (b.sim.vol.position, b.sim.vol.vitesse))
        captures = {x["coque"]: x for x in [etat, *etat.get("compagnons", ())] if x}
        self.acteurs = {}
        for a in b.batiments:
            coque = a.gabarit.get("coque")
            x = captures.get(coque)
            if x is None and coque and (n := N.voyage(c.societe, coque)):
                x = capturer(c, n)
            if x is None:
                # Figurants historiques : aucune usurpation d'une coque réelle.
                continue
            n = N.au_registre(c.societe, x)
            if n is None:
                continue
            n["deviation"] = {"origine": "engagement", "p": list(x["p"]), "v": list(x["v"]),
                              "instant": HEURE.instant(c), "depuis": RS.date_mois(c)}
            a.eux = RS.MobileRegistre(c, self.repere, n["deviation"])
            self.acteurs[a] = n["id"]
        from .regards import Fantome
        for a in b.batiments:
            a._trace_lui = Fantome(a.eux, b.instant)
            for acteur, piste in a.pistes.items():
                piste.revoir(acteur, b.instant)
        nez = qrot(v.attitude, b.sim.plan.axe)
        b.nez = degrees(atan2(dot(nez, b.ey), dot(nez, b.ex))) % 360

    def position(self, b, point):
        return self.repere.place(point.x, point.y, getattr(point, "z", 0))

    def vitesse(self, b, point):
        return self.repere.vecteur(point.vx, point.vy, getattr(point, "vz", 0))

    def carte_connue(self, b, carte):
        """La vue publique ne reçoit jamais la position cachée du moteur."""
        contacts = {x["id"]: x for x in b.vue_adverses()}
        for a, identifiant in self.acteurs.items():
            x = contacts.get(a.id)
            if not x or x.get("fin") == "detruit":
                carte["navires"] = [n for n in carte["navires"] if n["id"] != identifiant]
                continue
            p = mul(self.repere.place(x["x"], x["y"], x.get("z", 0)), 1/UA)
            for n in carte["navires"]:
                if n["id"] == identifiant:
                    n.update(zip(("x", "y", "z"), p))
                    n["distance"] = round(x["distance"] * 1000 / UA, 4)
                    n["delai"] = round(CA.minutes(x["distance"] * 1000 / UA), 2)
                    n["vitesse"] = (round(norme(self.repere.vecteur(x["vx"], x["vy"], x.get("vz", 0))) / 1000, 1)
                                     if x.get("vitesse_connue", True) else None)
                    n["vu"] = "dernière piste" if x["perdu"] else "capteurs"
                    if x["perdu"]:
                        n["fiabilite"] = min(n["fiabilite"], 50)
                    n["trace"] = [list(p)]
