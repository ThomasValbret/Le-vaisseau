"""Vie familiale non graphique. Horloge de carrière, corps canonique, état civil séparé.
Les coefficients de risque et les courbes interpolées sont des modèles réduits.
"""
from math import exp
from .histoire import tirage
from . import identifiants as IDS, parcours_familiaux as PF
from . import sante as SA, physiologie as PH, personnes as PE
from . import genetique as GEN, endocrinologie as END, intendance as INT

JOUR=1440
AN=365.25
ORGANES={
 "ovocytaire":("ovaire_gauche","ovaire_droit","trompe_gauche","trompe_droite","uterus","col_uterin","vagin"),
 "spermatique":("testicule_gauche","testicule_droit","epididyme_gauche","epididyme_droit","canal_deferent_gauche","canal_deferent_droit","prostate","penis"),
}
MASSE=((0,3.3),(.5,7.5),(1,9.5),(2,12.5),(5,18),(10,32),(13,45),(16,57),(18,65))
TAILLE=((0,.50),(.5,.66),(1,.75),(2,.87),(5,1.10),(10,1.39),(13,1.56),(16,1.68),(18,1.72))
def _t(c,*cles):return tirage(c.graine,"familles",*cles)
def _u(c,*cles):return (_t(c,*cles)%1000000)/1000000.
def borne(x,a=0.,b=1.):return min(b,max(a,x))
def interpole(x,table):
    for (a,y),(b,z) in zip(table,table[1:]):
        if x<=b:return y+(z-y)*borne((x-a)/(b-a))
    return table[-1][1]
def lire(c):return c.vie.get("familles") or {}
def etat(c):return c.vie.setdefault("familles",{"version":1,"profils":{},"grossesses":{},"enfants":{},"historique":[],"dernier_jour":c.jour-1,"suite":0})
def enfants(c):return lire(c).get("enfants",{})
def presents(c):return {n:e for n,e in enfants(c).items() if e["a_bord"] and not e.get("decede")}
def age(c,e):return max(0.,(INT.minute(c)-e.get("minute_naissance",(e["jour_naissance"]-1)*JOUR))/(AN*JOUR))
def adultes(c):return {c.capitaine["nom"]:c.capitaine,**c.equipage}
def apte(c,n):
    f=adultes(c).get(n)
    if f is None or "naissance" not in f or c.age(f)<18:return False
    p=SA.corps(c,n)
    return not p or (not p["decede"] and not p.get("hors_bord") and SA.capacites(c,n)["conscience"]>=850 and SA.capacites(c,n)["cognition"]>=700)
def genome(c,n):
    if n in enfants(c):
        from copy import deepcopy
        return deepcopy(enfants(c)[n]["genome"])
    pool=("A","A","B","O","O","O")
    return {"abo":[pool[_t(c,n,"abo",i)%len(pool)] for i in range(2)],
            "rh":["+" if _u(c,n,"rh",i)<.7 else "-" for i in range(2)],
            "taille":[.90+.20*_u(c,n,"taille",i) for i in range(2)]}
def groupe(g):
    a=set(g["abo"])
    return ("AB" if a=={"A","B"} else "A" if "A" in a else "B" if "B" in a else "O")+("+" if "+" in g["rh"] else "-")
def heriter(c,a,b,cle):
    return {k:[a[k][_t(c,cle,k,0)%2],b[k][_t(c,cle,k,1)%2]] for k in ("abo","rh","taille")}
def profil(c,n):
    """Migration du modèle historique de genre seulement à défaut d'anatomie explicite."""
    e=etat(c)["profils"]
    if n not in e:
        f=PE.de(c,n,adultes(c)[n])
        type_=f.get("type_reproductif","ovocytaire" if f["genre"]=="femme" else "spermatique")
        e[n]={"type":type_,"cycle":25+_t(c,n,"cycle")%10,"origine":c.jour-_t(c,n,"phase")%28,
              "reserve":.65+.35*_u(c,n,"reserve"),"libido":.3+.7*_u(c,n,"libido"),
              "souhaite_enfant":_u(c,n,"projet")<.20,"genome":genome(c,n),
              "menopause":47+_t(c,n,"menopause")%9,"postpartum":0}
    GEN.completer(c,n,e[n]["genome"],type_=e[n]["type"])
    p=SA.corps(c,n)
    if p:
        p["genome"]=e[n]["genome"]
        p["anatomie_reproductive"]=list(ORGANES.get(e[n]["type"],()))
        p.setdefault("groupe_sanguin",groupe(e[n]["genome"]))
    return e[n]
