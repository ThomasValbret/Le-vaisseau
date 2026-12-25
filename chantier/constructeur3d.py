"""Catalogue et construction native, à partir des 39 fiches de la PR #35.

Les dimensions et masses sont celles du moteur à cellules cubiques de 2 m ;
on ne fait pas tourner le générateur 2D ni ses règles de simulation.
"""
from collections import Counter
from math import ceil,sqrt,pi
from copy import deepcopy
from . import contenu as CT
from .modeles3d import MODELES,VARIANTES as V
from .spatial3d import Plan3D,Vol3D,Cellule,Surface,Objet,Personne,Tambour,AXES,G,PAS,add,mul,sub,norme,VARIANTES
from .capacites3d import fiche
from .simulation3d import Simulation3D,M_AIR
from . import parois as PA


def catalogue():
    return ["garant_3d",*sorted(MODELES),*(m+":"+v for m in sorted(MODELES) for v in sorted(V))]


def definition(id_):
    modele,_,variant=id_.partition(":")
    if modele=="garant_3d":return {"nom":"La Parole · refonte axiale","equipage":10,"forme":"tour","jours":48,"acceleration":.2,"grade":0,"plus":{}}
    m=deepcopy(MODELES[modele])
    if variant:
        v=V[variant]
        m["nom"]+=", "+v["nom"];m["plus"]={k:n for k,n in m["plus"].items() if k not in v.get("sans",())}
        for k,n in v.get("plus",{}).items():m["plus"][k]=m["plus"].get(k,0)+n
        m["jours"]=round(m["jours"]*v.get("jours",1))
        m["acceleration"]*=v.get("acceleration",1)
        for k in ("parois","pavillon"):
            if k in v:m[k]=v[k]
        m["etat"]=v.get("etat",(1000,1000));m["prix_variante"]=v["prix"]
    return m


