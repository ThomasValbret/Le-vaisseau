"""Ce que les vaisseaux se font entre eux, quand nous ne sommes pas seuls en face d'eux.

Un escorteur et un corsaire se cherchent, se suivent, se tirent dessus et se défendent exactement comme ils le font avec nous :
mêmes signatures, mêmes yeux, mêmes missiles, mêmes chances. Chacun choisit sa proie parmi ce qu'il suit, et l'escorte tient en
plus à une consigne. Rien de cela ne s'affiche, sauf ce que nos capteurs ou une liaison nous en apprennent.
"""

from objets import detection as D
from objets.catalogue import OBJETS

from .adversaires import MIEUX
from .batiments import EUX, LETTRES, NOUS
from .moteur import ECHELLE
from .regards import PERDUE, REGARD, Fantome

CONSIGNES = {
    "riposte": {"nom": "riposter", "texte": "ne tirer qu'une fois le feu ouvert, par eux ou par nous"},
    "libre": {"nom": "feu libre", "texte": "tirer sur tout ce qu'ils savent hostile, dès qu'ils le peuvent"},
    "retenue": {"nom": "ne pas tirer", "texte": "arrêter les missiles, et rien d'autre"},
    "repli": {"nom": "se retirer", "texte": "s'éloigner sans tirer"},
}
DEVANT = .8              # nous restons leur but : ils nous croient un peu plus près que nous ne sommes


class Piste:
    """Ce qu'un vaisseau sait d'un autre : la même chose que ce que nous savons d'eux, voir regards.py."""

    def __init__(self, a, t):
        self.trace, self.vu, self.perdue, self.solution = Fantome(a.eux, t), t, None, 300     # trace : le dernier élan vu, prolongé ; perdue : ce fantôme, quand il ne suit plus que lui
        self.doute = False                           # un point dans le ciel n'est pas une piste : pour nous retrouver, il lui en faut deux de suite

    def revoir(self, a, t):
        self.trace, self.vu, self.perdue = Fantome(a.eux, t), t, None