def postpartum_actif(c,r):
    return INT.minute(c)<r.get("postpartum_minute",(r.get("postpartum",0)-1)*JOUR)
def fertilite(c,n):
    if not apte(c,n):return 0.
    r=profil(c,n);a=c.age(adultes(c)[n]);p=SA.corps(c,n)
    if r["type"]=="ovocytaire":
        if a>=r["menopause"] or postpartum_actif(c,r) or n in etat(c)["grossesses"]:return 0.
        facteur=interpole(a,((18,.85),(25,1),(32,.9),(35,.65),(40,.3),(45,.045),(r["menopause"],0)))
    elif r["type"]=="spermatique":facteur=max(.12,1-max(0,a-35)*.012)
    else:return 0.
    cap=SA.capacites(c,n)["reproduction"]/1000 if p else 1.
    rad=exp(-max(0.,(p or {}).get("dose_cumulee_mgy",0.))/4000.)
    h=hormones(c,n,r)
    # La fenêtre et l’anovulation sont contrôlées dans concevoir ; la fertilité
    # exprime la capacité de fond (y compris hors fenêtre).
    endocrine=h.get("reserve_spermatique",1.) if r["type"]=="spermatique" else max(.1,h["gnrh"])
    return borne(facteur*r["reserve"]*cap*rad*endocrine)
def hormones(c,n,r):
    p=SA.corps(c,n)
    g=lire(c).get("grossesses",{}).get(n)
    lait=any(PF.parent(c,e,0)==n and age(c,e)<1 and e.get("allaitement",False) for e in presents(c).values())
    return END.actualiser(c,n,r,p,c.age(adultes(c)[n]),g,lait)
def fenetre(c,r):
    ovulation=r["cycle"]-14
    return ovulation-5<=(c.jour-r["origine"])%r["cycle"]<=ovulation
def accord(c,n,autre):
    if not apte(c,n):return False
    from . import service as SE
    r=profil(c,n);f=adultes(c)[n]
    if f.get("refus_intimite") or r.get("refus") or postpartum_actif(c,r) or travail(c,n):return False
    if n==c.capitaine["nom"] or autre==c.capitaine["nom"]:return False
    if n in c.postes.values() and autre in c.equipage and c.equipage[autre]["specialite"]==f["specialite"]:return False
    p=SA.corps(c,n) or {}
    fatigue=p.get("sommeil",{}).get("dette",0)+c.vie.get("fatigue",0)/8
    chance=r["libido"]*max(0.,1-fatigue/35)*min(1.,temps_libre(c,n)/2)
    return _u(c,"accord",c.jour,n,autre)<chance
def debut_grossesse(c,mere,pere):
    """Événement interne après résolution de la conception ; aucune commande joueur."""
    if mere==pere or not (apte(c,mere) and apte(c,pere)):return False
    r,s=profil(c,mere),profil(c,pere)
    if r["type"]!="ovocytaire" or s["type"]!="spermatique" or not fertilite(c,mere) or not fertilite(c,pere):return False
    e=etat(c)
    if mere in e["grossesses"]:return False
    e["suite"]+=1;cle="naissance-"+str(e["suite"])
    p=SA.corps(c,mere) or SA.initialiser(c,mere,INT.minute(c))
    p["genome"]=r["genome"]
    PH.initialiser(p,c.age(adultes(c)[mere]),graine=c.graine,nom=mere)
    foetus=creer_foetus(c,cle,mere,pere,r,s)
    terme=245+_t(c,cle,"terme")%36 if len(foetus)==1 else 224+_t(c,cle,"terme")%31 if len(foetus)==2 else 196+_t(c,cle,"terme")%29
    e["grossesses"][mere]={"foetus":foetus,"id":cle,"mere":mere,"pere":pere,"debut":c.jour,"terme":c.jour+terme,"implantation_j":6+_t(c,cle,"implantation")%5,
        "genome":foetus[0]["genome"],"croissance":1.,"dose_initiale":p.get("dose_cumulee_mgy",0.),
        "dose_foetale_mgy":0.,"demande_soin":False,"examen":None,"complication":None,"etat":"gestation"}
    e["grossesses"][mere]["parents_ids"] = [IDS.personne(c, mere), IDS.personne(c, pere)]
    hormones(c,mere,r)
    return True
def concevoir(c,mere,pere):
    r,s=profil(c,mere),profil(c,pere)
    if r["type"]!="ovocytaire" or s["type"]!="spermatique" or not fenetre(c,r):return False
    if hormones(c,mere,r)["qualite_gametes"]<=0:return False
    if _u(c,"conception",c.jour,mere,pere)>=.065*fertilite(c,mere)*fertilite(c,pere):return False
    return debut_grossesse(c,mere,pere)
