"""Construire un drone case par case, comme on construit un vaisseau dans chantier/, avec ses propres pièces.

Le châssis donne une grille, l'avant en haut. Où l'on pose chaque pièce compte autant que la pièce :
un moteur pousse vers l'arrière, une arme ne tire que des côtés où elle voit le vide, un cerveau collé au réacteur
chauffe, une masse mal répartie coûte de l'accélération et du temps de demi-tour, et un coup touche d'abord ce qui est devant.
Un drone peut porter des munitions que l'on a dessinées, et d'autres drones faits ici.
"""

from copy import deepcopy
from math import pi, sqrt

from technologies.catalogue import TECHNOS

from . import armes as A
from . import fabrication as F
from . import tenue as S
from .catalogue import OBJETS, permis, sues as savoirs
from .drones import EMPORTS, MODELES, Drone, Refus
from .munitions import Munition

SEUIL_MARCHE = 300       # sous cet état, sur 1000, une pièce ne sert plus ; comme les tuiles du chantier
CHAUD = 200              # kW à partir desquels une pièce gêne ses voisines
COTES = {"avant": (0, -1), "arriere": (0, 1), "gauche": (-1, 0), "droite": (1, 0)}
# « X » : une case où l'on pose une pièce.
FORMES = {
    "chassis_micro": (".X.", "XXX"),
    "chassis_leger": (".X.", "XXX", "XXX"),
    "chassis_moyen": (".X.", "XXX", "XXX", "XXX", ".X."),
    "chassis_repliable": ("XXXXX", ".XXX.", ".XXX."),
    "chassis_vivant": (".XX.", "XXXX", "XXXX", ".XX."),
    "chassis_troncons": (".X.", "XXX", "XXX", "XXX", "XXX", "XX."),
    "chassis_lourd": (".XX.", "XXXX", "XXXX", "XXXX", "XXXX"),
    "chassis_porteur": (".XX.", "XXXXXX", "XXXXXX", "XXXXXX", "XXXXXX", ".XX."),
    "chassis_ligne": (".XX..", "XXXXX", "XXXXX", "XXXXX", "XXXXX", "XXXXX", "XXXXX", "XXXXX", ".XXX."),
}


class Interdit(ValueError):
    """Pose impossible ; rien n'a changé."""


def _cases_de(chassis):
    """{(x, y)} : la forme, centrée sur son nombre exact d'attaches."""
    return frozenset((x, y) for y, ligne in enumerate(FORMES[chassis]) for x, c in enumerate(ligne) if c == "X")


def regle(id_):
    """Où une pièce se pose : « arriere » (rien derrière elle), « bord » (elle touche le vide), « axe » ou « partout »."""
    o = OBJETS[id_]
    v = o.valeurs
    if v.get("poussee") and "couple" not in v:
        return "arriere"
    if v.get("affut") == 2:
        return "axe"
    dehors = o.type in ("arme", "detecteur") or "canal" in o.details or any(k in v for k in ("evacue", "liaison", "couple", "leurres", "capture")) and "energie" not in v and id_ != "bloc_glace" and "gyroscope" not in id_
    if o.type == "defense":
        dehors = o.details["genre"] in ("canon", "laser", "antimissile", "leurre", "blindage")
    return "bord" if dehors else "partout"


