"""Pupitres du commandant et flotte ; affichage de la seule situation connue."""
from math import hypot
from PySide6.QtCore import Qt,QPointF,QRectF
from PySide6.QtGui import QPainter,QColor,QPen,QPolygonF
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QGroupBox,QInputDialog,QFileDialog,QSpinBox
from pathlib import Path
import json
from .commandement3d import SERVICES,MODES
from . import espace
from .identification import AMIS,CAMPS
from .melee import CONSIGNES
from objets.atelier import Plan


def remplir(w,items):
    ancien=w.currentData();sig=tuple((str(t),v) for t,v in items)
    if getattr(w,"_signature",None)==sig:return
    w._signature=sig;w.blockSignals(True);w.clear()
    for t,v in sig:w.addItem(t,v)
    i=w.findData(ancien)
    if i>=0:w.setCurrentIndex(i)
    w.blockSignals(False)


def rapport(l):
    t=QLabel();t.setWordWrap(True);l.addWidget(t);return t


class PanneauServices(QWidget):
    def __init__(self,a):
        super().__init__();self.a=a
        l=QVBoxLayout(self);l.setContentsMargins(0,0,0,0)
        g=QGroupBox("Rapports des services");l.addWidget(g);p=QVBoxLayout(g)
        self.rapports=rapport(p)
        self.service=a.liste(p,[(n,k) for k,(n,_) in SERVICES.items()],"Service destinataire")
        self.mode=a.liste(p,[(v,k) for k,v in MODES.items()],"Délégation demandée")
        a.bouton(p,"Confier ce service",lambda:a.partie.confier_service(self.service.currentData(),self.mode.currentData()))
        if hasattr(a.partie,"demander_rapport"):
            a.bouton(p,"Convoquer pour un compte rendu",lambda:a.partie.demander_rapport(self.service.currentData()))
        self.avis=a.liste(p,[],"Proposition à arbitrer");self.detail=rapport(p)
        self.avis.currentIndexChanged.connect(self.lire)
        r=QHBoxLayout();p.addLayout(r)
        a.bouton(r,"Approuver",lambda:a.partie.repondre_avis(self.avis.currentData(),True))
        a.bouton(r,"Refuser",lambda:a.partie.repondre_avis(self.avis.currentData(),False))
    def lire(self,*_):
        x=next((x for x in self.a.partie.propositions_bord if x["id"]==self.avis.currentData()),None)
        self.detail.setText(x["texte"]+"\n"+x["raison"] if x else "Aucun arbitrage demandé.")
    def actualiser(self):
        p=self.a.partie
        self.rapports.setText("\n\n".join(f"{r['nom']} — {r.get('source') or r['responsable']}\n{r['rapport']} · {MODES[r['mode']]}"
            + (f" · reçu à {r['date']:.0f} s ({r['statut']})" if r.get("date") is not None else "")
            for r in p.rapports_services().values()))
        remplir(self.avis,[(x["qui"]+" : "+x["texte"],x["id"]) for x in p.propositions_bord])
        self.lire()