def _couples(c):
    from . import besoins as B
    return sorted(tuple(sorted(p)) for p in B._lire(c).get("couples",()))


def _lieux_prives(plan):
    return sorted({k for t in ("alcove","cabine") for case,_ in plan.tuiles.get(t,()) for k in plan.pres(case) if k in plan.air})


def rencontre(c,plan,nom,g):
    """Temps personnel entre adultes consentants, soumis aux déplacements existants."""
    from . import quarts as Q, branle_bas as BR, infirmerie as INF
    q=c.vie["quarts"]["gens"]
    if BR.etat(c) or not apte(c,nom):return False
    couple=next((p for p in _couples(c) if nom in p),None)
    if not couple:return False
    autre=next(n for n in couple if n!=nom)
    h=q.get(autre)
    if not h or h.get("ordre") or h.get("soin") or h.get("besoin") or INF.malade(c,autre) or Q.moment(c,autre)!="libre":return False
    if not (PE.compatibles(c,*couple) and accord(c,nom,autre) and accord(c,autre,nom)):return False
    lieux=_lieux_prives(plan)
    if not lieux:return False
    cible=lieux[_t(c,"rencontre",c.jour,*couple)%len(lieux)]
    arrive=Q._aller(plan,g,{cible})
    g["fait"]="temps personnel" if arrive else "se promène"
    return True


def compter_rencontres(c,plan,minutes):
    """Le pas déjà vécu est la seule source du temps commun ; aucune horloge locale."""
    q=c.vie["quarts"]
    if q.get("jour_rencontres")!=c.jour:
        q["jour_rencontres"]=c.jour;q["rencontres"]={}
        q["lieux_rencontres"] = {}
    if not _couples(c):return
    from . import quarts as Q, branle_bas as BR
    if BR.etat(c):return
    lieux=set(_lieux_prives(plan));gens=q["gens"]
    for a,b in _couples(c):
        if a not in gens or b not in gens:continue
        x,y=gens[a],gens[b]
        if x.get("ordre") or y.get("ordre") or x.get("soin") or y.get("soin"):continue
        if not (apte(c,a) and apte(c,b) and x.get("fait")==y.get("fait")=="temps personnel"):continue
        if tuple(x["case"])!=tuple(y["case"]) or tuple(x["case"]) not in lieux:continue
        duree=sum(Q.moment(c,a,q["minute"]+i)==Q.moment(c,b,q["minute"]+i)=="libre" for i in range(minutes))
        if duree:
            cle = "|".join((a, b))
            q["rencontres"][cle] = q["rencontres"].get(cle, 0) + duree
            q.setdefault("lieux_rencontres", {})[cle] = list(x["case"])


def _contraception(c, gens, couple, lieu):
    """Un objet porté ou disponible au lieu de la rencontre."""
    from . import objets_bord as OB

    for nom in couple:
        personne = gens.get(nom) or {}
        porte = personne.get("porte") or {}
        if porte.get("objet") == "contraceptifs" and porte.get("nombre", 0) > 0 and porte.get("etat", 0) > 0:
            porte["nombre"] -= 1
            if not porte["nombre"]:
                personne["porte"] = None
            return True
    for pile in sorted((c.vie.get("quarts") or {}).get("objets", {}).get("piles", ()), key=lambda p: p["id"]):
        if pile["objet"] == "contraceptifs" and pile["case"] == lieu and pile["etat"] > 0:
            return OB.retirer(c, pile, 1) == 1
    return False


def intimite(c):
    from . import besoins as B
    couples=B._lire(c).get("couples",())
    if not couples:return
    places = sum(c.vaisseau.nombre(k) for k in ("alcove", "cabine", "chambre_commandant", "couchette"))
    if not places:return
    q=c.vie.get("quarts") or {}
    gens = q.get("gens", {})
    for a,b in sorted(tuple(sorted(p)) for p in couples):
        cle = "|".join((a, b))
        if q and (q.get("jour_rencontres") != c.jour - 1 or q.get("rencontres", {}).get(cle, 0) < 45):
            continue
        if not (apte(c,a) and apte(c,b) and PE.compatibles(c,a,b)):continue
        if places<=0 or min(temps_libre(c,a),temps_libre(c,b))<.75:continue
        if not (accord(c,a,b) and accord(c,b,a)):continue
        x,y=profil(c,a),profil(c,b)
        mere,pere=(a,b) if x["type"]=="ovocytaire" else (b,a)
        mixte={x["type"],y["type"]}=={"ovocytaire","spermatique"}
        protege=False
        if mixte and not (x["souhaite_enfant"] and y["souhaite_enfant"]):
            if not _contraception(c, gens, (a, b), q.get("lieux_rencontres", {}).get(cle)):
                continue
            protege=True
        prendre_temps(c,a,.75);prendre_temps(c,b,.75);places-=1
        etat(c)["historique"].append({"jour":c.jour,"type":"intimite","adultes":[a,b],"protege":protege})
        if mixte and (not protege or _u(c,"echec_contraception",c.jour,a,b)<.015):concevoir(c,mere,pere)
