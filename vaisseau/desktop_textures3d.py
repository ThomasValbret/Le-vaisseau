"""Textures procédurales du décor de Cursor, plaquées sur les surfaces 3D.

Les motifs restent déterministes et en coordonnées de la coque : la rotation
ou le zoom ne les déplace pas par rapport au matériau. Une passe de profondeur
logicielle (tri des faces) reste utilisée pour la projection orthographique.
"""
from math import sin,cos,pi
from functools import lru_cache
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QColor,QImage,QPainter,QPen,QPolygonF,QTransform,QRadialGradient,QLinearGradient

MATERIAUX={
 "acier":("#8d8796","#a9a3b1","#4b4654"),
 "aluminium":("#c3cad0","#e4e9ec","#77808a"),
 "regolithe":("#b08a66","#cba883","#6b4e38"),
 "titane":("#7190ab","#9bb7ce","#3b5066"),
 "composite":("#45434d","#66636f","#201e26")}
SOLS={"com":"#46566b","passerelle":"#574a63","infirmerie":"#94aca5","reacteur":"#5e4a44",
      "vie":"#575f45","quartiers":"#80674a","soute":"#6b5b48"}

def bruit(c,k=0):
    x,y,z=c
    h=(x*374761393+y*668265263+z*83492791+k*982451653)&0xffffffff
    h=((h^(h>>13))*1274126177)&0xffffffff
    return (h^(h>>16))/4294967296

@lru_cache(maxsize=1024)
def texture(materiau,couleur,genre,c,force=10):
    t=64;im=QImage(t,t,QImage.Format.Format_ARGB32_Premultiplied);im.fill(QColor(couleur))
    p=QPainter(im);m=MATERIAUX.get(materiau,MATERIAUX["acier"])
    def rect(x,y,w,h,col):p.fillRect(QRectF(x,y,w,h),QColor(col))
    def point(x,y,r,col):
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(col));p.drawEllipse(QPointF(x,y),r,r)
    if genre=="paroi":
        rect(0,0,64,5,m[1]);rect(0,57,64,7,m[2])
        for x in (4,58):
            for y in (9,53):point(x,y,1.8,m[2])
    else:
        voile={"aluminium":"#26ffffff","regolithe":"#40c98f5a","titane":"#386f9cc0","composite":"#4d000000"}.get(materiau)
        if voile:rect(0,0,t,t,voile)
        rect(0,0,64,3,"#20ffffff");rect(0,0,3,64,"#20ffffff");rect(0,61,64,3,"#28000000")
        if genre=="quartiers":
            rect(0,30,64,3,"#30000000");rect(19 if c[1]%2 else 48,0,3,30,"#30000000")
        if genre=="chassis":
            for j in (6,28,50):
                rect(0,j,64,5,m[2]);rect(j,0,5,64,m[2])
    if materiau=="regolithe":
        for i in range(12):point(bruit(c,i)*64,bruit(c,i+20)*64,1+2*bruit(c,i+40),"#467c5a3f" if i%2 else "#2bffe6c5")
    elif materiau=="composite":
        p.setPen(QPen(QColor("#20ffffff"),2))
        for i in range(-4,8):p.drawLine(i*16,64,(i+4)*16,0)
    elif materiau in ("titane","aluminium"):
        for i in range(5):rect(6,8+i*12,52,1,"#18ffffff")
    if bruit(c,4)>.8:rect(0,0,64,64,"#0f000000")
    # Même lumière chaude que le décor initial, proportionnelle à l'énergie.
    if force<10:rect(0,0,64,64,QColor(12,8,18,round((10-force)*13)).name(QColor.NameFormat.HexArgb))
    halo=QRadialGradient(32,32,49);halo.setColorAt(0,QColor(255,215,173,round(force*3.4)));halo.setColorAt(1,QColor(255,215,173,0))
    p.fillRect(im.rect(),halo);p.end();return im

def plaquer(p,poly,im):
    if len(poly)!=4:return
    src=QPolygonF([QPointF(0,0),QPointF(im.width(),0),QPointF(im.width(),im.height()),QPointF(0,im.height())])
    tr=QTransform()
    if not QTransform.quadToQuad(src,poly,tr):return
    p.save();p.setTransform(tr,True);p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform,True)
    p.drawImage(QPointF(0,0),im);p.restore()

@lru_cache(maxsize=24)
def ciel(largeur,hauteur):
    im=QImage(max(1,largeur),max(1,hauteur),QImage.Format.Format_RGB32)
    p=QPainter(im);g=QLinearGradient(0,0,largeur,hauteur)
    g.setColorAt(0,QColor("#17131f"));g.setColorAt(1,QColor("#0c0b12"));p.fillRect(im.rect(),g)
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(180):
        x=bruit((i,1,0))*largeur;y=bruit((i,2,0))*hauteur
        r=.45+bruit((i,3,0))*.9
        p.setBrush(QColor(255,240,225,round(55+bruit((i,4,0))*140)))
        p.drawEllipse(QPointF(x,y),r,r)
    p.end();return im


@lru_cache(maxsize=12)
def table_tracage(largeur, hauteur):
    """Grille d'affichage sans astres ni mesure physique."""
    image = QImage(max(1, largeur), max(1, hauteur), QImage.Format.Format_RGB32)
    p = QPainter(image)
    degrades = QLinearGradient(0, 0, largeur, hauteur)
    degrades.setColorAt(0, QColor("#17282e"))
    degrades.setColorAt(1, QColor("#0b1318"))
    p.fillRect(image.rect(), degrades)
    for pas, couleur in ((24, QColor(121, 177, 175, 13)), (120, QColor(121, 177, 175, 27))):
        p.setPen(couleur)
        for x in range(largeur // 2 % pas, largeur, pas):
            p.drawLine(x, 58, x, max(58, hauteur - 58))
        for y in range(hauteur // 2 % pas, hauteur, pas):
            if 58 <= y <= hauteur - 58:
                p.drawLine(0, y, largeur, y)
    p.end()
    return image
