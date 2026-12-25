"""Banc du moteur 3D. Ce n'est pas la partie du joueur.

Le lancement ouvre la carrière hybride. `Partie3D` reste pour les essais du volume.
Le contenu historique (noms, fiches, récit) reste utilisable comme donnée.
Aucun appel à Carriere, Jeu, quarts.avancer ou au moteur web.
"""
import json
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from math import sqrt,isfinite

from chantier import contenu as CT
from chantier.missions import MISSIONS, COURRIERS
from chantier import histoire as H
from .strategie3d import Strategie3D
from .navigation3d import Navigation3D,MU_SOLEIL,R_SOLEIL
from chantier.spatial3d import ChampCentral
from chantier.spatial3d import (Plan3D,Vol3D,Objet,Cellule,Surface,Personne,AXES,
    G,ZERO,PAS,add,sub,mul,dot,cross,unit,norme,qrot)
from chantier.simulation3d import Simulation3D,M_AIR
from chantier.capacites3d import fiche
from chantier import parois as PA

UA=149597870700.
FORMAT="le-vaisseau-3d"
VERSION=1


def masse_tuile(f,materiau):
    return (f.get("volume",0)*CT.MATERIAUX[materiau]["densite"]+f.get("composants",0)*.5)*1000


def objet(type_,face,capacites=None):
    f=CT.TUILES[type_];m=f["materiaux"][0]
    return Objet(f["nom"],face,0,"arrime",type_,masse_tuile(f,m),materiau=m,capacites=capacites or {})


def inertie(plan,masse):
    x,y,z=[max(2.,(b-a+1)*PAS) for a,b in plan.bornes()]
    return tuple(masse*d/12 for d in (y*y+z*z,x*x+z*z,x*x+y*y))