class ToileTactique(QWidget):
    def __init__(self):
        super().__init__();self.donnees={};self.zoom=1.;self.setMinimumHeight(220)
    def wheelEvent(self,e):
        self.zoom=max(.25,min(8.,self.zoom*1.12**(e.angleDelta().y()/120)));self.update()
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.fillRect(self.rect(),QColor("#091522"))
        d=self.donnees
        if not d:p.end();return
        local="contacts" in d
        n={"x":0,"y":0} if local else d["nous"];f=d.get("drones",{})
        adverses=d["contacts"] if local else d["adverses"]
        points=[n,*(a for a in adverses if not a.get("fin")),*d.get("salves",[])]
        if f.get("nombre"):points.append(f)
        xmin,xmax=min(q["x"] for q in points),max(q["x"] for q in points)
        ymin,ymax=min(q["y"] for q in points),max(q["y"] for q in points)
        cx,cy=(xmin+xmax)/2,(ymin+ymax)/2
        scale=min(max(20,self.width()-110)/max(1000,xmax-xmin),max(20,self.height()-95)/max(1000,ymax-ymin))*self.zoom
        def xy(q):return QPointF(self.width()/2+(q["x"]-cx)*scale,self.height()/2-(q["y"]-cy)*scale)
        p.setPen(QPen(QColor("#263b4c"),1))
        for i in range(45,self.width(),55):p.drawLine(i,40,i,self.height()-30)
        for i in range(45,self.height(),55):p.drawLine(20,i,self.width()-20,i)
        # Ne pas cadrer ni tracer le vaisseau caché de la simulation.
        def marque(q,nom,col,forme="cercle"):
            pt=xy(q);p.setPen(QPen(QColor(col),1.6));p.setBrush(Qt.BrushStyle.NoBrush)
            if forme=="triangle":p.drawPolygon(QPolygonF([pt+QPointF(0,-7),pt+QPointF(7,6),pt+QPointF(-7,6)]))
            elif forme=="carre":p.drawRect(QRectF(pt.x()-5,pt.y()-5,10,10))
            else:p.drawEllipse(pt,5,5)
            p.drawText(pt+QPointF(10,-6),nom)
            if "vx" in q:p.drawLine(pt,pt+QPointF(q["vx"]*scale*40,-q["vy"]*scale*40))
        marque(n,"Notre bord","#82d6ce","triangle")
        for q in adverses:
            marque(q,("Contact : " if q.get("vise") else "")+q["nom"],"#7d6a66" if q.get("fin") else CAMPS.get(q["avis"],"#94a9bb"),"triangle" if q["avis"] in AMIS else "cercle" if q["avis"] in ("inconnu","neutre") else "carre")
            if q.get("flou") and not q.get("fin"):
                rr=max(8,q["flou"]*scale)
                p.setPen(QPen(QColor("#b87967"),1,Qt.PenStyle.DotLine));p.drawEllipse(xy(q),rr,rr)
        for q in d.get("convoi",[]):marque(q,q["id"],"#5b6070" if q["perdu"] else "#c9b98a")
        if f.get("nombre"):marque(f,f"{f['nombre']} drones · {f['mission']}","#d6bd82")
        for q in d.get("salves",[]):marque(q,f"{q['id']} · {q['echos']}","#8ec7ef" if q["camp"]=="nous" else CAMPS.get(q["camp"],"#f0b37b"))
        p.setPen(QColor("#dce9f5"));p.drawText(14,22,"TACTIQUE · alentours" if local else f"TACTIQUE · T+{d['t']} s")
        p.setPen(QColor("#94a9bb"));p.drawText(14,self.height()-11,f"Portée écran {self.width()/max(scale,1e-12):,.0f} km · molette : zoom")
        p.end()


