"""Décor intérieur volumique, à partir des silhouettes détaillées du client Qt.

Les motifs existants ne sont plus dessinés dans un repère XY absolu. Leurs
primitives deviennent des volumes extrudés sur la face réelle de montage.
Rendu uniquement : aucune modification du plan ni de la simulation.
"""
from math import cos,sin,pi,hypot
from PySide6.QtGui import QColor
from chantier.spatial3d import add,mul,cross,dot
from .desktop_vues import Vues,TAILLE

def base_face(n):
    u=(0,1,0) if n[0] else (1,0,0)
    if sum(n)<0:u=mul(u,-1)
    v=mul(cross(n,u),-1)
    return u,v

def eclaircir(c,f):
    q=QColor(c)
    return QColor.fromRgbF(min(1,q.redF()*f),min(1,q.greenF()*f),min(1,q.blueF()*f)).name()

class Marque:
    def setZValue(self,*_):pass

class Relief:
    def __init__(self,c,face,regard,ajouter,etat=1000,profondeur=.45):
        self.c,self.n,self.regard,self.ajouter=c,face,regard,ajouter
        self.u,self.v=base_face(face)
        self.origine=add(c,mul(face,-profondeur))
        self.niveau=0;self.etat=etat
    def point(self,x,y,z):
        return add(add(add(self.origine,mul(self.u,x-.5)),mul(self.v,y-.5)),mul(self.n,z))
    def volume(self,contour,c,bord,epaisseur=None):
        # Relief cohérent : les détails apparaissent sur la face du mobilier,
        # et les chants restent visibles lorsque la caméra tourne.
        z=.045 if self.niveau==0 else .13+min(self.niveau,30)*.003
        bas=0 if self.niveau==0 else .055
        if epaisseur is not None:z=epaisseur
        self.niveau+=1
        if self.etat<300:c=eclaircir(c,.45)
        elif self.etat<700:c=eclaircir(c,.78)
        haut=[self.point(x,y,z) for x,y in contour]
        fond=[self.point(x,y,bas) for x,y in contour]
        self.ajouter(haut,self.c,c,bord,.0001*self.niveau)
        for i in range(len(contour)):
            j=(i+1)%len(contour)
            self.ajouter([fond[i],fond[j],haut[j],haut[i]],self.c,eclaircir(c,.64 if i%2 else .81),bord)
        return Marque()
    def _rect(self,x,y,w,h,c,bord="#29313b"):
        x,y,w,h=(v/TAILLE for v in (x,y,w,h))
        return self.volume([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,bord)
    def _ellipse(self,x,y,w,h,c,bord="#29313b"):
        x,y,w,h=(v/TAILLE for v in (x,y,w,h))
        return self.volume([(x+w*(.5+.5*cos(i*pi/8)),y+h*(.5+.5*sin(i*pi/8))) for i in range(16)],c,bord)
    def _trait(self,x,y,u,v,c,largeur=1):
        x,y,u,v=(a/TAILLE for a in (x,y,u,v));l=hypot(u-x,v-y)
        if l<1e-8:return Marque()
        dx,dy=-(v-y)/l*largeur/(2*TAILLE),(u-x)/l*largeur/(2*TAILLE)
        return self.volume([(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy),(x-dx,y-dy)],c,c)
    def _texte(self,*_):
        # Les noms et les sigles inconnus sont affichés en espace écran,
        # après le tri des volumes.
        return Marque()

def meuble(c,o,regard,ajouter,symbole="?",profondeur=.45):
    r=Relief(c,o.face,regard,ajouter,o.etat,profondeur)
    k=o.type
    if k=="fauteuil":k="siege"
    if k=="guide_fils":
        # Une poignée n'est pas une caisse posée sur tout le mobilier.
        r._rect(1,7,3,4,"#667c8d");r._rect(1,26,3,4,"#667c8d")
        r._trait(2.5,9,2.5,28,"#d1ba8c",1.8)
    elif k=="caisson":
        r._rect(3,3,30,30,"#64758c")
        r._rect(6,5,24,26,"#bed7df")
        r._rect(9,8,18,8,"#3e5a72")
        r._rect(8,24,20,4,"#e7b66c")
    elif k=="hangar":
        r._rect(2,2,32,32,"#485968")
        r._rect(4,5,28,25,"#242f39")
        for i in range(4):r._rect(5+i*7,4,4,3,"#e0b26c")
        r._rect(10,9,16,19,"#9eb1c5")
        r._rect(14,6,8,25,"#d6e0e9")
        r._rect(7,15,22,6,"#708da5")
        r._rect(16,12,4,5,"#84cbd0")
    elif k in ("lance_missiles","affut_missiles"):
        # Trois tubes sur un berceau, pas une tourelle à canons.
        r._rect(2,2,32,32,"#394a5a")
        for i in range(3):
            r._rect(5+i*9,6,7,24,"#a4aebb")
            r._ellipse(5+i*9,4,7,7,"#15232f")
            r._ellipse(7+i*9,6,3,3,"#d2aa70")
        r._rect(4,28,28,4,"#dfa366")
    elif k=="arme":
        r._ellipse(5,9,26,24,"#43566a")
        r._ellipse(9,12,18,18,"#9eb1bf")
        for x in (11,22):
            r._rect(x,1,4,22,"#c7d4da")
            r._rect(x,0,4,3,"#182937")
        r._rect(13,23,10,5,"#ba8b55")
    elif k=="antimissile":
        r._ellipse(6,12,24,21,"#526575")
        r._rect(8,9,21,15,"#9aaebb")
        for x in (10,15,20,25):r._rect(x,3,3,14,"#d4dfe3")
        r._ellipse(25,23,6,6,"#7ebbc7")
    elif k in ("reserve_eau","oxygene","reserve_oxygene","recycleur_eau"):
        r._rect(5,4,26,28,"#557383")
        for x in (7,20):
            r._rect(x,7,9,21,"#a1bdc6")
            r._ellipse(x,4,9,8,"#d0e0e2")
            r._rect(x,17,9,3,"#4d9dc9" if k!="oxygene" else "#89bca2")
        r._rect(10,30,16,2,"#69848f")
    elif k in ("transmissions","antenne","archive","automate","baie_intrusion","condensateurs"):
        r._rect(2,2,32,32,"#354458")
        if k in ("transmissions","antenne"):
            for i in range(3):
                r._rect(5,5+9*i,25,6,"#657a94")
                r._ellipse(25,6+9*i,3,3,("#74e0b0","#ffb457","#74e0b0")[i])
        elif k=="archive":
            r._rect(6,5,24,24,"#e6c66a");r._rect(9,8,18,18,"#5a4a2a")
            r._ellipse(13,12,10,10,"#c0392f");r._ellipse(16,15,4,4,"#e8604f")
        elif k=="condensateurs":
            for i in range(4):
                r._rect(4+7*i,6,5,23,"#8d9aa6");r._rect(4+7*i,10,5,4,"#5aa8ff");r._rect(6+7*i,3,2,3,"#e0a45c")
        else:
            r._rect(5,5,26,10,"#ff5c7a" if k=="baie_intrusion" else "#79d0d6")
            r._rect(7,20,22,3,"#74e0b0");r._rect(7,25,16,3,"#f0c75e")
    elif k in ("recycleur","centrale","armurerie","navette"):
        r._rect(2,2,32,32,"#4d6a5e" if k=="recycleur" else "#3c4652")
        if k=="recycleur":
            r._ellipse(6,5,24,24,"#2c3f38")
            for i in range(4):
                a=i*pi/2+.3
                r._trait(18+3*cos(a),17+3*sin(a),18+9*cos(a+.6),17+9*sin(a+.6),"#a5c9b4",3)
        elif k=="centrale":
            for x in (10,25):
                for y in (10,25):r._ellipse(x-5,y-5,10,10,"#22303a");r._ellipse(x-3,y-3,6,6,"#7fd6e8")
            r._rect(16,4,3,28,"#f0c75e");r._rect(4,16,28,3,"#f0c75e")
        elif k=="armurerie":
            for x in (8,15):
                r._rect(x,10,4,20,"#9aa3ab");r._rect(x-1,24,6,3,"#5b636b")
            for y in (10,22):r._rect(23,y,8,7,"#d9e6ee");r._ellipse(25,y+1,3,3,"#ff7d5c")
        else:
            r.volume([(.5,.1),(.72,.42),(.86,.82),(.14,.82),(.28,.42)],"#e9e4d8","#364454")
            r._rect(15,10,6,5,"#4f8fd0");r._rect(11,29,4,3,"#ff9d5c");r._rect(21,29,4,3,"#ff9d5c")
    elif k=="capteur":
        r._rect(3,3,30,30,"#394a5a")
        r._ellipse(5,5,26,26,"#93b7c8")
        r._ellipse(11,11,14,14,"#d6e5ec")
        r._ellipse(15,15,6,6,"#405f7b")
    else:
        Vues._meuble(r,{"type":k,"symbole":symbole},0,0)
    return r
