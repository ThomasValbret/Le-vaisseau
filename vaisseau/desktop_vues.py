"""Rendu natif des vues intérieures et du système, sur les seules données publiques.

Le plan et la carte utilisent un repère stable. Les couches sont purement
visuelles : aucune option d'affichage ne modifie les règles ni la simulation.
"""
import math
import unicodedata

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QBrush, QPen, QFont, QFontMetricsF, QPainterPath, QPolygonF

TAILLE = 36
UA = 1000  # unités de scène par unité astronomique, indépendantes du zoom


def _xy(p):
    """La carte historique donne [x, y] ; une trace 3D peut ajouter une troisième coordonnée."""
    return p[0], p[1]


COUCHES_CARTE = {"orbites": "Orbites", "noms": "Noms", "habitats": "Habitats",
                 "ports": "Ports", "navires": "Vaisseaux", "trajets": "Trajets",
                 "gisements": "Gisements"}
COUCHES_BORD = {"locaux": "Locaux", "personnes": "Équipage", "noms": "Noms",
                "objets": "Matériel", "degats": "Dégâts"}
SOLS = {"com": "#46566b", "passerelle": "#574a63", "infirmerie": "#738b85",
        "reacteur": "#5e4a44", "vie": "#575f45", "quartiers": "#80674a", "soute": "#6b5b48"}
MURS = {"acier": "#9394a2", "aluminium": "#c3cad0", "regolithe": "#b08a66",
        "titane": "#7190ab", "composite": "#53515d"}
METIERS = {"machines": "#e08a3c", "navigation": "#a779c9", "transmissions": "#4f8fd0",
           "medecine": "#e9e4d8", "securite": "#d2503f", "intendance": "#d9c04a",
           "armement": "#ff9579", "science": "#74c9b4", "piratage": "#ff5c9a",
           "combat": "#c9705c", "negociation": "#9fd38a"}
ASTRES = {"etoile": "#ffd98a", "planète": "#8fb4d9", "géante": "#d9bf96",
          "lune": "#a9a6b3", "astéroïde": "#a48f72", "naine": "#c5a98a", "comète": "#9fe0e6"}
NAVIRES = {"cargo": "#d9b26a", "passagers": "#9fd38a", "exil": "#c9a4e0", "patrouille": "#ff7d5c", "navette": "#7fc6d9", "taxi": "#e6d66b", "yacht": "#f0f0ff"}


def normaliser(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).casefold()) if not unicodedata.combining(c))


def objets_carte(e):
    c = e.get("carte", {})
    r = [(prefixe + str(p.get("id", p["nom"])), genre, p["nom"], p)
         for cle, prefixe, genre in (("astres", "a:", "astre"), ("habitats", "h:", "habitat"),
                                    ("ports", "p:", "port"), ("navires", "n:", "navire"))
         for p in c.get(cle, [])]
    if c.get("bord"):
        r.append(("bord", "bord", e.get("vaisseau", "Nous"), c["bord"]))
    return r


def distance_ua(d):
    return f"{d * 149597870.7:,.0f} km".replace(",", " ") if d < .01 else f"{d:.3g} UA"


