"""Adaptations biologiques du corps : paramètres de simulation, non cliniques.

Repas possède les réserves alimentaires, santé possède les effets sur le corps.
Les adaptations sont sérialisées dans le corps existant, jamais dans un second registre.
"""
from .histoire import tirage
from math import exp, log

JOUR = 1440
# Excès persistants de nutriments : seuils relatifs de jeu, pas des posologies.
TOLERANCE = {"energie": 0.35, "sodium": 0.7, "proteines": 0.7,
             "vitamine_c": 2.0, "vitamine_d": 0.8, "fer": 0.8,
             "calcium": 0.8, "vitamine_b12": 3.0}

def borne(x):
    return min(1000.0, max(0.0, float(x)))

def nutrition(p, carences, excès):
    p["carences_nutritionnelles"] = {k: borne(v * 10) for k, v in carences.items()}
    p["exces_nutritionnels"] = {k: borne(v * 10) for k, v in excès.items()}

def facteurs(p):
    d = p.get("carences_nutritionnelles", {})
    e = p.get("exces_nutritionnels", {})
    def niveau(k):
        return d.get(k, 0) / 1000
    def trop(k):
        return e.get(k, 0) / 1000
    # L'énergie manque déjà via la faim. Ne pas appliquer un second malus.
    organes = p.get("reserve_organes", {})
    dose = p.get("dose_recente_mgy", 0)
    t = p.get("temperature_centrale", 37.)
    froid = min(.8, max(0., 35.-t)/8)
    chaud = min(.8, max(0., t-38.5)/5)
    decompression = min(.65, max(0., p.get("charge_decompression",0.)-50)/1000)
    sla = max((m["gravite"] for m in p.get("maladies", ()) if m["type"] == "sla" and m["active"]), default=0)/1000
    return {
        "respiration": (.7 + .3 * organes.get("poumons", 1000)/1000)*(1-.7*sla)*(1-.4*froid)*(1-.5*decompression),
        "conscience": (1-froid)*(1-chaud),
        "motricite": (1 - .35 * niveau("proteines")) * (1 - .3 * niveau("sodium"))
                     * (1 - .3 * max(niveau("vitamine_d"), niveau("calcium")))
                     * (1 - .25 * trop("sodium"))*(1-.5*froid)*(1-.4*chaud)*(1-decompression),
        "cognition": (1 - .35 * niveau("vitamine_b12")) * (1 - .2 * niveau("sodium")),
        "transport_o2": 1 - .40 * max(niveau("fer"), niveau("vitamine_b12")),
        "coagulation": 1 - .25 * niveau("vitamine_c"),
        "cicatrisation": (1 - .40 * niveau("proteines")) * (1 - .35 * niveau("vitamine_c")),
        "immunite": (1 - .3 * max(niveau("proteines"), niveau("vitamine_c"))) * (1 - min(.7, max(0., dose-500)/3000)),
        "clairance_renale": (.6 + .4 * organes.get("reins", 1000)/1000) * (1 - .25 * trop("calcium")) * (1 - .3 * trop("vitamine_d"))
                            * (1 - .15 * trop("proteines")),
        "clairance_hepatique": (.7 + .3 * organes.get("foie", 1000)/1000) * (1 - .3 * trop("fer")),
        "digestion": 1 - .2 * trop("vitamine_c"),
        "circulation": (.7 + .3 * organes.get("coeur", 1000)/1000) * (1 - .15 * trop("energie")) * (1 - .2 * trop("sodium")),
    }

ORGANE_USURE = {"coeur": .012, "poumons": .016, "reins": .022, "foie": .008}


def reserve_initiale(age, organe, constitution=500):
    """Intégrale de la même loi d’usure que celle des journées vécues.
    Variabilité individuelle bornée ; indice de réserve de jeu, pas un biomarqueur.
    """
    pente = ORGANE_USURE[organe] * (.75 + .5*(1000-constitution)/1000)
    perte = pente * 365.25 * max(0., age-40)**2 / 60.
    return max(300., 1000.-perte)


def initialiser(p, age):
    p.setdefault("age_initial", max(18.0, float(age)))
    p.setdefault("age_biologique", p["age_initial"])
    p.setdefault("minute_biologique", p["minute"])
    p.setdefault("densite_osseuse", max(350., 1000.-.003*365.25*max(0., p["age_initial"]-50)**2/2))
    p.setdefault("adaptation_gravite", 1000.0)
    # La liste maladies de santé est seule propriétaire des pathologies.
    p.setdefault("rehabilitation", {})
    p.setdefault("reserve_organes", {k: reserve_initiale(p["age_initial"], k, p.get("constitution",500)) for k in ORGANE_USURE})
    # Migrer une seule fois les corps créés par l’ancien modèle, sans rétablir les réserves perdues.
    if not p.get("reserve_age_v2"):
        for k in ORGANE_USURE:
            p["reserve_organes"][k] = min(p["reserve_organes"].get(k,1000.), reserve_initiale(p["age_biologique"], k, p.get("constitution",500)))
        p["reserve_age_v2"] = True
    p.setdefault("profil_sommeil", {"besoin_heures": 7. + 2.*p.get("constitution",500)/1000})

