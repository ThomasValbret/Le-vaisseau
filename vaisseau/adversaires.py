"""Plusieurs vaisseaux dans une même bataille, et le convoi que l'on protège.

Chaque vaisseau est un Batiment, voir batiments.py : sa place, son élan, ses tubes, sa chaleur, ses yeux, et ce qu'il croit savoir.
Les règles d'espace.py, regards.py, veille.py et escadrille.py parlent toujours de « lui » : ici, on dit duquel il s'agit.
Hors d'une règle qui les passe en revue, « lui » est celui que le bord vise.

batiments : tous ; adversaires : ceux qui sont contre nous, vifs s'ils se battent encore. Seul ou à dix, avec ou sans escorte, les
règles sont les mêmes : ce que l'on sait de chacun est dans identification.py, ce que les autres se font entre eux dans melee.py.

Les adversaires se parlent : ce que l'un voit, les autres l'apprennent, et deux paires d'yeux écartées mesurent mieux
notre distance. Leur défense couvre leurs voisins, puisqu'elle tire sur tout ce qui passe à sa portée.
"""

from math import cos, hypot, radians, sin

from .batiments import CONTRE_NOUS, EN_FACE, LETTRES, NEUTRE, NOUS, Batiment, gabarit
from .bord import Bord
from .mobile import Mobile
from .moteur import ECHELLE, OrdreInvalide

SORTIES = ("detruit", "rupture", "retourne", "treve")   # ce qui met un vaisseau hors du combat, pas nous
SOURD = 500              # au-delà de cette perte d'électronique, sur 1000, il n'entend plus les siens
MIEUX = .6               # un officier ne change de cible que pour une autre nettement plus pressante
FORMATION = 800, 3200    # km : l'écart entre un meneur et ceux qui l'accompagnent
AVANT_GARDE = 9000, 16000   # km : ce que l'éclaireur d'une escorte prend d'avance
RANG = 60                # km entre deux cargos ; ils se serrent d'autant plus que nous couvrons le convoi

# Ce que chaque vaisseau a en propre. Bataille lit et écrit ces noms chez celui dont on parle.
CHAMPS = ("adversaire", "lui", "armes", "renfort", "controle", "ennemi", "eux", "f", "cap_lui", "tubes_lui", "sourd", "montures_lui", "acc_lui", "jet_lui", "pret_lui",
          "_salves_lui", "vision_lui", "piste_lui", "piste_nous", "_trace_lui", "_trace_nous", "_doute_lui", "_doute_nous", "vu_lui", "vu_nous", "lot_lui", "lot_lui_t",
          "dupe", "chaud_lui", "_lots_lui", "solution", "solution_lui")


class _Sur:
    """Le temps d'un « with », on parle de cet adversaire-là."""
    __slots__ = ("b", "a")

    def __init__(self, b, a):
        self.b, self.a = b, a

    def __enter__(self):
        self.b._pile.append(self.b._a)
        self.b._a = self.a

    def __exit__(self, *_):
        avant = self.b._pile.pop()
        self.b._a = avant if self.b._pile else self.b.vise


def _champ(nom):
    def lire(self):
        return getattr(self._a, nom)

    def ecrire(self, v):
        setattr(self._a, nom, v)
    return property(lire, ecrire)


