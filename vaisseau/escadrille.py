"""Les drones que l'on construit : ceux que la carrière possède, et ce qu'ils font en bataille.

Un drone est un plan de objets/atelier.py. Il porte ses propres armes, tire de ses propres côtés, et se fait
toucher pièce par pièce. Il revient abîmé, et reste abîmé tant qu'on ne l'a pas remis en état.
"""

from math import hypot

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
from .moteur import ECHELLE, OrdreInvalide

PLACES_HANGAR = 2          # places de drone par tuile de hangar
DEGATS_DRONE = .12         # millièmes de vaisseau par point : un drone vise bien, mais n'a pas l'énergie d'un vaisseau
TIR_LUI = 10               # secondes entre deux tirs de sa défense sur nos drones
ZONE = 2500                # km autour de lui où nos drones risquent sa défense


# --- La carrière ----------------------------------------------------------------------------------------
def atelier(d):
    """{plans: {nom: plan exporté}, drones: [plan exporté]} d'une carrière exportée, ou de c.vie."""
    a = ((d.get("vie") or {}).get("quarts") or {}).get("atelier") or {}
    return {"plans": a.get("plans", {}), "drones": a.get("drones", [])}


def places(p):
    """Places de hangar, même pour un drone trop abîmé pour voler."""
    n = OBJETS[p.chassis].valeurs["longueur"]
    return .1 if n <= 1 else 1 if n <= 8 else 2


def places_du_bord(d):
    return PLACES_HANGAR * sum(t["type"] == "hangar" and t["etat"] >= 300 for t in d["vaisseau"]["tuiles"])


