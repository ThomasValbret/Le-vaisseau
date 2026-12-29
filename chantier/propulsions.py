"""Ce qui pousse un vaisseau, et les façons de s'en servir.

Chaque moteur a cinq caractéristiques, lues dans C.TUILES : la poussée, la vitesse d'éjection (plus elle est haute, moins il brûle),
la durée d'une poussée, le temps pour allumer ou couper, et le carburant. Les pleins pèsent, et le vaisseau les traîne.
Technologies et réglages de l'équipage changent chacune. Une allure dit quand on pousse et quand on dérive.
Le reste est de la mécanique : on accélère, on dérive peut-être, on se retourne, on freine.
La limite vient des corps, voir acceleration.py. Sans équipage, seule la structure compte.

d : distance (m) ; a : accélération ressentie à bord (m/s2) ; phi : part du temps passée moteurs coupés.
Rien ne dépasse la lumière : pousser plus longtemps rapproche de c sans l'atteindre, et le temps du bord ralentit.
"""
from math import asinh, ceil, exp, inf, log, sinh, sqrt

from societe import arsenal as AR
from societe import sillages as SI
from societe import orbites as O
from societe.catalogue import FACTION

from . import acceleration as AC
from . import contenu as C
from . import deux_temps as DX
from . import evasion as EV
from . import longues as LG
from . import flotte as F
from . import histoire as H
from . import infirmerie as INF
from . import machines as M
from . import personnel as P
from . import personnes as PE
from . import parois as PA
from . import procedes as PCD
from . import puits as PU
from . import transferts as TF
from . import versions as V
from .spatial3d import norme
from .vaisseau import SEUIL_MARCHE, Interdit

G = 9.80665
UA = 1.496e11
JOUR = 86400
LUMIERE = 299792458.0
STRUCTURE = 30 * G      # ce que supporte une coque sans personne dedans
PROSCRIT = 15           # relations perdues, auprès de chaque gouvernement concerné, pour un vol à explosions là où une loi le proscrit
MARGE = 0.9             # part du carburant que l'allure « reserves » accepte de brûler

ALLURES = {
    "continue": {"nom": "Poussée continue", "phi": 0, "texte": "Accélérer la moitié du trajet, freiner l'autre."},
    "derive": {"nom": "Demi-dérive", "phi": 0.5, "texte": "Moteurs coupés la moitié du temps."},
    "longue_derive": {"nom": "Longue dérive", "phi": 0.9, "texte": "Un élan, un long silence, un freinage."},
    "rapide": {"nom": "Plein débit", "phi": None, "texte": "À puissance égale, jeter plus d'ergols moins vite : on pousse plus fort et l'on arrive bien plus tôt, réservoirs presque vides."},
    "reserves": {"nom": "Selon les réserves", "phi": None, "texte": "Brûler presque tout le carburant, dériver le reste du temps."},
    "voile_frein": {"nom": "Freinage à la voile magnétique", "phi": 0.5, "brule": 0.5, "exige": "voile_magnetique", "texte": "Accélérer, dériver, puis freiner sur le vent solaire sans ergols."},
    "relais": {"nom": "Freinage à la fusion", "phi": 0, "exige": "moteur", "texte": "Un émetteur vous lance, vos propres moteurs vous arrêtent."},
    "etapes": {"nom": "Par les étapes, au plus sobre", "phi": None, "texte": "La route établie par les étapes que vous avez ordonnées, la moins gourmande."},
    "etapes_vite": {"nom": "Par les étapes, au plus vite", "phi": None, "texte": "La route établie par les étapes que vous avez ordonnées, la plus courte."},
    "survol": {"nom": "Survol sans freinage", "phi": 0, "texte": "Accélérer jusqu'au bout et passer sans s'arrêter. Sondes et drones seulement."},
}
THERMIQUE = ("rapide", "continue", "derive", "longue_derive", "reserves", "voile_frein", "survol")
BREF = ("continue", "reserves", "voile_frein", "survol")  # poussée trop forte et trop courte pour choisir sa dérive

LASERS = ("Terre", "Lune", "Vénus", "Mars")
# tuiles : ce qui la porte, avec ses caractéristiques. ports : là où un émetteur peut la pousser, donc aussi l'arrêter. soleil : la poussée baisse avec l'éloignement.
# sale : crédits relationnels perdus au départ. frein : elle porte déjà le champ qui freine sur le vent solaire. titre : régime d'armes politiques exigé.
# route : la seule liaison préparée d'avance. appoint : peut donner un élan au départ, en plus du moteur principal.
PROPULSIONS = {
    "fusion": {"nom": "Fusion continue", "tuiles": ("moteur", "moteur_plasma"), "allures": THERMIQUE},
    "chimique": {"nom": "Chimique liquide", "tuiles": ("moteur_chimique",), "allures": BREF, "appoint": True},
    "nucleaire": {"nom": "Nucléaire thermique", "tuiles": ("moteur_nucleaire",), "allures": BREF, "sale": 2, "appoint": True},
    "solide": {"nom": "Poudre", "tuiles": ("propulseur_solide",), "allures": (), "appoint": True},
    "hall": {"nom": "Effet Hall", "tuiles": ("moteur_hall",), "allures": THERMIQUE},
    "magnetoplasma": {"nom": "Magnétoplasma", "tuiles": ("moteur_magnetoplasma",), "allures": THERMIQUE},
    "ionique": {"nom": "Ionique", "tuiles": ("moteur_ionique",), "allures": THERMIQUE},
    "fragments": {"nom": "Fragments de fission", "tuiles": ("moteur_fragments",), "allures": THERMIQUE, "sale": 3},
    "voile_solaire": {"nom": "Voile solaire", "tuiles": ("voile_solaire",), "allures": ("continue", "survol"), "soleil": True},
    "voile_laser": {"nom": "Voile laser", "tuiles": ("voile_laser",), "allures": ("continue", "derive", "voile_frein", "relais", "survol"), "ports": LASERS},
    "pulsee": {"nom": "Fusion pulsée", "tuiles": ("moteur_pulse",), "allures": THERMIQUE},
    "sel": {"nom": "Eau salée nucléaire", "tuiles": ("moteur_sel",), "allures": ("rapide", "continue", "derive", "reserves"), "sale": 5},
    "explosions": {"nom": "Explosions extérieures", "tuiles": ("plateau_impulsion",), "allures": ("continue", "derive", "reserves"), "sale": 6, "charge": "plateau_impulsion", "appoint": True},
    "voile_fragments": {"nom": "Voile à fragments de fission", "tuiles": ("voile_fragments",), "allures": ("continue", "longue_derive")},
    "photons": {"nom": "Laser à photons recyclés", "tuiles": ("miroir_photons",), "allures": ("continue", "relais"), "ports": LASERS},
    "faisceau": {"nom": "Voile magnétique poussée par faisceau", "tuiles": ("magnetovoile",), "allures": ("relais", "voile_frein"), "ports": LASERS, "frein": True},
    "projectiles": {"nom": "Chapelet de projectiles", "tuiles": ("anneau_projectiles",), "allures": ("relais", "voile_frein"), "ports": ("Lune", "Mars"), "frein": True},
    "piste": {"nom": "Piste d'ergols", "tuiles": ("ramasseur",), "allures": ("derive", "longue_derive"), "route": ("Terre", "Mars")},
    "photonique": {"nom": "Fusée photonique", "tuiles": ("miroir_annihilation",), "allures": ("continue", "derive"), "sale": 4},
    "antimatiere": {"nom": "Antimatière", "tuiles": ("moteur_antimatiere",), "allures": THERMIQUE},
}


def _declarer_familles():
    """La famille est une propriété de fiche. Le nom de tuile reste celui du catalogue historique."""
    for nom, fiche in PROPULSIONS.items():
        for tuile in fiche["tuiles"]:
            if tuile in C.TUILES:
                C.TUILES[tuile]["famille"] = nom


_declarer_familles()


def _famille(tuile):
    fiche = C.TUILES.get(tuile["type"]) or {}
    return tuile.get("famille") or fiche.get("famille")


# Trop fortes, trop lourdes ou trop lentes à prendre pour un vaisseau qui revient au port : (technologie, m/s2, allures, pourquoi).
SANS_PORT = {
    "micro_ondes": ("voile_micro_ondes", 250 * G, ("survol",), "des centaines de g : des sondes, jamais personne"),
    "collecteur": ("collecteur_interstellaire", 0.3, ("longue_derive", "voile_frein"), "ne prend qu'au-delà de 3 % de la vitesse de la lumière"),
    "trou_noir": ("moteur_trou_noir", 0.5, ("continue",), "une masse de montagne qui ne s'éteint pas : aucun port n'en veut"),
}
CARBURANTS = {"fusion": "de deutérium", "liquide": "de méthane et d'oxygène", "hydrogene": "d'hydrogène", "gaz": "de gaz rares"}
# Ce que les mécaniciens peuvent changer à quai, sans technologie : on ne gagne jamais d'un côté sans perdre de l'autre. En %.
REGLAGES = {
    "standard": {},
    "poussee": {"poussee": 12, "ejection": -10, "duree": -10},
    "economie": {"poussee": -10, "ejection": 10},
    "endurance": {"poussee": -6, "duree": 35},
    "nerveux": {"allumage": -40, "duree": -15, "ejection": -4},
}
TECHNIQUE = 600     # il faut quelqu'un qui sache faire
SOLEIL = {"Vénus": 0.72, "Terre": 1, "Lune": 1, "Mars": 1.52, "Ceinture": 2.7}  # en unités astronomiques


# --- Le corps ----------------------------------------------------------------------------
def endurance(heures):
    """Accélération, en g, qu'un corps ordinaire et allongé supporte pendant ce temps. Au-delà de dix jours, on ne fait guère mieux qu'un g."""
    return min(6, 1 + 2.5 * max(heures, 1e-3) ** -0.35)


def fragile(c):
    """(nom, g supportés pendant une heure) de qui tiendra le moins."""
    return min(((p["nom"], AC.seuil(p, 1)) for p in AC.profils(c)), key=lambda x: (x[1], x[0]))


def limite(c, mission=None):
    """Fonction heures -> m/s2 : ce que l'IA de bord accepte pour ce bord et ses passagers, plus ce que le capitaine a validé."""
    en_g = AC.limiteur(c, mission)
    return lambda heures: G * en_g(heures)


# --- Un tronçon --------------------------------------------------------------------------
def _elan(a, t):
    """(distance, vitesse, temps du bord) après avoir poussé t secondes, vu du Système solaire."""
    u = a * t / LUMIERE
    return a * t * t / (1 + sqrt(1 + u * u)), a * t / sqrt(1 + u * u), LUMIERE / a * asinh(u)


def _duree(d, a, phi, bouts):
    """Temps total pour parcourir d. bouts : 2 si l'on freine, 1 sinon."""
    bas, haut = 0.0, 2 * sqrt(2 * d / (a * (1 - phi))) + 2 * d / LUMIERE / (1 - phi)
    for _ in range(60):
        t = (bas + haut) / 2
        x, v, _tau = _elan(a, t * (1 - phi) / bouts)
        bas, haut = (t, haut) if bouts * x + v * t * phi < d else (bas, t)
    return haut


