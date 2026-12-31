"""Bilan massique de l'eau atmosphérique, indépendant des gaz secs historiques.
kg, m³, secondes, °C, Pa. Pas de second stock d'eau potable.
"""
from math import exp,expm1,log
from . import calibration_sante as CAL
R_VAPEUR=461.5
def saturation(t):
    """Pression de saturation Buck (1981), sur eau ou glace, Pa."""
    t=max(-80.,min(80.,float(t)))
    if t<0:return 611.15*exp((23.036-t/333.7)*t/(279.82+t))
    return 611.21*exp((18.678-t/234.5)*t/(257.14+t))
def masse_saturation(t,volume):
    return saturation(t)*volume/(R_VAPEUR*(max(-80.,min(80.,t))+273.15))
def masse_reference(t,volume):
    return CAL.HR_REFERENCE*masse_saturation(t,volume)
def relatif(m,t,volume):
    return max(0.,m)/masse_saturation(t,volume) if volume>0 else None
def _solution(m,s,k,dt):
    if k<=1e-15:return m+s*dt,m*dt+s*dt*dt/2
    eq=s/k
    d=-expm1(-k*dt)
    return m+(eq-m)*d,eq*dt+(m-eq)*d/k
def bilan(m,source,fuite,recycle,cible,sat,dt):
    """Évolution exacte à source, température et services constants.
    dm/dt=source-fuite*m-recycle*max(0,m-cible), saturation avec condensat.
    Renvoie vapeur, fuite, condensat ; conserve la masse à l'arrondi près.
    """
    if min(m,source,fuite,recycle,cible,sat,dt)<0 or cible>sat:raise ValueError("Humidité invalide")
    initial=m
    m=min(m,sat)
    perte=0.;reste=dt
    while reste>1e-9:
        vitesse=source-fuite*m-recycle*max(0.,m-cible)
        if m>=sat and vitesse>=0:
            perte+=fuite*sat*reste
            break
        actif=m>cible or (m>=cible and vitesse>0)
        k=fuite+(recycle if actif else 0.)
        s=source+(recycle*cible if actif else 0.)
        fin,_=_solution(m,s,k,reste)
        seuil=sat if actif and fin>sat else cible if (actif and fin<cible or not actif and fin>cible) else None
        h=reste
        if seuil is not None:
            if k<=1e-15:h=(seuil-m)/s if s else reste
            else:
                eq=s/k
                h=-log((seuil-eq)/(m-eq))/k
            h=max(0.,min(reste,h))
        fin,integ=_solution(m,s,k,h)
        perte+=fuite*integ
        reste-=h
        m=seuil if seuil is not None else fin
        if seuil is None:break
        if h<1e-12 and reste>0: # arrondi au seuil ; ne pas boucler indéfiniment
            m=max(0.,min(sat,m+(1e-12 if vitesse>0 else -1e-12)))
    condensat=max(0.,initial+source*dt-m-perte)
    return max(0.,m),max(0.,perte),condensat

def zone(sim,z,dt,cons_o2,occupants,recycle,latent,volume):
    """Eau métabolique dérivée de l'O2 effectivement consommé ; eau latente
    provenant exclusivement de l'allocation déjà débitée dans eau.journee.
    Les recycleurs d'air alimentés condensent ; l'eau récupérée reste usée.
    """
    n=len(z)
    if not n:return
    t=sum(sim.temperature_air.get(c,20.) for c in z)/n
    sat=masse_saturation(t,volume*n)
    ancien=sum(sim.vapeur.get(c,0.) for c in z)
    source=(cons_o2*CAL.EAU_METABOLIQUE_JOUR/.84+latent)/dt if dt>0 else 0.
    k=sim.fuites[sim.zone_case[z[0]]]/(4*n)
    # Débit réduit d'un échangeur condenseur couplé au recycleur actif.
    m,perte,cond=bilan(ancien,source,k,max(0.,recycle)/(600*n),CAL.HR_REFERENCE*sat,sat,dt)
    for c in z:sim.vapeur[c]=m/n
    sim.condensat+=cond
    sim.perte_vapeur+=perte
