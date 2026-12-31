"""Génome réduit : allèles diploïdes, chromosomes sexuels, mitochondries et
mutations. Les fréquences de fondateurs sont des paramètres de population,
pas un test génétique ni une représentation exhaustive du génome humain.
"""
from copy import deepcopy
from math import exp, log, sqrt, cos, pi
from .histoire import tirage

# 12 loci indépendants par caractère. Effets centrés, additifs, sans origine
# ethnique ni déterminisme des aptitudes mentales, de la personnalité ou du métier.
TRAITS=("taille","masse","os","metabolisme","risque_diabete","risque_cardiaque","hyperovulation")
LOCI=12
# nom, transmission, fréquence allélique fondatrice illustrative, délai en années
VARIANTS={
 "CFTR":("recessif",.015,0.),
 "HBB":("recessif",.012,.5),
 "PAH":("recessif",.008,.1),
 "F8":("lie_X",.00015,0.),
 "LDLR":("dominant",.002,18.),
 "HTT":("dominant",.00004,35.),
 "MT_ND":("mitochondrial",.0001,10.),
}
def u(c,*cles):return (tirage(c.graine,"genetique",*cles)%1000000+.5)/1000000
def borne(v,a,b):return max(a,min(b,v))
def normal(c,*cles):
    return sqrt(-2*log(u(c,*cles,"a")))*cos(2*pi*u(c,*cles,"b"))
def completer(c,nom,g,*,type_=None):
    """Migration paresseuse des trois anciennes paires d'allèles ; sans les changer."""
    if "loci" in g:return g
    g["loci"]={k:[[int(u(c,nom,k,i,j)<.5) for j in range(2)] for i in range(LOCI)] for k in TRAITS}
    g["chromosomes"]="XX" if type_=="ovocytaire" else "XY" if type_=="spermatique" else "XX" if u(c,nom,"chromosomes")<.5 else "XY"
    g["variants"]={}
    for k,(mode,q,_) in VARIANTS.items():
        copies=1 if mode=="mitochondrial" or (mode=="lie_X" and g["chromosomes"]=="XY") else 2
        g["variants"][k]=[int(u(c,nom,k,i)<q) for i in range(copies)]
    g["mutations"]={"ponctuelles":0,"modelisees":[]}
    return g

def score(g,k):
    p=g.get("loci",{}).get(k,())
    return (sum(sum(x) for x in p)-len(p))/sqrt(max(1,len(p)/2)) if p else 0.
def taille(g):
    if "loci" not in g:return sum(g["taille"])/2
    return borne(1+.045*score(g,"taille")+.35*(sum(g["taille"])/2-1),.78,1.22)
def masse(g):return borne(1+.06*score(g,"masse"),.75,1.25)
def risque(g,k):return exp(borne(.35*score(g,k),-1.5,1.5))

def transmettre(c,a,b,cle,age_m,age_p):
    """Méiose réduite : un allèle par parent à chaque locus, X paternel
    uniquement aux XX, mitochondrial maternel. Les mutations nouvelles ne
    sont pas confondues avec les effets somatiques de l'irradiation.
    """
    g={k:[a[k][int(u(c,cle,k,0)*2)],b[k][int(u(c,cle,k,1)*2)]] for k in ("abo","rh","taille")}
    xx=u(c,cle,"sexe")<.5
    g["chromosomes"]="XX" if xx else "XY"
    g["loci"]={k:[[a["loci"][k][i][int(u(c,cle,k,i,0)*2)],b["loci"][k][i][int(u(c,cle,k,i,1)*2)]] for i in range(LOCI)] for k in TRAITS}
    g["variants"]={}
    for k,(mode,_,_) in VARIANTS.items():
        aa,bb=a["variants"][k],b["variants"][k]
        x=aa[int(u(c,cle,k,0)*len(aa))]
        if mode=="mitochondrial" or (mode=="lie_X" and not xx):g["variants"][k]=[x]
        else:g["variants"][k]=[x,bb[int(u(c,cle,k,1)*len(bb))]]
    # Environ 60–70 SNV de novo par génération à 30 ans, ordre de grandeur.
    moyenne=max(15.,70+1.5*(age_p-30)+.35*(age_m-30))
    nombre=max(0,round(moyenne+sqrt(moyenne)*normal(c,cle,"dnm")))
    g["mutations"]={"ponctuelles":nombre,"modelisees":[]}
    # Taille de cible effective par gène : approximation volontaire, distincte
    # du nombre total de SNV. La plupart ne touchent aucun caractère modélisé.
    for k,v in g["variants"].items():
        for i in range(len(v)):
            if u(c,cle,"mutation",k,i)<nombre*1e-6:
                v[i]=1-v[i];g["mutations"]["modelisees"].append([k,i])
    for k,p in g["loci"].items():
        for i,v in enumerate(p):
            for j in range(2):
                if u(c,cle,"mutation",k,i,j)<nombre*2e-8:
                    v[j]=1-v[j];g["mutations"]["modelisees"].append([k,i,j])
    return g

def expression(g,k):
    mode,_,_=VARIANTS[k];a=g["variants"][k]
    if mode=="recessif":return all(a)
    if mode=="lie_X":return all(a) # les hétérozygotes peuvent aussi avoir des symptômes, voir ci-dessous
    return any(a)
def manifestations(c,nom,p,age):
    """Un génotype n'est pas un diagnostic. Début différé et pénétrance
    propres au personnage ; les maladies effectives appartiennent à sante."""
    from . import sante as SA
    g=p.get("genome")
    if not g or "variants" not in g or p["decede"]:return
    mapping={"CFTR":"mucoviscidose","HBB":"drepanocytose","PAH":"phenylcetonurie",
             "F8":"hemophilie","LDLR":"hypercholesterolemie_familiale",
             "HTT":"huntington","MT_ND":"mitochondriopathie"}
    for k,(_,_,debut) in VARIANTS.items():
        if not expression(g,k):continue
        if age<debut:continue
        # Penetrance réduite pour le proxy mitochondrial ; début variable HTT.
        if k=="MT_ND" and u(c,nom,k,"penetrance")>=.5:continue
        if k=="HTT" and age<debut+20*u(c,nom,k,"debut"):continue
        id_="genetique:"+k
        if any(m["id"]==id_ for m in p["maladies"]):continue
        SA.maladie(c,nom,mapping[k],round(250+350*u(c,nom,k,"gravite")),p["minute"],
                   etiologie="hereditaire" if not any(x[0]==k for x in g["mutations"]["modelisees"]) else "mutation_de_novo",identifiant=id_)
    # Risque polygénique n'est pas une maladie certaine : interaction âge et milieu.
    for trait,maladie,minimum,taux in (("risque_diabete","diabete",35,.00003),("risque_cardiaque","insuffisance_cardiaque",50,.000015)):
        if age<minimum or any(m["type"]==maladie for m in p["maladies"]):continue
        milieu=1+2*max(0.,1-p["nutrition"]/1000)+p.get("stress",0)/1000
        if u(c,nom,trait,p["minute"]//1440)<taux*risque(g,trait)*milieu:
            SA.maladie(c,nom,maladie,200,p["minute"],etiologie="multifactorielle",identifiant="polygenique:"+trait)