def voler(d, a, allure, ejection=0.0, masse=1.0, carburant=inf, tolere=None, frein=(0.0, 0.0), duree=inf):
    """Le vol sur d mètres : jours, jours_bord, carburant (t), derive, acceleration, vitesse (part de celle de la lumière), poussee (heures d'affilée), dv (m/s).
    ejection : m/s, 0 si le moteur ne brûle rien. masse, carburant : en tonnes. tolere : heures -> m/s2, ou None sans équipage.
    frein : (accélération, éjection) des moteurs qui prennent le relais pour freiner. duree : heures de poussée d'affilée. None si le vol est impossible."""
    x = ALLURES[allure]
    if a <= 0 or allure == "survol" and tolere or allure == "relais" and frein[0] <= 0:
        return None
    tolere, pleine, bouts = tolere or (lambda heures: STRUCTURE), a, 1 if allure == "survol" else 2
    a = min(a, tolere(1e-3))
    for _ in range(12):  # plus on pousse longtemps, moins on supporte : la durée et la limite se répondent
        phi = x["phi"]
        if allure == "relais":
            inverse = 1 / a + 1 / frein[0]
            gamma = 1 + d / (LUMIERE ** 2 * inverse)
            v = sqrt(1 - 1 / gamma ** 2)
            pousse, t = gamma * v * LUMIERE / a, gamma * v * LUMIERE * inverse
            dv = asinh(gamma * v) * LUMIERE
            tau, jet = dv * inverse, frein[1]
        else:
            if phi is None:
                tau = duree * 3600
                if ejection:  # ce que l'on peut brûler à chaque bout
                    tau = min(tau, ejection * log(masse / max(1e-9, masse - min(carburant, 0.95 * masse))) / a / 2)
                if tau <= 0:
                    return None
                pousse = LUMIERE / a * sinh(min(50, a * tau / LUMIERE))
                loin, v, _tau = _elan(a, pousse)
                phi = 0 if 2 * loin >= d else (d - 2 * loin) / v / ((d - 2 * loin) / v + 2 * pousse)
            t = _duree(d, a, phi, bouts)
            pousse = t * (1 - phi) / bouts
            _x, v, tau = _elan(a, pousse)
            v /= LUMIERE
            dv, jet = bouts * a * tau * x.get("brule", 1), ejection
            tau = bouts * tau + t * phi * sqrt(1 - v * v)
        borne = min(pleine, tolere(pousse / 3600))
        if abs(borne - a) < 1e-3 * a:
            break
        a = borne if borne < a else (a + borne) / 2
    return {"jours": t / JOUR, "jours_bord": tau / JOUR, "carburant": masse * (1 - exp(-dv / jet)) if jet else 0.0, "derive": phi, "acceleration": a, "vitesse": v, "poussee": pousse / 3600, "dv": dv}


# Vitesse à gagner pour quitter l'orbite du port, et à perdre pour s'y poser, en km/s. Une faible poussée met des jours à en sortir en spirale.
ORBITES = {"Terre": 3.1, "Lune": 1.0, "Vénus": 4.0, "Mars": 1.5, "Ceinture": 0.1}
PROCHE = 0.0026    # ua : la plus courte route, d'une orbite à l'autre
MILIEU = 0.03      # part de la vitesse de la lumière au-delà de laquelle le milieu interstellaire freine vraiment
PORTEE = 1.0       # ua : au-delà, le faisceau d'un émetteur s'étale trop
JEU = 1.25         # le plan est arrondi au jour, et un bon navigateur gagne un peu : on ne crie pas au danger pour si peu
ACCOSTAGE = 4      # heures de manœuvres, à chaque bout


def manoeuvre(lieu, a):
    """Jours pour quitter ce port ou s'y amarrer, avec cette accélération (m/s2)."""
    return (ORBITES.get(lieu, 0.1) * 1000 / max(a, 1e-6) / 3600 + ACCOSTAGE) / 24


def _troncon(ua, jours, derive, a, sortie, entree):
    """Un trajet d'un port à l'autre, en morceaux. Les vitesses, en km/s, sont celles qui font la distance dans ce temps."""
    vol = max(0.0, jours - sortie - entree)
    demi = vol * (1 - derive) / 2
    v = ua * UA / 1000 / JOUR / max(1e-9, demi + vol * derive)
    r = [("départ d'orbite", sortie, a, 0, 0), ("accélération", demi, a, 0, v), ("dérive", vol * derive, 0.0, v, v), ("freinage", demi, a, v, 0), ("mise en orbite", entree, a, 0, 0)]
    return {"ua": ua, "phases": [{"nom": n, "jours": j, "acceleration": x, "de": v0, "a": v1} for n, j, x, v0, v1 in r if j > 1e-9]}


def _etirer(vol, jours):
    """Les mêmes tronçons, pour qu'ils durent exactement tant de jours. La distance ne change pas."""
    k = jours / sum(p["jours"] for t in vol for p in t["phases"])
    return [{**t, "phases": [{**p, "jours": p["jours"] * k, "de": p["de"] / k, "a": p["a"] / k} for p in t["phases"]]} for t in vol]


def phases(plan):
    """Le voyage en morceaux : [{nom, jours, acceleration (m/s2), de, a (km/s), troncon}]. Leur somme fait la durée du plan."""
    return [{**p, "troncon": i} for i, t in enumerate(plan["vol"]) for p in t["phases"]]


def situer(plan, jours):
    """Où en est le vol après tant de jours : {troncon, phase, acceleration, vitesse (km/s), fait (part du tronçon, de 0 à 1), reste (ua), effort (part des poussées déjà faites)}."""
    r, faits, efforts, total, avant = None, 0.0, 0.0, 0.0, 0
    for p in phases(plan):
        total += abs(p["a"] - p["de"])
        if r and r[2]:
            continue
        if p["troncon"] != avant:
            faits, avant = 0.0, p["troncon"]
        dedans = min(p["jours"], jours)
        v = p["de"] + (p["a"] - p["de"]) * dedans / p["jours"]
        faits += (p["de"] + v) / 2 * dedans * JOUR * 1000 / UA
        efforts += abs(v - p["de"])
        jours -= dedans
        r = p, v, dedans < p["jours"]  # la dernière phase reste, une fois arrivé
    ua = plan["vol"][r[0]["troncon"]]["ua"]
    return {"troncon": r[0]["troncon"], "phase": r[0]["nom"], "acceleration": r[0]["acceleration"], "vitesse": r[1], "fait": min(1.0, faits / ua), "reste": max(0.0, ua - faits), "effort": efforts / total if total else 0.0}


def phase(plan, f):
    """(phase, accélération ressentie) à la fraction f, de 0 à 1, du voyage."""
    if plan["allure"] == "survol":
        return "accélération", plan["acceleration"]
    if "vol" not in plan:  # un seul tronçon sorti de voler(), sans ports
        plan = {**plan, "vol": [_troncon(1, plan["jours"], plan["derive"], plan["acceleration"], 0, 0)]}
    x = situer(plan, f * plan["jours"])
    return {"départ d'orbite": "accélération", "mise en orbite": "freinage"}.get(x["phase"], x["phase"]), x["acceleration"]


# --- Un voyage ---------------------------------------------------------------------------
def _tuiles(vaisseau, moteur):
    return [t["type"] for _, t in vaisseau.tuiles() if t["etat"] >= SEUIL_MARCHE and (_famille(t) == moteur or t["type"] in PROPULSIONS[moteur]["tuiles"])]


def moteurs(vaisseau):
    """Les propulsions montées et en état de marche."""
    la = {_famille(t) or t["type"] for _, t in vaisseau.tuiles() if t["etat"] >= SEUIL_MARCHE}
    types = {t["type"] for _, t in vaisseau.tuiles() if t["etat"] >= SEUIL_MARCHE}
    return [k for k, x in PROPULSIONS.items() if k in la or types & set(x["tuiles"])]


def gamme(y):
    """[(fois sa poussée, fois son éjection)] : ce qu'un moteur sait donner en poussant plus fort que sa fiche, avec les mêmes ergols.
    D'un régime au suivant, on passe sans à-coup. y : ce que rend caracteristiques."""
    r = [(1.0, 1.0)]
    for x in sorted(y.get("regimes") or (), key=lambda x: x["poussee"]):
        plus, jet = x["poussee"] / y["poussee"], x["ejection"] / y["ejection"] if y["ejection"] else 0.0
        if x["carburant"] == y["carburant"] and x["duree"] >= y["duree"] and plus > r[-1][0] * 1.001 and jet > 0:
            r.append((plus, jet))
    return tuple(r)


def usages(y):
    """[y, ...] : le même moteur, tel qu'il pousse avec chacun des ergols qu'il accepte. Le premier est celui de sa fiche.
    « usage » : (fois la poussée de la fiche, fois son éjection, ergol), ce que le bord règle dans le moteur."""
    r, vus = [y], {y["carburant"]}
    for x in y.get("regimes") or ():
        if x["carburant"] and x["carburant"] not in vus and y["poussee"] and y["ejection"]:
            vus.add(x["carburant"])
            r.append({**y, **{q: x[q] for q in ("poussee", "ejection", "duree", "carburant", "tonnes")}, "nom": x["nom"], "usage": (x["poussee"] / y["poussee"], x["ejection"] / y["ejection"], x["carburant"])})
    return r


def usage_du_vol(c, plan):
    """caracteristiques() du moteur de ce plan, avec l'ergol qu'il a choisi."""
    y = caracteristiques(c, plan["moteur"])
    return next((x for x in usages(y) if plan.get("usage") and x["carburant"] == plan["usage"][2]), y)


def _au_reglage(plan, y):
    """Le débit d'un plan se compte par rapport à la fiche : c'est ce que lit le bord."""
    if y.get("usage"):
        plan |= {"debit": round(plan.get("debit", 1) * y["usage"][0], 5), "jet": round(plan.get("jet", 1) * y["usage"][1], 5), "usage": y["usage"], "regime": y["nom"]}
    return plan


def _meilleurs(tous):
    """Un seul plan par moteur et par allure : l'ergol qui permet le voyage, et le plus court s'il y en a deux."""
    r = {}
    for p in tous:
        cle, note = (p["moteur"], p["allure"]), (p["refus"] is not None, p["jours"] or inf)
        if cle not in r or note < r[cle][0]:
            r[cle] = note, p
    return [p for _, p in r.values()]


def jet(regimes, k):
    """La vitesse d'éjection, rapportée à la fiche, quand on pousse k fois plus fort."""
    for (k0, j0), (k1, j1) in zip(regimes, regimes[1:]):
        if k <= k1:
            return j0 * (j1 / j0) ** (log(k / k0) / log(k1 / k0))
    return regimes[-1][1]


