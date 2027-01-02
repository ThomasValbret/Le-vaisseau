"""Le vaisseau comme grille de tuiles : pose, étanchéité, bilans, dégâts. Sans affichage.

Une case est (x, y) à l'étage 0 et (x, y, z) au-dessus. L'étage 0 est à la poupe. Voir docs/etages.md.
"""
from collections import Counter, deque
from copy import deepcopy
from math import sqrt

from objets import configurations as CF

from . import contenu as C
from . import identifiants as IDS
from . import pieces as PI

SEUIL_MARCHE = 300  # sous cet état, une tuile ne remplit plus son rôle
UA = 1.496e11
# Équipement -> (clé de module du prototype vaisseau/, nom du compartiment).
MODULES = {
    "reacteur": ("reacteur", "Machines"), "reacteur_fission": ("reacteur", "Machines"), "pilotage": ("passerelle", "Passerelle"), "transmissions": ("com", "Transmissions"),
    "medical": ("infirmerie", "Infirmerie"), "couchette": ("quartiers", "Quartiers"), "recycleur": ("vie", "Survie et soute"),
    "serre": ("vie", "Serre"), "soute": ("soute", "Soute"),
}
# Compartiments sans module du prototype : seul le nom compte.
AUTRES_NOMS = {"archive": "Archive", "dortoir": "Quartiers", "cabine": "Cabine", "chambre_commandant": "Chambre du commandant", "poste_tir": "Centre de tir", "magasin_munitions": "Munitions", "salle_repos": "Salle de repos", "vestiaire": "Vestiaire", "cuisine": "Cuisine", "sanitaires": "Sanitaires", "carre": "Carré", "alcove": "Alcôves", "reservoir": "Réservoirs", "reservoir_gaz": "Réservoirs", "reservoir_liquide": "Réservoirs", "soute_charges": "Charges", "reserve_eau": "Survie",
               "atelier": "Atelier", "bouclier": "Bouclier",
               "baie_intrusion": "Équipe rouge", "navette": "Navette", "hangar": "Hangar", "armurerie": "Armurerie"}
VOISINS = ((1, 0), (-1, 0), (0, 1), (0, -1))
COTE, HAUTEUR = 2, 2        # mètres : le côté d'une case, la hauteur d'un étage
COUCHE, TOUR = [-1, 0, 0], [0, 0, 1]  # axe de la poussée : vers la proue d'une coque couchée, ou vers le haut d'une tour
FACES = ("sol", "plafond", "nord", "est", "sud", "ouest")  # la paroi de la case où un équipement est fixé
HISTOIRE = ("blindage", "modifs")   # ce que garde l'exemplaire, en plus de son état : voir pieces.py
MONTEE = 4                  # ce que vaut un étage dans une distance, en cases


def etage(c):
    return c[2] if len(c) > 2 else 0


def case(x, y, z=0):
    return (x, y, z) if z else (x, y)


def decaler(c, dx, dy, dz=0):
    return case(c[0] + dx, c[1] + dy, etage(c) + dz)


def autour(c):
    """Les quatre cases du même étage."""
    return [decaler(c, dx, dy) for dx, dy in VOISINS]


def contact(c):
    """Les six cases qui touchent celle-ci, étages compris."""
    return [*autour(c), decaler(c, 0, 0, 1), decaler(c, 0, 0, -1)]


