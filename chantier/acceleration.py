"""Ce que les fortes accélérations font aux corps et au vaisseau. Jusqu'à un g, voir gravite.py.

Un profil résume un corps : base (g supportés quelques minutes, de 4 à 6), aide (ce que l'équipement multiplie), et ce que
les technologies repoussent. Un état dit où en est ce corps : u, part du chemin vers la perte de conscience (1 : inconscient,
4 : mort), et pire, le rang le plus grave atteint. À accélération égale, dix petits pas donnent le même état qu'un grand.
x : part de la réserve de ce corps qui est utilisée ; 0 à un g, 1 à son seuil.
"""
from math import inf

from objets import effort as E

from objets import configurations as CF

from . import contenu as C
from . import histoire as H
from . import infirmerie as INF
from . import personnel as P
from . import personnes as PE
from . import pesanteur as PS
from . import vie as V
from .spatial3d import DEBOUT

COURANT = 1.2           # siège couché, pantalon anti-g, masque à oxygène sous pression : tout équipage de l'époque en dispose
SECURITE = 0.8          # l'IA de bord s'arrête à cette part de la moyenne
BREF = 0.5 ** (1 / 0.35) * 3600  # secondes que l'on tient exactement au seuil
FOUDROYANT = 1.2        # à cette part, il ne reste que la réserve d'oxygène du cerveau
CONSCIENCE = 12.0       # secondes avant la perte de conscience, à FOUDROYANT
MINIMUM = 5.0
REVEIL, REPOS = 24.0, 300.0  # secondes pour regagner un point de u, inconscient puis éveillé
CUVE = 0.6
MEMOIRE = 28            # jours avant de perdre tout l'entraînement
MAXIMUM = 20            # g qu'un capitaine peut valider en plus

STADES = ("normal", "deplacement", "souffle", "paralysie", "inconscient", "embolie_pulmonaire", "embolie_cerebrale", "mort")
TEXTES = ("Rien à signaler.", "Se déplace avec peine.", "Respire difficilement.", "Ne peut plus bouger.", "A perdu connaissance.",
          "Embolie pulmonaire.", "Embolie cérébrale.", "Le cœur s'est arrêté.")
JOURS = {4: 1, 5: 20, 6: 60}    # repos après chaque stade

# Accélération, en g, à partir de laquelle une tuile d'acier cède. Du moins fixé au plus fixé.
LEGER, DEHORS, LOURD, MOTEUR = 8, 10, 12, 18
STRUCTURES = {"pont": 20, "porte": 22, "sas": 22, "cloison": 24, "chassis": 26, "coque": 30}


# --- Les corps ---------------------------------------------------------------------------
def entrainement(c, fiche):
    """De 0 à 1. Se gagne en poussant, se perd en quatre semaines."""
    n, jour = fiche.get("entraine_g", (0, 0))
    return max(0.0, n - (c.jour - jour) / MEMOIRE)


def constitution(c, nom, fiche):
    """g supportés quelques minutes sans équipement, de 4 à 6 : naissance, formation, monde d'enfance, âge, santé, entraînement."""
    f = PE.de(c, nom, fiche)
    n = 1.75 + f["constitution"] / 60 + PE.FORMATION_G[f["vol"]][1]  # la formation de pilote de chasse apporte 2 g, celle de vol spatial 3 g
    n -= 0 if H.origine(c.monde, nom) in ("ONU", "Vénus") else 0.6  # un corps qui a grandi sous une faible pesanteur
    n -= 0.02 * max(0, c.age(fiche) - 45)
    n = 1 + (n - 1) * (1 + PE.tenue_g(f) / 100) + 0.6 * entrainement(c, fiche)
    return min(6.0, max(4.0, n)) - PS.fonte(f)


def _immersion(c, mission=None):
    return CUVE * min(1, c.vaisseau.somme("immersion") / max(1, c.personnes(mission)))


def profil(c, nom, fiche, cuve=None):
    apport = lambda k: c.effet(k) + P.effet(fiche, k) / 100
    base = constitution(c, nom, fiche)
    if fiche.get("repos", 0) > c.jour:
        base = 1 + (base - 1) * 0.6
    cuve = _immersion(c) if cuve is None else cuve
    pilote = 1 + 0.06 * c.talent("navigation")  # l'officier prévient avant chaque poussée : chacun est sanglé, et respire comme il faut
    return {"nom": nom, "base": round(base, 3), "aide": pilote * COURANT * max(0.3, 1 + apport("endurance_g") + cuve) * max(0.3, 1 + apport("conscience_g")),
            **{k: max(0.3, 1 + apport(k + "_g")) for k in ("souffle", "vaisseaux", "mobilite")}}