def debit_max(c, moteur):
    """Combien de fois sa poussée ce moteur sait donner en jetant plus d'ergols moins vite."""
    y = caracteristiques(c, moteur)
    return gamme(y)[-1][0] if y["poussee"] else 1.0


def caracteristiques(c, moteur, combat=False):
    """Ce que vaut une propulsion à bord, technologies, réglage, énergie, équipe, usure et agencement compris :
    poussee (kN), freinage (kN sans se retourner), ejection (km/s), duree (h), allumage (min), carburant, tonnes, energie et tenue (de 0 à 1). combat : les armes se servent d'abord en énergie."""
    v, regle = c.vaisseau, REGLAGES[c.reglages.get(moteur, "standard")]
    actifs = _tuiles(v, moteur)

    def lire(t, champ, defaut=0):
        return max(0, C.TUILES[t].get(champ, defaut) * v.facteur(t, champ) * (1 + regle.get(champ, 0) / 100))
    kn = {t: lire(t, "poussee", C.TUILES[t].get("jet", 0)) for t in set(actifs)}
    types, montes = set(actifs), M.montes(v, set(actifs))
    courant, tenue = M.alimentation(v, types, combat), M.tenue(c, types)
    force = courant * (0.85 + 0.15 * tenue)
    vers = {"proue": [], "poupe": []}
    for p, t, ou in montes:
        vers["proue" if ou == "proue" else "poupe"].append((p, kn[t["type"]] * (0.5 + t["etat"] / 2000)))
    total, avant = (sum(n for _, n in vers[k]) * M.equilibre(v, vers[k]) * force for k in ("poupe", "proue"))
    if not vers["poupe"] and montes:  # tout est à la proue : on vole à reculons
        total, avant = avant, 0.0
    if M.avancee(v, "inversion"):  # le champ renvoie le jet vers l'avant
        avant = max(avant, total)
    moyenne = sum(kn[t] for t in actifs)
    debit = sum(kn[t] / lire(t, "ejection") for t in actifs if C.TUILES[t].get("ejection"))
    carburant = next((C.TUILES[t].get("carburant") for t in actifs), None)
    x = {"poussee": total, "freinage": avant, "energie": courant, "tenue": tenue, "ejection": moyenne / debit * (0.8 + 0.2 * tenue) if debit else 0.0, "duree": min((lire(t, "duree") for t in actifs), default=0), "allumage": max((lire(t, "allumage") for t in actifs), default=0) * (2 - tenue) * (0 if M.avancee(v, "relais_direct") else 0.5 if v.nombre("condensateurs") else 1),
         "carburant": carburant, "tonnes": v.carburants().get(carburant, 0.0) if carburant else 0.0}
    # « regimes » : les autres façons de se servir du même moteur, la première étant celle-ci. « masse » : ce qu'il pèse, installé.
    return x | {"regimes": PCD.regimes_du_bord(c, actifs, x), "masse": sum(v.masse_tuile(t) for _, t in v.tuiles() if t["type"] in types)}


def masse(c):
    """Tonnes au départ, pleins faits. Même lecture que le chantier, le vol 3D et le combat."""
    return PA.masse_carriere_t(c)


def regler(c, moteur, reglage):
    """Deux jours de clé et de mesures, à quai."""
    c._a_quai()
    if moteur not in moteurs(c.vaisseau) or reglage not in REGLAGES:
        raise Interdit("Exemple : regler fusion economie. Réglages : " + ", ".join(REGLAGES) + ".")
    if not any(p["technique"] >= TECHNIQUE and p["specialite"] == "machines" for p in c.equipage.values()):
        raise Interdit(f"Personne à bord ne sait le faire : il faut quelqu'un des machines à {TECHNIQUE // 10} % sur un chantier.")
    c.reglages[moteur] = reglage
    c.passer(2)


def elan(c, appoint, tolere):
    """(vitesse gagnée en m/s, tonnes brûlées) par une propulsion d'appoint au départ."""
    x, m = caracteristiques(c, appoint), masse(c)
    if not x["poussee"] or not x["tonnes"]:
        return 0.0, 0.0
    a = min(x["poussee"] / m, tolere(x["duree"]))
    dv = min(x["ejection"] * 1000 * log(m / (m - x["tonnes"])), a * x["duree"] * 3600)
    return dv, m * (1 - exp(-dv / x["ejection"] / 1000))


def _accelere(p, c, appoint, tolere):
    """Le même vol, lancé par un appoint : on part avec de la vitesse, et l'on ne freine que ce qu'il faut."""
    dv, tonnes = elan(c, appoint, tolere)
    v = p["vitesse"] * LUMIERE
    v0 = min(dv, sqrt(2) * v)
    part = 1 - p["premier"] * (1 - (2 * sqrt(v * v + v0 * v0 / 2) - v0) / (2 * v))
    brule, sorte = {k: round(n * part, 1) for k, n in p["tonnes"].items()}, caracteristiques(c, appoint)["carburant"]
    return {**p, "jours": max(1, round(p["jours"] * part)), "jours_bord": max(1, round(p["jours_bord"] * part)), "tonnes": brule | {sorte: round(tonnes, 1)}, "appoint": appoint, "vol": _etirer(p["vol"], max(1, round(p["jours"] * part)))}


def _panne(c, moteur):
    """Pourquoi un moteur monté ne pousse pas."""
    types = set(_tuiles(c.vaisseau, moteur))
    petit = PCD.trop_petit(c.vaisseau, types)
    if petit:
        return petit
    manque = next((C.TUILES[t]["chambre"] for t in sorted(types) if C.TUILES[t].get("chambre") and not c.vaisseau.nombre(C.TUILES[t]["chambre"])), None)
    return f"il faut : {C.TUILES[manque]['nom'].lower()}" if manque else "l'énergie manque" if not M.alimentation(c.vaisseau, types) else "la tuyère est bouchée"


def titre_exige(c, x):
    """Le régime d'armes dont relèvent les charges que cette propulsion fait exploser, ou None : une charge chimique n'en demande aucun."""
    return V.TITRES.get(PCD.choix(c.vaisseau, x["charge"])["charge"]) if "charge" in x else None


def infraction(c, mission, moteur, appoint=None, trajet=None):
    """Les zones où une loi proscrit ce vol, et que l'on traverserait quand même : [] si tout est permis. Un appoint ne sert qu'au départ.
    trajet : [(jour, place en mètres autour du Soleil), ...] pour une route par étapes ; sinon, les deux ports de la mission. En mots : SI.dire(zones)."""
    s, martien = c.societe, c.allegeance.get("camp") == "Mars"
    if "orgs" not in s:
        return []
    de, vers = mission.get("de", c.lieu), mission.get("vers", c.lieu)
    r = []
    for k, lieux in ((moteur, (de, vers)), (appoint, (de,))):
        if k and titre_exige(c, PROPULSIONS[k]):
            r += [z for z in SI.proscrites(s, lieux, martien, trajet if k == moteur else None) if z not in r]
    return r


def trajet(c, mission, p):
    """[(jour, place en m)] d'une route par étapes, comptée d'aujourd'hui, pour infraction. None pour une route droite."""
    if not p.get("etapes") or not p["jours"]:
        return None
    from .bord3d import _port
    ici = (c.vie.get("solaire") or {}).get("position") if c.mission else None
    return [(c.jour, tuple(ici or _port(c, mission.get("de", c.lieu), c.jour)[0])), *((c.jour + e["quand"] / 86400.0, tuple(e["position"])) for e in p["etapes"]),
            (c.jour + p["jours"], tuple(_port(c, mission["vers"], c.jour + p["jours"])[0]))]


def _refus(c, mission, x, allure, vitesse=0.0):
    if "ports" in x:
        bouts = [mission.get("de", c.lieu)] + [mission.get("vers", c.lieu)] * (allure in ("continue", "derive"))
        if not set(bouts) <= set(x["ports"]) or "troncons" in mission or mission.get("ua"):
            return "il faut un émetteur " + ("au départ" if len(bouts) == 1 else "aux deux bouts")
    if "route" in x and {mission.get("de"), mission.get("vers")} != set(x["route"]) or "route" in x and "troncons" in mission:
        return "la piste ne relie que {} et {}".format(*x["route"])
    titre = titre_exige(c, x)
    if titre and not AR.titre(c.societe, "Parole", titre):
        return "il faut un titre pour détenir des charges " + {"nucleaire": "nucléaires", "antimatiere": "à antimatière"}[titre]
    exige = ALLURES[allure].get("exige")
    if x.get("frein") and exige == "voile_magnetique":
        exige = None
    if exige == "voile_magnetique" and vitesse > MILIEU and M.avancee(c.vaisseau, "appui"):
        exige = None  # à cette vitesse, le gaz entre les étoiles suffit à freiner
    if exige and not c.vaisseau.nombre(exige):
        return f"il faut : {C.TUILES[exige]['nom'].lower()}"
    return None


def nom_carburant(k):
    return CARBURANTS.get(k) or "pour " + C.TUILES[k]["nom"].lower()


def _bouts(c, mission):
    """(lieux par où l'on passe, distances si elles ne dépendent pas de la date)."""
    if mission.get("ua") and "troncons" not in mission:
        return None, [mission["ua"]]
    etape = mission.get("etape", {}).get("id")
    if "troncons" in mission and etape not in c.societe["habitats"]:
        return None, mission["troncons"]
    return [mission["de"], *([etape] if "troncons" in mission else []), mission["vers"]], None


def _route(c, bouts, essais):
    """Distances de chaque tronçon, en partant aujourd'hui. essais : (ua, jours) d'un premier calcul, ou None ; la durée varie comme la racine de la distance.
    Le vaisseau garde la vitesse du monde qu'il quitte et prend celle du monde qu'il rejoint : la distance qui compte est celle de mi-parcours."""
    quand, r = O.mois_du_jour(c.societe, c.jour), []
    for a, b, x in zip(bouts, bouts[1:], essais):
        if x:
            ua, mois = x[0], x[1] / H.MOIS
            for _ in range(3):
                ua = max(PROCHE, O.distance(c.societe, a, b, quand + mois / 2))
                mois = x[1] * sqrt(ua / x[0]) / H.MOIS
            quand += mois
            r.append(ua)
        else:
            r.append(max(PROCHE, O.distance(c.societe, a, b, quand)))
    return r


