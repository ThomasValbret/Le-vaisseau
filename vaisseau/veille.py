"""Les capteurs du bord pendant une bataille : des appareils, avec leur courant, leur chaleur et quelqu'un pour les lire.

Un passif écoute et ne donne qu'une direction ; un actif donne aussi la distance, et se fait entendre. Ce qu'ils voient
ensemble fait la « solution » : ce que valent nos tirs sur lui, de 0 à 1000. Le suivi des armes partage ses canaux entre ce
qui part et ce qui arrive. L'autre bord suit les mêmes règles. Les règles de détection sont dans objets/detection.py,
celles du contact perdu dans regards.py. Ici, distances en km, puissances en kW, temps en secondes.
"""

from math import hypot, sqrt

from objets import detection as D
from objets.catalogue import OBJETS

from .arsenal import CHAUFFE
from .moteur import ECHELLE, OrdreInvalide, clamp

MARCHE = 300             # état sous lequel un appareil ne sert plus
BATTERIE = 40.0          # kWh de secours : ce qui reste quand le réacteur tombe
PERTES = 0.5             # part du courant d'un émetteur qui reste à bord en chaleur ; le reste part par l'antenne
CHARGE = 60              # kW que le réacteur remet dans la batterie
REACTEUR_MORT = 200      # état du réacteur sous lequel le bord vit sur sa batterie
PAR_VEILLEUR = 2         # appareils qu'une personne lit sans se disperser
SEUL, LU = 750, 500      # part de sa portée, sur 1000, qu'un appareil atteint sans personne ; ce qu'un lecteur parfait y ajoute
DIRECTION = 0.65         # part d'une solution que des passifs seuls peuvent donner, sans base pour mesurer la distance
BASE_UTILE = 0.1         # sinus de l'angle entre deux yeux qui suffit à trianguler
TIR_FLOU, TIR_NET = 800, 1200    # ce que vaut un tir, sur 1000, avec une solution nulle, puis parfaite
JET_REPERE = 10_000      # MW : le jet d'un vaisseau ordinaire, celui des signatures de detection.py
JET_BORNES = (0.05, 3.0)

# kw : ce que le brouillage demande ; emet : ce qu'il ajoute à nos émissions. gene : part de ses radars, sur 1000 ; impact : ce
# qui reste de ses missiles ; solution : ce qui reste de sa solution de tir. techno : ce qu'il faut savoir.
BROUILLAGES = {
    "bruit": {"nom": "bruit", "techno": None, "kw": 90, "emet": 500, "gene": 500, "impact": 800, "solution": 1000,
              "texte": "couvrir ses radars. On nous entend de très loin, et de près son écho perce."},
    "tetes": {"nom": "têtes chercheuses", "techno": "contre_autodirecteur", "kw": 60, "emet": 250, "gene": 0, "impact": 600, "solution": 1000,
              "texte": "tromper les missiles qui arrivent, sans gêner ses radars"},
    "echos": {"nom": "faux échos", "techno": "brouillage_cible", "kw": 40, "emet": 150, "gene": 0, "impact": 950, "solution": 600,
              "texte": "lui rendre ses propres ondes, un peu à côté : il vise mal"},
}
PERCEE = 3000            # km : en deçà, un écho radar perce la moitié du bruit
SUIVIS = {               # part des canaux qui va aux missiles que l'on guide, et à ceux que l'on arrête
    "equilibre": {"nom": "partagé", "guides": 1.0, "arrets": 1.0, "texte": "autant pour nos missiles que contre les siens"},
    "attaque": {"nom": "pour nos missiles", "guides": 1.5, "arrets": 0.5, "texte": "guider une plus grosse salve, en arrêter moins"},
    "defense": {"nom": "contre les siens", "guides": 0.5, "arrets": 1.5, "texte": "arrêter plus d'échos à la fois, guider moins"},
}


def force_jet(mw):
    """Ce que le jet montre, rapporté à un vaisseau ordinaire. La portée d'un œil suit la racine de ce qu'il reçoit ; un jet
    dix fois plus fort est aussi plus rapide et plus ténu, d'où cette autre racine. None : on ne sait pas, donc ordinaire."""
    return 1.0 if mw is None else max(JET_BORNES[0], min(JET_BORNES[1], sqrt(max(0, mw) / JET_REPERE)))


def percer(gene, distance):
    """Le bruit qui arrive droit baisse avec le carré de la distance, l'écho avec sa puissance quatrième : de près, l'écho l'emporte."""
    return round(gene * distance ** 2 / (distance ** 2 + PERCEE ** 2))


