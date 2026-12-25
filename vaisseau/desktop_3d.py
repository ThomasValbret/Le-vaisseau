"""Atelier natif de conception et d'essai spatial 3D ; aucun WebEngine.

Projection orthographique de volumes réels, par QPainter. Le banc d'essai est
une copie indépendante de la partie de carrière : il ne modifie pas sa sauvegarde.
"""
import json
import math
from copy import deepcopy
from pathlib import Path
from itertools import product

from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QPolygonF
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,
    QPushButton,QLabel,QComboBox,QSpinBox,QDoubleSpinBox,QCheckBox,QSplitter,
    QScrollArea,QFileDialog,QMessageBox,QInputDialog,QGroupBox,QFormLayout)

from chantier import contenu as CT, machines
from chantier.spatial3d import (G,C,PAS,ZERO,AXES,NOMS_AXES,VARIANTES,PROTECTIONS,
    Plan3D,Vol3D,Propulseur,Tambour,ChampCentral,Objet,Cellule,Surface,add,sub,mul,dot,cross,unit,norme,pesanteur)

FOND="#0c121c"
COULEURS={"pont":"#526477","porte":"#d1a26d","sas":"#ad8154",
          "coque":"#8493a3","cloison":"#8190a0","chassis":"#5f636e","exterieur":"#bd783f"}


def texte_vec(v,dec=2):
    return " / ".join(f"{x:.{dec}f}" for x in v)


def masse_inertie(plan,masse):
    dimensions=[max(2.,(b-a+1)*PAS) for a,b in plan.bornes()]
    x,y,z=dimensions
    return (masse*(y*y+z*z)/12,masse*(x*x+z*z)/12,masse*(x*x+y*y)/12)


def importer_partie(jeu,e):
    c=jeu.c
    plan=Plan3D.historique(e["plan"],e.get("gens",[]),float(e.get("credits",0)))
    bilan=c.vaisseau.bilan(c.charge(),c.personnes())
    carburants={k:max(0.,v*1000) for k,v in bilan["carburants"].items()}
    masse=max(1.,bilan["masse"]*1000)
    vol=Vol3D(max(1.,masse-sum(carburants.values())),carburants,masse_inertie(plan,masse))
    poids=[]
    for t in e["plan"]["tuiles"]:
        f=CT.TUILES[t["type"]]
        m=(f["volume"]*CT.MATERIAUX[t["materiau"]]["densite"]+f.get("composants",0)*.5)*1000
        poids.append((m,plan.position((t["x"],t["y"],0))))
    total=sum(m for m,p in poids)
    if total: vol.centre_masse=tuple(sum(m*p[i] for m,p in poids)/total for i in range(3))
    for t in e["plan"]["tuiles"]:
        if t["couche"]!="equipement" or t["etat"]<300: continue
        f=CT.TUILES[t["type"]]
        if not f.get("poussee") and not f.get("lateral"): continue
        if not f.get("ejection") or not f.get("carburant"):
            # Les jets de translation historiques n'ont pas tous un débit documenté.
            # Ils sont ajoutables dans l'atelier avec une fiche d'essai explicite.
            continue
        pos=machines.position(c.vaisseau,(t["x"],t["y"]))
        axe=(1,0,0) if pos=="proue" else (-1,0,0)
        nom=f"{t['nom']} ({t['x']},{t['y']},0)"
        vol.propulseurs.append(Propulseur(nom,plan.position((t["x"],t["y"],0)),axe,
            f["poussee"]*c.vaisseau.facteur(t["type"],"poussee")*1000,
            f["ejection"]*c.vaisseau.facteur(t["type"],"ejection")*1000,
            f["carburant"],min(90,machines.lire(c.vaisseau,t["type"],"angle"))))
    return plan,vol