class PanneauTactique(QWidget):
    def __init__(self,a):
        super().__init__();self.a=a;self.d={};l=QVBoxLayout(self)
        self.resume=rapport(l)
        self.proposition=a.liste(l,[],"Proposition tactique reçue");self.detail=rapport(l);self.proposition.currentIndexChanged.connect(self.lire)
        r=QHBoxLayout();l.addLayout(r)
        a.bouton(r,"Valider",lambda:self.ordre("valider",id=self.proposition.currentData()))
        a.bouton(r,"Refuser",lambda:self.ordre("refuser",id=self.proposition.currentData()))
        self.pupitre=a.liste(l,[],"Pupitre destinataire");self.modes=a.liste(l,[(str(v),k) for k,v in espace.choix()["modes"].items()],"Délégation du pupitre")
        a.bouton(l,"Confier le pupitre",lambda:self.ordre("confier",pupitre=self.pupitre.currentData(),mode=self.modes.currentData()))
        self.cible=a.liste(l,[],"Contact connu à désigner")
        a.bouton(l,"Désigner la cible",lambda:self.forcer("tir",{"viser":self.cible.currentData()}))
        a.bouton(l,"Lui demander qui il est",lambda:self.forcer("electronique",{"interroger":self.cible.currentData()}))
        a.bouton(l,"Ouvrir ou fermer la liaison avec l'escorte",lambda:self.forcer("electronique",{"liee":not self.b().liee}))
        self.consigne=a.liste(l,[(v["nom"],k) for k,v in CONSIGNES.items()],"Consigne de l’escorte")
        a.bouton(l,"Consigne à l'escorte",lambda:self.forcer("electronique",{"consigne":self.consigne.currentData()}))
        self.cap=a.liste(l,[(v["nom"],k) for k,v in espace.choix()["caps"].items()],"Manœuvre demandée")
        self.poussee=QSpinBox();self.poussee.setRange(0,120);self.poussee.setValue(50);self.poussee.setSuffix(" % poussée");l.addWidget(self.poussee)
        a.bouton(l,"Ordonner la manœuvre",lambda:self.forcer("manoeuvre",{"mode":self.cap.currentData(),"poussee":self.poussee.value()}))
        self.charge=a.liste(l,[],"Munition à engager");self.regime=a.liste(l,[(v["nom"],k) for k,v in espace.choix()["regimes"].items()],"Régime de tir")
        a.bouton(l,"Autoriser une salve",lambda:self.forcer("tir",{"charge":{self.charge.currentData():1},"regime":self.regime.currentData()}))
        a.bouton(l,"Allumer les salves froides",lambda:self.forcer("tir",{"allumer":True}))
        self.drone=a.liste(l,[(v,k) for k,v in espace.choix()["drones"].items()],"Mission confiée aux drones")
        a.bouton(l,"Mission des drones",lambda:self.forcer("drones",{"drones":self.drone.currentData()}))
        self.rapport=rapport(l)
        self.fin=a.bouton(l,"Clore le combat / reprendre la route",self.terminer)
        self.rappel=a.bouton(l,"Poursuivre la récupération (+60 s)",lambda:a.avancer_de(60))
    def b(self):
        if not self.a.partie.combat:raise ValueError("Aucun combat actif")
        return self.a.partie.combat
    def ordre(self,action,**d):
        if getattr(self.a.partie,"jeu",None) is not None:
            return self.a.partie.agir({"type":"bataille","action":action,**d})
        return getattr(self.b(),action)(**d)
    def forcer(self,pupitre,ordre):
        if getattr(self.a.partie,"jeu",None) is not None:
            return self.ordre("forcer",pupitre=pupitre,ordre=ordre)
        return self.b().forcer(pupitre,ordre)
    def lire(self,*_):
        x=next((q for q in self.d.get("propositions",[]) if q["id"]==self.proposition.currentData()),None)
        self.detail.setText(x["texte"]+"\n"+x["raison"] if x else "Aucune proposition en attente.")
    def terminer(self):
        b=self.b()
        if b.flotte and not b._drones_amarres:
            from PySide6.QtWidgets import QMessageBox
            if QMessageBox.question(self,"Drones encore dehors","Clore abandonnera les appareils non récupérés. Confirmer ?")!=QMessageBox.StandardButton.Yes:return
        self.a.partie.terminer_combat()
    def actualiser(self,d):
        self.d=d or {};self.setEnabled(bool(d))
        if not d:self.resume.setText("Aucun contact hostile engagé.");return
        self.resume.setText(f"{d['adversaire']} · {d['distance']:,} km · T+{d['t']} s\n{d['lui']['etat']}"+(f" · {d['fin']}" if d["fin"] else ""))
        remplir(self.proposition,[(x["qui"]+" · "+x["texte"],x["id"]) for x in d["propositions"]]);self.lire()
        remplir(self.cible,[(x["nom"]+f" ({x['avis_nom']})"+f" · {x['distance']:,} km"+(" · visé" if x["vise"] else ""),x["id"]) for x in d["adverses"] if not x["fin"]])
        remplir(self.pupitre,[(x["nom"]+" · "+str(x["qui"])+" · "+str(x["mode"]),x["cle"]) for x in d["pupitres"]])
        remplir(self.charge,[(x["nom"]+" × "+str(x["nombre"]),x["cle"]) for x in d["soute"] if x["nombre"]])
        self.rapport.setText("Modules : "+" · ".join(f"{x['nom']} {x['etat']/10:.0f}%" for x in d["modules"])+
            f"\nChaleur {d['machines']['chaleur']:.0f} · antimissiles {d['defense']['contres']}\n"+
            "\n".join(f"{x['nom']} : état {x['etat']/10:.0f}% · réserve {x.get('reserve',0):.2f} km/s" for x in d["drones"]["liste"]))
        banc = self.a._banc()
        self.fin.setVisible(banc or bool(d["fin"] == "perdu" and d["drones"]["nombre"]))
        self.fin.setText("Clore le combat" if banc else "Abandonner les appareils non récupérés")
        self.fin.setEnabled(bool(d["fin"]));self.rappel.setEnabled(bool(d["fin"] and d["drones"]["nombre"]))


