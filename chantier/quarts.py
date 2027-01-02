"""Le temps du bord, minute par minute : chacun marche, travaille, mange et dort dans le vaisseau en tuiles.

Le capitaine décide de tout ce qui n'est pas courant : qui s'occupe de quoi, dans quel ordre, et qui
fait autre chose sur-le-champ. Manger, dormir et tenir ce qui a été confié se font seuls. Rien ici
n'affiche ni ne lit d'horloge : avancer() joue des minutes, et s'arrête quand il faut décider.

En voyage, on avance par pas de plusieurs minutes : chacun fait en un pas ce que ce temps permet, sans que
l'on suive chacun de ses gestes. Un feu ou un blessé que l'on porte ramène à la minute.

Tout tient dans c.vie["quarts"]. Sans cette clé, la carrière se joue par jours entiers, comme avant.
"""

from heapq import heappop, heappush
from math import ceil
from copy import copy, deepcopy

from . import acceleration as AC
from . import organisation as ORG
from . import communications as CO
from . import detours as DT
from . import eau as EAU
from . import besoins as B
from . import branle_bas as BR
from . import climat as CLI
from . import interventions as IV
from . import identifiants as IDS
from . import commandement as COM
from . import infirmerie as INF
from . import presence as PC
from . import sante as SA
from . import aptitudes as AP
from . import physiologie as PH
from . import pesanteur as PS
from . import sommeil as SOM
from . import hygiene as HY
from . import medecine_bord as MB
from . import service as SE
from . import equite as EQ
from . import intendance as INT
from . import objets_bord as OB
from . import personnel as P
from . import personnes as PE
from . import repas as RP
from . import vie as V
from . import vivres as VI
from .contenu import POSTES, TUILES
from .spatial3d import G, norme
from . import propulsions as PR
from .histoire import tirage
from .vaisseau import MONTEE, Interdit, autour, contact, ecart, etage, lire_case

HEURE, JOUR = 60, 1440
PAS = 25                 # cases parcourues en une minute
PAS_MAX = 30             # minutes d'un seul coup, au plus
PAS_GESTES = 10          # au-delà de ce pas, on ne suit plus les gestes de chacun : besoins.py compte les journées
CHARGE = 10              # et en portant quelqu'un
MARCHE = 300             # état sous lequel une tuile ne sert plus
FORTUNE = 600            # une réparation de route ne remet pas à neuf
FORTUNE_AIR = 850        # le recycleur a ses filtres de rechange : de quoi faire respirer dix personnes, au prix de pièces
REPARER = 90             # état rendu par heure de travail, pour quelqu'un de pratique moyenne
REPAS = 30
SOMMEIL = 8 * HEURE
QUARTS = {"matin": 6 * HEURE, "soir": 14 * HEURE, "nuit": 22 * HEURE, "midi": 12 * HEURE, "veille": 18 * HEURE}   # heure du lever ; les deux dernières servent aux équipes de 6 et de 12 heures
ORDRES = ("aller", "tache", "reparer", "soigner", "etudier", "repos", "parler", "porter", "ranger", "eteindre", "bidouiller", "inspecter", "poste", "porte", "colmater", "purger", "navigation", "equipement")
OUTILS = {"reparer": "outils", "bidouiller": "outils", "soigner": "medicaments", "eteindre": "extincteur", "colmater": "composants"}   # ce que l'on va prendre avant de commencer
DUREES = {"aller": 30, "soigner": 60, "etudier": 120, "repos": SOMMEIL, "parler": 15, "bidouiller": 180, "inspecter": 120, "porte": 1, "colmater": HEURE, "purger": 1, "navigation": 1, "equipement": 1}
# Où se fait ce qui n'est attaché à aucune tuile.
LIEUX = {
    "eau": ("recycleur_eau", "recycleur"), "pilotage": ("pilotage",), "trajectoire": ("pilotage",), "radio": ("transmissions",), "visites": ("medical",),
    "exercice": ("soute", "couchette"), "cuisine": ("cuisine", "soute"), "menage": ("couchette", "dortoir", "cuisine"), "inventaire": ("soute",),
    "veillee": ("cuisine", "couchette", "dortoir"), "semences": ("serre",), "ecole": ("couchette",), "rondes": ("porte", "sas"), "alertes": ("vestiaire", "sas"),
    "abordage": ("sas",), "tir": ("poste_tir", "pilotage"), "mesures": ("pilotage",), "reseaux": ("transmissions",), "formation": ("atelier", "pilotage"),
}
MANGER, DORMIR = ("carre", "cuisine", "soute", "couchette"), ("couchette", "dortoir", "chambre_commandant", "cabine")
# Où l'on va quand on a fini, et ce qu'on y fait : (tuiles, mots). Rien de tout cela n'est un ordre.
LOISIRS = ((("salle_repos",), "joue aux cartes"), (("carre", "cuisine", "soute"), "traîne avec les autres"), (("serre", "cuisine"), "regarde pousser les plantes"), (("sas", "pilotage"), "regarde dehors"), (("atelier", "soute"), "bricole"), (("soute", "couchette"), "fait de l'exercice"))


def cout_case(vaisseau, case):
    """Ce que coûte un pas sur cette case. Le seul endroit à changer quand la pesanteur s'en mêle."""
    return 1


def actif(c):
    return "quarts" in c.vie


def activer(c):
    """Passe la carrière au temps continu. Sans effet si c'est déjà fait."""
    if not actif(c):
        c.vie["quarts"] = {"minute": QUARTS["matin"], "gens": {}, "faits": {}, "voyage": None, "reunion": 0}
    plan = Plan(c)
    if "objets" not in c.vie["quarts"]:
        OB.ravitailler(c, plan, payer=False)
    _accorder(c, plan)
    minute = INT.minute(c)
    presents = {c.capitaine["nom"], *c.equipage}
    for nom, corps in ((c.vie.get("sante") or {}).get("gens") or {}).items():
        from . import familles as FAM
        corps["hors_bord"] = nom not in presents and nom not in FAM.presents(c)
    for nom in sorted(presents):
        corps = SA.initialiser(c, nom, minute)
        if not corps.get("decede"):
            corps["hors_bord"] = False
            PH.initialiser(corps, c.age(_fiche(c, nom)) if "naissance" in _fiche(c, nom) else 30,graine=c.graine,nom=nom)
            corps.setdefault("minute_arrivee", corps["minute"])
            if "genome" not in corps and "naissance" in _fiche(c,nom):
                from . import familles as FAM
                FAM.hormones(c,nom,FAM.profil(c,nom))
    # La reprise explicite consomme les intentions historiques une seule fois.
    # Retirer la liste avant les appels réentrants de horaire/activer ; les
    # messages ordinaires portent ensuite leur propre réception différée.
    for consigne in c.vie.pop("consignes_quart", []):
        if consigne.get("auteur") == c.capitaine["nom"]:
            for texte in V.appliquer_quarts(c, {"quarts_bord": consigne}):
                c.noter(texte)
        else:
            c.vie.setdefault("consignes_quart_archivees", []).append(consigne)
    return c.vie["quarts"]

# Un besoin pressant, dit simplement. Au travail ou au lit, on ne se lève que pour les premiers ; le reste attend d'être libre.
GESTES = {"boire": "boit", "toilettes": "aux toilettes", "jeter": "jette ses déchets", "manger": "grignote", "se laver": "se lave", "dormir": "somnole", "se retrouver": "passe un moment avec les autres", "s'isoler": "a fermé sa porte"}
BREFS, SEUL = ("boire", "toilettes", "jeter"), ("toilettes", "se laver", "s'isoler")   # SEUL : une personne, ou un couple, par tuile
SIESTE = 30


class Plan:
    """Le vaisseau tel qu'on y marche. À refaire quand il change."""

    def __init__(self, c):
        self.dt = 1              # minutes que dure le pas en cours
        self.trajets_visite = set()
        self.g = 0.0             # pesanteur due à la poussée pendant ce pas
        self.besoins = None      # ce que le bord demande de travail pendant ce pas
        self.c = c
        self.vaisseau, cases = c.vaisseau, c.vaisseau.cases
        self.sol = {k for k, d in cases.items() if d["structure"] and TUILES[d["structure"]["type"]].get("passage")}
        self.tuiles = {}
        for k, t in c.vaisseau.tuiles():
            self.tuiles.setdefault(t["type"], []).append((k, t))
        volumes = c.vaisseau.compartiments()
        self.piece = {k: i for i, (cs, _) in enumerate(volumes) for k in cs}
        self.air = {k for cs, etanche in volumes if etanche for k in cs}
        self.libres = sorted(k for k in self.sol if not cases[k]["equipement"] and cases[k]["structure"]["type"] == "pont")
        self._pres, self._ilot = {}, {}
        self.portes = None       # celles du volume 3D quand on a compté les îlots

    def tuiles_electriques(self):
        return [(k, t) for type_, l in sorted(self.tuiles.items()) if TUILES[type_].get("energie") for k, t in l]

    def pres(self, case):
        """Les cases où se tenir pour toucher cette tuile."""
        if case not in self._pres:
            r = [case] if case in self.sol else [k for k in contact(case) if k in self.sol]
            # Une tuile extérieure se règle depuis l'endroit du bord le plus proche.
            self._pres[case] = r or sorted(self.sol, key=lambda k: (ecart(k, case), k))[:1]
        return self._pres[case]

    def voisines(self, case):
        """Les cases d'un pas. Quand le volume 3D est ouvert, ce sont ses ouvertures qui décident."""
        if getattr(self.c, "bord3d", None) is not None:
            # Import tardif : bord3d lit les quarts.
            from . import bord3d as B3
            pas = B3.pas_volume(self.c, case, getattr(self, "marcheur", None))
            return pas if pas is not None else []
        return self.vaisseau.voisines(case)

    def ilot(self, case):
        """Toutes les cases que l'on peut rejoindre à pied depuis celle-ci."""
        if case not in self._ilot:
            vues, file = {case}, [case]
            while file:
                for b in self.voisines(file.pop()):
                    if b in self.sol and b not in vues:
                        vues.add(b)
                        file.append(b)
            self._ilot.update(dict.fromkeys(vues, vues))
        return self._ilot[case]

    def postes(self, types):
        """Cases de travail du premier type de tuile présent à bord."""
        for t in types:
            if t in self.tuiles:
                return [k for case, _ in self.tuiles[t] for k in self.pres(case)]
        return sorted(self.sol)[:1]

    def chemin(self, de, vers, nom=None):
        """Cases à parcourir jusqu'à la plus proche de vers, sans le départ ; None si l'on ne peut pas."""
        vers = {*vers}
        if de in vers:
            return []
        if getattr(self.c, "bord3d", None) is not None:
            return self._chemin_volume(de, vers, nom)
        avant, prix, file = {de: None}, {de: 0}, [(0, de)]
        while file:
            p, a = heappop(file)
            if a in vers:
                r = []
                while a != de:
                    r.append(a)
                    a = avant[a]
                return r[::-1]
            if p > prix[a]:
                continue
            for b in self.voisines(a):
                if b in self.sol and (q := p + cout_case(self.vaisseau, b) * (MONTEE if etage(a) != etage(b) else 1)) < prix.get(b, float("inf")):
                    avant[b], prix[b] = a, q
                    heappush(file, (q, b))
        return None

    def _chemin_volume(self, de, vers, nom=None):
        """Le trajet du moteur 3D, ramené aux cases du chantier. Sans chemin 3D, on ne passe pas."""
        from . import bord3d as B3
        sim = self.c.bord3d
        depart = B3.case_volume(self.c, de)
        if depart is None or depart not in sim.gaz:
            return None
        urgence = not sim.respirable(depart) or nom in sim.en_tenue
        meilleur = None
        inverse = getattr(self.c, "cases_chantier", {})
        from . import pesanteur as PS
        bottes = PS.bottes_de(self.c, nom) if nom else PS.bottes(self.c)
        prehension = 1000
        if nom and nom in ((self.c.vie.get("sante") or {}).get("gens") or {}):
            cap = SA.capacites(self.c, nom)
            prehension = min(cap["prehension_gauche"], cap["prehension_droite"], cap["manipulation"])
        for but in vers:
            arrivee = B3.case_volume(self.c, but)
            if arrivee is None:
                continue
            brut = sim.chemin(depart, arrivee, urgence, bottes, prehension)
            if not brut:
                continue
            route = []
            ok = True
            cout = 0.0
            precedent = brut[0]
            for p in brut[1:]:
                k = inverse.get(tuple(p))
                if k is None or k not in self.sol:
                    ok = False
                    break
                cout += 2 + (0 if sim.respirable(p) else 12) + (2 if p in sim.portes and not sim.portes[p] else 0) + sim._cout_prise(p, bottes, prehension)
                precedent = p
                if not route or route[-1] != k:
                    route.append(k)
            if ok and (meilleur is None or cout < meilleur[0]):
                meilleur = (cout, route)
        return None if meilleur is None else meilleur[1]


def _nouveau(case):
    return {"case": list(case), "chemin": [], "trace": [], "ordre": None, "file": [], "taches": [], "quart": "matin", "fait": "libre", "messages": []}


def _accorder(c, plan):
    """Les arrivées, les départs, et ceux que des travaux ont laissés dans un mur."""
    q = c.vie["quarts"]
    morts = {n for n, p in ((c.vie.get("sante") or {}).get("gens") or {}).items() if p.get("decede")}
    noms = [n for n in (c.capitaine["nom"], *c.equipage) if n not in morts]
    q["gens"] = {n: q["gens"][n] for n in noms if n in q["gens"]}
    lits = plan.postes(DORMIR)
    for i, n in enumerate(noms):
        if n not in q["gens"]:
            q["gens"][n] = _nouveau(lits[i % len(lits)] if lits else (0, 0))
        g = q["gens"][n]
        if tuple(g["case"]) not in plan.sol and plan.sol:
            g.update(case=list(min(plan.sol, key=lambda k: (ecart(k, g["case"]), k))), chemin=[])



def accorder_effectif(c):
    """Synchronise le rôle physique après une mort, une succession ou un départ,
    y compris entre deux minutes civiles. Ne fait pas avancer le temps.
    """
    morts = {n for n, p in ((c.vie.get("sante") or {}).get("gens") or {}).items() if p.get("decede")}
    attendus = {c.capitaine["nom"], *c.equipage} - morts
    if attendus != set(c.vie["quarts"]["gens"]):
        _accorder(c, Plan(c))
        return True
    return False