class Vues:
    """Complément de QGraphicsView : décor intérieur et carte interactive."""

    def initialiser_vues(self):
        self.etage, self.etages = None, 1   # l'étage montré ; None : celui du capitaine, à la première image
        self.style_bord = "detail"
        self.couches_bord = dict.fromkeys(COUCHES_BORD, True)
        self.couches_carte = {k: k != "gisements" for k in COUCHES_CARTE}
        self.carte_selection = None
        self.personne_selection = None
        self._objets_carte = []
        self._etat_carte = {}
        self._cadre_plan = QRectF()
        self._cadre_carte = "route"
        self._auto_cadre = True

    def _ellipse(self, x, y, w, h, couleur, bord="#242b35"):
        return self.scene().addEllipse(x, y, w, h, QPen(QColor(bord)), QBrush(QColor(couleur)))

    def _trait(self, x, y, u, v, couleur, largeur=1):
        return self.scene().addLine(x, y, u, v, QPen(QColor(couleur), largeur))

    def _etiquette(self, x, y, nom, couleur="#f1ece2", taille=8):
        item = self._texte(x, y, nom, couleur, taille)
        item.setZValue(31)
        r = item.boundingRect()
        fond = self._rect(x-2, y, r.width()+4, r.height(), "#21232e", "#353b49")
        fond.setZValue(30)
        if hasattr(self, "_etiquettes_bord"):
            self._etiquettes_bord.append(QRectF(x-2, y, r.width()+4, r.height()))
        return item

    def _meuble(self, t, x, y):
        """Silhouettes vectorielles des équipements, à la même échelle que le plan."""
        k, s = t["type"], TAILLE
        def boite(a,b,w,h,c,bord="#29313b"):
            return self._rect(x+s*a,y+s*b,s*w,s*h,c,bord)
        def cercle(a,b,r,c,bord="#29313b"):
            return self._ellipse(x+s*(a-r),y+s*(b-r),s*2*r,s*2*r,c,bord)
        def trait(a,b,u,v,c,l=1):
            return self._trait(x+s*a,y+s*b,x+s*u,y+s*v,c,l)
        base = boite(.07,.07,.86,.86,"#3b4652")
        if k in ("arme", "antimissile"):
            cercle(.5,.60,.34,"#526575")
            boite(.25,.36,.5,.38,"#a2b3bf")
            for a in ((.33,.58) if k=="arme" else (.25,.40,.55,.70)):
                boite(a,.07,.09,.46 if k=="arme" else .30,"#d2dee5")
            trait(.27,.78,.73,.78,"#d1a26d",2)
        elif k in ("lance_missiles", "affut_missiles"):
            boite(.14,.20,.72,.64,"#6f8395")
            for a in (.27,.50,.73):
                boite(a-.08,.21,.16,.50,"#b9c9d0")
                cercle(a,.24,.08,"#223848")
            trait(.17,.79,.83,.79,"#d1a26d",2)
        elif k in ("reserve_eau", "oxygene", "reserve_oxygene", "recycleur_eau"):
            for a in (.32,.68):
                boite(a-.13,.22,.26,.56,"#a7c3ca")
                cercle(a,.22,.13,"#cbdedc")
                trait(a-.13,.55,a+.13,.55,"#599cc3" if k!="oxygene" else "#89bca2",3)
        elif k in ("medical", "couchette", "cabine", "dortoir", "alcove"):
            c = "#e7eeea" if k == "medical" else "#b67d65"
            if k == "dortoir":
                for i in range(3):
                    boite(.13+i*.25,.15,.20,.70,c)
                    boite(.14+i*.25,.17,.18,.16,"#f1e7d8")
            else:
                boite(.15,.10,.70,.80,c)
                boite(.23,.16,.54,.22,"#faf5e8")
                if k == "medical":
                    boite(.43,.49,.14,.29,"#c74a3b","#c74a3b")
                    boite(.33,.56,.34,.14,"#c74a3b","#c74a3b")
                else:
                    trait(.16,.48,.84,.48,"#6e5149")
        elif k in ("pilotage", "commandement", "poste_tir", "poste_drones", "console", "transmissions", "archive", "baie_intrusion", "automate"):
            boite(.12,.13,.76,.35,"#80c9d4")
            trait(.20,.24,.68,.24,"#e8ffff")
            if k == "pilotage":
                boite(.30,.57,.40,.29,"#a18bb4")
            else:
                for i in range(3):
                    cercle(.23+i*.24,.69,.055,("#f4cd75","#88cfa8","#e78b70")[i])
        elif k in ("reacteur", "reacteur_fission", "recycleur_eau", "coeur_antimatiere", "centrale", "recycleur", "pompe", "bouclier", "cuve_g"):
            c = "#ffb36c" if k in ("reacteur","reacteur_fission","centrale") else "#a5c9b4"
            if k == "coeur_antimatiere":
                c = "#cda4ff"
            cercle(.5,.5,.38,"#1b232e")
            cercle(.5,.5,.28,c)
            cercle(.5,.5,.15,"#f4e3c2")
            for i in range(4):
                a = i*math.pi/2
                cercle(.5+.32*math.cos(a),.5+.32*math.sin(a),.035,"#dbe1e6")
        elif k.startswith("reservoir") or k in ("cuve_cryogenique","congelateur","armoire_froide_medicale"):
            boite(.15,.12,.70,.76,"#95c6d3")
            boite(.23,.19,.54,.22,"#d9f3f5")
            trait(.17,.56,.83,.56,"#4f7081",2)
        elif k in ("serre", "vivarium"):
            boite(.10,.10,.80,.80,"#354f32")
            for i in range(6):
                cercle(.23+.27*(i%3),.29+.40*(i//3),.12,"#8abd58","#547d3f")
        elif k in ("cuisine","sanitaires","carre","atelier"):
            boite(.13,.12,.74,.76,"#b6b7b3" if k!="carre" else "#a87c4c")
            if k == "cuisine":
                for i in range(2):
                    cercle(.3+i*.4,.32,.14,"#41434b")
                    cercle(.3+i*.4,.32,.06,"#e99154")
                boite(.25,.58,.50,.22,"#637c89")
            elif k == "sanitaires":
                boite(.19,.19,.29,.62,"#d6f1f3")
                cercle(.69,.58,.16,"#ecf3f4")
                cercle(.69,.58,.08,"#7da9ba")
            elif k == "carre":
                cercle(.5,.5,.29,"#ceab79")
                for a,b in ((.2,.2),(.8,.2),(.2,.8),(.8,.8)):
                    cercle(a,b,.08,"#725140")
            else:
                trait(.22,.25,.78,.69,"#e5e3d8",3)
                cercle(.66,.30,.13,"#687e8b")
        elif k == "radiateur":
            for i in range(5):
                boite(.13,.12+.15*i,.74,.09,"#bfc4ce")
        elif k.startswith(("moteur","tuyeres","propulseur")):
            boite(.13,.16,.64,.68,"#687686")
            boite(.70,.10,.17,.80,"#ffab5e")
            boite(.84,.24,.10,.52,"#fbe4ab")
        elif k in ("siege","soute","coffre_blinde","armurerie","magasin_munitions","hangar","navette"):
            c = "#aa8ab8" if k=="siege" else "#c59b5f"
            boite(.16,.14,.68,.72,c)
            trait(.16,.50,.84,.50,"#655743",2)
            if k=="siege":
                boite(.27,.19,.46,.30,"#5a4868")
        else:
            boite(.16,.16,.68,.68,"#7794a1")
            signe = self._texte(x+s*.27,y+s*.20,t.get("symbole","?"),"#f3f5f4",13)
            signe.setZValue(6)
        return base

    def _plan(self, e, genre):
        self._etiquettes_bord = []
        self.etiquettes_personnes = []
        plan = (e.get("atelier", {}).get("plan") if genre == "atelier" else e.get("plan")) or {}
        s = e.get("scene", {}) if genre == "scene" else {}
        lieux = {l["cle"]: l for l in s.get("lieux", [])}
        pieces = {p["cle"]: p for p in plan.get("compartiments", [])}
        tuiles = plan.get("tuiles", [])
        ici = lambda case: genre == "atelier" or (case[2] if len(case)>2 else 0) == self.etage
        if genre != "atelier":
            self.etages = 1+max((t.get("z") or 0 for t in tuiles),default=0)
            if self.etage is None:
                case = next((g["case"] for g in e.get("gens",[]) if g["nom"]==e.get("capitaine") and g.get("case")),())
                self.etage = case[2] if len(case)>2 else 0
            self.etage = min(self.etage,self.etages-1)
        structure = {(t["x"],t["y"]):t for t in tuiles if t["couche"]=="structure"}
        cellules = {}
        detail = self.style_bord == "detail" or genre == "atelier"
        if tuiles:
            a,b = min(t["x"] for t in tuiles),min(t["y"] for t in tuiles)
            c,d = max(t["x"] for t in tuiles)+1,max(t["y"] for t in tuiles)+1
            self._cadre_plan = QRectF((a-1.2)*TAILLE,(b-1.2)*TAILLE,(c-a+2.4)*TAILLE,(d-b+2.4)*TAILLE)
        else:
            self._cadre_plan = QRectF(0,0,400,240)
        if genre != "atelier":   # le cadre vaut pour tous les étages ; on n'en dessine qu'un
            tuiles = [t for t in tuiles if (t.get("z") or 0)==self.etage]
            structure = {(t["x"],t["y"]):t for t in tuiles if t["couche"]=="structure"}
        for t in sorted(tuiles, key=lambda t: t["couche"]!="structure"):
            i,j = t["x"],t["y"]
            x,y = i*TAILLE,j*TAILLE
            cle = t.get("compartiment")
            lieu = lieux.get(cle)
            inconnu = lieu is not None and not lieu.get("vu")
            etat = t.get("etat") if t.get("etat") is not None else 1000
            p = pieces.get(cle,{})
            if t["couche"] == "structure":
                k = t["type"]
                if cle is not None:
                    cellules.setdefault(cle,[]).append((i,j))
                if inconnu:
                    self._rect(x,y,TAILLE,TAILLE,"#1d222c","#252a33")
                    continue
                sol = k in ("pont","chassis")
                couleur = SOLS.get(next(iter(p.get("modules",[])),""),"#58606b") if sol else MURS.get(t.get("materiau"),"#9394a2")
                if p.get("automatise") and sol:
                    couleur = "#384350"
                if k in ("porte","sas"):
                    couleur = "#54483e"
                if sol and genre == "bord" and e.get("postes", {}).get("eclairage") == "alerte":
                    lumiere = QColor(couleur)
                    couleur = QColor(min(255, lumiere.red()+35), int(lumiere.green()*.67), int(lumiere.blue()*.67)).name()
                item = self._rect(x,y,TAILLE,TAILLE,couleur,"#313944")
                if detail:
                    if sol:
                        self._trait(x+1,y+1,x+TAILLE-1,y+1,"#89909a")
                        self._trait(x+1,y+TAILLE-1,x+TAILLE-1,y+TAILLE-1,"#3d454e")
                        if t.get("trappe"):   # une échelle débouche ici
                            self._rect(x+3,y+3,TAILLE-6,TAILLE-6,"#1b1822","#e6c66a")
                            for u in (.35,.65):
                                self._trait(x+TAILLE*u,y+TAILLE*.4,x+TAILLE*u,y+TAILLE-4,"#e6c66a",2)
                            for v in (.5,.7):
                                self._trait(x+TAILLE*.35,y+TAILLE*v,x+TAILLE*.65,y+TAILLE*v,"#e6c66a")
                            self._etiquette(x-4,y+TAILLE+3,f"▼ étage {self.etage-1}","#e6c66a")
                    elif k in ("porte","sas"):
                        col = "#f0c75e" if k=="sas" else "#d7a66e"
                        vertical = all(structure.get((i,j+v),{}).get("type") not in (None,"pont","chassis") for v in (-1,1))
                        if vertical:
                            self._rect(x,y,TAILLE,5,col,col)
                            self._rect(x,y+TAILLE-5,TAILLE,5,col,col)
                        else:
                            self._rect(x,y,5,TAILLE,col,col)
                            self._rect(x+TAILLE-5,y,5,TAILLE,col,col)
                    elif k=="echelle":
                        self._rect(x+4,y+2,TAILLE-8,TAILLE-4,"#1b1822","#1b1822")
                        for u in (.3,.7):
                            self._trait(x+TAILLE*u,y+3,x+TAILLE*u,y+TAILLE-3,"#e6c66a",2)
                        for i in range(1,6):
                            self._trait(x+TAILLE*.3,y+TAILLE*i/6,x+TAILLE*.7,y+TAILLE*i/6,"#e6c66a")
                        self._etiquette(x-4,y+TAILLE+3,f"▲ étage {self.etage+1}","#e6c66a")
                    else:
                        self._rect(x+2,y+2,TAILLE-4,5,"#b9bdc7","#b9bdc7")
                        self._rect(x+1,y+TAILLE-10,TAILLE-2,9,"#545966","#545966")
                elif not sol or t.get("trappe"):
                    self._texte(x+7,y+3,"▼" if sol else t.get("symbole","#"),"#f4e9d8",15)
            else:
                if inconnu:
                    continue
                if detail:
                    item = self._meuble(t,x,y)
                else:
                    item = self._rect(x+3,y+3,TAILLE-6,TAILLE-6,"#263944","#688b97")
                    self._texte(x+7,y+3,t.get("symbole","?"),"#d5ede9",15)
            item.setToolTip(f"{t.get('nom',t['type'])} — " + (f"{etat/10:g} %" if t.get('etat') is not None else "état non observé")+("\nTrappe vers l'étage du dessous" if t.get("trappe") else "")+(f"\n{p.get('nom','')}" if p else ""))
            if genre == "bord" and t["couche"] == "equipement" and t["type"] in ("arme","antimissile","lance_missiles","affut_missiles","pilotage","reacteur"):
                from .lecture_bord import nom_court
                self._etiquette(x-2,y+TAILLE-3,nom_court(t["type"],t.get("nom",t["type"])),"#b5c6cf",6)
            if self.couches_bord["degats"] and etat < 700:
                pen = QPen(QColor("#ff795d" if etat<300 else "#e2a261"),2)
                pen.setCosmetic(True)
                self.scene().addRect(x+1,y+1,TAILLE-2,TAILLE-2,pen).setZValue(8)
                self._trait(x+4,y+7,x+TAILLE-4,y+TAILLE-6,"#ff795d" if etat<300 else "#e2a261",2).setZValue(8)
        if genre == "bord":
            if self.couches_bord["locaux"]:
                for cle,cases in cellules.items():
                    p = pieces.get(cle,{})
                    if not p or p.get("automatise"):
                        continue
                    a,b = min(i for i,j in cases),min(j for i,j in cases)
                    c,d = max(i for i,j in cases),max(j for i,j in cases)
                    # Le nom se place sur une paroi plutôt qu'au milieu des meubles.
                    y = (b-.52 if (b+d)/2 < self._cadre_plan.center().y()/TAILLE else d+.84)*TAILLE
                    nom = p.get("nom","Local")
                    if p.get("etanche") is False:
                        nom += " · non étanche"
                    item = self._etiquette(a*TAILLE,y,nom,"#ffac8c" if p.get("etanche") is False else "#f1ece2",8)
                    item.setToolTip(nom)
            if self.couches_bord["objets"]:
                comptes = {}
                for p in e.get("objets",{}).get("piles",[]):
                    if not p.get("case") or not ici(p["case"]):
                        continue
                    i,j = p["case"][:2]
                    n = comptes.get((i,j),0)
                    if n>=3:
                        continue
                    comptes[i,j] = n+1
                    x,y = i*TAILLE+3+n*10,j*TAILLE+TAILLE-9
                    item = self._rect(x,y,8,7,"#d6b46d" if not p.get("range") else "#8db4a0")
                    item.setZValue(9)
                    item.setToolTip(f"{p['nom']} × {p['nombre']} · {'rangé' if p.get('range') else 'au sol'}")
            if self.couches_bord["personnes"]:
                comptes = {}
                for g in sorted(e.get("gens",[]), key=lambda x: (x["nom"] != e.get("capitaine"), x["nom"] != self.personne_selection, x["nom"])):
                    if not g.get("case") or not ici(g["case"]):
                        continue
                    i,j = g["case"][:2]
                    n = comptes.get((i,j),0)
                    comptes[i,j] = n+1
                    x,y = (i+.5+(n%3-1)*.23)*TAILLE,(j+.62-(n//3)*.22)*TAILLE
                    col = METIERS.get(g.get("specialite"),"#77c9f1")
                    marque = "#f0c75e" if g["nom"]==e.get("capitaine") else "#ff795d" if g.get("repos") else "#ffffff" if g["nom"]==self.personne_selection else "#28303b"
                    corps = self._ellipse(x-6,y-2,12,11,col,marque)
                    tete = self._ellipse(x-4,y-8,8,8,"#e2b48f","#3c302d")
                    for item in (corps,tete):
                        item.setZValue(20)
                        item.setToolTip(f"{g['nom']} — {g['fait']}")
                    if self.couches_bord["noms"] or g["nom"]==self.personne_selection:
                        fm = QFontMetricsF(QFont("Sans Serif", 7))
                        largeur, hauteur = fm.horizontalAdvance(g["nom"])+6, fm.height()+2
                        # Noms discrets sans chevauchement ; le survol du corps
                        # reste disponible quand la place manque.
                        for dy in (7, -22, 23, -38, 39):
                            rect = QRectF(x-largeur/2, y+dy, largeur, hauteur)
                            if any(rect.adjusted(-2,-1,2,1).intersects(a) for a in self._etiquettes_bord):
                                continue
                            item = self._etiquette(rect.x()+2, rect.y(), g["nom"], marque if marque!="#28303b" else "#e7edf5", 7)
                            item.setToolTip(f"{g['nom']} — {g['fait']}")
                            self.etiquettes_personnes.append((g["nom"], self._etiquettes_bord[-1]))
                            break
            for x,y,*suite in e.get("objets",{}).get("feux",[]):
                if not ici((x,y,suite[0] if len(suite)>1 else 0)):
                    continue
                self._rect(x*TAILLE+2,y*TAILLE+2,TAILLE-4,TAILLE-4,"#a84625","#ffae6c").setZValue(25)
                self._etiquette(x*TAILLE+3,y*TAILLE+9,"FEU","#fff1bd",9)
        elif genre == "scene":
            for cle,l in lieux.items():
                cases = cellules.get(cle,[])
                if not cases:
                    continue
                i,j = cases[len(cases)//2]
                self._etiquette(i*TAILLE,j*TAILLE,f"{l['numero']} · {l['nom']}","#f4ce79" if l.get("but") else "#e7edf5")
                for n,g in enumerate(q for q in s.get("equipes",[]) if q["lieu"]==cle):
                    self._point(i*TAILLE+8+n*12,j*TAILLE+22,"#77c9f1",5,g["id"])
            for nom,col in (("verrous","#f4ce79"),("ouvertes","#ff8566"),("percees","#ffffff")):
                for q in s.get(nom,[]):
                    if not ici(q):
                        continue
                    x,y=_xy(q)
                    self.scene().addRect(x*TAILLE+2,y*TAILLE+2,TAILLE-4,TAILLE-4,QPen(QColor(col),2)).setZValue(12)

    def _carte(self,e):
        c = self._etat_carte = e.get("carte",{})
        self._objets_carte = objets_carte(e)
        if not any(k==self.carte_selection for k,_,_,_ in self._objets_carte):
            self.carte_selection = None
        astres = {a["id"]:a for a in c.get("astres",[])}
        if self.couches_carte["orbites"]:
            for a in astres.values():
                o = a.get("orbite") or {}
                r = o.get("a",0)
                if not r:
                    continue
                parent = astres.get(a.get("parent"),{})
                ex = o.get("e",0)
                angle = o.get("angle",0)
                x = (parent.get("x",0)-r*ex*math.cos(angle))*UA
                y = (parent.get("y",0)-r*ex*math.sin(angle))*UA
                u,v = r*UA,r*UA*math.sqrt(max(0,1-ex*ex))
                pen = QPen(QColor("#46536d" if a["genre"] in ("planète","géante") else "#282f43"))
                pen.setCosmetic(True)
                if a.get("parent"):
                    pen.setColor(QColor("#303c4d"))
                item = self.scene().addEllipse(-u,-v,2*u,2*v,pen)
                item.setRotation(math.degrees(angle))
                item.setPos(x,y)
                item.setData(0,"orbites")
        for cle,genre,nom,p in self._objets_carte:
            if genre=="bord" or (genre=="navire" and self.couches_carte["navires"] and (self.couches_carte["trajets"] or cle==self.carte_selection)):
                trace = p.get("trace") or []
                if len(trace)>1:
                    x0,y0=_xy(trace[0])
                    chemin = QPainterPath(QPointF(x0*UA,y0*UA))
                    for q in trace[1:]:
                        x,y=_xy(q)
                        chemin.lineTo(x*UA,y*UA)
                    pen = QPen(QColor("#f0c75e" if genre=="bord" else "#57758f"))
                    pen.setCosmetic(True)
                    if genre=="bord":
                        pen.setStyle(Qt.PenStyle.DashLine)
                        pen.setWidthF(1.7)
                    item = self.scene().addPath(chemin,pen)
                    item.setData(0,"route_bord" if genre=="bord" else "trajets")
        b = c.get("bord")
        if b and b.get("portee"):
            x,y,r = b["x"]*UA,b["y"]*UA,b["portee"]*UA
            pen = QPen(QColor("#548f96"))
            pen.setCosmetic(True)
            item=self.scene().addEllipse(x-r,y-r,2*r,2*r,pen,QBrush(QColor(80,165,170,28)))
            item.setData(0,"capteurs")
        # Rectangle indépendant des couches et de la sélection, donc la caméra ne saute pas.
        m = max([4]+[math.hypot(p["x"],p["y"]) for _,_,_,p in self._objets_carte])
        m = max(m,max((float((a.get("orbite") or {}).get("a") or 0)*1.5 for a in astres.values()),default=0))
        self._cadre_plan = QRectF(-m*UA*1.1,-m*UA*1.1,2.2*m*UA,2.2*m*UA)

    def points_visibles(self):
        if self.genre!="carte":
            return []
        r=[]
        z=self.transform().m11()*UA
        for cle,genre,nom,p in self._objets_carte:
            choisi=cle==self.carte_selection
            couche={"port":"ports","navire":"navires","habitat":"habitats"}.get(genre)
            if couche and not self.couches_carte[couche]:
                continue
            if genre=="astre" and p.get("parent") and (p.get("orbite") or {}).get("a",.003)*z<8 and not choisi:
                continue
            if genre=="habitat" and z<90 and not choisi:
                continue
            q=self.mapFromScene(QPointF(p["x"]*UA,p["y"]*UA))
            if self.viewport().rect().adjusted(-20,-20,20,20).contains(q):
                r.append((cle,genre,nom,p,q))
        return r

    def dessiner_carte_avant(self,painter):
        """Marqueurs, noms et échelle en pixels écran, lisibles quel que soit le zoom."""
        painter.save()
        painter.resetTransform()
        painter.setFont(QFont("Sans Serif",9))
        z=self.transform().m11()*UA
        pris=[]
        ordre={"bord":0,"astre":1,"port":2,"navire":3,"habitat":4}
        pts=sorted(self.points_visibles(),key=lambda q:(q[0]!=self.carte_selection,ordre[q[1]],-q[3].get("rayon",0)))
        for cle,genre,nom,p,q in pts:
            x,y=q.x(),q.y()
            choisi=cle==self.carte_selection
            c="#f0c75e" if genre=="bord" else ASTRES.get(p.get("genre"),"#a9a6b3") if genre=="astre" else NAVIRES.get(p.get("genre"),"#ddd5c5") if genre=="navire" else "#c9a4e0" if genre=="habitat" else "#ff8566" if p.get("ferme") else "#74c9b4"
            painter.setPen(QPen(QColor(c),1.5))
            painter.setBrush(QBrush(QColor(c)))
            if genre=="port":
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(QPointF(x,y),7,7)
            elif genre=="habitat":
                painter.drawRect(QRectF(x-2,y-2,4,4))
            elif genre in ("navire","bord"):
                r=8 if genre=="bord" else 4.5
                t=p.get("trace") or []
                angle=-math.pi/2
                if len(t)>1:
                    i=min(range(len(t)),key=lambda i:math.hypot(t[i][0]-p["x"],t[i][1]-p["y"]))
                    a,b=t[max(0,i-1)],t[min(len(t)-1,i+1)]
                    angle=math.atan2(b[1]-a[1],b[0]-a[0])
                painter.save()
                painter.translate(x,y)
                painter.rotate(math.degrees(angle))
                if genre=="navire" and p.get("vu")=="transpondeur":
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawPolygon(QPolygonF([QPointF(r,0),QPointF(-r,-r*.7),QPointF(-r*.45,0),QPointF(-r,r*.7)]))
                painter.restore()
            else:
                rayon=max(4 if p.get("genre") in ("planète","géante","etoile") else 2.5,min(14,p.get("rayon",0)/149597870.7*z))
                painter.drawEllipse(QPointF(x,y),rayon,rayon)
                if self.couches_carte["gisements"] and p.get("gisements"):
                    painter.setPen(QPen(QColor("#74c9b4"),1.5))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawRect(QRectF(x-rayon-3,y-rayon-3,2*rayon+6,2*rayon+6))
            if choisi:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor("#f5f1e8"),1.5))
                painter.drawRect(QRectF(x-11,y-11,22,22))
            nomme=genre=="bord" or (self.couches_carte["noms"] and (choisi or
                (genre=="astre" and (p.get("genre") in ("planète","géante","etoile") or z>120)) or
                (genre=="port" and z>60) or (genre=="habitat" and z>2000) or
                (genre=="navire" and (z>220 or p.get("douteux") or p.get("genre")=="patrouille"))))
            if nomme:
                fm=painter.fontMetrics()
                w,h=fm.horizontalAdvance(nom)+6,fm.height()+2
                for dx,dy in ((10,-h/2),(-10-w,-h/2),(-w/2,-h-9),(-w/2,9)):
                    rect=QRectF(x+dx,y+dy,w,h)
                    if not choisi and any(rect.intersects(a) for a in pris):
                        continue
                    pris.append(rect)
                    painter.fillRect(rect,QColor(11,14,22,200))
                    painter.setPen(QColor(c))
                    painter.drawText(rect.adjusted(3,0,-2,0),Qt.AlignmentFlag.AlignVCenter,nom)
                    break
        if z>0:
            cible=self.viewport().width()*.22/z
            p=10**math.floor(math.log10(max(cible,1e-10)))
            e=max((k*p for k in (1,2,5) if k*p<=cible),default=p)
            x,y=15,self.viewport().height()-16
            painter.setPen(QPen(QColor("#b9c3d6"),1.5))
            painter.drawLine(QPointF(x,y),QPointF(x+e*z,y))
            for u in (x,x+e*z):
                painter.drawLine(QPointF(u,y-5),QPointF(u,y+3))
            painter.drawText(QPointF(x,y-8),distance_ua(e))
        painter.restore()

    def cadrer_carte(self,mode):
        if self.genre!="carte":
            return
        self._cadre_carte=mode
        c=self._etat_carte
        if mode=="route" and c.get("bord",{}).get("trace"):
            p=c["bord"]["trace"]
            xs,ys=[_xy(q)[0] for q in p],[_xy(q)[1] for q in p]
            w,h=max(.02,max(xs)-min(xs)),max(.02,max(ys)-min(ys))
            cadre=QRectF((min(xs)+max(xs)-w*1.6)/2*UA,(min(ys)+max(ys)-h*1.6)/2*UA,w*1.6*UA,h*1.6*UA)
        elif mode in ("route","proche"):
            cadre=QRectF(-1.7*UA,-1.7*UA,3.4*UA,3.4*UA)
        else:
            m=max([2]+[math.hypot(a["x"],a["y"]) for a in c.get("astres",[]) if a["genre"] in ("planète","géante")])*1.15
            cadre=QRectF(-m*UA,-m*UA,2*m*UA,2*m*UA)
        self.fitInView(cadre,Qt.AspectRatioMode.KeepAspectRatio)
        self._auto_cadre=True
        self.viewport().update()

    def centrer_carte(self,cle):
        q=next((q for q in self._objets_carte if q[0]==cle),None)
        if q:
            self._auto_cadre=False
            p=q[3]
            self.centerOn(p["x"]*UA,p["y"]*UA)
            self.viewport().update()
