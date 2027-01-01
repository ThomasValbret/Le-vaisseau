"""Transport multi-énergie déterministe et ceintures planétaires.
Portées proton eau dérivées des tables PSTAR (g/cm², MeV). Les matériaux
emploient un facteur d'équivalence eau approximatif ; électrons et ions
lourds sont des groupes réduits. Pas de calcul de dose clinique.
"""
from math import exp,log,sqrt
from functools import lru_cache
from . import calibration_sante as CAL
UA=149597870700.
# NIST PSTAR, valeurs arrondies en g/cm², interpolation log-log.
PORTEES=((10.,.123),(20.,.426),(30.,.885),(50.,2.227),(100.,7.718),(200.,25.96),(300.,51.45))
# Rapport de portée massique eau/matériau, hypothèses de premier ordre.
EQUIV={"acier":.78,"aluminium":.86,"titane":.80,"magnetique":.78,"regolithe":.9,"composite":1.0,"eau":1.0}
# énergie MeV, fraction du flux de dose de référence, espèce
SPECTRES={
 "gcr":((100.,.12,"p"),(300.,.28,"p"),(1000.,.40,"p"),(500.,.20,"ion")),
 "solaire":((20.,.25,"p"),(50.,.35,"p"),(100.,.25,"p"),(200.,.15,"p")),
 "ceinture_protons":((20.,.2,"p"),(50.,.3,"p"),(100.,.3,"p"),(200.,.2,"p")),
 "ceinture_electrons":((.5,.25,"e"),(1.,.35,"e"),(3.,.25,"e"),(10.,.15,"e")),
}
# rayon (m), enveloppes (Rmin,Rmax, proton mGy/j, électron mGy/j).
# Flux scénarisés : pas une carte mesurée ; l'absence de champ global exclut Mars/Vénus.
CEINTURES={
 "terre":(6371000.,((1.2,2.5,35.,3.),(3.,7.,1.,45.))),
 "jupiter":(69911000.,((1.2,6.,100.,1800.),(6.,15.,12.,300.),(15.,30.,2.,25.))),
 "saturne":(58232000.,((1.3,4.,8.,25.),(4.,12.,1.,10.))),
 "uranus":(25362000.,((1.3,5.,2.,12.),(5.,10.,.4,4.))),
 "neptune":(24622000.,((1.3,5.,2.,10.),(5.,10.,.3,3.))),
}
def _interp(x,table):
    x=max(1e-12,x)
    a,b=table[0],table[1]
    for i in range(len(table)-1):
        a,b=table[i:i+2]
        if x<=b[0]:break
    return exp(log(a[1])+log(x/a[0])*log(b[1]/a[1])/log(b[0]/a[0]))
def portee(energie,espece):
    if energie<=0:return 0.
    if espece=="e":
        # Approximation empirique de portée électronique, pas une table ESTAR.
        return .412*energie**(1.265-.0954*log(energie)) if energie<2.5 else .530*energie-.106
    return _interp(energie,PORTEES)*(.5 if espece=="ion" else 1.)
def energie_residuelle(energie,espece,masse):
    reste=portee(energie,espece)-max(0.,masse)
    if reste<=0:return 0.
    bas,haut=0.,energie
    for _ in range(28):
        milieu=(bas+haut)/2
        if portee(milieu,espece)<reste:bas=milieu
        else:haut=milieu
    return (bas+haut)/2
@lru_cache(8192)
def transfert(spectre,couches):
    """Fraction primaire, secondaire ; chaque couche consomme de l'énergie.
    Les secondaires représentent photons/neutrons issus de la perte primaire.
    """
    primaire=secondaire=0.
    for e,w,esp in SPECTRES[spectre]:
        restant=e;sec=0.
        for mat,m in couches:
            masse=max(0.,m)
            equiv=masse*EQUIV.get(mat,.85)
            apres=energie_residuelle(restant,esp,equiv) if restant else 0.
            # Rendement phénoménologique, plus élevé pour électrons dans métaux lourds.
            y=(.12 if esp=="e" else .08 if esp=="ion" else .04)*(1.3 if mat in ("acier","magnetique") else 1.)
            sec=sec*exp(-.025*masse)+(restant-apres)*y*exp(-.0125*masse)
            restant=apres
        primaire+=w*restant/e
        secondaire+=w*sec/e
    return primaire,secondaire