def embarques(d):
    """Les drones construits, en état de voler, qui tiennent dans les hangars."""
    r, reste = [], places_du_bord(d)
    for x in atelier(d)["drones"]:
        p = Plan.importer(x)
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
    for i, x in enumerate(a["drones"]):
        p = Plan.importer(x)
        stock.append({"n": i, "nom": p.nom, "etat": etat(p), "reparer": cout_reparation(p), "places": places(p)})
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
class Escadrille:
    """La part de Bataille qui fait voler des drones construits. Sans eux, l'escadrille ordinaire de Combat."""

    def _armer_flotte(self, bord):
        self.flotte = [Plan.importer(x) if isinstance(x, dict) else x for x in bord.get("flotte", ())][:self.drones] if self.drones else []
        self._construite = bool(self.flotte)
        self._prets_drones, self._coups = {}, {}
        self._numeros = {id(p): n for n, p in enumerate(self.flotte)}
        self.lances, self._tenues, self.g_drones = set(), {}, 0.0      # lancés : ceux dont l'IA a l'ordre de passer sa limite
        if self.flotte:
            self.drones = len(self.flotte)
            self._recompter()

    # --- La liaison : tant qu'elle tient, on commande et l'IA assiste ; coupée, l'IA suit sa conduite ---
    def liaison(self):
        """Quelqu'un à bord peut-il encore parler aux drones ?"""
        return self.p.modules["com"] >= 200 and self.guidage > 0 and self.intrusion < 900 and bool(self.p.vivants() or self.ia_active())

    def _suivre_liaison(self):
        if not self.drones or self.ordres["drones"] == "bord":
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
        if c["mode"] == "proteger":     # des signes de vie à bord : on reste autour ; sinon il n'y a plus que l'ennemi à tenir
            self.ordres["drones"] = "interception" if self.p.vivants() else "attaque"
        elif c["mode"] != "poursuivre":
            self.ordres["drones"] = {"rentrer": "bord", "achever": "attaque"}[c["mode"]]

    def _retenue(self):
        return self.coupee and self.conduite_ia["epargner"]

    def _coup_porte(self, e):
        """Un coup de drone au but. Sans ordre et avec retenue, il cherche les capteurs et les armes, pas les gens ni le réacteur."""
        if not self._retenue():
            return self._blesser_lui(e)
        self.sourd = min(ECHELLE, self.sourd + (sum(e.values()) if isinstance(e, dict) else e))

    def _recompter(self):
        """Le profil et les armes de ce qui vole encore."""
        from .materiel import moyenne
        self.drones = len(self.flotte)
        self._tenues = {id(p): T.tenues(p) for p in self.flotte}
        if self.flotte:
            self.profil = moyenne([p.drone().profil() for p in self.flotte], self.drones)
        self._armes = [[(f, cotes, enregistrer(f["id"], p) if "chercheur" in f else None) for f, cotes in p.armes()] for p in self.flotte]

    def poussee_drones(self):
        """km/s² du plus lent : l'escadrille reste ensemble. Chaque IA s'arrête avant que son drone casse, sauf ordre."""
        return min(map(self._g_permis, self.flotte)) * 9.81 / 1000 if self.flotte else .06

    def _g_permis(self, p):
        return E.permise(self._tenues[id(p)], p.drone().acceleration, id(p) in self.lances)

    def lancer_drone(self, n, oui):
        """Le capitaine ordonne à l'IA d'un drone de dépasser sa limite, ou la lui rend."""
        self._en_cours()
        self._present()
        p = next((p for p in self.flotte if self._numeros[id(p)] == n), None)
        if not p or isinstance(n, bool):
            raise OrdreInvalide("Ce drone n'est plus là.")
        if self.ordres["drones"] != "bord" and not p.drone().total["liaison"]:
            raise OrdreInvalide(f"{p.nom} pense seul : une fois dehors, il ne reçoit plus d'ordre.")
        if bool(oui) == (id(p) in self.lances):
            return
        (self.lances.add if oui else self.lances.discard)(id(p))
        self._noter(f"{p.nom} : son IA " + ("a l'ordre de dépasser sa limite." if oui else "reprend sa limite."))

    def _secouer_drones(self, g):
        """Une seconde de cette accélération. D'abord rien, puis des fissures, puis des pièces perdues."""
        self.g_drones = g
        for p in list(self.flotte):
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
        if _refuse(p) or not any(OBJETS[x["id"]].valeurs.get("poussee") for x in p.actives):
            self.flotte.remove(p)
            self._noter(f"{p.nom} : perdu.")
        elif mortes:
            self._noter(f"{p.nom} {comment} : {', '.join(OBJETS[x].nom.lower() for x in mortes)} hors service.")
        if mortes or p not in self.flotte:
            self._recompter()
        else:
            self._tenues[id(p)] = T.tenues(p)       # abîmée, une pièce tient moins bien
        if not self.flotte:
            self.ordres["drones"] = "bord"

    def _jouer_drones(self, o):
        if not self._construite:
            return super()._jouer_drones(o)
        for i, p in enumerate(list(self.flotte)):
            if o["drones"] not in ("bord", "attaque") and self._reussit(self.risque(o["drones"]) * 2, "drone", self.pas, i):
                self._frapper_drone(p, 700, self.pas, i)
        self.eclaire = o["drones"] == "eclairage" and self.drones > 0

    def _jouer_piratage(self, gain, variation):
        """Seul un drone qui obéit à une liaison peut changer de camp. Celui qui pense seul n'écoute personne, nous compris.
        L'intrus les prend un par un, le moins protégé d'abord."""
        lies = sorted((p for p in self.flotte if p.drone().total["liaison"]), key=lambda p: p.drone().total["protection"])[:1]
        if self._construite and not lies and self.ordres["piratage"] != "attaquer":
            variation = min(variation, -50)
        avant = self.drones
        if self._construite:
            self.drones = len(lies)
        super()._jouer_piratage(gain, variation)
        if self._construite and lies and not self.drones:
            self.flotte = [p for p in self.flotte if p not in lies]
        self.drones = len(self.flotte) if self._construite else self.drones
        if self._construite and self.drones != avant and self.flotte:
            self._recompter()

    def _cle_coup(self,p,j,f):
        return id(p),f.get("uid_arme",str(j)+":"+f["id"])

    def _drones_combattent(self):
        if not self._construite or not self.flotte or self.ordres["drones"] != "attaque" or self.piste_lui:
            return
        d = self.escadrille.distance(self.eux)
        dx, dy, vx, vy = self.escadrille.vers(self.eux)
        travers = abs(dx * vy - dy * vx) / (hypot(dx, dy) or 1)
        for i, p in enumerate(self.flotte):
            tete = pense(p)
            if self.coupee and not tete:        # noyau détruit : personne ne lui dit quoi faire, et lui non plus ne le sait pas
                continue
            for j, (f, cotes, missile) in enumerate(self._armes[i]):
                cle = self._cle_coup(p,j,f)
                if self._prets_drones.get(cle, 0) > self.t or f["munitions"] and self._coups.get(cle, 0) >= f["munitions"]:
                    continue
                if missile:
                    if d > f["portee"] / 2:
                        continue
                    self._lancer_du_drone(missile, p)
                elif f["famille"] not in A.TIRS or d > f["portee"]:
                    continue
                elif "avant" in cotes or len(cotes) > 2:       # le drone se tourne vers sa cible : une arme arrière ne la voit pas
                    chance = A.chance_toucher(f, d, travers, min(ECHELLE, self.acc_lui * 1e3 / 30 * ECHELLE)) * (ECHELLE if self.coupee else self.guidage) // ECHELLE * (100 if tete else 60) // 100
                    if self._reussit(chance, "drone tire", i, j, self.t):
                        self._coup_porte(self._coup_de_drone(f, d))
                self._coups[cle] = self._coups.get(cle, 0) + 1
                self._prets_drones[cle] = self.t + max(1, round(f["recharge"]))
        if d < ZONE and self.t % TIR_LUI == 0 and self.ennemi:
            p = self.flotte[self._de("vise", self.t) % len(self.flotte)]
            if self._reussit(max(80, 420 * self.f["rapprochee"] - p.drone().profil()["esquive"] // 3), "contre drone", self.t):
                self._frapper_drone(p, 500, "defense", self.t)

    def _coup_de_drone(self, f, d):
        from .espace import BLINDAGE, _effets
        return _effets(f["famille"], f["degats"], d / f["portee"], 0, ECHELLE - BLINDAGE[self.adversaire], DEGATS_DRONE)

    def _lancer_du_drone(self, missile, p):
        from .espace import Salve
        self._salves_drones = getattr(self, "_salves_drones", 0) + 1
        s = Salve(f"D{self._salves_drones}", "nous", self.escadrille, {missile: 1}, "croisiere", self.chances()["missile"], 1)
        self.salves.append(s)
        self._noter(f"{p.nom} tire : {MISSILES[missile]['nom']}.")

    def vue_drones(self):
        return [{"n": self._numeros[id(p)], **self._vue_effort(p), "nom": p.nom, "etat": etat(p), "armes": [f["nom"] for f, _ in p.armes()], "mortes": [OBJETS[x["id"]].nom for x in p.pieces if x["etat"] < 300]} for p in self.flotte]

    def _vue_effort(self, p):
        tenues, moteur = self._tenues[id(p)], p.drone().acceleration
        limite, piece = E.fragile(p, tenues)
        cede = E.menacees(tenues, moteur)
        return {"moteur": round(moteur, 1), "limite": round(limite, 1) if piece else None, "fragile": piece and OBJETS[piece].nom, "lance": id(p) in self.lances, "bride": moteur > limite, "pense": pense(p),
                "seul": not p.drone().total["liaison"], "cede": round(cede[0][1], 1) if cede else None, "effort": round(100 * min(1, max((x.get("effort", 0) for x in p.actives), default=0)))}


def pense(p):
    """Son noyau d'IA est-il encore entier ?"""
    return any(OBJETS[x["id"]].valeurs.get("ia") for x in p.actives)


def plan_largeur(p):
    return len(FORMES[p.chassis][0])