def profils(c, mission=None):
    """Un profil par personne du bord, capitaine compris. À calculer une fois, puis à garder pendant la manœuvre."""
    cuve = _immersion(c, mission)
    return [profil(c, n, f, cuve) for n, f in [(c.capitaine["nom"], c.capitaine), *c.equipage.items()]]


def _reserve(heures):
    """La part de réserve que l'on peut utiliser pendant ce temps."""
    return min(1.0, 0.5 * max(heures, 1e-3) ** -0.35)


def seuil(p, heures=0.0):
    """g que cette personne supporte pendant ce temps avant de perdre conscience ou d'être à bout."""
    return p["aide"] * (1 + (p["base"] - 1) * _reserve(heures))


def _delai(x):
    """Secondes avant la perte de conscience."""
    if x <= 0:
        return inf
    if x <= 1:
        return BREF * x ** (-1 / 0.35)
    if x <= FOUDROYANT:
        return BREF * (CONSCIENCE / BREF) ** ((x - 1) / (FOUDROYANT - 1))
    return max(MINIMUM, CONSCIENCE * FOUDROYANT / x)


COUCHE = 3.0            # g : au-delà, même assis on ne travaille plus, il faut être allongé et sanglé
ASSIS = ("pilotage", "trajectoire", "radio", "mesures", "tir", "alertes")   # tâches qui se font sanglé à son poste
PALIERS = ((1.05, "on se déplace avec peine"), (DEBOUT, "plus personne ne se déplace, chacun reste assis ou couché"), (COUCHE, "tout le monde est allongé et sanglé"))


def marche(g, base=5.0):
    """Part de son allure que garde quelqu'un qui se déplace sous cette pesanteur : entière jusqu'à 1 g, nulle entre 2 et 3 g selon le corps (base, de 4 à 6)."""
    return max(0.0, min(1.0, 1 - (g - 1) / max(0.5, base / 2 - 1)))


def travail(g, tache, base=5.0):
    """Part du travail fait sous cette pesanteur. Assis à son poste, on tient jusqu'à COUCHE."""
    if tache not in ASSIS:
        return marche(g, base)
    return 1.0 if g <= DEBOUT else max(0.0, (COUCHE - g) / (COUCHE - DEBOUT))


def palier(g):
    """Combien de PALIERS cette pesanteur dépasse."""
    return sum(g > n for n, _ in PALIERS)


def subir(p, etat, g, secondes):
    """Le nouvel état de ce corps après ce temps. Ne change pas l'ancien."""
    u, pire = (etat["u"], etat["pire"]) if etat else (0.0, 0)
    if pire == 7:
        return {"u": u, "pire": 7}
    x = max(0.0, g / p["aide"] - 1) / (p["base"] - 1)
    but = 5 * x ** 1.2  # une poussée modérée épuise, sans tuer
    if u < but:
        u = min(but, u + secondes / _delai(x))
    else:
        if u > 1:
            passe = min(secondes, (u - max(1.0, but)) * REVEIL)
            u, secondes = u - passe / REVEIL, secondes - passe
        if u <= 1 + 1e-9:
            u = max(min(u, but), u - secondes / REPOS)
    return {"u": u, "pire": max(pire, _rang(p, u, g))}


def _rang(p, u, g):
    v = p["vaisseaux"]
    for rang, borne in ((7, 4 * v), (6, 3 * v), (5, 2 * v), (4, 1)):
        if u >= borne - 1e-9:
            return rang
    pese = g / p["mobilite"]
    haut = p["aide"] * p["base"]
    if pese > 0.8 * haut or u > 0.7:
        return 3
    if g / p["souffle"] > 0.55 * haut or u > 0.35 * p["souffle"]:
        return 2
    return 1 if pese > 1.3 else 0


def stade(p, etat, g):
    """{rang, nom, texte, capacite} en ce moment. capacite : de 0 (ne peut rien faire) à 1000."""
    etat = etat or {"u": 0.0, "pire": 0}
    rang = 7 if etat["pire"] == 7 else _rang(p, etat["u"], g)
    libre = 1 - max(0.0, g / p["mobilite"] - 1) / max(0.1, 0.8 * p["aide"] * p["base"] - 1)
    atteint = {5: 0.4, 6: 0.0}.get(etat["pire"], 1.0)  # une embolie ne passe pas avec la poussée
    capacite = 0 if rang >= 3 else round(1000 * max(0.0, min(1.0, libre)) * (1 - 0.5 * etat["u"]) * atteint)
    return {"rang": rang, "nom": STADES[rang], "texte": TEXTES[rang], "capacite": capacite}


