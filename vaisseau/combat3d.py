"""Tactique Honor Harrington, raccordée au vaisseau et à son unique horloge.

Le moteur espace conserve salves, croisement, capteurs, pupitres et IA.
La position tactique du bord est une projection du mouvement Vol3D.
Les états de module et de personne sont des lectures du bord, les pertes
sont écrites immédiatement dans les objets et les personnes réels.
"""
from math import atan2,degrees,hypot,sqrt
from .escadrille import PLACE
from .espace import TUBES_AFFUT,Bataille,POUSSEE_COMBAT,MISSILES,PAS,armes_du_bord
from .moteur import Partie,clamp,ECHELLE,OrdreInvalide
from .pesee import Pesee
from .sauvegarde import TUILE_DU_MODULE,METIERS,PROFANE,equiper,est_du_module
from .arsenal import permis,choisir_tourelles
from .regards import equipement
from . import scenario as S
from chantier.spatial3d import G,ZERO,qrot,unit,dot,cross,sub,add,mul,norme
from chantier.personnes import au_combat, de
from chantier import bord3d as B3
from chantier import capacites3d as CAP
from chantier import liaisons as CO
from chantier import machines as M
from chantier import munitions as MU
from chantier import pieces as PI
from chantier import propulsions as PR
from chantier import sante as SANTE
from objets.atelier import Plan
from societe import arsenal as SA


RETOUR=900                 # secondes qu'un groupe s'accorde pour rentrer
ESCORTE=60                 # km : où se tiennent, côté ennemi, les drones qui nous couvrent


