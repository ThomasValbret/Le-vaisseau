"""Drones persistants : plans matériels, hangars, travaux et réserves.
Chaque appareil est identifié ; un hangar n'est jamais un drone.
"""
from copy import deepcopy
from math import ceil
from objets.atelier import Plan,modele
from objets.drones import MODELES,montables
from objets.catalogue import OBJETS
from .escadrille import places,etat,cout_reparation
from chantier.capacites3d import porte
from chantier.spatial3d import norme


class Flotte3D:
    def initialiser_flotte(self):
        self.drones_3d={}
        self.sequence_drone=0

    def savoir_drones(self):
        return frozenset(k for k,v in (self.bord.etats.items() if self.bord else ()) if v>=1)

    def hangars(self):
        return [m for m in self.sim.machines.values() if porte(m.fiche,"drones",m.objet.type,("hangar",)) and m.objet.etat>=300]

    def place_libre(self,plan):
        for m in self.hangars():
            charge=sum(places(Plan.importer(d["plan"])) for d in self.drones_3d.values()
                       if d["hangar"]==m.uid and d["statut"] not in ("perdu","abandonné"))
            if charge+places(plan)<=2+1e-8:return m.uid
        return None

    def _nouvel_appareil(self,plan,hangar,travail=0.,nom=None):
        self.sequence_drone+=1;uid=f"dr-{self.sequence_drone}"
        if nom:plan.nom=nom
        self.drones_3d[uid]={"plan":plan.exporter(),"hangar":hangar,"statut":"construction" if travail else "bord",
            "reserve":plan.drone().reserve,"coups":{},"travail":float(travail),"technicien":None}
        return uid

    def catalogue_drones(self):
        sues=self.savoir_drones()
        ret=[]
        for k in montables(sues):
            try:
                p=modele(k,sues)
                if p.problemes(sues,()):continue
                ret.append({"id":k,"nom":p.nom,"prix":p.prix,"places":places(p),"bilan":p.bilan()})
            except ValueError:continue
        return ret

    def construire_drone(self,k,nom,technicien):
        if self.combat or self.mission or not self.amarre:raise ValueError("Construction à quai, hors mission")
        self.initialiser_monde()
        self._equipier_technique(technicien)
        sues=self.savoir_drones()
        if k not in montables(sues):raise ValueError("Modèle de drone inconnu")
        return self.construire_plan(modele(k,sues),nom,technicien)

    def construire_plan(self,plan,nom,technicien):
        if self.combat or self.mission or not self.amarre:raise ValueError("Construction à quai, hors mission")
        self._equipier_technique(technicien)
        problemes=plan.problemes(self.savoir_drones(),())
        if problemes:raise ValueError("; ".join(problemes))
        h=self.place_libre(plan)
        if not h:raise ValueError("Il faut une place dans un hangar")
        if not any(m.capable and m.objet.type=="atelier" for m in self.sim.machines.values()):raise ValueError("Atelier indisponible")
        prix=plan.prix
        if self.sim.plan.budget<prix:raise ValueError("Crédits insuffisants")
        self.sim.plan.budget-=prix
        uid=self._nouvel_appareil(plan,h,max(.01,plan.drone().heures),str(nom).strip()[:40] or plan.nom)
        self.drones_3d[uid]["technicien"]=technicien
        self.sim.noter("Drone commandé : "+self.drones_3d[uid]["plan"]["nom"])
        return uid

    def entretenir_drone(self,uid,nom):
        if self.combat or self.mission or not self.amarre:raise ValueError("Maintenance à quai, hors mission")
        self._equipier_technique(nom)
        d=self.drones_3d[uid];p=Plan.importer(d["plan"])
        if d["statut"]!="bord":raise ValueError("Drone indisponible")
        cout=cout_reparation(p)+ceil(max(0.,p.drone().reserve-d["reserve"])*20)+sum(d["coups"].values())*5
        if cout>self.sim.plan.budget:raise ValueError("Crédits insuffisants")
        self.sim.plan.budget-=cout
        d["travail"]=max(.25,cout/20);d["technicien"]=nom;d["statut"]="maintenance"
        self.sim.noter(f"Maintenance de {p.nom} : {cout} crédits.")

    def avancer_drones(self,dt):
        if self.combat or not self.amarre:return
        pris=set()
        for d in self.drones_3d.values():
            if d["statut"] not in ("construction","maintenance"):continue
            n=d["technicien"]
            if n in pris or any(j["nom"]==n for j in self.installations_3d):continue
            if not any(m.uid==d["hangar"] and m.capable for m in self.hangars()):continue
            f=self._travail_technique(n,("atelier",))
            if not f:continue
            pris.add(n);self.sim.vies[n].tache="installation";d["travail"]-=dt/3600*f
            if d["travail"]<=1e-8:
                p=Plan.importer(d["plan"])
                if d["statut"]=="maintenance":
                    for piece in p.pieces:piece["etat"]=1000;piece.pop("effort",None)
                    d["plan"]=p.exporter();d["reserve"]=p.drone().reserve;d["coups"]={}
                d["travail"]=0.;d["statut"]="bord";d["technicien"]=None
                self.sim.noter("Drone disponible : "+p.nom)

    def drones_embarquables(self):
        actifs={m.uid for m in self.hangars() if m.capable}
        ret=[]
        for uid,d in self.drones_3d.items():
            if d["statut"]!="bord" or d["hangar"] not in actifs or d["reserve"]<=0:continue
            p=Plan.importer(d["plan"])
            if not p.problemes():ret.append((uid,p))
        return ret

    def vue_flotte(self):
        r=[]
        for uid,d in self.drones_3d.items():
            p=Plan.importer(d["plan"])
            try:b=p.bilan()
            except ValueError:b={}
            m=self.sim.machines.get(d["hangar"])
            r.append({"id":uid,"nom":p.nom,"statut":d["statut"],"etat":etat(p),"reserve":d["reserve"],
                      "coups":sum(d["coups"].values()),"hangar":m.case if m else None,
                      "travail":max(0.,d["travail"]),"bilan":b,"plan":d["plan"]})
        return r

    def exporter_flotte(self):
        return {"sequence":self.sequence_drone,"drones":deepcopy(self.drones_3d)}
    def importer_flotte(self,d):
        self.sequence_drone=int(d.get("sequence",0));self.drones_3d=deepcopy(d.get("drones",{}))
