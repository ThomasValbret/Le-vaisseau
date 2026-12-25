"""Raccord stratégique de la partie spatiale.

Le monde et la recherche utilisent leurs règles historiques, mais aucun
Carriere, Vaisseau ou moteur de quarts n'est instancié. L'horloge de référence
du monde est le temps inertiel de Simulation3D ; le bord utilise son temps propre.
"""
from copy import deepcopy
from math import floor
from chantier import histoire as H, savoir as S, contenu as CT
from societe import reseau as SO
from chantier.spatial3d import norme
from .technologies3d import Technologies3D
from .commandement3d import Commandement3D
from .flotte3d import Flotte3D


class Strategie3D(Technologies3D,Commandement3D,Flotte3D):
    def initialiser_strategie(self):
        self.monde=None
        self.societe=None
        self.bord=None
        self.postes={}
        self.eclats=0
        self.accomplies=[]
        self.absents={}
        self.liens={}
        self.decouvertes=[]
        self.initialiser_technologies()
        self.initialiser_commandement()
        self.initialiser_flotte()

    def initialiser_monde(self):
        if self.monde is not None:return
        self.monde=H.nouveau(self.graine)
        self.bord=S.nouveau(self.graine,self.profils)
        self.societe=SO.nouveau(self.monde,self.bord.monde)

    @property
    def jour_monde(self):
        return 1+self.sim.vol.temps/86400

    def avancer_monde(self):
        cible=(H.PARTIE-H.DEBUT)*12+floor((self.jour_monde-1)/H.MOIS)
        if self.monde is None and cible==(H.PARTIE-H.DEBUT)*12:return
        self.initialiser_monde()
        while self.monde["mois"]<cible:
            H.avancer(self.monde)
            self.bord.monde.avancer()
            lieu=None if self.mission and self.mission["phase"]=="route" else self.lieu
            SO.avancer(self.societe,self.monde,self.bord.monde,lieu)

    def nouvelles_monde(self):
        self.initialiser_monde()
        self.avancer_monde()
        return [{"date":H.date(mois),"texte":texte,"fiabilite":fiab,"source":source}
                for mois,texte,fiab,source in SO.entendues(self.societe,self.monde)]

    def exporter_strategie(self):
        return {"monde":self.monde,"societe":self.societe,
                "technologies":S.exporter(self.bord) if self.bord else None,
                "postes":dict(self.postes),"eclats":self.eclats,
                "accomplies":list(self.accomplies),"absents":deepcopy(self.absents),
                "liens":dict(self.liens),"decouvertes":list(self.decouvertes),"travaux_techno":self.exporter_technologies(),"commandement":self.exporter_commandement(),"flotte":self.exporter_flotte()}

    def importer_strategie(self,d):
        self.monde=d.get("monde")
        self.societe=d.get("societe")
        if d.get("technologies") is not None:
            self.bord=S.importer(self.graine,d["technologies"])
            if self.societe is not None:SO.brancher(self.societe,self.bord.monde)
        self.postes=dict(d.get("postes",{}));self.eclats=int(d.get("eclats",0))
        self.accomplies=list(d.get("accomplies",[]))
        self.absents=deepcopy(d.get("absents",{}));self.liens=dict(d.get("liens",{}))
        self.decouvertes=list(d.get("decouvertes",[]))
        self.importer_technologies(d.get("travaux_techno",{}))
        self.importer_commandement(d.get("commandement",{}))
        self.importer_flotte(d.get("flotte",{}))

    def nommer(self,poste,nom):
        if poste not in CT.POSTES:raise ValueError("Poste inconnu")
        if not nom:
            self.postes.pop(poste,None);return
        f=self.profils.get(nom)
        if not f or nom==self.capitaine or nom not in self.sim.vies or self.sim.vies[nom].sante<=0:
            raise ValueError("Personne indisponible")
        p=CT.POSTES[poste]
        if self.echelon<p.get("echelon",0):raise ValueError("Grade insuffisant")
        if len(self.sim.plan.gens)<p["effectif"]:raise ValueError("Effectif insuffisant")
        if p.get("specialite") not in (None,f.get("specialite")):raise ValueError("Spécialité incompatible")
        if not p.get("libre"):
            if f.get("competence",0)<CT.COMPETENCE_OFFICIER:raise ValueError("Brevet insuffisant")
            if sum(not CT.POSTES[k].get("libre") for k in self.postes if k!=poste)>=len(self.sim.plan.gens)//10:
                raise ValueError("Encadrement : un officier pour dix personnes")
        if any(n==nom and k!=poste for k,n in self.postes.items()):raise ValueError("Cette personne occupe déjà un poste")
        self.postes[poste]=nom
        self.sim.noter(f"Nomination : {nom}, {p['nom']}.")

    def poste_actif(self,poste):
        n=self.postes.get(poste)
        return bool(n in self.sim.vies and self.sim.vies[n].sante>.2)

    def promouvoir(self,merite=True):
        if self.mission:raise ValueError("Promotion à quai uniquement")
        if self.echelon+1>=len(CT.CARRIERE):raise ValueError("Dernier grade")
        g=CT.CARRIERE[self.echelon+1]
        if merite:
            if self.eclats<g["eclats"]:raise ValueError(f"{g['eclats']} missions d'éclat nécessaires")
            self.eclats-=g["eclats"]
        else:
            if self.echelon==0:raise ValueError("La première mission doit être accomplie")
            if self.relations.get("ONU",0)<g["influence"]:raise ValueError("Influence insuffisante")
            self.relations["ONU"]-=g["influence"]
        self.echelon+=1
        self.sim.noter("Promotion : "+self.grade)

    def dossier(self,nom):
        f=self.profils.get(nom,{})
        v=self.sim.vies.get(nom)
        if v is None:raise ValueError("Personne absente")
        # Seulement des renseignements de service connus, pas de traits cachés.
        return {"nom":nom,"grade":self.grade if nom==self.capitaine else f.get("grade","passager"),
            "specialite":f.get("specialite","passager"),"postes":[CT.POSTES[k]["nom"] for k,n in self.postes.items() if n==nom],
            "tache":v.tache,"case":self.sim.plan.gens[nom].case,"etat":"apte" if v.sante>.6 else "à soigner" if v.sante>0 else "décédé",
            "missions":f.get("missions",0),"carences":self.sim.carences_connues(nom)}

    def choc_narratif(self,intensite):
        """Impact abstrait des récits, appliqué à une vraie paroi de la coque.
        Pas de second système de santé ; les conséquences passent par l'air
        et l'état des équipements de Simulation3D.
        """
        from chantier.spatial3d import mul,add
        candidates=[]
        for c,cell in self.sim.plan.cases.items():
            if not cell.accessible:continue
            for surface in cell.surfaces:
                q=add(c,mul(surface.normale,-1))
                if surface.ferme and (q not in self.sim.plan.cases or self.sim.plan.cases[q].type=="exterieur"):
                    candidates.append((c,surface))
        if not candidates:return
        i=H.tirage(self.graine,"impact",self.acte,len(self.sim.journal))%len(candidates)
        c,surface=candidates[i]
        surface.etat=max(0,surface.etat-intensite)
        for o in self.sim.plan.cases[c].objets:o.etat=max(0,o.etat-intensite*.25)
        self.sim.reconcilier();self.sim.noter(f"Impact : case {c}, paroi {surface.normale}, état {surface.etat:.0f}/1000.")
