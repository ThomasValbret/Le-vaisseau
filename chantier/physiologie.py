"""Adaptations biologiques du corps : paramètres de simulation, non cliniques.

Repas possède les réserves alimentaires, santé possède les effets sur le corps.
Les adaptations sont sérialisées dans le corps existant, jamais dans un second registre.
"""
from .histoire import tirage
from math import exp, log, sqrt
from . import calibration_sante as CAL, rayonnement as RAD

JOUR = 1440
# Excès persistants de nutriments : seuils relatifs de jeu, pas des posologies.
TOLERANCE = {"energie": 0.35, "sodium": 0.7, "proteines": 0.7,
             "vitamine_c": 2.0, "vitamine_d": 0.8, "fer": 0.8,
             "calcium": 0.8, "vitamine_b12": 3.0, "folates": 1.0}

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
    g = p.get("environnement",{}).get("gravite",1000)
    reexposition = max(0.,g-p.get("adaptation_gravite",1000))/1000.
    orthostase = min(.6,reexposition*p.get("deconditionnement_cardio",0.)/1000.)
    sla = max((m["gravite"] for m in p.get("maladies", ()) if m["type"] == "sla" and m["active"]), default=0)/1000
    return {
        "respiration": (.7 + .3 * organes.get("poumons", 1000)/1000)*(1-.7*sla)*(1-.4*froid)*(1-.5*decompression),
        "conscience": (1-froid)*(1-chaud)*(1-.4*orthostase),
        "motricite": (1 - .35 * niveau("proteines")) * (1 - .3 * niveau("sodium"))
                     * (1 - .3 * max(niveau("vitamine_d"), niveau("calcium")))
                     * (1 - .25 * trop("sodium"))*(1-.5*froid)*(1-.4*chaud)*(1-decompression),
        "cognition": (1 - .35 * niveau("vitamine_b12")) * (1 - .2 * niveau("sodium")),
        "transport_o2": 1 - .40 * max(niveau("fer"), niveau("vitamine_b12"),niveau("folates")),
        "coagulation": 1 - .25 * niveau("vitamine_c"),
        "cicatrisation": (1 - .40 * niveau("proteines")) * (1 - .35 * niveau("vitamine_c")),
        "immunite": (1 - .3 * max(niveau("proteines"), niveau("vitamine_c"))) * (1 - min(.7, max(0., dose-500)/3000)),
        "clairance_renale": (.6 + .4 * organes.get("reins", 1000)/1000) * (1 - .25 * trop("calcium")) * (1 - .3 * trop("vitamine_d"))
                            * (1 - .15 * trop("proteines")),
        "clairance_hepatique": (.7 + .3 * organes.get("foie", 1000)/1000) * (1 - .3 * trop("fer")),
        "digestion": 1 - .2 * trop("vitamine_c"),
        "circulation": (.7 + .3 * organes.get("coeur", 1000)/1000) * (1 - .15 * trop("energie")) * (1 - .2 * trop("sodium"))*(1-orthostase),
    }

ORGANE_USURE = {"coeur": .012, "poumons": .016, "reins": .022, "foie": .008}


def reserve_initiale(age, organe, constitution=500):
    """Intégrale de la même loi d’usure que celle des journées vécues.
    Variabilité individuelle bornée ; indice de réserve de jeu, pas un biomarqueur.
    """
    pente = ORGANE_USURE[organe] * (.75 + .5*(1000-constitution)/1000)
    perte = pente * 365.25 * max(0., age-40)**2 / 60.
    return max(300., 1000.-perte)


def initialiser(p, age, *, graine=None, nom=None):
    p.setdefault("age_initial", max(0.0 if p.get("naissance_bord") else 18.0, float(age)))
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
    if "profil_sommeil" not in p:
        besoin = 8. if graine is None else 7. + (tirage(graine,"besoin_sommeil",nom)%2001)/1000.
        phase = 0 if graine is None else tirage(graine,"chronotype",nom)%181-90
        p["profil_sommeil"] = {"besoin_heures":besoin,"chronotype":phase}
    p.setdefault("deconditionnement_cardio",0.)
    p.setdefault("deficit_charge_g",0.)
    p.setdefault("exercice_charge_g",0.)

def accumuler_gravite(p, minutes):
    """Déficit mécanique intégré sur la journée ; le temps sauté à 1g vaut zéro."""
    if "age_initial" in p and not p.get("decede"):
        g=max(0.,min(1000.,p.get("environnement",{}).get("gravite",1000)))
        p["deficit_charge_g"]=p.get("deficit_charge_g",0.)+minutes*(1-g/1000.)


