"""Tactique Honor Harrington, raccordée au vaisseau et à son unique horloge.

Le moteur espace conserve salves, croisement, capteurs, pupitres et IA.
La position tactique du bord est une projection du mouvement Vol3D.
Les états de module et de personne sont des lectures du bord, les pertes
sont écrites immédiatement dans les objets et les personnes réels.
"""
from math import atan2,degrees
from .espace import Bataille,POUSSEE_COMBAT,MISSILES,PAS
from .moteur import Partie,clamp,ECHELLE,OrdreInvalide
from .sauvegarde import TUILE_DU_MODULE,METIERS,PROFANE
from .arsenal import permis,choisir_tourelles
from .regards import equipement
from chantier.spatial3d import G,ZERO,qrot,unit,dot,cross,sub,add,mul,norme
from chantier.personnes import au_combat


class Combat3D(Bataille):
    def __init__(self,partie,adversaire):
        self.carriere=partie
        s=partie.sim;s.reconcilier();s.alimenter()
        p=Partie(f"{partie.graine}|combat|{s.vol.propre:.0f}")
        modele=p.equipage[next(iter(p.equipage))]
        p.equipage={}
        for i,(nom,v) in enumerate(s.vies.items(),1):
            f=partie.profils.get(nom,{})
            metier=f.get("specialite","passager");talent=int(f.get("competence",150))
            p.equipage[i]={**modele,"nom":nom,"role":metier,"sante":clamp(v.sante*1000),
                "fatigue":clamp(v.fatigue*1000),"confiance":clamp(f.get("confiance",550)),
                "competences":{"technique":clamp(f.get("technique",150)),
                    **{k:clamp(talent if metier in ms else PROFANE) for k,ms in METIERS.items()}}}
        p.pieces=int(s.stock("composants"))
        self.ids_montures=[m.uid for m in s.machines.values() if m.objet.type=="arme"]
        self.ids_tubes=[m.uid for m in s.machines.values() if m.objet.type=="lance_missiles" for _ in range(3)]
        self.ids_radiateurs=[m.uid for m in s.machines.values() if m.objet.type=="radiateur"]
        def n(k):return sum(m.capable and m.objet.type==k for m in s.machines.values())
        p.modules={k:self._module(k) for k in TUILE_DU_MODULE}
        sues=frozenset(k for k,v in (partie.bord.etats.items() if partie.bord else ()) if v>=1)
        charges=[k for k in MISSILES if permis(k,sues,())]
        ammo={k:int(s.stock("missile:"+k)) for k in charges if s.stock("missile:"+k)>=1}
        # Les anciennes réserves génériques deviennent une charge explicite
        # une seule fois. On ne recrée pas une soute entre deux rencontres.
        if not ammo and s.stock("missiles")>=1 and "penetrant" in charges:
            ammo={"penetrant":int(s.stock("missiles"))}
            s.prendre("missiles",ammo["penetrant"]);s.stocks["missile:penetrant"]=s.stock("missile:penetrant")+ammo["penetrant"]
        montures=choisir_tourelles(len(self.ids_montures),sues,())
        bord={"tubes":len(self.ids_tubes),"montures":montures,"soute":ammo,"charges":charges,
              "canaux":2+2*n("antimissile")+n("capteur")//2,"rapprochee":n("antimissile"),
              "sues":sorted(sues),"titres":[],"acc":self._acc_max()/POUSSEE_COMBAT,
              "vision":equipement(sues,n("capteur")),"tolere":12*G,"demi_tour":0}
        cyber="hacker" if partie.poste_actif("hacker") else "aucun"
        super().__init__(p,"fusion" if n("capteur") else "optique","fret" if n("automate") else "aucune",
            adversaire,cyber=cyber,bord=bord,noms={k:v for k,v in partie.postes.items() if partie.poste_actif(k)},
            drones=0,effets={},bouclier=bool(n("bouclier")),missiles=sum(ammo.values()),
            antimissiles=int(s.stock("antimissiles")),tourelles=len(montures),armement=partie.poste_actif("armement"))
        self.ids_montures=self.ids_montures[:len(self.montures)]
        self.stocks["leurres"]=int(s.stock("leurres"))
        self.chaleur=clamp(s.chaleur*10)
        self.origine=s.vol.position;self.temps_origine=s.vol.temps
        self.ex=unit(qrot(s.vol.attitude,s.plan.axe))
        ref=(0,0,1) if abs(self.ex[2])<.9 else (0,1,0)
        self.ey=unit(cross(ref,self.ex))
        self.vref=sub(s.vol.vitesse,mul(self.ex,self.nous.vx*1000))
        self.pause=True
        self._vu_journal=0
        self._relire()

    @property
    def sim(self):return self.carriere.sim

    def _acc_max(self):
        s=self.sim
        return sum(p.poussee*s._plafond(p)*max(0.,dot(p.axe,s.plan.axe)) for p in s.vol.propulseurs)/s.vol.masse

    def _module(self,k):
        machines=[m for m in self.sim.machines.values() if m.objet.type==TUILE_DU_MODULE[k]]
        return clamp(sum(m.objet.etat if m.capable else 0 for m in machines)/len(machines)) if machines else 0

    def _relire(self):
        s=self.sim
        for k in self.p.modules:self.p.modules[k]=self._module(k)
        for q in self.p.equipage.values():
            v=s.vies.get(q["nom"])
            q["sante"]=clamp(v.sante*1000) if v else 0
            if v:q["fatigue"]=clamp(v.fatigue*1000)
        self.acc=max(0.,min(self._acc_max(),12*G))/1000
        self.moteur=self._acc_max()
        self.radiateurs=clamp(sum(s.machines[u].objet.etat if u in s.machines else 0 for u in self.ids_radiateurs)/max(1,len(self.ids_radiateurs)))
        for x,u in zip(self.montures,self.ids_montures):
            m=s.machines.get(u);x["etat"]=clamp(m.objet.etat) if m and m.capable else 0
        for i,u in enumerate(self.ids_tubes):
            if u not in s.machines or not s.machines[u].capable:self.tubes[i]=max(self.tubes[i],self.t+2)
        self.rapprochee=sum(m.capable and m.objet.type=="antimissile" for m in s.machines.values())
        self.canaux=2+2*self.rapprochee+sum(m.capable and m.objet.type=="capteur" for m in s.machines.values())//2
        self.bouclier=any(m.capable and m.objet.type=="bouclier" for m in s.machines.values())
        if not self.bouclier:self.ordres["bouclier"]=False
        if self.ia!="aucune" and not any(m.capable and m.objet.type=="automate" for m in s.machines.values()):self.ia_muette=True
        self.chaleur=clamp(s.chaleur*10)

    def _present(self):
        if self.carriere.capitaine in self.sim.vies and self.sim.vies[self.carriere.capitaine].sante<=.2:
            raise OrdreInvalide("Le commandant ne peut plus tenir son poste.")

    def valider(self,id_):
        self._present();return super().valider(id_)

    def _orienter(self,ax,ay):
        # Aucune rotation instantanée. Le solveur physique reçoit la demande.
        return ax,ay

    def _mouvement_bord(self,elan):
        s=self.sim;v=s.vol
        demande=mul(add(mul(self.ex,elan[0]),mul(self.ey,elan[1])),1000)
        inverse=(v.attitude[0],*mul(v.attitude[1:],-1))
        accel=ZERO;omega=ZERO
        if norme(demande)>1e-8:
            cible=unit(qrot(inverse,demande));avant=s.plan.axe
            axe=cross(avant,cible)
            if dot(avant,cible)<-.99 and norme(axe)<.01:
                axe=unit(cross(avant,(0,0,1) if abs(avant[2])<.9 else (0,1,0)))
            omega=mul(axe,.035)
            if dot(avant,cible)>.999 and norme(v.omega)<.01:accel=mul(avant,min(norme(demande),12*G))
        s.tenir(accel,omega)
        s.mode_radiateurs=self.ordres["radiateurs"]
        s.priorite_reparation=TUILE_DU_MODULE.get(self.ordres["reparer"],"")
        s.avancer(1)
        v=s.vol
        d=sub(sub(v.position,self.origine),mul(self.vref,v.temps-self.temps_origine))
        dv=sub(v.vitesse,self.vref)
        self.nous.x,self.nous.y=dot(d,self.ex)/1000,dot(d,self.ey)/1000
        self.nous.vx,self.nous.vy=dot(dv,self.ex)/1000,dot(dv,self.ey)/1000
        a=qrot(v.attitude,v.acceleration)
        self.acc_nous=norme(a)/1000
        nez=qrot(v.attitude,s.plan.axe)
        self.nez=degrees(atan2(dot(nez,self.ey),dot(nez,self.ex)))%360
        self.tourne=int(norme(demande)>1e-8 and norme(accel)<1e-8)
        self._relire()
        self._avant_sante={u:q["sante"] for u,q in self.p.equipage.items()}
        self._avant_montures={x["id"]:x["etat"] for x in self.montures}
        self._avant_radiateurs=self.radiateurs
        self._avant_chaleur=self.chaleur

    def _abimer(self,module,perte,cause):
        s=self.sim;machines=[m for m in s.machines.values() if m.objet.type==TUILE_DU_MODULE[module] and m.objet.etat>0]
        if machines and perte>0:
            m=machines[self._de("degat3d",module,self.t,len(self.journal))%len(machines)]
            m.objet.etat=max(0,m.objet.etat-perte)
            s.noter(f"{cause} : {m.objet.nom} en {m.case}, état {m.objet.etat:.0f}/1000.")
            s.reconcilier();s.alimenter()
        self.p.modules[module]=self._module(module)
        self._noter(f"{cause} : {module}, état {self.p.modules[module]/10:.0f} %.")

    def _toutes_les_deux_minutes(self):
        # Les réparations sont déjà traitées par les équipes du bord, avec
        # parcours et composants. Pas de gain gratuit de module ici.
        self._jouer_piratage(*self.bilan_piratage())

    def _chauffer(self,acc):
        # La chaleur de fond et les radiateurs sont calculés dans Simulation3D.
        # Les tirs et l'activité tactique ajoutent leurs contributions propres.
        self.chaleur=clamp(self.chaleur+getattr(self,"_chaud",0.)+(.15 if self.actif else 0)+(.2 if self.brouiller else 0))
        self._chaud=0.

    def _seconde(self):
        self._relire()
        impacts=self.impacts
        super()._seconde()
        s=self.sim
        for u,q in self.p.equipage.items():
            n=q["nom"];v=s.vies.get(n)
            if v:
                perte=max(0,self._avant_sante[u]-q["sante"])/1000
                v.sante=max(0.,v.sante-perte)
                if v.sante<=0:v.tache="décédé"
        for x,u in zip(self.montures,self.ids_montures):
            if u in s.machines:
                m=s.machines[u];m.objet.etat=max(0,m.objet.etat-max(0,self._avant_montures[x["id"]]-x["etat"]))
        perte=max(0,self._avant_radiateurs-self.radiateurs)
        if perte and self.ids_radiateurs:
            u=self.ids_radiateurs[self._de("radiateur3d",self.t)%len(self.ids_radiateurs)]
            if u in s.machines:s.machines[u].objet.etat=max(0,s.machines[u].objet.etat-perte)
        for _ in range(self.impacts-impacts):self.carriere.choc_narratif(700)
        s.chaleur=max(0.,s.chaleur+(self.chaleur-self._avant_chaleur)/10)
        self._stocks_reels()
        s.reconcilier();s.alimenter();self._relire()
        for _,texte in self.journal[self._vu_journal:]:s.noter(texte)
        self._vu_journal=len(self.journal)

    def _stocks_reels(self):
        for k,n in self.soute.items():self.sim.stocks["missile:"+k]=float(n)
        self.sim.stocks["antimissiles"]=float(self.stocks["antimissiles"])
        self.sim.stocks["leurres"]=float(self.stocks["leurres"])

    def _appliquer(self,pupitre,o):
        super()._appliquer(pupitre,o);self._stocks_reels()
        # Une salve autorisée pendant la pause consomme immédiatement.
        self.sim.chaleur=max(self.sim.chaleur,self.chaleur/10)

    def rendre(self):
        super().rendre();self.sim.prendre("composants",self.sim.stock("composants"))
