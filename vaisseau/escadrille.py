"""Les drones que l'on construit : ceux que la carrière possède, et ce qu'ils font en bataille.

Un drone est un plan de objets/atelier.py. Il porte ses propres armes, tire de ses propres côtés, et se fait
toucher pièce par pièce. Il revient abîmé, et reste abîmé tant qu'on ne l'a pas remis en état.
"""

from math import hypot, sqrt

from chantier import drones_monde as DM
from chantier.liaisons import CONDUITES
from objets import armes as A
from objets import effort as E
from objets import tenue as T
from objets.atelier import COTES, SEUIL_MARCHE, FORMES, Plan
from objets.atelier import Interdit as PoseInterdite
from objets.atelier import modele as plan_modele
from objets.atelier import pieces, regle
from objets.catalogue import OBJETS
from objets.drones import MODELES, montables
from objets.munitions import MODELES as MUNITIONS
from objets.munitions import assemblables
from objets.munitions import modele as munition

from .arsenal import MISSILES, enregistrer
from .combat import MISSIONS
from .mobile import Mobile
from .moteur import ECHELLE, OrdreInvalide

PLACES_HANGAR = 2          # places de drone par tuile de hangar
DEGATS_DRONE = .12         # millièmes de vaisseau par point : un drone vise bien, mais n'a pas l'énergie d'un vaisseau
LEURRE_PRES = 3000         # km : au-delà, un drone ne passe plus pour nous
TIR_LUI = 10               # secondes entre deux tirs de sa défense sur nos drones
ZONE = 2500                # km autour de lui où nos drones risquent sa défense
GROUPES = ("A", "B", "C", "D")      # autant de formations qu'un poste sait suivre
JOINDRE = 50, .5           # km, puis km/s : ce qui sépare au plus deux groupes dehors pour qu'un drone passe de l'un à l'autre
PLACE = {"eclairage": .6, "attaque": 1.0}      # où se tenir, de nous (0) à lui (1)
ECART = .2                 # les éclaireurs s'écartent de l'axe d'autant de fois la distance : on mesure mieux en regardant d'ailleurs


# --- La carrière ----------------------------------------------------------------------------------------
def atelier(d):
    """{plans: {nom: plan exporté}, drones: [plan exporté]} d'une carrière exportée, ou de c.vie."""
    a = ((d.get("vie") or {}).get("quarts") or {}).get("atelier") or {}
    return {"plans": a.get("plans", {}), "drones": a.get("drones", [])}


def _au_hangar(d):
    """L'atelier fournit l'ordre des plans. Le registre connaît leur état."""
    vie = d.get("vie") or {}
    registre = vie.get("drones", {})
    for i, brut in enumerate(atelier(d)["drones"]):
        uid = brut.get("id")
        fiche = registre.get(uid)
        if fiche is not None:
            if fiche.get("id") != uid or not DM.a_bord(fiche, vie.get("generation_coque", 0)):
                continue
            brut = fiche.get("plan")
        try:
            if brut.get("id", uid) != uid:
                continue
            plan = Plan.importer(brut)
        except (ValueError, KeyError, TypeError, AttributeError):
            continue  # La fiche illisible reste au registre, sans offrir de commande.
        yield i, uid, plan


def places(p):
    """Places de hangar, même pour un drone trop abîmé pour voler."""
    n = p.valeurs()["longueur"]
    return .1 if n <= 1 else 1 if n <= 8 else 2


def places_du_bord(d):
    return PLACES_HANGAR * sum(t["type"] == "hangar" and t["etat"] >= 300 for t in d["vaisseau"]["tuiles"])


def embarques(d):
    """Les drones construits, en état de voler, qui tiennent dans les hangars."""
    r, reste = [], places_du_bord(d)
    for _, _, p in _au_hangar(d):
        if not p.problemes() and places(p) <= reste:
            r.append(p)
            reste -= places(p)
    return r


def etat(p):
    """Part des pièces encore bonnes, sur 1000."""
    return round(sum(x["etat"] for x in p.pieces) / len(p.pieces)) if p.pieces else 0


def cout_reparation(p):
    return sum(round(OBJETS[x["id"]].prix * (ECHELLE - x["etat"]) / ECHELLE) for x in p.pieces)


