"""Qui voit qui pendant une bataille, d'après objets/detection.py. Les deux camps suivent les mêmes règles.

On ne tire que sur ce que l'on suit. Une piste perdue continue tout droit dans les écrans : les missiles déjà
partis y courent, et cherchent là-bas une cible qui n'y est peut-être plus. Tirer allume le ciel et nous trahit.

Les règles arrivent peu à peu, avec les technologies du bord (detection.etape). À l'étape 0, chacun voit l'autre.
"""

from math import hypot, sqrt

from objets import detection as D
from objets.catalogue import OBJETS

REGARD = 30              # secondes entre deux regards : une chance vaut pour un regard, pas pour une seconde
PERDUE = 90              # secondes sans rien voir avant de perdre la piste
OEIL_DE_SERIE = "veille_froide"
VIEILLE_OPTIQUE = 0.7    # part de la portée qu'atteint l'optique de série, faute de vrai détecteur
OUVERTURE_TETE = 300     # km : là où une munition ouvre les yeux
VUE_TETE = 900           # km : ce que voit la tête chercheuse ordinaire d'une cible ordinaire
DUREE = {None: 90, "simple": 90, "calibre": 300, "algorithme": 420, "mouvant": 420}   # ce que dure un largage
IA_ADVERSE = {"chasseur": 500, "corsaire": 350, "drones": 750, "pirate": 100, "barrage": 400}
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


def equipement_adverse(adversaire, etape):
    """Ce que l'autre emploie : jamais une étape de plus que ce que la partie a montré."""
    yeux = [OEIL_DE_SERIE] + (["gonio", "radar_veille"] if etape >= 2 else [])
    ombres = ["coque_peinte"] if etape >= 3 and adversaire in ("corsaire", "chasseur") else []
    return {"yeux": yeux, "ombres": ombres, "leurres": "leurres_mesures" if etape >= 3 and adversaire != "pirate" else None,
            "etape": etape, "sues": [], "ia": IA_ADVERSE[adversaire] if etape >= 4 else 0}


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


