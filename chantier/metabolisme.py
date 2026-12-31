"""Réserves physiologiques complémentaires du corps canonique.
Indices normalisés, pas d'analyses sanguines en unités cliniques.
"""
JOUR=1440
CHARGES=("charge_acide","charge_renale","charge_hepatique","charge_electrolytique","desequilibre_glycemique")


def actif(p):
    return any(abs(p.get(k,0.))>1e-8 for k in CHARGES)


def _approcher(p,cle,cible,rythme):
    avant=p.get(cle,0.)
    v=avant+(cible-avant)*rythme/JOUR
    v=0. if abs(v)<1e-8 else max(-1.,min(1.,v))
    if v or cle in p:p[cle]=v

def perte_sang(p,ml):
    """Perte proportionnelle de globules et de volume lors de l'hémorragie."""
    volume=p["sang_ml"]
    if volume<=0:return
    masse=p.get("masse_erythrocytaire",volume/p["sang_total_ml"])
    p["masse_erythrocytaire"]=max(0.,masse*(1-min(1.,ml/volume)))

def transport(p):
    """Hémodilution après remplacement du volume, sans compter deux fois
    l'hémorragie : la volémie est déjà traitée par sante._circulation.
    """
    if "masse_erythrocytaire" not in p:return 1.
    volume=p["sang_ml"]/p["sang_total_ml"]
    return min(1.,max(0.,p["masse_erythrocytaire"]/max(1e-9,volume)))

def avancer(p,rein,foie):
    if "masse_erythrocytaire" in p:
        carences=p.get("carences_nutritionnelles",{})
        ressources=1-min(1.,max(carences.get(k,0) for k in ("fer","vitamine_b12","folates","proteines"))/1000.)
        gain=.007/JOUR*ressources*min(1.,p["nutrition"]/750)*max(0.,rein)
        p["masse_erythrocytaire"]=min(1.,p["masse_erythrocytaire"]+gain)
    # Accumulation métabolique en cas d'insuffisance réelle ou d'hypoxie.
    # Les états équilibrés restent à zéro, sans pathologie spontanée.
    stress=max(0.,(500-p.get("o2_cellulaire",1000))/500)
    soif=min(1.,max(0.,p.get("soif",0))/4)
    for cle,source,elimination in (
        ("charge_acide",stress+max(0.,.45-rein),.4*rein),
        ("charge_renale",max(0.,.5-rein)+.3*soif,.4*rein),
        ("charge_hepatique",max(0.,.5-foie),.4*foie)):
        avant=p.get(cle,0.)
        v=max(0.,min(1.,avant+(source-elimination*avant)/JOUR))
        if v>1e-8 or cle in p:p[cle]=v
    # Déséquilibres distincts de la dette hydrique et du diagnostic de diabète.
    # Ce sont des indices fonctionnels fictifs ; pas des mmol/L ni une glycémie.
    # Les apports et la clairance sont les mêmes que dans le corps canonique.
    cible_electro=min(1.,max(0.,soif-.15)+max(0.,.5-rein))
    _approcher(p,"charge_electrolytique",cible_electro,.9)
    diabete=max((m["gravite"]/1000 for m in p.get("maladies",())
                 if m.get("active") and m["type"]=="diabete"),default=0.)
    reserve_basse=max(0.,(350-p["nutrition"])/350)
    cible_glyc=max(-1.,min(1.,diabete*.85-reserve_basse))
    _approcher(p,"desequilibre_glycemique",cible_glyc,1.8)


def symptomes(p):
    # Ne pas révéler le diagnostic à partir d'une simple observation.
    e=max(0.,p.get("charge_electrolytique",0.))
    g=abs(p.get("desequilibre_glycemique",0.))
    fatigue=max(0.,max(e,g)-.35)*450
    confusion=max(0.,g-.7)*350
    return {k:v for k,v in (("fatigue",fatigue),("confusion",confusion)) if v>0}


def facteurs(p):
    ac=p.get("charge_acide",0.)
    re=p.get("charge_renale",0.)
    he=p.get("charge_hepatique",0.)
    e=max(0.,p.get("charge_electrolytique",0.))
    g=abs(p.get("desequilibre_glycemique",0.))
    return {"transport_o2":transport(p),"circulation":(1-.15*ac)*(1-.12*e),
            "conscience":(1-.12*max(re,he))*(1-.18*g),
            "motricite":(1-.15*max(ac,re))*(1-.15*max(e,g))}