def couches_directionnelles(plan,case):
    """Parois uniques, masse réelle et matériau ; pas de double face partagée."""
    from . import parois as PA
    from .spatial3d import AXES,PAS
    area=getattr(plan,"pas",PAS)**2
    bornes=plan.bornes()
    murs=PA.surfaces_uniques(plan)
    resultat=[]
    for d in AXES:
        pos=tuple(case);couches=[]
        axe=next(i for i,v in enumerate(d) if v)
        while bornes[axe][0]<=pos[axe]<=bornes[axe][1]:
            cell=plan.cases.get(pos)
            if cell and cell.blindage_kg>0:
                couches.append((cell.materiau,cell.blindage_kg*cell.etat/1000/(10*area)))
            cle=PA.cle_paroi(pos,tuple(-v for v in d))
            mur=murs.get(cle)
            if mur:
                k,s=mur
                if s.ferme:
                    fiche=(PA.fiche_face if PA._representee_par_case(plan,k,s) else PA.fiche_paroi)(s.sorte,s.materiau,area)
                    couches.append((s.materiau,fiche["masse_surfacique"]*s.etat/1000/10))
            pos=tuple(a+b for a,b in zip(pos,d))
        # De l'extérieur vers la personne.
        resultat.append(tuple(reversed(couches)))
    return tuple(resultat)

def fraction_sphere(a,b,r):
    """Fraction exacte du segment linéaire située dans une sphère."""
    d=tuple(y-x for x,y in zip(a,b))
    A=sum(x*x for x in d)
    C=sum(x*x for x in a)-r*r
    if A==0:return float(C<=0)
    B=sum(x*y for x,y in zip(a,d))
    disc=B*B-A*C
    if disc<=0:return 0.
    h=sqrt(disc)
    lo=max(0.,(-B-h)/A);hi=min(1.,(-B+h)/A)
    return max(0.,hi-lo)
def dose_ceinture_segment(planete,a,b,minutes):
    rayon,bandes=CEINTURES[planete]
    p=e=0.
    for lo,hi,protons,electrons in bandes:
        fraction=max(0.,fraction_sphere(a,b,hi*rayon)-fraction_sphere(a,b,lo*rayon))
        p+=protons*fraction*minutes/CAL.JOUR
        e+=electrons*fraction*minutes/CAL.JOUR
    return p,e
def ceintures(c,debut,fin,minutes,jour_debut,jour_fin):
    if not getattr(c,"societe",None) or debut is None or fin is None:return (0.,0.)
    from societe import orbites as ORB,ephemerides as E
    p=e=0.
    m0=ORB.mois_du_jour(c.societe,jour_debut);m1=ORB.mois_du_jour(c.societe,jour_fin)
    for k in CEINTURES:
        a=tuple(x-y*UA for x,y in zip(debut,E.place(k,m0)))
        b=tuple(x-y*UA for x,y in zip(fin,E.place(k,m1)))
        x,y=dose_ceinture_segment(k,a,b,minutes)
        p+=x;e+=y
    return p,e

def doses(couches,gcr,solaire,ceinture=(0.,0.),poids=None):
    """mGy absorbés estimés. Normalisation GCR au blindage de référence MSL
    (5 g/cm² Al équivalent simplifié), pas confusion entre mGy et mSv.
    """
    if poids is None:poids=[1/len(couches)]*len(couches)
    r={"gcr":0.,"solaire":0.,"ceinture_protons":0.,"ceinture_electrons":0.,"secondaire":0.}
    norme=sum(transfert("gcr",(("aluminium",5.),)))
    for i,rayon in enumerate(couches):
        for k,flux,w in (("gcr",gcr/norme,1/len(couches)),("solaire",solaire,poids[i]),("ceinture_protons",ceinture[0],1/len(couches)),("ceinture_electrons",ceinture[1],1/len(couches))):
            if flux<=0:continue
            a,b=transfert(k,rayon)
            r[k]+=flux*w*a;r["secondaire"]+=flux*w*b
    return r