class Melee:
    """La part de Bataille où les autres vaisseaux se battent entre eux."""

    def _meler(self):
        """Des amis ou des neutres sont là : plus personne ne porte son camp sur le dos."""
        self.mele, self.pertes_amies, self.bavures = True, [], {}
        ordre = sorted((a for a in self.batiments if a not in self.convoi), key=lambda a: self.p._hasard("combat", "nom", LETTRES[a.n]))
        for id_, a in zip(LETTRES, ordre):
            a.id, a.avis, a.confiance, a.source = id_, "inconnu", 0, "rien encore"
        self.vise = min((a for a in ordre if a.apercu), key=self._urgence)       # le bord vise l'écho le plus pressant ; il ne sait pas encore lequel est l'ennemi

    def _nouvelle_piste(self, a):
        return Piste(a, 0)

    def _ouvrir_les_pistes(self):
        """Ce que chaque camp sait de l'autre au départ. Seuls en face d'eux, il n'y a personne d'autre à suivre."""
        self.a_suivre = any(a.camp == NOUS for a in self.batiments)
        for a in self.batiments:
            a.pistes.update({x: Piste(x, 0) for x in self.batiments if {x.camp, a.camp} == {NOUS, EUX}})

    # --- Se voir -----------------------------------------------------------------------------------------
    def _se_regarder(self):
        ici = self.presents
        for m in ici:
            for a, p in m.pistes.items():
                if a is not self.bord:               # nous regarder, c'est regards.py : il y a nos sosies et notre brouillage
                    p.trace.glisser()
        if self.t % REGARD:
            return
        signatures = {}
        for a in ici:
            with self._sur(a):
                signatures[a] = a.signature(self)
        vus = {}                                     # {camp: ceux que l'un d'eux voit à l'instant, et peut dire aux autres}
        parlent = {EUX: self._entendent(), NOUS: [a for a in self.relies if not a.fin]}
        for m in ici:
            v, part = m.vision_lui, (ECHELLE - m.sourd) / ECHELLE
            with self._sur(m):
                eclaire = self._il_eclaire()
                for a, p in m.pistes.items():
                    if a.fin or a is self.bord:
                        continue
                    d = m.eux.distance(a.eux)
                    vues = [self._un_oeil(x, signatures[a], d, v["sues"], 0, part) for x in v["yeux"] if eclaire or OBJETS[x].details["mode"] == "passif"]
                    rate = 1.0
                    for chance, _, _ in vues:
                        rate *= 1 - chance
                    if not v["etape"] or self._reussit(round(1000 * (1 - rate)), "voit", LETTRES[a.n], self.t):
                        p.revoir(a, self.t)
                        if m in parlent[m.camp]:
                            vus.setdefault(m.camp, set()).add(a)
                    elif self.t - p.vu >= PERDUE and not p.perdue:
                        p.perdue = p.trace
                    p.solution += ((0 if p.perdue else self._resoudre(vues)) - p.solution) // 2
        for camp, eux in vus.items():
            for m in parlent[camp]:
                for a in eux:
                    m.pistes[a].revoir(a, self.t)
        for m in ici:
            m.proie = self._choisir_proie(m)

    @staticmethod
    def _resoudre(vues):
        from .veille import solution
        return solution(vues)

    # --- Choisir -------------------------------------------------------------------------------------------
    def _choisir_proie(self, m):
        """Celui sur qui ce vaisseau tire ; None : personne. Eux ont toujours quelqu'un à chercher : nous, faute de mieux."""
        suivis = {a: m.eux.distance(a.eux) for a, p in m.pistes.items() if not a.fin and not p.perdue}
        if m.camp == EUX:
            if self.bord in suivis:                  # tant qu'il nous suit, un cargo n'est qu'un écho à côté de nous, voir _choisir_but
                suivis = {a: d for a, d in suivis.items() if a not in self.convoi} | {self.bord: suivis[self.bord] * DEVANT}
        elif m.camp != NOUS or m.consigne in ("retenue", "repli"):
            return None
        elif m.appui in suivis:                      # un but désigné se passe du reste
            return m.appui
        elif m.consigne == "riposte" and not self.feu_ouvert:
            return None
        if not suivis:
            return self.bord if m.camp == EUX else None
        mieux = min(suivis, key=lambda a: (suivis[a], a.n))
        return m.proie if m.proie in suivis and suivis[mieux] >= MIEUX * suivis[m.proie] else mieux

    def _sa_piste(self):
        """(fantôme s'il a perdu sa proie, ce que vaut sa visée) pour le vaisseau dont on parle."""
        p = self._a.pistes[self._a.proie]
        return p.perdue, p.solution

    # --- Tirer, encaisser ------------------------------------------------------------------------------------
    def _salves_contre(self, a):
        """Ce qui arrive sur ce vaisseau. Eux voient dans chacune des nôtres une menace, comme nous dans chacune des leurs."""
        if a.camp == EUX:
            return [s for s in self.salves if s.camp == "nous" and s.regime != "froid"]
        return [s for s in self.salves if s.but is a or s.camp == "nous" and s.adv is a and s.regime != "froid"]

    def _salves_a_arreter(self):
        """Ce sur quoi tire la défense de celui dont on parle : chacun couvre ses voisins."""
        a = self._a
        if a.camp == EUX:
            return [s for s in self.salves if s.camp == "nous" and (s.regime != "froid" or s.reperee)]
        return [s for s in self.salves if s.camp == "ennemi" and a.camp == NOUS or s.but is a or s.camp == "nous" and s.adv is a and s.regime != "froid"]

    def _oublier_ses_buts(self, a):
        """Un vaisseau sort du combat : les autres cessent de le viser, et les missiles de l'escorte qui couraient vers lui se perdent."""
        for m in self.batiments:
            if m.proie is a:
                m.proie = self.bord if m.camp == EUX else None
            if m.appui is a:
                m.appui = None
        if self.mele and self.appui is a:
            self.appui = None
        self.salves = [s for s in self.salves if not (s.tireur and s.adv is a)]

    def _notre_coup(self):
        """Nos propres tirs viennent de toucher quelqu'un. Ce n'était peut-être pas un ennemi."""
        a = self._a
        if a.camp != EUX:
            self.bavures[a] = self.bavures.get(a, 0) + 1
            if self._repond_sur("poste_radio", a):   # il n'a plus rien à cacher : il crie sur toutes les ondes
                self._parler(a, "poste_radio")
                self._juger_avis(a, *(("presume_ami", 700, "il nous crie de cesser le feu") if a.camp == NOUS else ("neutre", 700, "il crie qu'il est désarmé")))

    def _apprendre_la_sortie(self, a, texte):
        if a in self.convoi:
            self._noter(texte)
            return self._compter_convoi()
        if a.camp == NOUS and a.fin == "detruit":
            self.pertes_amies.append(a)
        if a.apercu:
            self._noter(texte)

    def vues_amies(self, sig):
        """Ce que l'escorte reliée nous montre du contact dont on parle : ses yeux, et l'angle qui donne la distance."""
        lui, vues, places = self._a, [], []
        if not self.mele or not self.relies:
            return vues, places
        for m in self.relies:
            if m is lui or m.fin or lui not in m.pistes or m.pistes[lui].perdue:
                continue
            with self._sur(m):
                eclaire = self._il_eclaire()
            siennes = [self._un_oeil(x, sig, m.eux.distance(lui.eux), m.vision_lui["sues"], 0, (ECHELLE - m.sourd) / ECHELLE)
                       for x in m.vision_lui["yeux"] if eclaire or OBJETS[x].details["mode"] == "passif"]
            if siennes:
                vues += siennes
                places.append((m.eux, max(v[0] for v in siennes)))
        return vues, places