def demande_prenatale(c,n):
    g=lire(c).get("grossesses",{}).get(n)
    return bool(g and g.get("demande_soin"))
def examiner(c,n,qualite):
    g=lire(c).get("grossesses",{}).get(n)
    if not g:return
    j=c.jour-g["debut"]
    if j<14 or qualite<350:return
    # Le nombre de fœtus exige l’imagerie fonctionnelle, pas le seul examen.
    from . import medecine_bord as MB
    image=MB.reserver(c,"imagerie_medicale",n,15) if c.vie.get("quarts") and j>=42 else False
    g["examen"]={"jour":c.jour,"minute":(SA.corps(c,n) or {}).get("minute",0),"age_gestationnel_j":j+14,"complication":g["complication"] if qualite>=600 else None}
    if image and j>=42:g["examen"]["nombre_foetus"]=sum(x["vivant"] for x in foetus_de(c,g))
    g["demande_soin"]=False
def diagnostic(c,n):
    g=lire(c).get("grossesses",{}).get(n);x=g and g.get("examen")
    if not x:return []
    return ["grossesse constatée au jour "+str(x["jour"])+" (âge gestationnel estimé "+str(x["age_gestationnel_j"])+" j)"]+(["complication obstétricale : "+x["complication"]] if x["complication"] else [])+([str(x["nombre_foetus"])+" fœtus observés"] if "nombre_foetus" in x else [])
def besoins_grossesse(c,n):
    g=lire(c).get("grossesses",{}).get(n)
    multiplicateur=1+.6*max(0,sum(x["vivant"] for x in foetus_de(c,g))-1) if g else 1.
    return {k:v*multiplicateur for k,v in _besoins_grossesse(c,n).items()}
def _besoins_grossesse(c,n):
    g=lire(c).get("grossesses",{}).get(n);j=c.jour-g["debut"] if g else -1
    if j>=182:return {"energie":.20,"proteines":.22,"fer":.45,"folates":.35,"eau":.2}
    if j>=84:return {"energie":.15,"proteines":.18,"fer":.45,"folates":.35,"eau":.15}
    if j>=0:return {"fer":.3,"folates":.35}
    r=lire(c).get("profils",{}).get(n,{})
    return {"energie":.15,"proteines":.15,"fer":.2} if postpartum_actif(c,r) else {}
def fin(c,g,issue,minute=None):
    minute=INT.minute(c) if minute is None else minute
    e=etat(c);m=g["mere"];delai=42 if issue=="naissance" else 14
    jour=minute//JOUR+1
    e["profils"][m]["postpartum"]=jour+delai
    e["profils"][m]["postpartum_minute"]=minute+delai*JOUR
    e["historique"].append({"jour":jour,"minute":minute,"type":issue,"mere":m,"id":g["id"]})
    e["grossesses"].pop(m,None)
    p=SA.corps(c,m)
    if p:
        p.pop("grossesse_physio",None)
        p["postpartum_jusqua"]=minute+delai*JOUR
def case(c,n):
    q=(c.vie.get("quarts") or {}).get("gens",{})
    if n in q:return list(q[n]["case"])
    return next((list(k) for k,t in c.vaisseau.tuiles() if t["type"] in ("cabine","couchette","medical")),None)
def naissance(c,g,minute=None):
    minute=INT.minute(c) if minute is None else minute
    noms=[_naissance(c,g,x,minute) for x in foetus_de(c,g) if x["vivant"]]
    fin(c,g,"naissance" if noms else "perte_grossesse",minute)
    return noms[0] if noms else None
