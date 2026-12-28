"""Carte native Qt : projection de véritables coordonnées spatiales."""
import math
from PySide6.QtCore import Qt,QPointF,QRectF,Signal,QTimer
from PySide6.QtGui import QPainter,QColor,QPen,QPolygonF
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QPushButton,
                              QCheckBox,QSpinBox,QComboBox,QLineEdit,QSplitter,QListWidget,QListWidgetItem)
from chantier.spatial3d import dot,sub,add,mul,norme
from .carte3d import carte,point
from societe.orbites import SOLEIL

COUCHES=("orbites","noms","habitats","ports","navires","trajets","gisements")
NOMS=("Orbites","Noms","Habitats","Ports","Vaisseaux","Trajets","Gisements")
COULEURS={"planète":"#86b7df","géante":"#c4b397","lune":"#9ea9b8","naine":"#c0a3bc","astéroïde":"#738293","comète":"#99c9cc",
          "port":"#87d2b1","habitat":"#c0a6df","navire":"#cf9d6d","bord":"#ffdc7f"}
UA_KM=149597870.7


class ToileCarte(QWidget):
    selection=Signal(object)
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setMinimumSize(500,350)
        self.donnees={};self.couches=dict.fromkeys(COUCHES,True);self.couches["gisements"]=False
        self.azimut=0.;self.elevation=math.pi/2
        self.centre=(0.,0.,0.);self.demi=5.;self.hit=[];self.choisi=None;self.glisser=None
    def base(self):
        a,b=self.azimut,self.elevation
        return (math.cos(a),math.sin(a),0),(-math.sin(a)*math.sin(b),math.cos(a)*math.sin(b),math.cos(b))
    def echelle(self):return min(self.width(),self.height())/(2*max(self.demi,1e-7))
    def proj(self,v):
        x,y=self.base();d=sub(v,self.centre);s=self.echelle()
        return QPointF(self.width()/2+s*dot(d,x),self.height()/2-s*dot(d,y))
    def plan(self,nom):
        self.azimut,self.elevation={"XY":(0,math.pi/2),"XZ":(0,0),"YZ":(math.pi/2,0)}[nom];self.update()
    def cadrer(self,mode):
        d=self.donnees
        if mode=="interieur":self.centre=(0.,0.,0.);self.demi=1.8
        elif mode=="systeme":self.centre=(0.,0.,0.);self.demi=34.
        elif mode=="tout":
            self.centre=(0.,0.,0.);self.demi=max([2]+[norme(point(x))*1.12 for x in d.get("astres",[])])
        elif mode=="route" and d.get("bord"):
            p=point(d["bord"]);q=d["bord"].get("cible",p)
            self.centre=mul(add(p,q),.5);self.demi=max(.0001,norme(sub(p,q))*.65)
        self.update()
    def centrer(self,x):
        self.centre=point(x);self.choisi=x.get("id");self.update()
    def wheelEvent(self,e):
        self.demi=max(1e-7,min(500.,self.demi*math.exp(-e.angleDelta().y()/600)));self.update()
    def mousePressEvent(self,e):
        self.glisser=(e.position(),e.button());self.origine=e.position()
    def mouseMoveEvent(self,e):
        if not self.glisser:return
        ancien,b=self.glisser;d=e.position()-ancien;self.glisser=e.position(),b
        if b==Qt.MouseButton.RightButton:
            self.azimut+=d.x()*.007;self.elevation=max(-math.pi/2,min(math.pi/2,self.elevation+d.y()*.007))
        else:
            x,y=self.base();s=self.echelle();self.centre=add(self.centre,add(mul(x,-d.x()/s),mul(y,d.y()/s)))
        self.update()
    def mouseReleaseEvent(self,e):
        if self.glisser and e.button()==Qt.MouseButton.LeftButton and (e.position()-self.origine).manhattanLength()<5:
            candidats=[(math.hypot(p.x()-e.position().x(),p.y()-e.position().y()),x) for p,x in self.hit]
            if candidats:
                distance,x=min(candidats,key=lambda t:t[0])
                if distance<16:
                    self.choisi=x.get("id");self.selection.emit(x);self.update()
        self.glisser=None
    def _points(self):
        d=self.donnees
        r=[(x,x["genre"]) for x in d.get("astres",[])]
        for k,typ in (("ports","port"),("habitats","habitat"),("navires","navire")):
            if self.couches[k]:r.extend((x,typ) for x in d.get(k,[]))
        if self.couches["navires"]:
            for k,typ in (("tirs","salve émise"),("recus","salve reçue")):
                r.extend(({**x,"nom":f"{typ} {x['id']}"},typ) for x in d.get(k,[]))
        if d.get("bord"):r.append((d["bord"],"bord"))
        return r
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.fillRect(self.rect(),QColor("#0c1421"))
        d=self.donnees;self.hit=[]
        if not d:p.end();return
        astres={x["id"]:x for x in d["astres"]};s=self.echelle()
        if self.couches["orbites"]:
            pen=QPen(QColor("#34495f"),1);p.setPen(pen)
            for x in d["astres"]:
                o=x["orbite"];a=o["a"];ex=o["e"]
                if a*s<3 or a*s>self.width()*20:continue
                parent=point(astres[x["parent"]]) if x["parent"] in astres else (0.,0.,0.)
                incl,noeud,angle=o["i"],o["noeud"],o["angle"]
                courbe=[]
                for j in range(65):
                    E=2*math.pi*j/64
                    u=a*(math.cos(E)-ex);v=a*math.sqrt(max(0,1-ex*ex))*math.sin(E)
                    t=angle-noeud
                    A=u*math.cos(t)-v*math.sin(t);B=(u*math.sin(t)+v*math.cos(t))*math.cos(incl)
                    C=(u*math.sin(t)+v*math.cos(t))*math.sin(incl)
                    courbe.append(self.proj(add(parent,(A*math.cos(noeud)-B*math.sin(noeud),A*math.sin(noeud)+B*math.cos(noeud),C))))
                p.drawPolyline(QPolygonF(courbe))
        if self.couches["trajets"]:
            r=[(x,"#6e899f") for x in d["navires"]] if self.couches["navires"] else []
            if d.get("bord"):r.append((d["bord"],"#e9c66c"))
            for x,col in r:
                trace=x.get("trace",[])
                if len(trace)>1:
                    p.setPen(QPen(QColor(col),1.5 if x.get("id")=="bord" else .8,Qt.PenStyle.DashLine))
                    p.drawPolyline(QPolygonF([self.proj(q) for q in trace]))
        soleil=self.proj((0.,0.,0.));p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#f5b96e"));p.drawEllipse(soleil,6,6)
        occupees=[]
        # Les grands astres et les contacts choisis ont priorité sur les petits objets.
        points=sorted(self._points(),key=lambda x: x[1] in ("port","bord","navire") or x[0].get("id")==self.choisi)
        for x,typ in points:
            q=self.proj(point(x));px,py=q.x(),q.y()
            if not(-25<px<self.width()+25 and -25<py<self.height()+25):continue
            col=QColor(COULEURS.get(typ,"#a4b7c8"))
            rayon=5 if typ in ("port","bord","navire") else 3.5 if typ in ("planète","géante","habitat") else 2
            p.setPen(QPen(col,1));p.setBrush(col)
            if typ=="port":p.setBrush(Qt.BrushStyle.NoBrush);p.drawRect(QRectF(px-5,py-5,10,10))
            elif typ=="bord":p.drawPolygon(QPolygonF([QPointF(px,py-7),QPointF(px+6,py+5),QPointF(px-6,py+5)]))
            else:p.drawEllipse(q,rayon,rayon)
            if self.couches["gisements"] and x.get("gisements"):
                p.setPen(QPen(QColor("#6ed3a0"),1));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(q,8,8)
            choisi=x.get("id")==self.choisi
            if choisi:
                p.setPen(QPen(QColor("#ffffff"),1));p.setBrush(Qt.BrushStyle.NoBrush);p.drawEllipse(q,11,11)
            self.hit.append((q,x))
            if self.couches["noms"] and (choisi or typ in ("planète","géante","bord","port") or s>100):
                lib=x["nom"];rect=QRectF(px+8,py-13,min(185,8*len(lib)),16)
                if choisi or not any(rect.intersects(v) for v in occupees):
                    p.setPen(col);p.drawText(rect,Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,lib);occupees.append(rect)
        p.setPen(QColor("#a1b4c7"))
        p.drawText(12,21,d["date"]+(" · projection indicative" if d["projection"] else " · observations"))
        p.drawText(12,self.height()-16,f"Largeur de référence : {self.width()/s:.4g} UA · glisser : déplacer · bouton droit : orienter · molette : zoom")
        if not d.get("bord"):p.drawText(12,42,"Vol local ancien : position héliocentrique indisponible.")
        p.end()


