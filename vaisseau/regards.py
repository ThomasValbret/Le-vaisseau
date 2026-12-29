"""Qui voit qui pendant une bataille, d'après objets/detection.py. Les deux camps suivent les mêmes règles.

On ne tire que sur ce que l'on suit. Une piste perdue continue tout droit dans les écrans : les missiles déjà
partis y courent, et cherchent là-bas une cible qui n'y est peut-être plus. Tirer allume le ciel et nous trahit.

Les règles arrivent peu à peu, avec les technologies du bord (detection.etape). À l'étape 0, chacun voit l'autre.
"""

from math import hypot, sqrt
from chantier.leurres import SOSIE

from objets import detection as D
from objets.catalogue import OBJETS

from .arsenal import MISSILES
from .batiments import NEUTRE, NOUS
from .veille import BROUILLAGES, percer

REGARD = 30              # secondes entre deux regards : une chance vaut pour un regard, pas pour une seconde
PERDUE = 90              # secondes sans rien voir avant de perdre la piste
OEIL_DE_SERIE = "veille_froide"
VIEILLE_OPTIQUE = 0.7    # part de la portée qu'atteint l'optique de série, faute de vrai détecteur
OUVERTURE_TETE = 300     # km : là où une munition ouvre les yeux
VUE_TETE = 900           # km : ce que voit la tête chercheuse ordinaire d'une cible ordinaire
GENRES_LEURRES = {   # canaux : ce que trompe ce largage ; force : ce qu'il vaut là, sur 1000 ; duree : s, None pour celle du lot
    "complet": {"nom": "leurres complets", "canaux": None, "force": 1000, "duree": None, "texte": "un peu de tout, assez longtemps"},
    "feux": {"nom": "feux", "canaux": ("thermique", "optique"), "force": 1700, "duree": 40, "texte": "contre les têtes qui cherchent la chaleur, 40 secondes"},
    "paillettes": {"nom": "paillettes", "canaux": ("radar",), "force": 1700, "duree": 40, "texte": "contre les têtes radar, 40 secondes"},
}
DUREE = {None: 90, "simple": 90, "calibre": 300, "algorithme": 420, "mouvant": 420}   # ce que dure un largage
RADIATEURS = {"sortis": "sortis", "rentres": "rentrés", "orientes": "orientés"}
NOMS = {"thermique": "chaleur", "optique": "reflet", "radar": "écho radar", "emissions": "émissions", "sillage": "sillage", "neutrinos": "neutrinos"}


def equipement(sues, capteurs=0):
    """Ce que ces technologies mettent à bord : {yeux, ombres, leurres, etape, sues}."""
    def ouverts(type_):
        return [o for o in OBJETS.values() if o.type == type_ and o.sur("bord") and o.ouvert(sues)]
    yeux = {}
    for o in sorted(ouverts("detecteur"), key=lambda o: o.ameliorees(sues)["portee"]):
        yeux[o.details["canal"], o.details["mode"]] = o.id           # le meilleur de chaque sorte
    portee = sorted(yeux.values(), key=lambda x: (OBJETS[x].details["mode"] == "actif", -OBJETS[x].valeurs["portee"]))
    passifs = [x for x in portee if OBJETS[x].details["mode"] == "passif"][:2 + capteurs]
    actifs = [x for x in portee if x not in passifs and OBJETS[x].details["mode"] == "actif"][:1 + capteurs]
    lots = [o for o in ouverts("defense") if o.details.get("niveau")]
    return {"yeux": passifs + actifs, "ombres": [o.id for o in sorted(ouverts("furtivite"), key=lambda o: o.valeurs["signature"])[:3]],
            "leurres": max(lots, key=lambda o: list(D.NIVEAUX).index(o.details["niveau"])).id if lots else None, "etape": D.etape(sues), "sues": sorted(sues)}


def equipement_adverse(g, etape):
    """Ce que ce gabarit emploie : ses propres yeux s'il en a, sinon jamais une étape de plus que ce que la partie a montré."""
    if "sues" in g:                      # un vaisseau du monde : il a les siens, déjà bornés par rencontres.dictionnaire
        return {"yeux": list(g["yeux"]), "ombres": list(g["ombres"]), "leurres": g["leurres"], "etape": D.etape(g["sues"]) if etape else 0, "sues": g["sues"], "ia": g["ia"]}
    adversaire = g["cle"]
    yeux = [OEIL_DE_SERIE] + (["gonio", "radar_veille"] if etape >= 2 else []) if g["yeux"] is None else list(g["yeux"])
    ombres = (["coque_peinte"] if etape >= 3 and adversaire in ("corsaire", "chasseur") else []) if g["ombres"] is None else list(g["ombres"])
    return {"yeux": yeux, "ombres": ombres, "leurres": "leurres_mesures" if etape >= 3 and adversaire != "pirate" else None,
            "etape": etape, "sues": [], "ia": g["ia"] if etape >= 4 else 0}


