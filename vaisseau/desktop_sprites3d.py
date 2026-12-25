"""Port natif du pixel art de personnages.js, 12×16 pixels.

Même graine FNV-1a, mêmes palettes, coiffures et poses. Aucune donnée
d'apparence tirée d'une identité réelle ; le nom fictif est la seule graine.
"""
from functools import lru_cache
from PySide6.QtCore import Qt,QRectF
from PySide6.QtGui import QImage,QPainter,QColor

TEINTS=("#f3cfb0","#e2b48f","#c99470","#a8714c","#8a5a3c","#5f3d29")
TIGNASSES=("#1b1412","#3a251a","#6a4025","#a5622e","#d8b46a","#8f8a86","#7a2f22")
COMBINAISONS={"machines":"#d97f34","navigation":"#9468b8","transmissions":"#4585c4","medecine":"#e9e4d8",
    "securite":"#bb4335","intendance":"#c9b03e","armement":"#e8785c","science":"#58ab98",
    "piratage":"#d9487f","combat":"#a75545","negociation":"#83b870"}

def graine(nom):
    h=2166136261
    # JS charCodeAt(0) : premier code UTF-16 de chaque caractère.
    for c in nom:
        u=int.from_bytes(c.encode("utf-16-le")[:2],"little")
        h=((h^u)*16777619)&0xffffffff
    return h

def sombre(c,f=.7):
    q=QColor(c)
    return QColor(round(q.red()*f),round(q.green()*f),round(q.blue()*f)).name()

@lru_cache(maxsize=1024)
def portrait(nom,metier,sens="bas",pose="debout",chef=False,blesse=False,age=35):
    im=QImage(12,16,QImage.Format.Format_ARGB32_Premultiplied);im.fill(Qt.GlobalColor.transparent)
    g=QPainter(im);n=graine(nom)
    peau=TEINTS[n%6];poil="#c9c5c0" if age>55 else TIGNASSES[(n>>4)%7]
    coupe=(n>>8)%7;barbe=(n>>12)%5==0;lunettes=(n>>15)%5==0
    large=int((n>>18)%3==0);petit=int((n>>21)%4==0)
    tenue=COMBINAISONS.get(metier,"#8b8f99");ombre=sombre(tenue);bottes="#2b2731"
    if sens=="gauche":g.translate(12,0);g.scale(-1,1)
    cote=sens in ("gauche","droite");dos=sens=="haut";y=petit;a=3-large;l=6+2*large
    def p(x,y,w,h,c):g.fillRect(x,y,w,h,QColor(c))
    g1,g2=(1,0) if pose=="marche1" else (0,1) if pose=="marche2" else (0,0)
    if cote:
        e=1 if pose=="marche1" else -1 if pose=="marche2" else 0
        p(5-e,12,2,3,ombre);p(5-e,15,3,1,bottes)
        p(5+e,12,2,3,sombre(tenue,.85));p(5+e,15,3,1,bottes)
        p(4,7+y,4,6-y,tenue);p(5,8+y,2,4-y,ombre);p(5,11,2,1,peau)
    else:
        p(4,12,2,3-g1,ombre);p(4,15-g1,2,1,bottes)
        p(6,12,2,3-g2,ombre);p(6,15-g2,2,1,bottes)
        p(a,7+y,l,5-y,tenue);p(4,11,4,2,tenue)
        p(a,8+y,1,3-y,ombre);p(a+l-1,8+y,1,3-y,ombre)
        p(a,11-g1,1,1,peau);p(a+l-1,11-g2,1,1,peau);p(4,12,4,1,sombre(tenue,.5))
        if not dos:
            p(6,7+y,1,4-y,ombre)
            if metier=="medecine":p(4,8+y,1,1,"#d2503f")
    if chef:p(a,7+y,2,1,"#f0c75e");p(a+l-2,7+y,2,1,"#f0c75e")
    p(3,2+y,6,5,peau);p(3,6+y,6,1,sombre(peau,.85))
    if not dos:
        if cote:p(7,4+y,1,1,"#17131a")
        else:p(4,4+y,1,1,"#17131a");p(7,4+y,1,1,"#17131a")
        if lunettes:
            g.setOpacity(.75)
            if cote:p(6,4+y,3,1,"#a9d4e8")
            else:p(3,4+y,2,1,"#a9d4e8");p(7,4+y,2,1,"#a9d4e8")
            g.setOpacity(1)
        if barbe:
            if cote:p(6,6+y,3,1,poil)
            else:p(3,5+y,1,2,poil);p(8,5+y,1,2,poil);p(4,6+y,4,1,poil)
    if coupe!=6 or age<40:
        p(3,1+y,6,5 if dos else 2,poil)
        if coupe==0:
            g.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear);g.fillRect(3,1+y,6,1,Qt.GlobalColor.transparent)
            g.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        if cote:p(3,2+y,2,3,poil)
        if coupe in (2,5):
            p(2,2+y,1,6 if coupe==5 else 4,poil)
            if not cote:p(9,2+y,1,6 if coupe==5 else 4,poil)
            if dos:p(3,5+y,6,3 if coupe==5 else 1,poil)
        if coupe==3:p(2 if cote else 5,y,2,2,poil)
        if coupe==4:p(5,y,2,2,poil)
    if blesse:
        p(3,3+y,6,1,"#f5f1e8")
        if not dos:p(7,3+y,1,1,"#d2503f")
    g.end();return im