# --- La limite de l'IA de bord -----------------------------------------------------------
def _tous(c, mission=None):
    passager = {"nom": "un passager", "base": 4.5, "aide": 1 + _immersion(c, mission) + c.effet("endurance_g"), "souffle": 1, "vaisseaux": 1, "mobilite": 1}
    return profils(c, mission) + [passager] * int((mission or {}).get("passagers", 0) or 0)


def limiteur(c, mission=None):
    """Fonction heures -> g que l'IA de bord accepte, avec ce que le capitaine a validé en plus."""
    corps, plus = _tous(c, mission), c.vie.get("g_valides", 0)
    fixe = SECURITE * sum(p["aide"] for p in corps) / len(corps)
    pente = SECURITE * sum(p["aide"] * (p["base"] - 1) for p in corps) / len(corps)
    return lambda heures: fixe + pente * _reserve(heures) + plus


def limite_ia(c, heures, mission=None):
    return limiteur(c, mission)(heures) - c.vie.get("g_valides", 0)


def permise(c, heures, mission=None):
    return limiteur(c, mission)(heures)


def en_danger(c, g, heures, mission=None):
    """[(nom, g supportés)] de qui ne tiendrait pas, du plus fragile au plus solide."""
    r = {p["nom"]: seuil(p, heures) for p in _tous(c, mission)}
    return sorted(((n, s) for n, s in r.items() if s < g), key=lambda x: (x[1], x[0]))


def valider(c, g):
    """Le capitaine autorise des g au-delà de la limite de l'IA, jusqu'à la prochaine arrivée."""
    if not 0 <= g <= MAXIMUM:
        raise ValueError(f"De 0 à {MAXIMUM} g en plus.")
    c.vie["g_valides"] = g
    c.noter(f"Vous autorisez {g} g au-delà de la limite de l'IA de bord." if g else "L'IA de bord reprend sa limite d'accélération.")


# --- Le vaisseau -------------------------------------------------------------------------
def tenue(v, tuile):
    """Accélération, en g, à partir de laquelle cette tuile s'abîme."""
    t = C.TUILES[tuile["type"]]
    if t["couche"] == "structure":
        n = STRUCTURES.get(tuile["type"], 20)
    elif t.get("poussee") or t.get("jet"):
        n = MOTEUR
    elif t["lieu"] == "exterieur":
        n = DEHORS
    else:
        n = LEGER if t["volume"] <= 0.2 else LOURD
    monture = max(1.0, CF.CONFIGURATIONS[tuile.get("config", "fixe")].charge / 4)  # un montage renforcé tient plus
    return n * monture * (0.7 + 0.6 * C.MATERIAUX[tuile["materiau"]]["resistance"] / 1000) * v.facteur(tuile["type"], "tenue_g")


def contraindre(c, g, secondes, essai=False):
    """{abimees, arrachees, rupture} après ce temps. abimees et arrachees : [(case, type)], du moins fixé au plus fixé.
    essai : dit ce qui arriverait, sans rien changer."""
    v, abimees, arrachees = c.vaisseau, [], []
    for case, t in list(v.tuiles()):
        if g <= LEGER * 0.5 and "contrainte" not in t:
            continue
        n, avant = tenue(v, t), t.get("contrainte", 0.0) if t["etat"] < 1000 else min(1.0, t.get("contrainte", 0.0))  # réparée, elle n'est plus fissurée
        apres, perte = E.subir_piece(avant, n, g, secondes)
        if perte:
            (arrachees if t["etat"] <= perte else abimees).append((n, case, t["type"]))
        if not essai:
            t["etat"] = max(0, t["etat"] - perte)
            t["contrainte"] = apres
            if not apres:
                del t["contrainte"]
    parties = {case for _, case, k in arrachees if C.TUILES[k]["couche"] == "structure"}
    deja = {(case, k) for _, case, k in arrachees}
    for case in parties:  # ce qui était posé dessus part avec
        e = v.cases[case]["equipement"]
        if e and (case, e["type"]) not in deja:
            arrachees.append((tenue(v, e), case, e["type"]))
            abimees = [a for a in abimees if a[1:] != (case, e["type"])]
    jour, avant = c.vie.get("arrachees", (c.jour, 0))
    avant = avant if jour == c.jour else 0
    total = avant + sum(bool(d["structure"]) for d in v.cases.values())
    perdues = avant + len(parties)
    if not essai and arrachees:
        for _, case, k in arrachees:
            d = v.cases[case]
            d[C.TUILES[k]["couche"]] = None
        for case in {a[1] for a in arrachees}:
            if not any(v.cases[case].values()):
                del v.cases[case]
        c.vie["arrachees"] = (c.jour, perdues)
        c.vie.setdefault("perdues", []).extend([*case, k] for _, case, k in arrachees)  # ce que l'on pourra remettre en place
    ordre = lambda l: [(case, k) for _, case, k in sorted(l)]
    return {"abimees": ordre(abimees), "arrachees": ordre(arrachees), "rupture": bool(perdues) and perdues * 3 >= total}