class Adversaires:
    """La part de Bataille qui tient la liste des vaisseaux, celui que l'on vise, et le convoi."""

    def _ouvrir_la_liste(self):
        self._a = self.vise = Batiment()
        self.bord = Bord(self)
        self._pile, self.batiments, self.adversaires, self.vifs = [], [self._a], [self._a], [self._a]
        self.feu_ouvert, self.pertes_amies, self.bavures, self.offenses = False, [], {}, []     # bavures : ceux que nos armes ont touchés sans qu'ils nous veuillent du mal ; offenses : ceux que nous visions sciemment
        self.vise_a_la_main = False                  # le capitaine a choisi la cible : l'officier n'en change plus
        self.convoi = []                             # ceux que l'on protège : des Batiment comme les autres, dont on connaît déjà le nom

    def _sur(self, a):
        return _Sur(self, a)

    def _de(self, *adresse):
        """Chaque vaisseau a ses hasards ; ceux du premier ne dépendent pas des autres, ni aucun du nom qu'on lui donne à l'écran."""
        return super()._de(*adresse) if not self._a.n else super()._de(LETTRES[self._a.n], *adresse)

    @property
    def plusieurs(self):
        """Faut-il dire duquel on parle ?"""
        return len(self.presents) - sum(not a.fin for a in self.convoi) > 1

    @property
    def presents(self):
        """Tous ceux qui se battent, ou pourraient le faire, quel que soit leur camp."""
        return [a for a in self.batiments if not a.fin]

    def _nommer(self, a):
        if not self._reconnu(a):
            return f"contact {a.id}"
        return a.lui["nom"] if len(self.batiments) - len(self.convoi) < 2 and a not in self.convoi else f"{a.lui['nom']} {a.id}"

    def _avec(self, mot, a):
        """« le chasseur E », « de l'escorteur F » : mot est le, Le, du ou au."""
        nom = self._nommer(a)
        return ({"le": "l'", "Le": "L'", "du": "de l'", "au": "à l'"}[mot] if nom[0] in "aeiouyéèêâh" else mot + " ") + nom

    # --- Qui l'on vise ---------------------------------------------------------------------------------
    def _adverse(self, id_):
        """Un contact que l'on peut viser : n'importe lequel, ami compris. Les armes ne savent pas qui est qui ; les suites, si."""
        ici = [a for a in self.presents if a.apercu]
        a = next((a for a in ici if a.id == id_), None)
        if not a:
            raise OrdreInvalide("Contacts : " + ", ".join(a.id for a in ici) + ".")
        return a

    def _de_preference(self, a):
        """Cet adversaire s'il se bat encore, sinon celui que le bord vise."""
        return a if a and not a.fin else self.vise

    def _designer(self, a):
        self.vise = a
        if not self._pile:
            self._a = a

    def _changer_de_cible(self, id_):
        a = self._adverse(id_)
        if a is not self.vise:
            self._designer(a)
            self._noter(f"Cible désignée : {self._avec('le', a)}." + (" C'est l'un des nôtres : vos officiers ne tireront pas d'eux-mêmes, il faudra leur en donner l'ordre." if a.avis == "ami" else ""))

    def _urgence(self, a):
        """Plus c'est petit, plus il presse : près de nous, déjà entamé, encore sous nos yeux, à la tête des autres."""
        entame = a.ennemi if self.mesures()["niveau"] > 1 else ECHELLE
        meneur = self._reconnu(a) and a.lui["rupture"] and any(x.suit is a for x in self.vifs)      # qu'il cède, et les siens cèdent avec lui
        return self.nous.distance(a.piste_lui or a.eux) * (.5 + entame / 2 / ECHELLE) * (3 if a.piste_lui else 1) * (.5 if meneur else 1)

    def _meilleure_cible(self):
        """Ce que l'officier de tir viserait. Il ne contredit pas le capitaine, et ne papillonne pas."""
        cibles = self.cibles()
        if not self.plusieurs or self.vise_a_la_main or not cibles:
            return self.vise
        mieux = min(cibles, key=self._urgence)
        if self.vise not in cibles:                  # on visait un inconnu, un neutre ou un ami
            return mieux
        return mieux if self._urgence(mieux) < MIEUX * self._urgence(self.vise) else self.vise

    @staticmethod
    def _un_coup_suffit(a):
        return a.gabarit["blindage"] >= 2 * ECHELLE

    def _ou_tirer(self):
        """Ceux sur qui tirer une salve, dans l'ordre : la cible du bord, puis les plus pressants. Le capitaine a choisi ? Elle seule."""
        if not self.plusieurs or self.vise_a_la_main:
            return [self.vise]
        cibles = self.cibles()
        return [a for a in (self.vise,) if a in cibles] + sorted((a for a in cibles if a is not self.vise), key=self._urgence)

    def _a_portee(self, portee):
        """Celui qu'une tourelle de cette portée peut viser : la cible du bord, sinon le plus proche ; à défaut, la cible du bord."""
        vus = [a for a in self.cibles() if not a.piste_lui and self._distance_piste(self.bord, a) < portee]
        return self.vise if self.vise in vus or not vus else min(vus, key=lambda a: self._distance_piste(self.bord, a))

    def _le_plus_dangereux(self):
        """Celui dont on passera le plus près, compté en portées de ses armes : c'est de lui qu'il faut s'écarter."""
        from .espace import croisement
        if not self.plusieurs:
            return self.vise

        def marge(a):
            t, passe = croisement(self.nous, a.piste_lui or a.eux)
            return (not t, passe / max((self.arme_lui(x)["portee"] for x in a.montures_lui), default=1))
        return min(self.inquietants(), key=marge)

    def _repere(self):
        """Celui par rapport à qui l'on manœuvre."""
        return self._de_preference(next((a for a in self.presents if a.id == self.cap.get("de")), None))

    # --- Les amener, les sortir ----------------------------------------------------------------------------
    def _amener(self, cles, armes):
        """Les autres adversaires. Un suiveur se tient près du premier ; un autre vaisseau arrive de son côté."""
        chef = self.adversaires[0]
        for n, cle in enumerate(cles, 1):
            if n >= EN_FACE:
                raise OrdreInvalide(f"Au plus {EN_FACE} adversaires.")
            a = Batiment(n, chef if (cle.get("cle") if isinstance(cle, dict) else cle) == "suiveur" else None)
            self.adversaires.append(a)
            self.batiments.append(a)
            with self._sur(a):
                self._habiller(cle, armes)
                angle, loin = radians(self._de("place") % 360), FORMATION[0] + self._de("ecart") % (FORMATION[1] - FORMATION[0])
                if a.suit:
                    lieu = Mobile(chef.eux.x + cos(angle) * loin, chef.eux.y + sin(angle) * loin, chef.eux.vx, chef.eux.vy)
                else:                                # il se présente à moins de 40 degrés du premier, à la même distance
                    x, y = chef.eux.x, chef.eux.y
                    biais = radians(10 + self._de("biais") % 30) * (1 if self._de("bord") % 2 else -1)
                    lieu = Mobile(x * cos(biais) - y * sin(biais), x * sin(biais) + y * cos(biais), chef.eux.vx * cos(biais), chef.eux.vx * sin(biais))
                self._dresser(a.gabarit["fiche"], lieu)
                self._ouvrir_ses_yeux()
        self.vifs = list(self.adversaires)

    def _habiller(self, cle, armes):
        """Donne son gabarit au vaisseau dont on parle : un nom connu, ou un dictionnaire, voir batiments.gabarit."""
        from .materiel import armer
        g = self._a.gabarit = gabarit(cle)
        self.adversaire, self.armes, self.renfort, self.controle, self.ennemi = g["cle"], armes, 0, 0, ECHELLE
        self.lui = armer(g["table"], armes)

    def _accompagner(self, allies, neutres, cargos=()):
        """Notre escorte, ceux qui passaient par là, et ceux que nous protégeons. Ils viennent au monde comme les autres ; seul leur camp diffère."""
        for camp, cle in [*((NOUS, k) for k in allies), *((NEUTRE, k) for k in neutres)]:
            n = len(self.batiments)
            if n >= len(LETTRES):
                raise OrdreInvalide(f"Au plus {len(LETTRES)} vaisseaux dans une bataille.")
            a = Batiment(n, None, camp)
            self.batiments.append(a)
            with self._sur(a):
                self._habiller(cle, "missiles")
                chef, rang = self.adversaires[0].eux, sum(x.camp == camp for x in self.batiments)
                if camp == NOUS:                     # le deuxième part en avant-garde, les autres restent sur nos flancs
                    bas, haut = AVANT_GARDE if rang == 2 else FORMATION
                    loin, angle = bas + self._de("ecart") % (haut - bas), radians(self._de("place") % 60 - 30 + (0 if rang == 2 else 110 * (1 if rang % 2 else -1)))
                    ux, uy = chef.x / (hypot(chef.x, chef.y) or 1), chef.y / (hypot(chef.x, chef.y) or 1)
                    a.place = (ux * cos(angle) - uy * sin(angle)) * loin, (ux * sin(angle) + uy * cos(angle)) * loin
                    lieu = Mobile(self.nous.x + a.place[0], self.nous.y + a.place[1], self.nous.vx, self.nous.vy)
                    a.apercu = rang == 2 or a.gabarit["su"] != "inconnu"      # à côté de nous, personne n'a encore cherché des yeux celui que l'on n'attendait pas
                else:                                # il coupe la route, entre eux et nous
                    part, biais = .35 + self._de("part") % 300 / 1000, 8000 + self._de("biais") % 9000
                    cote = 1 if self._de("bord") % 2 else -1
                    lieu = Mobile(chef.x * part, chef.y * part + biais * cote, chef.vx * .3, -cote * (2 + self._de("allure") % 5))
                self._dresser(a.gabarit["fiche"], lieu)
                self._ouvrir_ses_yeux()
        self._former_convoi(cargos)
        self._ouvrir_les_pistes()
        self._nommer_les_contacts()

    def _finir(self, issue, texte):
        """Un vaisseau qui sort ne finit le combat que s'il était le dernier d'en face."""
        if issue in SORTIES and len(self.batiments) > 1:
            return self._retirer(self._a, issue, texte)
        super()._finir(issue, texte)
        if not self.vise.contre_nous:                # le compte rendu parle de celui d'en face
            self._designer(max(self.vifs, key=lambda a: (not a.n, a.ennemi), default=self.adversaires[0]))

    def rendre(self):
        if not self.vise.contre_nous and self.vifs:
            self._designer(self.vifs[0])
        super().rendre()

    def _retirer(self, a, issue, texte):
        chef = self.adversaires[0]
        a.fin = issue
        self._apprendre_la_sortie(a, texte)
        obeissent = [x for x in self.vifs if x.suit is a and not x.fin] if issue != "detruit" else []
        for x in obeissent:
            x.fin = issue
        if obeissent:
            self._noter("Ceux qui le suivaient coupent leurs feux avec lui.")
        self.vifs = [x for x in self.vifs if not x.fin]
        if not self.vifs:
            self._designer(chef)
            self.fin = chef.fin
            return
        if issue in ("retourne", "treve"):           # il rappelle ce qu'il avait en vol
            for s in list(self.salves):
                if s.camp != "nous" and s.adv and s.adv.fin and s.adv.fin != "detruit":
                    self.salves.remove(s)
        if self.vise.fin:
            self.vise_a_la_main = False
            self._designer(min(self.inquietants(), key=self._urgence))
            self._noter(f"Cible désignée : {self._avec('le', self.vise)}.")
        self._oublier_ses_buts(a)
        self._reorienter([s for s in self.salves if s.camp == "nous" and not s.tireur and s.adv and s.adv.fin])

    def _reorienter(self, salves, vers=None, choisi=False):
        """Nos salves privées de but en prennent un autre, si quelqu'un les guide encore. Leur élan, lui, ne change pas."""
        vers = vers or self.vise
        if not self._tirable(vers, choisi):
            for s in salves:
                self.salves.remove(s)
                self._noter(f"Salve {s.id} : plus rien à viser, elle se détruit.")
            return
        for s in salves:
            with self._sur(vers):
                if self._tenue(s):
                    s.adv, s.retour, s.sciemment = vers, False, choisi and self._sciemment(vers)
                    self._noter(f"Salve {s.id} : réorientée vers {self._avec('le', vers)}.")
                else:
                    self.salves.remove(s)
                    self._noter(f"Salve {s.id} : plus rien à viser, elle se détruit.")

    # --- Ils se parlent ---------------------------------------------------------------------------------------
    def _entendent(self, camp):
        """Ceux de ce camp dont la liaison tient : l'électronique marche, et notre bruit ne la couvre pas."""
        return [a for a in self.vifs if a.camp == camp and a.sourd < SOURD and not self._couvert(a)]

    def _se_prevenir(self):
        """À chaque regard : celui qui nous voit le dit aux autres."""
        for camp in CONTRE_NOUS:
            lies = self._entendent(camp)
            if len(lies) > 1:
                for a in lies:
                    self._parler(a)
            for a in lies:
                if a.piste_nous and any(not x.piste_nous and x.vu_nous == self.instant for x in lies):
                    with self._sur(a):
                        self._etre_vus()

    def _yeux_amis(self, sig, gene):
        """(vues, parallaxe) que lui apportent les autres adversaires qui l'entendent."""
        from objets import detection as D
        from objets.catalogue import OBJETS
        from .veille import BASE_UTILE
        moi, vues, parallaxe = self._a, [], 0.0
        if len(self.vifs) < 2 or moi.sourd >= SOURD:
            return vues, parallaxe
        ax, ay, _, _ = moi.eux.vers(self.nous)
        for a in self._entendent(moi.camp):
            if a is moi:
                continue
            with self._sur(a):
                eclaire, d = self._il_eclaire(), self.distance()
                siennes = [self._un_oeil(x, sig, d, a.vision_lui["sues"], gene, (ECHELLE - a.sourd) / ECHELLE) for x in a.vision_lui["yeux"] if eclaire or OBJETS[x].details["mode"] == "passif"]
            bx, by, _, _ = a.eux.vers(self.nous)
            angle = abs(ax * by - ay * bx) / ((hypot(ax, ay) * hypot(bx, by)) or 1)
            vues += siennes
            parallaxe = max(parallaxe, angle / BASE_UTILE * max((v[0] for v in siennes), default=0))
        return vues, parallaxe

    def restant(self):
        """Ce qui leur reste de moyens, sur 1000 : chacun compte pour ses tubes au départ."""
        return sum(len(a.tubes_lui) * a.ennemi * (not a.fin) for a in self.adversaires) // (sum(len(a.tubes_lui) for a in self.adversaires) or 1)

    def _pression(self):
        """L'intrusion que nous subissons : le plus fort des pirates d'en face, et un quart de l'effort des autres."""
        forces = sorted((a.lui["intrusion"] for a in self.vifs), reverse=True)
        return sum(forces[:1]) + sum(forces[1:]) // 4

    def gene(self):
        r = 0
        for a in self.vifs:
            with self._sur(a):
                r = max(r, super().gene())
        return r

    # --- Le convoi --------------------------------------------------------------------------------------------
    def _former_convoi(self, cargos):
        """Serrés autour de nous quand nous volons au milieu d'eux, étirés sinon. Partis avec nous, ils n'ont pas à dire qui ils sont."""
        pas = RANG * (1 + 4 * self.couverture / ECHELLE)
        for i, cle in enumerate(cargos):
            n = len(self.batiments)
            if n >= len(LETTRES):
                raise OrdreInvalide(f"Au plus {len(LETTRES)} vaisseaux dans une bataille.")
            a = Batiment(n, None, NOUS)
            a.id = f"C{i + 1}"
            a.place = -pas * (1 + i // 2), pas * (1 if i % 2 else -1)
            self.batiments.append(a)
            self.convoi.append(a)
            with self._sur(a):
                self._habiller(cle, "missiles")
                self._dresser(a.gabarit["fiche"], Mobile(self.nous.x + a.place[0], self.nous.y + a.place[1], self.nous.vx, self.nous.vy))
                self._ouvrir_ses_yeux()

    def _choisir_but(self, s):
        """Sa proie. Tirée sur nous, une salve peut prendre l'un de ceux qui volent à côté : de si loin, on ne choisit guère. Encore faut-il qu'il le suive."""
        s.but = self._a.proie
        if s.but is not self.bord:
            return
        restent = [a for a in self.convoi if not a.fin and not self._a.pistes[a].perdue]
        if restent and self._reussit(self.couverture, "convoi", s.id):
            s.but = restent[self._de("quel cargo", s.id) % len(restent)]

    def _compter_convoi(self):
        self.cargos -= 1
        self._noter(f"Un cargo est perdu, il en reste {self.cargos}.")

    # --- Ce que le capitaine en voit --------------------------------------------------------------------------
    def vue_adverses(self):
        """Tous les contacts, amis compris : ils passent par les mêmes capteurs, et seul leur avis les distingue."""
        from .espace import croisement
        r = []
        for a in self.batiments:
            if not a.apercu or a in self.convoi:
                continue
            with self._sur(a):
                lui = self.cible()
                t, passe = croisement(self.nous, lui)
                r.append({"id": a.id, "nom": self._nommer(a), "x": lui.x, "y": lui.y, "vx": lui.vx, "vy": lui.vy, "flou": self.flou_lui(), "perdu": bool(a.piste_lui) and not a.fin,
                          "etat": self._etat_lui() if not a.piste_lui or a.fin else "perdu de vue", "distance": round(self.nous.distance(lui)), "croisement": {"dans": round(t), "distance": round(passe)},
                          "vise": a is self.vise, "solution": a.solution, "controle": a.controle, "suit": a.suit.id if a.suit and self._reconnu(a) else None, **self._vue_avis(a), "fin": a.fin,
                          "portee": max((self.arme_lui(x)["portee"] for x in a.montures_lui), default=None) if self.mesures()["niveau"] > 1 and self._reconnu(a) else None})
        return r

    def vue_convoi(self):
        return [{"id": a.id, "x": a.x, "y": a.y, "distance": round(self.nous.distance(a)), "perdu": bool(a.fin), "etat": a.ennemi} for a in self.convoi]


for _nom in CHAMPS:
    setattr(Adversaires, _nom, _champ(_nom))