class Fantome:
    """La cible telle que les écrans la montrent : son dernier élan connu."""

    def __init__(self, m, t):
        self.x, self.y, self.vx, self.vy, self.t = m.x, m.y, m.vx, m.vy, t

    def glisser(self):
        self.x += self.vx
        self.y += self.vy

    def vers(self, autre):
        return autre.x - self.x, autre.y - self.y, autre.vx - self.vx, autre.vy - self.vy

    def distance(self, autre):
        return hypot(autre.x - self.x, autre.y - self.y)


class Sosie(Fantome):
    """Un faux vaisseau : il part d'ici sur notre élan, s'écarte en poussant, et rayonne ce que rayonne un vaisseau ordinaire."""

    def __init__(self, id_, m, t, lot, cote):
        super().__init__(m, t)
        self.id, self.lot, self.fin = id_, lot, t + SOSIE["duree"]
        v = hypot(m.vx, m.vy) or 1
        self.ax, self.ay = -m.vy / v * cote * SOSIE["acc"], m.vx / v * cote * SOSIE["acc"]

    def glisser(self, t):
        if t - self.t <= SOSIE["pousse"]:
            self.vx += self.ax
            self.vy += self.ay
        super().glisser()


class Regards:
    """La part de Bataille qui voit et se cache. « nous » : ce que nous savons de lui ; « lui » : ce qu'il sait de nous."""

    def _ouvrir_les_yeux(self, bord):
        self.vision = bord.get("vision") or equipement(set())
        self._ouvrir_ses_yeux()
        self.leurres_genre, self.sosies, self._sosies_lances = "complet", [], 0

    def _ouvrir_ses_yeux(self):
        """Ceux de l'adversaire dont on parle, et ce que chacun croit savoir de l'autre."""
        n = self.vision["etape"]
        self.vision_lui = equipement_adverse(self._a.gabarit, min(4, n + (self.renfort >= 2)) if n else 0)
        if self._a.contre_nous:                              # nous sommes leur premier but
            self._a.bord = self._a.proie = self.bord
            self._a.pistes[self.bord] = self._nouvelle_piste(self.bord)
        self.piste_lui = None                                 # fantôme ; None tant que la piste est bonne
        self._trace_lui = Fantome(self.eux, self.instant)                # le dernier élan vu, prolongé
        self._doute_lui = False                               # un point dans le ciel n'est pas une piste : il en faut deux de suite
        self.vu_lui = self.instant                                       # dernière seconde où nous l'avons vu
        self.lot_lui, self.lot_lui_t = None, 0
        self.dupe = None                                      # le sosie qu'il prend pour nous
        self.solution = 300                                   # ce que nous savons de lui ; voir veille.py
        self.chaud_lui = 400.0                                # sa chaleur : ses tirs et ses moteurs la font monter
        self._lots_lui = 1 if self.vision_lui["leurres"] else 0

    # --- Signatures ------------------------------------------------------------------------------
    def _actifs(self, v):
        return [x for x in v["yeux"] if OBJETS[x].details["mode"] == "actif"]

    def allure(self):
        """Ce que notre vaisseau montre, tel que le lit detection.signature."""
        return {"poussee": self.cap["poussee"] * self.jet_montre(), "chaleur": self.chaleur, "radiateurs": self.ordres["radiateurs"], "actif": False,
                "profil": self.posture == "profil", "modules": self.vision["ombres"], "emet": self.emissions()}

    def emissions(self):
        """Ce que nous disons au ciel : les actifs allumés, le brouillage, et nos liaisons."""
        allumes = [x["objet"] for x in self.appareils if self._est_actif(x) and self._sert(x)]
        return (D.emission(allumes) or 400 if self.actif else 0) + (BROUILLAGES[self.brouillage_mode]["emet"] if self.brouiller else 0) + self.emet_ondes()

    def signature(self):
        return D.signature(self.allure(), True, self.vision["sues"])

    def signature_lui(self):
        v = self.vision_lui
        return D.signature({"poussee": (100 if self.acc_lui > self.f["acc"] / 2000 else 30 if self.acc_lui else 0) * self.jet_lui, "chaleur": min(1000, self.chaud_lui), "modules": v["ombres"],
                            "emet": (D.emission(self._actifs(v)) if self._il_eclaire() else 0) + self.voix_lui(), "brouille": self.armes == "brouilleurs"})

    def _il_eclaire(self):
        """Il n'allume son radar que s'il a perdu ce qu'il cherche, ou de près. Un marchand, lui, n'a rien à cacher."""
        a = self._a
        if a.camp == NEUTRE:
            return bool(self._actifs(self.vision_lui))
        if a.camp == NOUS:                           # l'escorte se tait tant que personne n'a tiré
            return bool(self._actifs(self.vision_lui)) and self.feu_ouvert and a.consigne != "repli" and any(p.perdue or a.eux.distance(x.eux) < 20_000 for x, p in a.pistes.items() if not x.fin)
        return bool(self._actifs(self.vision_lui)) and (self.piste_nous is not None or self.distance() < 20_000)

    def _chance(self, v, eclaire, sig, d, gene=0):
        yeux = [x for x in v["yeux"] if eclaire or OBJETS[x].details["mode"] == "passif"]
        thermique = any(OBJETS[x].details["canal"] == "thermique" for x in yeux)
        rate = 1 - D.chance_detection(yeux, sig, d, v["sues"], gene) / 1000 if yeux else 1.0
        if not thermique:
            rate *= 1 - D.chance_detection([OEIL_DE_SERIE], sig, d / VIEILLE_OPTIQUE) / 1000
        return round(1000 * (1 - rate))

    def distance_vus(self):
        """Distance, en km, où un veilleur ordinaire a une chance sur deux de nous voir : ce que nos machines estiment."""
        return round(D.distance_detection(OEIL_DE_SERIE, self.signature()), -2)

    # --- Le temps -------------------------------------------------------------------------------------
    def _regarder(self):
        for a in self.presents:
            with self._sur(a):
                self._un_regard()
        self._se_regarder()
        if len(self.vifs) > 1 and self.instant % REGARD == 0:
            self._se_prevenir()

    def _un_regard(self):
        self._trace_lui.glisser()
        if self._a.contre_nous:
            self._trace_nous.glisser()
        if self.instant % REGARD:
            return
        vues, parallaxe = self._nos_vues(self.signature_lui())
        self._affiner(vues, parallaxe)
        if self._a.contre_nous:
            self._croire_aux_sosies()
        if not self.vision["etape"] and self._a.apercu:
            self._etudier(self._a)
            return
        d = self.distance()
        rate = 1.0
        for chance, _, _ in vues:
            rate *= 1 - chance
        chance = round(1000 * (1 - rate)) * self._part("capteurs") // 1000
        eclaire = self._eclaire_lui()
        vu = eclaire or self._reussit(chance, "voir", self.instant)
        if vu:
            self._etudier(self._a)
        if not self._a.apercu:                       # personne ne nous l'avait annoncé
            if vu:
                self._decouvrir(self._a)
                self._le_revoir()
            return
        if vu and (not self.piste_lui or self._doute_lui or eclaire):
            self._le_revoir()
        elif vu:
            self._doute_lui = True
            self._noter("Un écho, une fois. Il en faut un second pour savoir que c'est lui.")
        elif self.piste_lui:
            self._doute_lui = False
        elif self.instant - self.vu_lui >= PERDUE:
            self.piste_lui = self._trace_lui
            self._noter(f"Contact perdu : {self._avec('le', self._a)} ne montre plus rien. Il court peut-être encore tout droit.")
        if not self._a.contre_nous:
            return
        vus = self._reussit(self._chance(self.vision_lui, self._il_eclaire(), self.signature(), d, percer(self._bruit(), d)), "vus", self.instant)
        if vus and (not self.piste_nous or self._doute_nous):
            self._etre_vus()
        elif vus or self.piste_nous:
            self._doute_nous = vus
        elif self.instant - self.vu_nous >= PERDUE:
            self.piste_nous = self._trace_nous

    def _le_revoir(self):
        self.vu_lui, self._trace_lui = self.instant, Fantome(self.eux, self.instant)
        if self.piste_lui:
            self.piste_lui, self._doute_lui = None, False
            self._noter(f"Contact : nous suivons de nouveau {self._avec('le', self._a)}.")

    def _etre_vus(self, tir=False):
        """tir : nous avons ouvert le feu. Un sosie ne tire pas : il sait lequel est le vrai."""
        if tir and self.plusieurs:                   # un départ de missiles se voit de partout, et de tous
            for a in self.vifs:
                with self._sur(a):
                    self._etre_suivis(True)
        else:
            self._etre_suivis(tir)

    def _etre_suivis(self, tir):
        self._doute_nous = False
        if tir and self.dupe:
            self.dupe = None
            self._noter("Nos tirs nous désignent : il laisse le sosie.")
        self.vu_nous, self.piste_nous, self._trace_nous = self.instant, None, Fantome(self.nous, self.instant)

    # --- Ce que chacun croit --------------------------------------------------------------------------
    def cible(self):
        """Lui, tel que nos écrans le placent."""
        return self.piste_lui or self.eux

    def _pour(self, salve):
        """Ce que poursuit une salve : la cible suivie, ou son fantôme."""
        if salve.tireur:                             # l'escorte vise avec ses yeux, pas avec les nôtres
            return salve.tireur.pistes[salve.adv].perdue or salve.adv.eux
        if salve.camp == "nous":
            return self.cible()
        if not salve.but or salve.but.perdu:         # ce qu'elle visait n'est plus : elle prend ce qui vole à côté
            salve.but = self.bord
        return salve.but is self.bord and self.dupe or self._a.pistes[salve.but].perdue or salve.but.eux

    def flou_lui(self):
        """Rayon, en km, où il peut se trouver si nous l'avons perdu."""
        return round(self.f["acc"] / 2000 * (self.instant - self.piste_lui.t) ** 2) if self.piste_lui else 0

    def _tete(self, vrai, vise, sig):
        """Chance, sur 1000, que les têtes trouvent leur cible en arrivant. 1000 si la salve a été guidée jusqu'au bout."""
        if vrai is vise:
            return 1000
        d = hypot(vise.x - vrai.x, vise.y - vrai.y)
        portee = VUE_TETE * sqrt(max(1, sig["thermique"]) / D.REFERENCE)
        return round(1000 / (1 + (max(d, OUVERTURE_TETE) / portee) ** 4))

    # --- Leurres -------------------------------------------------------------------------------------------
    def lot(self):
        return D.leurres(self.vision["leurres"], self.vision["sues"]) if self.vision["leurres"] else None

    def duree_leurres(self):
        lot = self.lot()
        return DUREE[lot["niveau"] if lot else None]

    def leurre(self, missile=None, munition=None):
        """Chance, sur 1000, qu'un missile prenne un de nos leurres pour nous, en ce moment. Un feu ne trompe pas un radar :
        missile dit lequel arrive ; None : un missile qui cherche ce que ce largage imite."""
        if self.leurres_jusqu < self.instant:
            return 0
        g = GENRES_LEURRES[self.leurres_genre]
        if g["canaux"] is None:
            return self._leurre_complet()
        sens = (munition if munition is not None else MISSILES[missile]).get("chercheur") or ["thermique"] if missile else g["canaux"]
        # Une tête à plusieurs sens compare : il faut les tromper tous.
        part = (sum(c in g["canaux"] for c in sens) / len(sens)) ** 2
        return min(850, round(min(700, 400 * self._part("leurres") // 1000) * g["force"] / 1000 * part))

    def _leurre_complet(self):
        lot = self.lot()
        if not lot:
            return min(700, 400 * self._part("leurres") // 1000)
        v = self.vision_lui
        depuis = self.instant - (self.leurres_jusqu - self.duree_leurres())
        credit = D.credibilite(lot, depuis, v.get("ia", 0), len(D.canaux(v["yeux"])), self._part("ia"))
        return min(850, (1000 - D.part_sur_le_vrai(lot, credit)) * self._part("leurres") // 1000)

    def _leurrer_lui(self, arrivee):
        """Il largue les siens quand une salve approche."""
        if self._lots_lui and arrivee < 60:
            self._lots_lui -= 1
            self.lot_lui, self.lot_lui_t = D.leurres(self.vision_lui["leurres"]), self.instant
            if self._a.apercu:
                self._noter(f"{self._avec('Le', self._a)} se dédouble : {self.lot_lui['nombre'] + 1} échos pareils.")

    # --- Le sosie : un leurre qui vole --------------------------------------------------------------------
    def _lancer_sosie(self):
        self._sosies_lances += 1
        lot = {**(self.lot() or {"nom": "sosie", "niveau": "simple"}), "nombre": 1}
        cote = 1 if self._de("sosie", self._sosies_lances) % 2 else -1
        if hasattr(self.sosies, "lancer"):
            s = self.sosies.lancer(lot, cote)
        else:
            s = Sosie(f"S{self._sosies_lances}", self.nous, self.instant, lot, cote)
            self.sosies.append(s)
        self._noter(f"Sosie {s.id} lancé : il s'écarte et rayonne comme un vaisseau. Plus nous sommes discrets, mieux on y croit.")

    def credit_sosie(self, s):
        """Chance, sur 1000, qu'il prenne ce sosie pour nous. Un vaisseau bien plus chaud que son sosie se trahit."""
        v = self.vision_lui
        credit = D.credibilite(s.lot, self.instant - s.t, v.get("ia", 0), len(D.canaux(v["yeux"])), self._part("ia"))
        semblant = min(1, getattr(s, "thermique", SOSIE["thermique"]) / max(1, self.signature()["thermique"]))
        return round((1000 - D.part_sur_le_vrai(s.lot, credit)) * semblant * (0 if self.actif or self.brouiller else 1))

    def _croire_aux_sosies(self):
        """À chaque regard, il choisit de nouveau lequel suivre."""
        avant, self.dupe = self.dupe, None
        for s in self.sosies:
            credit = self.credit_sosie(s)
            if self._reussit(min(900, credit * 3 // 2) if s is avant else credit, "sosie", s.id, self.instant):
                self.dupe = s
                break
        if self.dupe is not avant:
            self._noter(f"{self._avec('Le', self._a)} suit {self.dupe.id} à notre place." if self.dupe else f"{self._avec('Le', self._a)} ne croit plus à {avant.id}.")

    def _voler_sosies(self):
        if hasattr(self.sosies, "actualiser"):
            self.sosies.actualiser()
            return
        for s in list(self.sosies):
            s.glisser(self.instant)
            if self.instant > s.fin:
                self._perdre_sosie(s, "à bout de souffle, il s'éteint")

    def _perdre_sosie(self, s, comment):
        if hasattr(self.sosies, "detruire"):
            self.sosies.detruire(s, comment)
        else:
            self.sosies.remove(s)
        for a in self.batiments:
            if a.dupe is s:
                a.dupe = None
        self._noter(f"{s.id} : {comment}.")

    def leurre_lui(self):
        if not self.lot_lui or self.instant - self.lot_lui_t > DUREE[self.lot_lui["niveau"]]:
            return 0
        from .combat import IAS
        ia = IAS[self.ia]["competence"] if self.ia_active() else 0
        credit = D.credibilite(self.lot_lui, self.instant - self.lot_lui_t, ia, len(D.canaux(self.vision["yeux"]) or {"thermique"}))
        return 1000 - D.part_sur_le_vrai(self.lot_lui, credit)

    # --- Ce que le capitaine en voit --------------------------------------------------------------------------
    def vue_regards(self):
        """Selon l'étape : rien de plus que ce que le bord sait déjà lire."""
        n, sig, lot = self.vision["etape"], self.signature(), self.lot()
        alerte = n and self._il_eclaire() and "alerte_illumination" in self.vision["sues"]
        return {"etape": n, "titre": D.ETAPES[n]["nom"], "texte": D.ETAPES[n]["texte"], "vus": self.distance_vus() if n else None,
                "perdu": self.instant - self.piste_lui.t if self.piste_lui else None, "alerte": "Il nous éclaire de son radar." if alerte else None,
                "signature": [{"nom": NOMS[c], "force": x} for c, x in sig.items()] if n >= 2 else [],
                "yeux": [{"nom": OBJETS[x].nom, "canal": NOMS[OBJETS[x].details["canal"]], "actif": OBJETS[x].details["mode"] == "actif",
                          "portee": D.distance_detection(x, {c: D.REFERENCE for c in NOMS}, self.vision["sues"])} for x in self.vision["yeux"]] if n >= 2 else [],
                "leurres_genre": self.leurres_genre if self.leurres_jusqu >= self.instant else None, "sosies": [{"id": s.id, "x": s.x, "y": s.y, "reste": s.fin - self.instant, "suivi": s is self.dupe} for s in self.sosies],
                "ombres": [OBJETS[x].nom for x in self.vision["ombres"]],
                "leurres": lot["nom"] if lot else "leurres simples", "leurre": self.leurre(),
                "radiateurs": {k: v for k, v in RADIATEURS.items() if k != "orientes" or self.peut_orienter()}, "silence": max(0, self.force.get("machines", 0) - self.instant) if self.silencieux() else 0}

    def silencieux(self):
        return not (self.cap["poussee"] or self.actif or self.brouiller) and self.ordres["radiateurs"] == "rentres" and self.posture == "profil"

    def peut_orienter(self):
        return "radiateurs_orientables" in self.vision["sues"]
