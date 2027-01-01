"""Client natif de la carrière : projection orthographique du même bord 3D.
La simulation physique est celle de la carrière. Partie3D ne sert qu'au banc.
"""
import json
import math
import sys
import argparse
from time import monotonic
from copy import deepcopy
from dataclasses import replace
from .lecture_bord import ARMES, REPÈRES, nom_court, description
from pathlib import Path
from itertools import product

from PySide6.QtCore import Qt, QPointF, QRectF, Signal, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QPolygonF, QPixmap, QRadialGradient, QPainterPath
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QButtonGroup,QMenu,QToolButton,
    QPushButton,QLabel,QComboBox,QSpinBox,QDoubleSpinBox,QCheckBox,QSplitter,
    QScrollArea,QFileDialog,QMessageBox,QInputDialog,QGroupBox,QFormLayout,QApplication,QPlainTextEdit,QTabWidget,QLineEdit)

from chantier import bord3d as B3
from chantier import cameras as CAM
from chantier import contenu as CT, machines
from chantier import quarts as Q
from chantier import repas as RP, medecine_bord as MB, infirmerie as INF
from chantier.bord3d import coupe_du_pont
from .desktop_carte3d import FenetreCarte3D
from chantier.capacites3d import valider, fiche
from .partie_hybride import PartieHybride
from .desktop_decor3d import meuble,base_face,eclaircir
from .desktop_vues import MURS,METIERS
from .desktop_sprites3d import portrait
from .desktop_textures3d import texture,plaquer,ciel,table_tracage
from .desktop_commandement3d import PanneauServices,ToileTactique,PanneauTactique,PanneauDrones
from .desktop_medical3d import PanneauMedical
from chantier.spatial3d import (G,C,PAS,ZERO,AXES,NOMS_AXES,VARIANTES,PROTECTIONS,
    Plan3D,Vol3D,Propulseur,Tambour,ChampCentral,Objet,Cellule,Surface,add,sub,mul,dot,cross,unit,norme,pesanteur)
from chantier import parois as PA

FOND="#0b151a"
COULEURS={"pont":"#536c73","porte":"#d6a36e","sas":"#b77f50",
          "coque":"#89999c","cloison":"#82989b","chassis":"#5b686e","exterieur":"#4f6b73"}
STYLE_PASSERELLE = """
QDialog, QWidget { background: #10191e; color: #e4e6df; }
QLabel[role="legende"] { color: #a4b9ba; font-size: 11px; font-weight: 600; }
QLabel[role="identite"] { color: #f0dfc8; font-size: 23px; font-weight: 600; }
QLabel[role="ordre"] { color: #f0dfc8; font-size: 16px; font-weight: 600; }
QGroupBox { border: 1px solid #35454a; border-radius: 6px; margin-top: 16px; padding: 10px 6px 6px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; color: #c3cccc; }
QPushButton, QComboBox, QSpinBox, QDoubleSpinBox, QToolButton, QLineEdit {
    background: #1b2b31; border: 1px solid #3a5158; border-radius: 5px; padding: 6px 9px;
}
QPushButton:hover, QToolButton:hover { background: #263d43; }
QPushButton:checked { background: #28444a; border-color: #83b3b0; color: #e3f2ed; }
QPushButton[role="principal"] { background: #e3b17d; border-color: #e3b17d; color: #211b16; font-weight: 700; }
QPushButton[role="principal"]:hover { background: #f1cb9f; }
QPushButton:disabled, QComboBox:disabled { background: #172126; color: #7e9093; border-color: #314349; }
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus { border-color: #e3b17d; }
QMenu { background: #1b2b31; border: 1px solid #3a5158; padding: 4px; }
QMenu::item { padding: 6px 16px; }
QMenu::item:selected { background: #28444a; }
QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #729896; border-radius: 3px; }
QCheckBox::indicator:checked { background: #85b7ae; border: 2px solid #2e5b58; }
QScrollBar:vertical { width: 8px; background: #17252a; }
QScrollBar::handle:vertical { min-height: 28px; background: #4a666a; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QTabBar::tab { background: #17252a; border-bottom: 2px solid #35454a; padding: 8px; }
QTabBar::tab:selected { background: #22373a; border-bottom-color: #e3b17d; }
"""


def texte_vec(v,dec=2):
    return " / ".join(f"{x:.{dec}f}" for x in v)


def masse_inertie(plan,masse):
    dimensions=[max(2.,(b-a+1)*PAS) for a,b in plan.bornes()]
    x,y,z=dimensions
    return (masse*(y*y+z*z)/12,masse*(x*x+z*z)/12,masse*(x*x+y*y)/12)


def importer_partie(jeu,e):
    """Le plan 3D vient de la conversion des étages, pas d'une coupe aplatie."""
    B3.ouvrir(jeu.c)
    return jeu.c.bord3d.plan, jeu.c.bord3d.vol


