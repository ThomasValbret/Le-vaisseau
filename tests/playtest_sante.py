"""Playtests déterministes de la santé. Mesures du jeu, pas prédictions cliniques.
python -m tests.playtest_sante <quai|bord|trauma|infection|selection> <graine>
"""
import json
import sys
from types import SimpleNamespace
from collections import Counter
from chantier import sante as S, sommeil as SOM, physiologie as PH, hygiene as HY
from chantier import quarts as Q, intendance as INT, personnes as PE
from chantier import repas as RP, familles as F, genetique as GEN
from chantier.carriere import Carriere

J=1440
def emit(**row):
    print("SANTE_QA "+json.dumps(row,ensure_ascii=False,sort_keys=True),flush=True)

def corps(c):
    return c.vie["sante"]["gens"]

def bilan(c):
    ps={n:p for n,p in corps(c).items() if not p.get("hors_bord")}
    vivants={n:p for n,p in ps.items() if not p["decede"]}
    return dict(effectif=len(ps),absents={n:{"decede":p["decede"],"cause":p.get("cause")} for n,p in corps(c).items() if p.get("hors_bord")},deces={n:p.get("cause") for n,p in corps(c).items() if p["decede"]},
        infections=sum(len(p["infections"]) for p in ps.values()),
        actifs=sum(not i["resolue"] for p in vivants.values() for i in p["infections"]),
        lesions=sum(len(p["lesions"]) for p in ps.values()),
        maladies=sorted((n,m["type"]) for n,p in ps.items() for m in p["maladies"] if m["active"]),
        nutrition_min=min((p["nutrition"] for p in vivants.values()),default=0),
        soif_max=round(max((p.get("soif",0) for p in vivants.values()),default=0),3),
        sommeil_max=round(max((p.get("sommeil",{}).get("dette",0) for p in vivants.values()),default=0),2),
        sommeil_detail={n:{"besoin":p.get("profil_sommeil",{}).get("besoin_heures",8.),"dette":round(p.get("sommeil",{}).get("dette",0),3),**p.get("bilan_sommeil",{})} for n,p in vivants.items() if "bilan_sommeil" in p},
        repos=[n for n in vivants if S.jours_projetes(c,n)>0],
        conscience_min=min((S.capacites(c,n)["conscience"] for n in vivants),default=0),
        sang_min=round(min((p["sang_ml"]/p["sang_total_ml"] for p in vivants.values()),default=0),4),
        carences={n:{k:round(v,1) for k,v in p.get("carences_nutritionnelles",{}).items() if v>0} for n,p in vivants.items() if any(p.get("carences_nutritionnelles",{}).values())},
        grossesses=len(F.lire(c).get("grossesses",{})))

def quai(graine):
    c=Carriere(graine);Q.activer(c)
    emit(scenario="quai",graine=graine,jour=0,**bilan(c))
    for debut,fin in ((0,30),(30,90),(90,400)):
        c.passer(fin-debut)
        emit(scenario="quai",graine=graine,jour=fin,minute=INT.minute(c),
             ecarts_horloge={n:p["minute"]-INT.minute(c) for n,p in corps(c).items() if not p.get("hors_bord") and p["minute"]!=INT.minute(c)},**bilan(c))

def equipage(graine,n=8):
    c=SimpleNamespace(graine=graine,vie={},jour=1,mission=None)
    for i in range(n):
        nom=f"M{i}"
        p=S.initialiser(c,nom)
        PH.initialiser(p,25+i,graine=graine,nom=nom)
    return c

def bord(graine):
    # Banc physiologique à 1g : apports complets garantis, hors aléas de carrière.
    c=equipage(graine,6)
    for j in range(1,401):
        for n,p in corps(c).items():
            S.nourrir(c,n,1.);S.abreuver(c,n,1.)
            SOM.rattraper(p,(j-1)*J,j*J,phase_cible=0,heures=SOM.duree_planifiee(p,8.))
        S.avancer(c,J)
        c.jour+=1
        if j in (30,90,400):
            emit(scenario="bord_controle",graine=graine,jour=j,**bilan(c))

def trauma(graine):
    c=equipage(graine,1)
    n="M0";p=corps(c)[n]
    for j in range(14):
        if j<7:
            l=S.evenement(c,n,f"incident-{j}","main_gauche","tranchant",5,"derme",p["minute"])
            assert l is not None
            assert S.evenement(c,n,f"incident-{j}","main_gauche","tranchant",5,"derme",p["minute"]) is None
        S.nourrir(c,n,1.);S.abreuver(c,n,1.)
        S.avancer(c,J)
        emit(scenario="trauma",graine=graine,jour=j+1,plaies_ouvertes=sum(not l["ferme"] for l in p["lesions"]),
             debit=S.debit_sanguin(c,n),**bilan(c))
        if p["decede"]:break

def infection(graine):
    # Vérification du modèle fictif existant : aucun ajustement de ses paramètres.
    c=equipage(graine)
    S.infecter(c,"M0","norovirus",S.AGENTS["norovirus"]["charge_cas"],0,source="scenario_qa")
    for j in range(10):
        for n in corps(c):
            S.nourrir(c,n,1.);S.abreuver(c,n,1.)
        contacts={n:{"case":(0,0)} for n in corps(c)}
        S.avancer(c,J,avant_minute=lambda _:HY.pas(c,contacts,1))
        HY.journee(c,j+1)
        emit(scenario="infection",graine=graine,jour=j+1,
            personnes_touchees=sum(bool(p["infections"]) for p in corps(c).values()),
            reinfections=sum(max(0,len(p["infections"])-1) for p in corps(c).values()),**bilan(c))
        c.jour+=1

def voyage(graine):
    from chantier import bord3d as B3
    c=Carriere(graine);Q.activer(c);B3.ouvrir(c)
    c.choisie=c.mission_suivante();c.partir();B3.synchroniser(c)
    emit(scenario="voyage",graine=graine,jour=c.jour,minute=INT.minute(c),**bilan(c))
    for k in range(20):
        if not c.mission or c.etape():break
        avant=INT.minute(c)
        Q.avancer(c,1440,30)
        emit(scenario="voyage",graine=graine,jour=c.jour,minute=INT.minute(c),avance=INT.minute(c)-avant,
             ecarts_horloge={n:p["minute"]-INT.minute(c) for n,p in corps(c).items() if not p.get("hors_bord") and p["minute"]!=INT.minute(c)},**bilan(c))
        if INT.minute(c)==avant:break
    e=c.etape() if c.mission else None
    emit(scenario="voyage_fin",graine=graine,jour=c.jour,lieu=c.lieu,etape=e.get("moment") if e else None,mission=bool(c.mission))

def selection(graine):
    c=SimpleNamespace(graine=graine)
    n=2000;aff=0;expressions=Counter()
    for i in range(n):
        nom=f"Recrue {i}"
        f=PE._naitre(c,nom,{"specialite":"navigation","competence":500})
        aff+=bool(f["sante"])
        g=GEN.completer(c,nom,{},type_="ovocytaire" if i%2 else "spermatique")
        for k,(_,_,age) in GEN.VARIANTS.items():
            if age<=25 and GEN.expression(g,k):expressions[k]+=1
    emit(scenario="selection",graine=graine,n=n,antecedents=aff,variants_exprimables=dict(expressions))

if __name__=="__main__":
    globals()[sys.argv[1]](sys.argv[2])

# La campagne de voyage mesure désormais l'effet de la préparation du coucher.