# --- Ce que chacun doit faire ------------------------------------------------------------------
def _personne(c, nom):
    if nom.lower() in ("moi", "capitaine", c.capitaine["nom"].lower()):
        return c.capitaine["nom"]
    return c._personne(nom)


def _fiche(c, nom):
    return c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]


def allure(c, nom, tache):
    """Heures utiles par heure passée à cette tâche."""
    if nom == c.capitaine["nom"]:
        return AP.facteur(c, nom, tache)
    p, fatigue = c.equipage[nom], c.vie["fatigue"]
    base = V.facteur_fatigue(c) * c.encadrement()[2]
    r = base * (0.5 + p["competence"] / 2000) * (0.6 + 0.8 * p["confiance"] / 1000) * P.rendement(p) * PE.ardeur(p) * COM.efficacite(c, p["specialite"])
    if INT.actif(c):
        r *= RP.rendement(c, nom)
    if VI.surveillant(c) == nom:
        r *= 0.3                    # les écrans prennent sa journée
    corps = ((c.vie.get("sante") or {}).get("gens") or {}).get(nom)
    if corps:
        if corps.get("decede"):
            return 0.0
        r *= AP.facteur(c, nom, tache)
    return r if p["specialite"] == V.TACHES[tache]["service"] else r * 0.6


def moment(c, nom, minute=None):
    """Ce que l'horaire prévoit : « manger », « travailler », « libre » ou « dormir »."""
    q = c.vie["quarts"]
    g = q["gens"][nom]
    t = q["minute"] if minute is None else minute
    if any(ORG.actif(x, (c.jour - 1) * JOUR + t) for x in g.get("planning", ())):
        return "travailler"
    t = (t - QUARTS[g["quart"]]) % JOUR
    h = SE.heures(c, nom)
    fin = 2 * REPAS + int(h * HEURE)
    sommeil = SOM.duree_planifiee(SA.corps(c, nom) or {}, SE.sommeil(h), libre=DT.port_amarrage(c) is not None)
    if t >= JOUR - ceil(sommeil * HEURE - 1e-9):
        return "dormir"
    if t < REPAS or (fin - REPAS) // 2 <= t - REPAS // 2 < (fin - REPAS) // 2 + REPAS or fin + HEURE <= t < fin + HEURE + REPAS:
        return "manger"
    return "travailler" if t < fin else "libre"


def restant(c, tache, besoins=None):
    """Heures encore demandées aujourd'hui."""
    return max(0.0, (V.besoins(c) if besoins is None else besoins).get(tache, 0) - c.vie["quarts"]["faits"].get(tache, 0))


def tableau(c):
    """« qui » indique les affectations reçues et « fait » le travail effectué.

    Une variation d'aptitude privée ne réécrit pas les consignes du capitaine.
    """
    q = c.vie["quarts"]
    return [{"tache": k, "nom": V.TACHES[k]["nom"], "service": V.TACHES[k]["service"], "besoin": round(b, 1), "fait": round(min(b, q["faits"].get(k, 0)), 1),
             "retard": round(c.vie["retards"].get(k, 0)), "qui": [n for n, g in q["gens"].items() if k in g["taches"]]} for k, b in V.besoins(c).items()]


# --- Décisions du capitaine -----------------------------------------------------------------------
def _signature_ordres(g):
    # La durée restante n'identifie pas un ordre ; sa cible et son geste oui.
    def cle(o):
        return {k: deepcopy(v) for k, v in (o or {}).items() if k in
                ("quoi", "case", "case3d", "cible", "tache", "pile", "ouvrir", "face", "poste")}
    return [cle(g.get("ordre")), *[cle(o) for o in g["file"]]]


def _transmettre_consigne(c, nom, action, donnees):
    q = activer(c)
    nom = _personne(c, nom)
    moyen, delai = verifier_canal(c, nom)
    from . import operateurs as OP
    if OP.capacite(c, nom) <= 0:
        raise Interdit("Cette personne n'est pas en état de recevoir la consigne.")
    o = {"quoi": "consigne", "action": action, **deepcopy(donnees)}
    if action in ("annuler", "deplacer"):
        o["attendu"] = _signature_ordres(q["gens"][nom])
    if delai:
        _differer_consigne(c, nom, o, moyen, delai)
    else:
        _appliquer_consigne(c, nom, o)
    return nom


def _differer_consigne(c, nom, o, moyen, delai):
    c.vie["quarts"]["gens"][nom]["messages"].append({"dans": delai, "ordre": o,
        "ensuite": False, "moyen": moyen, "emetteur": c.capitaine["nom"]})


def _appliquer_consigne(c, nom, o):
    from . import operateurs as OP
    if OP.capacite(c, nom) <= 0:
        raise Interdit("Cette personne n'est plus en état de recevoir la consigne.")
    g = c.vie["quarts"]["gens"][nom]
    if "attendu" in o and o["attendu"] != _signature_ordres(g):
        raise Interdit("La file a changé depuis l'envoi : cette consigne périmée n'est pas appliquée.")
    if o["action"] == "affecter":
        _verifier_taches(o["taches"], V.besoins(c))
    elif o["action"] == "horaire":
        _verifier_quart(o["quart"])
    moyen, delai = canal(c, nom)
    _inscrire_consigne(c, nom, o, moyen if delai == 0 else None)


def _inscrire_consigne(c, nom, o, accuse):
    g = c.vie["quarts"]["gens"][nom]
    a = o["action"]
    if a in ("planifier", "deprogrammer"):
        ORG.recevoir(c, nom, o, accuse)
        return
    if a == "affecter": g["taches"] = list(dict.fromkeys(o["taches"]))
    elif a == "horaire": g.update(quart=o["quart"], fixe=True)
    elif a == "annuler": _annuler_recu(c, nom, o.get("i"))
    elif a == "deplacer": _deplacer_recu(c, nom, o["i"], o["j"])
    elif a == "service": c.vie.setdefault("delegations_services", {})[o["service"]] = o["mode"]
    else: raise Interdit("Consigne inconnue.")
    if accuse is not None:
        from . import cameras as CAM
        CAM.recevoir_notice(c, f"{nom} accuse réception de la consigne : {a}.", nom, accuse, "ordre")


def _verifier_taches(taches, connues):
    if any(t not in connues for t in taches):
        raise Interdit("Travail inconnu à bord.")


def _verifier_quart(quart):
    if quart not in QUARTS:
        raise Interdit("Quart inconnu.")


def affecter(c, nom, taches):
    taches = list(dict.fromkeys(taches))
    _verifier_taches(taches, V.besoins(c))
    return _transmettre_consigne(c, nom, "affecter", {"taches": taches})


def horaire(c, nom, quart):
    _verifier_quart(quart)
    return _transmettre_consigne(c, nom, "horaire", {"quart": quart})


def annuler(c, nom, i=None):
    nom = _personne(c, nom)
    g = activer(c)["gens"][nom]
    if i is not None and (isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(g["file"])):
        raise Interdit("Cet ordre n'existe pas.")
    if BR.protege(c, nom) and (i is None or g["file"][i]["quoi"] == "poste"):
        raise Interdit("Seule une relève ou une dispense libère un poste de combat.")
    return _transmettre_consigne(c, nom, "annuler", {"i": i})


def deplacer(c, nom, i, j):
    nom = _personne(c, nom)
    file = activer(c)["gens"][nom]["file"]
    if any(isinstance(k, bool) or not isinstance(k, int) or not 0 <= k < len(file) for k in (i, j)):
        raise Interdit("Cet ordre n'existe pas.")
    if BR.protege(c, nom) and any(file[k]["quoi"] == "poste" for k in (i, j)):
        raise Interdit("Le retour au poste ne se déplace pas dans la file ordinaire.")
    return _transmettre_consigne(c, nom, "deplacer", {"i": i, "j": j})


def _lecture_repartition(c):
    """Isoler les champs que la lecture des aptitudes complète sur les anciens fichiers."""
    vue = copy(c)
    vue.capitaine = c.capitaine.copy()
    vue.equipage = {n: p.copy() for n, p in c.equipage.items()}
    vue.vie = c.vie.copy()
    if "sante" in c.vie:
        sante = c.vie["sante"]
        gens = {n: deepcopy(p) for n, p in sante.get("gens", {}).items()
                if n in c.equipage or n == c.capitaine["nom"]}
        vue.vie["sante"] = dict(sante, gens=gens)
    return vue


def proposer(c):
    """Ce que le second suggère : {nom: [tâches]}. Ne change rien : au capitaine d'accepter."""
    c = _lecture_repartition(c)
    b = V.besoins(c)
    libre = {n: float(SE.heures(c, n)) for n, p in c.equipage.items() if not INF.malade(c, n)}
    r = {n: [] for n in c.equipage}
    ordre = sorted(b, key=lambda k: (-V.priorite(c, k), -c.vie["retards"].get(k, 0), -b[k]))
    for metier in (True, False):  # les gens du métier d'abord, puis qui a du temps
        for k in ordre:
            if not V.priorite(c, k) or b[k] <= 0.05:
                continue
            candidats = (n for n, h in libre.items() if h > 0.1 and k not in r[n]
                          and (not metier or SE.service_de(c, n) == V.TACHES[k]["service"]))
            for n in sorted(candidats, key=lambda n: (libre[n], c.equipage[n]["competence"]), reverse=True):
                if b[k] <= 0.05:
                    break
                a = allure(c, n, k)
                if a <= 0:
                    continue  # garder les heures pour un autre geste, et le besoin pour un autre titulaire
                h = min(libre[n], b[k] / a)
                libre[n] -= h
                b[k] -= h * a
                r[n].append(k)
    return r


def accepter(c):
    """Valider les deux consignes de chacun avant la première émission."""
    from . import operateurs as OP
    proposition = proposer(c)
    vue = _lecture_repartition(c)
    plan = Plan(vue)
    # Même placement qu'à la prise de service, sans activer les quarts, ravitailler
    # le bord ni consommer les intentions d'une ancienne sauvegarde.
    q = c.vie.get("quarts", {})
    vue.vie["quarts"] = dict(q, gens={n: g.copy() for n, g in q.get("gens", {}).items()})
    _accorder(vue, plan)
    gens = vue.vie["quarts"]["gens"]
    if c.capitaine["nom"] not in gens or proposition.keys() != c.equipage.keys():
        raise Interdit("La répartition ne correspond plus au rôle du bord.")
    connues = V.besoins(vue)
    rangs, canaux, horaires = {}, {}, {}
    for nom, p in c.equipage.items():
        if nom not in gens or _personne(vue, nom) != nom or OP.capacite(vue, nom) <= 0:
            raise Interdit("Une personne n'est pas en état de recevoir la répartition. Aucun ordre n'est envoyé.")
        canaux[nom] = verifier_canal(vue, nom, plan, lecture=True)
        _verifier_taches(proposition[nom], connues)
        i = rangs[p["specialite"]] = rangs.get(p["specialite"], -1) + 1
        horaires[nom] = list(QUARTS)[i % 3]
        _verifier_quart(horaires[nom])

    # Aucun contrôle susceptible de refuser après la première émission.
    # La réception différée reste soumise à l'état réel à l'arrivée.
    activer(c)
    for action, cle, donnees in (("affecter", "taches", proposition), ("horaire", "quart", horaires)):
        for nom, valeur in donnees.items():
            ordre = {"quoi": "consigne", "action": action, cle: valeur}
            moyen, delai = canaux[nom]
            if delai:
                _differer_consigne(c, nom, ordre, moyen, delai)
            else:
                _inscrire_consigne(c, nom, ordre, moyen)


def canal(c, nom, plan=None, *, emetteur=None, lecture=False):
    """Canal de l'émetteur réel (capitaine par défaut), et délai en minutes."""
    plan = plan or Plan(c)
    gens = (c.vie["quarts"] if lecture else activer(c))["gens"]
    nom, chef = _personne(c, nom), _personne(c, emetteur) if emetteur is not None else c.capitaine["nom"]
    if nom == chef:
        return "lui-même", 0
    a, b = (tuple(gens[n]["case"]) for n in (chef, nom))
    if a == b or plan.piece.get(a) is not None and plan.piece.get(a) == plan.piece.get(b):
        return "de vive voix", 0
    if c.vaisseau.nombre("transmissions"):
        return "intercom", 0
    route = plan.chemin(a, [b])
    if route is None:
        return "injoignable", None
    return "messager", 5 + len(route) // PAS


def verifier_canal(c, nom, plan=None, *, lecture=False):
    """Un refus de transmission précède toute modification de l'ordre."""
    moyen, delai = canal(c, nom, plan, lecture=lecture)
    if delai is None:
        raise Interdit("Aucun moyen de transmettre cet ordre : ni liaison ni passage.")
    return moyen, delai