def composer(id_):
    m=definition(id_);gens=m["equipage"];jours=m["jours"];mat=m.get("parois","acier");moteur=m.get("moteur","moteur")
    n=Counter({"pilotage":2+gens//60,"transmissions":1+gens//80,"archive":1,"cuisine":1+gens//50,
        "medical":1,"atelier":1,"capteur":1,"dortoir":ceil(gens/6),"recycleur":ceil(gens/12),
        "sanitaires":ceil(gens/12),"carre":max(1,gens//20),"soute":ceil(gens*jours/160),
        "reacteur":1,"radiateur":2,"reservoir":max(1,ceil(gens/12))})
    n.update(m.get("plus",{}))
    inter=[k for k,q in sorted(n.items()) for _ in range(q) if CT.TUILES[k]["lieu"]=="interieur"]
    ext=[k for k,q in sorted(n.items()) for _ in range(q) if CT.TUILES[k]["lieu"]=="exterieur"]
    # Volumes de circulation réservés au milieu du pont, ainsi que la cage d'accès.
    # Les tours empilent des tranches suivant l'axe de poussée ; les coques couchées
    # ont une seule tranche verticale mais des parois d'appui côté moteur.
    tour=m.get("forme","tour")!="couchee"
    largeur=max(6,ceil(sqrt(max(30,len(inter)/3))))
    profondeur=max(4,largeur)
    if tour:
        nx=max(2,ceil((len(inter)+gens)/(largeur*profondeur-profondeur)))
        ny,nz=largeur,profondeur
    else:
        nx=max(5,ceil((len(inter)+gens)/(largeur-1)))
        ny,nz=largeur,1
    p=Plan3D();p.modele=id_;p.axe=(-1,0,0);p.budget=0
    for x in range(nx):
        for y in range(ny):
            for z in range(nz):
                c=x,y,z;cell=Cellule(materiau=mat,nom=f"Pont {x+1}",compartiment=str(x if tour else 0))
                p.cases[c]=cell
    for c,cell in p.cases.items():
        cell.surfaces=[Surface(mul(d,-1),mat,sorte="coque") for d in AXES if add(c,d) not in p.cases]
        if tour and c[1]!=0 and not cell.surface(p.axe):cell.surfaces.append(Surface(p.axe,mat,sorte="pont"))
    # Pour une coque couchée, un sol conventionnel z+ est conservé. Pour une
    # tour, les appuis sont sur le pont axial, sauf dans la cage.
    places=[c for c in sorted(p.cases) if c[1]!=0]
    def objet(k,face,caps=None):
        f=CT.TUILES[k];materiau=mat if mat in f["materiaux"] else f["materiaux"][0]
        base=f["volume"]*CT.MATERIAUX[materiau]["densite"]*CT.MATERIAUX[materiau]["prix"]+f.get("composants",0)*CT.PRIX_COMPOSANT
        masse=(f["volume"]*CT.MATERIAUX[materiau]["densite"]+f.get("composants",0)*.5)*1000*1.1
        return Objet(f["nom"],face,base,"sanglee",k,masse,materiau=materiau,capacites=caps or {})
    for c,k in zip(places,inter):
        face=p.axe if tour else (0,0,1)
        if not p.cases[c].surface(face):p.cases[c].surfaces.append(Surface(face,mat,sorte="pont" if face[2] or face==p.axe else "cloison"))
        p.cases[c].objets.append(objet(k,face))
    # Un fauteuil par personne sur une case réservée.
    for c in places[len(inter):len(inter)+gens]:
        face=p.axe if tour else (0,0,1)
        if not p.cases[c].surface(face):p.cases[c].surfaces.append(Surface(face,mat,sorte="pont" if face[2] or face==p.axe else "cloison"))
        p.cases[c].objets.append(Objet("Fauteuil à accélération",face,300,"renforce","fauteuil",120))
    # Dimensionnement électrique et thermique depuis les fiches, avant propulsion.
    demande=sum(max(0,-CT.TUILES[k].get("energie",0))*q for k,q in n.items())
    reacteurs=max(1,ceil(demande/90))
    libres=[c for c in sorted(p.cases) if not p.cases[c].objets and c[1]!=0]
    for c in libres[:max(0,reacteurs-n["reacteur"])]:
        face=p.axe if tour else (0,0,1)
        if not p.cases[c].surface(face):p.cases[c].surfaces.append(Surface(face,mat,sorte="pont" if face[2] or face==p.axe else "cloison"))
        p.cases[c].objets.append(objet("reacteur",face))
    ext+=["radiateur"]*max(0,ceil((demande+reacteurs*60)/50)-n["radiateur"])
    # Les propulseurs principaux sont derrière le plan ; chaque jet dispose
    # d'un trajet libre. Pour les grandes coques, on prolonge la grappe hors bord.
    supports=[(nx,y,z) for y in range(ny) for z in range(nz)]
    PA.marquer(p,sol=p.axe if tour else (0,0,1))
    masse_est=PA.masse_structure_kg(p)
    carb=1000*30*n["reservoir"]
    f=CT.TUILES[moteur];kn=f.get("poussee",f.get("jet",0))
    nm=min(len(supports),max(2,ceil((masse_est+carb)*m["acceleration"]/max(1,kn*1000))))
    # Paires symétriques autant que possible.
    supports.sort(key=lambda c:(abs(c[1]-(ny-1)/2)+abs(c[2]-(nz-1)/2),c))
    angle=0 if m.get("debattement")==0 else 16 if m.get("debattement")==2 else 8
    for c in supports[:nm]:
        o=objet(moteur,(-1,0,0),{"axe":[-1,0,0],"angle":angle})
        p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    # Les radiateurs, capteurs, armes du catalogue se montent le long des flancs.
    emplacements=[((x,y,z),(0,1 if y==-1 else -1,0)) for x in range(nx) for y in (-1,ny) for z in range(nz)]
    emplacements += [((x,y,z),(0,0,1 if z==-1 else -1)) for x in range(nx) for y in range(ny) for z in (-1,nz)]
    for (c,face),k in zip(emplacements,ext):
        o=objet(k,face);p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    for c,face in [((x,y,z),(0,1 if y==-1 else -1,0)) for x in (0,nx-1) for y in (-1,ny) for z in (0,nz-1)]:
        if c in p.cases:continue
        o=objet("tuyeres_froides",face,{"axe":list(face),"angle":75,"ejection":.65,"carburant":"gaz"})
        p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    # Préserver l'existence des bras dans la fiche. Une couronne réelle n'est
    # activée que si ses volumes correspondent au rayon, pas à un g artificiel.
    if m.get("bras") and tour:
        centre=(nx//2, (ny-1)/2, (nz-1)/2)
        rayon=min(m["bras"],max(2.,(min(ny,nz)-1)*PAS/2))
        rpm=min(4.,sqrt(G/rayon)*60/(2*pi))
        # rayon axial réel du modèle, zone habitable seulement ; arrêté au départ
        p.tambour=Tambour(p.axe,tuple(v*PAS for v in centre),0,rayon*.45,rayon,PAS)
    PA.marquer(p,sol=p.axe if tour else (0,0,1))
    poids=[];ergols={"gaz":max(1000.,gens*500.)}
    masses=PA.masses_volume(p)
    for c,cell in p.cases.items():
        poids.append((c,masses[c]))
        for o in cell.objets:
            f=fiche(o)
            if f.get("carburant") and f.get("tonnes"):ergols[f["carburant"]]=ergols.get(f["carburant"],0)+1000*f["tonnes"]
    total=sum(m for _,m in poids) or 1
    p.origine=tuple(sum(c[i]*PAS*m for c,m in poids)/total for i in range(3))
    if p.tambour:p.tambour.centre=sub(p.tambour.centre,p.origine)
    sec=PA.masse_seche_banc(p,gens,gens*jours*4)
    x,y,z=[max(2.,(b-a+1)*PAS) for a,b in p.bornes()]
    masse=sec+sum(ergols.values())
    vol=Vol3D(sec,ergols,tuple(masse*d/12 for d in (y*y+z*z,x*x+z*z,x*x+y*y)))
    p.budget=0
    stocks={"rations":gens*jours,"eau":gens*jours*3,"air":M_AIR*gens,"medicaments":gens*2,"composants":gens*3,"extincteur":max(2,gens//5)}
    return p,vol,stocks


def prix(plan,id_):
    return round((sum(40+20*len(c.surfaces)+sum(o.prix for o in c.objets) for c in plan.cases.values()))*definition(id_).get("prix_variante",1))


def embarquer(p,noms):
    places=[c for c,cell in sorted(p.cases.items()) if cell.accessible]
    if not places:raise ValueError("Aucun pont")
    for i,nom in enumerate(noms):p.gens[nom]=Personne(nom,places[i%len(places)],p.axe)