class Toile3D(QWidget):
    change=Signal()
    selection=Signal(object)
    def __init__(self,plan,vol,parent=None):
        super().__init__(parent)
        self.plan,self.vol=plan,vol
        self.mode="orbite"
        self.azimut=-.82
        self.elevation=.66
        self.angle=4  # +Z
        self.niveau=0
        self.zoom=1.
        self.coque=False
        self.selectionnee=None
        self._drag=None
        self._hit=[]
        self.setMinimumSize(420,360)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)

    @property
    def normale(self): return AXES[self.angle]
    @property
    def axe(self): return next(i for i,v in enumerate(self.normale) if v)
    @property
    def sens(self): return self.normale[self.axe]

    def limites(self): return self.plan.bornes()[self.axe]

    def changer_angle(self,n):
        self.angle=n%len(AXES)
        a,b=self.limites()
        self.niveau=max(a,min(b,self.niveau))
        self.selectionnee=None
        self.mode="coupe"; self.change.emit(); self.update()

    def etage(self,d):
        a,b=self.limites()
        self.niveau=max(a,min(b,self.niveau+d*self.sens))
        self.mode="coupe"; self.selectionnee=None
        self.change.emit(); self.update()

    def basculer(self,mode):
        self.mode=mode; self.zoom=1.
        self.change.emit(); self.update(); self.setFocus()

    def keyPressEvent(self,e):
        k=e.key()
        if k==Qt.Key.Key_Left: self.changer_angle(self.angle-1)
        elif k==Qt.Key.Key_Right: self.changer_angle(self.angle+1)
        elif k==Qt.Key.Key_Up: self.etage(1)
        elif k==Qt.Key.Key_Down: self.etage(-1)
        else: return super().keyPressEvent(e)

    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.RightButton:
            self._drag=e.position(); self.setFocus(); e.accept()
        elif e.button()==Qt.MouseButton.LeftButton:
            self.setFocus()
            for poly,c in reversed(self._hit):
                if poly.containsPoint(e.position(),Qt.FillRule.OddEvenFill):
                    self.selectionnee=c; self.selection.emit(c); self.update(); break
            e.accept()
        else: super().mousePressEvent(e)

    def mouseMoveEvent(self,e):
        if self._drag is not None:
            d=e.position()-self._drag; self._drag=e.position()
            self.mode="orbite"; self.azimut+=d.x()*.008
            self.elevation=max(-1.54,min(1.54,self.elevation+d.y()*.008))
            self.change.emit(); self.update(); e.accept()
        else: super().mouseMoveEvent(e)

    def mouseReleaseEvent(self,e):
        if e.button()==Qt.MouseButton.RightButton: self._drag=None; e.accept()
        else: super().mouseReleaseEvent(e)

    def wheelEvent(self,e):
        self.zoom=max(.25,min(8.,self.zoom*1.15**(e.angleDelta().y()/120)))
        self.update(); e.accept()

    def base(self):
        if self.mode=="orbite":
            a,h=self.azimut,self.elevation
            n=(math.cos(h)*math.cos(a),math.cos(h)*math.sin(a),math.sin(h))
            droite=(-math.sin(a),math.cos(a),0)
        else:
            n=self.normale
            droite=(0,1,0) if self.axe==0 else (1,0,0)
            if self.sens<0: droite=mul(droite,-1)
        haut=unit(cross(n,droite))
        return n,droite,haut

    def _visible(self):
        if self.mode=="orbite": return list(self.plan.cases)
        return [c for c in self.plan.cases if c[self.axe]==self.niveau]

    def paintEvent(self,e):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor(FOND))
        n,d,h=self.base(); visibles=self._visible(); self._hit=[]
        if not visibles:
            p.setPen(QColor("#c8d3df")); p.drawText(20,30,"Tranche vide"); p.end(); return
        coords=[(dot(c,d),dot(c,h)) for c in visibles]
        xs,ys=zip(*coords); mx=(min(xs)+max(xs))/2; my=(min(ys)+max(ys))/2
        scale=min((self.width()-70)/max(2,max(xs)-min(xs)+2),
                  (self.height()-100)/max(2,max(ys)-min(ys)+2))*self.zoom
        cx,cy=self.width()/2,self.height()/2+12
        def proj(v): return QPointF(cx+(dot(v,d)-mx)*scale,cy-(dot(v,h)-my)*scale)
        def poly(vertices): return QPolygonF([proj(v) for v in vertices])
        def face(c,normal,offset=.49,half=.49):
            a=next(i for i,x in enumerate(normal) if x); j,k=[i for i in range(3) if i!=a]
            centre=add(c,mul(normal,offset))
            r=[]
            for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):
                q=list(centre);q[j]+=u*half;q[k]+=v*half;r.append(tuple(q))
            return r
        primitives=[]
        def ajouter(vertices,c,couleur,trait="#172330",priorite=0):
            z=sum(dot(v,n) for v in vertices)/len(vertices)+priorite
            primitives.append((z,poly(vertices),c,couleur,trait))
        for c in visibles:
            cell=self.plan.cases[c]
            couleur=COULEURS.get(cell.type,"#536677")
            if cell.etat<300: couleur="#844849"
            if self.mode=="coupe":
                ajouter(face(c,n,0),c,couleur,"#28394a")
                # Les six faces sont inspectables ; celles vues de côté ont un bord.
                for s in cell.surfaces:
                    if s.ouverture: continue
                    if dot(s.normale,n)==0:
                        # Bande le long de la vraie arête visible : les quatre
                        # parois latérales doivent rester lisibles dans chaque coupe.
                        tangente=unit(cross(n,s.normale))
                        milieu=add(c,mul(s.normale,-.46))
                        debut=add(milieu,mul(tangente,-.44))
                        fin=add(milieu,mul(tangente,.44))
                        dedans=mul(s.normale,.08)
                        ajouter([debut,fin,add(fin,dedans),add(debut,dedans)],c,
                                "#7dacc5" if s.magnetique else "#b1a68b",priorite=.01)
                    elif dot(s.normale,n)>0:
                        ajouter(face(c,n,.03,.43),c,"#405e73" if s.magnetique else "#655f54",priorite=.01)
            elif cell.accessible:
                # Coque masquée par défaut : plaques et cloisons internes restent lisibles.
                for s in cell.surfaces:
                    if s.ouverture: continue
                    ajouter(face(c,s.normale,-.47,.46),c,
                            "#536f82" if s.magnetique else "#776d59","#34485a")
                if not cell.surfaces: ajouter(face(c,(0,0,1),-.45),c,couleur)
            elif self.coque or cell.type not in ("coque","cloison"):
                for normal in AXES:
                    if dot(normal,n)>0: ajouter(face(c,normal),c,couleur)
            elif cell.type=="cloison":
                ajouter(face(c,(0,0,1),-.43),c,"#758493")
            if self.mode=="orbite" and cell.type=="coque" and not self.coque:
                ajouter(face(c,(0,0,1),-.45),c,"#334858")
            for o in cell.objets:
                # Position du meuble dans le volume, sur sa vraie face de montage.
                centre=add(c,mul(o.face,-.27))
                col="#e1ae6b" if o.type in PROTECTIONS else "#89c5b7" if o.variante!="pont" else "#8bb0d0"
                if self.mode=="coupe":
                    ajouter(face(centre,n,.07,.22),c,col,"#1b2c37",.1)
                else:
                    for normal in AXES:
                        if dot(normal,n)>0: ajouter(face(centre,normal,.22,.22),c,col,"#28414a",.03)
        for _,q,c,col,trait in sorted(primitives,key=lambda x:x[0]):
            p.setBrush(QColor(col)); p.setPen(QPen(QColor(trait),1))
            p.drawPolygon(q); self._hit.append((q,c))
        if self.selectionnee in visibles:
            c=self.selectionnee
            q=poly(face(c,n if self.mode=="coupe" else (0,0,1),.01,.5))
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor("#f7cd75"),2))
            p.drawPolygon(q)
        # Les meubles sur les faces sont repérables en coupe par leur sigle,
        # et leur nom intégral reste disponible dans la fiche de la case.
        if self.mode=="coupe" and scale>29:
            p.setPen(QColor("#0b2130"))
            for c in visibles:
                for o in self.plan.cases[c].objets:
                    q=proj(add(c,mul(o.face,-.27)))
                    signe=CT.TUILES.get(o.type,{}).get("symbole",o.nom[:2].upper())
                    p.drawText(QRectF(q.x()-8,q.y()-8,16,16),Qt.AlignmentFlag.AlignCenter,signe)
        for g in self.plan.gens.values():
            if g.case not in visibles: continue
            q=proj(add(g.case,mul(g.face,-.08)))
            p.setPen(QPen(QColor("#101820"),1))
            p.setBrush(QColor("#f5d276" if g.protection else "#d7e8f4"))
            p.drawEllipse(q,4.5,4.5)
            if scale>22:
                p.setPen(QColor("#eaf1f8")); p.drawText(q+QPointF(6,-3),g.nom)
        # Propulseurs et axes de force en 3D.
        for moteur in self.vol.propulseurs:
            pos=mul(add(moteur.position,self.plan.origine),1/PAS)
            if self.mode=="coupe" and abs(pos[self.axe]-self.niveau)>.51: continue
            q=proj(pos); fin=proj(add(pos,mul(moteur.direction,.9)))
            couleur="#ff9d67" if moteur.gaz else "#7491aa"
            p.setPen(QPen(QColor(couleur),2)); p.drawLine(q,fin)
            p.setBrush(QColor(couleur));p.drawEllipse(q,3,3)
        # Champ local dessiné comme un vecteur projeté, pas comme un faux sol.
        c=self.selectionnee if self.selectionnee in self.plan.cases else visibles[len(visibles)//2]
        grav=pesanteur(getattr(self,"prevu",self.vol),self.plan.position(c),self.plan.tambour)
        q=proj(c)
        if norme(grav)>.001:
            tip=proj(add(c,mul(unit(grav),1.25)))
            p.setPen(QPen(QColor("#f7cd75"),3)); p.drawLine(q,tip)
            p.setBrush(QColor("#f7cd75")); p.drawEllipse(tip,3,3)
        p.setPen(QColor("#dce8f4"))
        titre="Perspective orthographique · bouton droit : rotation" if self.mode=="orbite" else f"Coupe {NOMS_AXES[self.angle]} · niveau {self.niveau}"
        p.drawText(14,24,titre)
        p.setPen(QColor("#9db2c5")); p.drawText(14,self.height()-36,f"Case 2 m · zoom {self.zoom:.2f}× · {len(visibles)} volumes visibles")
        p.drawText(14,self.height()-15,f"Pesanteur locale prévue : {norme(grav)/G:.3f} g · vecteur {texte_vec(mul(grav,1/G),3)} g")
        # Trièdre du repère de coque dans la vue.
        origine=QPointF(self.width()-61,self.height()-66)
        for v,col,nom in (((1,0,0),"#ee8b81","X"),((0,1,0),"#89d4a0","Y"),((0,0,1),"#85b9fa","Z")):
            fin=origine+QPointF(dot(v,d)*25,-dot(v,h)*25)
            p.setPen(QPen(QColor(col),2)); p.drawLine(origine,fin); p.drawText(fin+QPointF(3,-2),nom)
        p.end()


class Atelier3D(QDialog):
    def __init__(self,plan,vol,parent=None):
        super().__init__(parent)
        self.plan,self.vol=plan,vol
        self.setWindowTitle("Le Vaisseau · atelier et banc de vol 3D expérimental")
        self.resize(1380,870)
        self.setStyleSheet("QWidget{background:#121c29;color:#e3eaf3} QGroupBox{border:1px solid #35495e;margin-top:12px;padding-top:8px} QGroupBox::title{subcontrol-origin:margin;left:8px} QPushButton,QComboBox,QSpinBox,QDoubleSpinBox{background:#223449;border:1px solid #435b72;padding:5px} QPushButton:hover{background:#36536c}")
        l=QVBoxLayout(self)
        avis=QLabel("Banc d'essai indépendant : modifications, crédits, équipage et vol ne sont pas appliqués à la carrière.")
        avis.setWordWrap(True); l.addWidget(avis)
        bar=QHBoxLayout();l.addLayout(bar)
        self.bouton(bar,"Vue 3D",lambda:self.toile.basculer("orbite"))
        self.bouton(bar,"Vue par étage",lambda:self.toile.basculer("coupe"))
        self.bouton(bar,"← Angle",lambda:self.toile.changer_angle(self.toile.angle-1))
        self.bouton(bar,"Angle →",lambda:self.toile.changer_angle(self.toile.angle+1))
        self.bouton(bar,"↑ Étage",lambda:self.toile.etage(1))
        self.bouton(bar,"↓ Étage",lambda:self.toile.etage(-1))
        self.coque=QCheckBox("Coque opaque");bar.addWidget(self.coque)
        self.coque.toggled.connect(self._coque)
        self.bouton(bar,"Sauver le projet",self.sauver)
        self.bouton(bar,"Ouvrir un projet",self.ouvrir)
        self.bouton(bar,"Retour au jeu",self.accept)
        split=QSplitter();l.addWidget(split,1)
        self.toile=Toile3D(plan,vol);split.addWidget(self.toile)
        self.toile.change.connect(self.actualiser)
        self.toile.selection.connect(lambda c:self.actualiser())
        scroll=QScrollArea();scroll.setWidgetResizable(True)
        panneau=QWidget();self.pan=QVBoxLayout(panneau);scroll.setWidget(panneau);split.addWidget(scroll)
        split.setSizes([850,490])
        self.info=QLabel();self.info.setWordWrap(True);self.pan.addWidget(self.info)
        self.construction()
        self.equipage()
        self.propulsion()
        self.gravite()
        self.orbites()
        self.pan.addStretch()
        self.message=QLabel();self.message.setWordWrap(True);l.addWidget(self.message)
        self.actualiser()
        self.toile.setFocus()

    def bouton(self,l,t,f):
        b=QPushButton(t);b.clicked.connect(lambda _:self.executer(f));l.addWidget(b);return b
    def executer(self,f):
        try:
            self.message.setText("")
            f();self.actualiser();self.toile.update()
        except (ValueError,KeyError,OSError,TypeError) as e:
            self.message.setText(str(e))
    def groupe(self,t):
        b=QGroupBox(t);l=QVBoxLayout(b);self.pan.addWidget(b);return l
    def liste(self,l,items):
        w=QComboBox()
        for texte,val in items:w.addItem(texte,val)
        l.addWidget(w);return w
    def nombre(self,l,t,v,lo,hi,dec=2):
        r=QHBoxLayout();r.addWidget(QLabel(t));w=QDoubleSpinBox();w.setDecimals(dec);w.setRange(lo,hi);w.setValue(v);r.addWidget(w);l.addLayout(r);return w
    def axe(self,l,t):
        l.addWidget(QLabel(t));return self.liste(l,list(zip(NOMS_AXES,AXES)))
    def face(self,w): return tuple(w.currentData())
    def case(self):
        c=self.toile.selectionnee
        if c not in self.plan.cases: raise ValueError("Sélectionnez un volume dans le dessin.")
        return c
    def _coque(self,v):
        self.toile.coque=v;self.toile.update()

    def construction(self):
        l=self.groupe("Construction · étages et faces")
        self.bouton(l,"Ajouter un étage dans le sens de la vue",self.ajouter_etage)
        self.bouton(l,"Ajouter un volume adjacent",self.ajouter_volume)
        self.face_montage=self.axe(l,"Normale intérieure de la surface")
        self.materiau=self.liste(l,[(v["nom"],k) for k,v in CT.MATERIAUX.items()])
        self.bouton(l,"Créer / modifier la paroi sur cette face",lambda:self.plan.ajouter_surface(self.case(),self.face(self.face_montage),self.materiau.currentData()))
        self.bouton(l,"Ouvrir un passage sur cette face",lambda:self.plan.ajouter_surface(self.case(),self.face(self.face_montage),self.materiau.currentData(),True))
        self.objet=self.liste(l,[("Fauteuil à accélération","fauteuil"),("Caisson de protection","caisson")]+
            [(f["nom"],k) for k,f in CT.TUILES.items() if f["couche"]=="equipement" and f["lieu"]=="interieur"])
        self.variante=self.liste(l,[(v["nom"]+f" · ×{v['prix']:.2f}",k) for k,v in VARIANTES.items()])
        self.prix=QLabel();l.addWidget(self.prix)
        for w in (self.objet,self.variante,self.materiau):
            w.currentIndexChanged.connect(lambda _:self.afficher_prix())
        self.bouton(l,"Monter l'objet sur la face choisie",self.poser)
        self.bouton(l,"Retirer l'objet de la face choisie",self.retirer)

    def fiche_objet(self):
        k=self.objet.currentData(); materiau=self.materiau.currentData()
        if k in PROTECTIONS:
            prix=PROTECTIONS[k][0]; masse=120 if k=="fauteuil" else 450
            nom="Fauteuil à accélération" if k=="fauteuil" else "Caisson de protection"
        else:
            f=CT.TUILES[k]
            if materiau not in f["materiaux"]: raise ValueError("Matériau non prévu pour cet objet")
            m=CT.MATERIAUX[materiau]
            masse=(f["volume"]*m["densite"]+f.get("composants",0)*.5)*1000
            prix=f["volume"]*m["densite"]*m["prix"]+f.get("composants",0)*CT.PRIX_COMPOSANT
            nom=f["nom"]
        variante=self.variante.currentData()
        masse*= {"pont":1.,"arrime":1.15,"renforce":1.35,"haute_g":1.7}[variante]
        return Objet(nom,self.face(self.face_montage),prix,variante,k,masse)

    def afficher_prix(self):
        try:
            o=self.fiche_objet();self.prix.setText(f"Devis : {o.prix:,.1f} crédits · {o.masse:,.0f} kg".replace(","," "))
        except ValueError as e:self.prix.setText(str(e))

    def masse_change(self,avant,position=None):
        delta=self.plan.masse_ajoutee-avant
        # Centre de masse estimé à partir de la zone ajoutée ou modifiée.
        ancien=self.vol.masse
        c=self.toile.selectionnee
        pos=position if position is not None else self.plan.position(c) if c in self.plan.cases else self.vol.centre_masse
        self.vol.masse_seche=max(1.,self.vol.masse_seche+delta)
        self.vol.centre_masse=mul(add(mul(self.vol.centre_masse,ancien),mul(pos,self.vol.masse-ancien)),1/self.vol.masse)
        self.vol.inertie=masse_inertie(self.plan,self.vol.masse)

    def ajouter_etage(self):
        t=self.toile;a=self.plan.masse_ajoutee
        t.niveau=self.plan.ajouter_niveau(t.axe,t.niveau,t.sens)
        lot=[(self.plan.position(c),300 if cell.type=="pont" else 1000) for c,cell in self.plan.cases.items() if c[t.axe]==t.niveau]
        total=sum(m for _,m in lot)
        pos=tuple(sum(p[i]*m for p,m in lot)/total for i in range(3))
        t.selectionnee=None;t.mode="coupe";self.masse_change(a,pos)

    def ajouter_volume(self):
        c=self.case();d=self.face(self.face_montage);q=add(c,d)
        if q in self.plan.cases: raise ValueError("Ce volume est déjà occupé")
        mat=self.materiau.currentData()
        a=self.plan.masse_ajoutee
        self.plan.cases[q]=Cellule(materiau=mat,surfaces=[Surface(mul(d,-1),mat)])
        self.plan.masse_ajoutee+=300.;self.masse_change(a,self.plan.position(q))
        self.toile.selectionnee=q;self.toile.niveau=q[self.toile.axe]

    def poser(self):
        a=self.plan.masse_ajoutee
        self.plan.poser(self.case(),self.fiche_objet());self.masse_change(a)

    def retirer(self):
        c=self.case();cell=self.plan.cases[c];n=self.face(self.face_montage)
        o=next((x for x in cell.objets if x.face==n),None)
        if not o:raise ValueError("Pas d'objet sur cette face")
        if any(g.case==c and g.protection==o.type for g in self.plan.gens.values()):
            raise ValueError("Protection occupée")
        a=self.plan.masse_ajoutee
        cell.objets.remove(o); self.plan.budget+=o.prix; self.plan.masse_ajoutee-=o.masse
        self.masse_change(a)

    def equipage(self):
        l=self.groupe("Équipage · déplacements et appuis")
        self.personne=self.liste(l,[(n,n) for n in self.plan.gens])
        self.bouton(l,"Déplacer vers le volume sélectionné",lambda:self.plan.déplacer(self.personne.currentData(),self.case(),self.vol))
        self.bouton(l,"Orienter les pieds sur la face choisie",lambda:self.plan.orienter(self.personne.currentData(),self.face(self.face_montage),self.prevision()))
        self.bouton(l,"Activer / retirer les bottes",self.bottes)
        r=QHBoxLayout();l.addLayout(r)
        self.bouton(r,"Fauteuil",lambda:self.plan.attacher(self.personne.currentData(),"fauteuil"))
        self.bouton(r,"Caisson",lambda:self.plan.attacher(self.personne.currentData(),"caisson"))
        self.bouton(r,"Détacher",lambda:self.plan.attacher(self.personne.currentData(),""))
        self.info_personne=QLabel();self.info_personne.setWordWrap(True);l.addWidget(self.info_personne)
        self.personne.currentIndexChanged.connect(lambda _:self.actualiser())

    def bottes(self):
        g=self.plan.gens[self.personne.currentData()];g.bottes=not g.bottes

    def propulsion(self):
        l=self.groupe("Vol · poussée, tuyères et rétrofusées")
        self.moteur=self.liste(l,[])
        self.moteur.currentIndexChanged.connect(lambda _:self.lire_moteur())
        self.gaz=self.nombre(l,"Gaz (%)",0,0,100,1)
        self.limite=QLabel();self.limite.setWordWrap(True);l.addWidget(self.limite)
        # Directions demandées en degrés autour de l'axe propre du propulseur.
        self.deviation=self.nombre(l,"Déviation (°)",0,0,90,1)
        self.azimut=self.nombre(l,"Azimut du débattement (°)",0,-180,180,1)
        self.bouton(l,"Appliquer la consigne à cette tuyère",self.regler_moteur)
        r=QHBoxLayout();l.addLayout(r)
        self.bouton(r,"Viser 1 g axial",self.un_g)
        self.bouton(r,"Couper les moteurs",self.couper)
        self.force_axe=self.axe(l,"Direction de force de la nouvelle tuyère")
        self.force=self.nombre(l,"Poussée (kN)",20,.001,100000,3)
        self.angle_max=self.nombre(l,"Débattement maximal (°)",0,0,90,1)
        self.ejection=self.nombre(l,"Éjection (km/s)",3,.001,100000,3)
        self.carburant=self.liste(l,[(k,k) for k in sorted(self.vol.ergols)]+[("Gaz d'essai","essai")])
        self.bouton(l,"Monter un propulseur / une rétrofusée (essai)",self.ajouter_moteur)
        self.bouton(l,"Ajouter des ergols au banc (essai)",self.ajouter_ergols)
        self.pas=self.nombre(l,"Avancer (s propres)",10,.01,3600,2)
        self.bouton(l,"Vérifier puis exécuter le pas",self.avancer)
        self.info_vol=QLabel();self.info_vol.setWordWrap(True);l.addWidget(self.info_vol)
        self.liste_moteurs()

    def liste_moteurs(self):
        ancien=self.moteur.currentIndex();self.moteur.blockSignals(True);self.moteur.clear()
        for i,p in enumerate(self.vol.propulseurs):self.moteur.addItem(p.nom,i)
        self.moteur.setCurrentIndex(max(0,min(ancien,self.moteur.count()-1)))
        self.moteur.blockSignals(False);self.lire_moteur()

    def lire_moteur(self):
        i=self.moteur.currentData()
        if i is None or not hasattr(self,"gaz"):return
        p=self.vol.propulseurs[i];self.gaz.setValue(p.gaz*100)
        dev=math.degrees(math.acos(max(-1,min(1,dot(p.axe,p.direction)))))
        self.deviation.setValue(dev)
        a,b=self.base_tuyere(p.axe)
        self.azimut.setValue(math.degrees(math.atan2(dot(p.direction,b),dot(p.direction,a))) if dev>1e-6 else 0)
        self.limite.setText(f"{p.poussee/1000:g} kN · débattement {p.angle:g}° · ergol {p.carburant}")

    @staticmethod
    def base_tuyere(axe):
        ref=(0,0,1) if abs(axe[2])<.9 else (0,1,0)
        a=unit(cross(axe,ref));return a,cross(axe,a)

    def regler_moteur(self):
        i=self.moteur.currentData()
        if i is None:raise ValueError("Aucun propulseur")
        p=self.vol.propulseurs[i];a,b=self.base_tuyere(p.axe)
        d=math.radians(self.deviation.value());z=math.radians(self.azimut.value())
        direction=add(mul(p.axe,math.cos(d)),mul(add(mul(a,math.cos(z)),mul(b,math.sin(z))),math.sin(d)))
        if self.gaz.value() and not self.plan.jet_libre(p.position,direction):
            raise ValueError("Jet obstrué par la structure : orientation impossible")
        p.regler(self.gaz.value()/100,direction);self.lire_moteur()

    def couper(self):
        for p in self.vol.propulseurs:p.regler(0,p.direction)
        self.lire_moteur()

    def un_g(self):
        self.couper()
        ps=[p for p in self.vol.propulseurs if p.axe==(-1.,0.,0.) and self.vol.ergols.get(p.carburant,0)>0 and self.plan.jet_libre(p.position,p.axe)]
        f=sum(p.poussee for p in ps)
        if not f:raise ValueError("Aucun moteur axial alimenté")
        taux=min(1.,self.vol.masse*G/f)
        for p in ps:p.regler(taux,p.axe)
        self.lire_moteur()
        if taux==1 and f<self.vol.masse*G:
            self.message.setText(f"Puissance insuffisante pour 1 g : maximum axial {f/self.vol.masse/G:.3f} g.")

    def ajouter_moteur(self):
        c=self.case(); k=self.carburant.currentData()
        p=Propulseur(f"Tuyère d'essai {len(self.vol.propulseurs)+1} {c}",self.plan.position(c),
            self.face(self.force_axe),self.force.value()*1000,self.ejection.value()*1000,k,self.angle_max.value())
        if not self.plan.jet_libre(p.position,p.axe): raise ValueError("Le jet de la tuyère traverse la coque")
        # Prix et masse de prototype, affichés avant validation ; pas de cadeau caché.
        cout=100+5*self.force.value()+2*self.angle_max.value()
        masse=50+2*self.force.value()
        if cout>self.plan.budget:raise ValueError(f"Devis insuffisant : {cout:.1f} crédits")
        if QMessageBox.question(self,"Tuyère expérimentale",f"Coût {cout:.1f} crédits ; masse {masse:.0f} kg. Confirmer ?")!=QMessageBox.StandardButton.Yes:return
        a=self.plan.masse_ajoutee
        self.plan.budget-=cout;self.plan.masse_ajoutee+=masse
        self.vol.propulseurs.append(p);self.masse_change(a)
        self.liste_moteurs();self.moteur.setCurrentIndex(len(self.vol.propulseurs)-1)

    def ajouter_ergols(self):
        k=self.carburant.currentData()
        n,ok=QInputDialog.getDouble(self,"Ergols du banc d'essai","Masse ajoutée (kg), non prélevée sur la carrière",1000,0,1e9,1)
        if ok:self.vol.ergols[k]=self.vol.ergols.get(k,0)+n;self.vol.inertie=masse_inertie(self.plan,self.vol.masse)

    def prevision(self):
        v=deepcopy(self.vol);f,m=v.resultante()
        v.acceleration=mul(f,1/v.masse)
        iw=tuple(i*w for i,w in zip(v.inertie,v.omega))
        v.alpha=tuple(x/i for x,i in zip(sub(m,cross(v.omega,iw)),v.inertie))
        return v

    def avancer(self):
        for p in self.vol.propulseurs:
            if p.gaz and not self.plan.jet_libre(p.position,p.direction): raise ValueError("Jet obstrué : "+p.nom)
        v=self.prevision()
        r=self.plan.risques(v)
        if r:raise ValueError("Mise en sécurité nécessaire avant accélération : "+" ; ".join(r[:8]))
        # Évite un pas qui deviendrait dangereux après consommation ou rotation.
        essai=deepcopy(self.vol);reste=self.pas.value()
        while reste>1e-9:
            dt=min(2.,reste);essai.avancer(dt);reste-=dt
            r=self.plan.risques(essai)
            if r:raise ValueError("Pas refusé : "+" ; ".join(r[:8]))
        self.vol=essai;self.toile.vol=essai

    def gravite(self):
        l=self.groupe("Pesanteur · tambour local")
        self.tambour_axe=self.axe(l,"Axe de rotation")
        self.rpm=self.nombre(l,"Rotation (tr/min)",2,0,30,3)
        self.rayon=self.nombre(l,"Rayon extérieur (m)",8,.1,1000,2)
        self.rayon_min=self.nombre(l,"Rayon intérieur (m)",0,0,999,2)
        self.longueur=self.nombre(l,"Demi-longueur axiale (m)",6,.1,1000,2)
        self.bouton(l,"Centrer et activer le tambour sur la case",self.activer_tambour)
        self.bouton(l,"Désactiver le tambour",lambda:setattr(self.plan,"tambour",None))

    def activer_tambour(self):
        c=self.case()
        self.plan.tambour=Tambour(self.face(self.tambour_axe),self.plan.position(c),self.rpm.value(),
            self.rayon_min.value(),self.rayon.value(),self.longueur.value())

    def orbites(self):
        l=self.groupe("Gravitation extérieure · orbite d'essai")
        self.corps=self.liste(l,[("Terre",(3.986004418e14,6371000.)),("Lune",(4.9048695e12,1737400.)),("Mars",(4.282837e13,3389500.)),("Soleil",(1.3271244e20,695700000.))])
        self.altitude=self.nombre(l,"Altitude (km)",400,.1,1e9,1)
        self.normal_orbite=self.axe(l,"Normale du plan orbital")
        self.normal_orbite.setCurrentIndex(4)
        self.bouton(l,"Initialiser une orbite circulaire",self.orbite_circulaire)
        self.bouton(l,"Retirer le champ extérieur",lambda:setattr(self.vol,"champ",None))
        self.info_orbite=QLabel();self.info_orbite.setWordWrap(True);l.addWidget(self.info_orbite)

    def orbite_circulaire(self):
        mu,r=self.corps.currentData()
        self.couper()
        self.vol.orbite_circulaire(ChampCentral(mu,r),r+self.altitude.value()*1000,self.face(self.normal_orbite))

    def actualiser(self):
        if not hasattr(self,"info_vol"):return
        t=self.toile; c=t.selectionnee
        a,b=t.limites()
        self.info.setText(f"{len(self.plan.cases)} volumes · {len(self.plan.gens)} personnes · devis {self.plan.budget:,.1f} crédits\n"
            f"{NOMS_AXES[t.angle]} : niveaux {a} à {b} · sélection {c if c is not None else 'aucune'}")
        v=self.prevision()
        self.toile.prevu=v
        if c in self.plan.cases:
            cell=self.plan.cases[c];g=pesanteur(v,self.plan.position(c),self.plan.tambour)
            surfaces=", ".join(f"{s.normale} {s.materiau}{' ouvert' if s.ouverture else ''}" for s in cell.surfaces)
            obj=", ".join(f"{o.nom} {o.face} [{o.variante}]" for o in cell.objets)
            self.info.setText(self.info.text()+f"\n{cell.nom} · {cell.compartiment}\nFaces : {surfaces or 'aucune'}\nObjets : {obj or 'aucun'}\nPesanteur prévue : {texte_vec(mul(g,1/G),3)} g")
        f,m=self.vol.resultante();r=self.plan.risques(v);o=self.plan.objets_incompatibles(v)
        self.info_vol.setText(f"Masse : {self.vol.masse/1000:,.2f} t · poussée {norme(f)/1000:,.2f} kN\n"
            f"Accélération prévue : {texte_vec(mul(v.acceleration,1/G),4)} g · norme {norme(v.acceleration)/G:.4f} g\n"
            f"Couple : {texte_vec(m,0)} N·m · ω {texte_vec(self.vol.omega,4)} rad/s\n"
            f"Vitesse : {norme(self.vol.vitesse)/1000:,.3f} km/s · {norme(self.vol.vitesse)/C:.8f} c\n"
            f"γ {self.vol.gamma:.9f} · temps propre {self.vol.propre:.2f} s / inertiel {self.vol.temps:.2f} s\n"
            f"Ergols : {', '.join(k+' '+format(x,'.1f')+' kg' for k,x in self.vol.ergols.items()) or 'aucun'}\n"
            f"Objets incompatibles avec le champ prévu : {len(o)}\n"
            +(f"ALERTE : {' ; '.join(r[:5])}" if r else "Protection et appuis des personnes : pas d'alerte au seuil de jeu."))
        g=self.plan.gens.get(self.personne.currentData())
        self.info_personne.setText(f"{g.nom} · case {g.case} · pieds {g.face} · bottes {'oui' if g.bottes else 'non'} · {self.plan.appui(g,self.vol)}" if g else "Aucun équipier dans la copie.")
        if hasattr(self,"info_orbite"):
            ch=self.vol.champ
            self.info_orbite.setText(f"Altitude : {(norme(sub(self.vol.position,ch.centre))-ch.rayon)/1000:,.2f} km · champ faible newtonien" if ch else "Vol en espace plat (pas de corps central).")
        self.afficher_prix()

    def sauver(self):
        f,_=QFileDialog.getSaveFileName(self,"Sauvegarder le projet 3D","vaisseau-3d.json","Projet 3D (*.json)")
        if f:Path(f).write_text(json.dumps({"format":"vaisseau-3d","plan":self.plan.exporter(),"vol":self.vol.exporter()},ensure_ascii=False,indent=2),encoding="utf-8")
    def ouvrir(self):
        f,_=QFileDialog.getOpenFileName(self,"Ouvrir un projet 3D","","Projet 3D (*.json)")
        if not f:return
        d=json.loads(Path(f).read_text(encoding="utf-8"))
        if d.get("format")!="vaisseau-3d":raise ValueError("Ce fichier n'est pas un projet 3D")
        p=Plan3D.importer(d["plan"]);v=Vol3D.importer(d["vol"])
        self.plan,self.vol=p,v;self.toile.plan,self.toile.vol=p,v
        self.toile.selectionnee=None
        self.toile.niveau=p.bornes()[self.toile.axe][0]
        self.personne.blockSignals(True);self.personne.clear()
        for nom in p.gens:self.personne.addItem(nom,nom)
        self.personne.blockSignals(False)
        self.carburant.clear()
        for k in sorted(set(v.ergols)|{"essai"}):self.carburant.addItem(k,k)
        self.liste_moteurs()