def _naissance(c,g,x,minute):
    from . import flotte
    e=etat(c);m=g["mere"];p=SA.corps(c,m);jour=minute//JOUR+1;j=jour-g["debut"]
    nom=c._nom_libre(x["id"])
    a=max(.4,min(4.5,3.3*x["croissance"]*borne((j-140)/126,.15,1.05)/(1+.16*(len(foetus_de(c,g))-1))))
    n={"id":x["id"],"gestation_id":g["id"],"zygotie":x["zygote"],"placenta":x["placenta"],"nom":nom,"parents":[m,g["pere"]],"jour_naissance":jour,"minute_naissance":minute,"naissance":c.annee(),
       "a_bord":True,"decede":False,"case":case(c,m),"genre":"femme" if x["genome"]["chromosomes"]=="XX" else "homme",
       "genome":x["genome"],"taille_m":.50*borne(a/3.3,.6,1.1)**.33,"croissance":x["croissance"],
       "apprentissage":dict.fromkeys(("motricite","langage","social","lecture","calcul","sciences","technique"),0.),
       "heures_soins":0.,"heures_etude":0.,"aidants":[],"enseignement":True,"jour_maj":jour}
    corps=SA.initialiser(c,nom,minute,masse_kg=a,constitution=round(350+300*_u(c,x["id"],"constitution")))
    corps["naissance_bord"]=True;corps["groupe_sanguin"]=groupe(n["genome"]);corps["hors_bord"]=False
    corps["genome"]=n["genome"]
    corps["anatomie_reproductive"]=list(ORGANES["ovocytaire" if n["genre"]=="femme" else "spermatique"])
    GEN.manifestations(c,nom,corps,0.)
    PH.initialiser(corps,0,graine=c.graine,nom=nom)
    corps["sang_total_ml"]=corps["sang_ml"]=a*85
    corps["maturation"]={"mobilite":.02,"manipulation":.05,"communication":.02,"cognition":.15,"memoire":.20,"equilibre":.02}
    if j<245 or x["croissance"]<.65:
        SA.regler_oxygene(c,nom,max(250,round(850*x["croissance"]*min(1,j/245))),corps["minute"])
        corps["prematurite_j"]=max(0,245-j)
    n["coque_naissance"] = flotte.assurer_coque(c)
    if "parents_ids" in g:
        n["parents_ids"] = list(g["parents_ids"])
    IDS.assurer_personne(c, n)
    e["enfants"][nom]=n
    c.noter(f"Naissance déclarée au bord : {nom}. Une personne supplémentaire est à charge.")
    return nom
def gestation(c,g):
    m=g["mere"];p=SA.corps(c,m)
    if lire(c).get("grossesses",{}).get(m) is not g:return
    if not p or p["decede"]:
        fin(c,g,"perte_grossesse");return
    if m not in adultes(c):
        fin(c,g,"suivi_hors_bord");return
    if g["etat"]=="travail":
        actualiser_travail(c,minute=INT.minute(c))
        return
    j=c.jour-g["debut"]
    if j<=0:return
    oxy=p.get("o2_cellulaire",1000)/1000.;nutrition=p["nutrition"]/1000.
    # Proxy de dose fœtale, faute de dosimétrie utérine individuelle.
    dose=max(0.,p.get("dose_cumulee_mgy",0.)-g["dose_initiale"])
    supplement=max(0.,max(0.,dose-100)-max(0.,g.get("dose_foetale_mgy",0.)-100))
    g["dose_foetale_mgy"]=dose
    effet_rad=min(.5,supplement/1000*.25*(1.5 if 14<=j<=105 else .7))
    fer=p.get("carences_nutritionnelles",{}).get("fer",0)/1000.
    folates=p.get("carences_nutritionnelles",{}).get("folates",0)/1000.
    # Risque de développement réduit, sans prétendre extrapoler une grossesse humaine en microgravité.
    foetus=foetus_de(c,g)
    for x in foetus:
        if not x["vivant"]:continue
        partage=sum(y["vivant"] and y["placenta"]==x["placenta"] for y in foetus)>1
        x["croissance"]=borne(x["croissance"]-.003*max(0.,1-min(oxy,nutrition))-.0008*(fer+folates)-(.0003 if partage else 0)-effet_rad,.25,1.)
    g["croissance"]=sum(x["croissance"] for x in foetus if x["vivant"])/max(1,sum(x["vivant"] for x in foetus))
    p["grossesse_physio"]={"jour":j,"croissance":g["croissance"]}
    if j>=21 and (g["examen"] is None or c.jour-g["examen"]["jour"]>=(14 if len(foetus)>1 else 28)):g["demande_soin"]=True
    risque=(.0015 if j<84 else .00008)*(1+max(0,c.age(adultes(c)[m])-30)/10)+.02*max(0,.65-min(oxy,nutrition))
    for x in foetus:
        if x["vivant"] and _u(c,x["id"],"perte",c.jour)<risque*(1+.25*(len(foetus)-1)) and j<154:
            x.update(vivant=False,jour_perte=c.jour)
    if not any(x["vivant"] for x in foetus):
        fin(c,g,"perte_grossesse");return
    # Complication spécifique au placenta partagé : donneur et receveur évoluent séparément.
    if j>=98 and len(foetus)>1 and not g.get("transfusion_foetale"):
        for x in foetus:
            autres=[y for y in foetus if y is not x and y["vivant"] and y["placenta"]==x["placenta"]]
            if x["vivant"] and autres and _u(c,g["id"],"stt",c.jour)<.0008:
                g["transfusion_foetale"]=[x["id"],autres[0]["id"]];g["complication"]="déséquilibre transfusionnel fœto-fœtal";break
    if g.get("transfusion_foetale"):
        for x in foetus:
            if x["id"] in g["transfusion_foetale"]:x["croissance"]=max(.25,x["croissance"]-.0015)
        g["demande_soin"]=True
    if j>=140 and g["complication"] is None and _u(c,g["id"],"complication",c.jour)<.00025*(1+3*(1-g["croissance"])):
        g["complication"]="risque d'accouchement prématuré";g["demande_soin"]=True
        g["terme"]=min(g["terme"],c.jour+7+_t(c,g["id"],"prema")%20)
    if c.jour>=g["terme"]:
        if j<154:
            fin(c,g,"perte_grossesse");return
        minute=INT.minute(c)
        g.update(etat="travail",debut_travail=minute,fin_travail=minute+240+_t(c,g["id"],"travail")%841,demande_soin=True)
        p["grossesse_physio"]["travail"]=True