def _verifier(c, nom, ordre, plan):
    quoi = ordre.get("quoi")
    if quoi not in ORDRES:
        raise Interdit("Ordres : " + ", ".join(ORDRES) + ".")
    o = {"quoi": quoi, "reste": DUREES.get(quoi)}
    if quoi in ("aller", "reparer", "bidouiller", "inspecter"):
        try:
            case = lire_case(ordre["case"])
        except (KeyError, TypeError, ValueError):
            raise Interdit("Il faut une case.") from None
        o["case"] = list(case)
        if quoi == "aller":
            if case not in plan.sol:
                raise Interdit("On ne peut pas se tenir là.")
        elif quoi != "reparer":
            if raison := IV.refus(c, nom, quoi, case):
                raise Interdit(raison)
            o["composant_id"] = IDS.assurer_composant(c.societe, c.vaisseau.cases[case]["equipement"])
        else:
            t = c.vaisseau.dessus(case)
            if not t:
                raise Interdit("Il n'y a rien à réparer ici.")
            if t["etat"] >= remise(t["type"]):
                raise Interdit(f"{TUILES[t['type']]['nom']} : {t['etat'] // 10} %. En route, on ne fait pas mieux que {remise(t['type']) // 10} %.")
        if plan.chemin(tuple(c.vie["quarts"]["gens"][nom]["case"]), plan.pres(case), nom) is None:
            raise Interdit("Aucun passage n'y mène.")
    elif quoi == "equipement":
        action = ordre.get("action")
        if getattr(c, "bord3d", None) is None or action not in ("bottes", "attacher", "orienter"):
            raise Interdit("Geste d'équipement inconnu.")
        o["action"] = action
        if action == "bottes":
            if not isinstance(ordre.get("porter"), bool):
                raise Interdit("Précisez mettre ou retirer les bottes.")
            o["porter"] = ordre["porter"]
        elif action == "attacher":
            if ordre.get("protection") not in ("", "fauteuil", "caisson"):
                raise Interdit("Protection inconnue.")
            o["protection"] = ordre["protection"]
        else:
            from .spatial3d import AXES
            try: face = tuple(ordre["face"])
            except (KeyError, TypeError): raise Interdit("Indiquez une face.") from None
            if face not in AXES: raise Interdit("Indiquez une face.")
            o["face"] = list(face)
    elif quoi == "purger":
        try: case = lire_case(ordre["case"])
        except (KeyError, TypeError, ValueError): raise Interdit("Indiquez le compartiment.") from None
        if case not in plan.piece:
            raise Interdit("Ce compartiment n'est pas sur le plan.")
        o["case"] = list(case)
        o["poste_purge"] = list(_poste_purge(c, plan, nom, case))
    elif quoi == "navigation":
        if ordre.get("mode") not in (None, "prudent", "rapide", "economique"):
            raise Interdit("Consigne de navigation inconnue.")
        o["mode"] = ordre.get("mode")
        postes = [p for k,t in plan.tuiles.get("pilotage", ()) if t["etat"] >= MARCHE for p in plan.pres(k)]
        chemin = plan.chemin(tuple(c.vie["quarts"]["gens"][nom]["case"]), postes, nom)
        if chemin is None or not postes:
            raise Interdit("Aucun poste de navigation accessible.")
        o["case"] = list(chemin[-1] if chemin else c.vie["quarts"]["gens"][nom]["case"])
    elif quoi in ("porte", "colmater"):
        sim = getattr(c, "bord3d", None)
        try:
            case3d = tuple(ordre["case3d"])
            if len(case3d) != 3 or any(isinstance(x, bool) or not isinstance(x, int) for x in case3d):
                raise ValueError()
            case = getattr(c, "cases_chantier", {}).get(case3d)
            if sim is None or case is None:
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise Interdit("Cet emplacement n'appartient pas au volume du bord.") from None
        o.update(case=list(case), case3d=list(case3d))
        if quoi == "porte":
            if case3d not in sim.portes or not isinstance(ordre.get("ouvrir"), bool):
                raise Interdit("Indiquez une porte et l'état demandé, ouvrir ou fermer.")
            o["ouvrir"] = ordre["ouvrir"]
        else:
            from .spatial3d import AXES
            try:
                face = tuple(ordre["face"])
            except (KeyError, TypeError):
                raise Interdit("Indiquez une face de paroi.") from None
            if face not in AXES:
                raise Interdit("Indiquez une face de paroi.")
            o["face"] = list(face)
        # La géométrie est connue du plan ; l'avarie n'est vérifiée que sur place.
        if plan.chemin(tuple(c.vie["quarts"]["gens"][nom]["case"]), plan.pres(case), nom) is None:
            raise Interdit("Aucun passage n'y mène.")
    elif quoi in ("soigner", "parler", "porter"):
        cible = o["cible"] = _personne(c, str(ordre.get("cible", "")))
        if cible == nom:
            raise Interdit("Il faut quelqu'un d'autre.")
        if (quoi == "porter" and not INF.malade(c, cible)) or (quoi == "soigner" and not INF.besoin_soin(c, cible)) :
            raise Interdit(f"{cible} n'a pas besoin de soins.")
    elif quoi == "ranger":
        pile = OB.trouver(c, ordre.get("pile"))
        o["pile"] = pile["id"]
        if ordre.get("case") is not None:
            try:
                o["case"] = list(lire_case(ordre["case"]))
            except (TypeError, ValueError):
                raise Interdit("Il faut une case.") from None
            if tuple(o["case"]) not in plan.sol:
                raise Interdit("On ne peut rien poser là.")
            if o["case"] == pile["case"]:
                raise Interdit("C'est déjà là.")
            if raison := OB.refus(c, pile["objet"], o["case"]):
                raise Interdit(raison)
        elif OB.range_(c, pile):
            raise Interdit("C'est déjà à sa place.")
        elif not OB.places(c, plan, pile["objet"]):
            raise Interdit("Il n'y a plus de place pour ranger ça.")
    elif quoi == "eteindre":
        if not OB.etat(c)["feux"]:
            raise Interdit("Il n'y a pas de feu.")
    elif quoi == "poste":
        o = BR.ordre(c, plan, nom)
    elif quoi == "tache":
        if ordre.get("tache") not in V.besoins(c):
            raise Interdit("Aucun travail de ce nom à bord.")
        o["tache"] = ordre["tache"]
    if "rapport" in ordre:
        if quoi != "parler" or o.get("cible") != c.capitaine["nom"] or ordre["rapport"] not in ("machines", "securite", "navigation", "intendance"):
            raise Interdit("Un compte rendu se remet au capitaine lors d'un entretien.")
        o["rapport"] = ordre["rapport"]
        o["destinataire_id"] = IDS.personne(c)
    return o


def remise(type_):
    """L'état que l'on peut rendre à une machine en route."""
    return FORTUNE_AIR if TUILES[type_].get("air") else FORTUNE


def ordonner(c, nom, ordre, ensuite=False):
    """Un ordre immédiat, ou à la suite de la file. Renvoie (nom, moyen, minutes avant qu'il arrive)."""
    q, plan = activer(c), Plan(c)
    nom = _personne(c, nom)
    if INF.malade(c, nom):
        raise Interdit(f"{nom} est blessé·e ou malade, et ne peut pas se lever.")
    moyen, delai = verifier_canal(c, nom, plan)
    o = _verifier(c, nom, ordre, plan)
    if AP.facteur(c, nom, o.get("tache", o["quoi"])) <= 0:
        raise Interdit(f"{nom} ne peut pas accomplir cette activité dans son état.")
    if BR.protege(c, nom) and o["quoi"] != "poste":
        if not BR.intervention(c, nom, o):
            raise Interdit("Cette personne tient un poste de combat. Ordonnez sa relève ou dispensez-la explicitement.")
        o["intervention"] = True  # instruction compatible, donnée pendant l'alerte
    if delai:
        q["gens"][nom]["messages"].append({"dans": delai, "ordre": o, "ensuite": bool(ensuite),
                                         "moyen": moyen, "emetteur": c.capitaine["nom"]})
    else:
        _recevoir(c, nom, o, ensuite)
    return nom, moyen, delai


ENVOYES = 2              # ceux qu'un officier envoie réparer : le reste du service garde son travail
COMMUNS = ("aller", "tache", "reparer", "repos", "eteindre", "poste")


def service(c, poste):
    """Ceux que commande cet officier, lui compris, les plus capables d'abord."""
    metier, chef = POSTES[poste]["specialite"], c.postes.get(poste)
    gens = [n for n, p in c.equipage.items() if n == chef or metier is None or p["specialite"] == metier]
    return sorted(gens, key=lambda n: (-c.equipage[n]["competence"], n))


def ordonner_a_tous(c, ordre, poste=None, ensuite=False):
    """Un ordre à tout le bord, ou par l'officier qui tient ce poste. Renvoie [noms de ceux qui l'ont reçu].

    À la voix du capitaine, tout le monde y va, même ceux qui dorment. Un officier choisit : il laisse dormir
    ceux qui ne sont pas de quart, sauf au feu, et n'envoie réparer que ses meilleurs.
    """
    if not isinstance(ordre, dict) or ordre.get("quoi") not in COMMUNS:
        raise Interdit("Cet ordre se donne à une seule personne.")
    if poste is not None and not c.postes.get(poste):
        raise Interdit("Personne ne tient ce poste.")
    activer(c)
    if ordre["quoi"] == "poste" and not poste:         # la voix du commandant, sur tout le bord : voir branle_bas.py
        BR.sonner(c)
        return BR.attendus(c)
    noms = service(c, poste) if poste else list(c.equipage)
    if poste and ordre["quoi"] not in ("eteindre", "repos"):
        noms = [n for n in noms if moment(c, n) != "dormir"]
    if poste and ordre["quoi"] == "reparer":
        noms = noms[:ENVOYES]
    recus, raison = [], "Personne n'est en état d'obéir."
    for n in noms:
        try:
            ordonner(c, n, ordre, ensuite)
            recus.append(n)
        except Interdit as e:
            raison = str(e)
    if not recus:
        raise Interdit(raison)
    return recus


def _recevoir(c, nom, o, ensuite):
    if o["quoi"] == "consigne":
        _appliquer_consigne(c, nom, o)
        return
    g = c.vie["quarts"]["gens"][nom]
    if o["quoi"] != "poste" and BR.protege(c, nom):
        if o.get("intervention") and BR.partir_en_intervention(c, Plan(c), nom, o):
            return
        # Un ordre parti avant l'alerte peut arriver après elle. Il attend la
        # permission de quitter le poste ; un message différé ne la vaut pas.
        g.setdefault("avant", []).append(o)
        return
    if o["quoi"] == "poste":                           # ce que l'on faisait attendra la fin de l'alerte
        if (alerte := BR.etat(c)) is not None and "recus" in alerte and nom not in alerte["recus"]:
            alerte["recus"].append(nom)
        if (g["ordre"] or {}).get("quoi") != "poste":
            g["avant"] = [x for x in (g["ordre"], *g["file"]) if x and x["quoi"] != "poste" and not x.get("intervention")] + g.get("avant", [])
        g.update(ordre=o, file=[], chemin=[])
        return
    if ensuite and g["ordre"]:
        g["file"].append(o)
        return
    if nom in c.equipage and moment(c, nom) == "dormir" and o["quoi"] != "repos" and not g["ordre"]:
        V._confiance(c, [nom], -3)  # on ne réveille pas les gens pour rien
    if not ensuite:
        g["file"] = []
    g.update(ordre=o, chemin=[])
    if o["quoi"] == "aller":
        from . import horloge
        if seconde := horloge.seconde(c):
            g["marche_deja"] = seconde
            g["reste_marche"] = 0.0


def _annuler_recu(c, nom, i=None):
    """Retire un ordre de la file, ou tout : la personne reprend son horaire."""
    q = activer(c)
    nom = _personne(c, nom)
    g = q["gens"][nom]
    if BR.protege(c, nom) and (i is None or 0 <= i < len(g["file"]) and g["file"][i]["quoi"] == "poste"):
        raise Interdit("Seul un ordre explicite de relève ou de dispense libère un poste de combat.")
    if i is None:
        g.update(ordre=None, file=[], chemin=[])
    elif 0 <= i < len(g["file"]):
        del g["file"][i]
    else:
        raise Interdit("Cet ordre n'existe pas.")
    return nom


def _deplacer_recu(c, nom, i, j):
    nom = _personne(c, nom)
    f = activer(c)["gens"][nom]["file"]
    if not (0 <= i < len(f) and 0 <= j < len(f)):
        raise Interdit("Cet ordre n'existe pas.")
    if BR.protege(c, nom) and (f[i]["quoi"] == "poste" or f[j]["quoi"] == "poste"):
        raise Interdit("La relève et le retour au poste ne se déplacent pas dans la file ordinaire.")
    f.insert(j, f.pop(i))


def appeler(c, nom):
    """Le capitaine fait venir quelqu'un. Renvoie ce qu'il entend."""
    q = activer(c)
    nom = _personne(c, nom)
    if nom == c.capitaine["nom"]:
        raise Interdit("Vous êtes déjà là.")
    occupe = decrire(c, nom)
    _, moyen, delai = ordonner(c, nom, {"quoi": "parler", "cible": c.capitaine["nom"]})
    if moyen == "de vive voix":
        return f"{nom} lève la tête et vous écoute."
    if moyen == "intercom":
        return f"À l'intercom, {nom} répond : « {occupe}. J'arrive. »"
    return f"L'intercom est muet. Quelqu'un part chercher {nom} : {delai} minutes."


def reunir(c):
    """Tout le monde auprès du capitaine, une demi-heure. Une fois par jour au plus."""
    q, chef = activer(c), c.capitaine["nom"]
    if BR.etat(c):
        raise Interdit("Le bord est aux postes de combat ; donnez d’abord la permission de rompre.")
    if q["reunion"] == c.jour:
        raise Interdit("Vous avez déjà réuni l'équipage aujourd'hui.")
    q["reunion"] = c.jour
    n = 0
    for nom, p in c.equipage.items():
        if not INF.malade(c, nom):
            ordonner(c, nom, {"quoi": "aller", "case": q["gens"][chef]["case"]})
            n += 1
    if c.jour - q.get("derniere", -9) >= 5:  # trop de réunions lassent
        V._confiance(c, c.equipage, 4)
    else:
        V._confiance(c, c.equipage, -2)
    q["derniere"] = c.jour
    return n


def decrire(c, nom):
    """Ce que la personne est en train de faire, tel qu'on peut le voir."""
    g = c.vie["quarts"]["gens"][nom]
    return g["fait"][0].upper() + g["fait"][1:]


# --- Le temps ------------------------------------------------------------------------------------------
def _nom_du_pas(plan, g):
    for nom, autre in plan.c.vie["quarts"]["gens"].items():
        if autre is g:
            return nom
    return getattr(plan, "marcheur", None)


def _cout_pas(plan, case):
    """Coût d'une case. Sans volume, une case vaut deux, comme le pas nominal."""
    sim = getattr(plan.c, "bord3d", None)
    if sim is None:
        return 2.0
    from . import bord3d as B3
    from . import pesanteur as PS
    p = B3.case_volume(plan.c, case)
    if p is None or p not in sim.gaz:
        return 8.0
    nom = getattr(plan, "marcheur", None)
    bottes = PS.bottes_de(plan.c, nom) if nom else False
    prehension = 1000
    if nom and nom in ((plan.c.vie.get("sante") or {}).get("gens") or {}):
        cap = SA.capacites(plan.c, nom)
        prehension = min(cap["prehension_gauche"], cap["prehension_droite"], cap["manipulation"])
    return 2 + (0 if sim.respirable(p) else 12) + (2 if p in sim.portes and not sim.portes[p] else 0) + sim._cout_prise(p, bottes, prehension)