class Plan:
    def __init__(self, chassis, nom="Drone", sues=()):
        if chassis not in FORMES:
            raise Interdit(f"« {chassis} » n'est pas un châssis.")
        self.chassis, self.nom, self.sues = chassis, nom, frozenset(sues)
        self.fabrication = None  # fiche du châssis, absente sur un dessin
        self.forme = _cases_de(chassis)
        self.largeur, self.hauteur = len(FORMES[chassis][0]), len(FORMES[chassis])
        self.pieces = []        # {"id", "cases", "etat", "conduite", "emports", "materiau", "qualite"}
        self.materiau, self.qualite = S.materiau_habituel(chassis), S.qualite_de(nom, chassis)   # du châssis

    # --- Construire -------------------------------------------------------------------
    def piece_en(self, c):
        return next((p for p in self.pieces if c in p["cases"]), None)

    def cases_de(self, id_, c, couche=False):
        """Les cases que la pièce couvrirait : deux prises vont en long, ou en travers si « couche »."""
        return tuple((c[0] + i, c[1]) if couche else (c[0], c[1] + i) for i in range(OBJETS[id_].valeurs.get("prises", 1)))

    def libres(self, c):
        """Les côtés par lesquels cette case voit le vide."""
        return [k for k, (dx, dy) in COTES.items() if (c[0] + dx, c[1] + dy) not in self.forme]

    def verifier_pose(self, id_, c, couche=False):
        """Lève Interdit si la pièce ne va pas là."""
        o = OBJETS.get(id_)
        if not o or o.type not in ("composant", "arme", "defense", "detecteur", "furtivite") or "charge" in o.valeurs:
            raise Interdit(f"« {id_} » n'est pas une pièce de drone.")
        if o.type != "composant" and not o.sur("drone"):
            raise Interdit(f"{o.nom} : trop lourd pour un drone.")
        cases = self.cases_de(id_, c, couche)
        if not set(cases) <= self.forme:
            raise Interdit(f"{o.nom} dépasse du châssis.")
        if any(self.piece_en(x) for x in cases):
            raise Interdit("La place est prise.")
        if not _tient(id_, cases, self):
            raise Interdit(o.nom + {"arriere": " : son jet doit sortir par l'arrière.", "bord": " doit toucher l'extérieur.", "axe": " se pose au milieu."}[regle(id_)])

    def poser(self, id_, c, couche=False, conduite=0, emports=(), materiau=None, qualite=None):
        """conduite : ce que l'on confie à l'IA quand la pièce tire, de 0 à 4 (voir armes.MEDIATIONS). qualite : de -10 à +10 %, tirée si on ne la donne pas."""
        self.verifier_pose(id_, c, couche)
        self.pieces.append({"id": id_, "cases": self.cases_de(id_, c, couche), "etat": 1000, "conduite": conduite, "emports": [],
                            "materiau": materiau or S.materiau_habituel(id_), "qualite": S.qualite_de(self.nom, id_, *c) if qualite is None else qualite})
        for x in emports:
            self.accrocher(c, x)

    def retirer(self, c):
        p = self.piece_en(c)
        if not p:
            raise Interdit("Il n'y a rien ici.")
        self.pieces.remove(p)
        return p

    def accrocher(self, c, emport):
        """Accroche une Munition ou le Plan d'un autre drone à un point d'emport, une soute ou un berceau."""
        p = self.piece_en(c)
        v = OBJETS[p["id"]].valeurs if p else {}
        if not v.get("emports"):
            raise Interdit("Rien ici ne porte quoi que ce soit.")
        if isinstance(emport, Plan) and "mene" not in v:
            raise Interdit("Un drone se lance depuis un berceau.")
        if len(p["emports"]) >= v["emports"]:
            raise Interdit("Toutes les places sont prises.")
        if sum(_masse(x) for x in p["emports"]) + _masse(emport) > v["porte"]:
            raise Interdit(f"Trop lourd : {v['porte']} kg au plus.")
        p["emports"].append(emport)

    def regler(self, c, conduite):
        self.piece_en(c)["conduite"] = conduite

    def forger(self, materiau, c=None):
        """Refait une pièce dans un autre matériau ; sans case, le châssis."""
        if materiau not in S.MATERIAUX:
            raise Interdit(f"« {materiau} » ne sert pas à faire des pièces de drone.")
        if c is None:
            self.materiau = materiau
            self.fabrication = None
        elif p := self.piece_en(c):
            p["materiau"] = materiau
            p.pop("fabrication", None)
        else:
            raise Interdit("Il n'y a rien ici.")

    def fabriquer(self, bord, titres=()):
        """Produit un exemplaire indépendant. Un plan importé ne fournit ni procédés ni bonus."""
        exemplaire = deepcopy(self)
        connues = savoirs(bord)
        exemplaire._realiser(connues, F.matieres(bord), bord=bord)
        if problemes := exemplaire.problemes(connues, titres):
            raise Interdit(problemes[0])
        return exemplaire

    def _realiser(self, connues, traitements, *, ancien=False, bord=None):
        self.sues = self.sues.intersection(connues)
        self.fabrication = F.piece(self.chassis, self.sues, self.materiau, traitements, ancien=ancien, bord=bord)
        for p in self.pieces:
            matiere = p.get("materiau") or S.materiau_habituel(p["id"])
            p["fabrication"] = F.piece(p["id"], self.sues, matiere, traitements, ancien=ancien, bord=bord)
            for i, x in enumerate(p["emports"]):
                if isinstance(x, Plan):
                    if not ancien:  # En v1, importer a déjà repris le sous-plan avec ses propres savoirs.
                        x._realiser(connues, traitements, bord=bord)
                else:
                    fiches = [F.caracteristiques(k, self.sues, ancien=ancien, bord=bord) for k in x.pieces]
                    p["emports"][i] = Munition(x.pieces, self.sues, x.nom, fabrication=fiches)

    # --- Lire -------------------------------------------------------------------------
    def valeurs(self, piece=None):
        if piece is not None:
            return _valeurs(piece, self.sues)
        return self.fabrication["valeurs"] if self.fabrication else OBJETS[self.chassis].ameliorees(self.sues, materiau=self.materiau)

    def mecanique(self, piece=None):
        fiche = piece.get("fabrication") if piece is not None else self.fabrication
        if fiche and "mecanique_v1" in fiche:
            return fiche["mecanique_v1"]
        return self.valeurs(piece)

    @property
    def actives(self):
        return [p for p in self.pieces if p["etat"] >= SEUIL_MARCHE]

    def drone(self):
        """Le drone tel qu'il vole, sans ses pièces mortes. Lève Refus s'il ne peut pas voler."""
        actives = self.actives
        return Drone((self.chassis, *(p["id"] for p in actives)), self.sues, self.nom,
                     [_drone(x) for p in actives for x in p["emports"]],
                     valeurs=[self.valeurs(), *(self.valeurs(p) for p in actives)])

    def voisines(self, p):
        autour = {(x + dx, y + dy) for x, y in p["cases"] for dx, dy in COTES.values()} - set(p["cases"])
        return [q for q in self.actives if autour & set(q["cases"])]

    def chauffees(self):
        """Les cerveaux et les yeux collés à une source de chaleur."""
        return [p for p in self.actives if (self.valeurs(p).get("ia") or "canal" in OBJETS[p["id"]].details)
                and any(self.valeurs(q).get("chaleur", 0) >= CHAUD for q in self.voisines(p))]

    def ia(self):
        """Le meilleur cerveau, moins un quart s'il chauffe, plus l'aide des conduites de tir."""
        chaud = [id(p) for p in self.chauffees()]
        cerveaux = [self.valeurs(p).get("ia", 0) * (0.75 if id(p) in chaud else 1) for p in self.actives]
        return round(max(cerveaux, default=0) + max((self.valeurs(p).get("conduite", 0) for p in self.actives), default=0))

    def conduites(self):
        """Les réglages de tir possibles à bord : il faut la technologie et assez d'IA ; le réseau demande son nœud."""
        reseau = any("reseau" in self.valeurs(p) for p in self.actives)
        return [n for n, m in enumerate(A.MEDIATIONS) if set(m["technos"]) <= self.sues and self.ia() >= m["ia"] and (n < 4 or reseau)]

    def monture(self, p):
        """Un affût voisin change l'arme : tourelle, ou arme dans l'axe si le rail est dans la même colonne et qu'elle voit l'avant."""
        famille = OBJETS[p["id"]].details["famille"]
        affuts = [q for q in self.voisines(p) if "affut" in self.valeurs(q)]
        for q in affuts:
            axial = self.valeurs(q)["affut"] == 2
            m = "axiale" if axial else "tourelle"
            if famille in A.MONTURES[m]["pour"] and (not axial or q["cases"][0][0] in {x for x, _ in p["cases"]}):
                return m
        return "fixe"

    def masse_piece(self, p):
        """kg, pleins et emports compris."""
        return _masse_piece(p, self.sues)

    def limite(self):
        """(g, nom) de ce qui céderait en premier. Les drones portés comptent aussi."""
        liste = [(S.chassis(self), OBJETS[self.chassis].nom), *((g, OBJETS[p["id"]].nom) for g, p in zip(S.tenues(self), self.actives))]
        return min(liste + [(x.limite()[0], x.nom) for p in self.actives for x in p["emports"] if isinstance(x, Plan)], key=lambda x: x[0])

    def armes(self):
        """[(fiche d'arme, côtés où elle tire)]. Une tourelle tire de tous côtés sauf à travers le drone ; une munition part de partout."""
        possibles, liste = self.conduites(), []
        for p in self.actives:
            n = max((x for x in possibles if x <= p["conduite"]), default=0)
            for i,m in enumerate(p["emports"]):
                if isinstance(m, Munition):
                    liste.append(({**A.fiche(m, mediation=n, sues=self.sues),"uid_arme":str(p["cases"][0])+":emport:"+str(i)}, list(COTES)))
            if OBJETS[p["id"]].type != "arme":
                continue
            monture = self.monture(p)
            cotes = sorted({k for c in p["cases"] for k in self.libres(c)}, key=list(COTES).index)
            if monture == "axiale":
                cotes = ["avant"]
            elif monture == "tourelle":
                cotes = [k for k in COTES if len(cotes) > 1 or k != {"avant": "arriere", "arriere": "avant", "gauche": "droite", "droite": "gauche"}[cotes[0]]]
            liste.append(({**A.fiche(p["id"], monture, n, self.sues, valeurs=self.valeurs(p)),"uid_arme":str(p["cases"][0])+":"+p["id"]}, cotes))
        return liste

    def regimes(self):
        """Les régimes politiques en jeu : charges, et armes laissées seules juges du tir."""
        r = {x for p in self.actives if (x := OBJETS[p["id"]].details.get("politique"))}
        for a, _ in self.armes():
            r |= set(a["regimes"])
        return r.union(*(x.regimes() for p in self.actives for x in p["emports"] if isinstance(x, Plan)))

    def bilan(self):
        """Ce que le plan ajoute au total des pièces : l'équilibre, l'inertie réelle, ce qui en reste d'accélération."""
        d = self.drone()
        pas = d.chassis["longueur"] / self.hauteur
        points = [(x * pas, y * pas, m / len(p["cases"])) for p in self.actives for m in [_masse_piece(p, self.sues)] for x, y in p["cases"]]
        vide = d.chassis["masse"] / len(self.forme)
        points += [(x * pas, y * pas, vide) for x, y in self.forme]
        total = sum(m for *_, m in points)
        cx, cy = sum(x * m for x, _, m in points) / total, sum(y * m for _, y, m in points) / total
        moteurs = [(sum(x for x, _ in p["cases"]) / len(p["cases"]) * pas, v["poussee"]) for p in self.actives if (v := self.valeurs(p)).get("poussee") and "couple" not in v]
        axe = sum(x * f for x, f in moteurs) / sum(f for _, f in moteurs) if moteurs else cx
        ecart = abs(axe - cx)
        perte = min(0.5, ecart / (self.largeur * pas))        # poussée dépensée à ne pas tourner en rond
        inertie = sum(((x - cx) ** 2 + (y - cy) ** 2 + pas ** 2 / 6) * m for x, y, m in points)
        couple = d.total["couple"] + 200 * d.chassis["longueur"]
        return {"masse": d.masse, "centre": (round(cx / pas, 1), round(cy / pas, 1)), "ecart": round(ecart, 2), "perte": round(1000 * perte), "acceleration": round(d.acceleration * (1 - perte), 1),
                "reserve": d.reserve, "demi_tour": round(2 * sqrt(pi * inertie / couple), 1), "ia": self.ia(), "prix": self.prix, "heures": d.heures,
                **dict(zip(("limite", "fragile"), self.limite()))}

    @property
    def prix(self):
        total = self.fabrication["prix"] if self.fabrication else F.prix_piece(self.chassis, self.materiau)
        for p in self.pieces:
            total += p["fabrication"]["prix"] if p.get("fabrication") else F.prix_piece(p["id"], p.get("materiau"))
            total += sum(x.prix for x in p["emports"])
        return total

    def problemes(self, sues=None, titres=()):
        """Ce qui l'empêche de voler ou d'être construit, en clair."""
        p = []
        try:
            self.drone()
        except Refus as e:
            p.append(str(e))
        if sues is not None:
            for x in dict.fromkeys((self.chassis, *(q["id"] for q in self.pieces), *(u for q in self.pieces for x in q["emports"] if isinstance(x, Munition) for u in x.pieces))):
                if not OBJETS[x].ouvert(sues):
                    p.append(f"{OBJETS[x].nom} : technologie inconnue.")
                if not permis(x, titres):
                    p.append(f"{OBJETS[x].nom} : aucun marchand ne le vend, il faut un titre.")
            choisis = {m for x, m in [(self.chassis, self.materiau), *((q["id"], q.get("materiau")) for q in self.pieces)] if m and m != S.materiau_habituel(x)}
            p += [f"{TECHNOS[t].nom} : matériau inconnu." for m in sorted(choisis) if (t := S.MATERIAUX[m][2]) and t not in sues]
            p += [f"{x.nom} : {e}" for q in self.pieces for x in q["emports"] if isinstance(x, Plan) for e in x.problemes(sues, titres)]
            if "autonome" in self.regimes() - set(titres):
                p.append("Une arme décide seule du tir : il faut un titre, ou un humain.")
        return p

    def avertissements(self):
        """Ce qui vole quand même, et se paiera."""
        p = [f"{OBJETS[x['id']].nom} : trop près d'une source de chaleur." for x in self.chauffees()]
        p += [f"{OBJETS[x['id']].nom} : à côté d'un réacteur, un coup au but fait tout sauter." for x in self.actives if _explose(x) and any(self.valeurs(q).get("energie", 0) >= 500 for q in self.voisines(x))]
        if not self.problemes() and self.bilan()["perte"] >= 100:
            p.append("Déséquilibré : une part de la poussée sert à voler droit.")
        return p

    # --- Combattre --------------------------------------------------------------------
    def frapper(self, cote, rang, force):
        """Un coup venu d'un côté, dans une rangée ou une colonne. Il use ce qu'il rencontre, et continue s'il lui reste de la force.

        Rend les pièces mises hors service, dans l'ordre. Une munition ou une soute touchée blesse ses voisines."""
        dx, dy = COTES[cote]
        ligne = sorted((c for c in self.forme if (c[0] if dy else c[1]) == rang), key=lambda c: -(c[0] * dx + c[1] * dy))
        blindage = min(900, self.mecanique()["blindage"])
        reste, mortes, vues = force * (1 - blindage / 2000), [], []
        for c in ligne:
            p = self.piece_en(c)
            if reste < 1:
                break
            if not p or p["etat"] < SEUIL_MARCHE or any(p is x for x in vues):
                continue
            vues.append(p)
            solide = 1 + self.mecanique(p).get("blindage", 0) / 50       # une plaque encaisse plusieurs fois plus
            pris = min(p["etat"], reste / solide)
            p["etat"] = round(p["etat"] - pris)
            reste -= pris * solide
            if p["etat"] < SEUIL_MARCHE:
                mortes.append(p["id"])
                if _explose(p):
                    for q in self.voisines(p):
                        q["etat"] = max(0, q["etat"] - 400)
                        if q["etat"] < SEUIL_MARCHE:
                            mortes.append(q["id"])
        return mortes

    # --- Échanger ---------------------------------------------------------------------
    def exporter(self):
        """Pour les sauvegardes et l'écran. « tuiles » suit le format de Vaisseau.exporter(), au vocabulaire près."""
        tuiles = [{"x": x, "y": y, "couche": "structure", "type": "chassis", "nom": OBJETS[self.chassis].nom, "etat": 1000} for x, y in sorted(self.forme, key=lambda c: c[::-1])]
        tuiles += [{"x": x, "y": y, "couche": "equipement", "type": p["id"], "nom": OBJETS[p["id"]].nom, "etat": p["etat"]} for p in self.pieces for x, y in p["cases"]]
        return {"version": 2, "chassis": self.chassis, "materiau": self.materiau, "qualite": self.qualite, "nom": self.nom, "largeur": self.largeur, "hauteur": self.hauteur, "sues": sorted(self.sues), "tuiles": tuiles,
                "fabrication": deepcopy(self.fabrication),
                "pieces": [{**p, "fabrication": deepcopy(p.get("fabrication")), "cases": [list(c) for c in p["cases"]],
                            "emports": [x.exporter() if isinstance(x, Plan) else {"munition": list(x.pieces), "nom": x.nom, "fabrication": deepcopy(x.fabrication)}
                                        for x in p["emports"]]} for p in self.pieces]}

    @classmethod
    def importer(cls, d):
        plan = cls(d["chassis"], d["nom"], d["sues"])
        plan.materiau, plan.qualite = d.get("materiau", plan.materiau), d.get("qualite", 0)
        plan.fabrication = deepcopy(d.get("fabrication"))
        for p in d["pieces"]:
            emports = [Munition(x["munition"], d["sues"], x["nom"], fabrication=deepcopy(x.get("fabrication")))
                       if "munition" in x else cls.importer(x) for x in p["emports"]]
            plan.pieces.append({**p, "fabrication": deepcopy(p.get("fabrication")), "cases": tuple(tuple(c) for c in p["cases"]), "emports": emports})
        if d.get("version", 1) == 1:
            plan._realiser(plan.sues, {}, ancien=True)
        return plan