class Toile3D(QWidget):
    change=Signal()
    selection=Signal(object)
    def __init__(self,plan,vol,parent=None):
        super().__init__(parent)
        self.plan,self.vol=plan,vol
        self.mode="coupe"
        self.azimut=-.82
        self.elevation=.66
        self.roulis = 0.
        self.angle,self.niveau=coupe_du_pont(plan)
        axe=next(i for i,v in enumerate(AXES[self.angle]) if v)
        faces=[o.face for c,cell in plan.cases.items() if c[axe]==self.niveau for o in cell.objets if o.type!="guide_fils"]
        if faces:
            self.angle=max((self.angle,self.angle^1),key=lambda a:sum(dot(f,AXES[a])>0 for f in faces))
        self.couches=dict.fromkeys(("locaux","equipage","noms","materiel","degats","detail","conduites","cables","connexions"),True)
        self.isoler=True
        self.profils={};self.capitaine=""
        self.connus=None
        self.cases_vues=None
        self._positions_visuelles={}
        self.animation=QTimer(self);self.animation.setInterval(45)
        self.animation.timeout.connect(self._animer)
        self.animation.start()
        self.zoom=1.
        self.coque=False
        self.masquer_parois = False
        self.selectionnee=None
        self._drag=None
        self._hit=[]
        self.survolee=None
        self.etiquettes_affichees=[]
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

    def cadrer_interieur(self):
        self.azimut, self.elevation, self.roulis = -.27, .93, 0.
        self.basculer("orbite")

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
            self.mode = "orbite"
            if e.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self.roulis = (self.roulis + d.x() * .008) % math.tau
            else:
                self.azimut = (self.azimut + d.x() * .008) % math.tau
                self.elevation = (self.elevation + d.y() * .008) % math.tau
            self.change.emit(); self.update(); e.accept()
        else:
            case=next((c for poly,c in reversed(self._hit) if poly.containsPoint(e.position(),Qt.FillRule.OddEvenFill)),None)
            if case!=self.survolee:
                self.survolee=case
                cell=self.plan.cases.get(case)
                vu=self.cases_vues is None or case in self.cases_vues
                textes=[description(o.type,o.nom,vu) for o in cell.objets] if cell and cell.objets else ([cell.nom] if cell else [])
                textes += [g.nom for g in self.plan.gens.values() if g.case == case and (self.connus is None or g.nom in self.connus)]
                self.setToolTip("\n\n".join(textes))
                self.update()
            super().mouseMoveEvent(e)

    def leaveEvent(self,e):
        self.survolee=None;self.update();super().leaveEvent(e)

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
        if self.mode == "orbite" and self.roulis:
            c, s = math.cos(self.roulis), math.sin(self.roulis)
            droite, haut = add(mul(droite,c),mul(haut,s)), add(mul(haut,c),mul(droite,-s))
        return n,droite,haut

    def _visible(self):
        if self.mode=="orbite" and (self.coque or not self.isoler): return list(self.plan.cases)
        return [c for c in self.plan.cases if c[self.axe]==self.niveau]

    def couche(self,k,v):
        self.couches[k]=v;self.update()

    def _animer(self):
        if not self.isVisible():return
        if self.couches["equipage"] and any(a!=b and monotonic()-t<.35 for a,b,t in self._positions_visuelles.values()) or self.couches["degats"] and getattr(getattr(self,"sim",None),"feux",{}):self.update()

    def _position_visuelle(self,g):
        c=g.case;t=monotonic();a,b,debut=self._positions_visuelles.get(g.nom,(c,c,t))
        if b!=c:a,b,debut=b,c,t
        self._positions_visuelles[g.nom]=(a,b,debut)
        # Pas d\'interpolation à travers une paroi ou un changement d\'étage :
        # seulement le dernier segment adjacent réellement parcouru.
        f=min(1.,max(0.,(t-debut)/.32)) if norme(sub(b,a))==1 and a[self.axe]==b[self.axe] else 1.
        return add(a,mul(sub(b,a),f)),(f<1),sub(b,a)

    def paintEvent(self,e):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.couches["detail"]:
            fond = table_tracage if getattr(self, "carriere", False) else ciel
            p.drawImage(0,0,fond(self.width(),self.height()))
        else:p.fillRect(self.rect(),QColor(FOND))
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
        coque_visible = self.coque and not self.masquer_parois
        def ajouter(vertices,c,couleur,trait="#172330",priorite=0,motif=None):
            z=sum(dot(v,n) for v in vertices)/len(vertices)+priorite
            primitives.append((z,poly(vertices),c,couleur,trait,motif))
        sim=getattr(self,"sim",None)
        force=10 if not sim or self.cases_vues is not None else max(2,min(10,round(10*sim.reseau["servie"]/max(1,sim.reseau["demande"])))) if sim.reseau["demande"] else 10
        def motif(cell,c,couleur,genre):
            if not self.couches["detail"] or scale<13:return None
            return texture(cell.materiau,couleur,genre,c,force)
        traces=[]
        for c in visibles:
            cell=self.plan.cases[c]
            couleur=COULEURS.get(cell.type,"#536677")
            if cell.accessible and self.couches["locaux"]:
                cle=cell.nom.lower()
                if "command" in cle or "pilot" in cle:
                    couleur = "#547783"
                elif "infirmerie" in cle:
                    couleur = "#77938a"
                elif "vie" in cle or "cuisine" in cle:
                    couleur = "#806d54"
                elif "machine" in cle:
                    couleur = "#6e615b"
                else:
                    couleur = "#576b70"
            if cell.accessible and getattr(self,"eclairage_alerte",False):
                lumiere=QColor(couleur)
                couleur=QColor(min(255,lumiere.red()+35),int(lumiere.green()*.67),int(lumiere.blue()*.67)).name()
            vu = self.cases_vues is None or c in self.cases_vues
            # Une image révèle une dégradation visible, pas la composition de l'air.
            danger=self.couches["degats"] and vu and (cell.etat<300 or self.cases_vues is None and cell.accessible and hasattr(self,"sim") and not self.sim.respirable(c))
            if danger:couleur="#783a45"
            if self.couches["degats"] and vu and hasattr(self,"sim") and c in self.sim.feux:couleur="#a84a26"
            if self.masquer_parois:
                if cell.accessible:
                    axe = n if self.mode == "coupe" else tuple(self.plan.axe)
                    ajouter(face(c,axe,-.47,.48),c,couleur,"#425c61",motif=motif(cell,c,couleur,"sol"))
                elif cell.type == "chassis":
                    ajouter(face(c,n if self.mode == "coupe" else tuple(self.plan.axe),-.45),c,couleur)
            elif self.mode=="coupe":
                genre="quartiers" if "vie" in cell.nom.lower() else "chassis" if cell.type=="chassis" else "sol" if cell.accessible else "paroi"
                ajouter(face(c,n,-.49),c,couleur,"#28394a",motif=motif(cell,c,couleur,genre))
                # Les six faces sont inspectables ; celles vues de côté ont un bord.
                for s in cell.surfaces:
                    if not s.ferme and (vu or s.etat>=300):
                        if self.couches["degats"] and vu and s.etat<300:traces.append((c,s.normale))
                        continue
                    if dot(s.normale,n)==0:
                        # Bande le long de la vraie arête visible : les quatre
                        # parois latérales doivent rester lisibles dans chaque coupe.
                        tangente=unit(cross(n,s.normale))
                        milieu=add(c,mul(s.normale,-.46))
                        debut=add(milieu,mul(tangente,-.44))
                        fin=add(milieu,mul(tangente,.44))
                        dedans=mul(s.normale,.08)
                        ajouter([debut,fin,add(fin,dedans),add(debut,dedans)],c,
                                MURS.get(s.materiau,"#95a1ad"),"#364657",priorite=.01)
                    elif dot(s.normale,n)>0:
                        col=couleur if cell.accessible else MURS.get(s.materiau,couleur)
                        ajouter(face(c,n,-.47,.47),c,col,priorite=.01,motif=motif(cell,c,col,genre))
            elif cell.accessible:
                # Coupe ouverte : on ne dessine que le dos des parois
                # regardées de l'intérieur. Coque opaque = inspection externe.
                for s in cell.surfaces:
                    if not s.ferme and (vu or s.etat>=300):
                        if self.couches["degats"] and vu and s.etat<300:traces.append((c,s.normale))
                        continue
                    if not self.coque and dot(s.normale,n)<-.001:continue
                    col=couleur if s.normale==tuple(self.plan.axe) else MURS.get(s.materiau,"#8793a0")
                    if self.coque:col=MURS.get(s.materiau,"#8793a0")
                    sol = s.normale == tuple(self.plan.axe) and not self.coque
                    if not sol:
                        lumiere = 105 + round(17 * dot(s.normale, (.64, -.42, .63)))
                        col = QColor(col).lighter(lumiere).name()
                    ajouter(face(c,s.normale,-.47,.48),c,col,"#31454a",motif=motif(cell,c,col,"sol" if sol else "paroi"))
                if not cell.surfaces: ajouter(face(c,tuple(self.plan.axe),-.45),c,couleur)
            elif self.coque or cell.type not in ("coque","cloison"):
                for normal in AXES:
                    if dot(normal,n)>0: ajouter(face(c,normal),c,couleur)
            elif cell.type=="cloison":
                ajouter(face(c,(0,0,1),-.43),c,"#758493")
            if self.mode=="orbite" and cell.type=="coque" and not self.coque:
                ajouter(face(c,(0,0,1),-.45),c,"#334858")
            if not self.couches["materiel"]:continue
            for o in cell.objets:
                if self.mode=="orbite" and coque_visible and cell.accessible and o.type not in ARMES:continue
                if cell.accessible and self.mode=="coupe" and dot(o.face,n)<-.001:continue
                if self.couches["detail"]:
                    # Projection nominale inconnue : ne pas masquer une panne par
                    # la couleur tout en la révélant dans le dessin du meuble.
                    affiche=o if vu else replace(o,etat=1000)
                    meuble(c,affiche,n,ajouter,CT.TUILES.get(o.type,{}).get("symbole","?"),.42)
                else:
                    centre=add(c,mul(o.face,-.27))
                    col="#e1ae6b" if o.type in PROTECTIONS else "#89c5b7" if o.variante!="pont" else "#8bb0d0"
                    for normal in AXES:
                        if dot(normal,n)>0:ajouter(face(centre,normal,.22,.22),c,col,"#28414a",.03)
        for _,q,c,col,trait,motif_ in sorted(primitives,key=lambda x:x[0]):
            p.setBrush(QColor(col));p.setPen(QPen(QColor(trait),1))
            p.drawPolygon(q)
            if motif_ is not None:plaquer(p,q,motif_)
            self._hit.append((q,c))
        # Le graphe brut est un diagnostic du banc. En carrière, seuls les
        # rapports reçus peuvent renseigner sur le fonctionnement du réseau.
        reseaux = None if getattr(self, "carriere", False) else getattr(self.plan, "reseaux", None)
        if reseaux is not None and (self.couches.get("conduites") or self.couches.get("cables") or self.couches.get("connexions")):
            for seg in reseaux.segments.values():
                if seg["etat"]<300: continue
                if seg["sorte"]=="cable" and not self.couches.get("cables"): continue
                if seg["sorte"]!="cable" and not self.couches.get("conduites"): continue
                region=tuple(seg.get("region") or ())
                if region and region in visibles:
                    col="#c9a227" if seg["sorte"]=="cable" else "#5aa0c8"
                    q=poly(face(region,(0,0,1),.02,.12 if seg["sorte"]=="cable" else .2))
                    p.setBrush(QColor(col));p.setPen(QPen(QColor(col),1));p.drawPolygon(q)
        if self.selectionnee in visibles:
            c=self.selectionnee
            q=poly(face(c,n if self.mode=="coupe" else (0,0,1),.01,.5))
            p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor("#f7cd75"),2))
            p.drawPolygon(q)
        # Les trappes restent lisibles et reflètent le vrai état de porte.
        if self.mode=="coupe" and self.couches["detail"]:
            for c in visibles:
                cell=self.plan.cases[c]
                if cell.type not in ("porte","sas","echelle"):continue
                q=proj(c);s=scale*.36
                vu=self.cases_vues is None or c in self.cases_vues
                ouvert=(getattr(self,"sim",None) and self.sim.portes.get(c,False)) if vu else None
                p.setPen(QPen(QColor("#c8a572"),max(1,scale*.035)));p.setBrush(QColor("#28323b" if ouvert else "#8a7560"))
                p.drawRect(QRectF(q.x()-s,q.y()-s,2*s,2*s))
                p.setPen(QPen(QColor("#d1b18a"),1))
                for i in (-.6,-.2,.2,.6):
                    p.drawLine(QPointF(q.x()-s*.72,q.y()+i*s),QPointF(q.x()+s*.72,q.y()+i*s))
                p.setPen(QColor("#f4e3ba"));p.drawText(QRectF(q.x()-s,q.y()+s*.35,2*s,s*.6),Qt.AlignmentFlag.AlignCenter,"?" if ouvert is None else "OUV" if ouvert else "FER")
        # Étiquettes en espace écran : police stable, pas de recouvrement,
        # noms complets au survol ; aucune mesure ajoutée au plan connu.
        self.etiquettes_affichees=[]
        occupes=[]
        if self.couches["materiel"] and self.couches["noms"]:
            p.save();font=p.font();font.setPixelSize(10);p.setFont(font)
            candidats=[]
            for c in visibles:
                for o in self.plan.cases[c].objets:
                    if self.mode=="coupe" and dot(o.face,n)<-.001:continue
                    if self.mode=="orbite" and coque_visible and o.type not in ARMES:continue
                    choisi=c in (self.selectionnee,self.survolee)
                    if o.type=="guide_fils" and not choisi:continue
                    if not choisi and scale<30:continue
                    if not choisi and scale<44 and o.type not in REPÈRES:continue
                    candidats.append((not choisi,o.type not in ARMES,c,o))
            for _,_,c,o in sorted(candidats,key=lambda x:(x[0],x[1],x[2],x[3].nom)):
                q=proj(c);choisi=c in (self.selectionnee,self.survolee)
                lib=o.nom if choisi else nom_court(o.type,o.nom)
                largeur=min(230,max(50,p.fontMetrics().horizontalAdvance(lib)+12))
                lib=p.fontMetrics().elidedText(lib,Qt.TextElideMode.ElideRight,int(largeur-10))
                for decal in (scale*.32, -scale*.50-18, scale*.32+20):
                    rect=QRectF(q.x()-largeur/2,q.y()+decal,largeur,17)
                    if rect.left()<6 or rect.right()>self.width()-6 or rect.top()<60 or rect.bottom()>self.height()-52:continue
                    if any(rect.adjusted(-3,-2,3,2).intersects(a) for a in occupes):continue
                    occupes.append(rect);self.etiquettes_affichees.append((o.type,lib,(rect.x(),rect.y(),rect.width(),rect.height())))
                    p.setPen(QPen(QColor("#526474"),.7));p.setBrush(QColor(13,24,34,220));p.drawRoundedRect(rect,3,3)
                    p.setPen(QColor("#e9d8b7" if o.type in ARMES else "#bdced9"))
                    p.drawText(rect,Qt.AlignmentFlag.AlignCenter,lib)
                    break
            p.restore()
        if self.couches["equipage"] and not (self.mode=="orbite" and coque_visible):
            comptes={}
            for g in sorted(self.plan.gens.values(), key=lambda x: (x.nom != self.capitaine, x.nom)):
                if g.case not in visibles:continue
                if self.connus is not None and g.nom not in self.connus:continue
                i=comptes.get(g.case,0);comptes[g.case]=i+1
                pos,marche,delta=self._position_visuelle(g)
                q=proj(add(pos,mul(g.face,-.08)))+QPointF((i%3-1)*scale*.2,(i//3)*scale*.15)
                profil=self.profils.get(g.nom,{})
                vie=sim.vies.get(g.nom) if sim and not getattr(self,"carriere",False) else None
                if self.couches["detail"] and scale>=19:
                    dx,dy=dot(delta,d),-dot(delta,h)
                    sens="droite" if abs(dx)>abs(dy) and dx>0 else "gauche" if abs(dx)>abs(dy) else "bas" if dy>=0 else "haut"
                    im=portrait(g.nom,profil.get("specialite",""),sens,"marche1" if marche and int(monotonic()*10)%2 else "marche2" if marche else "debout",
                        g.nom==self.capitaine,bool(vie and vie.sante<.6),35)
                    p.save();p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform,False)
                    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(0,0,0,100))
                    taille=max(1.,min(4.,round(scale*.72/16)))*max(.30,min(1.2,getattr(self.plan,"tailles_personnes",{}).get(g.nom,1.72)/1.72))
                    p.drawEllipse(q,5*taille,1.6*taille)
                    if g.protection or vie and vie.sante<=0:
                        p.translate(q);p.rotate(90)
                        p.drawImage(QRectF(-6*taille,-8*taille,12*taille,16*taille),im)
                    else:
                        p.drawImage(QRectF(q.x()-6*taille,q.y()-13*taille,12*taille,16*taille),im)
                    p.restore()
                else:
                    p.setPen(QPen(QColor("#172332"),1));p.setBrush(QColor(METIERS.get(profil.get("specialite"),"#a2c6de")))
                    p.drawEllipse(q,5,5)
                if self.couches["noms"] and scale>32:
                    p.save();font=p.font();font.setPixelSize(10);p.setFont(font)
                    largeur=min(130,p.fontMetrics().horizontalAdvance(g.nom)+12)
                    lib=p.fontMetrics().elidedText(g.nom,Qt.TextElideMode.ElideRight,int(largeur-8))
                    for dy in (-scale*.48-18,scale*.32,scale*.32+20,-scale*.48-38):
                        rect=QRectF(q.x()-largeur/2,q.y()+dy,largeur,17)
                        if rect.left()<6 or rect.right()>self.width()-6 or rect.top()<60 or rect.bottom()>self.height()-52:continue
                        if any(rect.adjusted(-3,-2,3,2).intersects(a) for a in occupes):continue
                        occupes.append(rect)
                        self.etiquettes_affichees.append(("personne",g.nom,(rect.x(),rect.y(),rect.width(),rect.height())))
                        p.setPen(QPen(QColor("#756b52"),.7));p.setBrush(QColor(29,28,25,225));p.drawRoundedRect(rect,3,3)
                        p.setPen(QColor("#e8dbc1"));p.drawText(rect,Qt.AlignmentFlag.AlignCenter,lib)
                        break
                    p.restore()
        if self.couches["degats"]:
            p.setPen(QPen(QColor("#ff765e"),2))
            for c,normal in traces:
                q=proj(add(c,mul(normal,-.46)));s=max(4,scale*.15)
                p.drawLine(q+QPointF(-s,-s),q+QPointF(s,s));p.drawLine(q+QPointF(s,-s),q+QPointF(-s,s))
            if hasattr(self,"sim"):
                for c,f in self.sim.feux.items():
                    if c not in visibles:continue
                    if self.cases_vues is not None and tuple(c) not in self.cases_vues:continue
                    q=proj(c);force_feu=max(.1,min(1.,f));rayon=scale*(.2+.55*force_feu)
                    halo=QRadialGradient(q,rayon*1.5);halo.setColorAt(0,QColor(255,157,76,125));halo.setColorAt(1,QColor(255,157,76,0))
                    p.setPen(Qt.PenStyle.NoPen);p.setBrush(halo);p.drawEllipse(q,rayon*1.5,rayon*1.5)
                    for couleur,facteur in (("#e8502c",1.),("#ffa03c",.7),("#ffe9a0",.4)):
                        p.setBrush(QColor(couleur))
                        for i in (-1,0,1):
                            x=q.x()+i*rayon*.38;y=q.y()+rayon*.3;z=rayon*facteur*(1+.18*math.sin(monotonic()*11+i*2))
                            flamme=QPainterPath(QPointF(x-rayon*.2*facteur,y));flamme.quadTo(x-rayon*.3,y-z*.5,x+i*rayon*.09,y-z);flamme.quadTo(x+rayon*.3,y-z*.5,x+rayon*.2*facteur,y);p.drawPath(flamme)
        # Propulseurs et axes de force en 3D.
        for moteur in self.vol.propulseurs:
            pos=mul(add(moteur.position,self.plan.origine),1/PAS)
            if self.mode=="coupe" and abs(pos[self.axe]-self.niveau)>.51: continue
            carriere = getattr(self, "carriere", False)
            direction = moteur.axe if carriere else moteur.direction
            q=proj(pos); fin=proj(add(pos,mul(direction,.9)))
            couleur="#7491aa" if carriere else "#ff9d67" if moteur.gaz else "#7491aa"
            p.setPen(QPen(QColor(couleur),2)); p.drawLine(q,fin)
            p.setBrush(QColor(couleur));p.drawEllipse(q,3,3)
        # Champ local dessiné comme un vecteur projeté, pas comme un faux sol.
        c=self.selectionnee if self.selectionnee in self.plan.cases else visibles[len(visibles)//2]
        grav = (0., 0., 0.) if getattr(self, "carriere", False) else pesanteur(getattr(self,"prevu",self.vol),self.plan.position(c),self.plan.tambour)
        q=proj(c)
        if norme(grav)>.001:
            tip=proj(add(c,mul(unit(grav),1.25)))
            p.setPen(QPen(QColor("#f7cd75"),3)); p.drawLine(q,tip)
            p.setBrush(QColor("#f7cd75")); p.drawEllipse(tip,3,3)
        p.setPen(QColor("#dce8f4"))
        titre="Plan intérieur 3D" if self.mode=="orbite" else f"Coupe {NOMS_AXES[self.angle]} · niveau {self.niveau}"
        p.drawText(18,26,titre+(" · étage isolé" if self.mode=="orbite" and self.isoler and not self.coque else ""))
        if self.mode == "orbite":
            aide = "Clic droit glissé : rotation · Maj : roulis · Molette : zoom"
            p.drawText(18,44,p.fontMetrics().elidedText(aide, Qt.TextElideMode.ElideRight, max(0,self.width()-36)))
        p.setPen(QColor("#9db2c5")); p.drawText(14,self.height()-36,f"Grille {self.plan.pas:g} m · zoom {self.zoom:.2f}× · {len(visibles)} volumes visibles")
        p.drawText(14,self.height()-15,"Plan installé · axes nominaux ; mesures dans les rapports reçus" if getattr(self,"carriere",False) else f"Pesanteur locale prévue : {norme(grav)/G:.3f} g · vecteur {texte_vec(mul(grav,1/G),3)} g")
        # Trièdre du repère de coque dans la vue.
        origine=QPointF(self.width()-61,self.height()-66)
        for v,col,nom in (((1,0,0),"#ee8b81","X"),((0,1,0),"#89d4a0","Y"),((0,0,1),"#85b9fa","Z")):
            fin=origine+QPointF(dot(v,d)*25,-dot(v,h)*25)
            p.setPen(QPen(QColor(col),2)); p.drawLine(origine,fin); p.drawText(fin+QPointF(3,-2),nom)
        p.end()


class Atelier3D(QDialog):
    def __init__(self,plan,vol,parent=None,partie=None):
        super().__init__(parent)
        if partie is None:
            raise ValueError("La vue 3D ouvre une carrière, ou un banc passé explicitement. Partie3D n'est pas le jeu.")
        self.partie=partie
        if isinstance(partie,PartieHybride):partie.raccorder()
        self.vue_tactique=False
        self.sim=self.partie.sim
        self.plan,self.vol=self.sim.plan,self.sim.vol
        self.signature_moteurs=None
        self.signature_personnes=None
        self.horloge=QTimer(self)
        self.horloge.setInterval(500)
        self.horloge.timeout.connect(self.tick)
        self.vitesse_fermeture = None
        self.finished.connect(self._arreter_horloge)
        self.setWindowTitle("Le Vaisseau · banc Qt 3D" if self._banc() else "Le Vaisseau · commandement 3D")
        self.resize(1380,870)
        self.setStyleSheet(STYLE_PASSERELLE)
        l=QVBoxLayout(self)
        l.setContentsMargins(16, 12, 16, 12)
        l.setSpacing(10)
        self.barre_passerelle(l)
        split=QSplitter();l.addWidget(split,1)
        vue=QWidget()
        disposition=QVBoxLayout(vue)
        disposition.setContentsMargins(0,0,0,0)
        outils=QHBoxLayout()
        disposition.addLayout(outils)
        gauche=QSplitter(Qt.Orientation.Vertical)
        disposition.addWidget(gauche,1)
        split.addWidget(vue)
        self.toile=Toile3D(self.plan,self.vol);self.toile.sim=self.sim;gauche.addWidget(self.toile)
        self.toile.profils=self.partie.profils;self.toile.capitaine=self.partie.capitaine
        self.toile.carriere = not self._banc()
        self.toile.personnes_publiques = {}
        if not self._banc() and self.partie.capitaine in self.plan.gens:
            self.toile.niveau=self.plan.gens[self.partie.capitaine].case[self.toile.axe]
            self.toile.isoler = False
        self.savoir=None
        self.outils_projection(outils)
        self.toile_tactique=ToileTactique();gauche.addWidget(self.toile_tactique);self.toile_tactique.hide()
        gauche.setSizes([580,300])
        self.toile.change.connect(self.actualiser)
        self.toile.selection.connect(lambda c:self.actualiser())
        self.onglets=QTabWidget();split.addWidget(self.onglets);split.setSizes([850,530])
        self._combat_affiche=None
        self._onglet("Commandement")
        self.commandement()
        self.panneau_services=PanneauServices(self);self.pan.addWidget(self.panneau_services)
        self.pan.addStretch()
        self._onglet("Tactique")
        if not self._banc():
            self.panneau_alentours()
        self.panneau_tactique=PanneauTactique(self);self.pan.addWidget(self.panneau_tactique);self.pan.addStretch()
        self._onglet("Drones")
        self.panneau_drones=PanneauDrones(self);self.pan.addWidget(self.panneau_drones);self.pan.addStretch()
        self._onglet("Équipage")
        self.equipage();self.repas();self.pan.addStretch()
        self._onglet("Inspection")
        self.info=QLabel();self.info.setWordWrap(True);self.pan.addWidget(self.info)
        self.propulsion();self.gravite();self.orbites();self.pan.addStretch()
        self._onglet("Atelier")
        self.construction();self.incidents();self.pan.addStretch()
        self._onglet("Infirmerie")
        self.panneau_medical=PanneauMedical(self);self.pan.addWidget(self.panneau_medical)
        self.message=QLabel();self.message.setWordWrap(True);l.addWidget(self.message)
        self._appliquer_connaissance()
        self.onglets.currentChanged.connect(lambda _:self.actualiser())
        self.actualiser()
        self.toile.setFocus()

    def barre_passerelle(self, conteneur):
        haut = QHBoxLayout()
        conteneur.addLayout(haut)
        identite = QVBoxLayout()
        haut.addLayout(identite)
        self.nom_bord = QLabel("Banc 3D" if self._banc() else "")
        self.nom_bord.setProperty("role", "identite")
        identite.addWidget(self.nom_bord)
        self.situation_bord = QLabel("Exercice de simulation" if self._banc() else "")
        self.situation_bord.setProperty("role", "legende")
        identite.addWidget(self.situation_bord)
        haut.addStretch()
        self.bouton(haut, "Sauver le banc" if self._banc() else "Sauvegarder", self.sauver)
        self.bouton(haut, "Reprendre", self.ouvrir)
        self.bouton(haut, "Quitter", self.accept)

    def outils_projection(self, outils):
        groupe = QButtonGroup(self)
        boutons_vue = {}
        for mode, titre in (("orbite", "Intérieur 3D"), ("coupe", "Coupe 2D")):
            bouton = QPushButton(titre)
            bouton.setCheckable(True)
            bouton.setChecked(self.toile.mode == mode)
            bouton.clicked.connect(lambda _, m=mode: self.toile.basculer(m))
            groupe.addButton(bouton)
            boutons_vue[mode] = bouton
            outils.addWidget(bouton)
        self.toile.change.connect(lambda: boutons_vue[self.toile.mode].setChecked(True))
        self.bouton_tactique = QPushButton("Tactique")
        self.bouton_tactique.setCheckable(True)
        self.bouton_tactique.setToolTip("Afficher la tactique à côté de la vue intérieure")
        self.bouton_tactique.clicked.connect(self.basculer_tactique)
        outils.addWidget(self.bouton_tactique)
        carte = QPushButton("Stellaire")
        carte.setToolTip("Ouvrir la carte du système")
        carte.clicked.connect(self.carte_systeme)
        outils.addWidget(carte)
        outils.addStretch()
        parois = QCheckBox("Masquer les parois")
        parois.toggled.connect(self.masquer_parois)
        outils.addWidget(parois)
        options = QToolButton()
        options.setText("Projection")
        options.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(options)
        options.setMenu(menu)
        menu.addAction("Cadrer l’intérieur", self.toile.cadrer_interieur)
        for nom, f in (("Orientation précédente", lambda: self.toile.changer_angle(self.toile.angle-1)),
                       ("Orientation suivante", lambda: self.toile.changer_angle(self.toile.angle+1)),
                       ("Niveau supérieur", lambda: self.toile.etage(1)),
                       ("Niveau inférieur", lambda: self.toile.etage(-1))):
            menu.addAction(nom, f)
        menu.addSeparator()
        for k, nom in (("locaux","Locaux"), ("equipage","Équipage"), ("noms","Noms"),
                       ("materiel","Matériel"), ("degats","Dégâts observés"), ("detail","Détails graphiques")):
            action = menu.addAction(nom)
            action.setCheckable(True)
            action.setChecked(self.toile.couches[k])
            action.toggled.connect(lambda visible, couche=k: self.toile.couche(couche, visible))
        for nom, actif, f in (("Coque opaque", self.toile.coque, self._coque),
                              ("Isoler le niveau", self.toile.isoler, self.isoler_etage)):
            action = menu.addAction(nom)
            action.setCheckable(True)
            action.setChecked(actif)
            action.toggled.connect(f)
        outils.addWidget(options)

    def masquer_parois(self, actif):
        self.toile.masquer_parois = actif
        self.toile.update()

    def _appliquer_connaissance(self):
        """La vue de carrière ne montre que les personnes et les feux déjà connus du capitaine."""
        c=getattr(self.partie,"c",None)
        if c is None or not isinstance(getattr(c,"vie",None),dict) or "quarts" not in c.vie:
            self.toile.connus=None
            self.toile.cases_vues=None
            self.savoir=None
            return
        vu=CAM.suivre(c)
        self.savoir=vu
        self.toile.connus={n for n,etat in vu["gens"].items() if etat is None or n==c.capitaine["nom"]}
        vues=set()
        for case in (*vu["cases"],*vu["formes"]):
            p=B3.case_volume(c,case)
            if p is not None:
                vues.add(tuple(p))
        self.toile.connus.update(n for n in getattr(self.sim,"dependants",{}) if n in self.plan.gens and self.plan.gens[n].case in vues)
        self.toile.cases_vues=vues

    def isoler_etage(self,actif):
        self.toile.isoler=actif;self.toile.update()

    def _onglet(self,nom):
        scroll=QScrollArea();scroll.setWidgetResizable(True)
        panneau=QWidget();self.pan=QVBoxLayout(panneau);scroll.setWidget(panneau)
        self.onglets.addTab(scroll,nom)

    def bouton(self,l,t,f):
        b=QPushButton(t);b.clicked.connect(lambda _:self.executer(f));l.addWidget(b);return b
    def executer(self,f):
        try:
            self.message.setText("")
            f();self.synchroniser();self.actualiser();self.toile.update()
        except (ValueError,KeyError,OSError,TypeError,OverflowError) as e:
            self.horloge.stop();self.synchroniser();self.actualiser();self.message.setText(str(e))
    def groupe(self,t):
        b=QGroupBox(t);l=QVBoxLayout(b);self.pan.addWidget(b);return l
    def liste(self,l,items,titre=None):
        w=QComboBox()
        if titre:
            label=QLabel(titre);label.setStyleSheet("color:#acbdc9;font-size:11px")
            label.setBuddy(w);l.addWidget(label);w.setAccessibleName(titre);w.setToolTip(titre)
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

    def synchroniser(self):
        self.sim=self.partie.sim
        self.sim.reconcilier();self.sim.alimenter()
        self.plan,self.vol=self.sim.plan,self.sim.vol
        self.toile.plan,self.toile.vol,self.toile.sim=self.plan,self.vol,self.sim
        self.toile.profils=self.partie.profils;self.toile.capitaine=self.partie.capitaine
        self._appliquer_connaissance()
        sig=tuple((p.source,p.nom) for p in self.vol.propulseurs)
        if hasattr(self,"moteur") and sig!=self.signature_moteurs:
            self.signature_moteurs=sig;self.liste_moteurs()
        noms=tuple(n for n in self.plan.gens if self._banc() or n not in getattr(self.sim,"dependants",{}))
        if hasattr(self,"personne") and noms!=self.signature_personnes:
            self.signature_personnes=noms;ancien=self.personne.currentData()
            self.personne.blockSignals(True);self.personne.clear()
            for n in noms:self.personne.addItem(n,n)
            if ancien in noms:self.personne.setCurrentIndex(noms.index(ancien))
            self.personne.blockSignals(False)

    def autonomie(self):
        l=self.groupe("Temps")
        self.vitesse_sim=self.liste(l,[("1 seconde par pas",1),("5 secondes par pas",5),("30 secondes par pas",30),("60 secondes par pas",60)])
        self.vitesse_sim.setAccessibleName("Secondes par pas")
        self.vitesse_sim.setCurrentIndex(1)
        rang=QHBoxLayout();l.addLayout(rang)
        self.bouton(rang,"Laisser avancer",self.horloge.start)
        self.bouton(rang,"Pause",self.horloge.stop)
        self.bouton(rang,"Pas +5 s",lambda:self.avancer_de(5))
        self.info_sim=QLabel();self.info_sim.setWordWrap(True);l.addWidget(self.info_sim)
        self.journal_sim=QPlainTextEdit();self.journal_sim.setReadOnly(True);self.journal_sim.setMaximumHeight(90);l.addWidget(self.journal_sim)
    def incidents(self):
        l=self.groupe("Interventions" if not self._banc() else "Interventions et exercices")
        if self._banc():
            self.bouton(l,"Ouvrir / fermer la porte",self.basculer_porte)
        else:
            rang=QHBoxLayout();l.addLayout(rang)
            self.bouton(rang,"Ordonner l'ouverture",lambda:self.manoeuvrer_porte(True))
            self.bouton(rang,"Ordonner la fermeture",lambda:self.manoeuvrer_porte(False))
        self.bouton(l,"Colmater avec un composant",self.colmater)
        if self._banc():
            self.bouton(l,"Incident : incendie",self.allumer_incendie)
            self.bouton(l,"Incident : brèche sur la face",self.breche)
            self.bouton(l,"Livraison d'essai de ressources",self.livraison)

    def _banc(self):
        return getattr(self.partie,"banc_seul",True)

    def _refuser_banc(self,quoi):
        if not self._banc():
            refus=getattr(self.partie,"refuser_banc",None)
            if refus:refus(quoi)
            raise ValueError(f"{quoi} se joue dans la carrière.")

    def basculer_porte(self):
        # Le banc peut agir directement ; la carrière formule une intention
        # explicite, sans lire l'état caché pour choisir le sens du geste.
        if not self._banc():
            raise ValueError("Ordonnez explicitement l'ouverture ou la fermeture.")
        self.manoeuvrer_porte(not self.sim.portes.get(self.case(),False))

    def manoeuvrer_porte(self,ouvrir):
        porte=getattr(self.partie,"porte",None)
        if porte:
            if not self._banc():
                self.message.setText(str(porte(self.case(),ouvrir,nom=self.personne.currentData())))
            else:porte(self.case(),ouvrir)
        else:self.sim.porte(self.case(),ouvrir)

    def breche(self):
        self._refuser_banc("Une brèche")
        self.sim.breche(self.case(),self.face(self.face_montage))

    def colmater(self):
        colmater=getattr(self.partie,"colmater",None)
        if colmater:
            if not self._banc():
                self.message.setText(str(colmater(self.case(),self.face(self.face_montage),nom=self.personne.currentData())))
            else:colmater(self.case(),self.face(self.face_montage))
            return
        self._refuser_banc("Le colmatage")
        self.sim.colmater(self.case(),self.face(self.face_montage))

    def allumer_incendie(self):
        allumer=getattr(self.partie,"allumer_incendie",None)
        if allumer:
            self.message.setText(allumer(self.case()))
            return
        self.sim.allumer(self.case())

    def livraison(self):
        self._refuser_banc("Une livraison")
        k,ok=QInputDialog.getText(self,"Livraison explicite","Ressource (rations, eau, air, composants, médicaments…)")
        if not ok or not k.strip():return
        n,ok=QInputDialog.getDouble(self,"Quantité","Quantité livrée",10,0,1e9,2)
        if ok:self.sim.ravitailler(k.strip(),n)

    def tick(self):
        try:
            self.avancer_de(self.vitesse_sim.currentData())
            self.actualiser();self.toile.update()
        except (ValueError,KeyError,OverflowError) as e:
            self.horloge.stop();self.synchroniser();self.message.setText(str(e))
        if self._banc() and self.partie.mission and self.partie.mission["phase"]=="decision":self.horloge.stop()
        if self._banc() and self.partie.combat and self.partie.combat.pause:self.horloge.stop()

    def avancer_de(self,dt):
        avant=getattr(self.partie,"dernier_etat",{})
        try:
            self.partie.avancer(dt)
            e=getattr(self.partie,"dernier_etat",{})
            if (e.get("mode")=="scene" and avant.get("mode")!="scene"
                    or any(v.get("pause") for v in e.get("evenements",()))):
                self.horloge.stop()
            if e.get("evenements"):
                self.message.setText("\n".join(v["texte"] for v in e["evenements"]))
        finally:self.synchroniser()

    def carte_systeme(self):
        if self._banc():self.horloge.stop()
        FenetreCarte3D(self.partie,self).exec()

    def basculer_tactique(self):
        self.vue_tactique=not self.vue_tactique
        self.bouton_tactique.setChecked(self.vue_tactique)
        self.actualiser()

    def panneau_alentours(self):
        l=self.groupe("Veille et postes du bord")
        self.info_alentours=QLabel();self.info_alentours.setWordWrap(True);l.addWidget(self.info_alentours)
        self.contact_local=self.liste(l,[],"Contact connu à désigner")
        self.b_tir_local=self.bouton(l,"Ouvrir le feu sur le contact",self.attaquer_contact)
        self.bouton(l,"Aux postes de combat",lambda:self.lire_commande("branlebas sonner"))
        self.bouton(l,"Rompre les postes",lambda:self.lire_commande("branlebas rompre"))

    def attaquer_contact(self):
        k=self.contact_local.currentData()
        if k is None:raise ValueError("Choisissez un contact connu.")
        if QMessageBox.question(self,"Ordre de tir","Confirmer cet ordre de tir ?") == QMessageBox.StandardButton.Yes:
            self.lire_commande("attaquer "+str(k))


    def commandement(self):
        l = self.groupe("Mission")
        self.titre_mission = QLabel()
        self.titre_mission.setProperty("role", "ordre")
        self.titre_mission.setWordWrap(True)
        l.addWidget(self.titre_mission)
        self.route_mission = QLabel()
        self.route_mission.setProperty("role", "legende")
        self.route_mission.setWordWrap(True)
        l.addWidget(self.route_mission)
        self.info_mission = QLabel()
        self.info_mission.setWordWrap(True)
        l.addWidget(self.info_mission)
        self.depart_mission = self.bouton(l, "Appareiller pour la mission", self.partie_partir)
        self.depart_mission.setProperty("role", "principal")
        self.decision_mission = QWidget()
        choix = QVBoxLayout(self.decision_mission)
        choix.setContentsMargins(0, 0, 0, 0)
        self.choix_mission = self.liste(choix, [], "Décision de mission en attente")
        valider = self.bouton(choix, "Confirmer le choix", lambda: self.partie.choisir(self.choix_mission.currentData()))
        valider.setProperty("role", "principal")
        self.decision_mission.hide()
        l.addWidget(self.decision_mission)
        self._signature_choix = None
        self.autonomie()

        l = self.groupe("Conduite du bord")
        rang = QHBoxLayout()
        l.addLayout(rang)
        self.bouton(rang,"Déléguer la navigation",lambda:self.partie.autoriser_navigation("prudent"))
        self.bouton(rang,"Reprendre la main",lambda:self.partie.navigation(False))
        rang = QHBoxLayout()
        l.addLayout(rang)
        self.bouton(rang, "État du bord", lambda: self.lire_commande("etat"))
        self.bouton(rang, "Équipage et postes", lambda: self.lire_commande("equipage"))

        l = self.groupe("Rapports et ordres")
        rang = QHBoxLayout()
        l.addLayout(rang)
        self.bouton(rang, "Journal", lambda: self.lire_commande("journal"))
        self.bouton(rang, "Dépêches et monde connu", self.rapport_monde)
        if not self._banc():
            self.bouton(l, "Passerelle complète", self.ouvrir_passerelle)
        self.saisie=QLineEdit();self.saisie.setPlaceholderText("Commande de carrière : port, journal, poser cloison 5,5…")
        self.saisie.setAccessibleName("Commande de carrière")
        self.saisie.returnPressed.connect(self.executer_saisie)
        rang = QHBoxLayout()
        l.addLayout(rang)
        rang.addWidget(self.saisie, 1)
        self.bouton(rang,"Exécuter",self.executer_saisie)
        self.reponse_commande=QPlainTextEdit();self.reponse_commande.setReadOnly(True);self.reponse_commande.setMaximumHeight(140)
        self.reponse_commande.setAccessibleName("Réponse du bord")
        self.reponse_commande.textChanged.connect(lambda: self.reponse_commande.setVisible(not self.reponse_commande.document().isEmpty()))
        self.reponse_commande.hide()
        l.addWidget(self.reponse_commande)

        l = self.groupe("Port et administration")
        for gauche, droite in (
            (("Départ délégué" if not self._banc() else "Vol libre", self.partie.liberer), ("Accoster", self.partie.accoster)),
            (("Réparer à quai", lambda: self.partie.reparer_a_quai()), ("Passer un jour à quai", lambda: self.partie.passer_a_quai(1))),
            (("Technologies et travaux", self.technologies), ("Nommer / relever un officier", self.nommer_officier)),
            (("Promotion au mérite", lambda: self.partie.promouvoir(True)), ("Promotion par influence", lambda: self.partie.promouvoir(False))),
        ):
            rang = QHBoxLayout()
            l.addLayout(rang)
            for titre, action in (gauche, droite):
                self.bouton(rang, titre, action)

    def lire_commande(self,ligne):
        commande=getattr(self.partie,"commande",None)
        if not commande:
            raise ValueError("Cette vue ne tient pas la carrière.")
        self.reponse_commande.setPlainText(commande(ligne) or "")
        self.synchroniser();self.actualiser();self.toile.update()

    def executer_saisie(self):
        ligne=self.saisie.text().strip()
        if ligne:
            self.lire_commande(ligne)

    def technologies(self):
        self.horloge.stop()
        d=QDialog(self);d.setWindowTitle("Technologies · acquisition, recherche et installation");d.resize(950,620)
        l=QVBoxLayout(d);choix=QComboBox();l.addWidget(choix)
        texte=QPlainTextEdit();texte.setReadOnly(True);l.addWidget(texte,1)
        personnes=QComboBox()
        for n in self.partie.profils:
            if n in self.sim.vies:personnes.addItem(n,n)
        l.addWidget(QLabel("Équipier chargé du travail"));l.addWidget(personnes)
        def charger():
            ancien=choix.currentData();choix.blockSignals(True);choix.clear()
            for f in self.partie.technologies_visibles():
                choix.addItem(f["nom"]+" · "+f["domaine"]+(" · installé" if f["installee"] else " · en vente" if f["vente"] else ""),f["id"])
            i=choix.findData(ancien)
            if i>=0:choix.setCurrentIndex(i)
            choix.blockSignals(False);detail()
        def detail(*_):
            k=choix.currentData()
            f=next((x for x in self.partie.technologies_visibles() if x["id"]==k),None)
            if not f:texte.setPlainText("Aucune technologie visible.");return
            travaux=[j for j in self.partie.installations_3d if j["id"]==k]
            etats=("inconnue","utilisée","comprise","maîtrisée")
            texte.setPlainText(f"{f['nom']}\n{f['effets']}\nSavoir : {etats[f['etat']]} · {f['installation']}\n"
                + (f"Acquisition : {f['licence']} crédits" if f["licence"] else f"Acquisition : {f['influence']} influence")
                +f"\nÉtude en file : {'oui' if f['etude'] else 'non'}"
                +"\n"+"\n".join(f"Installation : {j['nom']} · {j['reste']:.1f} h restantes" for j in travaux))
        def action(f):
            try:f();charger()
            except (ValueError,KeyError) as e:QMessageBox.warning(d,"Commande refusée",str(e))
        choix.currentIndexChanged.connect(detail)
        rang=QHBoxLayout();l.addLayout(rang)
        for nom,f in (("Acquérir",lambda:self.partie.acheter_technologie(choix.currentData())),
                      ("Étudier",lambda:self.partie.etudier_technologie(choix.currentData(),personnes.currentData())),
                      ("Installer",lambda:self.partie.installer_technologie(choix.currentData(),personnes.currentData()))):
            b=QPushButton(nom);b.clicked.connect(lambda _,f=f:action(f));rang.addWidget(b)
        b=QPushButton("Fermer");b.clicked.connect(d.accept);rang.addWidget(b);charger();d.exec()

    def rapport_monde(self):
        self.horloge.stop()
        nouvelles=self.partie.nouvelles_monde()
        texte="\n\n".join(f"{n['date']} — {n['texte']}\nSource : {n['source']} · fiabilité {n['fiabilite']}" for n in nouvelles[:40])
        d=QDialog(self);d.setWindowTitle("Rapport du monde · dépêches reçues");d.resize(800,650)
        l=QVBoxLayout(d);vue=QPlainTextEdit();vue.setReadOnly(True);vue.setPlainText(texte or "Aucune dépêche reçue.");l.addWidget(vue)
        b=QPushButton("Fermer");b.clicked.connect(d.accept);l.addWidget(b);d.exec()

    def nommer_officier(self):
        self.horloge.stop()
        postes=list(CT.POSTES)
        lib=[CT.POSTES[k]["nom"]+(" · "+self.partie.postes[k] if k in self.partie.postes else " · vacant") for k in postes]
        t,ok=QInputDialog.getItem(self,"Commandement","Poste",lib,0,False)
        if not ok:return
        noms=["Relever le titulaire"]+[n for n in self.partie.profils if n!=self.partie.capitaine and n in self.sim.vies]
        n,ok=QInputDialog.getItem(self,"Commandement","Équipier",noms,0,False)
        if ok:self.partie.nommer(postes[lib.index(t)],"" if n==noms[0] else n)

    def partie_partir(self):
        self.horloge.stop();self.partie.partir()

    def construction(self):
        l=self.groupe("Construction · étages et faces" if self._banc() else "Chantier de la carrière")
        self.face_montage=self.axe(l,"Normale intérieure de la surface")
        if not self._banc():
            self._chantier_carriere(l)
            return
        self.bouton(l,"Ajouter un étage dans le sens de la vue",self.ajouter_etage)
        self.bouton(l,"Ajouter un volume adjacent",self.ajouter_volume)
        self.bouton(l,"Fermer les faces manquantes",self.sim_enveloppe)
        self.materiau=self.liste(l,[(v["nom"],k) for k,v in CT.MATERIAUX.items()],"Matériau de construction")
        self.bouton(l,"Créer / modifier la paroi sur cette face",lambda:self.plan.ajouter_surface(self.case(),self.face(self.face_montage),self.materiau.currentData()))
        self.bouton(l,"Ouvrir un passage sur cette face",lambda:self.plan.ajouter_surface(self.case(),self.face(self.face_montage),self.materiau.currentData(),True))
        self.objet=self.liste(l,[("Fauteuil à accélération","fauteuil"),("Caisson de protection","caisson")]+
            [(f["nom"],k) for k,f in CT.TUILES.items() if f["couche"]=="equipement"])
        self.variante=self.liste(l,[(v["nom"]+f" · ×{v['prix']:.2f}",k) for k,v in VARIANTES.items()],"Mode de fixation")
        self.prix=QLabel();l.addWidget(self.prix)
        for w in (self.objet,self.variante,self.materiau):
            w.currentIndexChanged.connect(lambda _:self.afficher_prix())
        self.bouton(l,"Monter l'objet sur la face choisie",self.poser)
        self.bouton(l,"Retirer l'objet de la face choisie",self.retirer)
        self.bouton(l,"Créer un équipement par capacités JSON",self.objet_personnalise)
        self.bouton(l,"Activer / désactiver la machine de cette face",self.activer_machine)

    def _chantier_carriere(self,l):
        avis=QLabel("Le chantier de la carrière se commande ici, sans dessiner le volume. Exemple : poser cloison 5,5")
        avis.setWordWrap(True);l.addWidget(avis)
        self.chantier_saisie=QLineEdit();self.chantier_saisie.setPlaceholderText("poser TUILE X,Y [matériau], retirer X,Y, reparer, finir")
        self.chantier_saisie.returnPressed.connect(self.executer_chantier)
        l.addWidget(self.chantier_saisie)
        self.bouton(l,"Exécuter l'ordre de chantier",self.executer_chantier)
        self.bouton(l,"Réparer le vaisseau",lambda:self.lire_commande("reparer"))
        self.bouton(l,"Finir les travaux",lambda:self.lire_commande("finir"))
        self.bouton(l,"Aménagements",lambda:self.lire_commande("amenagements"))

    def executer_chantier(self):
        ligne=self.chantier_saisie.text().strip()
        if ligne:
            self.lire_commande(ligne)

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
        masse*= VARIANTES[variante].get("masse",{"pont":1.,"arrime":1.15,"renforce":1.35,"haute_g":1.7}.get(variante,1.))
        return Objet(nom,self.face(self.face_montage),prix,variante,k,masse,materiau=materiau)

    def afficher_prix(self):
        if not hasattr(self,"prix"):
            return
        try:
            o=self.fiche_objet();self.prix.setText(f"Devis : {o.prix:,.1f} crédits · {o.masse:,.0f} kg".replace(","," "))
        except ValueError as e:self.prix.setText(str(e))

    def masse_change(self,avant,position=None):
        # La masse appartient à Simulation3D, pas au client graphique.
        self.synchroniser()

    def sim_enveloppe(self):
        self._refuser_banc("Le chantier")
        self.sim.fermer_enveloppe()

    def objet_personnalise(self):
        self._refuser_banc("Le chantier")
        texte,ok=QInputDialog.getMultiLineText(self,"Équipement déclaratif","Nom, masse en kg, prix et capacités JSON", 
            '{"nom":"Distributeur","masse":20,"prix":50,"capacites":{"services":{"soif":1},"energie":-1}}')
        if not ok:return
        d=json.loads(texte);caps=valider(d["capacites"])
        nom=str(d["nom"]).strip()
        if not nom:raise ValueError("Nom vide")
        o=Objet(nom,self.face(self.face_montage),float(d["prix"]),self.variante.currentData(),
                "personnalise",float(d["masse"]),materiau=self.materiau.currentData(),capacites=caps)
        self.sim.poser(self.case(),o)

    def activer_machine(self):
        self._refuser_banc("L'activation d'une machine")
        c=self.case();n=self.face(self.face_montage)
        o=next((x for x in self.plan.cases[c].objets if x.face==n),None)
        if not o:raise ValueError("Aucune machine sur cette face")
        o.actif=not o.actif

    def ajouter_etage(self):
        self._refuser_banc("Le chantier")
        t=self.toile;a=self.plan.masse_ajoutee
        avant=PA.masse_structure_kg(self.plan)
        t.niveau=self.plan.ajouter_niveau(t.axe,t.niveau,t.sens)
        self.plan.masse_ajoutee+=PA.masse_structure_kg(self.plan)-avant
        masses=PA.masses_volume(self.plan)
        lot=[(self.plan.position(c),masses[c]) for c,cell in self.plan.cases.items() if c[t.axe]==t.niveau]
        total=sum(m for _,m in lot) or 1
        pos=tuple(sum(p[i]*m for p,m in lot)/total for i in range(3))
        t.selectionnee=None;t.mode="coupe";self.masse_change(a,pos)

    def ajouter_volume(self):
        self._refuser_banc("Le chantier")
        c=self.case();d=self.face(self.face_montage);q=add(c,d)
        if q in self.plan.cases: raise ValueError("Ce volume est déjà occupé")
        mat=self.materiau.currentData()
        a=self.plan.masse_ajoutee
        avant=PA.masse_structure_kg(self.plan)
        self.plan.cases[q]=Cellule(materiau=mat,surfaces=[Surface(mul(d,-1),mat,sorte="coque")])
        PA.marquer(self.plan)
        self.plan.masse_ajoutee+=PA.masse_structure_kg(self.plan)-avant
        self.masse_change(a,self.plan.position(q))
        self.toile.selectionnee=q;self.toile.niveau=q[self.toile.axe]

    def poser(self):
        self._refuser_banc("Le chantier")
        a=self.plan.masse_ajoutee
        c=self.sim.poser(self.case(),self.fiche_objet());self.toile.selectionnee=c;self.masse_change(a)

    def retirer(self):
        self._refuser_banc("Le chantier")
        c=self.case();cell=self.plan.cases[c];n=self.face(self.face_montage)
        o=next((x for x in cell.objets if x.face==n),None)
        if not o:raise ValueError("Pas d'objet sur cette face")
        if any(g.case==c and g.protection==o.type for g in self.plan.gens.values()):
            raise ValueError("Protection occupée")
        a=self.plan.masse_ajoutee
        cell.objets.remove(o); self.plan.budget+=o.prix; self.plan.masse_ajoutee-=o.masse
        if cell.type=="exterieur" and not cell.objets:del self.plan.cases[c];self.toile.selectionnee=None
        self.masse_change(a)

    def equipage(self):
        l=self.groupe("Équipage · déplacements et appuis")
        self.personne=self.liste(l,[(n,n) for n in self.plan.gens if self._banc() or n not in getattr(self.sim,"dependants",{})],"Membre d’équipage")
        self.bouton(l,"Ordonner le déplacement",self.deplacer)
        self.bouton(l,"Annuler l’ordre",self.annuler_ordre)
        self.bouton(l,"Orienter les pieds sur la face choisie",lambda:self.equiper_personne("orienter",face=self.face(self.face_montage)))
        if self._banc():
            self.bouton(l,"Activer / retirer les bottes",self.bottes)
        else:
            r=QHBoxLayout();l.addLayout(r)
            self.bouton(r,"Mettre les bottes",lambda:self.equiper_personne("bottes",porter=True))
            self.bouton(r,"Retirer les bottes",lambda:self.equiper_personne("bottes",porter=False))
        r=QHBoxLayout();l.addLayout(r)
        self.bouton(r,"S'attacher au fauteuil",lambda:self.equiper_personne("attacher",protection="fauteuil"))
        self.bouton(r,"Entrer dans le caisson",lambda:self.equiper_personne("attacher",protection="caisson"))
        self.bouton(r,"Se détacher",lambda:self.equiper_personne("attacher",protection=""))
        self.portrait_personne=QLabel();l.addWidget(self.portrait_personne)
        self.info_personne=QLabel();self.info_personne.setWordWrap(True);l.addWidget(self.info_personne)
        self.personne.currentIndexChanged.connect(lambda _:self.actualiser())
        self.bouton(l,"Dossier de service",self.dossier_personne)
        self.bouton(l,"Soigner l’équipier sélectionné",self.soigner_personne)
        self.bouton(l,"Donner / libérer un lit",self.lit_personne)

    def equiper_personne(self,action,**donnees):
        nom=self.personne.currentData()
        if not self._banc():
            return self.partie.agir({"type": "homme", "action": "ordonner", "nom": nom,
                                     "ordre": {"quoi": "equipement", "action": action, **donnees}})
        if action=="attacher":return self.plan.attacher(nom,donnees["protection"])
        if action=="orienter":return self.plan.orienter(nom,donnees["face"],self.prevision())
        return self.bottes()

    def soigner_personne(self):
        patient=self.personne.currentData()
        medecin=self.partie.c.postes.get("medecin") or self.partie.capitaine
        if medecin==patient:
            medecin=next((n for n in self.partie.c.equipage if n!=patient),self.partie.capitaine)
        self.partie.soigner(medecin,patient)

    def lit_personne(self):
        nom=self.personne.currentData()
        soin=(self.partie.c.vie.get("quarts") or {}).get("gens",{}).get(nom,{}).get("soin") or {}
        self.partie.aliter(nom,soin.get("ou")!="lit")

    def dossier_personne(self):
        n=self.personne.currentData();d=self.partie.dossier(n)
        lignes=[f"{k.capitalize()} : {v}" for k,v in d.items()]
        QMessageBox.information(self,"Dossier de service","\n".join(lignes))

    def repas(self):
        l=self.groupe("Intendance · repas et nutrition")
        self.info_repas=QLabel();self.info_repas.setWordWrap(True);l.addWidget(self.info_repas)
        self.bouton(l,"Repas collectifs (créneaux)",lambda:self.regler_repas("collectif"))
        self.bouton(l,"Repas personnels (à la demande)",lambda:self.regler_repas("personnel"))
        self.creneau=self.liste(l,[(x,x) for x in ("matin","midi","soir")],"Créneau de repas")
        self.bouton(l,"Ouvrir / fermer ce créneau",self.ouvrir_repas)
        self.bouton(l,"Examiner l’équipier sélectionné",self.diagnostic)
        self.bouton(l,"Prescrire un complément",self.prescription)

    def diagnostic(self):
        self._refuser_banc("L'examen nutritionnel")
        self.soigner_personne()
        QMessageBox.information(self,"Examen nutritionnel","Demande confiée au soignant. Demandez ensuite son rapport au pupitre Infirmerie.")

    def prescription(self):
        self._refuser_banc("La prescription")
        n=self.personne.currentData();d=(MB.vue_bord(self.partie.c) or {}).get("nutrition",{}).get(n,{})
        if not d:raise ValueError("Aucune carence diagnostiquée")
        ids=list(d);lib=[d[k]["nom"] for k in ids]
        t,ok=QInputDialog.getItem(self,"Prescription","Nutriment",lib,0,False)
        if not ok:return
        j,ok=QInputDialog.getInt(self,"Prescription","Jours de traitement",7,1,180)
        if ok:RP.prescrire(self.partie.c,n,ids[lib.index(t)],self.partie.c.jour-1,jours=j)

    def deplacer(self):
        deplacer=getattr(self.partie,"deplacer",None)
        if deplacer:deplacer(self.personne.currentData(),self.case())
        else:self.sim.ordonner(self.personne.currentData(),self.case())

    def annuler_ordre(self):
        if not self._banc():
            Q.annuler(self.partie.c,self.personne.currentData())
            return
        self.sim.vies[self.personne.currentData()].ordre=None

    def regler_repas(self,mode):
        regler=getattr(self.partie,"regler_repas",None)
        if regler:regler(mode)
        else:self.sim.regler_repas(mode)

    def ouvrir_repas(self):
        creneau=self.creneau.currentData()
        ouvrir=getattr(self.partie,"ouvrir_repas",None)
        if ouvrir:
            ouvrir(creneau, creneau not in RP.creneaux(self.partie.c))
            return
        self.sim.ouvrir_repas(creneau, creneau in self.sim.repas_fermes)

    def bottes(self):
        basculer=getattr(self.partie,"basculer_bottes",None)
        if basculer:
            nom=self.personne.currentData() if hasattr(self,"personne") else None
            basculer(nom)
            return
        g=self.plan.gens[self.personne.currentData()];g.bottes=not g.bottes

    def propulsion(self):
        l=self.groupe("Vol · poussée, tuyères et rétrofusées")
        self.moteur=self.liste(l,[],"Moteur installé")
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
        self.axe_auto=self.axe(l,"Axe de poussée souhaité")
        self.g_auto=self.nombre(l,"Accélération cible (g)",.05,0,12,3)
        self.axe_rot=self.axe(l,"Axe de rotation souhaité")
        self.omega_auto=self.nombre(l,"Rotation cible (rad/s)",0,0,.2,3)
        self.bouton(l,"Appliquer le pilotage automatique 6D",self.pilotage_auto)
        self.force_axe=self.axe(l,"Direction de force de la nouvelle tuyère")
        self.force=self.nombre(l,"Poussée (kN)",20,.001,100000,3)
        self.angle_max=self.nombre(l,"Débattement maximal (°)",0,0,90,1)
        self.ejection=self.nombre(l,"Éjection (km/s)",3,.001,100000,3)
        self.carburant=self.liste(l,[(k,k) for k in sorted(self.vol.ergols)]+[("Gaz d'essai","essai")])
        self.bouton(l,"Monter un propulseur / une rétrofusée (essai)",self.ajouter_moteur)
        self.bouton(l,"Livraison d’ergols (essai)",self.ajouter_ergols)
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
        p=self.vol.propulseurs[i];gaz,d=self.sim.commandes.get(p.source,(p.gaz,p.direction));self.gaz.setValue(gaz*100)
        dev=math.degrees(math.acos(max(-1,min(1,dot(p.axe,d)))))
        self.deviation.setValue(dev)
        a,b=self.base_tuyere(p.axe)
        self.azimut.setValue(math.degrees(math.atan2(dot(d,b),dot(d,a))) if dev>1e-6 else 0)
        self.limite.setText(f"{p.poussee/1000:g} kN · débattement {p.angle:g}° · ergol {p.carburant}")

    @staticmethod
    def base_tuyere(axe):
        ref=(0,0,1) if abs(axe[2])<.9 else (0,1,0)
        a=unit(cross(axe,ref));return a,cross(axe,a)

    def regler_moteur(self):
        self._refuser_banc("Le pilotage tuyère par tuyère")
        i=self.moteur.currentData()
        if i is None:raise ValueError("Aucun propulseur")
        p=self.vol.propulseurs[i];a,b=self.base_tuyere(p.axe)
        d=math.radians(self.deviation.value());z=math.radians(self.azimut.value())
        direction=add(mul(p.axe,math.cos(d)),mul(add(mul(a,math.cos(z)),mul(b,math.sin(z))),math.sin(d)))
        if self.gaz.value() and not self.plan.jet_libre(p.position,direction):
            raise ValueError("Jet obstrué par la structure : orientation impossible")
        if self.partie.mission:self.partie.mission["auto"]=False
        self.sim.manuel(p.source,self.gaz.value()/100,direction);self.lire_moteur()

    def couper(self):
        self._refuser_banc("La coupure des moteurs")
        if self.partie.mission:self.partie.mission["auto"]=False
        self.sim.arreter();self.lire_moteur()

    def un_g(self):
        self._refuser_banc("La consigne de poussée")
        if self.partie.mission:self.partie.mission["auto"]=False
        self.sim.tenir(mul(self.plan.axe,G),ZERO)

    def pilotage_auto(self):
        self._refuser_banc("Le pilotage automatique du banc")
        if self.partie.mission:self.partie.mission["auto"]=False
        self.sim.tenir(mul(self.face(self.axe_auto),self.g_auto.value()*G),mul(self.face(self.axe_rot),self.omega_auto.value()))

    def ajouter_moteur(self):
        self._refuser_banc("Le montage d'une tuyère d'essai")
        c=self.case();k=self.carburant.currentData()
        axe=self.face(self.force_axe)
        cout=100+5*self.force.value()+2*self.angle_max.value()
        masse=50+2*self.force.value()
        caps={"lieu":"exterieur","vide":True,"poussee":self.force.value(),"angle":self.angle_max.value(),
              "ejection":self.ejection.value(),"carburant":k,"axe":list(axe)}
        o=Objet("Tuyère 3D",axe,cout,"arrime","propulseur_essai",masse,capacites=caps)
        if QMessageBox.question(self,"Nouvelle tuyère",f"Coût {o.prix:.1f} crédits ; masse {masse:.0f} kg. Confirmer ?")!=QMessageBox.StandardButton.Yes:return
        self.toile.selectionnee=self.sim.poser(c,o);self.synchroniser()

    def ajouter_ergols(self):
        self._refuser_banc("La livraison d'ergols d'essai")
        k=self.carburant.currentData()
        n,ok=QInputDialog.getDouble(self,"Ergols du banc d'essai","Masse ajoutée (kg), non prélevée sur la carrière",1000,0,1e9,1)
        if ok:self.vol.ergols[k]=self.vol.ergols.get(k,0)+n;self.vol.inertie=masse_inertie(self.plan,self.vol.masse)

    def prevision(self):
        return self.sim.prevision(self.sim._consignes())

    def avancer(self):
        self.avancer_de(self.pas.value())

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
        self._refuser_banc("Le tambour d'essai")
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
        self.bouton(l,"Retirer le champ extérieur (projet local)",self.retirer_champ)
        self.info_orbite=QLabel();self.info_orbite.setWordWrap(True);l.addWidget(self.info_orbite)

    def retirer_champ(self):
        if self.partie.repere=="solaire":raise ValueError("Le champ solaire fait partie de la navigation active")
        self.vol.champ=None

    def orbite_circulaire(self):
        if self.partie.mission:raise ValueError("Impossible de réinitialiser une orbite pendant une mission")
        if self.partie.repere=="solaire":raise ValueError("L’orbite d’essai est réservée aux projets locaux, pas à une carrière héliocentrique")
        mu,r=self.corps.currentData()
        self.couper()
        self.vol.orbite_circulaire(ChampCentral(mu,r),r+self.altitude.value()*1000,self.face(self.normal_orbite))

    def actualiser(self):
        if not hasattr(self,"info_vol"):return
        if not self._banc():
            return self._actualiser_carriere()
        t=self.toile; c=t.selectionnee
        from chantier import branle_bas as BR
        t.eclairage_alerte = not self._banc() and bool(BR.etat(self.partie.c))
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
        hors=bool(g and self.toile.connus is not None and g.nom not in self.toile.connus)
        if g:
            profil=self.partie.profils.get(g.nom,{})
            vie=self.sim.vies.get(g.nom)
            im=portrait(g.nom,profil.get("specialite",""),chef=g.nom==self.partie.capitaine,blesse=bool(vie and vie.sante<.6) and not hors)
            self.portrait_personne.setPixmap(QPixmap.fromImage(im).scaled(60,80,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.FastTransformation))
        else:self.portrait_personne.clear()
        if g and hors:
            dernier=((self.savoir or {}).get("gens") or {}).get(g.nom) or {}
            self.info_personne.setText(f"{g.nom} · hors de vue · dernière image {dernier.get('case','inconnue')}")
        else:
            self.info_personne.setText(f"{g.nom} · case {g.case} · pieds {g.face} · bottes {'oui' if g.bottes else 'non'} · {self.plan.appui(g,self.vol)}" if g else "Aucun équipier dans la copie.")
        if hasattr(self,"info_orbite"):
            ch=self.vol.champ
            self.info_orbite.setText(f"Altitude : {(norme(sub(self.vol.position,ch.centre))-ch.rayon)/1000:,.2f} km · champ faible newtonien" if ch else "Vol en espace plat (pas de corps central).")
        vpersonne=self.sim.vies.get(self.personne.currentData())
        carriere=getattr(self.partie,"c",None)
        if vpersonne and not hors:
            if carriere is None:
                self.info_personne.setText(self.info_personne.text()+f"\n{vpersonne.tache} · santé {vpersonne.sante:.0%} · faim {vpersonne.faim:.0%} · soif {vpersonne.soif:.0%} · fatigue {vpersonne.fatigue:.0%}")
            elif g:
                signes=INF.signes(carriere,g.nom)
                self.info_personne.setText(self.info_personne.text()+"\n"+" ; ".join(s["texte"] for s in signes))
        if hasattr(self,"info_repas"):
            car={} if not g else ((MB.vue_bord(carriere) or {}).get("nutrition",{}).get(g.nom,{}) if carriere is not None else ({} if hors else self.sim.carences_connues(g.nom)))
            self.info_repas.setText(f"Mode {self.sim.mode_repas} · repas {'ouvert' if self.sim.repas_autorise() else 'fermé'} · rations {self.sim.stock('rations'):.1f}\nCréneaux fermés : {', '.join(self.sim.repas_fermes) or 'aucun'}\n"+("\n".join(f"{v['nom']} : {v['gravite']}/100" for v in car.values()) or "Aucune carence communiquée pour la sélection."))
        if self._banc():
            if c in self.sim.gaz:
                self.info.setText(self.info.text()+f"\nPression {self.sim.p(c)/1000:.1f} kPa · O₂ {self.sim.o2(c)/1000:.1f} kPa")
            if c in self.plan.cases:
                self.info.setText(self.info.text()+"\n"+"\n".join(f"{m.objet.nom} : {m.motif}, {m.service:.0%}" for m in self.sim.machines.values() if m.case==c))
            e=self.sim.reseau
            self.info_sim.setText(f"Temps propre {self.vol.propre:.0f} s · {len(self.sim.zones)} zones · {sum(self.sim.fuites.values())} fuites\n"
                f"Énergie {e['servie']:.1f}/{e['demande']:.1f} · production {e['production']:.1f} · chaleur {self.sim.chaleur:.1f}\n"
                +" · ".join(f"{k} {v:.1f}" for k,v in sorted(self.sim.stocks.items()))+"\n"+"\n".join(self.sim.alertes[:7]))
            journal="\n".join(f"{j['temps']:.0f} s — {j['texte']}" for j in self.sim.journal[-30:])
        else:
            from chantier import cameras as CAM
            rapporte = CAM.rapport_bord(self.partie.c, "machines")
            self.info.setText(self.info.text()+"\nPlan du bord ; pression et rendement non certifiés par cette vue.")
            self.info_sim.setText(rapporte["rapport"] +
                (f"\nSource : {rapporte['source']} · reçu à {rapporte['date']:.0f} s" if rapporte["source"] else ""))
            # Ne pas substituer le journal omniscient du solveur au compte rendu.
            journal = "\n".join(f"{o['date']:.0f} s · {o['case']} : " +
                ("feu observé" if o["feu"] else "pas de feu observé") +
                (", élément visiblement dégradé" if o["degrade"] else "")
                for o in rapporte.get("observations", ()))
        self.journal_sim.setVisible(bool(journal))
        if self.journal_sim.toPlainText()!=journal:
            self.journal_sim.setPlainText(journal)
            self.journal_sim.verticalScrollBar().setValue(self.journal_sim.verticalScrollBar().maximum())
        m=self.partie.mission;offre=m["contenu"] if m else self.partie.offre()
        texte=f"{self.partie.grade} {self.partie.capitaine} · {self.partie.lieu}\nJour monde {self.partie.jour_monde:.2f} · service {self.partie.service} · éclats {self.partie.eclats}\n"+" · ".join(f"{k} {v:+g}" for k,v in self.partie.relations.items())+"\n"
        choix=[]
        if offre:
            texte+=offre["titre"]+" → "+offre["vers"]+"\n"+offre.get("ordre","")
            if m:
                reste=self.partie.distance()
                if reste is None:
                    jours=getattr(self.partie,"jours_restants",lambda:0)()
                    texte+=f"\nTrajet restant : {jours} jour(s) de carrière · {m['phase']}"
                else:
                    texte+=f"\nDistance restante : {reste/1000:,.0f} km · {m['phase']} · navigation {'auto' if m['auto'] else 'manuelle'}"
                if m["phase"]=="decision":
                    etape=offre["etapes"][m["etape"]];texte+="\n"+etape["texte"]
                    choix=[(x["texte"]+(f" [refus : {refus}]" if (refus:=self.partie.refus_choix(i)) else ""),i) for i,x in enumerate(etape["choix"])]
                if m.get("attente",0)>0:texte+=f"\nRetard restant : {m['attente']/86400:.2f} jours propres."
        self.info_mission.setText(texte)
        self.titre_mission.setText(offre.get("titre", "") if offre else "")
        self.route_mission.setText(offre.get("vers", "") if offre else "")
        self.decision_mission.setVisible(bool(choix))
        self.depart_mission.setVisible(not m)
        if choix!=self._signature_choix:
            self._signature_choix=choix;self.choix_mission.clear()
            for lib,k in choix:self.choix_mission.addItem(lib,k)
        self.afficher_prix()
        if hasattr(self,"panneau_medical"):
            self.panneau_medical.actualiser()
        if hasattr(self,"panneau_services"):
            self.partie.actualiser_commandement()
            self.panneau_services.actualiser()
            b=self.partie.combat
            d=b.tableau() if b else None
            local={}
            if not self._banc():
                from chantier import alentours as AL
                from chantier import branle_bas as BR
                local=AL.vue(self.partie.c,AL.heure(self.partie.c)) if not b and (self.vue_tactique or self.onglets.currentIndex()==1) else {}
                contacts=local.get("contacts",[])
                ancien=self.contact_local.currentData();self.contact_local.clear()
                for x in contacts:self.contact_local.addItem(f"{x['nom']} · {x['distance']:,} km · {x['avis']}",x["id"])
                i=self.contact_local.findData(ancien)
                if i>=0:self.contact_local.setCurrentIndex(i)
                self.b_tir_local.setEnabled(not b and not self.partie.c.etape() and bool(self.partie.c.mission) and any(x['a_vue'] for x in contacts))
                self.info_alentours.setText(BR.ecran(self.partie.c)+f"\n{len(contacts)} contact(s) affichés hors engagement.")
                jeu=self.partie.jeu
                if jeu.a and jeu.fil:
                    e=jeu.etat();self.reponse_commande.setPlainText("\n".join(e.get("console",())[-8:])+"\n"+str(e.get("scene",{}).get("invite","")))
            self.toile_tactique.donnees=d or local;self.toile_tactique.setVisible(self.vue_tactique or (self._banc() and bool(b)));self.toile_tactique.update()
            self.panneau_tactique.actualiser(d)
            self.panneau_drones.actualiser()
            if b is not self._combat_affiche:
                self._combat_affiche=b
                if b and self._banc():self.onglets.setCurrentIndex(1)

    def preparer_passerelle(self, onglet=0):
        """Les vrais panneaux Qt du contrôleur courant, pas une autre partie."""
        if self._banc():
            raise ValueError("Un banc n'a pas de carrière à administrer.")
        from .desktop import Fenetre
        vitesse = self.vitesse_sim.currentData() if self.horloge.isActive() else 0
        self.horloge.stop()
        dialogue = QDialog(self)
        dialogue.setWindowTitle("Passerelle complète · même carrière")
        dialogue.resize(1450, 900)
        layout = QVBoxLayout(dialogue)
        fenetre = Fenetre(jeu=self.partie.jeu, parent=dialogue)
        fenetre.setWindowFlags(Qt.WindowType.Widget)
        fenetre.b_3d.hide()  # pas d'empilement récursif des mêmes vues
        layout.addWidget(fenetre)
        fenetre.onglets.setCurrentIndex(onglet)
        fenetre.horloge.setInterval(self.horloge.interval())
        fenetre.regler(vitesse)

        def restituer_horloge(_):
            fenetre.horloge.stop()
            self.regler_horloge(fenetre.vitesse)

        dialogue.finished.connect(restituer_horloge)
        return dialogue, fenetre

    def regler_horloge(self, vitesse):
        if not vitesse:
            self.horloge.stop()
            return
        indice = self.vitesse_sim.findData(vitesse)
        if indice < 0:
            self.vitesse_sim.addItem(f"{vitesse} secondes / pas", vitesse)
            indice = self.vitesse_sim.count() - 1
        self.vitesse_sim.setCurrentIndex(indice)
        self.horloge.start()

    def _arreter_horloge(self, _):
        self.vitesse_fermeture = self.vitesse_sim.currentData() if self.horloge.isActive() else 0
        self.horloge.stop()

    def ouvrir_passerelle(self):
        dialogue, fenetre = self.preparer_passerelle()
        try:
            dialogue.exec()
        finally:
            fenetre.horloge.stop()
            dialogue.deleteLater()
            self.synchroniser()
            self.actualiser()
            self.toile.update()

    def _actualiser_carriere(self):
        """La présentation 3D consomme la même réponse que web et Qt 2D."""
        from .lecture_bord import lecture_carriere
        from chantier import alentours as AL, branle_bas as BR
        jeu = self.partie.jeu
        etat = jeu.etat()
        self.etat_public = etat
        t = self.toile
        t.eclairage_alerte = bool(BR.etat(self.partie.c))
        t.personnes_publiques = {p["nom"]: p for p in etat.get("gens", ())}
        lecture = lecture_carriere(etat, self.personne.currentData())
        a, b = t.limites()
        self.info.setText(f"Plan installé · {len(self.plan.cases)} volumes · {len(self.partie.profils)} personnes au rôle\n"
                          f"{NOMS_AXES[t.angle]} : niveaux {a} à {b}\nLes mesures proviennent des instruments et des comptes rendus reçus.")
        cell = self.plan.cases.get(t.selectionnee)
        if cell:
            self.info.setText(self.info.text() + f"\n{cell.nom} · équipements du plan : " + ", ".join(o.nom for o in cell.objets))
        self.info_vol.setText(lecture["navigation"])
        self.info_orbite.setText("Consulter la carte et les relevés de navigation reçus.")
        self.info_personne.setText(lecture["personne"])
        personne = lecture["personne_vue"]
        if personne:
            im = portrait(personne["nom"], personne.get("specialite", ""), chef=personne["nom"]==self.partie.capitaine,
                          blesse=bool(personne.get("signes")) and not personne.get("vu"))
            self.portrait_personne.setPixmap(QPixmap.fromImage(im).scaled(60,80,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.FastTransformation))
        else:
            self.portrait_personne.clear()
        self.info_repas.setText(lecture["intendance"])
        self.info_sim.setText(lecture["machines"])
        self.journal_sim.setVisible(bool(lecture["journal"]))
        self.journal_sim.setPlainText(lecture["journal"])
        m = etat.get("mission") or etat.get("port", {}).get("attend") or {}
        commandement = f"{self.partie.grade} {self.partie.capitaine}" if etat.get("commandement_disponible", True) else "Commandement indisponible"
        minutes = etat["minute"]
        if etat.get("vaisseau"):
            self.nom_bord.setText(etat["vaisseau"])
        trajet = etat.get("mission")
        lieu = f"{trajet['de']} → {trajet['vers']}" if etat.get("en_route") and trajet else etat["lieu"]
        self.situation_bord.setText(f"{commandement} · {lieu} · Jour {etat['jour']}, {minutes//60:02d} h {minutes%60:02d}")
        self.titre_mission.setText(m.get("titre", "Mission"))
        texte = m.get("ordre", "")
        route = f"{m.get('de', etat['lieu'])} → {m['vers']}" if m.get("vers") else ""
        phase = m.get("phase") if trajet else "À quai" if route else ""
        self.route_mission.setText(" · ".join(info for info in (route, phase) if info))
        obstacles = etat.get("port", {}).get("obstacles", ())
        if obstacles:
            texte += "\n" + " ".join(obstacles)
        decision = lecture["decision"]
        choix = []
        if decision:
            texte += "\n" + decision["texte"]
            # Les options conditionnelles ont déjà été filtrées par Carriere.choix.
            choix = [(x["texte"] + (f" [refus : {x['obstacle']}]" if x.get("obstacle") else ""), x["n"]-1)
                     for x in decision["choix"]]
        if etat.get("scene"):
            texte += "\nUn interlocuteur attend : ouvrir la Passerelle complète pour la scène en cours."
        self.info_mission.setText(texte)
        self.decision_mission.setVisible(bool(choix))
        self.depart_mission.setVisible(bool(etat.get("port")) and not decision and not etat.get("scene"))
        self.depart_mission.setEnabled(etat.get("commandement_disponible", True) and not obstacles)
        if choix != self._signature_choix:
            self._signature_choix = choix
            self.choix_mission.clear()
            for lib, k in choix:
                self.choix_mission.addItem(lib, k)
        self.afficher_prix()
        self.partie.actualiser_commandement()
        self.panneau_services.actualiser()
        self.panneau_medical.actualiser(etat.get("medical"))
        tactique = etat.get("bataille")
        local = AL.vue(self.partie.c, AL.heure(self.partie.c)) if not tactique and (self.vue_tactique or self.onglets.currentIndex()==1) else {}
        contacts = local.get("contacts", [])
        ancien = self.contact_local.currentData()
        self.contact_local.clear()
        for x in contacts:
            self.contact_local.addItem(f"{x['nom']} · {x['distance']:,} km · {x['avis']}", x["id"])
        i = self.contact_local.findData(ancien)
        if i >= 0:
            self.contact_local.setCurrentIndex(i)
        self.b_tir_local.setEnabled(not tactique and not decision and bool(self.partie.c.mission) and any(x['a_vue'] for x in contacts))
        self.info_alentours.setText(BR.ecran(self.partie.c)+f"\n{len(contacts)} contact(s) connus.")
        self.toile_tactique.donnees = tactique or local
        self.toile_tactique.setVisible(self.vue_tactique)
        self.toile_tactique.update()
        self.panneau_tactique.actualiser(tactique)
        self.panneau_drones.actualiser()

    def sauver(self):
        self.horloge.stop()
        f,_=QFileDialog.getSaveFileName(self,"Sauvegarder le banc" if self._banc() else "Sauvegarder la carrière commune",self.partie.fichier or ("banc-3d.json" if self._banc() else "partie.json"),"Partie JSON (*.json)")
        if not f:return
        try:
            self.partie.sauver(f)
        except (OSError,ValueError) as e:
            QMessageBox.warning(self,"Sauvegarde impossible",f"{e}\nLa sauvegarde précédente est intacte.")
    def ouvrir(self):
        self.horloge.stop()
        f,_=QFileDialog.getOpenFileName(self,"Reprendre une carrière — même fichier que les autres clients","","Partie JSON (*.json)")
        if not f:return
        try:
            if isinstance(self.partie,PartieHybride) and self.partie.jeu is not None:
                self.partie.agir({"type":"partie","faire":"reprendre","fichier":f})
                self.partie.fichier=f
            else:
                self.partie=PartieHybride.charger(f);self.partie.raccorder()
        except ValueError as e:
            QMessageBox.warning(self,"Sauvegarde refusée",str(e))
            return
        self.synchroniser()
        self.toile.selectionnee=None
        self.toile.niveau=self.plan.bornes()[self.toile.axe][0]
        self.personne.blockSignals(True);self.personne.clear()
        for nom in self.plan.gens:
            if self._banc() or nom not in getattr(self.sim,"dependants",{}):self.personne.addItem(nom,nom)
        self.personne.blockSignals(False)
        self.carburant.clear()
        for k in sorted(set(self.vol.ergols)|{"essai"}):self.carburant.addItem(k,k)
        self.liste_moteurs()


def main(argv=None):
    p=argparse.ArgumentParser(description="Le Vaisseau — moteur 3D natif")
    p.add_argument("fichier",nargs="?",help="partie JSON")
    p.add_argument("--graine", default="parole", help="la partie que l'on commence ; sans elle : parole")
    o=p.parse_args(argv)
    app=QApplication.instance() or QApplication([sys.argv[0]])
    app.setApplicationName("Le Vaisseau 3D");app.setStyle("Fusion")
    try:
        if o.fichier:
            partie=PartieHybride.charger(o.fichier)
        else:
            partie=PartieHybride.nouvelle(o.graine)
    except (OSError,ValueError,KeyError,TypeError) as e:
        p.error(str(e))
    f=Atelier3D(partie.sim.plan,partie.sim.vol,partie=partie)
    f.toile.cadrer_interieur()
    f.show()
    return app.exec()


if __name__=="__main__":
    sys.exit(main())