# --- L'écran de construction --------------------------------------------------------------------------------
def dessiner(plan, faire, d, sues, titres, propres=None):
    """Une action de l'écran de construction ; rend le plan sur la table. Lève Interdit, avec une phrase à montrer, si rien ne doit changer."""
    if faire == "nouveau":
        if d["chassis"] not in pieces(sues, titres)["chassis"]:
            raise PoseInterdite("Ce châssis nous est inconnu.")
        return Plan(d["chassis"], str(d.get("nom") or "Drone")[:24], sues)
    if faire == "modele":
        if d["id"] not in montables(sues):
            raise PoseInterdite("Nous ne savons pas construire ce modèle.")
        return plan_modele(d["id"], sues)
    if not plan:
        raise PoseInterdite("Il n'y a pas de plan sur la table.")
    if faire == "nommer":
        nom = str(d["nom"]).strip()[:24]
        if not nom:
            raise PoseInterdite("Il faut un nom.")
        plan.nom = nom
        return plan
    c = int(d["x"]), int(d["y"])
    if faire == "poser":
        if not any(d["id"] in v for k, v in pieces(sues, titres).items() if k not in ("chassis", "munition")):
            raise PoseInterdite("Cette pièce nous est inconnue.")
        plan.poser(d["id"], c, bool(d.get("couche")), 1)
    elif faire == "retirer":
        plan.retirer(c)
    elif faire == "accrocher":
        siens = propres or {}          # les missiles dessinés à bord, voir missiles.py
        if d["id"] not in siens and d["id"] not in assemblables(sues, titres):
            raise PoseInterdite("Cette munition nous est inconnue.")
        plan.accrocher(c, siens.get(d["id"]) or munition(d["id"], sues))
    elif faire == "decrocher":
        p = plan.piece_en(c)
        if not p or not p["emports"]:
            raise PoseInterdite("Rien n'y est accroché.")
        p["emports"].pop()
    elif faire == "regler":
        n = int(d["conduite"])
        if not plan.piece_en(c) or not 0 <= n < len(A.MEDIATIONS):
            raise PoseInterdite("Réglage impossible.")
        plan.regler(c, n)
    else:
        raise PoseInterdite("Demande inconnue.")
    return plan


def _utile(o, sues):
    """Ce qu'une pièce apporte, en quelques mots."""
    v = o.ameliorees(sues)
    noms = {"poussee": "poussée {} N", "ergols": "ergols {} kg", "energie": "fournit {} kW", "kw": "demande {} kW", "chaleur": "chauffe {} kW", "evacue": "évacue {} kW", "ia": "IA {}", "liaison": "liaison {}",
            "degats": "dégâts {}", "portee": "portée {} km", "emports": "{} emports", "blindage": "blindage {}", "couple": "pivote {}", "masse": "{} kg", "prises": "{} cases"}
    return ", ".join(t.format(f"{v[k]:,}".replace(",", "\u202f")) for k, t in noms.items() if v.get(k))


def table_a_dessin(plan, d, sues, titres, credits, propres=None):
    """Tout ce que l'écran de construction montre."""
    a, stock = atelier(d), []
    for i, uid, p in _au_hangar(d):
        stock.append({"n": i, "id": uid, "nom": p.nom, "etat": etat(p), "reparer": cout_reparation(p), "places": places(p)})
    pal = pieces(sues, titres)
    r = {"places": places_du_bord(d), "drones": stock, "plans": sorted(a["plans"]), "modeles": [{"id": k, "nom": MODELES[k][0]} for k in montables(sues)],
         "chassis": [{"id": k, "nom": OBJETS[k].nom, "utile": _utile(OBJETS[k], sues), "usage": OBJETS[k].usage} for k in pal["chassis"]],
         "pieces": {t: [{"id": k, "nom": OBJETS[k].nom, "regle": regle(k), "prises": OBJETS[k].valeurs.get("prises", 1), "prix": OBJETS[k].prix, "utile": _utile(OBJETS[k], sues), "usage": OBJETS[k].usage} for k in pal[t]]
                    for t in ("composant", "arme", "defense", "detecteur", "furtivite")},
         "munitions": [{"id": k, "nom": MUNITIONS[k][0], "utile": f"{munition(k, sues).masse} kg"} for k in assemblables(sues, titres)]
                      + [{"id": k, "nom": m.nom, "utile": f"{m.masse} kg, dessinée à bord"} for k, m in (propres or {}).items()], "plan": None}
    if plan:
        pb = plan.problemes(sues, titres)
        r["plan"] = {**plan.exporter(), "types": {p["id"]: OBJETS[p["id"]].type for p in plan.pieces}, "problemes": pb, "avertissements": plan.avertissements(), "prix": plan.prix,
                     "conduites": [{"n": n, "nom": A.MEDIATIONS[n]["nom"]} for n in plan.conduites()], "bilan": plan.bilan() if not _refuse(plan) else None,
                     "armes": [{"nom": f["nom"], "portee": f["portee"], "degats": f["degats"], "cotes": [{"arriere": "arrière"}.get(x, x) for x in cotes]} for f, cotes in plan.armes()],
                     "constructible": not pb and plan.prix <= credits}
    return r


def _refuse(plan):
    try:
        plan.drone()
    except ValueError as e:
        return str(e)
    return None


# --- La bataille ------------------------------------------------------------------------------------------------
class Groupe(Mobile):
    """Des drones qui volent ensemble, au rythme du plus lent : une place, un élan, une mission."""

    def __init__(self, nom, plans, nombre, profil, x=0.0, y=0.0, vx=0.0, vy=0.0, mission="bord"):
        super().__init__(x, y, vx, vy)
        self.nom, self.plans, self.nombre, self.profil = nom, plans, nombre, profil      # plans : les drones construits ; sans eux, nombre compte ceux de série
        self.mission = mission                       # celle du premier groupe se lit dans ordres["drones"]
        self.eclaire, self.g, self.amarre = False, 0.0, True
        self.contre = None                           # l'adversaire qu'on lui a désigné ; None : celui que vise le bord