def _trajet_calme(plan, g, cases):
    """Une avance agrégée ne saute un danger encore présent sur le trajet."""
    if OB.etat(plan.c)["feux"]:
        return False
    ici = tuple(g["case"])
    sim = getattr(plan.c, "bord3d", None)
    if sim is None:
        return True
    from . import bord3d as B3
    # Garder le trajet détaillé en présence de portes intérieures fermées.
    # Le sas extérieur habituellement clos ne ralentit pas les trajets internes.
    if any(not ouverte and sim.plan.cases[p].type == "porte" for p, ouverte in sim.portes.items()):
        return False
    if all(map(sim.respirable, sim.gaz)):
        portes = tuple(sim.portes.items())
        if portes != plan.portes:
            plan.portes, plan._ilot = portes, {}
        p = B3.case_volume(plan.c, ici)
        return p in sim.gaz and sim.portes.get(p, True)
    route = [tuple(k) for k in g.get("chemin") or ()] or list(plan.chemin(ici, cases, getattr(plan, "marcheur", None)) or ())
    for case in [ici, *route]:
        p = B3.case_volume(plan.c, case)
        if p is None or p not in sim.gaz or not sim.respirable(p):
            return False
        if p in sim.portes and not sim.portes[p]:
            return False
    return True


def _pas_encore_possible(plan, depuis, vers):
    if vers not in plan.sol:
        return False
    if vers == depuis:
        return True
    sim = getattr(plan.c, "bord3d", None)
    if sim is None:
        return vers in plan.voisines(depuis)
    # Les voisins ouverts servent aussi à la propagation du feu. Seul un
    # marcheur peut envisager de manœuvrer une porte encore fermée.
    from . import bord3d as B3
    a, b = B3.case_volume(plan.c, depuis), B3.case_volume(plan.c, vers)
    if a not in sim.gaz or b not in sim.gaz:
        return False
    urgence = not sim.respirable(a) or getattr(plan, "marcheur", None) in sim.en_tenue
    return sim._pas_possible(a, b, urgence)


def pesee(c):
    """g que la poussée fait sentir à bord en ce moment."""
    sim = getattr(c, "bord3d", None)
    if sim is not None:
        return norme(sim.vol.acceleration) / G
    if not c.mission or not c.mission.get("plan"):
        return 0.0
    return PR.situer(c.mission["plan"], PR.instant(c))["acceleration"] / G


def _corps(c, nom):
    return AC.constitution(c, nom, _fiche(c, nom))


def _palier(c, g):
    """Dit une fois que la poussée gêne ou cloue l'équipage, et une fois qu'elle retombe."""
    q, n = c.vie["quarts"], AC.palier(g)
    avant, q["palier_g"] = q.get("palier_g", 0), n
    capitaine = c.capitaine["nom"]
    if n == avant or SA.capacites(c, capitaine)["conscience"] <= 0:
        return []
    dit = f"{g:.1f}".replace(".", ",") + " g"
    return [_evenement("pesanteur", f"{dit} : {AC.PALIERS[n - 1][1]}." if n else "La poussée retombe : on se déplace normalement.", capitaine, q["gens"].get(capitaine))]


def _allure_marche(plan, allure):
    """Pas disponibles. Une blessure, la fatigue ou une charge ralentissent, sans annuler la marche."""
    nom = getattr(plan, "marcheur", None)
    facteur = 1.0
    c = getattr(plan, "c", None)
    if nom and c is not None:
        corps = ((c.vie.get("sante") or {}).get("gens") or {}).get(nom)
        if corps:
            if corps.get("decede"):
                return 0.0
            cap = SA.capacites(c, nom)
            facteur *= max(0.05, min(cap["mobilite"], 1000) / 1000)
        fatigue = float(c.vie.get("fatigue") or 0)
        if fatigue > 30:
            facteur *= max(0.2, 1 - (fatigue - 30) / 200)
    g = getattr(plan, "g", 0.0)
    if g > 1 and nom and c is not None:
        facteur *= AC.marche(g, _corps(c, nom))
    return max(0.05, float(allure) * facteur) if facteur else 0.0


def _aller(plan, g, cases, allure=PAS, *, secondes=None):
    """Avance vers la plus proche de ces cases. Le coût physique règle la distance. Vrai une fois sur place.

    Le budget non employé reste pour le pas suivant. Un franchissement plus cher
    qu'une minute n'immobilise donc pas.
    """
    duree = (plan.dt - g.pop("marche_deja", 0) / HEURE) if secondes is None else secondes / HEURE
    ici = tuple(g["case"])
    if ici in cases:
        g["chemin"] = []
        g["reste_marche"] = 0.0
        return True
    vitesse = _allure_marche(plan, allure)
    if duree * vitesse >= 200 and _trajet_calme(plan, g, cases):
        la = [k for k in cases if k in plan.ilot(ici)]
        if la:
            g["chemin"] = []
            g["reste_marche"] = 0.0
            g["case"] = list(min(la, key=lambda k: (ecart(k, ici), k)))
            return True
        # Hors de l'îlot ouvert, le trajet détaillé peut passer par un sas sûr.
    # Seul le prochain franchissement peut être partiellement payé.
    # Une ancienne sauvegarde peut contenir un reliquat sans chemin.
    entame = tuple(g["chemin"][0]) if g["chemin"] else None
    if entame is not None and not _pas_encore_possible(plan, ici, entame):
        g["chemin"] = []
    if not g["chemin"] or tuple(g["chemin"][-1]) not in cases or tuple(g["chemin"][0]) not in plan.sol:
        g["chemin"] = [list(k) for k in plan.chemin(ici, cases, getattr(plan, "marcheur", None)) or ()]
    if not g["chemin"]:
        g["reste_marche"] = 0.0
        return False
    budget = vitesse * duree * 2
    if entame == tuple(g["chemin"][0]):
        budget += float(g.get("reste_marche") or 0.0)
    pas = []
    while g["chemin"]:
        suivant = tuple(g["chemin"][0])
        depuis = tuple(pas[-1] if pas else g["case"])
        if not _pas_encore_possible(plan, depuis, suivant):
            g["chemin"] = []
            break
        cout = _cout_pas(plan, suivant)
        if cout > budget + 1e-10:
            break
        sim = getattr(plan.c, "bord3d", None)
        if sim is not None and depuis != suivant:
            from . import bord3d as B3
            a, b = B3.case_volume(plan.c, depuis), B3.case_volume(plan.c, suivant)
            if not (sim.portes.get(a, True) and sim.portes.get(b, True)):
                sim.ouvrir_au_passage(a, b)
                plan._ilot.clear()
        budget -= cout
        pas.append(g["chemin"].pop(0))
        if budget <= 0:
            break
    g["reste_marche"] = max(0.0, budget) if g["chemin"] else 0.0
    if pas:
        g["trace"] += pas
        g["case"] = pas[-1]
    if tuple(g["case"]) in cases:
        g["reste_marche"] = 0.0
        return True
    return False


def _place(c, plan, nom, types, cle=""):
    """Une case de travail, toujours la même pour cette personne aujourd'hui."""
    cases = plan.postes(types)
    return {cases[tirage(c.graine, "place", nom, cle, c.jour) % len(cases)]} if cases else set()


def _destination_travail(c, plan, nom, k, seance):
    t = V.TACHES[k]
    # Les tournées ordinaires ne changent pas toutes de local à la même seconde.
    phase = tirage(c.graine, "tournee", nom, k) % 45
    poste = f"{k}{(c.vie['quarts']['minute'] + phase) // 45}"
    types = t["quand"][0] or LIEUX.get(k, ("pilotage",))
    if seance:
        # Même point de rencontre pour un groupe. Plan.postes a sinon un
        # repli historique sur une case de sol, impropre pour valider un local.
        places = [p for type_ in types for tuile, objet in plan.tuiles.get(type_, ())
                  if objet["etat"] >= MARCHE for p in plan.pres(tuile)]
        if not places:
            return set()
        indice = tirage(c.graine, "seance", seance)
        if k == "rondes":
            indice += (INT.minute(c) + phase) // 45
        return {places[indice % len(places)]}
    return _place(c, plan, nom, types, poste)


def _travailler(c, plan, nom, g, k, minutes=None, *, seance=None):
    t = V.TACHES[k]
    g["activite_sanitaire"] = None
    dest = _destination_travail(c, plan, nom, k, seance)
    if not dest:
        g["fait"] = "attend un local disponible"
        return
    trajet = seance and (tuple(g["case"]) not in dest or g.get("marche_deja"))
    if not _aller(plan, g, dest):
        g["fait"] = "va travailler : " + t["nom"].lower()
        return
    if trajet:
        # Un créneau est traité à la minute. Ne pas compter deux fois
        # celle de l'arrivée, y compris si la marche a été découpée.
        g["fait"] = "arrive sur place"
        return
    g["fait"] = t["nom"].lower()
    if k == "menage":
        g["activite_sanitaire"] = "nettoyage"
    faits = c.vie["quarts"]["faits"]
    if nom != c.capitaine["nom"]:
        EQ.compter_travail(c, nom, (minutes or plan.dt) / HEURE)
    tient = AC.travail(plan.g, k, _corps(c, nom)) if plan.g > 1 else 1.0
    faits[k] = faits.get(k, 0) + allure(c, nom, k) * tient * (minutes or plan.dt) / HEURE
    if k == "exercice" and SA.corps(c, nom):
        corps = SA.corps(c, nom)
        PH.rehabiliter(corps, "musculaire", minutes or plan.dt, 500)
        if MB.disponible(c, "reeducation_medicale", nom):
            MB.seance_personnalisee(c,nom,minutes or plan.dt,600)
    if nom == c.capitaine["nom"]:
        PC.noter(c, k, (minutes or plan.dt) / HEURE)


def cases_contact(c, case):
    """Cases du chantier permettant de toucher une personne à cet instant.

    La commande d'une porte reste possible depuis l'intérieur. Le geste
    sur une personne exige une face ouverte, ou la même cellule du volume.
    La présence et les aptitudes relèvent de l'appelant.
    """
    from . import bord3d as B3
    from .spatial3d import AXES, add

    case = tuple(case)
    sim = getattr(c, "bord3d", None)
    if sim is None:
        return {case, *c.vaisseau.voisines(case)}
    p = B3.case_volume(c, case)
    if p not in sim.plan.cases or not sim.plan.cases[p].accessible:
        return set()
    places = {case}
    if sim.portes.get(p, True):
        for direction in AXES:
            q = add(p, direction)
            autre = c.cases_chantier.get(q)
            if (autre is not None and B3.case_volume(c, autre) == q
                    and sim.portes.get(q, True) and sim.plan.libre(p, q)):
                places.add(autre)
    return places