def _drone(x):
    return x.drone() if isinstance(x, Plan) else x


def _masse(x):
    return _drone(x).masse


def _valeurs(p, sues):
    return p["fabrication"]["valeurs"] if p.get("fabrication") else OBJETS[p["id"]].ameliorees(sues, materiau=p.get("materiau"))


def _masse_piece(p, sues):
    v = _valeurs(p, sues)
    return v["masse"] + v.get("ergols", 0) + sum(_masse(x) for x in p["emports"])


def _explose(p):
    o = OBJETS[p["id"]]
    return any(isinstance(x, Munition) for x in p["emports"]) or o.type == "arme" and o.details["genre"] == "missile"


def _defaut(plan):
    """Ce qu'un bon dessinateur évite : déséquilibre, cerveau au chaud, affût qui ne sert aucune arme."""
    milieu = (plan.largeur - 1) / 2
    lourd = [(x - milieu, _masse_piece(p, plan.sues) / len(p["cases"])) for p in plan.pieces for x, _ in p["cases"]]
    pousse = [(p["cases"][0][0] - milieu, OBJETS[p["id"]].valeurs["poussee"]) for p in plan.pieces if regle(p["id"]) == "arriere"]
    axe = sum(x * f for x, f in pousse) / sum(f for _, f in pousse) if pousse else 0
    montees = sum(plan.monture(p) != "fixe" for p in plan.pieces if OBJETS[p["id"]].type == "arme")
    return abs(sum(x * m for x, m in lourd) / sum(m for _, m in lourd) - axe) + 0.4 * len(plan.chauffees()) - 0.5 * montees