def la_parole(graine):
    """Refonte provisoire du garant : trois ponts axiaux, pas une extrusion 2D."""
    p=Plan3D();p.budget=1500;p.sol=(-1,0,0)
    for x in range(3):
        for y in range(6):
            for z in range(4):
                c=(x,y,z)
                p.cases[c]=Cellule(nom=("Commandement","Vie commune","Machines")[x],compartiment=str(x))
    for c,cell in p.cases.items():
        cell.surfaces=[Surface(mul(d,-1),sorte="coque") for d in AXES if add(c,d) not in p.cases]
        if not cell.surface((-1,0,0)):cell.surfaces.append(Surface((-1,0,0),sorte="pont"))
    # Une cage d'échelle relie les trois ponts. Les deux côtés des trappes sont ouverts.
    for x in (0,1):
        p.cases[x,0,0].surfaces=[s for s in p.cases[x,0,0].surfaces if s.normale!=(-1,0,0)]
    p.cases[0,0,0].type="porte"
    p.cases[1,0,0].type="porte"
    trappes=[]
    for x in range(3):
        for z in range(4):
            trappes.append(((x,0,z),(0,0,1)))
            trappes.append(((x,0,z),(0,0,-1)))
    PA.completer_planchers(p,ouvertures=trappes)
    montage={
        (0,1,1):"pilotage",(0,2,1):"pilotage",(0,3,1):"transmissions",(0,4,1):"archive",
        (0,1,2):"medical",(0,2,2):"sanitaires",(0,3,2):"recycleur",(0,4,2):"cabine",
        (1,1,1):"couchette",(1,2,1):"couchette",(1,3,1):"couchette",
        (1,4,1):"couchette",(1,5,1):"couchette",(1,1,2):"cuisine",
        (1,2,2):"carre",(1,3,2):"sanitaires",(1,4,2):"recycleur",
        (1,5,2):"soute",(1,5,3):"soute",(1,4,3):"soute",(1,3,3):"soute",(1,2,3):"couchette",
        (2,1,1):"reacteur",(2,4,2):"reacteur",(2,2,1):"reservoir",
        (2,3,2):"reservoir",(2,1,2):"atelier",(2,4,1):"recycleur",
        (2,2,2):"reservoir_gaz",
    }
    for c,k in montage.items():p.cases[c].objets.append(objet(k,(-1,0,0)))
    for y in (1,4):
        for z in (0,3):
            c=(3,y,z);o=objet("moteur",(-1,0,0),{"axe":[-1,0,0]})
            p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
            c=(-1,y,z);o=objet("radiateur",(1,0,0))
            p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    # Jets d'attitude de départ : paramètres de prototype déclarés explicitement.
    # Les axes opposés et bras de levier permettent couple et translation.
    for x in (0,2):
        for y in (-1,6):
            for z in (0,3):
                n=(0,1 if y==-1 else -1,0);c=(x,y,z)
                o=objet("tuyeres_froides",n,{"axe":list(n),"angle":75,"ejection":.65,"carburant":"gaz"})
                p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    c=(0,-1,1);o=objet("capteur",(0,1,0));p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    # Équipement de série du playtest : stocks attachés à des installations réelles.
    for c,k,face in (((0,-1,2),"lance_missiles",(0,1,0)),((2,6,2),"antimissile",(0,-1,0))):
        o=objet(k,face);p.cases[c]=Cellule("exterieur",o.materiau,o.nom,1000,objets=[o])
    n=int.from_bytes(sha256(str(graine).encode()).digest()[:8],"big")
    capitaine=CT.PRENOMS[n%len(CT.PRENOMS)]+" "+CT.NOMS[n//100%len(CT.NOMS)]
    profils=deepcopy(CT.EQUIPAGE);profils[capitaine]={"grade":"sous-lieutenant","specialite":"navigation","competence":700,"technique":200}
    for i,nom in enumerate(profils):
        p.gens[nom]=Personne(nom,(1,1+i%5,1+i//5),(-1,0,0))
    p.gens[capitaine].case=(0,1,1)
    # Dix protections arrimées sur des faces distinctes, sans écraser les meubles.
    places=[(0,y,z) for y in range(1,6) for z in (0,3)]
    for c in places:
        cell=p.cases[c]
        if not cell.objets:
            cell.objets.append(Objet("Fauteuil à accélération",(-1,0,0),300,"renforce","fauteuil",120))
    PA.marquer(p,sol=(-1,0,0))
    poids=[];ergols={}
    masses=PA.masses_volume(p)
    for c,cell in p.cases.items():
        poids.append((c,masses[c]))
        for o in cell.objets:
            f=fiche(o)
            if f.get("carburant") and f.get("tonnes"):ergols[f["carburant"]]=ergols.get(f["carburant"],0)+1000*f["tonnes"]
    sec=PA.masse_seche_banc(p,len(p.gens),3000)
    total=sum(m for _,m in poids) or 1
    p.origine=tuple(sum(c[i]*PAS*m for c,m in poids)/total for i in range(3))
    v=Vol3D(sec,ergols,inertie(p,sec+sum(ergols.values())))
    sim=Simulation3D(p,v,{"rations":480,"eau":960,"air":M_AIR*12,"medicaments":20,"composants":30,"extincteur":4,"missile:penetrant":10,"missile:leurre":2,"antimissiles":12,"leurres":4})
    sim.noter("Prise de commandement du garant La Parole. Trois ponts axiaux ; démarrage à quai.")
    return sim,capitaine,profils


class Partie3D(Strategie3D,Navigation3D):
    def __init__(self,sim,graine="parole",capitaine="",profils=None,lieu="Terre",relations=None,acte=0,echelon=0):
        self.sim=sim;self.graine=str(graine);self.capitaine=capitaine
        self.profils=deepcopy(profils or {});self.lieu=lieu
        self.relations=dict(relations or {"ONU":10,"Lune":0})
        self.acte=int(acte);self.echelon=int(echelon);self.service=0;self.drapeaux=[]
        self.mission=None;self.archive=None;self.fichier=None
        self.initialiser_strategie()
        self.initialiser_navigation()
        self.combat=None
        self.fin_partie=None
        self.dernier_combat=None

    @classmethod
    def nouvelle(cls,graine="parole"):
        sim,cap,profils=la_parole(graine)
        p=cls(sim,graine,cap,profils)
        p.placer_a_quai()
        return p

    @property
    def grade(self):
        return CT.CARRIERE[max(0,min(self.echelon,len(CT.CARRIERE)-1))]["nom"]

    def offre(self):
        # Les cinq missions écrites sont prioritaires, dans leur ordre.
        m=MISSIONS[self.acte] if self.acte<len(MISSIONS) else None
        if m and self.lieu==m["de"] and self.echelon>=m.get("grade",0):
            return deepcopy(m)
        if m and self.lieu!=m["de"] and ((self.lieu,m["de"]) in CT.DISTANCES or (m["de"],self.lieu) in CT.DISTANCES):
            vers=m["de"]
        else:
            # Au-delà du premier acte, le monde produit ses propres missions.
            if self.acte>=len(MISSIONS):
                self.initialiser_monde()
                h=H.mission(self.monde,self.lieu,self.monde["mois"],{n:f for n,f in self.profils.items() if n!=self.capitaine})
                if h:return h
            autres=[k for k in CT.LIEUX if k!=self.lieu and ((self.lieu,k) in CT.DISTANCES or (k,self.lieu) in CT.DISTANCES)]
            if not autres:return None
            vers=autres[(len(self.accomplies)+self.acte)%len(autres)]
        return {"id":"courrier_3d","titre":"Courrier de liaison","de":self.lieu,"vers":vers,
                "ordre":COURRIERS[(len(self.accomplies)+self.acte)%len(COURRIERS)],"indemnite":600,"etapes":[]}

    def partir(self):
        if self.fin_partie:raise ValueError("Partie terminée")
        if self.combat:raise ValueError("Combat en cours")
        if self.mission:raise ValueError("Mission déjà engagée")
        if self.repere=="solaire" and not self.amarre:raise ValueError("Accostez avant de prendre une mission")
        if self.repere=="local" and norme(self.sim.vol.vitesse)>2:raise ValueError("Stabilisez le vaisseau avant le départ")
        m=self.offre()
        if not m:raise ValueError("Aucune liaison disponible")
        dist=m.get("ua") or CT.DISTANCES.get((m["de"],m["vers"]),CT.DISTANCES.get((m["vers"],m["de"])))
        if not dist:raise ValueError("Distance non définie")
        passagers=[]
        cabines=[x.case for x in self.sim.machines.values() if x.objet.type=="cabine" and x.capable]
        if len(cabines)<m.get("passagers",0):raise ValueError("Cabines de passagers insuffisantes")
        for i in range(m.get("passagers",0)):
            nom={"la_passagere":"Inès Okonkwo","le_temoin":"Oskar Brandt"}.get(m["id"],f"passager/{i+1}")
            self.sim.plan.gens[nom]=Personne(nom,cabines[i],self.sim.plan.axe)
            passagers.append(nom)
        self.sim.reconcilier()
        if self.repere=="local":self.placer_a_quai()
        self.amarre=False
        self.sim.vol.champ=ChampCentral(MU_SOLEIL,R_SOLEIL)
        depart=self.sim.vol.position
        port=None if m.get("ua") else m["vers"]
        cible=self.position_port(port) if port else add(depart,mul(unit(depart),dist*UA))
        dist=norme(sub(cible,depart))/UA
        self.mission={"contenu":m,"depart":depart,"cible":cible,"port_cible":port,
                      "phase":"route","auto":False,"etape":0,"faites":[],"reprise":"route",
                      "passagers":passagers,"retour":False,"attente":0.,"distance_initiale":dist*UA,
                      "debut_propre":self.sim.vol.propre}
        self.instructions.pop("navigation",None)
        self.sim.noter(f"Ordre de mission : {m['titre']} vers {m['vers']}. Distance actuelle {dist:g} UA.")
        self._decision("depart","route")
        self.actualiser_commandement()

    def _etapes(self,moment):
        m=self.mission
        return [(i,e) for i,e in enumerate(m["contenu"].get("etapes",())) if e["moment"]==moment and i not in m.get("faites",[]) and (not e.get("si") or e["si"] in self.drapeaux)]

    def _decision(self,moment,reprise):
        candidats=self._etapes(moment)
        if not candidats:return False
        i,e=candidats[0];m=self.mission
        m["etape"]=i;m["phase"]="decision";m["reprise"]=reprise
        m["auto_avant"]=m.get("auto",False);m["auto"]=False
        self.sim.arreter()
        for d in e.get("decouvre",[]):
            if d not in self.decouvertes:self.decouvertes.append(d)
        self.sim.noter("Décision du capitaine : "+e["texte"])
        return True

    def refus_choix(self,i):
        if not self.mission or self.mission["phase"]!="decision":return "Aucune décision"
        choix=self.mission["contenu"]["etapes"][self.mission["etape"]]["choix"]
        if not isinstance(i,int) or not 0<=i<len(choix):return "Choix inexistant"
        o=choix[i]
        if o.get("si") and o["si"] not in self.drapeaux:return "Condition narrative absente"
        if o.get("poste") and not self.poste_actif(o["poste"]):return "Poste vacant : "+o["poste"]
        k=o.get("exige")
        if k and not (any(x.capable and x.objet.type==k for x in self.sim.machines.values()) or
                      any(cell.type==k and cell.accessible for cell in self.sim.plan.cases.values())):return "Équipement indisponible : "+k
        return ""

    def navigation(self,actif=True):
        if not self.mission or self.mission["phase"]!="route":raise ValueError("Aucune route active")
        self.mission["auto"]=bool(actif)
        if not actif:self.sim.arreter()

    def distance(self):
        return norme(sub(self.mission["cible"],self.sim.vol.position)) if self.mission else 0.

    def _guidage(self):
        if not self.mission or not self.mission["auto"] or self.mission["phase"]!="route":return
        v=self.sim.vol
        if self.rendez_vous():
            self._arriver();return
        # Contrôle de rapprochement à freinage anticipé. La rotation est commandée
        # par les jets réels, jamais imposée gratuitement au quaternion.
        max_force=sum(p.poussee for p in v.propulseurs if p.carburant in v.ergols and v.ergols[p.carburant]>0 and dot(p.axe,self.sim.plan.axe)>.9)
        plafond=.7*G if self.instructions.get("navigation")=="rapide" else .2*G
        a=min(plafond,max_force/max(1.,v.masse)*.6)
        if a<1e-8:
            self.sim.arreter();return
        delta=sub(self.point_guidage(a),v.position);d=norme(delta)
        n=unit(delta) if d>1e-8 else (1,0,0)
        # Marge d’inversion et de stabilisation de l’attitude.
        vitesse_cible=min(150000.,sqrt(max(0.,2*a*max(0.,d-300)))*.65)
        dv=sub(add(self.vitesse_cible(),mul(n,vitesse_cible)),v.vitesse)
        if norme(dv)<.05:
            self.sim.tenir(ZERO,ZERO);return
        inverse=(v.attitude[0],*mul(v.attitude[1:],-1))
        corps=unit(qrot(inverse,dv));avant=self.sim.plan.axe
        axe=cross(avant,corps)
        if dot(avant,corps)<-.99 and norme(axe)<.01:axe=unit(cross(avant,(0,0,1) if abs(avant[2])<.9 else (0,1,0)))
        omega=mul(axe,.035)
        accel=mul(avant,min(a,norme(dv)/10)) if dot(avant,corps)>.999 and norme(v.omega)<.01 else ZERO
        self.sim.tenir(accel,omega)

    def _arriver(self):
        self.sim.arreter();m=self.mission
        # Tous les événements de route applicables doivent être traités,
        # même si le joueur a rejoint directement le point de rendez-vous.
        if self._decision("route","limite"):return
        if m["contenu"].get("ua") and not m.get("retour"):
            m["retour"]=True;m["phase"]="route"
            if self.repere=="solaire":m["port_cible"]=m["contenu"]["vers"];self.actualiser_cible()
            else:m["cible"]=tuple(m["depart"])
            self.sim.noter("Fin de l'escorte extérieure. Cap retour.")
            return
        self.lieu=m["contenu"]["vers"];m["auto"]=False
        if self.repere=="solaire":self.placer_a_quai()
        if not self._decision("arrivee","arrivee"):self._terminer()

    def _terminer(self):
        m=self.mission["contenu"];self.sim.plan.budget+=m["indemnite"]
        canonique=self.acte<len(MISSIONS) and m["id"]==MISSIONS[self.acte]["id"]
        if canonique:self.acte+=1
        self.accomplies.append(m["id"])
        self.eclats+=1
        if self.echelon==0 and canonique:self.echelon=1;self.eclats=max(0,self.eclats-1)
        if m.get("fait") is not None and self.monde is not None:H.fait(self.monde,m["fait"])["porte"]=True
        for n in self.mission.get("passagers",[]):
            if n in self.sim.vies:
                self.absents[n]={"lieu":self.lieu,"etat":"débarqué" if self.sim.vies[n].sante>0 else "décédé"}
                self.sim.plan.gens.pop(n,None)
        for f in self.profils.values():f["missions"]=f.get("missions",0)+1
        self.sim.reconcilier();self.sim.noter(f"Mission accomplie : {m['indemnite']} crédits.")
        self.mission=None
        self.instructions.pop("navigation",None)
        self.actualiser_commandement()

    def choisir(self,i):
        refus=self.refus_choix(i)
        if refus:raise ValueError(refus)
        m=self.mission;e=m["contenu"]["etapes"][m["etape"]];o=e["choix"][i];eff=o["effets"]
        inconnus=set(eff)-{"rel","service","credits","drapeau","jours","choc","debarque","confiance","confiance_tous",
                           "monde","parole","savoir","reveler","echo","echo_clos"}
        if inconnus:raise ValueError("Effets non portés : "+", ".join(sorted(inconnus)))
        if self.sim.plan.budget+eff.get("credits",0)<0:raise ValueError("Crédits insuffisants pour cette décision")
        for k,v in eff.get("rel",{}).items():self.relations[k]=self.relations.get(k,0)+v
        self.service+=eff.get("service",0);self.sim.plan.budget+=eff.get("credits",0)
        if eff.get("drapeau") and eff["drapeau"] not in self.drapeaux:self.drapeaux.append(eff["drapeau"])
        if eff.get("choc"):self.choc_narratif(eff["choc"])
        for n,f in self.profils.items():
            delta=eff.get("confiance_tous",0)
            if eff.get("confiance") and eff["confiance"][0]==n:delta+=eff["confiance"][1]
            if delta:f["confiance"]=max(0,min(1000,f.get("confiance",600)+delta))
        if m["contenu"].get("fait") is not None:
            self.initialiser_monde();H.appliquer(self.monde,eff,m["contenu"]["fait"])
        if eff.get("debarque"):
            n=eff["debarque"]
            if n!=self.capitaine and n in self.sim.plan.gens:
                self.absents[n]={"lieu":"Aurore","profil":self.profils.pop(n,{}),"vie":self.sim.vies[n].__dict__.copy()}
                del self.sim.plan.gens[n]
                self.postes={k:v for k,v in self.postes.items() if v!=n}
                if self.bord:self.bord.perdre(n)
        if eff.get("drapeau")=="mediatrice_morte" and "Inès Okonkwo" in self.sim.vies:
            self.sim.vies["Inès Okonkwo"].sante=0.
        self.sim.reconcilier()
        self.sim.noter(o["suite"]);m.setdefault("faites",[]).append(m["etape"])
        m["attente"]=m.get("attente",0.)+eff.get("jours",0)*86400
        m["phase"]="route"
        m["auto"]=m.get("auto_avant",False)
        if not m["attente"]:self._reprendre_decision(e["moment"],m.get("reprise","arrivee"))
        else:
            m["phase"]="attente"
            m["apres_attente"]=[e["moment"],m.get("reprise","arrivee")]
            self.sim.arreter()

    def _reprendre_decision(self,moment,reprise):
        if reprise=="route":
            if moment=="depart":self._decision("depart","route")
        elif reprise=="limite":self._arriver()
        else:
            if not self._decision("arrivee","arrivee"):self._terminer()

    def engager_combat(self,adversaire="chasseur"):
        from .combat3d import Combat3D
        if self.combat:raise ValueError("Combat déjà engagé")
        if self.amarre:raise ValueError("Combat spatial : appareillez d’abord")
        if self.mission and self.mission["phase"]=="decision":raise ValueError("Décision de mission en attente")
        if self.mission:self.mission["auto"]=False
        self.sim.arreter();self.combat=Combat3D(self,adversaire)
        self.sim.noter("Branle-bas de combat : "+adversaire)

    def terminer_combat(self):
        if not self.combat or not self.combat.fin:raise ValueError("Combat non terminé")
        self.combat.solder_drones()
        b=self.combat;self.dernier_combat={"issue":b.fin,"bilan":b.retour()}
        self.sim.arreter();self.sim.mode_radiateurs="sortis";self.sim.priorite_reparation=""
        if b.fin=="perdu":self.fin_partie="Vaisseau perdu"
        if b.fin in ("perdu","reddition"):
            self.mission=None;self.instructions.pop("navigation",None)
        else:
            self.instructions.pop("navigation",None)
        self.combat=None;self.sim.noter("Fin du combat : "+b.fin)
        self.actualiser_commandement()

    def avancer(self,dt):
        if not isfinite(dt) or not 0<dt<=3600:raise ValueError("Pas de temps invalide")
        if self.fin_partie:raise ValueError(self.fin_partie)
        if self.combat:
            if self.combat.fin:
                self.combat.rappel_apres_combat(max(1,min(60,int(dt))))
                return self.sim.tableau()
            r=self.combat.avancer(max(1,min(60,int(dt))))
            self.combat.pause=r["pause"];self.avancer_monde()
            return self.sim.tableau()
        restant=dt
        while restant>1e-9:
            m=self.mission
            if m and m["phase"]=="decision":break
            h=min(5.,restant)
            if self.amarre:self.placer_a_quai()
            if m and m.get("attente",0)>0:
                h=min(h,m["attente"]);self.sim.arreter();self.sim.avancer(h);restant-=h
                if self.amarre:self.placer_a_quai()
                self.actualiser_cible()
                m["attente"]-=h;self.avancer_monde();self.avancer_technologies(h);self.avancer_drones(h)
                if m["attente"]<=1e-9:
                    moment,reprise=m.pop("apres_attente");m["phase"]="route"
                    self._reprendre_decision(moment,reprise)
                continue
            self.actualiser_cible()
            if m and not m["contenu"].get("ua"):
                route=[(i,e) for i,e in enumerate(m["contenu"].get("etapes",())) if e["moment"]=="route"]
                candidats=self._etapes("route")
                if candidats:
                    rang=next(j for j,(i,e) in enumerate(route) if i==candidats[0][0])
                    seuil=(rang+1)/(len(route)+1)
                    if 1-self.distance()/max(1.,m.get("distance_initiale",self.distance()))>=seuil:
                        self._decision("route","route");break
            self._guidage()
            if m is not None and (self.mission is not m or self.mission["phase"]=="decision"):break
            self.sim.avancer(h);restant-=h
            if self.amarre:self.placer_a_quai()
            self.avancer_monde();self.avancer_technologies(h);self.avancer_drones(h);self.actualiser_cible()
            self.actualiser_commandement()
            if self.mission and self.mission["phase"]=="route" and self.acte>0 and not self.mission.get("rencontre_verifiee") and self.sim.vol.propre-self.mission.get("debut_propre",0)>=3600:
                from .combat import rencontre
                self.mission["rencontre_verifiee"]=True
                adversaire=rencontre(H.tirage(self.graine,"rencontre3d",self.acte,int(self.sim.vol.propre//3600))%1000,0)
                if adversaire:self.engager_combat(adversaire);break
            if self.mission and self.mission["phase"]=="route" and self.rendez_vous():
                self._arriver();break
        return self.sim.tableau()

    def exporter(self):
        if self.combat:raise ValueError("Terminez le combat avant de sauvegarder, comme dans le playtest historique.")
        return {"format":FORMAT,"version":VERSION,"simulation":self.sim.exporter(),"graine":self.graine,
                "capitaine":self.capitaine,"profils":self.profils,"lieu":self.lieu,"relations":self.relations,
                "acte":self.acte,"echelon":self.echelon,"service":self.service,"drapeaux":self.drapeaux,
                "mission":self.mission,"archive":self.archive,"strategie":self.exporter_strategie(),"navigation":self.exporter_navigation(),"fin_partie":self.fin_partie,"dernier_combat":self.dernier_combat}

    @classmethod
    def importer(cls,d):
        if d.get("format")==FORMAT:
            if d.get("version")!=VERSION:raise ValueError("Version de partie inconnue")
            p=cls(Simulation3D.importer(d["simulation"]),d["graine"],d["capitaine"],d["profils"],
                d["lieu"],d["relations"],d["acte"],d["echelon"])
            p.service=d["service"];p.drapeaux=d["drapeaux"];p.mission=d["mission"];p.archive=d.get("archive")
            p.importer_strategie(d.get("strategie",{}))
            p.importer_navigation(d.get("navigation",{}))
            p.fin_partie=d.get("fin_partie");p.dernier_combat=d.get("dernier_combat")
            if p.mission:
                p.mission.setdefault("faites",list(range(p.mission.get("etape",0))))
                p.mission.setdefault("distance_initiale",norme(sub(p.mission["cible"],p.mission["depart"])))
            return p
        if d.get("format")=="vaisseau-3d":
            sim=Simulation3D.importer(d["simulation"]) if "simulation" in d else Simulation3D(Plan3D.importer(d["plan"]),Vol3D.importer(d["vol"]))
            p=cls(sim,capitaine=next(iter(sim.plan.gens),""));p.sim.noter("Projet 3D antérieur importé.")
            return p
        if "vaisseau" not in d or "graine" not in d:raise ValueError("Sauvegarde inconnue")
        if d.get("mission"):raise ValueError("Migration 2D en vol non disponible : conserver l'archive et importer une escale.")
        plan=d["vaisseau"];q=d.get("vie",{}).get("quarts",{})
        profils=deepcopy(d.get("equipage",{}));cap=d.get("capitaine",{});nom=cap.get("nom","Capitaine");profils[nom]=cap
        gens=[{"nom":n,"case":q.get("gens",{}).get(n,{}).get("case")} for n in profils]
        p3=Plan3D.historique(plan,gens,d.get("credits",0))
        accessibles=[c for c,cell in p3.cases.items() if cell.accessible]
        if not accessibles:raise ValueError("Aucun volume habitable à importer")
        for i,n in enumerate(profils):
            if n not in p3.gens:p3.gens[n]=Personne(n,accessibles[i%len(accessibles)])
        sec=80*len(profils);ergols={}
        for t in plan["tuiles"]:
            f=CT.TUILES[t["type"]];sec+=masse_tuile(f,t["materiau"])
            if t["etat"]>=300 and f.get("tonnes") and f.get("carburant"):ergols[f["carburant"]]=ergols.get(f["carburant"],0)+f["tonnes"]*1000
            if t["couche"]=="equipement" and (f.get("poussee") or f.get("jet")):
                c=(t["x"],t["y"],t.get("z",0))
                for o in p3.cases[c].objets:
                    if o.type==t["type"]:o.capacites["axe"]=[-1,0,0]
        stocks={}
        for pile in q.get("objets",{}).get("piles",[]):
            k=pile["objet"];stocks[k]=stocks.get(k,0)+pile["nombre"]
        sim=Simulation3D(p3,Vol3D(max(1.,sec),ergols,inertie(p3,max(1.,sec)+sum(ergols.values()))),stocks)
        p=cls(sim,d["graine"],nom,profils,d.get("lieu","Terre"),d.get("relations"),d.get("acte",0),d.get("echelon",d.get("rang",0)))
        p.archive=deepcopy(d);p.service=d.get("service",0);p.drapeaux=d.get("drapeaux",[])
        sim.noter("Import 2D à quai : plan conservé comme tranche, états stratégiques d'origine archivés dans le fichier.")
        return p

    @classmethod
    def charger(cls,fichier):
        p=cls.importer(json.loads(Path(fichier).read_text(encoding="utf-8")));p.fichier=str(fichier);return p

    def sauver(self,fichier):
        f=Path(fichier);tmp=f.with_suffix(f.suffix+".tmp")
        tmp.write_text(json.dumps(self.exporter(),ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
        tmp.replace(f);self.fichier=str(f)