def journee(c, nom, p, minute):
    if "age_initial" not in p or p.get("decede"):
        return
    debut = p["minute_biologique"]
    while debut + JOUR <= minute:
        debut += JOUR
        gravite = p.get("environnement", {}).get("gravite", 1000)
        p["age_biologique"] += 1 / 365.25
        if "dose_recente_mgy" in p:
            p["dose_recente_mgy"] *= exp(-1/14)
        age = p["age_biologique"]
        for organe, vitesse in ORGANE_USURE.items():
            reserves = p.setdefault("reserve_organes", {})
            vitesse *= .75+.5*(1000-p.get("constitution",500))/1000
            reserves[organe] = borne(reserves.get(organe,1000.) - vitesse*max(0,age-40)/30)
        p["densite_osseuse"] = borne(p["densite_osseuse"] + (-.35 if gravite < 200 else .08)
                                    - max(0, age - 50) * .003)
        cible = min(1000, gravite)
        p["adaptation_gravite"] += (cible - p["adaptation_gravite"]) * .025
        from . import sante as SA
        anciennes = p.pop("neurodegeneration", {})
        for maladie, seuil, progression in (("alzheimer", 65, .12), ("parkinson", 60, .10), ("sla", 45, .35)):
            fiche = next((m for m in p["maladies"] if m["type"] == maladie and m["active"]), None)
            if fiche:
                fiche["gravite"] = borne(fiche["gravite"] + progression)
            elif maladie in anciennes:
                SA.maladie(c, nom, maladie, max(1, round(anciennes[maladie])), p["minute"], etiologie="neurodegeneration")
            elif age > seuil and tirage(c.graine, "neurodegeneration", nom, maladie, debut) % 1000000 < min(150, (age-seuil)*2):
                SA.maladie(c, nom, maladie, 1, p["minute"], etiologie="neurodegeneration")
        p["minute_biologique"] = debut

def capacites(p, valeurs):
    age = p.get("age_biologique", 30)
    usure = min(.55, max(0, age - 45) * .006)
    neuro = {m["type"]: m["gravite"] for m in p.get("maladies", ()) if m["active"]}
    neuro.update({k:v for k,v in p.get("neurodegeneration", {}).items() if k not in neuro})
    alz = neuro.get("alzheimer", 0) / 1000
    park = neuro.get("parkinson", 0) / 1000
    sla = neuro.get("sla", 0) / 1000
    facteurs = {"mobilite": (1-usure)*(1-.6*park)*(1-.8*sla),
                "manipulation": (1-usure)*(1-.6*park)*(1-.8*sla),
                "equilibre": (1-usure)*(1-.6*park),
                "cognition": (1-.7*alz), "memoire": (1-.85*alz),
                "communication": (1-.5*alz)*(1-.5*sla)}
    for k, f in facteurs.items():
        valeurs[k] = round(valeurs[k]*f)
    compensation = p.get("compensation", {})
    for k in ("mobilite", "manipulation", "equilibre", "communication"):
        if 0 < valeurs[k] < 1000:
            pratique = compensation.get("fonctionnel", 0)
            if k in ("manipulation", "communication"):
                pratique += compensation.get("neurologique", 0)
            if p.get("protheses"):
                pratique += compensation.get("technologique", 0)
            valeurs[k] = min(1000, round(valeurs[k] + (1000-valeurs[k]) * min(.25, pratique/800)))
    return valeurs

def rehabiliter(p, domaine, minutes, qualite):
    """Séance effective : l'entraînement ne ressuscite aucun tissu détruit."""
    if domaine not in ("musculaire", "osseux", "fonctionnel", "neurologique", "professionnel", "technologique"):
        raise ValueError("Domaine de rééducation inconnu")
    if minutes <= 0 or p.get("decede"):
        return False
    gain = min(minutes, 120) / 60 * max(0, min(1000, qualite)) / 1000
    suivi = p.setdefault("rehabilitation", {})
    suivi[domaine] = suivi.get(domaine, 0) + gain
    if domaine == "musculaire":
        for k, v in p.get("atrophies", {}).items():
            p["atrophies"][k] = max(0, v - gain * 2)
    elif domaine == "osseux" and "densite_osseuse" in p:
        p["densite_osseuse"] = borne(p["densite_osseuse"] + gain * .1)
    elif domaine in ("fonctionnel", "neurologique", "professionnel", "technologique"):
        compensation = p.setdefault("compensation", {})
        compensation[domaine] = min(100.0, compensation.get(domaine, 0) + gain * .2)
    return True