def ecart(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + MONTEE * abs(etage(a) - etage(b))


def reperes(c):
    """La même case dans une tuile ou un travail enregistrés : {"x", "y"}, et "z" au-dessus de l'étage 0."""
    return {"x": c[0], "y": c[1], **({"z": c[2]} if etage(c) else {})}


def de_tuile(t):
    return case(t["x"], t["y"], t.get("z", 0))


def dire(c):
    return ",".join(map(str, c))


def lire_case(k):
    """Une case venue d'ailleurs : deux ou trois entiers. Lève ValueError sinon."""
    if len(k) not in (2, 3):
        raise ValueError("deux ou trois nombres")
    return case(*map(int, k))


class Interdit(ValueError):
    """Action impossible ; rien n'a changé."""


def recette(type_, materiau):
    """Ce que coûte une tuile : tonnes de matériau et composants."""
    t = C.TUILES[type_]
    return round(t["volume"] * C.MATERIAUX[materiau]["densite"], 3), t["composants"]


class Vaisseau:
    def __init__(self, cases, largeur, hauteur):
        self.largeur, self.hauteur = largeur, hauteur
        self.amenagements = []  # salles et matériel de objets/, voir amenagement.py
        self.fiches_amenagements = {}  # une installation au plus par identifiant
        self.servent = ((), ())  # aménagements en marche au dernier calcul des effets
        self.cameras = None  # celles de cameras.py ; None tant que personne n'a regardé
        self.effets = {}  # {grandeur: %} des technologies installées, voir savoir.py
        self.retouchees = set()  # cases dont une pièce a une histoire, voir interventions.py
        self.procedes = {}  # {type de moteur: procédé monté}, voir procedes.py ; absent : celui d'origine
        self.versions = {}  # {type de pièce: {composant: choix}}, voir versions.py ; absent : la version la plus basse
        self.echeances_armes = {}  # tubes intégrés et batteries de cette coque
        self.ecran_leurres = None  # dernier largage agrégé, voir contre_mesures.py
        self.cases = cases  # {(x, y) ou (x, y, z): {"structure": tuile|None, "equipement": tuile|None}}
        self._societe_composants = None
        self.etages, self.axe = 1, list(COUCHE)  # étages permis, et sens de la poussée
        self.debattement = 1.0  # tuyères : 0 fixes, 1 comme sur leur fiche, 2 très orientables
        self.tambours = []  # [{"etages": [z, z], "axe", "rayon", "tours_minute", "g"}], voir pesanteur.py

    @classmethod
    def depart(cls):
        symboles = {t["symbole"]: k for k, t in C.TUILES.items()}
        cases, dehors = {}, set()
        for z, pont in enumerate(C.PLAN_DEPART):
            for y, ligne in enumerate(pont.splitlines()):
                for x, s in enumerate(ligne):
                    cases[case(x, y, z)] = symboles[s]
            # Le point désigne le vide hors de la coque et le pont dedans.
            file = deque([case(0, 0, z)])
            while file:
                c = file.popleft()
                if c in dehors or c not in cases or (cases[c] != "pont" and C.TUILES[cases[c]]["lieu"] != "exterieur"):
                    continue
                dehors.add(c)
                file.extend(autour(c))
        v = cls({}, *C.GRADES[0]["cale"])
        v.etages, v.axe = C.GRADES[0]["etages"], list(TOUR)
        v.versions = deepcopy(C.VERSIONS_DEPART)
        # Chaque tonne retarde l'arrivée : tout est en aluminium, sauf ce qui chauffe et ce qui pousse.
        materiau = lambda k: "acier" if "aluminium" not in C.TUILES[k]["materiaux"] or k in C.ACIER_DEPART else "aluminium"
        for c, type_ in cases.items():
            if c in dehors and type_ == "pont":
                continue
            t = C.TUILES[type_]
            if t["couche"] == "structure":
                v.placer(c, type_, materiau(type_))
            else:
                if t["lieu"] == "interieur":
                    v.placer(c, "pont", "aluminium")
                v.placer(c, type_, materiau(type_))
        from .procedes import appliquer  # il lit ce fichier
        v.effets = appliquer(v, {})  # ce que donnent les composants livrés, avant toute technologie
        return v

    def copie(self):
        v = Vaisseau({c: {k: deepcopy(t) if t and any(h in t for h in (*HISTOIRE, "echeances_armes")) else dict(t) if t else None for k, t in d.items()} for c, d in self.cases.items()},
                     self.largeur, self.hauteur)
        v.effets, v.amenagements = dict(self.effets), list(self.amenagements)
        v.fiches_amenagements = deepcopy(self.fiches_amenagements)
        v.debattement, v.procedes = self.debattement, dict(self.procedes)
        v.versions = {k: dict(x) for k, x in self.versions.items()}
        v.etages, v.axe, v.tambours = self.etages, list(self.axe), [dict(t) for t in self.tambours]
        v.cameras = None if self.cameras is None else [dict(k) for k in self.cameras]
        v.retouchees = set(self.retouchees)
        v.echeances_armes = dict(self.echeances_armes)
        v.ecran_leurres = deepcopy(self.ecran_leurres)
        return v

    def retoucher(self, c, modif):
        """Ajoute une ligne à l'histoire de la tuile visible de cette case."""
        self.dessus(c).setdefault("modifs", []).append(modif)
        self.retouchees.add(c)

    def _histoire(self, type_, champ):
        """Ce que l'histoire des tuiles de ce type change à cette capacité, en moyenne sur celles qui marchent."""
        plus = [PI.part(t, champ) - 1 for c in self.retouchees for t in self.cases.get(c, {}).values() if t and t["type"] == type_ and t["etat"] >= SEUIL_MARCHE and t.get("modifs")]
        return 1 + sum(plus) / self.nombre(type_) if any(plus) else 1.0

    def facteur(self, type_, champ):
        """Effet des technologies installées et de l'histoire des pièces sur une capacité d'un type de tuile."""
        return self.serie(type_, champ) * (self._histoire(type_, champ) if self.retouchees else 1)

    def consommation(self, type_):
        """« energie » seul parle de production ; « capteur.energie », de ce que la tuile consomme."""
        return (1 + self.effets.get(f"{type_}.energie", 0) / 100) * (self._histoire(type_, "energie") if self.retouchees else 1)

    def serie(self, type_, champ):
        """Effet des technologies installées seules : il vaut pour toutes les tuiles du type."""
        fiche = C.TUILES.get(type_) or {}
        bonus_reservoir = champ == "tonnes" and fiche.get("carburant") and "tonnes" in fiche
        cles = ("autonomie_ergols", "reservoir.poussee_jours" if bonus_reservoir else None, f"{type_}.tonnes") if champ == "tonnes" else (champ, f"{type_}.{champ}")
        return 1 + sum(self.effets.get(k, 0) for k in cles) / 100

    def carburants(self):
        """Tonnes de chaque carburant, les pleins faits."""
        r = {}
        for _, t in self.tuiles():
            k = C.TUILES[t["type"]].get("carburant")
            if k and "tonnes" in C.TUILES[t["type"]] and t["etat"] >= SEUIL_MARCHE:
                r[k] = r.get(k, 0) + C.TUILES[t["type"]]["tonnes"] * self.facteur(t["type"], "tonnes")
        return r

    def debit(self):
        """Tonnes de deutérium brûlées par jour quand les moteurs à fusion poussent à fond."""
        return sum(C.TUILES[t["type"]]["poussee"] * self.facteur(t["type"], "poussee") / C.TUILES[t["type"]]["ejection"] / self.facteur(t["type"], "ejection") * 86.4
                   for _, t in self.tuiles() if t["etat"] >= SEUIL_MARCHE and "poussee" in C.TUILES[t["type"]])

    def _matiere(self, materiau, champ):
        """Propriété d'un matériau, technologies comprises."""
        return C.MATERIAUX[materiau][champ] * (1 + self.effets.get(f"{materiau}.{champ}", 0) / 100)

    # --- Modifications ------------------------------------------------------
    def rattacher_composants(self, societe):
        """Les poses d'un bâtiment de carrière utilisent le compteur du monde."""
        self._societe_composants = societe
        for _, tuile in sorted(self.tuiles(), key=lambda element: (element[0], element[1]["type"])):
            IDS.assurer_composant(societe, tuile)

    def placer(self, c, type_, materiau, config="fixe", face="sol"):
        case = self.cases.setdefault(c, {"structure": None, "equipement": None})
        tuile = {"type": type_, "materiau": materiau, "etat": 1000,
                 **({"config": config} if config != "fixe" else {}), **({"face": face} if face != "sol" else {})}
        if self._societe_composants is not None:
            IDS.assurer_composant(self._societe_composants, tuile)
        case[C.TUILES[type_]["couche"]] = tuile

    def verifier_pose(self, c, type_, materiau):
        """Lève Interdit si la géométrie ou le matériau ne conviennent pas."""
        if type_ not in C.TUILES:
            raise Interdit(f"Tuile inconnue : {type_}.")
        t = C.TUILES[type_]
        if materiau not in t["materiaux"]:
            raise Interdit(f"{t['nom']} : matériaux possibles, {', '.join(t['materiaux'])}.")
        if not (0 <= c[0] < self.largeur and 0 <= c[1] < self.hauteur and 0 <= etage(c) < self.etages):
            raise Interdit("Hors de la cale du chantier.")
        case = self.cases.get(c, {"structure": None, "equipement": None})
        if t["couche"] == "structure":
            if case["structure"] and case["structure"]["type"] == type_ and case["structure"]["materiau"] == materiau:
                raise Interdit("Cette tuile est déjà en place.")
            if case["equipement"] and (type_ != "pont" or C.TUILES[case["equipement"]["type"]]["lieu"] == "exterieur"):
                raise Interdit("Un équipement occupe la case : retirez-le d'abord.")
            if not case["structure"] and not self._touche(c, lambda d: d["structure"]):
                raise Interdit("La tuile doit toucher le vaisseau.")
            return
        if case["equipement"]:
            raise Interdit("La case porte déjà un équipement.")
        if t["lieu"] == "interieur":
            sol = case["structure"] and case["structure"]["type"]
            if sol == "chassis" and not t.get("vide"):
                raise Interdit(f"{t['nom']} a besoin d'air : il faut un pont, pas un châssis.")
            if sol not in ("pont", "chassis"):
                raise Interdit(f"{t['nom']} se pose sur un pont.")
        elif case["structure"]:
            raise Interdit(f"{t['nom']} se pose dehors, contre la coque.")
        elif not self._touche(c, lambda d: d["structure"] and d["structure"]["type"] in ("coque", "sas", "chassis"), autour(c)) and not self._touche(c, lambda d: d["structure"], contact(c)[4:]):
            raise Interdit(f"{t['nom']} doit toucher la coque.")

    def _touche(self, c, test, ou=None):
        return any(test(self.cases[v]) for v in ou or contact(c) if v in self.cases)

    def monte(self, c):
        """Vrai si l'on passe de cette case à celle du dessus : une échelle, et de quoi poser le pied en haut."""
        s, haut = self.cases.get(c, {}).get("structure"), self.cases.get(decaler(c, 0, 0, 1), {}).get("structure")
        return bool(s and haut and C.TUILES[s["type"]].get("monte") and C.TUILES[haut["type"]].get("passage"))

    def voisines(self, c):
        """Les cases où l'on va d'un pas : quatre sur l'étage, et celles du dessus et du dessous par une échelle."""
        bas = decaler(c, 0, 0, -1)
        return [*autour(c), *([decaler(c, 0, 0, 1)] if self.monte(c) else ()), *([bas] if etage(c) and self.monte(bas) else ())]

    def niveaux(self):
        """Nombre d'étages occupés."""
        return 1 + max((etage(c) for c in self.cases), default=0)

    def dessus(self, c):
        """Tuile visible : l'équipement, sinon la structure."""
        case = self.cases.get(c)
        return case and (case["equipement"] or case["structure"])

    def retirer(self, c):
        tuile = self.dessus(c)
        if not tuile:
            raise Interdit("Il n'y a rien ici.")
        case = self.cases[c]
        case["equipement" if case["equipement"] else "structure"] = None
        if not case["structure"] and not case["equipement"]:
            del self.cases[c]
        return tuile

    def frapper(self, c, force):
        """Un choc : la tuile visible perd de l'état selon la résistance de son matériau."""
        tuile = self.dessus(c)
        if not tuile:
            return None
        # L'épaisseur compte, et les plaques s'ajoutent : voir pieces.py. Une coque sans plaque sert de référence.
        reste = PI.encaisser(force, tuile, self._solidite(tuile))
        perte = int(reste * (1 - min(95, C.TUILES[tuile["type"]].get("resistance", 0) * self.facteur(tuile["type"], "resistance")) / 100))
        tuile["etat"] = max(0, tuile["etat"] - perte)
        return tuile

    def _solidite(self, tuile):
        """resistance(matériau) pour cette tuile, technologies comprises."""
        return lambda m: self._matiere(m, "resistance") * self.facteur(tuile["type"], "resistance")

    def protection(self, c):
        """Part d'un coup, sur 1000, que la paroi de cette case épargne à ce qu'elle couvre : voir pieces.protection."""
        tuile = self.cases[c]["structure"]
        return PI.protection(tuile, self._solidite(tuile))

    def coques(self):
        return sorted(k for k, d in self.cases.items() if d["structure"] and d["structure"]["type"] == "coque")

    def entrees(self, c):
        """Les parois devant cette case : ses cases de coque les plus proches, étages compris."""
        return sorted(self.coques(), key=lambda k: (ecart(k, c), k))[:PI.ENTREES]

    def couvre(self, c):
        """Les machines vitales que cette case de coque protège."""
        return sorted({C.TUILES[t["type"]]["nom"] for k, t in self.tuiles() if t["type"] in PI.VITAUX and c in self.entrees(k)})

    # --- Lecture --------------------------------------------------------------
    def tuiles(self):
        for c, case in self.cases.items():
            for t in case.values():
                if t:
                    yield c, t

    def nombre(self, type_):
        return sum(t["type"] == type_ and t["etat"] >= SEUIL_MARCHE for _, t in self.tuiles())

    def somme(self, champ):
        """Total d'une capacité, sans les tuiles hors d'usage."""
        actifs = Counter(t["type"] for _, t in self.tuiles() if t["etat"] >= SEUIL_MARCHE)
        return round(sum(n * C.TUILES[k].get(champ, 0) * self.facteur(k, champ) for k, n in actifs.items()))

    def zones_automatisees(self):
        """Châssis sans air, groupés par contact : ni couloir, ni étanchéité, et l'on n'y entre qu'en scaphandre."""
        restants = {c for c, d in self.cases.items() if d["structure"] and d["structure"]["type"] == "chassis"}
        zones = []
        while restants:
            zone, file = set(), [min(restants)]
            while file:
                c = file.pop()
                if c in restants:
                    restants.remove(c)
                    zone.add(c)
                    file.extend(contact(c))
            zones.append(zone)
        return zones

    def dehors(self, c, t):
        """Vrai si l'on ne répare cette tuile en route qu'en sortant dans l'espace."""
        s = self.cases[c]["structure"]
        return t["type"] == "coque" or C.TUILES[t["type"]]["lieu"] == "exterieur" or bool(s and s["type"] == "chassis")

    def compartiments(self):
        """[(cases, étanche)] : volumes séparés par les parois, portes fermées."""
        def paroi(c):
            s = self.cases.get(c, {}).get("structure")
            return bool(s and C.TUILES[s["type"]].get("etanche") and s["etat"] >= SEUIL_MARCHE)

        vus, resultat = set(), []
        for depart in sorted(c for c, d in self.cases.items() if d["structure"] and d["structure"]["type"] == "pont"):
            if depart in vus:
                continue
            cases, etanche, file = set(), True, deque([depart])
            while file:
                c = file.popleft()
                if c in cases or paroi(c):
                    continue
                sol = self.cases.get(c, {}).get("structure")
                if not sol or sol["type"] == "chassis":
                    etanche = False  # on débouche sur le vide
                    continue
                cases.add(c)
                file.extend(autour(c))
            vus |= cases
            resultat.append((cases, etanche))
        return resultat

    def inaccessibles(self):
        """Ponts qu'on ne peut pas rejoindre à pied depuis un sas."""
        def passage(c):
            s = self.cases.get(c, {}).get("structure")
            return bool(s and C.TUILES[s["type"]].get("passage"))

        file = deque(c for c, d in self.cases.items() if d["structure"] and d["structure"]["type"] == "sas")
        vus = set()
        while file:
            c = file.popleft()
            if c in vus or not passage(c):
                continue
            vus.add(c)
            file.extend(self.voisines(c))
        return {c for c, d in self.cases.items() if d["structure"] and d["structure"]["type"] == "pont"} - vus

    def masse(self):
        return sum(self.masse_tuile(t) for _, t in self.tuiles()) * self.facteur(None, "masse")

    def masse_tuile(self, t):
        """Tonnes de cette tuile. Son histoire peut l'alléger ; le blindage pèse toujours son poids."""
        brute = CF.masse(recette(t["type"], t["materiau"])[0], t.get("config", "fixe")) * (1 + self.effets.get(f"{t['materiau']}.densite", 0) / 100) + C.TUILES[t["type"]]["composants"] * 0.5
        return brute * (1 + self.effets.get(f"{t['type']}.masse", 0) / 100) * PI.part(t, "masse") + PI.tonnes_blindage(t)   # « reacteur_fission.masse-12 » : une version allégée de cette pièce

    def bilan(self, charge=0.0, personnes=10):
        actifs = [t for _, t in self.tuiles() if t["etat"] >= SEUIL_MARCHE]
        produite = sum(C.TUILES[t["type"]].get("energie", 0) * self.facteur(t["type"], "energie") for t in actifs if C.TUILES[t["type"]].get("energie", 0) > 0)
        utilisee = -sum(C.TUILES[t["type"]].get("energie", 0) * self.consommation(t["type"]) for t in actifs if C.TUILES[t["type"]].get("energie", 0) < 0)
        carburants = self.carburants()
        masse, debit = self.masse() + charge + sum(carburants.values()), self.debit()
        poussee = self.somme("poussee")
        nourris = min(personnes, self.somme("nourrit"))
        rations = self.somme("rations")
        return {
            "masse": round(masse, 1), "poussee": poussee,
            "acceleration": poussee / masse if masse else 0,  # kN / t = m/s2
            "energie_produite": round(produite), "energie_utilisee": round(utilisee),
            "energie_reglable": round(-sum(C.TUILES[t["type"]]["energie"] * self.consommation(t["type"]) for t in actifs if C.TUILES[t["type"]].get("source") == "reseau" and C.TUILES[t["type"]].get("jet"))),  # les moteurs électriques se contentent de ce qui reste
            "chaleur": self.somme("chaleur"),
            "evacuation": round(sum(C.TUILES[t["type"]].get("evacue", 0) * self.facteur(t["type"], "evacue") * self._matiere(t["materiau"], "conduction") for t in actifs) * self.facteur(None, "conduction")),
            "air": self.somme("air"), "couchages": self.somme("couchages"), "passagers": self.somme("passagers"),
            "autonomie": rations // max(1, personnes - nourris) if personnes > nourris else 999,
            "carburants": {k: round(n, 1) for k, n in carburants.items()},
            "ergols": int(carburants.get("fusion", 0) / debit) if debit else 0,  # jours de poussée continue à la fusion
        }

    def duree_trajet(self, de, vers, charge=0.0, ua=None):
        """Jours de route : accélérer la moitié du trajet, freiner l'autre."""
        a = self.bilan(charge)["acceleration"]
        if a <= 0:
            return None
        ua = ua or C.DISTANCES.get((de, vers)) or C.DISTANCES[vers, de]
        return max(1, round(2 * sqrt(ua * UA / a) / 86400))

    def problemes(self, personnes=10, equipage=None):
        """Ce qui empêche de quitter le quai, en clair."""
        b, p = self.bilan(personnes=personnes), []
        fuites = sum(not etanche for _, etanche in self.compartiments())
        if fuites:
            p.append(f"{fuites} compartiment(s) ouvert(s) sur le vide.")
        if self.inaccessibles():
            p.append(f"{len(self.inaccessibles())} case(s) de pont sans accès depuis un sas.")
        if not any(C.TUILES[t["type"]].get("poussee") or C.TUILES[t["type"]].get("jet") for _, t in self.tuiles()):
            p.append("Il manque : moteur.")
        for type_ in ("pilotage", "sas", "reacteur", "archive", "transmissions", "cuisine"):
            if not self.nombre(type_) and not (type_ == "reacteur" and self.nombre("reacteur_fission")):
                p.append(f"Il manque : {C.TUILES[type_]['nom'].lower()}.")
        if b["energie_utilisee"] - b["energie_reglable"] > b["energie_produite"]:
            p.append(f"Énergie insuffisante : {b['energie_utilisee'] - b['energie_reglable']} demandés, {b['energie_produite']} produits.")
        if b["chaleur"] > b["evacuation"]:
            p.append(f"Surchauffe : {b['chaleur']} à évacuer, {b['evacuation']} possibles.")
        if b["air"] < personnes:
            p.append(f"Air pour {b['air']} personnes, il en faut {personnes}.")
        seules = sum(bool(self.cases[c]["equipement"]) and self.cases[c]["equipement"]["type"] != "automate" for z in self.zones_automatisees() for c in z)
        if seules > self.somme("pilote"):
            p.append(f"Zone automatisée : {seules} machines sans équipage, les automates en pilotent {self.somme('pilote')}.")
        equipage = equipage or personnes
        if b["couchages"] < equipage:
            p.append(f"{b['couchages']} couchages pour {equipage} membres d'équipage.")
        return p

    def exporter(self, *, avec_echeances=False):
        """Format destiné à l'affichage (dates privées sur demande). x vers la droite, y vers le bas.

        Une case sans rien n'apparaît pas : c'est l'espace. Un équipement extérieur
        a un compartiment nul.
        """
        compartiments, numero = [], {}
        zones = [(z, False, True) for z in self.zones_automatisees()]
        for i, (cases, etanche, automatise) in enumerate([(*k, False) for k in self.compartiments()] + zones):
            numero.update(dict.fromkeys(cases, i))
            types = {t["type"] for c in cases for t in self.cases[c].values() if t}
            modules = [m for type_, (m, _) in MODULES.items() if type_ in types]
            noms = [n for type_, (_, n) in MODULES.items() if type_ in types] + [n for type_, n in AUTRES_NOMS.items() if type_ in types]
            if "Mess" not in noms and {"cuisine", "carre"} <= types and not modules:
                noms = ["Mess"]
            elif "recycleur" in types and "soute" not in types and noms[0] == "Survie et soute":
                noms = ["Survie"]
            vide = "Coursive" if types <= {"pont", "archive", "alcove"} and types & {"pont"} and self.niveaux() > 1 else "Local vide"
            compartiments.append({"cle": i, "nom": "Zone automatisée" if automatise else noms[0] if noms else vide,
                                  "modules": modules, "etanche": etanche, "automatise": automatise})
        tuiles = []
        for c, t in sorted(self.tuiles(), key=lambda p: (etage(p[0]), p[0][1], p[0][0], C.TUILES[p[1]["type"]]["couche"] == "equipement")):
            f = C.TUILES[t["type"]]
            tuiles.append({**reperes(c), "couche": f["couche"], "type": t["type"], "nom": f["nom"],
                           "symbole": f["symbole"], "materiau": t["materiau"], "etat": t["etat"], **{k: t[k] for k in ("config", "face", *HISTOIRE) if k in t},
                           **({"echeances_armes": dict(t["echeances_armes"])} if avec_echeances and t.get("echeances_armes") else {}),
                           **({"composant_id": t["composant_id"]} if avec_echeances and "composant_id" in t else {}),
                           **({"trappe": True} if f["couche"] == "structure" and etage(c) and self.monte(decaler(c, 0, 0, -1)) else {}),  # l'échelle du dessous débouche ici
                           "compartiment": numero.get(c),
                           "franchissable": bool(f.get("passage") or (f["couche"] == "equipement" and f["lieu"] == "interieur" and self.cases[c]["structure"]["type"] == "pont"))})
        from . import machines as MA  # il a besoin de ce fichier
        return {**MA.orientation(self), "version": 1, "largeur": self.largeur, "hauteur": self.hauteur, "etages": self.etages, "axe": list(self.axe), "tambours": [dict(t) for t in self.tambours], "debattement": self.debattement, "effets": dict(self.effets), "procedes": dict(self.procedes), "versions": {k: dict(x) for k, x in self.versions.items()}, "amenagements": list(self.amenagements), "cameras": None if self.cameras is None else [dict(k) for k in self.cameras],
                "tuiles": tuiles, "compartiments": compartiments,
                **({"fiches_amenagements": deepcopy(self.fiches_amenagements)} if self.fiches_amenagements else {}),
                **({"echeances_armes": dict(self.echeances_armes)} if avec_echeances and self.echeances_armes else {}),
                **({"ecran_leurres": deepcopy(self.ecran_leurres)} if avec_echeances and self.ecran_leurres else {})}

    @classmethod
    def importer(cls, d):
        v = cls({}, d["largeur"], d["hauteur"])
        v.effets, v.amenagements = dict(d.get("effets", {})), list(d.get("amenagements", ()))
        v.fiches_amenagements = deepcopy(d.get("fiches_amenagements", {}))
        v.echeances_armes = dict(d.get("echeances_armes", {}))
        v.ecran_leurres = deepcopy(d.get("ecran_leurres"))
        v.debattement, v.procedes = d.get("debattement", 1.0), dict(d.get("procedes", {}))
        v.versions = {k: dict(x) for k, x in d.get("versions", {}).items()}
        v.etages, v.axe, v.tambours = d.get("etages", 1), list(d.get("axe", COUCHE)), [dict(t) for t in d.get("tambours", ())]
        v.cameras = None if d.get("cameras") is None else [dict(k) for k in d["cameras"]]
        for t in d["tuiles"]:
            c = de_tuile(t)
            v.placer(c, t["type"], t["materiau"], t.get("config", "fixe"), t.get("face", "sol"))
            v.cases[c][t["couche"]]["etat"] = t["etat"]
            v.cases[c][t["couche"]].update({k: t[k] for k in HISTOIRE if k in t})
            if t.get("echeances_armes"):
                v.cases[c][t["couche"]]["echeances_armes"] = dict(t["echeances_armes"])
            if "composant_id" in t:
                v.cases[c][t["couche"]]["composant_id"] = t["composant_id"]
            if t.get("modifs"):
                v.retouchees.add(c)
        return v