def travail(c,n):
    return lire(c).get("grossesses",{}).get(n,{}).get("etat")=="travail"

def actualiser_travail(c,*,minute=None):
    # Une lecture sans argument prend exclusivement l’horloge de carrière.
    # Le pilote peut fournir une échéance absolue pendant un rattrapage.
    atteint=INT.minute(c) if minute is None else minute
    for g in list(lire(c).get("grossesses",{}).values()):
        if g["etat"]!="travail":continue
        m=g["mere"];p=SA.corps(c,m)
        if not p or p["decede"]:
            fin(c,g,"perte_grossesse",minute=atteint);continue
        if atteint<g["fin_travail"] or p["minute"]<g["fin_travail"]:continue
        visite=g.get("examen")
        aide=bool(visite and visite.get("minute",0)>=g["debut_travail"] and c.vaisseau.nombre("medical"))
        if _u(c,g["id"],"hemorragie")<(.012 if aide else .035)*(1+.5*(len(foetus_de(c,g))-1)):
            SA.traumatisme(c,m,"uterus","contondant",500,"organe",p["minute"],etiologie="hemorragie_postpartum")
        naissance(c,g,minute=g["fin_travail"])
def temps_libre(c,n):
    from . import service as SE
    e=etat(c)
    if e.get("jour_budget")!=c.jour:
        e["jour_budget"]=c.jour;e["budget"]={}
    return e["budget"].setdefault(n,SE.loisirs(SE.heures(c,n)))
def prendre_temps(c,n,h):
    pris=max(0.,min(h,temps_libre(c,n)))
    etat(c)["budget"][n]-=pris
    return pris