def _transferts(c, mission, a, y, m, vivres, tolere, ici=None, lance=(0.0, 1.0), spirale=None):
    """{allure: vol} : de vraies orbites autour du Soleil, d'un port qui tourne à un port qui tourne (transferts.py).

    On garde l'élan du port que l'on quitte, on en gagne en poussant, et il faut en perdre autant pour prendre celui du port
    où l'on va. La date du départ change tout : partir quand Mars est mal placé coûte bien plus cher que d'attendre.
    ici : (place, vitesse, jour) si l'on est déjà en route. lance : (m/s, éjection en m/s) d'un appoint qui donne l'élan du départ.
    """
    from .bord3d import PLEIN, _port
    regimes, lent = gamme(y), DX.sobre(y)
    debit = regimes[-1][0]
    p, v, jour = ici or (*_port(c, mission["de"], c.jour), c.jour)
    # Au port, la page et les missions reposent cent fois la même question.
    cle = None if ici else (*(round(x, 3) for x in (*p, *v, *_port(c, mission["vers"], jour)[0])), mission["de"], mission["vers"], jour, round(a, 6), round(m, 1), y["ejection"], y["duree"], round(y["tonnes"], 1), vivres, regimes, lent, lance, *(round(tolere(h), 4) for h in (1, 30, 300, 3000)))
    if cle in _DEJA:
        return {k: dict(z) for k, z in _DEJA[cle].items()}
    tours = PU.spirale(mission["de"], mission["vers"], a) if not ici or spirale else None
    if tours is not None:
        return _retenir(cle, _monter(tours if spirale is None else spirale, a, y, m, tolere, regimes, lance if spirale is None else (0.0, 1.0)))
    besoins = {}
    en_tournant = lambda k: not {mission["de"], mission["vers"]} <= PU.COUPLE and EV.concerne(None if ici else mission["de"], mission["vers"], PLEIN * a * k)
    if not ici and en_tournant(1.0) and mission["de"] in EV.CENTRE:
        p, v = _port(c, EV.CENTRE[mission["de"]], c.jour)   # c'est la planète que l'on quitte : la place de sa lune n'y change rien
    ailleurs = EV.CENTRE.get(mission["vers"], mission["vers"]) if en_tournant(1.0) else mission["vers"]
    def besoin(d):
        """m/s qu'il faudrait à un moteur sans limite pour ce vol. Un moteur plus faible n'en demande guère moins."""
        if d not in besoins:
            port, vport = _port(c, ailleurs, jour + d)
            besoins[d] = 1000 * sum(TF.deux_poussees(tuple(p), tuple(v), tuple(port), tuple(vport), d * JOUR, 1000.0)[:2])
        return besoins[d]

    def plancher(d):
        """Comme besoin. Mais un moteur faible, qui pousse des mois, n'est pas tenu à l'arc d'un seul coup : un vol plus long ne lui coûte jamais plus."""
        return min(besoin(e) for e in delais if e <= d) if en_tournant(1.0) and d in delais else besoin(d)

    def frolant(d, k):
        """Le même vol, en plongeant près des planètes pour y pousser, ou None si ce moteur est trop faible ou n'y gagne rien."""
        de, vers = None if ici else mission["de"], mission["vers"]
        if lance[0] or not {de, vers} & PU.PLONGE or a * k < 0.01:
            return None
        ejection, brule, tenue, avant, apres = y["ejection"] * 1000 * jet(regimes, k), 0.0, min(a * k, tolere(d * 12)), 0.0, 0.0
        for _ in range(4):
            force = min(PLEIN * a * k * m / (m - min(brule, 0.8 * m) / 2), tenue)
            reste = d * JOUR - avant - apres
            if reste < JOUR:
                return None
            p1, v1 = _port(c, de, jour + avant / JOUR) if avant else (p, v)
            port, vport = _port(c, mission["vers"], jour + d - apres / JOUR)
            x = TF.bref(tuple(p1), tuple(v1), tuple(port), tuple(vport), reste)
            if not x:
                return None
            un, deux, penche = norme(x[0]), norme(x[1]), x[2]
            ici_bas, la_bas = PU.plonger(de, un, force), PU.plonger(vers, deux, force)
            if not ici_bas and not la_bas:
                return None
            avant, apres = (z.secondes if z else 0.0 for z in (ici_bas, la_bas))
            un, deux = ici_bas.elan if ici_bas else un, la_bas.elan if la_bas else deux
            brule = m * (1 - exp(-(un + penche + deux) / ejection))
        pousse, freine = un / force, deux / force
        # Une poussée donnée loin de la planète doit rester brève, puisqu'on l'a comptée ainsi.
        if any(t > 0.02 * d * JOUR for t, z in ((pousse, ici_bas), (freine, la_bas)) if not z):
            return None
        longue = max(PU.plus_longue(lieu, z, force) if z else t for t, z, lieu in ((pousse, ici_bas, de), (freine, la_bas, vers)))
        if longue > y["duree"] * 3600:
            return None
        return {"elan": 0.0, "jours": d, "jours_bord": d, "carburant": brule, "derive": 1 - (pousse + freine) / JOUR / d, "acceleration": tenue, "vitesse": max(un, deux) / LUMIERE, "poussee": longue / 3600,
                "pousse": pousse / JOUR, "freine": freine / JOUR, "debit": k, "jet": jet(regimes, k), "plongees": {"depart": bool(ici_bas), "arrivee": bool(la_bas)}}

    def partage(d, brule):
        """Le même vol, le régime fort aux deux bouts et le régime sobre du même moteur en route. None s'il n'en a pas, ou n'y gagne rien."""
        if ici or lance[0] or not lent or a < 0.01 or {mission["de"], mission["vers"]} <= PU.COUPLE or a * lent[0] * d * JOUR < 0.05 * besoin(d):   # trop faible pour compter
            return None
        tenue, lieu = min(a, tolere(1.0)), lambda nom, s: _port(c, nom, jour + s / JOUR)
        pleins = TF.lancer(tuple(p), tuple(v), *map(tuple, lieu(mission["vers"], d * JOUR)), d * JOUR, 1000.0, inf, inf)[3:]

        def essayer(coups):
            brule = [0.0, 0.0, 0.0]
            for _ in range(2):   # le vaisseau s'allège à chaque étape
                force, faible = min(PLEIN * a * m / (m - sum(brule) / 2), tenue), PLEIN * a * lent[0] * m / (m - brule[0] - brule[1] / 2)
                x = DX.etapes(mission["de"], mission["vers"], lieu, (p, v), d * JOUR, force, faible, coups)
                if not x or x["longue"] > y["duree"] * 3600:
                    return None
                reste, brule = m, []
                for dv, jete in ((x["elans"][0], 1.0), ((x["un"] + x["deux"]) * faible, lent[1]), (x["elans"][1], 1.0)):
                    brule.append(reste * (1 - exp(-dv / (y["ejection"] * 1000 * jete))))
                    reste -= brule[-1]
            fort = sum(x["elans"]) / force
            return sum(brule), {"elan": 0.0, "jours": d, "jours_bord": d, "carburant": sum(brule), "derive": 1 - fort / JOUR / d, "acceleration": tenue, "vitesse": max(x["elans"]) / LUMIERE, "poussee": x["longue"] / 3600,
                                "pousse": x["elans"][0] / force / JOUR, "freine": x["elans"][1] / force / JOUR, "debit": 1.0, "jet": 1.0,
                                "deux_temps": {"nom": lent[2], "debit": lent[0], "jet": lent[1], "coups": [norme(x["depart"]), norme(x["frein"])], "sobre": round((x["un"] + x["deux"]) / JOUR, 1), "tonnes": round(brule[1], 1)}}
        return DX.partager(essayer, pleins)

    def route(d, k):
        """Le vol en d jours, à ce débit, droit, en plongeant, ou avec un régime sobre entre deux coups : le moins gourmand. None s'il est impossible."""
        r = [z for z in (droit(d, k), frolant(d, k)) if z]
        if k == 1.0 and (z := partage(d, min((z["carburant"] for z in r), default=m))):
            r.append(z)
        return min(r, key=lambda z: z["carburant"], default=None)

    def droit(d, k):
        fort = min(1.7 * a * k * exp(lance[0] / lance[1]), tolere(d * 12))   # au plus, réservoirs presque vides
        if 0.7 * plancher(d) - lance[0] > fort * d * JOUR:
            return None   # très loin du compte : inutile de chercher la route
        if en_tournant(k) and (z := tournant(d, k)):
            return z if z["jours"] else None
        port, vport = _port(c, mission["vers"], jour + d)
        ejection, brule, tenue, coup = y["ejection"] * 1000 * jet(regimes, k), 0.0, min(a * k, tolere(d * 12)), 0.0   # plus on pousse longtemps, moins on supporte
        for _ in range(3):   # le vaisseau s'allège : on compte la poussée à la masse de mi-parcours
            reste = m * exp(-coup / lance[1])   # l'appoint a brûlé le sien
            force = min(PLEIN * a * k * m / (reste - min(brule, 0.8 * reste) / 2), tenue)
            un, deux, _dv, coup, _ = TF.lancer(tuple(p), tuple(v), tuple(port), tuple(vport), d * JOUR, force, lance[0])
            if un + deux > 0.95 * d * JOUR or max(un, deux) > y["duree"] * 3600:
                return None
            brule = m * exp(-coup / lance[1]) * (1 - exp(-(un + deux) * force / ejection))
        return {"elan": coup, "jours": d, "jours_bord": d, "carburant": brule, "derive": 1 - (un + deux) / JOUR / d, "acceleration": min(a * k, tenue), "vitesse": max(un, deux) * force / LUMIERE, "poussee": max(un, deux) / 3600, "pousse": un / JOUR, "freine": deux / JOUR, "debit": k, "jet": jet(regimes, k)}

    def tournant(d, k):
        """Le vol d'un moteur faible : il quitte la planète et s'y arrête en tournant (evasion.py). jours vaut 0 s'il est impossible."""
        ejection, brule, tenue = y["ejection"] * 1000 * jet(regimes, k), 0.0, min(a * k, tolere(d * 12))
        lieu, x = lambda nom, s: _port(c, nom, jour + s / JOUR), None
        for i in range(3):
            coup = x[0]["bref"] if x and x[0] else 0.0
            reste = m * exp(-coup / lance[1])
            force = min(PLEIN * a * k * m / (reste - min(brule, 0.8 * reste) / 2), tenue)
            x = EV.traverser(None if ici else mission["de"], mission["vers"], lieu, (p, v), d * JOUR, force, lance[0], x, 1 if x else 2)
            if not x:
                return {"jours": 0}
            sortie, un, deux, entree = x[:4]
            un, deux, coup = un + (EV.secondes(sortie, force) if sortie else 0.0), deux + (EV.secondes(entree, force) if entree else 0.0), sortie["bref"] if sortie else 0.0
            if un + deux > 0.95 * d * JOUR or max(un, deux) > y["duree"] * 3600:
                return {"jours": 0}
            brule = m * exp(-coup / lance[1]) * (1 - exp(-(un + deux) * force / ejection))
        return {"elan": coup, "jours": d, "jours_bord": d, "carburant": brule, "derive": 1 - (un + deux) / JOUR / d, "acceleration": min(a * k, tenue), "vitesse": max(un, deux) * force / LUMIERE, "poussee": max(un, deux) / 3600, "pousse": un / JOUR, "freine": deux / JOUR, "debit": k, "jet": jet(regimes, k),
                "tours": {"depart": bool(sortie), "arrivee": bool(entree)}}

    delais = [0.2 * 1.06 ** i for i in range(int(log(max(DELAI_MAX, 1.1 * vivres) / 0.2) / log(1.06)) + 1)]
    def payable(d, k):
        """Faux si même un moteur sans limite viderait les réservoirs à ce débit : inutile de chercher la route."""
        part = 0.35 if a * k >= 0.01 else 0.7   # un moteur fort peut plonger près des planètes
        return m * (1 - exp(-max(0.0, part * plancher(d) - lance[0]) / (y["ejection"] * 1000 * jet(regimes, k)))) <= MARGE * y["tonnes"]

    # Au débit de base d'abord ; si rien ne passe, ou si rien n'est payé par les réservoirs, à puissance égale mais plus fort.
    r, sobres, k = [], [], 1.0
    while True:
        essais = [z for d in delais if (payable(d, k) or not r and k >= debit) and (z := route(d, k))]
        sobres = [z for z in essais if z["carburant"] <= MARGE * y["tonnes"]]
        r = essais if sobres or not r else r
        if sobres or k >= debit:
            break
        k = min(debit, k * 1.3)
    tenus = [z for z in sobres if z["jours"] <= vivres - 5]
    if tenus:
        longs = []
    else:   # deux poussées n'y suffisent pas : pousser presque tout le long, en tournant autour du Soleil
        longs = _longs(c, mission, a, y, m, vivres, tolere, None if ici else mission["de"], (tuple(p), tuple(v)), jour) if a < LG.FAIBLE and not lance[0] else []
    if longs:
        sobre, vite = min(longs, key=lambda z: z["carburant"]), longs[0]
        return _retenir(cle, {"continue": r[0] if r else vite, "derive": sobre, "longue_derive": sobre, **({"rapide": vite} if vite is not sobre else {})})
    if not r:
        return _retenir(cle, {})
    peser = lambda poids: lambda z: z["jours"] * (1 + poids * (1 - z["derive"]))
    choix = {"continue": r[0], "derive": min(tenus or sobres or r, key=peser(2)), "longue_derive": min(tenus or sobres or r, key=peser(5))}
    if sobres and sobres[0] is not r[0]:
        choix["reserves"] = sobres[0]
    vite, k = (sobres or r)[0], k if sobres else debit
    while k < debit:
        k = min(debit, k * 1.3)
        vite = next((z for d in delais if d < vite["jours"] and payable(d, k) and (z := route(d, k)) and z["carburant"] <= MARGE * y["tonnes"]), vite)
    if vite["debit"] > 1:
        choix["rapide"] = vite
    return _retenir(cle, choix)