def _executer(c, plan, nom, g, evenements):
    """Une minute d'un ordre du capitaine. Vrai quand il est rempli."""
    o, quoi = g["ordre"], g["ordre"]["quoi"]
    if quoi=="soigner" and o.get("procedure"):
        if MB.en_cours(c,nom,o["cible"]):
            g["fait"]="intervient auprès de "+o["cible"]
            return False
        if o.get("issue_procedure") in ("terminee", "connecte"):
            evenements.append(_evenement("fait", f"{nom} a terminé son intervention auprès de {o['cible']}.", nom, g))
        else:
            evenements.append(_evenement("bloque", f"L'intervention de {nom} auprès de {o['cible']} s'est interrompue.", nom, g))
        return True
    if AP.facteur(c, nom, o.get("tache", quoi)) <= 0:
        evenements.append(_evenement("bloque", f"{nom} ne peut plus exécuter cet ordre.", nom, g))
        return True
    if quoi == "equipement":
        o["reste"] -= plan.dt
        if o["reste"] > 0:
            return False
        from . import bord3d as B3, pesanteur as PS
        sim = getattr(c, "bord3d", None)
        try:
            if sim is None: raise Interdit("Le volume du bord est indisponible.")
            B3._replacer_gens(c)
            if o["action"] == "bottes":
                PS.porter_bottes(c, nom, o["porter"])
                B3._replacer_gens(c)
            elif o["action"] == "attacher":
                sim.plan.attacher(nom, o["protection"])
            else:
                sim.plan.orienter(nom, o["face"], sim.vol)
        except (Interdit, ValueError, KeyError) as erreur:
            evenements.append(_evenement("bloque", f"{nom} : geste d'équipement impossible ({erreur}).", nom, g))
            return True
        evenements.append(_evenement("fait", f"{nom} a exécuté le geste d'équipement demandé.", nom, g))
        return True
    if quoi in ("purger", "navigation"):
        lieu = tuple(o["poste_purge"] if quoi == "purger" else o["case"])
        if not _aller(plan, g, {lieu}):
            g["fait"] = "rejoint le poste de commande"
            if not g["chemin"]:
                evenements.append(_evenement("bloque", f"{nom} ne peut plus atteindre le poste.", nom, g))
                return True
            return False
        o["reste"] -= plan.dt
        if o["reste"] > 0: return False
        try:
            if quoi == "purger":
                _poste_purge(c, plan, nom, tuple(o["case"]))
                OB.purger(c, plan, tuple(o["case"]))
                sim = getattr(c, "bord3d", None)
                if sim is not None:
                    from . import bord3d as B3
                    piece = plan.piece[tuple(o["case"])]
                    for k,n in plan.piece.items():
                        p = B3.case_volume(c, k)
                        if n == piece and p in sim.gaz:
                            sim.gaz[p] = (0., 0., 0.)
            else:
                _navigation_recue(c, o["mode"])
        except (Interdit, ValueError) as erreur:
            evenements.append(_evenement("bloque", f"{nom} : {erreur}", nom, g))
            return True
        evenements.append(_evenement("fait", f"{nom} a exécuté : {quoi}.", nom, g))
        return True
    if quoi in ("porte", "colmater"):
        return _intervenir_volume(c, plan, nom, g, evenements)
    if quoi == "poste":
        if o.get("pupitre"):
            possibles = BR.cases_pupitre(plan, o["pupitre"])
            if not possibles:
                o["arrive"], g["fait"] = False, "pupitre indisponible : " + o["poste"]
                return False
            if tuple(o["case"]) not in possibles:
                o["case"] = list(min(possibles, key=lambda p: (ecart(p, g["case"]), p)))
                o["arrive"], g["chemin"] = False, []
        if _aller(plan, g, {tuple(o["case"])}, PAS * BR.allure(c)):
            if not o.get("arrive"):
                c.noter(f"{nom} est à son pupitre : {o['poste']}.")
            o["arrive"], g["fait"] = True, "à son poste de combat : " + o["poste"]
            if o["poste"] == "infirmerie" and BR.protege(c, nom):
                # Une veille médicale est une affectation ; le médecin agit avec
                # les mêmes ordres de soins, trajet, matériel et durée que d'habitude.
                for patient in INF.a_soigner(c, nom):
                    soin = {"quoi": "soigner", "cible": patient, "reste": DUREES["soigner"],
                            "premiers_secours": AP.urgent(c, patient)}
                    if BR.partir_en_intervention(c, plan, nom, soin):
                        break
        elif g["chemin"]:
            o["arrive"], g["fait"] = False, "court à son poste : " + o["poste"]
        else:
            evenements.append(_evenement("bloque", f"{nom} ne peut pas rejoindre son poste : {o['poste']}.", nom, g))
            return False  # poste inaccessible : ne pas le déclarer rempli
        return False
    if quoi == "tache":
        if restant(c, o["tache"]) <= 0:
            return True
        _travailler(c, plan, nom, g, o["tache"])
        return False
    if quoi == "aller":
        if not _aller(plan, g, {tuple(o["case"])}):
            g["fait"] = "en chemin"
            if not g["chemin"]:
                evenements.append(_evenement("bloque", f"{nom} ne trouve pas de passage.", nom, g))
                return True
            return False
        g["fait"] = "attend vos ordres" if nom != c.capitaine["nom"] else "sur place"
    elif quoi == "reparer":
        case = tuple(o["case"])
        t = c.vaisseau.dessus(case)
        limite = remise(t["type"]) if t else 0
        if not t or t["etat"] >= limite:
            return True
        if not _prendre(c, plan, g, o):
            return False
        if not _aller(plan, g, set(plan.pres(case))):
            g["fait"] = "va réparer"
            return not g["chemin"]
        g["fait"] = "répare : " + TUILES[t["type"]]["nom"].lower()
        outille = _tient(g, "outils")
        o["points"] = o.get("points", 0) + REPARER * (AC.marche(plan.g, _corps(c, nom)) if plan.g > 1 else 1) * (0.4 + _fiche(c, nom)["technique"] / 1000) / HEURE * (1 if outille else 0.4) * plan.dt
        entier = int(o["points"])
        if outille and OB.user(c, g["porte"], plan.dt / JOUR):
            g["porte"] = None
        if entier and t["etat"] // 100 != min(limite, t["etat"] + entier) // 100 and not (OB.prendre_case(c, "composants", 1, tuple(g["case"])) if getattr(c, "bord3d", None) is not None else OB.consommer(c, "composants", 1)):  # une pièce tous les dix pour cent
            evenements.append(_evenement("bloque", f"{nom} n'a plus de pièces de rechange.", nom, g, pause=True))
            return True
        t["etat"], o["points"] = min(limite, t["etat"] + entier), o["points"] - entier
        if t["etat"] >= limite:
            evenements.append(_evenement("fait", f"{nom} a remis en état : {TUILES[t['type']]['nom'].lower()}, {limite // 10} %.", nom, g))
            return True
        return False
    elif quoi in ("bidouiller", "inspecter"):
        case = tuple(o["case"])
        raison = (IV.refus(c, nom, quoi, case, composant=o["composant_id"])
                  if o.get("composant_id") else "La machine désignée par cet ancien ordre n'est pas attestée.")
        if raison:
            evenements.append(_evenement("bloque", f"{nom} s'arrête. {raison}", nom, g))
            return True
        if quoi == "bidouiller" and not _prendre(c, plan, g, o):
            return False
        if not _aller(plan, g, set(plan.pres(case))):
            g["fait"] = "va " + quoi
            return not g["chemin"]
        g["fait"] = ("bidouille : " if quoi == "bidouiller" else "inspecte : ") + TUILES[c.vaisseau.cases[case]["equipement"]["type"]]["nom"].lower()
    elif quoi == "porter":
        return _porter(c, plan, nom, g, o)
    elif quoi == "ranger":
        return _ranger(c, plan, g, o)
    elif quoi == "eteindre":
        return _eteindre(c, plan, nom, g, o)
    elif quoi in ("soigner", "parler"):
        if o.get("rapport") and o.get("destinataire_id") != IDS.personne(c):
            return True
        if o["cible"] not in c.vie["quarts"]["gens"]:
            return True
        autre = c.vie["quarts"]["gens"][o["cible"]]
        if quoi == "soigner":
            for personne in (nom, o["cible"]):
                corps = SA.corps(c, personne)
                if not corps or corps["decede"] or corps.get("hors_bord"):
                    return True
            if not o.get("premiers_secours") and INF.besoin_medicament(c, o["cible"]) and not _prendre(c, plan, g, o):
                return False
            places = cases_contact(c, autre["case"]) & plan.sol
        else:
            places = set(plan.pres(tuple(autre["case"]))) | set(autour(autre["case"])) & plan.sol
        if not _aller(plan, g, places):
            g["fait"] = "va voir " + o["cible"]
            return not g["chemin"]
        g["fait"] = ("soigne " if quoi == "soigner" else "parle avec ") + o["cible"]
        if quoi == "soigner" and not o.get("stabilise"):
            competence = _fiche(c, nom)["competence"]
            MB.premiers_secours(c, o["cible"], competence if _fiche(c, nom)["specialite"] == "medecine" else competence//4)
            o["stabilise"] = True
        if quoi == "parler" and not o.get("arrive"):
            o["arrive"] = True
            if c.capitaine["nom"] in (nom, o["cible"]):
                evenements.append(_evenement("rencontre", f"{o['cible'] if nom == c.capitaine['nom'] else nom} est devant vous. {PE.convoquer(c, o['cible'] if nom == c.capitaine['nom'] else nom)}", nom, g, pause=True))
    elif quoi == "etudier":
        if not _aller(plan, g, _place(c, plan, nom, DORMIR, "etude")):
            g["fait"] = "va étudier"
            return False
        g["fait"] = "étudie"
    else:
        if not _aller(plan, g, _lit(c, plan, nom)):
            g["fait"] = "va se coucher"
            return False
        g["fait"] = "dort"
    o["reste"] -= plan.dt
    if o["reste"] > 0:
        return False
    if quoi in ("bidouiller", "inspecter"):
        evenements.append(_evenement("fait", IV.finir(c, nom, quoi, tuple(o["case"])), nom, g, pause=True))
    elif quoi == "etudier":
        c._rechercher(1)
    elif quoi == "soigner":
        medecin = _fiche(c, nom)["specialite"] == "medecine"
        INF.soigner(c, nom, o["cible"], (g.get("porte") or {}).get("objet") in MB.OBJETS_MEDICAUX, porteur=g)
        # Un médicament non administré reste un objet réel, remis au sol.
        if (g.get("porte") or {}).get("objet") in MB.OBJETS_MEDICAUX:
            _lacher(c, g)
        if medecin and not MB.en_cours(c,nom,o["cible"]) and MB.programme_reeducation(c,o["cible"]):
            MB.procedure(c,"reeducation_medicale",o["cible"],nom,"reeducation",_fiche(c,nom)["competence"])
        if uid:=MB.en_cours(c,nom,o["cible"]):
            o["procedure"]=uid
            g["fait"]="intervient auprès de "+o["cible"]
            return False
        evenements.append(_evenement("fait", f"{nom} a soigné {o['cible']}." + ("" if medecin else " Ce n'est pas son métier."), nom, g))
    elif quoi == "parler":
        if o.get("rapport"):
            from . import cameras as CAM
            evenements.append(_evenement("fait", CAM.transmettre_rapport(c, nom, o["rapport"]), nom, g))
        a, b = nom, o["cible"]
        if c.capitaine["nom"] in (a, b):
            autre = b if a == c.capitaine["nom"] else a
            if c.vie["quarts"].setdefault("entretiens", {}).get(autre) != c.jour:
                c.vie["quarts"]["entretiens"][autre] = c.jour
                V._confiance(c, [autre], 5)
                evenements.append(_evenement("fait", EQ.confidence(c, autre), autre, g))
        else:
            V.lier(c, a, b, 2 if tirage(c.graine, "parler", a, b, c.jour) % 4 else -3, "veillee")
    return True


def _commande_sas(c, plan, sas, ici):
    """Rejoindre une face du sas depuis le bord sans devoir le franchir."""
    from . import bord3d as B3
    from .spatial3d import AXES, add

    sim = c.bord3d
    if B3.case_volume(c, ici) == sas:
        return {ici}
    places = set()
    for direction in AXES:
        p = add(sas, direction)
        case = c.cases_chantier.get(p)
        if (case in plan.sol and p in sim.gaz and sim.portes.get(p, True)
                and B3.case_volume(c, case) == p and sim.plan.libre(p, sas)):
            places.add(case)
    return places


def _intervenir_volume(c, plan, nom, g, evenements):
    """Un geste dans le volume reste un travail du même équipage et de sa file."""
    o = g["ordre"]
    sim = getattr(c, "bord3d", None)
    case3d, case = tuple(o["case3d"]), tuple(o["case"])
    if sim is None or case3d not in sim.plan.cases:
        evenements.append(_evenement("bloque", f"{nom} ne trouve plus cet emplacement.", nom, g))
        return True
    if o["quoi"] == "colmater":
        if not _prendre(c, plan, g, o):
            return False
        if not _tient(g, "composants"):
            evenements.append(_evenement("bloque", f"{nom} ne trouve aucun composant accessible pour colmater.", nom, g))
            return True
    if o["quoi"] == "porte" and sim.plan.cases[case3d].type == "sas":
        places = _commande_sas(c, plan, case3d, tuple(g["case"]))
    else:
        places = set(plan.pres(case))
    if not _aller(plan, g, places):
        g["fait"] = "va intervenir sur la porte" if o["quoi"] == "porte" else "va colmater"
        if not g["chemin"]:
            evenements.append(_evenement("bloque", f"{nom} ne peut plus rejoindre l'intervention.", nom, g))
            return True
        return False
    g["fait"] = "manœuvre la porte" if o["quoi"] == "porte" else "colmate la paroi"
    rendement = 1 if o["quoi"] == "porte" else .4 + _fiche(c, nom)["technique"] / 1000
    o["reste"] -= plan.dt * rendement
    if o["reste"] > 0:
        return False
    try:
        if o["quoi"] == "porte":
            sim.porte(case3d, o["ouvrir"])
        else:
            # Le composant a été prélevé et transporté par cette personne, pas
            # débité d'une pile éloignée au moment du clic dans la vue 3D.
            def prelever():
                if not _tient(g, "composants"):
                    return 0
                g["porte"]["nombre"] -= 1
                if g["porte"]["nombre"] <= 0:
                    g["porte"] = None
                return 1
            sim.colmater(case3d, tuple(o["face"]), prelever=prelever)
            from . import bord3d as B3
            B3.synchroniser(c)
    except ValueError as erreur:
        evenements.append(_evenement("bloque", f"{nom} : {erreur}.", nom, g))
        return True
    texte = f"{nom} a colmaté la paroi." if o["quoi"] == "colmater" else f"{nom} : porte {'ouverte' if o['ouvrir'] else 'fermée'}."
    evenements.append(_evenement("fait", texte, nom, g))
    return True


def _courant(c, plan, nom, g):
    """Sans ordre particulier : l'horaire, et ce que le capitaine a confié."""
    quand = moment(c, nom)
    if _fiche(c, nom)["specialite"] == "medecine" and (patients := INF.a_soigner(c, nom)):
        cible = patients[0]
        priorite = INF.priorite(c, cible)
        if quand == "travailler" or priorite == 0:
            g["ordre"] = {"quoi": "soigner", "cible": cible, "reste": 10 if priorite == 0 else DUREES["soigner"], "auto_medical": True, "premiers_secours": priorite == 0}
            return
    # Secours de proximité seulement si aucun médecin libre ne peut prendre la relève.
    if nom != c.capitaine["nom"] and AP.facteur(c, nom, "soigner") > 0 and not any(
            _fiche(c, n)["specialite"] == "medecine" and not x.get("ordre") and not INF.malade(c, n)
            for n, x in c.vie["quarts"]["gens"].items()):
        patients = INF.a_soigner(c, nom)
        if patients and INF.priorite(c, patients[0]) == 0:
            g["ordre"] = {"quoi":"soigner", "cible":patients[0], "reste":10, "auto_medical":True, "premiers_secours":True}
            return
    from . import enfance as EN
    if EN.occuper_aidant(c,plan,nom,g,quand):return
    if x := ORG.courant(c, g):
        ORG.effectuer(c, plan, nom, g, x)
        return
    if quand == "travailler":
        if not c.mission:
            if not _menage(c, plan, g):
                _flaner(c, plan, nom, g)
            return
        reste = plan.dt
        if plan.besoins is None:   # les mêmes pour tout le bord, le temps d'un pas
            plan.besoins = V.besoins(c)
        # L'ordre du capitaine, sauf pour ce qui a trop attendu : sans cela, la dernière tâche de la liste ne se fait jamais.
        for tache in sorted(g["taches"], key=lambda k: c.vie["retards"].get(k, 0) < V.ALERTE):
            rendement = allure(c, nom, tache)
            if rendement > 0 and (r := restant(c, tache, plan.besoins)) > 0:
                minutes = min(reste, max(1, ceil(r / rendement * HEURE)))
                _travailler(c, plan, nom, g, tache, minutes)
                reste -= minutes
                if reste <= 0:
                    return
        if reste < plan.dt:
            return
        if _menage(c, plan, g):
            return
        _flaner(c, plan, nom, g)
        if not g["taches"]:
            g["fait"] = "sans affectation, " + g["fait"]
        elif all(restant(c, k, plan.besoins) <= 0 for k in g["taches"]):
            g["fait"] = "a fini son travail, " + g["fait"]
    elif quand == "manger":
        if not _depart_repas(c, nom):
            g["fait"] = "se prépare pour le repas"
            return
        a_table = _aller(plan, g, _place(c, plan, nom, MANGER, "table"))
        g["fait"] = "mange" if a_table else "va manger"
        if a_table and plan.dt <= PAS_GESTES:
            B.satisfaire(c, nom, "manger", 2 * plan.dt)
            B.satisfaire(c, nom, "boire", plan.dt / 5)
    elif quand == "dormir" or (quand=="libre" and SOM.preparer_coucher(c.vie["quarts"]["minute"],plan.dt,lambda t:moment(c,nom,t))):
        # En pas groupé, préparer le coucher pendant le temps personnel qui
        # précède la plage. L’état dort exige toujours l’arrivée à la couchette.
        g["fait"] = "dort" if _aller(plan, g, _lit(c, plan, nom)) else "va se coucher"
    else:
        from . import familles as FAM
        if not FAM.rencontre(c,plan,nom,g):_flaner(c, plan, nom, g)


def _depart_repas(c, nom):
    """Échelonner les départs dans le service, sans déplacer l'heure du mess."""
    minute = c.vie["quarts"]["minute"]
    decalage = tirage(c.graine, "mess", nom, c.jour) % 8
    return not decalage or moment(c, nom, minute - decalage) == "manger"


def _tour_personnel(c, plan, nom):
    """Une échéance par personne et par cycle, même en pas groupé."""
    phase = tirage(c.graine, "gestes", nom) % PAS_GESTES
    return (phase - c.vie["quarts"]["minute"]) % PAS_GESTES < plan.dt


def _envies(c, plan):
    """Toutes les dix minutes, les envies montent."""
    if plan.dt > PAS_GESTES:
        return
    for nom in c.vie["quarts"]["gens"]:
        if not _tour_personnel(c, plan, nom):
            continue
        B.avancer(c, nom, PAS_GESTES, "dormir" if moment(c, nom) == "dormir" else "libre")
        INT.accorder_faim(c, nom)


def _besoin(c, plan, nom, g):
    """Un besoin pressant passe avant l'horaire. Vrai si cette minute lui est prise."""
    if plan.dt > PAS_GESTES:
        g.pop("besoin", None)
        return False
    quand, b = moment(c, nom), g.get("besoin")
    if not b:
        if not _tour_personnel(c, plan, nom) or not (p := B.pressant(c, nom, {"manger": "travailler"}.get(quand, quand))):
            return False
        quoi, gens = p["quoi"], c.vie["quarts"]["gens"]
        if quoi not in BREFS and quand != "libre" or not p["tuiles"] and quoi != "dormir":
            B.satisfaire(c, nom, quoi, B.GESTES[quoi]["minutes"] * 0.3)   # ce n'est pas le moment : on se retient
            return False
        b = g["besoin"] = {"quoi": quoi, "reste": SIESTE if quoi == "dormir" else p["minutes"], "tuiles": p["tuiles"], "avec": None, "meneur": True}
        autre = gens.get(p["avec"])
        if autre and not autre["ordre"] and "soin" not in autre and not autre.get("besoin") and moment(c, p["avec"]) == "libre":
            b["avec"] = p["avec"]
            autre["besoin"] = {**b, "avec": nom, "meneur": False}
            autre["chemin"] = []
        g["chemin"] = []
    if b["avec"] and (c.vie["quarts"]["gens"].get(b["avec"], {}).get("besoin") or {}).get("avec") != nom:
        g.pop("besoin")   # l'autre a été appelé ailleurs
        return False
    if "case" not in b:
        b["case"] = _coin(c, plan, nom, b)
        if not b["case"]:
            del b["case"]
            g["fait"] = "attend son tour"
            return True
        if b["avec"]:
            c.vie["quarts"]["gens"][b["avec"]]["besoin"]["case"] = b["case"]
    if not _aller(plan, g, {tuple(b["case"])}):
        if not g["chemin"]:
            B.satisfaire(c, nom, b["quoi"], b["reste"])   # on ne peut pas y aller
            g.pop("besoin")
            return False
        g["fait"] = "va boire" if b["quoi"] == "boire" else "s'éclipse un instant" if b["quoi"] in SEUL else "va et vient"
        return True
    g["fait"] = GESTES[b["quoi"]]
    if b["avec"] and tuple(c.vie["quarts"]["gens"][b["avec"]]["case"]) != tuple(b["case"]):
        return True
    b["reste"] -= plan.dt
    if b["reste"] <= 0 and b["meneur"]:
        B.satisfaire(c, nom, b["quoi"], SIESTE * 4 if b["quoi"] == "dormir" else B.GESTES[b["quoi"]]["minutes"], b["avec"])
        g.pop("besoin")
        if b["avec"]:
            c.vie["quarts"]["gens"][b["avec"]].pop("besoin", None)
    return True


def _coin(c, plan, nom, b):
    """La case où satisfaire ce besoin. None quand tout est pris : on attend."""
    if b["quoi"] == "dormir" or b["tuiles"][0] == "couchette":
        return list(min(_lit(c, plan, nom), default=c.vie["quarts"]["gens"][nom]["case"]))
    cases = plan.postes(b["tuiles"])
    if b["quoi"] in SEUL:
        pris = {tuple(x["besoin"]["case"]) for x in c.vie["quarts"]["gens"].values() if "case" in (x.get("besoin") or {})}
        cases = [k for k in cases if k not in pris]
    ici = c.vie["quarts"]["gens"][nom]["case"]
    if b["quoi"] in SEUL or b["quoi"] in BREFS:
        return list(min(cases, key=lambda k: (ecart(k, ici), k))) if cases else None
    return list(cases[tirage(c.graine, "coin", nom, c.jour) % len(cases)])


def _lit(c, plan, nom):
    """Chacun sa couchette. S'il en manque, on dort où l'on peut."""
    b = INF.bannette(c, plan, nom)
    return {b} if b else _place(c, plan, nom, DORMIR, "lit")


def _flaner(c, plan, nom, g):
    """Le temps libre : on va et vient, on s'arrête, on parle à quelqu'un."""
    gens = c.vie["quarts"]["gens"]
    duree = 8 + tirage(c.graine, "allure", nom) % 9
    phase = tirage(c.graine, "promenade", nom) % duree
    n = tirage(c.graine, "flane", nom, c.jour, (c.vie["quarts"]["minute"] + phase) // duree)
    quoi, n = n % 10, n // 10
    if quoi < 5:
        types, mots = LOISIRS[quoi]
        g["fait"] = mots if _aller(plan, g, _place(c, plan, nom, types, str(n % 7))) else "se promène"
        return
    if quoi < 7:
        autres = [x for x in gens if x != nom and not gens[x]["ordre"] and not INF.malade(c, x) and moment(c, x) == "libre"]
        if autres:
            autre = autres[n % len(autres)]
            ou = gens[autre]["case"]
            if _aller(plan, g, set(autour(ou)) & plan.sol or {tuple(ou)}):
                g["fait"] = f"bavarde avec {autre}"
                return
    elif plan.libres:
        _aller(plan, g, {plan.libres[n % len(plan.libres)]})
    g["fait"] = "se promène"


# --- Les choses que l'on prend et que l'on range ------------------------------------------------
def _tient(g, objet):
    return bool(g.get("porte")) and g["porte"]["objet"] == objet


def _lacher(c, g):
    if g.get("porte"):
        OB.poser(c, g["porte"]["objet"], g["porte"]["nombre"], g["case"], g["porte"]["etat"])
    g["porte"] = None


def _ramasser(c, g, pile, n):
    _lacher(c, g)
    g["porte"] = {"objet": pile["objet"], "etat": pile["etat"], "nombre": OB.retirer(c, pile, n)}


def _prendre(c, plan, g, o):
    """Va chercher ce qu'il faut pour cet ordre. Vrai quand on l'a, ou qu'il n'y en a plus à portée."""
    objet = OUTILS[o["quoi"]]
    if o["quoi"] == "soigner":
        porte = g.get("porte") or {}
        actions = MB.indications(c,o["cible"])
        if any(porte.get("objet") in MB.objets_action(a) and porte.get("etat",1000)>=MB.seuil_stock(porte.get("objet")) for a in actions):
            return True
        objet = MB.choix_stock(c,o["cible"])
        if not objet:
            return True
    if _tient(g, objet) or o.get("sans"):
        return True
    piles = [p for p in OB.etat(c)["piles"] if p["objet"] == objet and (o["quoi"]!="soigner" or p["etat"]>=MB.seuil_stock(objet))]
    route = plan.chemin(tuple(g["case"]), {k for p in piles for k in plan.pres(tuple(p["case"]))}, _nom_du_pas(plan, g)) if piles else None
    if route is None:
        o["sans"] = True
        return True
    but = tuple(route[-1]) if route else tuple(g["case"])
    g["fait"] = "va chercher : " + OB.fiche(objet).nom.lower()
    if _aller(plan, g, {but}):
        _ramasser(c, g, next(p for p in piles if but in plan.pres(tuple(p["case"]))), 1)
        return True
    return False


def _minuscule(t):
    return t[0].lower() + t[1:]


def _ranger(c, plan, g, o):
    """Des allers et retours, jusqu'à ce que la pile ait changé de place."""
    if not o.get("charge"):
        pile = next((p for p in OB.etat(c)["piles"] if p["id"] == o["pile"]), None)
        if not pile:
            return True
        g["fait"] = "va chercher : " + OB.fiche(pile["objet"]).nom.lower()
        if not _aller(plan, g, set(plan.pres(tuple(pile["case"])))):
            return not g["chemin"]
        cases = [tuple(o["case"])] if "case" in o else OB.places(c, plan, pile["objet"])
        n = OB.accueil(c, pile["objet"], cases[0]) if cases else 0
        if not n:  # plein depuis l'ordre : le reste ne bouge pas
            if cases:
                c.noter(f"{OB.fiche(pile['objet']).nom} : {_minuscule(OB.refus(c, pile['objet'], cases[0]))}")
            return True
        _ramasser(c, g, pile, n)
        o.update(charge=True, vers=list(cases[0]))
        g.update(chemin=[], fait="charge : " + OB.fiche(pile["objet"]).nom.lower())
        if plan.dt == 1:
            return False
    g["fait"] = "range : " + OB.fiche(g["porte"]["objet"]).nom.lower()
    if not _aller(plan, g, set(plan.pres(tuple(o["vers"]))), CHARGE if OB.fiche(g["porte"]["objet"]).mains > 1 else PAS):
        return not g["chemin"]
    porte, n = g["porte"], min(g["porte"]["nombre"], OB.accueil(c, g["porte"]["objet"], o["vers"]))
    OB.poser(c, porte["objet"], n, o["vers"], porte["etat"])
    o["charge"] = False
    if n < porte["nombre"]:  # la place a été prise pendant le trajet : ce qui ne tient pas reste par terre, à côté
        porte["nombre"] -= n
        c.noter(f"{OB.fiche(porte['objet']).nom} : {_minuscule(OB.refus(c, porte['objet'], o['vers']) or 'Il manque de la place.')} Le reste est posé à côté.")
        OB.poser(c, porte["objet"], porte["nombre"], min(plan.libres or [tuple(g["case"])], key=lambda k: (ecart(k, g["case"]), k)), porte["etat"])
        g["porte"] = None
        return True
    g["porte"] = None
    return not any(p["id"] == o["pile"] for p in OB.etat(c)["piles"])


def _menage(c, plan, g):
    """Qui n'a rien à faire range ce qui traîne. Une personne par pile."""
    pris = {x["ordre"]["pile"] for x in c.vie["quarts"]["gens"].values() if x["ordre"] and x["ordre"]["quoi"] == "ranger"}
    for p in OB.etat(c)["piles"]:
        if p["id"] not in pris and not p.get("laisse") and not OB.range_(c, p) and OB.places(c, plan, p["objet"]):
            g.update(ordre={"quoi": "ranger", "pile": p["id"], "reste": None}, chemin=[])
            return True
    return False


def _eteindre(c, plan, nom, g, o):
    feux = OB.etat(c)["feux"]
    if not feux:
        return True
    if not _prendre(c, plan, g, o):
        return False
    en_feu = {tuple(f[:-1]) for f in feux}
    bords = {k: f for f in feux for k in autour(f[:-1]) if k in plan.sol and k not in en_feu}
    if not bords:
        return True
    g["fait"] = "court au feu"
    if not _aller(plan, g, set(bords)):
        return not g["chemin"]
    g["fait"], f = "combat le feu", bords[tuple(g["case"])]
    if _tient(g, "extincteur"):
        f[-1] -= 80
        if OB.user(c, g["porte"], 0.05):
            g["porte"] = None
            o.pop("sans", None)
    else:
        f[-1] -= 20
    if tirage(c.graine, "brulure", nom, c.jour, c.vie["quarts"]["minute"]) % 1000 < f[-1] // 12:
        p = _fiche(c, nom)
        jours = P.repos(c, nom, 3) if nom in c.equipage else 0
        if SA.presente(c) and nom in c.equipage:
            corps = SA.corps(c, nom)
            SA.evenement(c, nom, f"brulure|{c.jour}|{nom}|{c.vie['quarts']['minute']}", "bras_gauche", "brulure", 350, "derme", corps["minute"], etiologie="incendie")
        elif nom in c.equipage:
            p["repos"] = max(p.get("repos", 0), c.jour) + jours
    return False


def _incendie(c, plan, evenements):
    """Le feu avance, et les plus proches lâchent tout pour lui, sauf ceux qui suivent un ordre."""
    for texte, case in OB.bruler(c, plan):
        evenements.append({**_evenement("feu", texte), "case": list(case)})
    feux, gens = OB.etat(c)["feux"], c.vie["quarts"]["gens"]
    if not feux:
        return
    foyer = max(feux, key=lambda f: f[-1])[:-1]
    deja = sum(bool(g["ordre"]) and g["ordre"]["quoi"] == "eteindre" for g in gens.values())
    o = {"quoi": "eteindre", "reste": None}
    prets = sorted((n for n, g in gens.items() if n != c.capitaine["nom"] and
                    (not g["ordre"] or g["ordre"]["quoi"] == "poste") and not INF.malade(c, n)
                    and (not BR.protege(c, n) or BR.intervention(c, n, o))),
                   key=lambda n: (BR.protege(c, n) and BR.affectations(c)[n][0] is not None, ecart(gens[n]["case"], foyer), n))
    for n in prets[:max(0, 2 + len(feux) // 2 - deja)]:
        if BR.protege(c, n):
            BR.partir_en_intervention(c, plan, n, o)
        else:
            gens[n].update(ordre=dict(o), chemin=[])


def _porter(c, plan, nom, g, o):
    """Une minute à aller chercher quelqu'un, puis à le porter jusqu'à sa place. Vrai quand c'est fini."""
    autre = c.vie["quarts"]["gens"].get(o["cible"])
    s = autre and autre.get("soin")
    if not s or autre["case"] == s["case"]:
        return True
    if not o.get("porte"):
        g["fait"] = "va chercher " + o["cible"]
        if not _aller(plan, g, {tuple(autre["case"])}):
            return not g["chemin"]
        o["porte"] = True
        g["chemin"] = []
    g["fait"], autre["fait"], depuis = "porte " + o["cible"], "est porté·e par " + nom, len(g["trace"])
    fini = _aller(plan, g, {tuple(s["case"])}, CHARGE)
    autre["trace"] += g["trace"][depuis:]
    autre.update(case=list(g["case"]), chemin=[])
    return fini or not g["chemin"]


def _patient(c, plan, nom, g):
    """Une minute de quelqu'un qui ne travaille plus. Gravement atteint, il attend qu'on le porte."""
    gens, s = c.vie["quarts"]["gens"], g["soin"]
    g.update(ordre=None, file=[])
    if g["case"] == s["case"]:
        g["fait"] = "guérit" + {"lit": " sur un lit de l'infirmerie", "couchette": " sur sa couchette", "pont": ", à même le pont"}[s["ou"]]
        return
    if INF.jours(c, nom) >= INF.GRAVE or AP.urgent(c, nom):
        if any(x["ordre"] and x["ordre"]["quoi"] == "porter" and x["ordre"]["cible"] == nom for x in gens.values()):
            if not g["fait"].startswith("est porté"):
                g["fait"] = "à terre, on arrive"
            return
        # Les équipes d'avaries et de secours peuvent quitter leur poste de
        # réserve pour porter un blessé, puis y revenir. Jamais un pupitre armé.
        o = {"quoi": "porter", "cible": nom, "reste": None}
        def disponible(n, x):
            a = x["ordre"] or {}
            return (not a or a.get("quoi") == "poste" and a.get("arrive")) and (not BR.protege(c, n) or BR.intervention(c, n, o))
        aide = [n for n, x in gens.items() if n not in (nom, c.capitaine["nom"]) and disponible(n, x) and not INF.malade(c, n) and plan.chemin(tuple(x["case"]), [tuple(g["case"])], n) is not None]
        if aide:
            pres = min(aide, key=lambda n: (moment(c, n) == "dormir", ecart(gens[n]["case"], g["case"]), n))
            if BR.protege(c, pres):
                BR.partir_en_intervention(c, plan, pres, o)
            else:
                gens[pres].update(ordre=o, chemin=[])
            g["fait"] = "à terre, on arrive"
            return
    cap=SA.capacites(c,nom)
    if cap["conscience"]<600 or cap["mobilite"]<200:
        g["fait"]="attend des secours"
        return
    g["fait"] = "va s'allonger"
    _aller(plan, g, {tuple(s["case"])}, CHARGE)


def _poste_purge(c, plan, nom, case):
    piece = plan.piece.get(tuple(case))
    # Commande depuis un sas extérieur au local ou la passerelle, pas depuis
    # une case arbitraire. Le contrôle final des occupants reste dans OB.purger.
    possibles = [p for type_ in ("pilotage", "sas") for k,t in plan.tuiles.get(type_, ())
                 if t["etat"] >= MARCHE for p in plan.pres(k) if plan.piece.get(p) != piece]
    origine = tuple(c.vie["quarts"]["gens"][nom]["case"])
    chemin = plan.chemin(origine, possibles, nom) if possibles else None
    if chemin is None:
        raise Interdit("Aucune commande de purge accessible hors du compartiment.")
    return chemin[-1] if chemin else origine


def purger(c, case, nom=None):
    """Ordre de purge, pas une suppression d’air au clic."""
    return ordonner(c, nom or c.capitaine["nom"], {"quoi": "purger", "case": list(case)})


def naviguer(c, mode):
    nom = c.postes.get("navigation") or next((n for n, f in c.equipage.items() if f["specialite"] == "navigation"), c.capitaine["nom"])
    return ordonner(c, nom, {"quoi": "navigation", "mode": mode})


def _navigation_recue(c, mode):
    from . import bord3d as B3
    sim = getattr(c, "bord3d", None)
    if not c.vaisseau.nombre("pilotage"):
        raise Interdit("Le poste de navigation ne fonctionne plus.")
    if mode is not None:
        allure = {"prudent": "derive", "rapide": "continue", "economique": "longue_derive"}[mode]
        if c.mission and c.vol: c.virer(c.vol[0], allure)
        elif not c.mission: c.voler(None, allure)
    c.vie.setdefault("navigation", {})["delegation"] = mode
    if mode is None and sim is not None: sim.arreter()




def laisser(c, id_, laisse=True):
    """Dit de ne plus ranger une pile, ou de la ranger à nouveau."""
    activer(c)
    OB.trouver(c, id_)["laisse"] = bool(laisse)


def aliter(c, nom, lit=True, a_la_place=None):
    activer(c)
    nom = _personne(c, nom)
    INF.aliter(c, Plan(c), nom, lit, a_la_place and _personne(c, a_la_place))
    return nom


def _evenement(type_, texte, qui=None, g=None, pause=False):
    return {"type": type_, "texte": texte, "qui": qui, "case": g and g["case"], "pause": pause}


def _constater_deces(c):
    """Un décès physiologique devient un fait de carrière, une seule fois."""
    gens = ((c.vie.get("sante") or {}).get("gens") or {})
    morts = [nom for nom, p in gens.items() if p.get("decede") and not p.get("carriere") and (nom == c.capitaine["nom"] or nom in c.equipage)]
    morts.sort(key=lambda nom: nom == c.capitaine["nom"])
    for nom in morts:
        cause = gens[nom].get("cause") or "des suites de ses blessures"
        c.mourir(None if nom == c.capitaine["nom"] else nom, cause)
        if nom in gens:
            gens[nom]["carriere"] = True
    from . import familles as FAM
    for n,e in FAM.presents(c).items():
        if (SA.corps(c,n) or {}).get("decede"):
            FAM.grandir(c,n,e)
    return bool(morts)


def _pressant(c):
    """Chaque minute compte pour les secours, les relèves et les bornes d'escale."""
    from . import bord3d as B3, horloge as H
    if c.vie["quarts"]["voyage"] and B3.surveiller_escale(c, PAS_MAX * H.MINUTE):
        return True
    gens = c.vie["quarts"]["gens"]
    from . import familles as FAM
    if FAM.presents(c) or any(FAM.travail(c,n) for n in gens):return True
    return bool(OB.etat(c)["feux"]) or any(g["ordre"] and (g["ordre"]["quoi"] in ("porter", "eteindre", "porte", "colmater") or g["ordre"].get("intervention")) or g["ordre"] and g["ordre"]["quoi"] == "poste" and not g["ordre"]["arrive"] or any(m["ordre"]["quoi"] == "poste" for m in g["messages"]) or INF.jours(c, n) >= INF.GRAVE and g["case"] != (g.get("soin") or {}).get("case") for n, g in gens.items())


def _sante_pas(c, q, dt):
    """Les gestes et positions du début du pas restent valides jusqu’au prochain
    changement du moteur des quarts. Les états physiologiques, eux, évoluent
    sur une minute canonique, y compris les émissions infectieuses.
    """
    contacts = {}
    activites = {}
    for nom, g in sorted(q["gens"].items()):
        p = SA.corps(c, nom)
        if not p or p.get("decede") or p.get("hors_bord"):
            continue
        fait = g.get("fait", "")
        s = g.get("soin") or {}
        alite = s.get("case") == g["case"] and s.get("ou") in ("lit", "couchette", "pont")
        contacts[nom] = {"case": tuple(g["case"]), "lavage": fait == "se lave",
                         "nettoyage": g.get("activite_sanitaire") == "nettoyage" or fait.casefold() == "nettoyage"}
        activites[nom] = (fait, alite, s.get("ou"), (QUARTS[g["quart"]]+p.get("profil_sommeil",{}).get("chronotype",0))%1440)
    eau = EAU.etat(c).get("confort", 1) if EAU.actif(c) else 1
    # En accéléré, Claude ne simule plus les envies ni les déplacements fins.
    # Une fraction de lavage journalier découle des besoins du service ; elle
    # n'invente ni trajet, ni action, ni consommation supplémentaire d'eau.
    if dt > PAS_GESTES:
        manques = B.manques(c)
        for nom, contact in contacts.items():
            service = (c.equipage.get(nom) or {}).get("specialite")
            manque = manques.get(service, {}).get("hygiene", 50.)
            contact["lavage"] = HY.lavage_moyen(manque)
    gene = CLI.gene(c)
    from . import amenagement as AME
    installes,poses=AME.actifs(c.vaisseau)
    lumiere_reglee="lampes_jour" in installes+poses
    def exposition(i):
        MB.actualiser(c,1)
        for nom, (fait, alite, ou, phase) in activites.items():
            p = SA.corps(c, nom)
            if not p or p.get("decede") or p.get("hors_bord"):
                continue
            possible = fait in ("dort", "somnole") or (alite and fait.startswith("guérit")
                        and moment(c, nom, q["minute"]+i) == "dormir")
            dort, qualite = False, .95
            if possible:
                douleur = SA._douleur(p)
                dort = SOM.dort_en_repos(fait, moment(c, nom, q["minute"]+i),
                                        alite, AP.urgent(c, nom), douleur)
                qualite = max(.1, .95-gene/40-douleur/1500)
                if alite and ou == "pont":
                    qualite *= .75
            # Bilan sanitaire du sommeil réellement vécu, réservé au moteur
            # et aux bancs QA. Aucune modification du roulement ni des ordres.
            if p["minute"] >= p.get("sommeil",{}).get("dernier",p["minute"]):
                bilan=p.setdefault("bilan_sommeil",{})
                prevu=moment(c,nom,q["minute"]+i)=="dormir"
                for cle,val in (("minutes",1),("prevues",int(prevu)),("dormies",int(dort)),
                                ("efficaces",min(1.,qualite/.9) if dort else 0.),
                                ("prevues_non_dormies",int(prevu and not dort))):
                    bilan[cle]=bilan.get(cle,0)+val
                if prevu and not dort:
                    raisons=bilan.setdefault("interruptions",{})
                    raisons[fait or "sans activité"]=raisons.get(fait or "sans activité",0)+1
            SOM.avancer(p,p["minute"],1,dort,qualite,phase,lumiere_reglee=lumiere_reglee)
        from . import familles as FAM
        for nom,enfant in FAM.presents(c).items():
            p=SA.corps(c,nom)
            if not p or p["decede"]:continue
            from . import enfance as EN
            heures=FAM.sommeil_heures(c,nom) or 8.
            p.setdefault("profil_sommeil",{})["besoin_heures"]=heures
            dort=EN.sommeil(c,nom,enfant,q["minute"]+i) and enfant.get("activite") not in ("porté","attend des secours","sans refuge") and not BR.etat(c)
            SOM.avancer(p,p["minute"],1,dort,.85,360)
            if enfant.get("case") is not None:contacts[nom]={"case":tuple(enfant["case"]),"lavage":0.,"nettoyage":False}
        HY.pas(c, contacts, 1, eau=eau)
    debut=INT.minute(c)
    SA.avancer(c, int(dt), avant_minute=exposition, debut_bord=debut)
    from . import familles as FAM
    FAM.actualiser_travail(c, minute=debut+dt)


def avancer(c, minutes=1, pas=1):
    """La minute est une unité de commande, pas une horloge différente."""
    return avancer_secondes(c, minutes * 60, pas=pas)


def avancer_secondes(c, secondes, pas=1, *, physique=None, interrompre=lambda: False, attendre_decision=True):
    """Même échéancier pour les quarts en voyage, pendant un engagement ou
    pendant la récupération d'un engin. Le mouvement est injecté : lui seul
    dépend des ordres et de la granularité du calcul spatial.
    """
    from . import bord3d as B3, horloge as H
    if attendre_decision and physique is None and c.mission and c.etape() and COM.titulaire_peut_agir(c):
        return [_evenement("decision", "On attend votre décision.", pause=True)]
    if physique is None or not actif(c):
        activer(c)
    plan = None
    a_quai = False
    def preparer():
        nonlocal plan
        if plan is None:
            plan = Plan(c)
            for g in c.vie["quarts"]["gens"].values():
                g["trace"] = []

    def mouvement(dt):
        if physique is None:
            B3.avancer(c, dt / 60)
        else:
            physique(dt)
        # La fin de minute reste traitée par _pas_bord. Entre deux frontières,
        # engager seulement les trajets dont le but est déjà déterminé.
        if H.seconde(c) + dt < 60:
            preparer()
            _marche_intermediaire(c, plan, dt)

    def minutes(dt):
        nonlocal plan
        preparer()
        plan, ev = _pas_bord(c, plan, dt, a_quai=a_quai)
        return ev
    # La veille de la carrière ne se superpose pas au lecteur tactique actif.
    from . import veille_monde as VM
    dernier_releve = H.instant(c)
    def echeances():
        nonlocal dernier_releve
        from . import tirs as TI, tirs_recus as TR, registre_spatial as RS
        RS.resoudre_contacts(c)
        if physique is None and H.instant(c) > dernier_releve:
            VM.avancer(c)
            dernier_releve = H.instant(c)
        TI.echeances(c, H.date(c))
        TR.echeances(c, H.date(c))
        # Le journal de simulation contient aussi les impacts lointains inconnus.
        # Une échéance n'en fait pas une transmission instantanée au capitaine.
        alarme = c.vie.pop("alarme_salve", None)
        preuve = c.vie.pop("preuve_alarme_salve", None)
        if not alarme or not preuve:
            return []
        from . import cameras as CAM
        CAM.recevoir_notice(c, alarme, preuve["source"], preuve["canal"], "alerte")
        return [dict(_evenement("impact", alarme, pause=True), **preuve)]
    def limite():
        nonlocal a_quai
        a_quai = DT.port_amarrage(c) is not None
        if pas == 1 or _pressant(c) or (physique is None and VM.candidats(c)):
            return 1
        borne = ORG.limite(c, pas)
        return 1 if a_quai and c.vie["quarts"]["gens"] else borne

    def pas_fin():
        # Le bras de levier de la poussée dépend du trajet déjà parcouru.
        # Le calendrier cadence la marche avec le freinage, même sans coupure.
        return a_quai and c.vie["quarts"]["gens"] and B3.freinage_a_quai(c)

    return H.avancer(c, secondes, mouvement, minutes,
                     limite, interrompre, echeances=echeances, pas_fin=pas_fin)


def _marche_intermediaire(c, plan, secondes):
    """Débiter le trajet réel sur la minute en cours, même après une reprise."""
    from . import bord3d as B3
    plan.g = pesee(c)
    deplaces = False
    for nom, g in c.vie["quarts"]["gens"].items():
        if "soin" in g or BR.protege(c, nom) or not c._encore_la(nom):
            continue
        plan.marcheur = nom
        o = g["ordre"]
        if o:
            if o["quoi"] != "aller" or AP.facteur(c, nom, "aller") <= 0:
                continue
            but = {tuple(o["case"])}
        elif g["messages"] or INF.malade(c, nom):
            continue
        elif besoin := g.get("besoin"):
            if not besoin.get("case"):
                continue
            but = {tuple(besoin["case"])}
        elif x := ORG.courant(c, g):
            if (allure(c, nom, x["tache"]) <= 0 or SE.heures(c, nom) <= 0
                    or x["personne"] != IDS.personne(c, nom)):
                continue
            but = (ORG.consultation(plan) if x.get("medecin") else
                   _destination_travail(c, plan, nom, x["tache"], x["id"]))
        else:
            quand = moment(c, nom)
            if quand == "manger" and _depart_repas(c, nom):
                but = _place(c, plan, nom, MANGER, "table")
            elif quand == "dormir":
                but = _lit(c, plan, nom)
            elif quand == "libre" and g["chemin"]:
                # Poursuivre la promenade déjà commencée. Une personne
                # immobile ou en conversation n'a aucun trajet à inventer.
                but = {tuple(g["chemin"][-1])}
            else:
                continue
        if not but or tuple(g["case"]) in but:
            continue
        ici = g["case"]
        arrive = _aller(plan, g, but, secondes=secondes)
        g["marche_deja"] = g.get("marche_deja", 0) + secondes
        if ici != g["case"]:
            deplaces = True
            g["fait"] = "sur place" if arrive else "en chemin"
    if deplaces and getattr(c, "bord3d", None) is not None:
        B3._replacer_gens(c)


def _pas_bord(c, plan, dt, *, a_quai):
    """Services discrets du bord, exactement une fois par minute vécue.
    Pas de mouvement global ici : la physique a déjà avancé.
    """
    from . import bord3d as B3
    q, evenements = c.vie["quarts"], []
    plan.dt = dt
    from . import familles as FAM
    FAM.compter_rencontres(c,plan,dt)
    g_bord = pesee(c)
    for nom, g in q["gens"].items():
        corps = SA.corps(c, nom)
        if corps and not corps.get("decede"):
            bas = PS.bas(c.vaisseau, tuple(g["case"]), g_bord)
            gravite = min(1000, round(1000 * norme(bas))) if bas else 0
            SA.regler_milieu(c, nom, corps["minute"], gravite=gravite)
            INF.regler_repos(c, nom, g)
    _sante_pas(c, q, dt)
    evenements += _avertir(c) + _palier(c, g_bord)
    evenements += [_evenement("climat", texte, qui, q["gens"].get(qui), pause=grave) for texte, qui, grave in CLI.rapporter(c)]
    evenements += [_evenement("genie", texte, qui, q["gens"].get(qui), pause=True) for texte, qui in IV.reveler(c)]
    deces = _constater_deces(c)
    if accorder_effectif(c) or deces:
        plan = Plan(c)
        _accorder(c, plan)
        plan.dt = dt
    plan.besoins = None
    debut = INT.minute(c)
    if any(INF.malade(c, n) or "soin" in g for n, g in q["gens"].items()):
        for nom in INF.placer(c, plan):
            evenements.append(_evenement("lits", f"Plus de lit pour {nom}, qui guérira moins bien sur sa couchette. À vous de dire qui garde l'infirmerie.", nom, q["gens"][nom], pause=True))
    _envies(c, plan)
    plan.trajets_visite.clear()
    plan.g = g_bord
    for nom, g in q["gens"].items():
        g["activite_sanitaire"] = None
        plan.marcheur = nom
        ORG.nettoyer(c, nom, g)
        if ((c.vie.get("sante") or {}).get("gens") or {}).get(nom, {}).get("decede"):
            continue
        for m in list(g["messages"]):
            m["dans"] -= dt
            if m["dans"] <= 0:
                if m.get("moyen") == "messager":
                    source = q["gens"].get(m.get("emetteur"))
                    if source is None or plan.chemin(tuple(source["case"]), [tuple(g["case"])]) is None:
                        # Le message reste en attente, sans prétendre avoir été reçu.
                        m["dans"] = 1
                        continue
                try:
                    _recevoir(c, nom, m["ordre"], m["ensuite"])
                except Interdit as erreur:
                    evenements.append(_evenement("bloque", f"{nom} : {erreur}", nom, g))
        g["messages"] = [m for m in g["messages"] if m["dans"] > 0]
        if "soin" in g:
            g.pop("besoin", None)
            _lacher(c, g)
            _patient(c, plan, nom, g)
            continue
        if g.get("porte") and (not g["ordre"] or not g["ordre"].get("charge") and not (_tient(g, OUTILS.get(g["ordre"]["quoi"])) or (g["ordre"]["quoi"]=="soigner" and g["porte"]["objet"] in MB.OBJETS_MEDICAUX))):
            _lacher(c, g)  # l'ordre a changé : on pose ce que l'on tenait
        if g["ordre"] and g["ordre"].get("auto_medical") and not g["ordre"].get("procedure"):
            cible=g["ordre"]["cible"]
            if cible in q["gens"] and not AP.urgent(c,cible):
                urgences=INF.a_soigner(c,nom)
                if urgences and INF.priorite(c,urgences[0])==0:
                    o={"quoi":"soigner","cible":urgences[0],"reste":10,"auto_medical":True,"premiers_secours":True}
                    if BR.protege(c,nom):
                        if BR.intervention(c,nom,o):BR.partir_en_intervention(c,plan,nom,o)
                    else:g.update(ordre=o,chemin=[])
        if g["ordre"]:
            if _executer(c, plan, nom, g, evenements):
                g.update(ordre=g["file"].pop(0) if g["file"] else None, chemin=[])
            g.pop("besoin", None)
        elif BR.protege(c, nom) and BR.recu(c, nom):
            # Après une incapacité médicale, reprendre l'affectation autorisée
            # plutôt que retourner de sa propre initiative à l'horaire ordinaire.
            if not any(m["ordre"]["quoi"] == "poste" for m in g["messages"]) and canal(c, nom, plan)[1] is not None:
                try:
                    g.update(ordre=BR.ordre(c, plan, nom), chemin=[])
                except Interdit:
                    g["fait"] = "attend un poste accessible"
        elif not _besoin(c, plan, nom, g):
            _courant(c, plan, nom, g)
    if OB.etat(c)["feux"]:
        _incendie(c, plan, evenements)
    for g in q["gens"].values():
        g.pop("marche_deja", None)
    for service in INT.pas(c, debut, dt):
        if service.get("manques"):
            evenements.append(_evenement("repas", f"Repas de {service['creneau']} : {len(service['manques'])} personne(s) n'ont pas été servies.", pause=True))
    evenements += [_evenement("postes", t, pause=pause) for t, pause in BR.passer(c, dt)]
    from . import enfance as EN, familles as FAM
    enfants = FAM.presents(c)
    if enfants:
        EN.pas(c,plan,q["minute"],alerte=bool(BR.etat(c)))
    if enfants or (a_quai and getattr(c, "bord3d", None) is not None):
        B3._replacer_gens(c)
    from . import cameras as CAM
    for nom in q["gens"]:
        cap = SA.capacites(c, nom)
        if min(cap["conscience"], cap["cognition"]) > 0:
            CAM.observer_bord(c, nom)
    q["minute"] += dt
    evenements += [_evenement("radio", f"Réponse de {x['nom']} : {x['reponse']}", pause=True) for x in CO.recevoir(c)]
    if q["voyage"] and c.mission and q["voyage"].get("but") == "passage" and "passe" in (c.vie.get("solaire") or {}):
        evenements += _sur_place(c)
    if q["voyage"] and c.mission and B3.au_port(c) and not DT.accoster(c):
        evenements += _arriver(c)
        q = c.vie["quarts"]
    if q["minute"] >= JOUR:
        q["minute"] = 0
        evenements += _jour(c)
        q = c.vie["quarts"]
        plan = Plan(c)
        _accorder(c, plan)
    for nom in q["gens"]:
        INT.accorder_faim(c, nom)
    return plan, CAM.evenements_connus(c, evenements)


SEUILS = (30, 10, 3)     # jours d'air ou de vivres restants où l'on arrête le jeu


def _avertir(c):
    """Ce qui tuera l'équipage si personne n'agit arrête le jeu, une fois par palier, tant qu'il est encore temps."""
    from . import bord3d as B3
    if not c.mission or getattr(c, "bord3d", None) is None:
        return []
    q, sim, r = c.vie["quarts"], c.bord3d, []
    dits = q.setdefault("avertis", {})
    air = B3.autonomie_air(c)
    jours = "" if air is None else f" Au rythme actuel, l'air tient encore {_jours(air)}."
    for cle, texte, ici in (("reseau", "Le courant manque à bord : des machines sont délestées.", "Délestage du réseau" in sim.alertes),
                            ("recycleur", "Le recyclage de l'air est arrêté.", "Recycleur indisponible" in sim.alertes)):
        if ici and cle not in dits:
            dits[cle] = c.jour
            r.append(_evenement("alerte", texte + jours + " Cliquez la machine en panne sur le plan pour la faire réparer.", pause=True))
        elif not ici:
            dits.pop(cle, None)
    reste = max(1, c.mission["duree"] - c.mission["jours"])
    for cle, n, texte in (("air", air, "L'air s'épuise : il en reste pour {}, et la route en demande encore {}. Voyez le recycleur, les fuites, ou un vol plus court dans l'onglet Mission."),
                          ("vivres", VI.compte(c) / max(1, c.personnes() - c.vaisseau.somme("nourrit")), "Les vivres s'épuisent : il en reste pour {}, et la route en demande encore {}. Cherchez un vol plus court dans l'onglet Mission.")):
        palier = next((i for i in reversed(range(len(SEUILS))) if n is not None and n <= SEUILS[i]), None)
        if palier is None or n >= reste:
            dits.pop(cle, None)
        elif dits.get(cle, -1) < palier:
            dits[cle] = palier
            r.append(_evenement("alerte", texte.format(_jours(n), _jours(reste)), pause=True))
    eau = EAU.autonomie(c)
    palier = next((i for i in reversed(range(len(SEUILS))) if eau is not None and eau <= SEUILS[i]), None)
    if palier is None or eau >= reste:
        dits.pop("eau", None)
    elif dits.get("eau", -1) < palier:
        dits["eau"] = palier
        r.append(_evenement("alerte", f"L'eau s'épuise : il en reste pour {_jours(eau)}, et la route en demande encore {_jours(reste)}. Restreignez-la dans l'onglet Cale, et voyez le recycleur d'eau.", pause=True))
    marge = B3.marge_freinage(c)
    if marge is None or marge >= 1.3:
        dits.pop("ergols", None)
    else:
        palier = 1 if marge < 1 else 0
        if dits.get("ergols", -1) < palier:
            dits["ergols"] = palier
            r.append(_evenement("alerte", "Il ne reste plus assez d'ergols pour s'arrêter au port : le vaisseau passera au large." if palier else
                                "Les ergols baissent : il en reste à peine de quoi freiner. Le pilote n'accélère plus et le trajet s'allonge. Comparez avec vos vivres.", pause=True))
    return r


def _jours(n):
    return "moins d'un jour" if n < 1 else f"{int(n)} jour" + ("s" if n >= 2 else "")


def _arriver(c):
    """Le vaisseau est au port : on n'attend ni minuit, ni le nombre de jours prévu."""
    avant = len(c.journal)
    c._parvenir()
    if not c.mission:
        from . import bord3d as B3
        B3.renouveler_air(c)
    r = [_evenement("journal", t) for _, t in c.journal[avant:]]
    if c.mission and c.etape() and COM.titulaire_peut_agir(c):
        return r + [_evenement("decision", "On attend votre décision.", pause=True)]
    return r + ([] if c.mission else [_evenement("arrivee", f"Arrivée : {c.lieu}.", pause=True)])


def _sur_place(c):
    """Le vaisseau s'est arrêté à côté de ce qu'il allait voir : voir detours.py."""
    c.vie["solaire"].pop("passe")
    avant = len(c.journal)
    c._parvenir()
    r = [_evenement("journal", t) for _, t in c.journal[avant:]]
    if COM.titulaire_peut_agir(c):
        r.append(_evenement("decision", "Nous y sommes. On attend votre décision.", pause=True))
    return r


def _jour(c):
    """Minuit : le moteur de la carrière compte ce qui a été fait."""
    from . import allegeance as A, bord3d as B3, contenu as C

    q, avant, r = c.vie["quarts"], len(c.journal), []
    mission_avant, etape_avant = c.mission, c.etape()
    port = DT.port_amarrage(c)
    service_port = port in C.LIEUX and not A.refuse(c, port)
    hier, voyage, blesses = c.jour, q["voyage"], {n for n in c.equipage if INF.malade(c, n)}
    if c.mission:
        c._route(1, continu=True)
    if c.mission and voyage:
        voyage["jours"] -= 1
        DT.prevoir(c)
        if c.gronder(max(1, voyage["jours"]), voyage.get("but", "arrivee")):
            pass   # le trajet reprendra après votre décision
        elif voyage["jours"] <= 0:
            if voyage.get("but") == "passage" and "passage" in (c.vie.get("solaire") or {}):
                voyage["jours"] = 1   # on n'y est pas encore
            elif voyage.get("but") in ("route", "passage") or B3.peut_arriver(c) and not DT.amarre(c):  # une étape en route n'attend pas le port
                c._parvenir()
            else:
                voyage["jours"] = 1
                c.mission["duree"] += 1
                c.noter(f"Un jour de retard : {B3.dire_distance(c)}.")
    elif not mission_avant and service_port:
        c.passer(1)
    elif not mission_avant:
        c._un_jour()
        c._services_en_route()
    if c.jour > hier:
        q["faits"] = {}
        r += [_evenement("soin", t, n, c.vie["quarts"]["gens"].get(n), pause) for n, t, pause in INF.nuit(c, hier)]
        plan = Plan(c)
        r += [_evenement("objets", t, pause=pause) for t, pause in OB.nuit(c, plan)]
        if service_port:
            OB.ravitailler(c, plan)
            B3.renouveler_air(c)
    rappel = c.allegeance.pop("rappel", None)
    # Une alarme, même à minuit, sera traitée avec sa preuve par les échéances.
    alarme = c.vie.get("alarme_salve")
    r += [_evenement("journal", t) for _, t in c.journal[avant:] if t not in (rappel, alarme)]
    for n, p in c.equipage.items():
        if INF.malade(c, n) and n not in blesses:
            r.append(_evenement("blesse", f"{n} est blessé·e ou malade.", n, q["gens"].get(n), pause=True))
    if rappel:
        r.append(_evenement("alerte", rappel, pause=True))
    etape = c.etape()
    if etape and (c.mission is not mission_avant or etape is not etape_avant) and COM.titulaire_peut_agir(c):
        r.append(_evenement("decision", "On attend votre décision.", pause=True))
    elif voyage and not c.mission:
        r.append(_evenement("arrivee", f"Arrivée : {c.lieu}.", pause=True))
    return r