def sursaturation(tension, azote, pression, charge, duree, tau=60., elimination=120.):
    """Solution de dN/dt=(Nair-N)/tau et dC/dt=-C/elimination+max(N-P,0)/30000.
    Intégrale exacte par morceaux (le gradient peut traverser zéro une fois).
    Les unités de C sont celles du jeu. Sans arrondi ni écrêtage intermédiaire.
    """
    if duree < 0 or tau <= 0 or elimination <= 0:
        raise ValueError("Durée ou constante invalide")
    a, b = azote-pression, tension-azote
    finale = azote+b*exp(-duree/tau)
    debut, fin = 0., duree
    g0, g1 = tension-pression, finale-pression
    if g0 <= 0 and g1 <= 0:
        return finale, charge*exp(-duree/elimination)
    if g0*g1 < 0 and b:
        croisement = max(0., min(duree, -tau*log(-a/b)))
        if g0 > 0:
            fin = croisement
        else:
            debut = croisement
    k = 1/elimination-1/tau
    i1 = elimination*(exp((fin-duree)/elimination)-exp((debut-duree)/elimination))
    i2 = exp(-duree/elimination)*((exp(k*fin)-exp(k*debut))/k if abs(k)>1e-12 else fin-debut)
    return finale, max(0., charge*exp(-duree/elimination)+(a*i1+b*i2)/30000.)


def pression(c, nom, p, pascals, *, minutes=1., azote_pa=None):
    """Pression absolue reçue du moteur, sans refaire sa simulation."""
    from . import sante as SA
    avant = p.get("pression_pa", pascals)
    p["pression_pa"] = pascals
    chute = avant - pascals
    if chute > 40000 and chute/max(.01, minutes) > 20000 and pascals < 30000 and not p["decede"]:
        SA.evenement(c, nom, f"barotrauma|{p['minute']}", "oreille_gauche", "contondant",
                     min(700, round(chute/150)), "organe", p["minute"], etiologie="depressurisation")
    if azote_pa is not None and minutes > 0:
        # Un compartiment tissulaire réduit : pression partielle réelle du N2.
        # Indicateur de sursaturation, pas un calculateur de plongée ni un seuil clinique.
        tension = p.get("azote_tissulaire_pa", azote_pa)
        nouvelle, charge = sursaturation(tension, azote_pa, pascals, p.get("charge_decompression",0.), minutes)
        p["azote_tissulaire_pa"] = nouvelle
        p["charge_decompression"] = charge

def irradier(p, dose_mgy):
    """Dose absorbée fournie par le milieu, en mGy ; aucune source inventée."""
    if dose_mgy < 0:
        raise ValueError("Dose négative")
    p["dose_cumulee_mgy"] = p.get("dose_cumulee_mgy", 0.0) + dose_mgy
    p["dose_recente_mgy"] = p.get("dose_recente_mgy", 0.0) + dose_mgy


def temperature(p, ambiante, minutes, *, effort=0.):
    """Compartiment thermique central réduit : la température de l'air n'est pas celle du corps.
    Les coefficients de transfert sont des paramètres de jeu, non un modèle clinique.
    """
    if minutes < 0:
        raise ValueError("Durée négative")
    effort = min(1., max(0., effort))
    deshydratation = min(1., p.get("soif",0.)/3.)
    # L’effort produit de la chaleur ; la déshydratation limite la dissipation.
    cible = (37. + .22*max(0., ambiante-30.)*(1+.7*deshydratation)
             - .28*max(0., 16.-ambiante)*(1-.35*effort)
             + .6*effort*max(0., min(1., (ambiante-20.)/12.)))
    actuelle = p.get("temperature_centrale", 37.)
    p["temperature_centrale"] = actuelle + (cible-actuelle)*(1-exp(-minutes/120.))
    return p["temperature_centrale"]


def blindage_directionnel(plan, case):
    """Masse surfacique ajoutée réellement présente dans les six directions.
    kg / m² -> g / cm². Pas de modification du moteur de construction.
    """
    from .spatial3d import AXES, PAS
    masses = []
    for direction in AXES:
        position = tuple(case)
        masse = 0.
        while position in plan.cases:
            cellule = plan.cases[position]
            masse += max(0., cellule.blindage_kg) * max(0., cellule.etat)/1000
            position = tuple(a+b for a,b in zip(position,direction))
        masses.append(masse/(10*PAS*PAS))
    return masses


def rayonnement(c, p, minutes, *, nom=None):
    """Ordre de grandeur GCR en transit, référence MSL/RAD 0,48 mGy/j.
    Pas de météo solaire ni de transport de particules : ne pas inventer une précision.
    """
    if getattr(c, "mission", None) and minutes > 0:
        facteur = 1.
        sim = getattr(c, "bord3d", None)
        personne = sim.plan.gens.get(nom) if sim is not None and nom else None
        if personne is not None:
            masses = blindage_directionnel(sim.plan, personne.case)
            # Proxy d’équilibrage faible et borné sur le débit de référence déjà
            # mesuré derrière un blindage. Le transport des GCR/secondaires reste absent.
            facteur = max(.7, sum(exp(-.01*x) for x in masses)/len(masses))
        irradier(p, .48*minutes/JOUR*facteur)