def _longs(c, mission, a, y, m, vivres, tolere, de, ou, jour):
    """[vol] : les routes longues que les vivres et les réservoirs permettent, de la plus courte à la plus lente. Voir longues.py."""
    from .bord3d import PLEIN, _port
    lieu, regimes, r = lambda nom, s: _port(c, nom, jour + s / JOUR), gamme(y), []
    if vivres < 60 or {mission["de"], mission["vers"]} <= PU.COUPLE:
        return r
    forts = [1.0]
    while forts[-1] < regimes[-1][0]:
        forts.append(min(regimes[-1][0], forts[-1] * 1.3))
    fort, vus = PLEIN * a * forts[-1], {}

    def essayer(d):
        if d in vus or not 40 < d <= vivres - 5:
            return
        vus[d] = None
        essai = LG.traverser(de, mission["vers"], lieu, ou, d * JOUR, fort)
        if essai and LG.pointe(essai[1], d * JOUR) <= 2.0 * fort:   # au-delà, étaler l'effort n'y suffit presque jamais
            vus[d] = next((z for k in forts if (z := _long(c, mission, a, k, y, m, tolere, de, lieu, ou, d, regimes))), None)   # le plus sobre des réglages qui suffisent

    pas = max(16, round(vivres / 14))
    for d in range(int(vivres) - 5, 40, -pas):
        essayer(d)
    for pas in (pas // 2, pas // 4):   # on regarde de plus près autour de la plus courte et de la plus sobre
        bons = [z for z in vus.values() if z]
        if bons:
            vite, sobre = min(z["jours"] for z in bons), min(bons, key=lambda z: z["carburant"])["jours"]
            for d in (vite - pas, sobre - pas, sobre + pas):
                essayer(d)
    return [vus[d] for d in sorted(vus) if vus[d]]


def _long(c, mission, a, k, y, m, tolere, de, lieu, ou, d, regimes):
    """La route longue en d jours, à ce débit, ou None."""
    from .bord3d import PLEIN
    ejection, brule, tenue, x = y["ejection"] * 1000 * jet(regimes, k), 0.0, min(a * k, tolere(d * 24)), None
    for _ in range(2):
        force = min(PLEIN * a * k * m / (m - min(brule, 0.8 * m) / 2), tenue)
        x = LG.traverser(de, mission["vers"], lieu, ou, d * JOUR, force, tient=min(PLEIN * a * k, tenue))
        if not x:
            return None
        sortie, entree = (z["elan"] if z else 0.0 for z in (x[0], x[2]))
        dv = sortie + LG.total(x[1]) + entree
        if dv / force > min(0.97 * d * JOUR, y["duree"] * 3600):
            return None
        brule = m * (1 - exp(-dv / ejection))
    if brule > MARGE * y["tonnes"]:
        return None
    pousse, freine = (sortie + LG.total(x[1]) / 2) / force / JOUR, (entree + LG.total(x[1]) / 2) / force / JOUR
    return {"elan": 0.0, "jours": d, "jours_bord": d, "carburant": brule, "derive": 1 - (pousse + freine) / d, "acceleration": tenue, "vitesse": max(pousse, freine) * JOUR * force / LUMIERE, "poussee": dv / force / 3600,
            "pousse": pousse, "freine": freine, "debit": k, "jet": jet(regimes, k), "longue": True, "tours": {"depart": bool(x[0]), "arrivee": bool(x[2])}}


def _monter(tout, a, y, m, tolere, regimes, lance):
    """{allure: vol} de la Terre à la Lune, ou l'inverse, avec un moteur faible : pousser tout le long, en tournant. Voir puits.py."""
    r, coup = {}, min(lance[0], 0.9 * tout)   # l'élan bref d'un appoint monte autant que le même élan donné lentement
    dv, plein, m = tout - coup, m, m * exp(-coup / lance[1])
    for allure, k in (("continue", 1.0), ("rapide", regimes[-1][0])):
        ejection = y["ejection"] * 1000 * jet(regimes, k)
        brule = m * (1 - exp(-dv / ejection))
        tenue = min(a * k, tolere(dv / a / k / 3600))
        jours = dv / (min(PLEIN_ROUTE * a * k * plein / (m - brule / 2), tenue)) / JOUR
        z = {"elan": coup, "spirale": tout, "jours": ceil(jours), "jours_bord": ceil(jours), "carburant": brule, "derive": 0.0, "acceleration": tenue, "vitesse": dv / 2 / LUMIERE, "poussee": jours * 24, "pousse": jours, "freine": 0.0, "debit": k, "jet": jet(regimes, k)}
        if allure == "continue" or k > 1 and brule <= MARGE * y["tonnes"]:
            r[allure] = z
    return r


PLEIN_ROUTE = 0.95   # part de la poussée qui sert à monter : le vaisseau tourne sans cesse pour suivre son orbite


def _retenir(cle, choix):
    if cle:
        if len(_DEJA) >= 200:
            _DEJA.clear()
        _DEJA[cle] = {k: dict(z) for k, z in choix.items()}
    return choix


_DEJA = {}          # trajets au départ d'un port, déjà calculés
DELAI_MAX = 800    # jours : on cherche au moins jusque-là, et aussi loin que vont les vivres


def plans(c, mission, appoint=None):
    """Toutes les façons de faire ce voyage, de la plus rapide à la plus lente, avec ce qui en empêche certaines."""
    v, r, m = c.vaisseau, [], masse(c)
    vivres, pleins = c.autonomie(mission), v.carburants()
    bouts, fixe = _bouts(c, mission)
    fois = 2 if mission.get("ua") and "troncons" not in mission else 1  # une escorte compte l'aller et le retour
    fourni = 2 if mission.get("ravitaille") else 1                      # le vaisseau escorté donne de quoi faire l'aller
    tolere, pilote = limite(c, mission), 1 - 0.1 * c.talent("navigation") * (0.6 + 0.6 * PE.aptitude(c, "navigation_spatiale", c.postes.get("navigation")))
    fusion = caracteristiques(c, "fusion")
    lance = (0.0, 1.0)
    if appoint in appoints(c):
        z = caracteristiques(c, appoint)
        lance = (elan(c, appoint, tolere)[0], z["ejection"] * 1000 or 1.0)
    for k, y in [(k, y) for k in moteurs(v) for y in usages(caracteristiques(c, k))]:
        x = PROPULSIONS[k]
        a = y["poussee"] / m
        if not a:
            r.append({"moteur": k, "allure": x["allures"][0], "jours": None, "tonnes": {}, "bridee": False, "refus": _panne(c, k)})
            continue
        if x.get("soleil"):
            a /= SOLEIL.get(mission.get("de"), 1) * SOLEIL.get(mission.get("vers"), 1) if not mission.get("ua") else mission["ua"]
        orbites = None
        if y["carburant"] and k not in SANS_PORT and bouts and len(bouts) == 2:
            orbites = _transferts(c, mission, a, y, m, vivres, tolere, lance=lance if k != appoint else (0.0, 1.0))
        for allure in x["allures"]:
            if allure == "survol":
                continue  # il faut s'arrêter à quai
            vrai = bool(orbites) and allure in ("rapide", "continue", "derive", "longue_derive", "reserves")
            if allure == "rapide" and not (vrai and orbites.get(allure)):
                continue  # rien à gagner
            def essayer(ua):
                racines = sum(sqrt(x) for x in ua)
                return [voler(u * UA, a, allure, y["ejection"] * 1000, m, MARGE * y["tonnes"] * fourni / fois * sqrt(u) / racines, tolere, (fusion["poussee"] / m, fusion["ejection"] * 1000), y["duree"]) for u in ua]
            ua = fixe or _route(c, bouts, [None] * (len(bouts) - 1))
            vols = essayer(ua)
            if not fixe and all(vols):  # le port bouge pendant le vol : on vise l'endroit où il sera
                ua = _route(c, bouts, [(u, z["jours"]) for u, z in zip(ua, vols)])
                vols = essayer(ua)
            if vrai:
                vols = [orbites.get(allure)]
                ua = _route(c, bouts, [(ua[0], vols[0]["jours"])]) if vols[0] else ua
            if not all(vols) or allure == "reserves" and not any(z["derive"] for z in vols):
                continue  # rien à brûler, ou assez pour pousser tout le long : c'est la poussée continue
            manque = [_refus(c, mission, x, allure, max(z["vitesse"] for z in vols))]
            if orbites == {} and allure in ("continue", "derive", "longue_derive", "reserves"):
                manque.append("aucune route à cette date, avec cette poussée")   # la ligne droite ne vaut que comme ordre de grandeur
            pousse = max(vols[0]["acceleration"], fusion["poussee"] / m)  # on quitte le port avec le plus fort des deux
            # Une vraie orbite part d'une station haute, au bord du puits de la planète, et y arrive : c'est ce que le vol fait. Il ne reste que l'accostage.
            sortie, entree = (ACCOSTAGE / 24, ACCOSTAGE / 24) if vrai else (manoeuvre(mission.get("de", c.lieu), pousse), manoeuvre(mission.get("vers", c.lieu), pousse))
            # Un bon navigateur gagne un peu sur la route, mais pas sur la date où le port sera là.
            jours, bord = (max(1, round(sum(z[q] for z in vols) * (1 if vrai else pilote) + sortie + entree)) * fois for q in ("jours", "jours_bord"))
            brule = sum(z["carburant"] for z in vols) * fois / fourni
            sorte = "fusion" if allure == "relais" else y["carburant"]
            if brule > pleins.get(sorte, 0):
                manque.append(f"ergols : {pleins.get(sorte, 0):.0f} t {nom_carburant(sorte)}, il en faut {ceil(brule)}")
            coup = vols[0].get("elan", 0.0) if vrai else 0.0
            tonnes = {sorte: round(brule, 1)} if brule else {}
            if coup:
                pris = m * (1 - exp(-coup / lance[1]))
                tonnes[z["carburant"]] = round(tonnes.get(z["carburant"], 0.0) + pris, 1)
            forte, long = max(vols, key=lambda z: z["acceleration"]), max(vols, key=lambda z: z["jours"])
            if long["poussee"] > y["duree"] * 1.001:
                manque.append(f"ce moteur ne pousse que {_heures(y['duree'])} d'affilée")
            if bord // fourni > vivres:
                manque.append(f"vivres pour {vivres} jours, il en faut {bord // fourni}")
            vol = [_troncon(u, z["jours"] + (sortie if i == 0 else ACCOSTAGE / 24) + (entree if i == len(vols) - 1 else ACCOSTAGE / 24), z["derive"], z["acceleration"], sortie if i == 0 else ACCOSTAGE / 24, entree if i == len(vols) - 1 else ACCOSTAGE / 24)
                   for i, (u, z) in enumerate(zip(ua, vols))] * fois
            r.append({"moteur": k, "allure": allure, "ua": round(sum(ua), 3), "vol": _etirer(vol, jours), "orbite": vrai, "jours": jours, "jours_bord": bord, "tonnes": tonnes, "derive": round(long["derive"], 3), "acceleration": forte["acceleration"],
                      "vitesse": long["vitesse"], "allumage": y["allumage"], "orbites": (round(sortie, 2), round(entree, 2)), "premier": vols[0]["jours"] / sum(z["jours"] for z in vols) / fois, "bridee": forte["acceleration"] < 0.98 * a * forte.get("debit", 1), "debit": round(forte.get("debit", 1), 3), "jet": round(forte.get("jet", 1), 4),
                      "refus": " ; ".join(x for x in manque if x) or None})
            _au_reglage(r[-1], y)
            if vrai and vols[0].get("spirale"):
                r[-1]["spirale"] = vols[0]["spirale"]
            if vrai and vols[0].get("plongees"):
                r[-1]["plongees"] = vols[0]["plongees"]
            if vrai and vols[0].get("deux_temps"):
                r[-1]["deux_temps"] = vols[0]["deux_temps"]
            if vrai and vols[0].get("tours"):
                r[-1]["tours"] = vols[0]["tours"]
            if vrai and vols[0].get("longue"):
                r[-1]["longue"] = True
            if coup:
                r[-1] |= {"appoint": appoint, "lance": {"carburant": z["carburant"], "tonnes": round(pris, 2), "elan": round(coup), "acceleration": min(z["poussee"] / m, tolere(z["duree"]))}}
    return sorted(_meilleurs(r), key=lambda p: (p["jours"] or inf, sum(p["tonnes"].values())))


def _heures(h):
    return f"{h * 3600:.0f} secondes" if h < 0.1 else f"{h * 60:.0f} minutes" if h < 1 else f"{h:.0f} heures"


def appoints(c):
    """Ce qui peut lancer le vaisseau au départ."""
    return [k for k in moteurs(c.vaisseau) if PROPULSIONS[k].get("appoint") and (not (t := titre_exige(c, PROPULSIONS[k])) or AR.titre(c.societe, "Parole", t))]




def plan(c, mission, etapes=True):
    """Celui que le capitaine a choisi s'il est possible, sinon l'habitude du bord (sur La Parole la plus économe qui passe, ailleurs la poussée continue), sinon le plus rapide possible. Si rien ne passe, le choix du capitaine ou le plus court, avec ce qui l'empêche. etapes : passer par celles que le commandant a ordonnées."""
    from . import navigation as NAV
    if etapes and NAV.ordonnees(c, mission):
        return NAV.choisi(c, mission)
    moteur, allure, appoint = [*(c.vol or ()), None, None, None][:3]
    tous = plans(c, mission, appoint)
    voulu = [p for p in tous if (p["moteur"], p["allure"]) == (moteur, allure)]
    # Le moteur de route : la fusion si le vaisseau en a une, sinon le plasma, sinon le moteur ionique. Le moteur chimique ne sert que d'appoint.
    route = next((k for k in ("fusion", "magnetoplasma", "ionique") if k in {p["moteur"] for p in tous}), None)
    economes = ("longue_derive", "derive", "continue") if route == "fusion" else ("longue_derive", "reserves", "derive", "rapide", "continue")
    habitude = economes if c.modele == F.ORIGINE else ("continue",)  # La Parole économise d'abord
    # Épargner le gaz vaut un trajet plus long, tant qu'il ne dure pas moitié plus et laisse la moitié des vivres pour la suite.
    vite = min((p["jours"] for p in tous if p["moteur"] == route and not p["refus"]), default=inf)
    trop = min(c.autonomie(mission) / 2, 1.5 * vite)
    simple = [p for q in habitude for p in tous if (p["moteur"], p["allure"]) == (route, q) and (q in ("continue", "rapide") or p["jours"] <= trop)]
    permis = [p for p in tous if not infraction(c, mission, p["moteur"])]     # l'équipage ne propose pas de lui-même un vol proscrit
    p = next(iter([*(p for p in [*voulu, *simple, *permis, *tous] if not p["refus"]), *voulu, *(p for p in tous if p["moteur"] == route), *tous]), None)
    if p and appoint in appoints(c) and appoint != p["moteur"] and not p["orbite"]:
        p = _accelere(p, c, appoint, limite(c, mission))
    return p


def translation(c):
    """Accélération de côté (m/s2), pour accoster, tourner et s'écarter d'un débris."""
    v = c.vaisseau
    kn = sum(C.TUILES[t["type"]]["lateral"] * v.facteur(t["type"], "lateral") for _, t in v.tuiles() if "lateral" in C.TUILES[t["type"]] and t["etat"] >= SEUIL_MARCHE)
    if M.avancee(v, "orientable"):  # le plus fort moteur pousse aussi de côté
        kn += max((caracteristiques(c, k)["poussee"] for k in moteurs(v)), default=0.0)
    return kn / masse(c)


def esquive(c):
    """Part d'un choc que l'on évite en s'écartant à temps."""
    return min(0.4, 1.5 * translation(c) * (0.85 + 0.3 * PE.aptitude(c, "vol")))


def utile(c, heures=1, habite=True, delai=inf):
    """La plus forte accélération (m/s2) que ce vaisseau peut tenir pendant ce temps, pour une manœuvre : (accélération, moteur).
    delai : minutes que l'on accepte d'attendre avant l'allumage."""
    m, r = masse(c), []
    tolere = limite(c)(heures) if habite else STRUCTURE
    for k in moteurs(c.vaisseau):
        x = caracteristiques(c, k)
        if not x["tonnes"] or x["allumage"] > delai:  # une voile ne sert pas à manœuvrer
            continue
        tient = min(1, x["duree"] / heures) * x["poussee"] / m  # au-delà de sa durée, en moyenne
        reserve = x["ejection"] * 1000 * log(m / (m - x["tonnes"])) / (heures * 3600)
        r.append((min(tient, reserve, tolere), k))
    if len(r) > 1 and M.avancee(c.vaisseau, "ensemble"):  # les deux plus forts à la fois, si l'énergie et l'équipe suffisent
        (a, k), (b, q) = sorted(r, reverse=True)[:2]
        types = set(_tuiles(c.vaisseau, k)) | set(_tuiles(c.vaisseau, q))
        r.append((min(tolere, max(a, (a + b) * M.alimentation(c.vaisseau, types) * (0.85 + 0.15 * M.tenue(c, types)))), k))
    return max(r, default=(0.0, None))


def _affilee(p):
    """Heures de la plus longue poussée sans pause."""
    return max((x["jours"] * 24 for x in phases(p) if x["acceleration"]), default=0) if p.get("vol") else p.get("jours", 0) * 24


def efforts(plan, debut, fin):
    """[(g, secondes)] ressentis entre deux jours du plan."""
    r, t = [], 0.0
    for p in phases(plan):
        n = min(fin, t + p["jours"]) - max(debut, t)
        if n > 0:
            r.append((p["acceleration"] / G, n * JOUR))
        t += p["jours"]
    return r


def _enfreindre(c, p):
    """Rien n'empêche de voler aux explosions là où c'est proscrit. Une fois par voyage, on le paie auprès de ceux qui ont voté la loi."""
    fautes = infraction(c, c.mission["contenu"], p["moteur"], p.get("appoint"), trajet(c, c.mission["contenu"], p)) if c.mission and not c.mission.get("proscrit") else []
    if fautes:
        c.mission["proscrit"] = fautes
        fachees = [f for f in H.LE if f in {FACTION.get(z, "ONU") for z in fautes} | {"ONU"}]
        for f in fachees:
            c.relations[f] -= PROSCRIT
        c.noter(f"Vous volez aux explosions là où une loi le proscrit : {SI.dire(fautes)}. {-PROSCRIT} auprès de {', '.join(H.LE[f] for f in fachees)}.")


def partir(c, p):
    """Ce que le départ coûte : un jet radioactif se voit du port, et une forte poussée fatigue."""
    sale = sum(PROPULSIONS[k].get("sale", 0) for k in (p["moteur"], p.get("appoint")) if k and not ("charge" in PROPULSIONS[k] and not titre_exige(c, PROPULSIONS[k])))
    _enfreindre(c, p)
    if sale:
        f = C.LIEUX[c.lieu]["faction"]
        c.relations[f] -= sale
        c.noter(f"Le port n'aime pas votre sillage radioactif : {-sale} auprès de {H.LE[f]}.")
    g = p["acceleration"] / G
    if g > 1:
        c.vie["fatigue"] = min(100, c.vie["fatigue"] + round(8 * (g - 1)))
        c.noter(f"{g:.1f} g au départ. ".replace(".", ",", 1) + f"{fragile(c)[0]} serre les dents plus que les autres.")
        risque = AC.en_danger(c, g, _affilee(p))
        if risque:
            c.noter(f"L'IA de bord vous prévient : {', '.join(n for n, _ in risque)} ne tiendra pas jusqu'au bout." if len(risque) == 1 else f"L'IA de bord vous prévient : {', '.join(n for n, _ in risque)} ne tiendront pas jusqu'au bout.")


# --- Changer en route --------------------------------------------------------------------
def _millions(ua):
    return f"{ua * 149.6:.0f} millions de km" if ua * 149.6 >= 1 else f"{ua * 149.6e6:.0f} km"


def instant(c):
    """Jours du plan écoulés. Un retard étire le vol sans changer la route."""
    m = c.mission
    return min(1, m["jours"] / max(1, m["duree"])) * m["plan"]["jours"]


def reste(c):
    """{carburant: tonnes} encore dans les réservoirs."""
    m = c.mission
    deja, debut = m.get("brule", {}), m.get("effort", 0.0)
    part = max(0.0, situer(m["plan"], instant(c))["effort"] - debut) / max(1e-9, 1 - debut)
    plan = m["plan"]["tonnes"]
    return {k: max(0.0, n - deja.get(k, 0) - plan.get(k, 0) * part) for k, n in c.vaisseau.carburants().items()}


def suites_affichees(c):
    """suites(), recalculées toutes les six heures de bord : la page les redemande à chaque image."""
    m, solaire = c.mission, c.vie.get("solaire") or {}
    cle = m and (m["contenu"].get("vers"), m["jours"], m["duree"], m["etape"], m["plan"]["moteur"], m["plan"]["allure"], solaire.get("secondes", 0) // 21600, solaire.get("arrivee"), len(c.vaisseau.cases), len(c.equipage))
    if getattr(c, "_suites", (None,))[0] != cle:
        c._suites = cle, suites(c)
    return c._suites[1]


def _en_vol(c):
    """Où est vraiment le vaisseau, si le pilote le mène : {"ici": (place, vitesse, jour), "ergols": tonnes}. Voir detours.py."""
    from . import detours as DT
    solaire = c.vie.get("solaire") or {}
    # Juste après un changement d'allure, la route n'est pas encore refaite, mais la place et la vitesse sont déjà connues.
    if not DT.en_vol(c, sans_route=True) or "passage" in solaire:
        return None
    ou = solaire
    if (solaire.get("evasion") or {}).get("sens") == 1:   # on quitte encore la planète : la route commence à la sortie
        from . import bord3d as B3
        ou = B3.sortie_en_tournant(c, solaire, max(1e-6, B3.PLEIN * B3.acceleration_disponible(c)))
    return {"ici": (ou["position"], ou["vitesse"], float(solaire.get("jour0") or c.jour) + ou["secondes"] / JOUR), "ergols": {k: n / 1000 for k, n in c.bord3d.vol.ergols.items()},
            "spirale": (solaire.get("spirale") or {}).get("reste")}


def _apres_sortie(c, orbites, a, y, m):
    """Ajoute à ces vols ce qu'il reste à donner pour quitter la planète."""
    x, r = c.vie["solaire"]["evasion"], {}
    for allure, z in orbites.items():
        force, regime = z["acceleration"], jet(gamme(y), z["debit"])
        jours, brule = EV.secondes(x, force) / JOUR, m * (1 - exp(-(x["elan"] - x["donne"]) / (y["ejection"] * 1000 * regime)))
        r[allure] = {**z, "jours": z["jours"] + jours, "jours_bord": z["jours_bord"] + jours, "pousse": z["pousse"] + jours, "carburant": z["carburant"] + brule}
    return r


def _reste_des_etapes(c):
    """Vrai tant qu'il reste une étape ordonnée : la route se change alors tout entière, voir navigation.py."""
    x = c.vie.get("solaire") or {}
    return bool(c.mission["plan"].get("etapes")) and (bool(x.get("etapes") or (x.get("passage") or {}).get("etape")) or "etapes" not in x)


def suites(c):
    """Toutes les façons de finir ce voyage, à partir de la vitesse acquise. Mêmes champs que plans() ; jours compte aussi ceux déjà passés."""
    if not c.mission or _reste_des_etapes(c):
        return []
    mi, r = c.mission, []
    plan, mission, ici = mi["plan"], mi["contenu"], situer(mi["plan"], instant(c))
    if ici["phase"] == "mise en orbite" and ici["troncon"] == len(plan["vol"]) - 1 or (c.vie.get("solaire") or {}).get("plongee") or ((c.vie.get("solaire") or {}).get("evasion") or {}).get("sens") == -1 or (c.vie.get("solaire") or {}).get("etape") in ("depart", "arrivee"):
        return []
    pleins, tolere, fusion = reste(c), limite(c, mission), caracteristiques(c, "fusion")
    m = c.vaisseau.masse() + c.charge() + sum(pleins.values())
    d, v = ici["reste"] * UA, ici["vitesse"] * 1000
    apres = [t["ua"] for t in plan["vol"][ici["troncon"] + 1:]]
    vivres = c.autonomie(mission) * (2 if mission.get("ravitaille") else 1) - mi["jours"]
    vrai = _en_vol(c)   # le pilote sait où l'on est et à quelle vitesse : on repart de là
    if vrai:
        pleins = {**pleins, **vrai.pop("ergols")}
    fait = plan["vol"][ici["troncon"]]["ua"] - ici["reste"]
    for k, y in [(k, y) for k in moteurs(c.vaisseau) for y in usages(caracteristiques(c, k))]:
        x = PROPULSIONS[k]
        if not y["poussee"]:
            r.append({"moteur": k, "allure": x["allures"][0], "jours": None, "refus": _panne(c, k)})
            continue
        pleine = y["poussee"] / m / (SOLEIL.get(mission.get("vers"), 1) ** 2 if x.get("soleil") else 1)
        attente = 0 if k == plan["moteur"] else y["allumage"] * 60  # en secondes
        orbites = _transferts(c, mission, pleine, {**y, "tonnes": pleins.get(y["carburant"], 0)}, m, vivres, tolere, vrai["ici"], spirale=vrai.get("spirale")) if vrai and y["carburant"] and k not in SANS_PORT else None
        if orbites and (c.vie.get("solaire") or {}).get("evasion"):
            orbites = _apres_sortie(c, orbites, pleine, y, m)
        for allure in x["allures"]:
            if allure not in ("rapide", "continue", "derive", "longue_derive", "voile_frein") or allure == "rapide" and not (orbites or {}).get(allure):
                continue  # les autres se décident au départ
            manque, a = [_refus(c, mission, x, allure, v / LUMIERE)], min(pleine, tolere(1e-3))
            if allure == "voile_frein" and plan["allure"] != allure and not M.avancee(c.vaisseau, "voile_vive"):
                manque.append("on ne sait pas déployer la voile à pleine vitesse, il fallait la prévoir au départ")
            if "ports" in x and fait > PORTEE:
                manque.append("l'émetteur est hors de portée")
            vol = orbites.get(allure) if orbites and allure != "voile_frein" else None
            if orbites is not None and allure != "voile_frein" and not vol:
                r.append({"moteur": k, "allure": allure, "jours": None, "refus": "on ne pourrait plus s'arrêter au port"})
                continue
            loin = d - v * attente
            for _ in range(8):
                vp = sqrt(max(0.0, a * loin + v * v / 2))
                vm = max(v, vp if allure == "continue" else (v + vp) / 2 if allure == "derive" else vp / 4)
                a = min(pleine, tolere(vm / a / 3600), a)
            arret = v * v / 2 / a
            if arret > loin * JEU and not vol:
                r.append({"moteur": k, "allure": allure, "jours": None, "refus": " ; ".join([*(z for z in manque if z), f"trop tard : à {v / 1000:.0f} km/s il faut {_millions((arret + v * attente) / UA)} pour s'arrêter, il en reste {_millions(d / UA)}"])})
                continue
            pousse, freine = (vm - v) / a, vm / a
            derive = max(0.0, loin - (vm * vm - v * v) / 2 / a - vm * vm / 2 / a) / vm if vm else 0.0
            if max(pousse, freine) / 3600 > y["duree"] * 1.001:
                manque.append(f"ce moteur ne pousse que {_heures(y['duree'])} d'affilée")
            dv = vm - v + vm * (0.5 if allure == "voile_frein" else 1)
            brule = m * (1 - exp(-dv / y["ejection"] / 1000)) if y["ejection"] else 0.0
            if vol:
                a, brule, pousse, freine = vol["acceleration"], vol["carburant"], vol["pousse"] * JOUR, vol["freine"] * JOUR
                vm, attente, derive = freine * a, 0.0, max(0.0, vol["jours"] * JOUR - pousse - freine)
            force = max(a, fusion["poussee"] / m)
            entree = 0.0 if vol else manoeuvre(mission["vers"], force) if not apres else ACCOSTAGE / 24
            neuf = [("dérive", attente, 0.0, v, v), ("accélération", pousse, a, v, vm), ("dérive", derive, 0.0, vm, vm), ("freinage", freine, a, vm, 0), ("mise en orbite", entree * JOUR, a, 0, 0)]
            morceaux = [{"nom": n, "jours": t / JOUR, "acceleration": g, "de": v0 / 1000, "a": v1 / 1000} for n, t, g, v0, v1 in neuf if t > 1]
            suivants = [voler(u * UA, pleine, allure, y["ejection"] * 1000, m, inf, tolere, (0.0, 0.0), y["duree"]) for u in apres]
            brule += sum(z["carburant"] for z in suivants)
            loins = [_troncon(u, z["jours"] + ACCOSTAGE / 24 + e, z["derive"], z["acceleration"], ACCOSTAGE / 24, e) for i, (u, z) in enumerate(zip(apres, suivants)) for e in [manoeuvre(mission["vers"], force) if i == len(apres) - 1 else ACCOSTAGE / 24]]
            if brule > pleins.get(y["carburant"], 0) and brule > 0:
                manque.append(f"ergols : il reste {pleins.get(y['carburant'], 0):.0f} t {nom_carburant(y['carburant'])}, il en faut {ceil(brule)}")
            dure = sum(p["jours"] for p in morceaux) + sum(p["jours"] for t in loins for p in t["phases"])
            if dure > vivres:
                manque.append(f"vivres pour {vivres} jours, il en faut {ceil(dure)}")
            total = derive / max(1.0, pousse + derive + freine)
            r.append({**plan, "moteur": k, "allure": allure, "jours": mi["jours"] + max(1, round(dure)), "jours_bord": mi["jours"] + max(1, round(dure)), "tonnes": {y["carburant"]: round(brule, 1)} if brule else {}, "derive": round(total, 3), "acceleration": a,
                      "vitesse": vm / LUMIERE, "allumage": y["allumage"], "bridee": a < 0.98 * pleine * (vol or {}).get("debit", 1), "debit": round((vol or {}).get("debit", 1), 3), "jet": round((vol or {}).get("jet", 1), 4), "suite": [morceaux, loins], "refus": " ; ".join(z for z in manque if z) or None})
            for q in ("appoint", "usage", "regime"):
                r[-1].pop(q, None)
            _au_reglage(r[-1], y)
            r[-1].pop("spirale", None)
            if vol and vol.get("spirale"):
                r[-1]["spirale"] = vol["spirale"]
            r[-1].pop("plongees", None)
            if vol and vol.get("plongees"):
                r[-1]["plongees"] = vol["plongees"]
            r[-1].pop("deux_temps", None)   # en route, on finit au régime fort
            r[-1].pop("tours", None)
            if vol and vol.get("tours"):
                r[-1]["tours"] = vol["tours"]
            r[-1].pop("longue", None)
            r[-1].pop("etapes", None)
            if vol and vol.get("longue"):
                r[-1]["longue"] = True
    return sorted(_meilleurs(r), key=lambda p: (p["refus"] is not None, p["jours"] or 0, sum(p.get("tonnes", {}).values())))


def _passe(plan, jours, vrais):
    """Les tronçons déjà faits, et le début de celui en cours, ramenés aux jours vraiment passés."""
    r, k = [], vrais / jours if jours else 1
    for t in plan["vol"]:
        faits = []
        for p in t["phases"]:
            if jours <= 1e-9:
                break
            n = min(jours, p["jours"])
            v = p["de"] + (p["a"] - p["de"]) * n / p["jours"]
            faits.append({**p, "jours": n * k, "de": p["de"] / k, "a": v / k})
            jours -= n
        if faits:
            r.append({**t, "phases": faits})
    return r


def _decaler(c, duree):
    """La nouvelle durée du voyage. Rend les jours à ajouter à la route en cours de calcul ; le jeu en tuiles, lui, compte à mesure."""
    m, voyage = c.mission, (c.vie.get("quarts") or {}).get("voyage")
    n, m["duree"] = duree - m["duree"], duree
    if not voyage:
        return n
    if voyage["jours"] >= m["duree"] - n - m["jours"]:  # la dernière partie du trajet, jusqu'à l'arrivée
        voyage["jours"] = max(1, voyage["jours"] + n)
    return 0


def virer(c, moteur, allure, discret=False):
    """Applique une des suites() et rend le nouveau plan."""
    if not c.mission:
        raise Interdit("À quai, choisissez avec : vol MOTEUR ALLURE.")
    if _reste_des_etapes(c):
        raise Interdit("Votre route passe par des étapes. Pour la changer : route.")
    p = next((p for p in suites(c) if (p["moteur"], p["allure"]) == (moteur, allure)), None)
    if not p:
        raise Interdit("Cette façon de voler n'existe pas en route. Tapez vol.")
    if p["refus"]:
        raise Interdit(f"Impossible, {p['refus']}.")
    m, avant = c.mission, reste(c)
    m["brule"] = {k: round(n - avant[k], 3) for k, n in c.vaisseau.carburants().items()}
    morceaux, loins = p.pop("suite")
    reste_jours = p["jours"] - m["jours"]
    k = reste_jours / (sum(x["jours"] for x in morceaux) + sum(x["jours"] for t in loins for x in t["phases"]))
    ici, passe = situer(m["plan"], instant(c))["troncon"], _passe(m["plan"], instant(c), m["jours"])
    if len(passe) <= ici:  # rien de fait sur ce tronçon
        passe.append({"ua": m["plan"]["vol"][ici]["ua"], "phases": []})
    ralentir = lambda x: {**x, "jours": x["jours"] * k, "de": x["de"] / k, "a": x["a"] / k}  # l'arrondi au jour entier
    passe[ici]["phases"] += [ralentir(x) for x in morceaux]
    p["vol"] = passe + [{**t, "phases": [ralentir(x) for x in t["phases"]]} for t in loins]
    p["pousse"] = caracteristiques(c, moteur)["poussee"]
    m["plan"], retard = p, _decaler(c, p["jours"])
    _enfreindre(c, p)
    for k in ("arrivee", "porte", "etape", "longue"):   # le pilote recalcule sa route
        (c.vie.get("solaire") or {}).pop(k, None)
    m["effort"] = situer(p, m["jours"])["effort"]
    if discret:
        m["retard"] = m.get("retard", 0) + retard
        return p
    c.noter(f"En route, on change : {PROPULSIONS[moteur]['nom'].lower()}, {ALLURES[allure]['nom'].lower()}. Arrivée dans {reste_jours} jour{'s' * (reste_jours > 1)}.")
    return p


def surveiller(c):
    """Chaque jour de route : les moteurs s'usent, et si la poussée baisse, le vol suit."""
    m = c.mission
    if not (m and m.get("plan") and m["plan"].get("vol")):
        return
    plan = m["plan"]
    if not (getattr(c, "bord3d", None) is not None and "quarts" in c.vie):
        AC.traverser(c, efforts(plan, (m["jours"] - 1) * min(1, plan["jours"] / max(1, m["duree"])), instant(c)))
    ici, types = situer(plan, instant(c)), PROPULSIONS[plan["moteur"]]["tuiles"]
    if ici["acceleration"]:
        M.user(c, types, 1)
    if c.jour % 30 == 0 and M.irradies(c.vaisseau) and H.tirage(c.graine, "rayons", c.jour) % 4 == 0:
        nom = sorted(c.equipage)[H.tirage(c.graine, "irradie", c.jour) % len(c.equipage)] if c.equipage else None
        if nom:
            INF.marquer(c, nom, P.repos(c, nom, 5))
            c.noter(f"{nom} dort trop près d'une machine qui rayonne. Quelques jours à l'infirmerie.")
    prevu = plan.setdefault("pousse", caracteristiques(c, plan["moteur"])["poussee"])
    force = caracteristiques(c, plan["moteur"])["poussee"] if _tuiles(c.vaisseau, plan["moteur"]) else 0.0
    if not prevu and force:  # réparé en route
        prevu = plan["pousse"] = force
    if force >= 0.93 * prevu or ici["phase"] == "mise en orbite":
        return
    possibles = [p for p in suites(c) if not p["refus"]]
    meme = [p for p in possibles if (p["moteur"], p["allure"]) == (plan["moteur"], plan["allure"])]
    perte = f"{100 * (1 - force / prevu):.0f} % de poussée en moins"
    if force and _reste_des_etapes(c):   # le pilote refait sa route à chaque étape, et recule l'arrivée s'il le faut
        plan["pousse"] = force
        c.noter(f"{PROPULSIONS[plan['moteur']]['nom']} : {perte}. Il reste des étapes à faire : revoyez la route.")
        return
    if possibles:
        avant = m["duree"]
        p = virer(c, *((meme or possibles)[0][k] for k in ("moteur", "allure")), discret=True)
        c.noter(f"{PROPULSIONS[plan['moteur']]['nom']} : {perte}. " + (f"On finit avec : {PROPULSIONS[p['moteur']]['nom'].lower()}. " if p["moteur"] != plan["moteur"] else "") + (f"Arrivée retardée de {p['jours'] - avant} jour(s)." if p["jours"] > avant else "L'arrivée ne change pas."))
        return
    plan["pousse"] = force  # on ne peut plus s'arrêter à temps : on dépasse, on freine, on revient
    x = max((caracteristiques(c, k)["poussee"] for k in moteurs(c.vaisseau)), default=0.0) / masse(c)
    v = ici["vitesse"] * 1000
    jours = min(200, ceil((v / x + 2 * sqrt(max(0.0, v * v / 2 / x - ici["reste"] * UA) / x)) / JOUR)) if x else 60
    retard = max(1, jours - (m["duree"] - m["jours"]))
    m["retard"] = m.get("retard", 0) + _decaler(c, m["duree"] + retard)
    c.noter(f"{PROPULSIONS[plan['moteur']]['nom']} : {perte}. " + (f"On passera devant {m['contenu']['vers']} sans pouvoir s'arrêter, puis il faudra revenir : {retard} jour(s) de plus." if x else f"On dérive. Un remorqueur arrive, dans {retard} jour(s)."))


def prochain_depart(c, mission, jours=800, pas=5):
    """Dans combien de jours ce vaisseau, chargé comme aujourd'hui, pourra faire ce voyage. 0 : tout de suite. None : pas avant `jours`.
    Les planètes tournent, et la Lune aussi : une route fermée aujourd'hui peut s'ouvrir dans quelques semaines, ou dans deux ans."""
    cle = (c.graine, mission["de"], mission["vers"], str(mission.get("troncons")), mission.get("ua"), mission.get("passagers", 0), c.jour, round(masse(c)), round(c.autonomie(mission)))
    if cle not in _DEPARTS:
        if len(_DEPARTS) >= 50:
            _DEPARTS.clear()
        jour, elans = c.jour, [_elan_de_route(c, k) for k in moteurs(c.vaisseau)]
        budget, vivres, direct = max(elans, default=0.0), c.autonomie(mission), not mission.get("ua") and not mission.get("troncons") and mission["de"] != mission["vers"]
        try:
            for attente in range(0, jours + 1, pas):
                c.jour = jour + attente
                if direct and 0.7 * _moindre_elan(c, mission, vivres) > budget:
                    continue   # très loin du compte : inutile de chercher la route
                if any(not p["refus"] for p in plans(c, mission)):
                    break
            else:
                attente = None
        finally:
            c.jour = jour
        _DEPARTS[cle] = attente
    return _DEPARTS[cle]


def meilleur_depart(c, mission, jours=800, pas=20):
    """Dans combien de jours, à peu près, ce trajet demandera le moins d'élan. Sans regarder le vaisseau, donc vite."""
    if mission.get("ua") or mission.get("troncons") or mission["de"] == mission["vers"]:
        return None
    cle = (c.graine, mission["de"], mission["vers"], c.jour, "au mieux")
    if cle not in _DEPARTS:
        jour, elans = c.jour, []
        try:
            for attente in range(0, jours + 1, pas):
                c.jour = jour + attente
                elans.append((_moindre_elan(c, mission, 450), attente))
        finally:
            c.jour = jour
        _DEPARTS[cle] = min(elans)[1]
    return _DEPARTS[cle]


_DEPARTS = {}


def _elan_de_route(c, k):
    """m/s que ce moteur peut donner avec tout ce qu'il y a dans ses réservoirs. inf s'il n'en a pas besoin."""
    m = masse(c)
    return max(y["ejection"] * 1000 * log(m / (m - min(MARGE * y["tonnes"], 0.95 * m))) if y["carburant"] and k not in SANS_PORT else inf for y in usages(caracteristiques(c, k)))


def _moindre_elan(c, mission, vivres):
    """m/s qu'il faudrait au moins, à un moteur sans limite, pour partir aujourd'hui et arriver avant la fin des vivres."""
    from .bord3d import _port
    p, v = _port(c, mission["de"], c.jour)
    r, d = inf, 1.0
    while d < max(2, vivres):
        port, vport = _port(c, mission["vers"], c.jour + d)
        r = min(r, 1000 * sum(TF.deux_poussees(tuple(p), tuple(v), tuple(port), tuple(vport), d * JOUR, 1000.0)[:2]))
        d *= 1.2
    return r