def aidants(c,e):
    proches=[n for n in PF.parents(c,e) if apte(c,n)]
    if not proches:
        proches = PF.relais(c, e, [n for n in sorted(c.equipage) if apte(c,n) and _u(c,n,e["id"],"aidant",c.jour//30)<.25])
    a=age(c,e);besoin=6. if a<1 else 4. if a<5 else 3. if a<18 else 1.
    heures=0.;actifs=[]
    for n in proches:
        pris=prendre_temps(c,n,min(4.,max(0.,besoin-heures)))
        if pris:actifs.append(n);heures+=pris
    return actifs,heures
def nourrir(c,n,e,a):
    from . import objets_bord as OB
    if a<1:
        mere=PF.parent(c,e,0);p=SA.corps(c,mere) if mere else None
        disponible=mere in e["aidants"] and p and p["nutrition"]>=650 and p.get("soif",0)<1.5
        if disponible and _u(c,e["id"],"allaitement")<.75:
            e["allaitement"]=True
            part=min(1.,p["nutrition"]/800.)
            p["nutrition"] = max(0., p["nutrition"] - part)
            return part
        e["allaitement"]=False
        return float(bool(c.vie.get("quarts") and OB.consommer(c,"lait_infantile",1)))
    from . import repas as RP
    if not c.vie.get("quarts"):return 0.
    portions=1 if a<4 else 2 if a<11 else RP.PORTIONS_PAQUET
    return RP._portions(c,portions,lambda k:OB.consommer(c,"rations",k))/portions
def grandir(c,n,e):
    p=SA.corps(c,n)
    if not p:return
    if p["decede"]:
        if not e["decede"]:
            e["decede"]=True;e["a_bord"]=False;c.noter(f"Décès déclaré au bord : {n}.")
        return
    if not e["a_bord"] or e["jour_maj"]>=c.jour:return
    a=age(c,e)
    from . import enfance as EN
    if c.vie.get("quarts"):
        proches, heures, etude = EN.soins_reels(c, e)
    else:
        proches,heures=aidants(c,e);etude=None
    e["aidants"]=proches
    soins=min(1.,heures/(6 if a<1 else 4 if a<5 else 2))
    part=nourrir(c,n,e,a);SA.nourrir(c,n,part)
    from . import repas as RP
    RP.apport_dependant(c,n,part,c.jour-1)
    e["heures_soins"]+=heures
    e["croissance"]=borne(e["croissance"]+.0007*(part-.85)-.001*max(0,.65-p["nutrition"]/1000.),.35,1.08)
    taille_gen=GEN.taille(e["genome"])
    cible=interpole(a,MASSE)*taille_gen**2*GEN.masse(e["genome"])*e["croissance"]
    masse=p["masse_kg"]+max(-.03,min(.12,cible-p["masse_kg"]))
    fraction=p["sang_ml"]/p["sang_total_ml"]
    p["masse_kg"]=masse;p["sang_total_ml"]=masse*(85-15*min(1.,a/5));p["sang_ml"]=p["sang_total_ml"]*fraction
    e["taille_m"]=interpole(a,TAILLE)*taille_gen*e["croissance"]**.25
    sante=min(p["nutrition"]/1000,p.get("o2_cellulaire",1000)/1000)
    p["maturation"]=EN.maturation(a)
    lecons=min(3.,max(0.,heures-(4 if a<5 else 1))) if a>=3 and e["enseignement"] else 0.
    if etude is not None:lecons=min(lecons,etude)
    e["heures_etude"]+=lecons
    for k in e["apprentissage"]:
        gain=soins*sante*(.45 if a<7 else .10) if k in ("motricite","langage","social") else lecons*sante*.28 if a>=5 else 0.
        e["apprentissage"][k]=min(1000.,e["apprentissage"][k]+gain)
    e["jour_maj"]=c.jour
    e["maturation_pubertaire"]=borne((a-10.5)/6.)
    if "genome" not in p:p["genome"]=e["genome"]
    END.actualiser(c,n,e.setdefault("endocrinien",{"type":"ovocytaire" if e["genre"]=="femme" else "spermatique","reserve":.9,"menopause":51,"cycle":28,"origine":e["jour_naissance"],"postpartum":0}),p,a)
    if p.get("prematurite_j",0)>0:p["prematurite_j"]-=1
    if a>=18 and not e.get("adulte"):
        e["adulte"]=True
        if max(e["apprentissage"].values())>=180 and _u(c,e["id"],"vocation")<.65:
            e["candidature"]="machines" if e["apprentissage"]["technique"]>=e["apprentissage"]["calcul"] else "intendance"
            c.noter(f"{n} souhaite candidater au service {e['candidature']}, à examiner au port.")
def masse_dependants(c):return sum((SA.corps(c,n) or {}).get("masse_kg",0.) for n in presents(c))
def masse_grossesses(c):return sum(8.*borne((c.jour-g["debut"])/266)**2*(1+.55*max(0,sum(x.get("vivant",True) for x in g.get("foetus",[{}]))-1)) for g in lire(c).get("grossesses",{}).values())
def respiration_dependant(c,n):return borne(((SA.corps(c,n) or {}).get("masse_kg",3.3)/70.)**.75,.10,1.2)
def sommeil_heures(c,n):
    e=enfants(c).get(n)
    if not e:return None
    a=age(c,e)
    return 14. if a<1 else 12. if a<5 else 10. if a<13 else 9. if a<18 else 8.
def journee(c):
    if not lire(c) and not (c.vie.get("besoins") or {}).get("couples"):return
    e=etat(c)
    if e["dernier_jour"]>=c.jour:return
    e["dernier_jour"]=c.jour
    for n,x in list(sorted(presents(c).items())):grandir(c,n,x)
    for g in list(e["grossesses"].values()):gestation(c,g)
    for n,r in sorted(e["profils"].items()):
        if n in adultes(c) and not (SA.corps(c,n) or {}).get("decede"):hormones(c,n,r)
    intimite(c)
    e["historique"]=[x for x in e["historique"] if x["type"]!="intimite" or x["jour"]>=c.jour-90]
def registre(c):return [{"nom":n,"age":round(age(c,e),2),"adulte":bool(e.get("adulte")),"candidature":e.get("candidature")} for n,e in sorted(presents(c).items())]


def engager(c,nom):
    """Accepte uniquement une candidature adulte spontanée, au port, sans recréer le corps."""
    from .vaisseau import Interdit
    from . import contenu as C
    c._a_quai()
    e=presents(c).get(nom)
    p=SA.corps(c,nom)
    if not e or age(c,e)<18 or not e.get("candidature") or not p or p["decede"]:
        raise Interdit("Aucune candidature adulte disponible sous ce nom.")
    if SA.capacites(c,nom)["conscience"]<850:
        raise Interdit("La personne ne peut pas commencer son service actuellement.")
    specialite=e["candidature"]
    niveau=e["apprentissage"]["technique" if specialite=="machines" else "calcul"]
    c.embaucher(nom,{"specialite":specialite,"competence":min(500,round(150+niveau*.35)),
        "technique":min(500,round(100+e["apprentissage"]["technique"]*.4)),
        "grade":C.MATELOT,"confiance":500,"naissance":e["naissance"],"epargne":0,
        "type_reproductif":"ovocytaire" if e["genre"]=="femme" else "spermatique"}, dependant=True)
    c.equipage[nom]["genre"]=e["genre"]
    from . import flotte, horloge
    etat(c)["historique"].append({
        "reference": "familles:engagement:" + e["id"], "type": "engagement",
        "date": horloge.instant_du_pas(c), "jour": c.jour, "coque": flotte.assurer_coque(c),
        "participants": {"recrue": e["personne_id"]}, "specialite": specialite})
    e.update(a_bord=False,engage=True,candidature=None)
    p["hors_bord"]=False;p["maturation"]={}
    profil(c,nom)
    c.noter(f"{nom} entre volontairement en service comme matelot.")
    return f"{nom} entre en service."


def probabilites_multiples(age_m,g,parite=0):
    """Ancrage naturel historique (accouchements, utilisé comme proxy de
    conception). Pas les taux récents gonflés par la PMA. Les triplés et plus
    sont des ordres de grandeur, non une table démographique exhaustive."""
    dz=.0051*interpole(age_m,((18,.65),(25,1.),(35,1.8),(39,2.),(45,.7),(50,0.)))
    dz*=GEN.risque(g,"hyperovulation")*(1+.12*min(4,parite))
    return {"monozygotes":.004,"dizygotes":min(.035,dz),"triples":min(.001,.00010*(dz/.0051)**2),"quadruples":.000001}

def tirer_zygotie(proba,u,mixte):
    """Tirage d'un ensemble de zygotes ; une valeur répétée signifie division."""
    if u<proba["quadruples"]:return [0,1,2,3]
    if u<proba["quadruples"]+proba["triples"]:
        return [0,0,1] if mixte<.2 else [0,1,2]
    if u<proba["quadruples"]+proba["triples"]+proba["monozygotes"]:return [0,0]
    if u<sum(proba.values()):return [0,1]
    return [0]

def creer_foetus(c,cle,mere,pere,r,s):
    from copy import deepcopy
    am,ap=c.age(adultes(c)[mere]),c.age(adultes(c)[pere])
    parite=sum(PF.parent(c,e,0)==mere for e in enfants(c).values())
    proba=probabilites_multiples(am,r["genome"],parite)
    zy=tirer_zygotie(proba,_u(c,cle,"multiple"),_u(c,cle,"triple_mixte"))
    n=len(zy)
    genomes={i:GEN.transmettre(c,r["genome"],s["genome"],cle+":"+str(i),am,ap) for i in set(zy)}
    retour=[]
    for i,z in enumerate(zy):
        # ~2/3 des monozygotes partagent le chorion ; amnios séparé le plus souvent.
        partage=zy.count(z)>1 and _u(c,cle,z,"chorion")<.70
        placenta=cle+":placenta:"+str(z if partage else i+10)
        amnios=placenta if partage and _u(c,cle,z,"amnios")<.02 else cle+":amnios:"+str(i)
        retour.append({"id":cle if n==1 else cle+"-"+str(i+1),"zygote":cle+":zygote:"+str(z),
                       "placenta":placenta,"amnios":amnios,"genome":deepcopy(genomes[z]),"croissance":1.,"vivant":True})
    return retour

def foetus_de(c,g):
    """Migration des gestations à un seul fœtus déjà sauvegardées."""
    if "foetus" not in g:
        GEN.completer(c,g["id"],g["genome"])
        g["foetus"]=[{"id":g["id"],"zygote":g["id"],"placenta":g["id"],"amnios":g["id"],"genome":g["genome"],"croissance":g["croissance"],"vivant":True}]
    return g["foetus"]
