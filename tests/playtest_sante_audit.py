"""Playtest instrumenté : lecture des états cachés réservée à l'auditeur.
Les scénarios de carrière ne remplacent pas un playtest graphique humain.
Les entrées contrôlées sont signalées ; aucun coefficient de production changé.
"""
import json, traceback, sys
from copy import deepcopy
from chantier import sante as S, quarts as Q, familles as F, intendance as I
from chantier import besoins as B, physiologie as PH, objets_bord as OB
from chantier.carriere import Carriere
from vaisseau.jeu import Jeu

def emit(**data):
    print("AUDIT "+json.dumps(data,ensure_ascii=False,default=str),flush=True)

def corps(c):return c.vie.get("sante",{}).get("gens",{})
def bilan(c,label):
    p=corps(c)
    gens=[(n,x) for n,x in p.items() if not x.get("hors_bord")]
    anomalies=[]
    for n,x in gens:
        if not x.get("decede") and x["minute"]!=I.minute(c):anomalies.append([n,"minute",x["minute"],I.minute(c)])
        if not 0<=x["nutrition"]<=1000:anomalies.append([n,"nutrition_hors_borne",x["nutrition"]])
        if not 0<=x["sang_ml"]<=x["sang_total_ml"]+1e-6:anomalies.append([n,"volume_sanguin",x["sang_ml"],x["sang_total_ml"]])
        if x.get("decede") and (n in c.equipage or n==c.capitaine["nom"]):anomalies.append([n,"mort_encore_en_service",x.get("cause")])
    v=[(n,x) for n,x in gens if not x["decede"]]
    emit(etape=label,jour=c.jour,minute=I.minute(c),corps=len(gens),vivants=len(v),
         morts=[(n,x.get("cause")) for n,x in p.items() if x["decede"]],
         lesions=[(n,[(l.get("partie"),l.get("mecanisme"),l.get("etiologie")) for l in x["lesions"]]) for n,x in gens if x["lesions"]],
         maladies=[(n,[(m.get("type"),m.get("gravite")) for m in x["maladies"] if m.get("active")]) for n,x in gens if x["maladies"]],
         infections=sum(sum(not i.get("resolue") for i in x["infections"]) for n,x in gens),
         dette_sommeil=[round(x.get("sommeil",{}).get("dette",0),2) for n,x in v],
         nutrition=[round(x["nutrition"],1) for n,x in v],soif=[round(x.get("soif",0),2) for n,x in v],
         o2=[round(x["o2_cellulaire"],1) for n,x in v],grossesses=list(F.lire(c).get("grossesses",{})),
         enfants=len(F.presents(c)),anomalies=anomalies)
def normal():
    for seed in ("audit-calme-1","audit-calme-2","audit-calme-3"):
        c=Carriere(seed);Q.activer(c)
        bilan(c,seed+":depart")
        for d in (1,6,23):
            c.passer(d);bilan(c,seed+":quai")
        # Véritable départ, sans blessure ni pénurie injectée.
        try:
            c.partir()
            if c.etape():c.choisir(1)
            if not c.mission:c.partir()
            t=I.minute(c)
            Q.avancer(c,180,30)
            bilan(c,seed+":route")
            emit(etape=seed+":route_duree",minutes=I.minute(c)-t)
        except Exception as e:emit(etape=seed+":route_exception",erreur=repr(e),trace=traceback.format_exc())
def blessure():
    for gravite,prof in ((5,"derme"),(50,"derme"),(250,"muscle"),(650,"muscle")):
        c=Carriere("audit-blessure");Q.activer(c);n=next(iter(c.equipage))
        p=S.corps(c,n);t=I.minute(c)
        # Main canonique (chercher une partie avec la couche demandée).
        partie=next(k for k,v in S.ANATOMIE.items() if k.startswith("main") and prof in v["couches"]) if any(k.startswith("main") and prof in v["couches"] for k,v in S.ANATOMIE.items()) else next(k for k,v in S.ANATOMIE.items() if prof in v["couches"])
        S.traumatisme(c,n,partie,"tranchant",gravite,prof,t,etiologie="audit_coupure")
        for d in (1,2,4):
            c.passer(d)
            emit(etape="coupure",gravite=gravite,profondeur=prof,partie=partie,jours=c.jour-1,
                 mort=p["decede"],cause=p.get("cause"),sang=round(p["sang_ml"],2),total=p["sang_total_ml"],
                 capacites=S.capacites(c,n),lesions=p["lesions"],infections=p["infections"])