class Escadrille:
    """La part de Bataille qui fait voler nos drones, de série ou construits, en un ou plusieurs groupes.
    Le premier groupe porte la mission écrite dans ordres["drones"], que les règles simples de Combat connaissent."""

    def _armer_flotte(self, bord):
        self.flotte = [Plan.importer(x) if isinstance(x, dict) else x for x in bord.get("flotte", ())][:self.drones] if self.drones else []
        self._construite = bool(self.flotte)
        self._prets_drones, self._coups = {}, {}
        self._numeros = {id(p): n for n, p in enumerate(self.flotte)}
        self.lances, self._tenues, self.g_drones = set(), {}, 0.0      # lancés : ceux dont l'IA a l'ordre de passer sa limite
        self.eclaire, self.repartis_a_la_main = False, False
        self.groupes = [Groupe(GROUPES[0], list(self.flotte), self.drones, self.profil, self.nous.x, self.nous.y, self.nous.vx, self.nous.vy)]
        self._recompter()

    # --- Les groupes ---------------------------------------------------------------------------------------
    @property
    def escadrille(self):
        """Le premier groupe."""
        return self.groupes[0]

    def numero(self, p):
        """Le rang d'un drone construit au départ."""
        return self._numeros[id(p)]

    def mission(self, g):
        return self.ordres["drones"] if g is self.groupes[0] else g.mission

    def _cible_de(self, g):
        return self._de_preference(g.contre)

    def _eclaire_lui(self):
        """Des éclaireurs regardent-ils celui dont on parle ?"""
        return self.eclaire and (not self.plusieurs or any(g.eclaire and self._cible_de(g) is self._a for g in self.groupes))

    def _affecter(self, g, mission):
        g.mission = mission
        if g is self.groupes[0]:
            self.ordres["drones"] = mission

    def groupes_dehors(self):
        return [g for g in self.groupes if g.nombre and self.mission(g) != "bord"]

    def _au_hangar(self, g):
        return self.mission(g) == "bord"

    def _recompter(self):
        """Ce qui vole encore : le compte, le profil et les armes, groupe par groupe. Un groupe vide disparaît."""
        from .materiel import moyenne
        missions = {g.nom: self.mission(g) for g in self.groupes}
        if self._construite:
            for g in self.groupes:
                g.nombre = len(g.plans)
        self.groupes = [g for g in self.groupes if g.nombre] or self.groupes[:1]
        self._affecter(self.groupes[0], missions[self.groupes[0].nom] if self.groupes[0].nombre else "bord")
        self.drones = sum(g.nombre for g in self.groupes)
        if not self._construite:
            return
        self.flotte = sorted((p for g in self.groupes for p in g.plans), key=self.numero)
        self._groupe_de = {id(p): g for g in self.groupes for p in g.plans}
        self._tenues = {id(p): T.tenues(p) for p in self.flotte}
        self._accelerations = {id(p): p.drone().acceleration for p in self.flotte}      # refaites seulement quand un drone perd quelque chose
        for g in self.groupes:
            if g.plans:
                g.profil = moyenne([p.drone().profil() for p in g.plans], g.nombre)
        if self.flotte:
            self.profil = moyenne([p.drone().profil() for p in self.flotte], self.drones)
        self._armes = {id(p): [(f, cotes, enregistrer(f["id"], p) if "chercheur" in f else None) for f, cotes in p.armes()] for p in self.flotte}

    def _oublier(self, p):
        """Ce drone n'est plus à nous."""
        self.flotte.remove(p)
        self._groupe_de[id(p)].plans.remove(p)

    def _repartition(self, voulue):
        """[(drone construit, ou nombre de drones de série), de, vers], après avoir tout vérifié. Lève OrdreInvalide.
        voulue : {groupe: numéros des drones qui y passent}, ou {groupe: nombre} pour des drones de série."""
        if not isinstance(voulue, dict) or not voulue or set(voulue) - set(GROUPES):
            raise OrdreInvalide("Groupes possibles : " + ", ".join(GROUPES) + ".")
        actuels, mouvements = {g.nom: g for g in self.groupes}, []
        if self._construite:
            de = {self.numero(p): p for p in self.flotte}
            cites = [n for v in voulue.values() if isinstance(v, (list, tuple)) for n in v]
            if any(not isinstance(v, (list, tuple)) for v in voulue.values()) or any(isinstance(n, bool) or not isinstance(n, int) or n not in de for n in cites) or len(set(cites)) < len(cites):
                raise OrdreInvalide("Donnez, pour chaque groupe, les numéros de drones encore là, une seule fois chacun.")
            mouvements = [(de[n], self._groupe_de[id(de[n])].nom, nom) for nom, v in voulue.items() for n in v if self._groupe_de[id(de[n])].nom != nom]
        else:
            if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in voulue.values()) or sum(voulue.values()) > self.drones:
                raise OrdreInvalide(f"Nous avons {self.drones} drones à répartir.")
            compte = {**{g.nom: g.nombre for g in self.groupes}, **{n: 0 for n in voulue if n not in actuels}}
            trop = {n: compte[n] - voulue[n] for n in voulue if compte[n] > voulue[n]}
            libres = {n: k for n, k in compte.items() if n not in voulue and k}
            for nom, n in voulue.items():
                manque = max(0, n - compte[nom])
                for source in (trop, libres):          # d'abord ceux qu'on retire d'un autre groupe, puis les plus nombreux
                    for k in sorted(source, key=source.get, reverse=True):
                        pris = min(manque, source[k])
                        if pris:
                            mouvements.append((pris, k, nom))
                            source[k] -= pris
                            manque -= pris
            reste = [(n, k) for k, n in trop.items() if n]
            if reste:                                  # rendus sans destination : au premier groupe dont on n'a rien dit
                accueil = next((g.nom for g in self.groupes if g.nom not in voulue), None) or next((n for n in GROUPES if n not in voulue), None)
                if not accueil:
                    raise OrdreInvalide("Il reste des drones sans groupe.")
                mouvements += [(n, k, accueil) for n, k in reste]
        lieux = dict(actuels)
        for quoi, de, vers in mouvements:
            a, b = actuels[de], lieux.setdefault(vers, actuels[de])
            dedans = self._au_hangar(a)
            if not dedans and not self.liaison():
                raise OrdreInvalide("La liaison est coupée : les drones ne vous entendent plus.")
            if not dedans and self._construite and not quoi.drone().total["liaison"]:
                raise OrdreInvalide(f"{quoi.nom} pense seul : une fois dehors, il ne reçoit plus d'ordre.")
            dx, dy, vx, vy = a.vers(b)
            if self._au_hangar(b) != dedans or not dedans and (hypot(dx, dy) > JOINDRE[0] or hypot(vx, vy) > JOINDRE[1]):
                raise OrdreInvalide(f"Le groupe {de} et le groupe {vers} sont trop loin l'un de l'autre : donnez-leur la même mission, ou rappelez-les, et attendez qu'ils se rejoignent.")
        return mouvements

    def _deplacer(self, mouvements):
        for quoi, de, vers in mouvements:
            a = next(g for g in self.groupes if g.nom == de)
            b = next((g for g in self.groupes if g.nom == vers), None)
            if not b:                                  # il part d'où ils étaient, avec leur élan et leur mission
                b = Groupe(vers, [], 0, a.profil, a.x, a.y, a.vx, a.vy, self.mission(a))
                b.amarre, b.eclaire, b.contre = a.amarre, a.eclaire, a.contre
                self.groupes.append(b)
            if self._construite:
                a.plans.remove(quoi)
                b.plans.append(quoi)
            else:
                a.nombre -= quoi
                b.nombre += quoi
        if mouvements:
            self._recompter()

    def _commander_drones(self, o):
        """o : "repartir", voir _repartition ; "drones" : une mission pour tous, ou {groupe: mission} ; "viser" : {groupe: adversaire, ou None pour suivre le bord}."""
        mouvements = self._repartition(o["repartir"]) if "repartir" in o else []
        noms = {g.nom for g in self.groupes} | {vers for _, _, vers in mouvements}
        missions = o.get("drones", {})
        if isinstance(missions, dict):
            if set(missions) - noms:
                raise OrdreInvalide("Nos groupes : " + ", ".join(sorted(noms)) + ".")
        else:
            missions = {n: missions for n in sorted(noms)}
        for m in missions.values():
            if not isinstance(m, str) or m not in MISSIONS:
                raise OrdreInvalide("Missions des drones : " + ", ".join(MISSIONS) + ".")
            if m != "bord" and not self.drones:
                raise OrdreInvalide("Vous n'avez plus de drones.")
        if missions and (self.coupee or any(m != "bord" for m in missions.values())) and not self.liaison():
            raise OrdreInvalide("La liaison est coupée : les drones ne vous entendent plus.")
        viser = o.get("viser", {})
        if not isinstance(viser, dict) or set(viser) - noms:
            raise OrdreInvalide("Nos groupes : " + ", ".join(sorted(noms)) + ".")
        viser = {n: a if a is None else self._adverse(a) for n, a in viser.items()}
        if viser and self.groupes_dehors() and not self.liaison():
            raise OrdreInvalide("La liaison est coupée : les drones ne vous entendent plus.")
        self._deplacer(mouvements)
        for g in self.groupes:
            if g.nom in missions:
                self._affecter(g, missions[g.nom])
            if g.nom in viser:
                g.contre = viser[g.nom]

    # --- Ce que l'officier des drones, ou l'IA, en ferait ---------------------------------------------------
    def _role(self, g):
        """À quoi sert un groupe : l'escorte reste près de nous, les éclaireurs regardent, les autres vont chercher l'ennemi."""
        if self._construite and not any(self._armes[id(p)] for p in g.plans):
            return "eclaireurs" if self.yeux_drones(g) else "escorte"
        if len(self.groupes) == 1:
            return "tout"
        chasseurs = [x for x in self.groupes if not self._construite or any(self._armes[id(p)] for p in x.plans)]
        return "escorte" if len(chasseurs) > 1 and g is max(chasseurs, key=lambda x: x.profil["interception"]) else "frappe"

    def _groupes_utiles(self):
        """Comment les séparer, ou None : ceux qui n'ont que des yeux d'un côté, puis la moitié des autres en escorte."""
        if self.repartis_a_la_main or len(self.groupes) > 1 or not self._au_hangar(self.groupes[0]):
            return None
        if not self._construite:
            return {"B": self.drones // 2} if self.drones >= 4 else None
        guets = [p for p in self.flotte if not self._armes[id(p)] and self._yeux(p)]
        armes = sorted((p for p in self.flotte if p not in guets), key=lambda p: -p.drone().profil()["interception"])
        lots = [x for x in (armes[:len(armes) // 2] if len(armes) >= 4 else [], armes[len(armes) // 2:] if len(armes) >= 4 else armes, guets) if x]
        return {n: [self.numero(p) for p in lot] for n, lot in list(zip(GROUPES, lots))[1:]} if len(lots) > 1 else None

    def _mission_utile(self, g, proche, d):
        role, seul = self._role(g), len(self.groupes) == 1
        if role == "escorte" and not seul:
            return "interception" if proche < 500 else "bord"
        if role == "eclaireurs":       # à part, ils attendent qu'il soit à leur portée : plus loin, leur liaison ouverte nous expose pour rien
            return ("eclairage" if 6000 < d < 25_000 else "bord") if not seul else "eclairage" if d > 25_000 else "interception" if proche < 500 else "bord"
        mission = "interception" if proche < 500 and seul else "eclairage" if d > 25_000 else "attaque"
        if self._construite:                           # de vrais tireurs : on ne les sort que pour s'en servir
            mission = "attaque" if d < 14_000 else mission if mission == "interception" else "bord"
        if mission == "attaque" and not self._tirable(self._cible_de(g)):      # on va voir de près, on ne mord pas
            return "bord" if self._construite else "eclairage"
        return mission

    def _distance_de(self, g, d):
        """La distance de l'adversaire de ce groupe ; d : celle de la cible du bord."""
        a = self._cible_de(g)
        return d if a is self.vise else self.nous.distance(a.piste_lui or a.eux)

    def _conseiller_drones(self, proche, d):
        o = {}
        if not self.drones or self.intrusion > 700:
            voulu = {g.nom: "bord" for g in self.groupes}
        else:
            lots = self._groupes_utiles()
            if lots:
                return {"repartir": lots}, f"drones : {len(lots) + 1} groupes séparés", "Les uns nous couvrent, les autres vont voir."
            voulu = {g.nom: self._mission_utile(g, proche, self._distance_de(g, d)) for g in self.groupes}
        o = {g.nom: voulu[g.nom] for g in self.groupes if voulu[g.nom] != self.mission(g)}
        if not o:
            return None
        neuve = next(iter(o.values()))
        raison = {"bord": ("Leur liaison cède." if self.intrusion > 700 else "Il est trop loin pour eux.") if self.drones else "Il n'y en a plus.", "interception": "Des missiles arrivent.",
                  "eclairage": "Allons voir de plus près.", "attaque": "Occupons sa défense."}[neuve]
        if len(self.groupes) == 1:
            return {"drones": neuve}, f"drones : {MISSIONS[neuve]['nom']}", raison
        return {"drones": o}, ", ".join(f"groupe {n} : {MISSIONS[m]['nom']}" for n, m in o.items()), raison

    # --- Le vol ----------------------------------------------------------------------------------------------
    def _voler_drones(self):
        """Une seconde. Chaque groupe rejoint sa place, à la poussée de son plus lent, en gardant de quoi freiner."""
        for g in list(self.groupes):
            with self._sur(self._cible_de(g)):
                self._voler_groupe(g, self.mission(g))
        self.eclaire = any(g.eclaire for g in self.groupes)
        self.g_drones = max(g.g for g in self.groupes)

    def _voler_groupe(self, e, m):
        if m == "bord" or not e.nombre:
            e.x, e.y, e.vx, e.vy = self.nous.x, self.nous.y, self.nous.vx, self.nous.vy
            e.eclaire = False
            self._secouer_drones(e, 0)
            return
        k = PLACE.get(m, .04)
        ex, ey = self._ecart(e, m, self.eux)
        bx, by = self.nous.x + (self.eux.x - self.nous.x) * k + ex, self.nous.y + (self.eux.y - self.nous.y) * k + ey
        bvx, bvy = self.nous.vx + (self.eux.vx - self.nous.vx) * k, self.nous.vy + (self.eux.vy - self.nous.vy) * k
        dx, dy = bx - e.x, by - e.y
        d, a = hypot(dx, dy) or 1, self.poussee_drones(e)
        v = sqrt(a * d)                       # s'arrêter à temps : la moitié de la course pour freiner
        wx, wy = bvx + dx / d * v - e.vx, bvy + dy / d * v - e.vy
        w = hypot(wx, wy) or 1
        e.avancer(wx / w * min(a, w), wy / w * min(a, w))
        self._secouer_drones(e, min(a, w) * 1000 / 9.81)
        e.eclaire = m == "eclairage" and bool(self.yeux_drones(e)) and e.distance(self.eux) < 30_000

    def _ecart(self, g, m, lui):
        """km : le pas de côté des éclaireurs. Deux groupes d'éclaireurs prennent chacun un bord."""
        if m != "eclairage":
            return 0.0, 0.0
        k = ECART * (-1 if [x for x in self.groupes if self.mission(x) == m].index(g) % 2 else 1)
        return (self.nous.y - lui.y) * k, (lui.x - self.nous.x) * k

    def _drones_interceptent(self, menaces):
        """Chaque groupe en interception vise la salve la plus proche de lui."""
        for g in self.groupes:
            if self.mission(g) == "interception" and g.nombre:
                s = min(menaces, key=lambda s: s.distance(g))
                if s.distance(g) < 4000:
                    for i in range(g.nombre):
                        self._abattre(s, self.chasse(g.profil), "drone", *self._adresse(g), i)

    def _adresse(self, g):
        """Ce qui distingue les hasards d'un groupe de ceux du premier."""
        return () if g is self.groupes[0] else (g.nom,)

    def _harceler(self):
        """Deux minutes de tirs des drones de série au contact."""
        for g in self.groupes:
            a = self._cible_de(g)
            if self.mission(g) == "attaque" and g.nombre and not self._construite and g.distance(a.eux) < 1500 and self._tirable(a, g.contre is a):
                with self._sur(a):
                    self._coup_porte(12 * g.nombre * g.profil["attaque"] // 500 * (ECHELLE if self.coupee else self.guidage) // ECHELLE)

    # --- Ce que les règles de Combat demandent ----------------------------------------------------------------
    def _poids(self, mission):
        """Ceux qui attaquent n'occupent que la défense de celui qu'ils attaquent."""
        return sum(g.nombre * g.profil[mission] for g in self.groupes if self.mission(g) == mission and (mission != "attaque" or self._cible_de(g) is self._a))

    def _en_mission(self, mission):
        return sum(g.nombre for g in self.groupes if self.mission(g) == mission)

    def _dehors(self):
        return bool(self.groupes_dehors())

    def _protection(self):
        return min((g.profil["protection"] for g in self.groupes_dehors()), default=self.profil["protection"])

    # --- La liaison : tant qu'elle tient, on commande et l'IA assiste ; coupée, l'IA suit sa conduite ---
    def liaison(self):
        """Quelqu'un à bord peut-il encore parler aux drones ?"""
        return self.p.modules["com"] >= 200 and self.guidage > 0 and self.intrusion < 900 and bool(self.p.vivants() or self.ia_active())

    @staticmethod
    def _yeux(p):
        return {x["id"] for x in p.actives if "canal" in OBJETS[x["id"]].details}

    def yeux_drones(self, g=None):
        """Ce que ce groupe, ou tous, regarde pour nous. Les drones de série n'ont des yeux qu'en éclairage."""
        groupes = [x for x in ([g] if g else self.groupes) if x.nombre]
        if not self._construite:
            return ["yeux_optiques"] if any(self.mission(x) == "eclairage" for x in groupes) else []
        return sorted({o for x in groupes for p in x.plans for o in self._yeux(p)})

    def _drone_leurre(self, *adresse):
        """Vrai si un drone qui joue le vaisseau prend ce missile pour lui. Il y laisse souvent des pièces."""
        groupes = [g for g in self.groupes if self.mission(g) == "leurre" and g.nombre and g.distance(self.nous) <= LEURRE_PRES]
        appats = [(g, p) for g in groupes for p in (g.plans if self._construite else [None] * g.nombre)]
        if not appats or not self._reussit(min(600, sum(60 + 120 * (p.drone().total["leurres"] if p else 0) for _, p in appats)), "drone leurre", *adresse):
            return False
        g, p = appats[self._de("lequel leurre", *adresse) % len(appats)]
        if p:
            self._frapper_drone(p, 800, "leurre", *adresse)
        elif self._reussit(500, "drone pris", *adresse):
            g.nombre -= 1
            self._recompter()
            self._noter(f"Un drone prend un missile à notre place, il en reste {self.drones}.")
        return True

    def _suivre_liaison(self):
        dehors = self.groupes_dehors()
        if not dehors:
            self.coupee = False
            return
        if self.liaison():
            if self.coupee:
                self.coupee = False
                self._noter("Liaison rétablie : les drones reprennent vos ordres.")
            return
        c = self.conduite_ia
        if not self.coupee:
            self.coupee = True
            self._noter(f"Liaison coupée avec les drones. Leur IA suit sa conduite : {CONDUITES[c['mode']]['nom']}" + (", en évitant les parties vitales." if c["epargner"] else "."))
        # Protéger : des signes de vie à bord, on reste autour ; sinon il n'y a plus que l'ennemi à tenir.
        mission = {"proteger": "interception" if self.p.vivants() else "attaque", "rentrer": "bord", "achever": "attaque"}.get(c["mode"])
        for g in dehors if mission else ():
            self._affecter(g, mission)

    def _retenue(self):
        return self.coupee and self.conduite_ia["epargner"]

    def _coup_porte(self, e):
        """Un coup de drone au but. Sans ordre et avec retenue, il cherche les capteurs et les armes, pas les gens ni le réacteur."""
        self._notre_coup()
        if not self._retenue():
            return self._blesser_lui(e)
        self.sourd = min(ECHELLE, self.sourd + (sum(e.values()) if isinstance(e, dict) else e))

    def poussee_drones(self, g=None):
        """km/s² du plus lent : un groupe reste ensemble. Chaque IA s'arrête avant que son drone casse, sauf ordre."""
        return min(map(self._g_permis, (g or self.groupes[0]).plans)) * 9.81 / 1000 if self.flotte else .06

    def _g_permis(self, p):
        return E.permise(self._tenues[id(p)], self._accelerations[id(p)], id(p) in self.lances)

    def lancer_drone(self, n, oui):
        """Le capitaine ordonne à l'IA d'un drone de dépasser sa limite, ou la lui rend."""
        self._en_cours()
        self._present()
        p = next((p for p in self.flotte if self._numeros[id(p)] == n), None)
        if not p or isinstance(n, bool):
            raise OrdreInvalide("Ce drone n'est plus là.")
        if self.mission(self._groupe_de[id(p)]) != "bord" and not p.drone().total["liaison"]:
            raise OrdreInvalide(f"{p.nom} pense seul : une fois dehors, il ne reçoit plus d'ordre.")
        if bool(oui) == (id(p) in self.lances):
            return
        (self.lances.add if oui else self.lances.discard)(id(p))
        self._noter(f"{p.nom} : son IA " + ("a l'ordre de dépasser sa limite." if oui else "reprend sa limite."))

    def _secouer_drones(self, groupe, g):
        """Une seconde de cette accélération. D'abord rien, puis des fissures, puis des pièces perdues."""
        groupe.g = g
        for p in list(groupe.plans):
            tenues = self._tenues[id(p)]
            if g <= min(tenues, default=g) and not any(x.get("effort") for x in p.actives):
                continue
            avant = etat(p)
            mortes = E.secouer(p, tenues, g, 1, SEUIL_MARCHE)
            if mortes or etat(p) != avant:
                self._apres_coup(p, mortes, "secoué")

    def _frapper_drone(self, p, force, *adresse):
        n = self._de("angle", *adresse)
        cote = list(COTES)[n % 4]
        rang = n // 4 % (plan_largeur(p) if cote in ("avant", "arriere") else p.hauteur)
        self._apres_coup(p, p.frapper(cote, rang, force), "touché")

    def _apres_coup(self, p, mortes, comment):
        if _refuse(p) or not any(p.valeurs(x).get("poussee") for x in p.actives):
            self._oublier(p)
            self._noter(f"{p.nom} : perdu.")
        elif mortes:
            self._noter(f"{p.nom} {comment} : {', '.join(OBJETS[x].nom.lower() for x in mortes)} hors service.")
        if mortes or p not in self.flotte:
            self._recompter()
        else:
            self._tenues[id(p)] = T.tenues(p)       # abîmée, une pièce tient moins bien
            self._accelerations[id(p)] = p.drone().acceleration

    def _jouer_drones(self, o):
        """Deux minutes de mission : ce que chaque groupe y perd."""
        for g in list(self.groupes):
            m, lieu = self.mission(g), self._adresse(g)
            if m == "bord":
                continue
            if self._construite:
                for p in list(g.plans):
                    if m != "attaque" and self._reussit(self.risque(m, g.profil) * 2, "drone", self.pas, self.numero(p)):
                        self._frapper_drone(p, 700, self.pas, self.numero(p))
                continue
            perdus = sum(self._reussit(self.risque(m, g.profil), "drone", self.pas, *lieu, i) for i in range(g.nombre))
            g.nombre -= perdus
            if perdus:
                self._noter(f"{perdus} drone{'s perdus' if perdus > 1 else ' perdu'} en {MISSIONS[m]['nom']}, il en reste {self.drones - perdus}.")
                self._recompter()

    def _jouer_piratage(self, gain, variation):
        """Seul un drone qui obéit à une liaison peut changer de camp. Celui qui pense seul n'écoute personne, nous compris."""
        if self._construite and not self._lies() and self.ordres["piratage"] != "attaquer":
            variation = min(variation, -50)
        super()._jouer_piratage(gain, variation)

    def _lies(self):
        """Nos drones sortis qui obéissent à une liaison, le moins protégé d'abord."""
        return sorted((p for g in self.groupes_dehors() for p in g.plans if p.drone().total["liaison"]), key=lambda p: p.drone().total["protection"])

    def _drones_retournes(self):
        """L'intrus prend les drones construits un par un, le moins protégé d'abord ; ceux de série d'un coup, mais un seul groupe : le plus proche de lui.
        Ce qui reste de ce groupe rentre."""
        if self._construite:
            lies = self._lies()
            if not lies:
                return 0
            g, n = self._groupe_de[id(lies[0])], 1
            self._oublier(lies[0])
        else:
            dehors = self.groupes_dehors()
            if not dehors:
                return 0
            g = min(dehors, key=lambda g: g.distance(self.eux))
            n, g.nombre = g.nombre, 0
        self._affecter(g, "bord")
        g.eclaire = False
        self._recompter()
        return n

    def _cle_coup(self,p,j,f):
        return id(p),f.get("uid_arme",str(j)+":"+f["id"])

    def _drones_combattent(self):
        if self._construite and self.flotte:
            for a in self.presents:
                if not a.piste_lui and self._tirable(a, any(self.mission(g) == "attaque" and g.contre is a for g in self.groupes)):
                    with self._sur(a):
                        self._drones_sur_lui()

    def _drones_sur_lui(self):
        vues = {}
        for g in self.groupes:
            if self.mission(g) == "attaque" and self._cible_de(g) is self._a:
                dx, dy, vx, vy = g.vers(self.eux)
                d = hypot(dx, dy)
                vues[g.nom] = d, abs(dx * vy - dy * vx) / (d or 1)
        if not vues:
            return
        for i, p in enumerate(self.flotte):
            g = self._groupe_de[id(p)]
            if g.nom not in vues:
                continue
            d, travers = vues[g.nom]
            tete = pense(p)
            if self.coupee and not tete:        # noyau détruit : personne ne lui dit quoi faire, et lui non plus ne le sait pas
                continue
            for j, (f, cotes, missile) in enumerate(self._armes[id(p)]):
                cle = self._cle_coup(p,j,f)
                if self._prets_drones.get(cle, 0) > self.instant or f["munitions"] and self._coups.get(cle, 0) >= f["munitions"]:
                    continue
                if missile:
                    if d > f["portee"] / 2:
                        continue
                    self._lancer_du_drone(missile, p)
                elif f["famille"] not in A.TIRS or d > f["portee"]:
                    continue
                elif "avant" in cotes or len(cotes) > 2:       # le drone se tourne vers sa cible : une arme arrière ne la voit pas
                    chance = A.chance_toucher(f, d, travers, min(ECHELLE, self.acc_lui * 1e3 / 30 * ECHELLE)) * (ECHELLE if self.coupee else self.guidage) // ECHELLE * (100 if tete else 60) // 100
                    if self._reussit(chance, "drone tire", i, j, self.instant):
                        self._coup_porte(self._coup_de_drone(f, d))
                self._coups[cle] = self._coups.get(cle, 0) + 1
                self._prets_drones[cle] = self.instant + max(1, round(f["recharge"]))
        exposes = [p for p in self.flotte if vues.get(self._groupe_de[id(p)].nom, (ZONE,))[0] < ZONE] if self.instant % TIR_LUI == 0 and self.ennemi else ()
        if exposes:
            p = exposes[self._de("vise", self.instant) % len(exposes)]
            if self._reussit(max(80, 420 * self.f["rapprochee"] - p.drone().profil()["esquive"] // 3), "contre drone", self.instant):
                self._frapper_drone(p, 500, "defense", self.instant)

    def _coup_de_drone(self, f, d):
        from .espace import _effets
        return _effets(f["famille"], f["degats"], d / f["portee"], 0, ECHELLE - self._a.gabarit["blindage"], DEGATS_DRONE)

    def _lancer_du_drone(self, missile, p):
        from .espace import Salve
        self._salves_drones = getattr(self, "_salves_drones", 0) + 1
        s = Salve(f"D{self._salves_drones}", "nous", self._groupe_de[id(p)], {missile: 1}, "croisiere", self.chances()["missile"], 1)
        s.adv, s.sciemment = self._a, self._sciemment(self._a)
        self._inscrire_salve(s, self._groupe_de[id(p)])
        self._noter(f"{p.nom} tire : {MISSILES[missile]['nom']}.")

    def vue_drones(self):
        return [{"n": self.numero(p), "groupe": self._groupe_de[id(p)].nom, **self._vue_effort(p), "nom": p.nom, "etat": etat(p), "armes": [f["nom"] for f, _ in p.armes()], "mortes": [OBJETS[x["id"]].nom for x in p.pieces if x["etat"] < 300]} for p in self.flotte]

    def vue_groupes(self):
        return [{"nom": g.nom, "nombre": g.nombre, "mission": self.mission(g), "x": g.x, "y": g.y, "g": round(g.g, 1), "loin": round(g.distance(self.nous)), "dehors": not self._au_hangar(g), "contre": g.contre.id if g.contre and not g.contre.fin else None} for g in self.groupes if g.nombre]

    def _vue_effort(self, p):
        tenues, moteur = self._tenues[id(p)], self._accelerations[id(p)]
        limite, piece = E.fragile(p, tenues)
        cede = E.menacees(tenues, moteur)
        return {"moteur": round(moteur, 1), "limite": round(limite, 1) if piece else None, "fragile": piece and OBJETS[piece].nom, "lance": id(p) in self.lances, "bride": moteur > limite, "pense": pense(p),
                "seul": not p.drone().total["liaison"], "cede": round(cede[0][1], 1) if cede else None, "effort": round(100 * min(1, max((x.get("effort", 0) for x in p.actives), default=0)))}


def pense(p):
    """Son noyau d'IA est-il encore entier ?"""
    return any(p.valeurs(x).get("ia") for x in p.actives)


def plan_largeur(p):
    return len(FORMES[p.chassis][0])

