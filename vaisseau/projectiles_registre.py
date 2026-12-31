"""Le solveur de salves détaillées agit sur les enregistrements du monde.

La vue d'un engagement est une sélection d'identifiants, pas une liste de
projectiles propriétaire. Seuls les liens vers les opérateurs du calcul sont
transitoires. Les positions et états physiques sont sérialisables en SI.
"""
from copy import deepcopy
from chantier import horloge as H, registre_spatial as RS
from chantier import projectiles as P
from chantier import liaisons_salves as LS
from chantier.projectiles import SalveRegistre
from chantier.salves import Salve, ATTENTE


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
            if p.get("engagement") == self.identifiant and p["mode"] == "detail" and not p.get("terminal"):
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
             "etat": deepcopy({k: v for k, v in vars(s).items() if k not in SalveRegistre._coordonnees | SalveRegistre._liens | {"id", "attend"}})}
        RS.enregistrer(self.c, p)
        vue = self.vue(p)
        for k in SalveRegistre._liens:
            setattr(vue, k, getattr(s, k))
        lanceur = 'bord' if source is getattr(self.b, 'nous', None) else next(
            (i for a, i in self.b.ancrage.acteurs.items() if source is a.eux), None)
        vue.charger_piste_de_depart(lanceur)
        LS.raccorder(self.c, p, lanceur)
        return vue

    def remove(self, s):
        RS.retirer(self.c, s.fiche)
        self._vues.pop(s.id, None)

    def avancer(self, s):
        fiche = s.fiche
        cible = RS.cible_projectile(fiche)
        P.avancer(self.c, fiche, H.instant_du_pas(self.c), H.echantillons_du_pas(self.c).get(cible))
        if fiche.get('terminal') or s.id not in RS.projectiles(self.c):
            self._vues.pop(s.id, None)

    def liberer(self):
        """Fin de la prise en charge détaillée : les objets restent dans le monde."""
        for s in list(self):
            # Retirer une sélection de calcul n'est ni perdre une liaison
            # physique ni modifier le programme embarqué.
            s.fiche["engagement"] = None
        self._vues.clear()