class FenetreCarte3D(QDialog):
    def __init__(self,partie,parent=None):
        super().__init__(parent);self.partie=partie;self.setWindowTitle("Carte du système · navigation 3D");self.resize(1250,800)
        l=QVBoxLayout(self);bar=QHBoxLayout();l.addLayout(bar)
        self.toile=ToileCarte()
        for k,t in zip(COUCHES,NOMS):
            c=QCheckBox(t);c.setChecked(self.toile.couches[k]);c.toggled.connect(lambda v,k=k:self.couche(k,v));bar.addWidget(c)
        r=QHBoxLayout();l.addLayout(r)
        for mode,nom in (("route","Notre route"),("interieur","Jusqu'à Mars"),("systeme","Tout le système"),("tout","Tous les astres")):
            b=QPushButton(nom);b.clicked.connect(lambda _,k=mode:self.toile.cadrer(k));r.addWidget(b)
        for mode in ("XY","XZ","YZ"):
            b=QPushButton(mode);b.clicked.connect(lambda _,k=mode:self.toile.plan(k));r.addWidget(b)
        r.addWidget(QLabel("Projection (j)"));self.jours=QSpinBox();self.jours.setRange(0,4000);r.addWidget(self.jours)
        b=QPushButton("Appliquer");b.clicked.connect(self.actualiser);r.addWidget(b)
        b=QPushButton("Maintenant");b.clicked.connect(lambda:(self.jours.setValue(0),self.actualiser()));r.addWidget(b)
        split=QSplitter();l.addWidget(split,1);split.addWidget(self.toile)
        w=QWidget();p=QVBoxLayout(w);self.recherche=QLineEdit();self.recherche.setPlaceholderText("Rechercher un contact ou un astre");p.addWidget(self.recherche)
        self.resultats=QListWidget();p.addWidget(self.resultats,1)
        self.fiche=QLabel("Sélectionnez un objet.");self.fiche.setWordWrap(True);p.addWidget(self.fiche)
        split.addWidget(w);split.setSizes([940,300])
        self.toile.selection.connect(self.detail);self.recherche.textChanged.connect(self.remplir)
        self.resultats.itemClicked.connect(self.selectionner)
        self.actualiser();self.toile.cadrer("route" if self.partie.mission else "interieur")
        self._instant=None
        if getattr(partie,"jeu",None) is not None:
            self.horloge=QTimer(self);self.horloge.setInterval(500);self.horloge.timeout.connect(self.suivre);self.horloge.start()
            self.finished.connect(lambda _:self.horloge.stop())
    def suivre(self):
        c=self.partie.c;b=self.partie.combat
        instant=(c.jour,c.vie["quarts"]["minute"],b.t if b else None)
        if instant!=self._instant:
            self._instant=instant;self.actualiser()
    def couche(self,k,v):
        self.toile.couches[k]=v;self.toile.update();self.remplir()
    def actualiser(self):
        self.toile.donnees=carte(self.partie,self.jours.value());self.toile.update();self.remplir()
    def remplir(self,*_):
        self.resultats.clear();s=self.recherche.text().strip().casefold()
        for x,typ in sorted(self.toile._points(),key=lambda t:(t[1],t[0]["nom"])):
            if s and s not in x["nom"].casefold():continue
            it=QListWidgetItem(x["nom"]+" · "+typ);it.setData(Qt.ItemDataRole.UserRole,x);self.resultats.addItem(it)
    def selectionner(self,it):
        x=it.data(Qt.ItemDataRole.UserRole);self.toile.centrer(x);self.detail(x)
    def detail(self,x):
        d=self.toile.donnees;b=d.get("bord")
        lignes=[x["nom"],f"X {x['x']:.5f} · Y {x['y']:.5f} · Z {x['z']:.5f} UA"]
        if b:
            distance=norme(sub(point(x),point(b)))
            lignes.append(f"Distance : {distance*UA_KM:,.0f} km · délai lumière {distance*UA_KM/299792.458/60:.1f} min")
        if x.get("vu"):lignes.append(f"Source : {x['vu']} · fiabilité {x['fiabilite']} %")
        if x.get("gisements"):lignes.append("Gisements connus : "+", ".join(x["gisements"]))
        if x.get("vers"):lignes.append("Route déclarée : "+str(x.get("de"))+" → "+x["vers"])
        if x.get("douteux"):lignes.append("Divergence constatée par nos capteurs.")
        self.fiche.setText("\n".join(lignes))