def reproduction():
    # Groupe témoin sans couple ; ni tirage forcé ni événement de conception injecté.
    c=Carriere("audit-reproduction-temoin");Q.activer(c)
    for _ in range(90):
        c.passer(1)
        if F.lire(c).get("grossesses"):emit(etape="grossesse_temoin",jour=c.jour,grossesses=F.lire(c)["grossesses"],couples=B._lire(c).get("couples"))
    bilan(c,"90j_temoin")
    # Couple adulte volontaire préparé, ensuite tirages naturels du moteur.
    c=Carriere("audit-reproduction-couple");Q.activer(c)
    a,b=sorted(c.equipage)[:2]
    for n,t in ((a,"ovocytaire"),(b,"spermatique")):
        c.equipage[n].update(type_reproductif=t,naissance=c.annee()-25,attirance="bisexuelle")
        r=F.profil(c,n);r.update(type=t,souhaite_enfant=True,libido=1.,reserve=1.)
    B._etat(c)["couples"]=[[a,b]]
    vus=set()
    for _ in range(400):
        c.passer(1)
        h=F.lire(c).get("historique",[])
        for g in F.lire(c).get("grossesses",{}).values():
            if g["id"] not in vus:
                vus.add(g["id"])
                emit(etape="conception",jour=c.jour,id=g["id"],precedents=[x for x in h if x["type"]=="intimite" and x["jour"]==g["debut"]],terme=g["terme"],foetus=len(g["foetus"]))
        if c.jour%30==1:
            bilan(c,"couple_30j")
            emit(etape="enfants",jour=c.jour,details=[(n,F.age(c,e),S.corps(c,n)["masse_kg"],S.corps(c,n)["nutrition"],e["heures_soins"],e["apprentissage"]) for n,e in F.presents(c).items()])
    bilan(c,"couple_fin")
def medical():
    j=Jeu(accueil=True)
    e=j.agir({"type":"partie","faire":"scenario","scenario":"medical","graine":"parole"})
    c=j.c;bilan(c,"medical_depart")
    for step in (60,120,180):
        t=I.minute(c);Q.avancer(c,step,30);bilan(c,"medical_progression")
        emit(etape="medical_temps",minutes=I.minute(c)-t,actions=[(n,g.get("fait"),g.get("soin")) for n,g in c.vie["quarts"]["gens"].items()])