class Combat3D(Bataille):
    def __init__(self,partie,adversaire,**mission):
        self._mission=mission
        self.carriere=partie
        s=partie.sim;s.reconcilier();s.alimenter()
        p=Partie(f"{partie.graine}|combat|{s.vol.propre:.0f}")
        modele=p.equipage[next(iter(p.equipage))]
        p.equipage={}
        carriere_depart=getattr(partie,"c",None)
        for i,(nom,v) in enumerate(s.vies.items(),1):
            # Les dépendants occupent réellement le volume, mais ne sont pas
            # des combattants ni des remplaçants de poste.
            if carriere_depart is not None and nom in getattr(s,"dependants",{}):continue
            f=partie.profils.get(nom,{})
            if carriere_depart is not None and (nom==carriere_depart.capitaine["nom"] or nom in carriere_depart.equipage):
                f=de(carriere_depart,nom)
            metier=f.get("specialite","passager");talent=int(f.get("competence",150))
            facteur=1.0
            sante=clamp(v.sante*1000)
            if carriere_depart is not None and nom in ((carriere_depart.vie.get("sante") or {}).get("gens") or {}):
                cap=SANTE.capacites(carriere_depart,nom)
                facteur=min(cap["conscience"],cap["mobilite"],cap["manipulation"])/1000
                sante=clamp(min(cap["conscience"],cap["respiration"],cap["circulation"]))
            p.equipage[i]={**modele,"nom":nom,"role":metier,"sante":sante,
                "fatigue":clamp(v.fatigue*1000),"confiance":clamp(f.get("confiance",550)),
                "competences":{"technique":clamp(au_combat(f,"technique",int(f.get("technique",150)))*facteur),
                    **{k:clamp(au_combat(f,k,talent if metier in ms else PROFANE)*facteur) for k,ms in METIERS.items()}}}
        p.pieces=int(s.stock("composants"))
        self.ids_montures=[m.uid for m in s.machines.values() if CAP.porte(m.fiche,"arme",m.objet.type,("arme",))]
        lanceurs=[m for m in s.machines.values() if m.objet.type!="magasin_munitions" and CAP.porte(m.fiche,"missiles",m.objet.type,("lance_missiles","affut_missiles"))]
        affuts=[m.uid for m in lanceurs if m.objet.type=="affut_missiles" for _ in range(TUBES_AFFUT)]
        self.ids_tubes=[m.uid for m in lanceurs if m.objet.type!="affut_missiles" for _ in range(3)]+affuts   # les orientables à la fin, voir espace.py
        orientables=len(affuts)
        self.ids_radiateurs=[m.uid for m in s.machines.values() if m.fiche.get("evacue")]
        def n(champ, repli):
            return sum(m.capable and CAP.porte(m.fiche, champ, m.objet.type, repli) for m in s.machines.values())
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
        appareils=partie.drones_embarquables()
        tubes=len(self.ids_tubes)
        missiles=sum(ammo.values())
        antimissiles=int(s.stock("antimissiles"))
        pesee,leurres,simples,jet=None,4,0,None
        carriere=getattr(partie,"c",None)
        if carriere is not None:
            # La carrière porte déjà ses tubes, sa soute et ses drones. Le volume 3D
            # ne les remplace pas quand la conversion n'a pas encore de machine d'arme.
            hist=armes_du_bord(carriere.exporter(),SA.titres(carriere.societe,SA.BORD))
            armes_migrees=any(CAP.porte(m.fiche,"arme",m.objet.type,("arme",)) for m in s.machines.values())
            tubes_migres=bool(lanceurs)
            hangars_migres=any(CAP.porte(m.fiche,"drones",m.objet.type,("hangar",)) for m in s.machines.values())
            # Une machine absente n'est pas une machine détruite. On ne reprend
            # le catalogue historique que tant que le volume n'a pas encore l'arme.
            if not montures and not armes_migrees:
                montures=hist["montures"]
            if not tubes and not tubes_migres:
                tubes,orientables=hist["tubes"],hist["orientables"]
            charges=hist["charges"] or charges
            sues=frozenset(hist["sues"]) or sues
            # La réserve de carrière est l'état canonique : voir chantier/munitions.py.
            _,options,_=equiper(carriere.exporter())
            missiles,antimissiles,leurres=(options[k] for k in ("missiles","antimissiles","leurres"))
            ammo=dict(hist["soute"])
            carriere.vie["munitions"]={"missiles":missiles,"antimissiles":antimissiles,"leurres":leurres,"soute":MU.charge(carriere.vie,missiles)}
            pesee=Pesee(carriere)
            acc_combat,_moteur=PR.utile(carriere,habite=False,delai=10)
            if _moteur:
                route,combat=PR.caracteristiques(carriere,_moteur),PR.caracteristiques(carriere,_moteur,True)
                acc_combat*=combat["poussee"]/route["poussee"] if route["poussee"] else 1
                jet=combat["poussee"]*combat["ejection"]/2      # kN x km/s / 2 = MW : ce que nos moteurs montrent
            if not acc_combat:
                acc_combat=hist["acc"]
            if not appareils and not hangars_migres:
                # Hangars pas encore convertis : les appareils déjà au registre, jamais une flotte neuve.
                appareils=[]
                for uid,d in partie.drones_3d.items():
                    if d.get("statut")!="bord" or float(d.get("reserve") or 0)<=0:
                        continue
                    try:
                        plan=Plan.importer(d["plan"])
                    except (KeyError,TypeError,ValueError):
                        continue
                    if not plan.problemes():
                        appareils.append((uid,plan))
            if not appareils and not partie.drones_3d:
                simples=options["drones"]   # les drones de série du hangar, tant que l'atelier n'en a construit aucun
        bord={"flotte":[x for _,x in appareils],"tubes":tubes,"orientables":orientables,"montures":montures,"soute":ammo,"charges":charges,
              "canaux":2+2*n("antimissile",("antimissile",))+n("detection",("capteur",))//2,"rapprochee":n("antimissile",("antimissile",)),
              "sues":sorted(sues),"titres":[],"acc":self._acc_max()/POUSSEE_COMBAT,
              "vision":equipement(sues,n("detection",("capteur",))),"tolere":12*G,"demi_tour":0,"pesee":pesee,"capteurs":n("detection",("capteur",))}
        if carriere is not None:
            bord["acc"]=acc_combat
            bord["conduite"]=CO.reglee(carriere)
            bord["demi_tour"]=60*M.retournement(carriere.vaisseau,PR.masse(carriere))
            bord["translation"]=PR.translation(carriere)
            bord["proue"]=0
            bord["jet"]=jet
        techno=mission.pop("techno","fusion" if n("detection",("capteur",)) else "optique")
        ia=mission.pop("ia","fret" if n("pilote",("automate",)) else "aucune")
        cyber=mission.pop("cyber","hacker" if partie.poste_actif("hacker") else "aucun")
        effets=mission.pop("effets",{})
        bouclier=mission.pop("bouclier",bool(n("bouclier",("bouclier",))))
        armement=mission.pop("armement",partie.poste_actif("armement"))
        if carriere is not None:
            mission.pop("drones",None);mission.pop("missiles",None);mission.pop("antimissiles",None);mission.pop("tourelles",None)
            for k in ("leurres","pointage","guidage"):mission.pop(k,None)
        super().__init__(p,techno,ia,
            adversaire,cyber=cyber,bord=bord,noms={k:v for k,v in partie.postes.items() if partie.poste_actif(k)},
            drones=len(appareils) or simples,leurres=leurres,effets=effets,bouclier=bouclier,missiles=missiles,
            antimissiles=antimissiles,tourelles=len(montures),armement=armement,**mission)
        self._ids_drones={id(plan):uid for (uid,_),plan in zip(appareils,self.flotte)}
        self._drones_init=list(self.flotte)
        for plan in self.flotte:
            d=partie.drones_3d[self._ids_drones[id(plan)]]
            for k,n in d["coups"].items():self._coups[id(plan),k]=n
        self.ids_montures=self.ids_montures[:len(self.montures)]
        # Chaque appareil tient à la machine qui le porte : touchée, elle emporte le sien.
        capteurs=[m.uid for m in s.machines.values() if CAP.porte(m.fiche,"detection",m.objet.type,("capteur",))]
        self.ids_capteurs=[capteurs[x["id"]%len(capteurs)] if capteurs else None for x in self.appareils]
        if carriere is None:
            self.stocks["leurres"]=int(s.stock("leurres"))
            self.chaleur=clamp(s.chaleur*10)
        if carriere is not None:
            B3.regime_poussee(carriere, POUSSEE_COMBAT)
            from vaisseau.campagne import _fuites
            self._fuites_depart = _fuites(carriere)
            self._degats_directs = True
            self._impacts_directs = False
            self._sante_directe = True
            self._blesses_combat = []
            self._morts_combat = []
            self._impacts_portes = 0
            B3.suivre_vol(carriere, 0.0)              # la coque prend sa place dans le système avant que l'on compte les distances
        self.origine=s.vol.position;self.temps_origine=s.vol.temps
        self._parois_dites = {}           # {module: dizaine de % déjà annoncée}, pour ne pas le redire à chaque obus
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
        machines=[m for m in self.sim.machines.values() if est_du_module(m.objet.type,k)]
        return clamp(sum(m.objet.etat if m.capable else 0 for m in machines)/len(machines)) if machines else 0

    def _lire_capteurs(self):
        for x,u in zip(self.appareils,self.ids_capteurs):
            if u is not None:
                m=self.sim.machines.get(u);x["etat"]=clamp(m.objet.etat) if m else 0

    def _relire(self):
        self._lire_capteurs()
        # En carrière, le tableau de combat lit les capacités encore disponibles.
        if getattr(self.carriere,"c",None) is not None:
            s=self.sim
            for x,u in zip(self.montures,self.ids_montures):
                m=s.machines.get(u)
                x["etat"]=clamp(m.objet.etat) if m else 0
            marche={m.objet.type for m in s.machines.values() if m.capable}
            self.pointage,self.guidage=MU.valeur(marche,"poste_tir"),MU.valeur(marche,"poste_drones")
            if not self.pointage:   # plus personne ne peut ordonner le tir
                for x in self.montures:x["etat"]=0
                self.tubes=[max(t,self.t+2) for t in self.tubes]
            dispo = self._acc_max()
            self.moteur = dispo
            self.acc = max(0.0, dispo) / 1000
            self.radiateurs = clamp(sum(s.machines[u].objet.etat if u in s.machines else 0 for u in self.ids_radiateurs)/max(1,len(self.ids_radiateurs)))
            self.rapprochee=sum(m.capable and CAP.porte(m.fiche,"antimissile",m.objet.type,("antimissile",)) for m in s.machines.values())
            self.canaux=2+2*self.rapprochee+sum(m.capable and CAP.porte(m.fiche,"detection",m.objet.type,("capteur",)) for m in s.machines.values())//2
            self.bouclier=any(m.capable and CAP.porte(m.fiche,"bouclier",m.objet.type,("bouclier",)) for m in s.machines.values())
            if not self.bouclier:self.ordres["bouclier"]=False
            if self.ia!="aucune" and not any(m.capable and CAP.porte(m.fiche,"pilote",m.objet.type,("automate",)) for m in s.machines.values()):self.ia_muette=True
            self.chaleur=clamp(s.chaleur*10)
            return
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
        self.rapprochee=sum(m.capable and CAP.porte(m.fiche,"antimissile",m.objet.type,("antimissile",)) for m in s.machines.values())
        self.canaux=2+2*self.rapprochee+sum(m.capable and CAP.porte(m.fiche,"detection",m.objet.type,("capteur",)) for m in s.machines.values())//2
        self.bouclier=any(m.capable and CAP.porte(m.fiche,"bouclier",m.objet.type,("bouclier",)) for m in s.machines.values())
        if not self.bouclier:self.ordres["bouclier"]=False
        if self.ia!="aucune" and not any(m.capable and CAP.porte(m.fiche,"pilote",m.objet.type,("automate",)) for m in s.machines.values()):self.ia_muette=True
        self.chaleur=clamp(s.chaleur*10)

    def _present(self):
        if getattr(self.carriere,"c",None) is not None:
            return super()._present()
        if self.carriere.capitaine in self.sim.vies and self.sim.vies[self.carriere.capitaine].sante<=.2:
            raise OrdreInvalide("Le commandant ne peut plus tenir son poste.")

    def valider(self,id_):
        self._present();return super().valider(id_)

    def _orienter(self,ax,ay):
        # Aucune rotation instantanée. Le solveur physique reçoit la demande et tourne la coque avant de pousser.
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
        carriere=getattr(self.carriere,"c",None)
        if carriere is not None:
            B3.regime_poussee(carriere, POUSSEE_COMBAT)
        s.tenir(accel,omega)
        s.mode_radiateurs=self.ordres["radiateurs"]
        cible=TUILE_DU_MODULE.get(self.ordres["reparer"],"")
        # Un vaisseau à fission répare son réacteur à fission.
        s.priorite_reparation="reacteur_fission" if cible=="reacteur" and not any(m.objet.type=="reacteur" for m in s.machines.values()) else cible
        s.avancer(1)
        if carriere is not None:
            B3.suivre_vol(carriere, 1.0)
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
        self._avant_capteurs=[x["etat"] for x in self.appareils]
        self._avant_radiateurs=self.radiateurs
        self._avant_chaleur=self.chaleur

    def _abimer(self,module,perte,cause):
        carriere = getattr(self.carriere, "c", None)
        if carriere is not None:
            avant = self.p.modules[module]
            super()._abimer(module, perte, cause)
            reel = avant - self.p.modules[module]
            if reel > 0:
                self._porter_module(module, reel, cause)
            return
        s=self.sim;machines=[m for m in s.machines.values() if est_du_module(m.objet.type,module) and m.objet.etat>0]
        if machines and perte>0:
            m=machines[self._de("degat3d",module,self.t,len(self.journal))%len(machines)]
            m.objet.etat=max(0,m.objet.etat-perte)
            s.noter(f"{cause} : {m.objet.nom} en {m.case}, état {m.objet.etat:.0f}/1000.")
            s.reconcilier();s.alimenter()
        self.p.modules[module]=self._module(module)
        self._noter(f"{cause} : {module}, état {self.p.modules[module]/10:.0f} %.")

    def _portes(self, module):
        v = self.carriere.c.vaisseau
        return [ou for k, t in v.tuiles() if est_du_module(t["type"], module) for ou in v.entrees(k)]

    def _doublure(self, module):
        if getattr(self.carriere, "c", None) is None or not (portes := self._portes(module)):
            return 0
        return sum(PI.arrete_eclats(self.carriere.c.vaisseau.cases[ou]["structure"]) for ou in portes) // len(portes)

    def _paroi(self, module):
        """Les parois devant la machine visée comptent : leur matière, leur état et leurs plaques, en moyenne sur ses entrées."""
        c = getattr(self.carriere, "c", None)
        if c is None:
            return super()._paroi(module)
        v = c.vaisseau
        portes = self._portes(module)
        n = sum(map(v.protection, portes)) // len(portes) if portes else 0
        if n >= 100 and self._parois_dites.get(module) != n // 100:
            self._parois_dites[module] = n // 100
            self._noter(f"Coque renforcée ({S.MODULES[module]}) : elle retient {n // 10} % de plus qu'une coque nue.")
        return n

    def _porter_module(self, module, perte, cause):
        """Le module touché perd tout de suite la capacité de ses tuiles et de ses machines."""
        c = self.carriere.c
        for _, tuile in c.vaisseau.tuiles():
            if est_du_module(tuile["type"], module):
                tuile["etat"] = clamp(tuile["etat"] - perte)
        s = self.sim
        machines = [m for m in s.machines.values() if est_du_module(m.objet.type, module) and m.objet.etat > 0]
        if machines:
            m = machines[self._de("degat3d", module, self.t, len(self.journal)) % len(machines)]
            m.objet.etat = max(0, m.objet.etat - perte)
            s.noter(f"{cause} : {m.objet.nom} en {m.case}, état {m.objet.etat:.0f}/1000.")
        B3.projeter_degats(c)
        s.alimenter()
        self._degats_directs = True

    def _toutes_les_deux_minutes(self):
        if getattr(self.carriere,"c",None) is not None:
            return super()._toutes_les_deux_minutes()
        # Les réparations sont déjà traitées par les équipes du bord, avec
        # parcours et composants. Pas de gain gratuit de module ici.
        self._jouer_piratage(*self.bilan_piratage())
        self._jouer_drones(self.ordres)

    def _chauffer(self,acc):
        if getattr(self.carriere,"c",None) is not None:
            return super()._chauffer(acc)
        # La chaleur de fond et les radiateurs sont calculés dans Simulation3D.
        # Les tirs et l'activité tactique ajoutent leurs contributions propres.
        self.chaleur=clamp(self.chaleur+getattr(self,"_chaud",0.)+self.chaleur_capteurs()/PAS)
        self._chaud=0.

    def _seconde(self):
        self._relire()
        impacts=self.impacts
        super()._seconde()
        s=self.sim
        carriere = getattr(self.carriere, "c", None)
        for u,q in self.p.equipage.items():
            n=q["nom"];v=s.vies.get(n)
            perte_pts = max(0, self._avant_sante.get(u, q["sante"]) - q["sante"])
            if v:
                v.sante=max(0.,v.sante-perte_pts/1000)
                if v.sante<=0:v.tache="décédé"
            if carriere is not None and perte_pts:
                self._blesser(n, perte_pts, q["sante"] == 0, self._atteintes.pop(u, None))
        for x,u in zip(self.montures,self.ids_montures):
            if u in s.machines:
                m=s.machines[u];m.objet.etat=max(0,m.objet.etat-max(0,self._avant_montures[x["id"]]-x["etat"]))
        for x,u,avant in zip(self.appareils,self.ids_capteurs,self._avant_capteurs):
            if u in s.machines and x["etat"]<avant:
                m=s.machines[u];m.objet.etat=max(0,m.objet.etat-(avant-x["etat"]))
        perte=max(0,self._avant_radiateurs-self.radiateurs)
        if perte and self.ids_radiateurs:
            u=self.ids_radiateurs[self._de("radiateur3d",self.t)%len(self.ids_radiateurs)]
            if u in s.machines:s.machines[u].objet.etat=max(0,s.machines[u].objet.etat-perte)
        if carriere is None:
            for _ in range(self.impacts-impacts):self.carriere.choc_narratif(700)
        elif self.impacts > self._impacts_portes:
            from vaisseau.campagne import _frapper
            _frapper(carriere, self.p.graine, self.impacts, self._impacts_portes)
            self._impacts_portes = self.impacts
            self._impacts_directs = True
            B3.projeter_degats(carriere)
        s.chaleur=max(0.,s.chaleur+(self.chaleur-self._avant_chaleur)/10)
        self._stocks_reels()
        self._etat_drones()
        s.reconcilier();s.alimenter();self._relire()
        if carriere is not None:
            self._horloge()
        for _,texte in self.journal[self._vu_journal:]:s.noter(texte)
        self._vu_journal=len(self.journal)

    def _blesser(self, nom, perte, mort, famille=None):
        from vaisseau.campagne import _soigner
        _, lignes = _soigner(self.carriere.c, {nom: (perte, mort)}, f"combat|{getattr(self, 'identifiant', self.t)}|{self.t}", famille)
        if mort:
            if nom not in self._morts_combat:
                self._morts_combat.append(nom)
        elif nom not in self._blesses_combat:
            self._blesses_combat.append(nom)
        return lignes

    def _horloge(self):
        """Une seconde de combat avance l'horloge médicale dès qu'une minute est pleine."""
        from chantier import quarts as QQ
        from chantier import sante as SA
        c = self.carriere.c
        from chantier import intendance as INT
        if "quarts" not in c.vie:QQ.activer(c)
        if not QQ.secondes_ecoulees(c,1):return
        debut=INT.minute(c)
        from chantier import sommeil as SOM
        for corps in ((c.vie.get("sante") or {}).get("gens") or {}).values():
            if not corps.get("decede") and not corps.get("hors_bord"):
                SOM.avancer(corps, corps["minute"], 1, False, phase_cible=int(corps.get("sommeil", {}).get("phase", 360)))
        B3._oxygene(c)
        SA.avancer(c, 1, debut_bord=debut)
        from chantier import familles as FAM, enfance as EN
        FAM.actualiser_travail(c,minute=debut+1)
        q = c.vie.get("quarts")
        if q is not None:
            if FAM.presents(c):
                EN.pas(c,QQ.Plan(c),q["minute"],alerte=True)
                B3._replacer_gens(c)
            q["minute"] += 1
            if q["minute"] >= QQ.JOUR:
                QQ.franchir_minuit(c)
        QQ._constater_deces(c)
        for u, fiche in self.p.equipage.items():
            corps = ((c.vie.get("sante") or {}).get("gens") or {}).get(fiche["nom"])
            if not corps:
                continue
            if corps.get("decede"):
                fiche["sante"] = 0
            else:
                cap = SA.capacites(c, fiche["nom"])
                fiche["sante"] = min(fiche["sante"], clamp(min(cap["conscience"], cap["respiration"], cap["circulation"])))
            self._avant_sante[u] = fiche["sante"]

    def _stocks_reels(self):
        for k,n in self.soute.items():self.sim.stocks["missile:"+k]=float(n)
        self.sim.stocks["antimissiles"]=float(self.stocks["antimissiles"])
        self.sim.stocks["leurres"]=float(self.stocks["leurres"])

    def _appliquer(self,pupitre,o):
        super()._appliquer(pupitre,o);self._stocks_reels()
        # Une salve autorisée pendant la pause consomme immédiatement.
        self.sim.chaleur=max(self.sim.chaleur,self.chaleur/10)

    @property
    def _drones_amarres(self):
        return all(g.amarre for g in self.groupes)

    def _au_hangar(self,g):
        return g.amarre if self.flotte else super()._au_hangar(g)

    def _reserve(self,p):
        return self.carriere.drones_3d[self._ids_drones[id(p)]]["reserve"]

    def _etat_drones(self):
        for p in self._drones_init:
            uid=self._ids_drones[id(p)];d=self.carriere.drones_3d[uid]
            d["plan"]=p.exporter()
            d["coups"]={k[1]:n for k,n in self._coups.items() if k[0]==id(p)}
            d["statut"]="perdu" if p not in self.flotte else "bord" if self._groupe_de[id(p)].amarre else "déployé"

    def _voler_groupe(self,e,m):
        if not self.flotte:return super()._voler_groupe(e,m)
        de=f" du groupe {e.nom}" if len(self.groupes)>1 else ""
        if m=="bord" and e.amarre:
            e.x,e.y,e.vx,e.vy=self.nous.x,self.nous.y,self.nous.vx,self.nous.vy
            e.eclaire,e.g=False,0.
            return
        if m!="bord" and e.amarre:
            e.amarre=False
            # Il part d'où est le vaisseau maintenant : la coque a pu changer de repère depuis le branle-bas.
            e.x,e.y,e.vx,e.vy=self.nous.x,self.nous.y,self.nous.vx,self.nous.vy
            self._noter(f"Drones{de} lancés depuis les hangars.")
        cible=self.cible()
        reserve=min(map(self._reserve,e.plans))
        a=min(self.poussee_drones(e),reserve)
        dx,dy,rvx,rvy=e.vers(self.nous);loin,u=hypot(dx,dy),hypot(rvx,rvy)      # vers le vaisseau, et l'élan qu'il faudra annuler
        if m=="bord" and loin<.5 and u<max(.05,a):
            e.amarre=True
            e.x,e.y,e.vx,e.vy=self.nous.x,self.nous.y,self.nous.vx,self.nous.vy
            e.eclaire,e.g=False,0.;self._noter(f"Formation{' '+e.nom if de else ''} récupérée.");return
        # Rien ne freine un drone dans le vide : sa réserve, en km/s, paie le départ, l'arrêt et le retour.
        # On le rappelle quand il lui reste juste de quoi s'arrêter, puis rentrer en RETOUR secondes.
        if m!="bord" and reserve<u+2*max(.05,loin/RETOUR):
            self._affecter(e,"bord");self._noter(f"Réserve faible : rappel des drones{de}.");self._voler_groupe(e,"bord");return
        if m=="bord":
            vx,vy=self._retour(dx,dy,-rvx,-rvy,loin,a,reserve*.95)
        else:
            vx,vy=self._sortie(e,m,cible,a,(reserve+u)/3)      # un tiers pour partir, un pour s'arrêter, un pour rentrer
        wx,wy=vx+rvx,vy+rvy
        w=hypot(wx,wy);dv=min(a,w) if w>.02 else 0.
        e.avancer(wx/w*dv if w else 0,wy/w*dv if w else 0)
        for p in e.plans:
            dr=self.carriere.drones_3d[self._ids_drones[id(p)]]
            dr["reserve"]=max(0.,dr["reserve"]-dv)
        self._secouer_drones(e,dv*1000/G)
        e.eclaire=m=="eclairage" and bool(self.yeux_drones(e)) and e.distance(cible)<30000

    def _sortie(self,e,m,cible,a,plafond):
        """L'élan voulu, par rapport au vaisseau, pour rejoindre sa place ; jamais plus que le plafond."""
        lx,ly,lvx,lvy=self.nous.vers(cible);d=hypot(lx,ly) or 1
        k=PLACE.get(m,0.)
        if m in PLACE:
            ex,ey=self._ecart(e,m,cible)
            px,py,vx,vy=lx*k+ex,ly*k+ey,lvx*k,lvy*k
        else:                                          # l'escorte se tient tout près, du côté de l'ennemi : elle n'a pas à courir après lui
            px,py,vx,vy=lx/d*ESCORTE,ly/d*ESCORTE,0.,0.
        qx,qy=px-(e.x-self.nous.x),py-(e.y-self.nous.y);q=hypot(qx,qy)
        if q>ESCORTE/2:
            v=sqrt(a*q);vx+=qx/q*v;vy+=qy/q*v
        f=min(1.,plafond/(hypot(vx,vy) or 1))
        return vx*f,vy*f

    @staticmethod
    def _retour(dx,dy,ux,uy,loin,a,reserve):
        """L'élan voulu pour rentrer : assez pour ne pas traîner, sans dépasser ce que la réserve sait prendre puis freiner."""
        if not loin:
            return 0.,0.
        nx,ny=dx/loin,dy/loin
        vers=ux*nx+uy*ny;u2=ux*ux+uy*uy
        # Tourner son élan u vers le vaisseau, puis s'arrêter : |s.n - u| + s <= réserve, résolu en s.
        s=(reserve*reserve-u2)/(2*(reserve-vers)) if reserve*reserve>u2 else 0.
        s=min(s,sqrt(a*loin),max(.3,3*loin/RETOUR))
        return nx*s,ny*s

    def rappel_apres_combat(self,secondes):
        if not self.fin or self._drones_amarres or not self.flotte:return
        if self.fin=="perdu":return
        for g in self.groupes:self._affecter(g,"bord")
        for _ in range(secondes):
            self._mouvement_bord((0.,0.));self._voler_drones();self._etat_drones()
            if getattr(self.carriere,"c",None) is not None:self._horloge()
            if self._drones_amarres or not self.flotte:break

    def solder_drones(self):
        self._etat_drones()
        for p in self.flotte:
            d=self.carriere.drones_3d[self._ids_drones[id(p)]]
            if not self._groupe_de[id(p)].amarre or self.fin=="perdu":
                d["statut"]="abandonné";self.sim.noter("Drone non récupéré : "+p.nom)

    def vue_drones(self):
        r=super().vue_drones()
        for x,p in zip(r,self.flotte):
            x["reserve"]=round(self._reserve(p),3)
            x["amarre"]=self._groupe_de[id(p)].amarre
        return r

    def vue_groupes(self):
        r=super().vue_groupes()
        if self.flotte:
            for x,g in zip(r,self.groupes):x["reserve"]=round(min(map(self._reserve,g.plans)),2)
        return r

    def rendre(self):
        super().rendre()
        # Le banc 3D vide les composants à la reddition. La carrière garde ses piles :
        # campagne.appliquer écrit déjà les suites du combat.
        if getattr(self.carriere,"c",None) is None:
            self.sim.prendre("composants",self.sim.stock("composants"))