def solution(vues, parallaxe=0.0):
    """vues : [(chance de voir de 0 à 1, précision sur 1000, actif)]. Rend la solution de tir, sur 1000.

    Deux yeux éloignés l'un de l'autre mesurent la distance sans rien émettre : c'est la parallaxe, de 0 à 1."""
    rate = {True: 1.0, False: 1.0}
    for chance, precision, actif in vues:
        rate[actif] *= 1 - min(1, chance) * precision / 1000
    passif, actif = 1 - rate[False], 1 - rate[True]
    # La direction affine ce que le radar mesure ; seule, elle plafonne.
    passif = passif * min(1, DIRECTION + (1 - DIRECTION) * min(1, parallaxe))
    return round(1000 * (1 - (1 - passif) * (1 - actif)))


def viser(sol):
    """Ce que vaut un tir pointé avec cette solution, sur 1000."""
    return TIR_FLOU + (TIR_NET - TIR_FLOU) * sol // ECHELLE


class Veille:
    """La part de Bataille qui tient les appareils : marche, courant, état, servants, solution de tir."""

    def _monter_capteurs(self, bord):
        n = bord.get("capteurs", 1)
        self.appareils = [{"id": i, "objet": x, "marche": OBJETS[x].details["mode"] == "passif", "etat": ECHELLE, "tuile": i % n if n else None, "qui": None}
                          for i, x in enumerate(self.vision["yeux"])]
        self._eclairer = False
        self.jet = bord.get("jet")
        self.batterie, self.a_plat = bord.get("batterie", BATTERIE), False
        self.brouillage_mode, self.suivi = "bruit", "equilibre"

    # --- Marche et arrêt -------------------------------------------------------------------------
    @property
    def actif(self):
        """Éclairons-nous ? Vrai si l'un de nos actifs émet."""
        actifs = [x for x in getattr(self, "appareils", ()) if self._est_actif(x)]
        return any(self._sert(x) for x in actifs) if actifs else getattr(self, "_eclairer", False)

    @actif.setter
    def actif(self, oui):
        self._eclairer = bool(oui)
        for x in getattr(self, "appareils", ()):
            if self._est_actif(x):
                x["marche"] = bool(oui)

    @staticmethod
    def _est_actif(x):
        return OBJETS[x["objet"]].details["mode"] == "actif"

    def _sert(self, x):
        return x["marche"] and x["etat"] >= MARCHE and not self.a_plat

    def _appareil(self, i):
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(self.appareils):
            raise OrdreInvalide("Cet appareil n'est pas à bord.")
        return self.appareils[i]

    def regler_capteur(self, i, marche=None, servant=...):
        """Allume, éteint, ou change qui lit cet appareil : un identifiant, « ia », ou None."""
        x = self._appareil(i)
        nom = OBJETS[x["objet"]].nom
        if marche and x["etat"] < MARCHE:
            raise OrdreInvalide(f"{nom} : hors service.")
        if servant is not ... and servant is not None:
            if servant == "ia" and not self.ia_active():
                raise OrdreInvalide("Aucune IA ne peut le lire.")
            if servant != "ia" and (isinstance(servant, bool) or servant not in self.p.vivants()):
                raise OrdreInvalide("Il faut quelqu'un de valide pour le lire.")
        if servant is not ...:
            x["qui"] = servant
        if marche is not None:
            x["marche"] = bool(marche)
        self._noter(f"{nom} : {'allumé' if x['marche'] else 'éteint'}" + (f", lu par {self._lecteur(x)}." if x["qui"] else ", personne ne le lit."))

    # --- Ceux qui lisent ---------------------------------------------------------------------------
    def _lecteur(self, x):
        return "l'IA" if x["qui"] == "ia" else self.p.nom(x["qui"]) if x["qui"] else None

    def _placer_veilleurs(self):
        """D'abord ceux qui n'ont pas de pupitre, les meilleurs aux appareils les plus utiles ; puis l'IA ; puis l'officier de transmissions."""
        charge = {}
        for x in self.appareils:
            if x["qui"] == "ia" and not self.ia_active() or x["qui"] not in (None, "ia", *self.p.vivants()):
                x["qui"] = None
            if x["qui"]:
                charge[x["qui"]] = charge.get(x["qui"], 0) + 1
        libres = sorted((u for u in self.p.vivants() if u not in self.postes.values()), key=lambda u: -self.p.efficacite(u, "signal"))
        for x in self.appareils:
            if x["qui"] is None:
                qui = next((u for u in libres if charge.get(u, 0) < PAR_VEILLEUR), "ia" if self.ia_active() else self.postes.get("electronique"))
                x["qui"] = qui
                charge[qui] = charge.get(qui, 0) + 1

    def _attention(self, x):
        """Ce que vaut la lecture de cet appareil, de 0,75 à 1,25. L'IA lit tout à la fois ; une personne se disperse, et se fatigue."""
        if x["qui"] is None:
            return SEUL / ECHELLE
        if x["qui"] == "ia":
            from .combat import IAS
            return (SEUL + LU * IAS[self.ia]["competence"] // ECHELLE) / ECHELLE if self.ia_active() else SEUL / ECHELLE
        if x["qui"] not in self.p.vivants() or (self.p.capacite(x["qui"]) <= 0 if getattr(self.p, "carriere_reelle", False) else self.p.equipage[x["qui"]]["sante"] <= 0):
            return SEUL / ECHELLE
        lus = sum(y["qui"] == x["qui"] and y["marche"] for y in self.appareils) + (x["qui"] in self.postes.values())
        return (SEUL + LU * self.p.efficacite(x["qui"], "signal") // ECHELLE * PAR_VEILLEUR // max(PAR_VEILLEUR, lus)) / ECHELLE

    # --- Courant et chaleur ---------------------------------------------------------------------------
    def kw_capteurs(self):
        """Ce que demandent les appareils allumés, brouilleur et liaison compris."""
        return sum(OBJETS[x["objet"]].valeurs.get("kw", 0) for x in self.appareils if self._sert(x)) + (BROUILLAGES[self.brouillage_mode]["kw"] if self.brouiller else 0) + self.kw_ondes()

    def chaleur_capteurs(self):
        """Millièmes de chaleur en deux minutes. Un bord sans appareil connu garde l'ancien compte."""
        if not self.appareils:
            return 30 * self.actif + 40 * self.brouiller
        muets = sum(OBJETS[x["objet"]].valeurs.get("kw", 0) for x in self.appareils if self._sert(x) and not self._est_actif(x))
        return round(CHAUFFE * (muets + PERTES * (self.kw_capteurs() - muets)))

    def _alimenter_capteurs(self):
        if self.p.modules["reacteur"] >= REACTEUR_MORT:
            self.batterie = min(BATTERIE, self.batterie + CHARGE / 3600)
            if self.a_plat:
                self.a_plat = False
                self._noter("Le courant revient : les capteurs se rallument.")
            return
        self.batterie = max(0.0, self.batterie - self.kw_capteurs() / 3600)
        if not self.batterie and not self.a_plat:
            self.a_plat, self.brouiller = True, False
            self._noter("Batterie vide : plus un capteur ne répond. Il faut réparer le réacteur.")

    def _toucher_capteur(self, *a):
        """Ils sont dehors, comme les radiateurs : un coup au but peut en emporter un."""
        bons = [x for x in self.appareils if x["etat"] >= MARCHE]
        if bons and self._reussit(200, "capteur", *a):
            x = bons[self._de("quel capteur", *a) % len(bons)]
            x["etat"] = clamp(x["etat"] - 500)
            self._noter(f"{OBJETS[x['objet']].nom} : " + ("hors service." if x["etat"] < MARCHE else "touché, il voit moins loin."))

    # --- Ce que l'on voit, et ce que cela vaut pour viser ------------------------------------------------
    def _nos_vues(self, sig):
        """[(chance de 0 à 1, précision, actif)] de chaque œil ouvert sur lui, drones compris, et la parallaxe."""
        d, gene, sues = self.nous.distance(self.eux), percer(self.gene(), self.nous.distance(self.eux)), self.vision["sues"]
        r = [self._un_oeil(x["objet"], sig, d, sues, gene, self._attention(x) * x["etat"] / ECHELLE) for x in self.appareils if self._sert(x)]
        if not any(OBJETS[x["objet"]].details["canal"] == "thermique" for x in self.appareils if self._sert(x)):
            from .regards import OEIL_DE_SERIE, VIEILLE_OPTIQUE
            r.append(self._un_oeil(OEIL_DE_SERIE, sig, d, (), 0, VIEILLE_OPTIQUE))
        parallaxe = 0.0
        for g in self.groupes_dehors() if self.liaison() else ():
            vues = [self._un_oeil(x, sig, g.distance(self.eux), sues, gene, 1.0) for x in self.yeux_drones(g)]
            if vues:
                ax, ay, _, _ = self.nous.vers(self.eux)
                bx, by, _, _ = g.vers(self.eux)
                angle = abs(ax * by - ay * bx) / ((hypot(ax, ay) * hypot(bx, by)) or 1)
                r += vues
                parallaxe = max(parallaxe, angle / BASE_UTILE * max(v[0] for v in vues))
        amies, places = self.vues_amies(sig)         # l'escorte, si une liaison est ouverte : d'autres yeux, ailleurs
        r += amies
        for m, voit in places:
            ax, ay, _, _ = self.nous.vers(self.eux)
            bx, by, _, _ = m.vers(self.eux)
            parallaxe = max(parallaxe, abs(ax * by - ay * bx) / ((hypot(ax, ay) * hypot(bx, by)) or 1) / BASE_UTILE * voit)
        return r, parallaxe

    @staticmethod
    def _un_oeil(objet, sig, d, sues, gene, part):
        o = OBJETS[objet]
        portee = D.distance_detection(objet, sig, sues, gene) * part
        return 1 / (1 + (d / portee) ** 4) if portee else 0.0, o.ameliorees(sues).get("precision", 300), o.details["mode"] == "actif"

    def _affiner(self, vues, parallaxe):
        """Deux fois par minute, la solution rejoint ce que les yeux permettent ; perdue de vue, elle se défait."""
        but = 0 if self.piste_lui else solution(vues, parallaxe)
        self.solution += (but - self.solution) // 2
        if not self._a.contre_nous:                  # lui ne nous vise pas
            return
        sig, d, v = self.signature(), self.distance(), self.vision_lui
        part = (ECHELLE - self.sourd) / ECHELLE
        gene = percer(self._bruit(), d)
        siennes = [self._un_oeil(x, sig, d, v["sues"], gene, part) for x in v["yeux"] if self._il_eclaire() or OBJETS[x].details["mode"] == "passif"]
        amies, parallaxe = self._yeux_amis(sig, gene)
        but = 0 if self.piste_nous else solution(siennes + amies, parallaxe)
        if self.brouiller:
            but = but * BROUILLAGES[self.brouillage_mode]["solution"] // ECHELLE
        self.solution_lui += (but - self.solution_lui) // 2

    def _bruit(self):
        """Gêne que notre brouillage impose à ses radars, avant qu'ils ne le percent."""
        return BROUILLAGES[self.brouillage_mode]["gene"] if self.brouiller else 0

    def jet_montre(self):
        return force_jet(self.jet)

    # --- Ce que le capitaine en voit ------------------------------------------------------------------------
    def brouillages_connus(self):
        return {k: b for k, b in BROUILLAGES.items() if b["techno"] is None or b["techno"] in self.vision["sues"]}

    def vue_capteurs(self):
        d = {c: D.REFERENCE for c in ("thermique", "optique", "radar", "emissions", "sillage", "neutrinos")}
        def carte(x):
            o = OBJETS[x["objet"]]
            return {"id": x["id"], "nom": o.nom, "canal": o.details["canal"], "actif": self._est_actif(x), "marche": x["marche"], "sert": self._sert(x), "etat": x["etat"], "kw": o.valeurs.get("kw", 0),
                    "emet": o.valeurs.get("emet", 0), "precision": o.ameliorees(self.vision["sues"]).get("precision", 300), "qui": x["qui"], "lecteur": self._lecteur(x), "attention": round(ECHELLE * self._attention(x)),
                    "portee": round(D.distance_detection(x["objet"], d, self.vision["sues"]) * self._attention(x) * x["etat"] / ECHELLE), "texte": o.usage}
        return {"appareils": [carte(x) for x in self.appareils], "solution": self.solution, "vise": viser(self.solution), "kw": round(self.kw_capteurs()), "chaleur": self.chaleur_capteurs(),
                "secours": self.p.modules["reacteur"] < REACTEUR_MORT, "batterie": round(100 * self.batterie / BATTERIE), "jet": None if self.jet is None else round(self.jet),
                "suivi": self.suivi, "suivis": {k: {"nom": s["nom"], "texte": s["texte"]} for k, s in SUIVIS.items()},
                "brouillage": self.brouillage_mode, "brouillages": {k: {"nom": b["nom"], "texte": b["texte"]} for k, b in self.brouillages_connus().items()}}