class Regards:
    """La part de Bataille qui voit et se cache. « nous » : ce que nous savons de lui ; « lui » : ce qu'il sait de nous."""

    def _ouvrir_les_yeux(self, bord):
        self.vision = bord.get("vision") or equipement(set())
        n = self.vision["etape"]
        self.vision_lui = equipement_adverse(self.adversaire, min(4, n + (self.renfort >= 2)) if n else 0)
        self.piste_lui, self.piste_nous = None, None          # fantômes ; None tant que la piste est bonne
        self._trace_lui, self._trace_nous = Fantome(self.eux, 0), Fantome(self.nous, 0)   # le dernier élan vu, prolongé
        self._doute_lui = self._doute_nous = False           # un point dans le ciel n'est pas une piste : il en faut deux de suite
        self.vu_lui = self.vu_nous = 0                        # dernière seconde où chacun a vu l'autre
        self.lot_lui, self.lot_lui_t = None, 0
        self._lots_lui = 1 if self.vision_lui["leurres"] else 0

    # --- Signatures ------------------------------------------------------------------------------
    def _actifs(self, v):
        return [x for x in v["yeux"] if OBJETS[x].details["mode"] == "actif"]

    def allure(self):
        """Ce que notre vaisseau montre, tel que le lit detection.signature."""
        return {"poussee": self.cap["poussee"], "chaleur": self.chaleur, "radiateurs": self.ordres["radiateurs"], "actif": False, "brouille": self.brouiller,
                "profil": self.posture == "profil", "modules": self.vision["ombres"], "emet": (D.emission(self._actifs(self.vision)) or 400) if self.actif else 0}

    def signature(self):
        return D.signature(self.allure(), True, self.vision["sues"])

    def signature_lui(self):
        v = self.vision_lui
        return D.signature({"poussee": 100 if self.acc_lui > self.f["acc"] / 2000 else 30 if self.acc_lui else 0, "chaleur": 500, "modules": v["ombres"],
                            "emet": D.emission(self._actifs(v)) if self._il_eclaire() else 0})

    def _il_eclaire(self):
        """Il n'allume son radar que s'il nous a perdus, ou de près."""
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
        self._trace_lui.glisser()
        self._trace_nous.glisser()
        if not self.vision["etape"] or self.t % REGARD:
            return
        d = self.distance()
        chance = self._chance(self.vision, self.actif, self.signature_lui(), d) * self._part("capteurs") // 1000
        vu = self.eclaire or self._reussit(chance, "voir", self.t)
        if vu and (not self.piste_lui or self._doute_lui or self.eclaire):
            self._le_revoir()
        elif vu:
            self._doute_lui = True
            self._noter("Un écho, une fois. Il en faut un second pour savoir que c'est lui.")
        elif self.piste_lui:
            self._doute_lui = False
        elif self.t - self.vu_lui >= PERDUE:
            self.piste_lui = self._trace_lui
            self._noter(f"Contact perdu : le {self.lui['nom']} ne montre plus rien. Il court peut-être encore tout droit.")
        vus = self._reussit(self._chance(self.vision_lui, self._il_eclaire(), self.signature(), d, 500 if self.brouiller else 0), "vus", self.t)
        if vus and (not self.piste_nous or self._doute_nous):
            self._etre_vus()
        elif vus or self.piste_nous:
            self._doute_nous = vus
        elif self.t - self.vu_nous >= PERDUE:
            self.piste_nous = self._trace_nous

    def _le_revoir(self):
        self.vu_lui, self._trace_lui = self.t, Fantome(self.eux, self.t)
        if self.piste_lui:
            self.piste_lui, self._doute_lui = None, False
            self._noter(f"Contact : nous suivons de nouveau le {self.lui['nom']}.")

    def _etre_vus(self):
        self._doute_nous = False
        self.vu_nous, self.piste_nous, self._trace_nous = self.t, None, Fantome(self.nous, self.t)

    # --- Ce que chacun croit --------------------------------------------------------------------------
    def cible(self):
        """Lui, tel que nos écrans le placent."""
        return self.piste_lui or self.eux

    def _pour(self, salve):
        """Ce que poursuit une salve : la cible suivie, ou son fantôme."""
        return self.cible() if salve.camp == "nous" else self.piste_nous or self.nous

    def flou_lui(self):
        """Rayon, en km, où il peut se trouver si nous l'avons perdu."""
        return round(self.f["acc"] / 2000 * (self.t - self.piste_lui.t) ** 2) if self.piste_lui else 0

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

    def leurre(self):
        """Chance, sur 1000, qu'un missile prenne un de nos leurres pour nous, en ce moment."""
        if self.leurres_jusqu < self.t:
            return 0
        lot = self.lot()
        if not lot:
            return min(700, 400 * self._part("leurres") // 1000)
        v = self.vision_lui
        depuis = self.t - (self.leurres_jusqu - self.duree_leurres())
        credit = D.credibilite(lot, depuis, v.get("ia", 0), len(D.canaux(v["yeux"])), self._part("ia"))
        return min(850, (1000 - D.part_sur_le_vrai(lot, credit)) * self._part("leurres") // 1000)

    def _leurrer_lui(self, arrivee):
        """Il largue les siens quand une salve approche."""
        if self._lots_lui and arrivee < 60:
            self._lots_lui -= 1
            self.lot_lui, self.lot_lui_t = D.leurres(self.vision_lui["leurres"]), self.t
            self._noter(f"Le {self.lui['nom']} se dédouble : {self.lot_lui['nombre'] + 1} échos pareils.")

    def leurre_lui(self):
        if not self.lot_lui or self.t - self.lot_lui_t > DUREE[self.lot_lui["niveau"]]:
            return 0
        from .combat import IAS
        ia = IAS[self.ia]["competence"] if self.ia_active() else 0
        credit = D.credibilite(self.lot_lui, self.t - self.lot_lui_t, ia, len(D.canaux(self.vision["yeux"]) or {"thermique"}))
        return 1000 - D.part_sur_le_vrai(self.lot_lui, credit)

    # --- Ce que le capitaine en voit --------------------------------------------------------------------------
    def vue_regards(self):
        """Selon l'étape : rien de plus que ce que le bord sait déjà lire."""
        n, sig, lot = self.vision["etape"], self.signature(), self.lot()
        alerte = n and self._il_eclaire() and "alerte_illumination" in self.vision["sues"]
        return {"etape": n, "titre": D.ETAPES[n]["nom"], "texte": D.ETAPES[n]["texte"], "vus": self.distance_vus() if n else None,
                "perdu": self.t - self.piste_lui.t if self.piste_lui else None, "alerte": "Il nous éclaire de son radar." if alerte else None,
                "signature": [{"nom": NOMS[c], "force": x} for c, x in sig.items()] if n >= 2 else [],
                "yeux": [{"nom": OBJETS[x].nom, "canal": NOMS[OBJETS[x].details["canal"]], "actif": OBJETS[x].details["mode"] == "actif",
                          "portee": D.distance_detection(x, {c: D.REFERENCE for c in NOMS}, self.vision["sues"])} for x in self.vision["yeux"]] if n >= 2 else [],
                "ombres": [OBJETS[x].nom for x in self.vision["ombres"]],
                "leurres": lot["nom"] if lot else "leurres simples", "leurre": self.leurre(),
                "radiateurs": {k: v for k, v in RADIATEURS.items() if k != "orientes" or self.peut_orienter()}, "silence": max(0, self.force.get("machines", 0) - self.t) if self.silencieux() else 0}

    def silencieux(self):
        return not (self.cap["poussee"] or self.actif or self.brouiller) and self.ordres["radiateurs"] == "rentres" and self.posture == "profil"

    def peut_orienter(self):
        return "radiateurs_orientables" in self.vision["sues"]