def journee(c, nom, p, minute):
    if "age_initial" not in p or p.get("decede"):
        return
    debut = p["minute_biologique"]
    while debut + JOUR <= minute:
        debut += JOUR
        deficit=min(1.,p.pop("deficit_charge_g",0.)/JOUR)
        exercice=min(1.,p.pop("exercice_charge_g",0.)/60.)
        gravite=1000.*(1-deficit)
        p["age_biologique"] += 1 / 365.25
        if p.get("genome"):
            from . import genetique as GEN
            GEN.manifestations(c,nom,p,p["age_biologique"])
        if "dose_recente_mgy" in p:
            p["dose_recente_mgy"] *= exp(-1/14)
        age = p["age_biologique"]
        for organe, vitesse in ORGANE_USURE.items():
            reserves = p.setdefault("reserve_organes", {})
            vitesse *= .75+.5*(1000-p.get("constitution",500))/1000
            reserves[organe] = borne(reserves.get(organe,1000.) - vitesse*max(0,age-40)/30)
        # NASA : ordre de grandeur 1–1,5 %/mois pour os porteurs sans contre-mesure.
        # L’exercice réduit la perte, sans la faire disparaître automatiquement.
        p["densite_osseuse"]=borne(p["densite_osseuse"]-CAL.PERTE_OS_JOUR*deficit*(1-.65*exercice)+.08*(1-deficit)-max(0,age-50)*.003)
        cardio=p.get("deconditionnement_cardio",0.)
        p["deconditionnement_cardio"]=borne(cardio+4*deficit*(1-.5*exercice)-2*(1-deficit))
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
        _risque_radiation(c,nom,p,debut)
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
    for k in ("mobilite", "manipulation", "equilibre", "communication", "cognition", "memoire"):
        if 0 < valeurs[k] < 1000:
            pratique = p.get("compensation_cible",{}).get(k,0.)
            if k not in ("cognition","memoire"):
                pratique += compensation.get("fonctionnel", 0)
            if k in ("manipulation", "communication"):
                pratique += compensation.get("neurologique", 0)
            if p.get("protheses"):
                pratique += compensation.get("technologique", 0)
            valeurs[k] = min(1000, round(valeurs[k] + (1000-valeurs[k]) * min(.25, pratique/800)))
    return valeurs

def rehabiliter(p, domaine, minutes, qualite, *, cible=None):
    """Séance effective : l'entraînement ne ressuscite aucun tissu détruit."""
    if domaine not in ("musculaire", "osseux", "fonctionnel", "neurologique", "professionnel", "technologique"):
        raise ValueError("Domaine de rééducation inconnu")
    if minutes <= 0 or p.get("decede"):
        return False
    gain = min(minutes, 120) / 60 * max(0, min(1000, qualite)) / 1000
    suivi = p.setdefault("rehabilitation", {})
    suivi[domaine] = suivi.get(domaine, 0) + gain
    if domaine == "musculaire":
        p["exercice_charge_g"]=p.get("exercice_charge_g",0.)+min(minutes,120)*max(0,min(1000,qualite))/1000
        for k, v in p.get("atrophies", {}).items():
            p["atrophies"][k] = max(0, v - gain * 2)
    elif domaine == "osseux" and "densite_osseuse" in p:
        p["densite_osseuse"] = borne(p["densite_osseuse"] + gain * .1)
    elif domaine in ("fonctionnel", "neurologique", "professionnel", "technologique"):
        if cible:
            compensation = p.setdefault("compensation_professionnelle" if domaine=="professionnel" else "compensation_cible",{})
            compensation[cible] = min(100.,compensation.get(cible,0.)+gain*.2)
        else:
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