class PlanDrone(QWidget):
    def __init__(self):
        super().__init__();self.plan={};self.setMinimumHeight(175)
    def paintEvent(self,e):
        p=QPainter(self);p.fillRect(self.rect(),QColor("#0c1724"))
        t=self.plan.get("tuiles",[])
        if not t:p.setPen(QColor("#a3b6c8"));p.drawText(12,24,"Aucun appareil sélectionné.");p.end();return
        w=max(1,self.plan.get("largeur",1));h=max(1,self.plan.get("hauteur",1))
        s=min((self.width()-30)/w,(self.height()-40)/h,50)
        ox=(self.width()-w*s)/2;oy=28
        for x in t:
            r=QRectF(ox+x["x"]*s,oy+x["y"]*s,s-1,s-1)
            col="#3a526a" if x["couche"]=="structure" else "#76a6b0" if x["etat"]>=300 else "#ab5a51"
            p.setPen(QPen(QColor("#172937"),1));p.setBrush(QColor(col));p.drawRect(r)
            if x["couche"]=="equipement" and s>=15:p.setPen(QColor("#edf3f7"));p.drawText(r,Qt.AlignmentFlag.AlignCenter,x["nom"][:3])
        p.setPen(QColor("#b8cbd9"));p.drawText(12,17,self.plan.get("nom","Drone")+" · plan matériel")
        p.end()


class PanneauDrones(QWidget):
    def __init__(self,a):
        super().__init__();self.a=a;l=QVBoxLayout(self)
        self.resume=rapport(l);self.drone=a.liste(l,[],"Appareil construit");self.plan=PlanDrone();l.addWidget(self.plan)
        self.detail=rapport(l);self.drone.currentIndexChanged.connect(self.lire)
        self.technicien=a.liste(l,[],"Technicien chargé de l’entretien")
        a.bouton(l,"Catalogue et commande de construction",self.commander)
        a.bouton(l,"Importer un plan JSON et commander",self.importer)
        a.bouton(l,"Réparer et ravitailler",lambda:a.partie.entretenir_drone(self.drone.currentData(),self.technicien.currentData()))
        self.flotte=[]
    def lire(self,*_):
        x=next((d for d in self.flotte if d["id"]==self.drone.currentData()),None)
        self.plan.plan=x["plan"] if x else {};self.plan.update()
        self.detail.setText(f"{x['statut']} · état {x['etat']/10:.0f}% · réserve {x['reserve']:.2f} km/s\nHangar {x['hangar']} · travail {x['travail']:.1f} h · tirs consommés {x['coups']}" if x else "Les hangars n'engendrent aucun drone automatiquement.")
    def actualiser(self):
        p=self.a.partie;self.flotte=p.vue_flotte()
        self.resume.setText(f"Hangars intacts : {len(p.hangars())} · appareils : {len(self.flotte)}\nConstruction et entretien mobilisent un atelier et un équipier.")
        remplir(self.drone,[(x["nom"]+" · "+x["statut"],x["id"]) for x in self.flotte])
        remplir(self.technicien,[(n,n) for n in p.profils if n in p.sim.vies]);self.lire()
    def commander(self):
        p=self.a.partie;p.initialiser_monde();r=p.catalogue_drones()
        if not r:raise ValueError("Aucun modèle constructible avec les technologies connues.")
        labels=[f"{x['nom']} · {x['prix']:.0f} crédits · {x['places']} place(s)" for x in r]
        t,ok=QInputDialog.getItem(self,"Catalogue","Modèle",labels,0,False)
        if ok:
            x=r[labels.index(t)];p.construire_drone(x["id"],x["nom"],self.technicien.currentData())
    def importer(self):
        f,_=QFileDialog.getOpenFileName(self,"Plan de drone","","JSON (*.json)")
        if f:
            p=Plan.importer(json.loads(Path(f).read_text(encoding="utf-8")))
            self.a.partie.construire_plan(p,p.nom,self.technicien.currentData())
