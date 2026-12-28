"""Pont local vers le registre des voyages, pas un deuxième monde.

Premier périmètre : engagement direct d'un contact réel, sans autres acteurs.
Le plan tactique est celui du vecteur position/élan relatif initial. Le moteur
historique reste plan ; les groupes non coplanaires et la sauvegarde en cours
d'engagement demandent encore leur propre raccord.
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
        b.vref = v.vitesse
        b.nous.vx = b.nous.vy = 0.0
        self.a.eux.x, self.a.eux.y = dot(dp, b.ex) / 1000, dot(dp, b.ey) / 1000
        self.a.eux.vx, self.a.eux.vy = dot(dv, b.ex) / 1000, dot(dv, b.ey) / 1000
        # Recaler les pistes initiales déjà existantes, sans créer de connaissance
        # supplémentaire ni modifier les identifications ou la délégation.
        from .regards import Fantome
        self.a._trace_lui = Fantome(self.a.eux, 0)
        for acteur, piste in self.a.pistes.items():
            piste.revoir(acteur, 0)
        nez = qrot(v.attitude, b.sim.plan.axe)
        b.nez = degrees(atan2(dot(nez, b.ey), dot(nez, b.ex))) % 360
        self.inscrire(b)

    def position(self, b, point):
        return add(b.sim.vol.position, mul(add(mul(b.ex, point.x-b.nous.x), mul(b.ey, point.y-b.nous.y)), 1000))

    def vitesse(self, b, point):
        return add(b.sim.vol.vitesse, mul(add(mul(b.ex, point.vx-b.nous.vx), mul(b.ey, point.vy-b.nous.vy)), 1000))

    def inscrire(self, b):
        """Le voyage existant tient la dernière position et le dernier élan.
        En sortie, le mécanisme historique de retour progressif à la route
        reprend ; ce recalcul reste une approximation, à remplacer à terme.
        """
        c = b.carriere.c
        n = N.au_registre(c.societe, {"id": self.id})
        mois = R.mois_du_jour(c.societe, date_bord(c))
        if n is not None and mois < n["arrivee"]:
            n["deviation"] = {"origine": "engagement", "p": list(self.position(b, self.a.eux)),
                              "v": list(self.vitesse(b, self.a.eux)), "depuis": mois,
                              # Conserver au moins la prochaine minute de dérive
                              # (ou la moitié du temps restant si l'arrivée est proche).
                              "jusque": min(mois + 60 / (86400 * H.MOIS), (mois + n["arrivee"]) / 2)}

    def carte_connue(self, b, carte):
        """La vue publique ne reçoit jamais la position cachée du moteur."""
        from .mobile import Mobile
        contacts = {x["id"]: x for x in b.vue_adverses()}
        x = contacts.get(self.a.id)
        if not x or x.get("fin") == "detruit":
            carte["navires"] = [n for n in carte["navires"] if n["id"] != self.id]
            return
        p = mul(self.position(b, Mobile(x["x"], x["y"], x["vx"], x["vy"])), 1/UA)
        for n in carte["navires"]:
            if n["id"] == self.id:
                n.update(zip(("x", "y", "z"), p))
                n["distance"] = round(x["distance"] * 1000 / UA, 4)
                n["delai"] = round(CA.minutes(x["distance"] * 1000 / UA), 2)
                n["vitesse"] = round(norme(self.vitesse(b, Mobile(x["x"], x["y"], x["vx"], x["vy"]))) / 1000, 1)
                n["vu"] = "dernière piste" if x["perdu"] else "capteurs"
                if x["perdu"]:
                    n["fiabilite"] = min(n["fiabilite"], 50)
                # Une route du moteur ne devient pas un renseignement nouveau.
                n["trace"] = [list(p)]