def _ameliorer(plan, tours=4):
    """Échange deux pièces, ou en déplace une, tant que cela corrige un défaut."""
    for _ in range(tours):
        mieux, actuel = False, _defaut(plan)
        for p in plan.pieces:
            for q in [q for q in plan.pieces if len(q["cases"]) == len(p["cases"])] + [c for c in sorted(plan.forme) if len(p["cases"]) == 1 and not plan.piece_en(c)]:
                autre = isinstance(q, dict)
                a, b = p["cases"], q["cases"] if autre else (q,)
                if a == b or not _tient(p["id"], b, plan) or autre and not _tient(q["id"], a, plan):
                    continue
                p["cases"] = b
                if autre:
                    q["cases"] = a
                if (n := _defaut(plan)) < actuel - 0.001:
                    mieux, actuel = True, n
                else:
                    p["cases"] = a
                    if autre:
                        q["cases"] = b
        if not mieux:
            return


def _tient(id_, cases, plan):
    """La règle de pose est-elle respectée sur ces cases, sans regarder ce qui les occupe ?"""
    r = regle(id_)
    if r == "arriere":
        return all((x, y + 1) not in plan.forme or (x, y + 1) in cases for x, y in cases)
    return r == "partout" or (any(plan.libres(c) for c in cases) if r == "bord" else abs(cases[0][0] - (plan.largeur - 1) / 2) <= 1)