def temperature(p, ambiante, minutes, *, effort=0., isolation=0., humidite=None):
    """Compartiment thermique central réduit : la température de l'air n'est pas celle du corps.
    Les coefficients de transfert sont des paramètres de jeu, non un modèle clinique.
    """
    if minutes < 0:
        raise ValueError("Durée négative")
    effort = min(1., max(0., effort))
    deshydratation = min(1., p.get("soif",0.)/3.)
    isolation=max(0.,min(.8,isolation))
    # Une mesure absente (tenue fermée ou milieu non simulé) ne reçoit pas
    # une humidité fictive. Le facteur humide n’intervient que si connu.
    exces_humide=0. if humidite is None else max(0.,min(1.,humidite)-.5)
    if humidite is not None:p["humidite_exposition"]=max(0.,humidite)
    else:p.pop("humidite_exposition",None)
    # L’effort produit de la chaleur ; la déshydratation limite la dissipation.
    cible = (37. + .22*max(0., ambiante-30.)*(1+.7*deshydratation+.5*isolation+.5*exces_humide)
             - .28*max(0., 16.-ambiante)*(1-.35*effort)*(1-isolation)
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
        pas=getattr(plan,"pas",PAS)
        masses.append(masse/(10*pas*pas))
    return masses


UA=149597870700.

def evenement_solaire(graine,jour):
    """Météo fictive déterministe du monde, pas prévision réelle d’activité solaire."""
    cle=tirage(graine,"evenement_solaire",jour)
    if cle%1000>=4:
        return None
    duree=1+tirage(graine,"duree_solaire",jour)%3
    intensite=10.+tirage(graine,"intensite_solaire",jour)%191
    return (jour*JOUR,(jour+duree)*JOUR,intensite)

def fluence_solaire(graine,debut,minutes,ua=1.):
    if minutes<=0:
        return 0.
    fin=debut+minutes
    dose=0.
    for jour in range(int(debut//JOUR)-2,int(fin//JOUR)+1):
        e=evenement_solaire(graine,jour)
        if e:
            a,b,flux=e
            dose+=max(0.,min(fin,b)-max(debut,a))*flux/JOUR
    return dose/max(.3,ua)**2

def transport_reduit(masse):
    """Deux groupes : transmission primaire et production/atténuation secondaire.
    Coefficients d’équilibrage, pas transport Monte-Carlo ni section efficace réelle.
    Masse en g/cm² ajoutée au blindage du débit de référence.
    """
    x=max(0.,masse)
    gcr=exp(-.009*x)
    gcr_secondaire=.12*(1-exp(-.015*x))*exp(-.006*x)
    solaire=exp(-.09*x)
    solaire_secondaire=.08*(1-exp(-.09*x))*exp(-.03*x)
    return gcr,gcr_secondaire,solaire,solaire_secondaire

def debit_local(c,case,minute,minutes,*,ceinture=None):
    sim=getattr(c,"bord3d",None)
    pos=(c.vie.get("solaire") or {}).get("position")
    ua=sqrt(sum(x*x for x in pos))/UA if pos else 1.
    couches=((),)*6 if sim is None or case is None else RAD.couches_directionnelles(sim.plan,case)
    gcr=CAL.RAD_CROISIERE*minutes/JOUR
    solaire=fluence_solaire(c.graine,minute,minutes,ua)
    # Les GCR sont approchés isotropes ; les particules solaires principalement
    # incidentes dans la direction du Soleil réellement calculée par le vol.
    poids=[1/6]*6
    if sim is not None and pos and sqrt(sum(x*x for x in pos))>0:
        from .spatial3d import AXES,qrot,unit,dot
        q=sim.vol.attitude
        direction=qrot((q[0],-q[1],-q[2],-q[3]),unit(tuple(-x for x in pos)))
        bruts=[max(0.,dot(a,direction)) for a in AXES]
        total=sum(bruts)
        if total:
            poids=[x/total for x in bruts]
    if ceinture is None:
        jour=getattr(c,"jour",1)
        ceinture=RAD.ceintures(c,pos,pos,minutes,jour,jour)
    return RAD.doses(couches,gcr,solaire,ceinture,poids)

def rayonnement(c,p,minutes,*,nom=None,ceinture=None):
    if not getattr(c,"mission",None) or minutes<=0 or p.get("decede"):
        return
    sim=getattr(c,"bord3d",None)
    personne=sim.plan.gens.get(nom) if sim is not None and nom else None
    doses=debit_local(c,personne.case if personne is not None else None,p["minute"],minutes,ceinture=ceinture)
    total=sum(doses.values())
    if total>0:
        p.setdefault("premiere_irradiation",p["minute"])
        par_type=p.setdefault("dose_par_type_mgy",{})
        for k,v in doses.items():
            par_type[k]=par_type.get(k,0.)+v
        irradier(p,total)

def _risque_radiation(c,nom,p,minute):
    """Risque différé stochastique à latence minimale ; aucun cancer certain
    à une dose donnée. Coefficients de jeu et non prédiction épidémiologique.
    """
    if minute-p.get("premiere_irradiation",minute)<5*365*JOUR:
        return
    dose=p.get("dose_cumulee_mgy",0.)
    if dose<100 or any(m["type"]=="cancer_radio_induit" and m["active"] for m in p["maladies"]):
        return
    risque=min(.00005,dose/1000.*.03/(20*365.25))
    if tirage(c.graine,"cancer_radiation",nom,minute)%10000000<risque*10000000:
        from . import sante as SA
        SA.maladie(c,nom,"cancer_radio_induit",30,p["minute"],etiologie="rayonnements_cumules")

def mesurer_rayonnement(c,minutes,*,ceinture=None):
    sim=getattr(c,"bord3d",None)
    if sim is None or minutes<=0 or not c.mission:
        return
    minute=max((p["minute"] for p in (c.vie.get("sante") or {}).get("gens",{}).values() if not p.get("hors_bord")),default=(c.jour-1)*JOUR)
    for uid,m in sorted(sim.machines.items()):
        if m.objet.type!="dosimetre_medical" or m.objet.etat<500 or m.service<.8:
            continue
        d=debit_local(c,m.case,minute,minutes,ceinture=ceinture)
        e=c.vie.setdefault("rayonnement_bord",{"mesures":{},"alerte_jour":-1})
        e["mesures"][str(uid)]={"minute":minute,"debit_mgy_j":round(sum(d.values())*JOUR/minutes,3)}
        if (d["solaire"]+d["ceinture_protons"]+d["ceinture_electrons"])*JOUR/minutes>10 and e["alerte_jour"]!=minute//JOUR:
            e["alerte_jour"]=minute//JOUR
            c.noter("Le dosimètre signale un rayonnement élevé : cherchez une zone blindée.")
