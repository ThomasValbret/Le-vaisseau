"""Axe hypothalamo-hypophyso-gonadique réduit, pas un modèle clinique.
Chaque indice est relatif (sans unité, pas une concentration sanguine).
Les mises à jour utilisent le jour canonique de carrière, jamais une horloge UI.
"""
from math import exp
from .histoire import tirage

def borne(x,a=0.,b=1.):return min(b,max(a,x))
def cloche(x,centre,largeur):return exp(-.5*((x-centre)/largeur)**2)
def calculer(c,n,r,p,age,g=None,allaitement=False):
    """Calcule l'état du jour. Boucles de rétroaction réduites :
    GnRH modulée par énergie/stress, FSH/LH par stéroïdes/inhibine,
    rétroaction positive préovulatoire, hCG puis relais placentaire.
    """
    from . import intendance as INT
    p=p or {}
    nutrition=borne(p.get("nutrition",1000)/1000)
    stress=borne(p.get("stress",0)/1000)
    sommeil=p.get("sommeil",{}).get("dette",0)
    energie=borne(nutrition*(1-.45*stress)*(1-.3*borne(sommeil/20)),.05,1.)
    # La puberté endocrine est biologique ; aucune fertilité ou intimité de mineur dans le jeu.
    maturation=borne((age-10)/6)
    commande=energie*maturation
    type_=r["type"]
    a={"jour":c.jour,"gnrh":commande,"fsh":0.,"lh":0.,"estradiol":0.,"progesterone":0.,
       "testosterone":0.,"inhibine":0.,"amh":0.,"hcg":0.,"prolactine":.15,"ocytocine":.1,
       "cortisol":.3+.7*stress,"endometre":0.,"follicule":0.,"phase":"inactif","ovulation":False,"qualite_gametes":0.}
    if age<8:return a
    if type_=="ovocytaire":
        reserve=r["reserve"]*borne((r["menopause"]-age)/max(1.,r["menopause"]-25))
        a["amh"]=reserve
        phase=(c.jour-r["origine"])%r["cycle"];ov=r["cycle"]-14
        if age>=r["menopause"]:
            a.update(phase="menopause",fsh=1.6*commande,lh=.9*commande,estradiol=.08,progesterone=.03)
        elif g is not None:
            j=max(0,c.jour-g["debut"]);placenta=borne((j-42)/35)
            hcg=0. if j<g.get("implantation_j",6) else 2.8*cloche(j,56,35)+.25
            nombre=sum(f.get("vivant",True) for f in g.get("foetus",[])) or 1
            a.update(phase="gestation",hcg=hcg*(1+.35*(nombre-1)),
                estradiol=.7+2.2*borne(j/266),progesterone=.85*(1-placenta)+2.65*placenta,
                fsh=.03,lh=.03,inhibine=.5,prolactine=.3+1.3*borne(j/266),
                ocytocine=1.8 if g.get("etat")=="travail" else .15,endometre=1.)
            a["gnrh"]*=.08
        elif allaitement or INT.minute(c)<r.get("postpartum_minute",(r.get("postpartum",0)-1)*1440):
            a.update(phase="postpartum",prolactine=1.5 if allaitement else .35,
                     ocytocine=.8 if allaitement else .15,fsh=.18*commande,lh=.12*commande)
            a["gnrh"]*=.25 if allaitement else .5
        else:
            follicule=borne((phase+1)/(ov+1));estr=.12+.8*cloche(phase,ov-1,3)
            luteale=phase>ov
            prog=.06+.9*cloche(phase,ov+7,4) if luteale else .06
            inhib=.2+.6*follicule if not luteale else .55
            fsh=commande*(.45+.4*cloche(phase,1,3))/(1+.5*inhib)
            lh=commande*(.25+1.6*cloche(phase,ov,1))/(1+.6*prog)
            cycle_id=(c.jour-r["origine"])//r["cycle"]
            # Décision par cycle, commune aux jours fertiles ; pas un tirage à chaque consultation.
            u=(tirage(c.graine,"ovulation",n,cycle_id)%10000)/10000
            ovulatoire=u<borne(.9*energie*(.7+.3*reserve))
            a.update(phase="menstruelle" if phase<5 else "folliculaire" if phase<ov else "ovulatoire" if phase==ov else "luteale",
              fsh=fsh,lh=lh,estradiol=estr*commande,progesterone=prog*commande if ovulatoire else .06,
              inhibine=inhib*commande,follicule=follicule,endometre=borne(.15+.65*follicule+.15*prog),
              ovulation=ovulatoire and phase==ov,qualite_gametes=energie if ovulatoire else 0.)
    elif type_=="spermatique":
        baisse=borne(1-max(0.,age-35)*.008,.2,1.)
        testo=commande*baisse;inhibine=.75*testo
        a.update(phase="spermatogenese",testosterone=testo,inhibine=inhibine,
                 fsh=commande/(1+inhibine),lh=commande/(1+testo),estradiol=.08*testo,
                 qualite_gametes=testo)
    return {k:round(v,6) if isinstance(v,float) else v for k,v in a.items()}
def actualiser(c,n,r,p,age,g=None,allaitement=False):
    ancien=r.get("hormones",{})
    a=calculer(c,n,r,p,age,g,allaitement)
    if r["type"]=="spermatique":
        # Spermatogenèse et maturation : moyenne exponentielle sur ~74 jours.
        precedent=ancien.get("reserve_spermatique",a["qualite_gametes"])
        jours=max(0,c.jour-ancien.get("jour",c.jour))
        a["reserve_spermatique"]=a["qualite_gametes"]+(precedent-a["qualite_gametes"])*exp(-jours/74)
    r["hormones"]=a
    if p is not None:p["endocrinologie"]=dict(a)
    return a