def composer(composants, nom="Drone", sues=(), emports=(), conduite=0):
    """Un plan correct pour cette liste de pièces : les plus exigeantes d'abord, les lourdes près de l'axe. Lève Interdit si rien ne tient."""
    chassis = next(x for x in composants if x in FORMES)
    plan, milieu = Plan(chassis, nom, sues), (len(FORMES[chassis][0]) - 1) / 2
    reste = list(composants)
    reste.remove(chassis)
    ordre = {"arriere": 0, "axe": 1, "bord": 2, "partout": 3}
    reste.sort(key=lambda x: (ordre[regle(x)], -OBJETS[x].valeurs.get("prises", 1), OBJETS[x].type != "arme", -OBJETS[x].valeurs["masse"], x))
    essais = [0]

    def penchant():
        return sum((x - milieu) * _masse_piece(p, plan.sues) / len(p["cases"]) for p in plan.pieces for x, _ in p["cases"])

    def placer(i):
        if i == len(reste):
            return True
        essais[0] += 1
        if essais[0] > 20000:
            raise Interdit("Aucune disposition trouvée pour ces pièces.")
        x, penche, choix = reste[i], penchant(), []
        interieur = regle(x) == "partout"
        for c in plan.forme:
            for couche in (False, True) if OBJETS[x].valeurs.get("prises", 1) > 1 else (False,):
                try:
                    plan.verifier_pose(x, c, couche)
                except Interdit:
                    continue
                cases = plan.cases_de(x, c, couche)
                bord = sum(bool(plan.libres(k)) for k in cases)
                cote = sum(k[0] - milieu for k in cases) / len(cases)
                choix.append((bord if interieur else 0, abs(penche + cote * OBJETS[x].valeurs["masse"]), c[1] if OBJETS[x].type == "arme" else -c[1], c, couche))
        for *_, c, couche in sorted(choix):
            plan.poser(x, c, couche, conduite)
            if placer(i + 1):
                return True
            plan.pieces.pop()
        return False

    if not placer(0):
        raise Interdit("Aucune disposition trouvée pour ces pièces.")
    _ameliorer(plan)
    for e in emports:
        for p in plan.pieces:
            try:
                plan.accrocher(p["cases"][0], e)
                break
            except Interdit:
                continue
        else:
            raise Interdit(f"{e.nom} ne s'accroche nulle part.")
    return plan


def modele(id_, sues=()):
    """Le plan d'un modèle courant, le nôtre comme le leur."""
    from . import munitions
    nom, composants = MODELES[id_]
    return composer(composants, nom, sues, [munitions.modele(x[9:], sues) if x.startswith("munition:") else modele(x, sues) for x in EMPORTS.get(id_, ())], 1)


def pieces(sues, titres=()):
    """Ce que l'on peut poser avec ces technologies et ces titres, par type ; les châssis à part."""
    r = {"chassis": [], "composant": [], "arme": [], "defense": [], "detecteur": [], "furtivite": [], "munition": []}
    for k, o in OBJETS.items():
        if o.type in r and o.ouvert(sues) and permis(k, titres) and (o.type in ("composant", "munition") or o.sur("drone")):
            r["chassis" if k in FORMES else o.type].append(k)
    return r