def probes():
    from types import SimpleNamespace
    from chantier import repas as RP
    # Banc du corps : une coupure superficielle, aucun nouveau traumatisme.
    c=SimpleNamespace(graine="audit-cicatrice",vie={},jour=1)
    p=S.initialiser(c,"A",0)
    l=S.traumatisme(c,"A","main_gauche","tranchant",5,"derme",0)
    for d in (1,7,30):
        S.avancer(c,d*1440-p["minute"])
        emit(etape="cicatrice",jour=d,gravite=l["gravite"],tissus=l["tissus"],debit=S.debit_sanguin(c,"A"),perte=l["perte_externe_ml"]+l["perte_interne_ml"],volume=p["sang_ml"],contamination=l["contamination"],ferme=l["ferme"],infections=p["infections"],mort=p["decede"])
    # Entrée contrôlée : naissance sans attendre une grossesse entière, puis
    # deux copies de la même carrière au quai, l'une avec quarts actifs.
    c=Carriere("audit-nourrisson");Q.activer(c)
    a,b=sorted(c.equipage)[:2]
    for n,t in ((a,"ovocytaire"),(b,"spermatique")):
        c.equipage[n].update(type_reproductif=t,naissance=c.annee()-25)
        F.profil(c,n)["type"]=t
    if not F.debut_grossesse(c,a,b):
        emit(etape="nourrisson_preparation_refusee");return
    g=F.etat(c)["grossesses"][a];g["debut"]=c.jour-266
    n=F.naissance(c,g)
    d=deepcopy(c.exporter());x=Carriere.importer(deepcopy(d));y=Carriere.importer(deepcopy(d))
    y.vie.pop("quarts",None)
    for mode,z in (("quarts_actifs",x),("abstrait",y)):
        z.passer(2)
        e=F.enfants(z)[n];p=S.corps(z,n)
        emit(etape="nourrisson_quai",mode=mode,soins=e["heures_soins"],apprentissage=e["apprentissage"],nutrition=p["nutrition"],masse=p["masse_kg"],age=F.age(z,e),age_biologique=p["age_biologique"],dans_repas=n in RP._presents(z),carences=p.get("carences_nutritionnelles"))
    # Même nutriment/état, seule la dose fœtale maternelle diffère.
    c=Carriere("audit-dose-foetus");Q.activer(c)
    a,b=sorted(c.equipage)[:2]
    for n,t in ((a,"ovocytaire"),(b,"spermatique")):
        c.equipage[n].update(type_reproductif=t,naissance=c.annee()-25)
        F.profil(c,n)["type"]=t
    if F.debut_grossesse(c,a,b):
        g=F.etat(c)["grossesses"][a]
        c.jour+=90
        d=deepcopy(c.exporter())
        for dose in (0,1000):
            z=Carriere.importer(deepcopy(d));m=S.corps(z,a);m["dose_cumulee_mgy"]=dose+g["dose_initiale"]
            f=F.etat(z)["grossesses"][a];F.gestation(z,f)
            emit(etape="dose_foetus",dose=dose,croissance=f["croissance"],dose_enregistree=f["dose_foetale_mgy"],vivants=sum(v["vivant"] for v in f["foetus"]))

def continu():
    from chantier import sommeil as SOM
    for seed in ("audit-continu-1","audit-continu-2"):
        c=Carriere(seed);Q.activer(c)
        for d in range(3):
            debut=I.minute(c);Q.avancer(c,1440,30)
            bilan(c,seed+":journee")
            emit(etape="sommeil_continu",graine=seed,jour=c.jour,duree=I.minute(c)-debut,
                 profils=[(n,p.get("profil_sommeil",{}).get("besoin_heures"),p.get("sommeil",{}).get("dette"),p.get("sommeil",{}).get("minutes_stades"),S.capacites(c,n).get("cognition")) for n,p in corps(c).items() if not p["decede"]])
def contagion():
    from chantier import hygiene as HY, medecine_bord as MB
    c=Carriere("audit-contagion");Q.activer(c);n=next(iter(c.equipage))
    S.infecter(c,n,"norovirus",300,I.minute(c))
    for k in range(4):
        debut=I.minute(c);Q.avancer(c,1440,30);bilan(c,"infection_continu")
        emit(etape="suivi_infection",jour=c.jour,duree=I.minute(c)-debut,patient=n,
            charges=[(x,[(i.get("agent"),i.get("charge"),i.get("resolue"),i.get("source")) for i in p["infections"]]) for x,p in corps(c).items()],
            stocks={o:OB.nombre(c,o) for o in ("medicaments","antibiotiques","antiviraux","antifongiques")})
def incendie():
    j=Jeu(accueil=True)
    j.agir({"type":"partie","faire":"scenario","scenario":"incendie","graine":"parole"})
    c=j.c;bilan(c,"feu_depart")
    for step in (15,45,120):
        t=I.minute(c);Q.avancer(c,step,30);bilan(c,"feu_progression")
        emit(etape="feu",minutes=I.minute(c)-t,actions=[(n,g.get("fait"),g.get("soin")) for n,g in c.vie["quarts"]["gens"].items()])
def principal():
    nom=sys.argv[1]
    try:
        globals()[nom]()
        emit(scenario=nom,statut="termine")
    except Exception as e:
        emit(scenario=nom,statut="exception",erreur=repr(e),trace=traceback.format_exc())
        raise
if __name__=="__main__":principal()