# --- Pendant un voyage -------------------------------------------------------------------
def consequences(c, avant, apres):
    """Ce que garde une personne d'une manœuvre, une fois par stade franchi. avant, apres : {nom: état}."""
    medecin = 2 if c.postes.get("medecin") else 1
    touches = []
    for nom, e in apres.items():
        rang, ancien = e["pire"], (avant.get(nom) or {"pire": 0})["pire"]
        if rang <= max(3, ancien):
            continue
        capitaine = nom == c.capitaine["nom"]
        if not capitaine and nom not in c.equipage:
            continue
        if rang == 7:
            c.mourir(nom, "le cœur n'a pas supporté l'accélération")
            continue
        c.noter(f"{nom} : {TEXTES[rang][0].lower() + TEXTES[rang][1:]}")
        from . import sante as SA
        corps = SA.corps(c, nom)
        if corps and not corps["decede"]:
            minute = corps["minute"]
            if rang == 4:
                corps["syncope_jusqua"] = max(corps.get("syncope_jusqua", 0), minute+5)
            elif rang == 5:
                if not any(m["type"] == "embolie_pulmonaire" and m["active"] for m in corps["maladies"]):
                    SA.maladie(c, nom, "embolie_pulmonaire", 450, minute, etiologie="acceleration")
            elif rang == 6:
                SA.avc_ischemique(c, nom, "moteur_gauche", 650, minute, origine="acceleration")
            SA.projeter_repos(c, nom)
        elif not capitaine:
            INF.marquer(c, nom, P.repos(c, nom, max(1, JOURS[rang] // medecin)))
        if not capitaine:
            touches.append(nom)
    touches = [n for n in touches if n in c.equipage]
    if touches and c.vie.get("g_valides"):  # le capitaine l'avait ordonné
        V._confiance(c, touches, -60)


def traverser(c, efforts):
    """Le bord subit ces accélérations. efforts : [(g, secondes)], dans l'ordre."""
    etats = c.vie.get("corps_g", {})
    if not etats and all(g <= 1 for g, _ in efforts):
        return
    neufs = {}
    for p in profils(c):
        e = etats.get(p["nom"])
        for g, s in efforts:
            e = subir(p, e, g, s)
        neufs[p["nom"]] = e
    dur = max((g for g, _ in efforts), default=0)
    if dur > 1.5:
        for f in (c.capitaine, *c.equipage.values()):
            f["entraine_g"] = (min(1.0, entrainement(c, f) + 0.1), c.jour)
    consequences(c, etats, neufs)
    c.vie["corps_g"] = {n: e for n, e in neufs.items() if e["u"] > 0 and e["pire"] < 7}
    for g, s in efforts:
        r = contraindre(c, g, s)
        if r["arrachees"]:
            c.noter(f"À {g:.0f} g, {len(r['arrachees'])} élément(s) du vaisseau s'arrachent, à commencer par : {C.TUILES[r['arrachees'][0][1]]['nom'].lower()}.")
        elif r["abimees"]:
            c.noter(f"À {g:.0f} g, la structure gémit : {len(r['abimees'])} élément(s) abîmé(s).")


# --- Temps continu : une seule exposition inscrite dans le registre --------------------------
def g_bord(c):
    from .spatial3d import norme, G
    sim = getattr(c, "bord3d", None)
    return norme(sim.vol.acceleration) / G if sim is not None else 0.0


def capacite_bord(c, nom):
    e = c.vie.get("corps_g", {}).get(nom)
    g = g_bord(c)
    if not e and g <= 1:
        return 1000
    return stade(profil(c, nom, PE.de(c, nom)), e, g)["capacite"]


def avancer_bord(c, secondes):
    """Exposition réelle, après un pas de mouvement accepté par le solveur.

    La fatigue sous g et les lésions restent dans la carrière. Le résultat ne
    dépend pas de la présence d'un calcul tactique. La structure ne subit la
    contrainte qu'ici en temps continu (le plan de route ne la rejoue pas).
    """
    g = g_bord(c)
    avant = c.vie.get("corps_g", {})
    if avant or g > 1:
        neufs = {p["nom"]: subir(p, avant.get(p["nom"]), g, secondes) for p in profils(c)}
        from . import sante as SA
        for nom, e in neufs.items():
            if e["pire"] == 7 and (avant.get(nom) or {}).get("pire", 0) < 7:
                SA.declarer_deces(c, nom, "le cœur n'a pas supporté l'accélération")
                SA.corps(c, nom)["carriere"] = True
        consequences(c, avant, neufs)
        c.vie["corps_g"] = {n: e for n, e in neufs.items() if e["u"] > 0 and e["pire"] < 7}
        if g > 1.5:
            for f in (c.capitaine, *c.equipage.values()):
                f["entraine_g"] = (min(1.0, entrainement(c, f) + 0.1 * secondes / 86400), c.jour)
    # La protection du bord s'applique aussi en croisière, pas uniquement
    # lors d'un relevé tactique. Une perte de connaissance révoque le dépassement.
    if c.vie.get("g_valides") and VueAcceleration(c).capitaine_absent():
        valider(c, 0)
    if g > LEGER * .5 or any("contrainte" in t for _, t in c.vaisseau.tuiles()):
        r = contraindre(c, g, secondes)
        if r["arrachees"]:
            c.noter(f"Sous {g:.1f} g, {len(r['arrachees'])} élément(s) du vaisseau s'arrachent.")
        if r["arrachees"] or r["abimees"]:
            from . import bord3d as B3
            B3.actualiser(c)
    else:
        r = {"abimees": [], "arrachees": [], "rupture": False}
    return r


class VueAcceleration:
    """Interface sans état corporel, utilisée par les ordres et les instruments."""
    def __init__(self, c):
        self.c = c

    @property
    def g(self):
        return g_bord(self.c)

    @property
    def corps(self):
        return {p["nom"]: p for p in profils(self.c)}

    @property
    def stades(self):
        return {n: stade(p, self.c.vie.get("corps_g", {}).get(n), self.g) for n, p in self.corps.items()}

    @property
    def limite(self):
        return limite_ia(self.c, 1)

    @property
    def plus(self):
        return self.c.vie.get("g_valides", 0)

    @property
    def permise(self):
        from .spatial3d import G
        return (self.limite + self.plus) * G

    def capitaine_absent(self):
        from . import sante as SA
        nom = self.c.capitaine["nom"]
        return SA.capacites(self.c, nom)["conscience"] == 0 or capacite_bord(self.c, nom) == 0

    def capacite(self, nom):
        return capacite_bord(self.c, nom)

    def valider(self, g):
        if isinstance(g, bool) or not isinstance(g, int) or not 0 <= g <= MAXIMUM:
            raise ValueError(f"De 0 à {MAXIMUM} g en plus.")
        if g > self.plus + 1:
            raise ValueError("Un g de plus à la fois : chacun demande votre accord.")
        if g != self.plus:
            valider(self.c, g)

    def risque(self, g):
        r = contraindre(self.c, g, 60, essai=True)
        noms = lambda l: list(dict.fromkeys(C.TUILES[k]["nom"] for _, k in l))
        return {"g": round(g, 1), "gens": [{"nom": n, "tient": round(s, 1)} for n, s in en_danger(self.c, g, 1)],
                "abime": noms(r["abimees"]), "arrache": noms(r["arrachees"]), "rupture": r["rupture"]}

    def vue(self, moteur):
        from .spatial3d import G
        limite = self.limite
        return {"g": round(self.g, 2), "limite": round(limite, 1), "plus": self.plus, "moteur": round(moteur / G, 2),
                "maximum": MAXIMUM, "absent": self.capitaine_absent(),
                "prochain": self.risque(limite + self.plus + 1) if moteur / G > limite + self.plus and self.plus < MAXIMUM else None,
                "gens": [{"nom": n, "rang": s["rang"], "texte": s["texte"]} for n, s in sorted(self.stades.items(), key=lambda x: -x[1]["rang"]) if s["rang"]]}

    def solder(self):
        # Il n'y a pas de bilan corporel différé à appliquer à la fermeture.
        return []
