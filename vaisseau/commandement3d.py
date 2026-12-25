"""Le commandant traite les intentions et les rapports ; le bord exécute."""
from copy import deepcopy
from chantier import contenu as CT
from chantier.capacites3d import porte
from chantier.spatial3d import norme

SERVICES={"navigation":("Navigation","navigation"),"machines":("Machines et avaries","machines"),
          "intendance":("Intendance","intendance"),"medical":("Infirmerie","medecin"),
          "transmissions":("Transmissions","transmissions"),"securite":("Sécurité","securite")}
MODES={"validation":"Propose, je valide","officier":"Officier autonome","ia":"Automate","direct":"Ordres directs"}


class Commandement3D:
    def initialiser_commandement(self):
        self.delegations=dict.fromkeys(SERVICES,"validation")
        self.instructions={}
        self.propositions_bord=[]
        self.refus_bord={}
        self.sequence_bord=0

    def responsable(self,service):
        _,poste=SERVICES[service]
        if self.poste_actif(poste):return self.postes[poste]
        specialite=CT.POSTES.get(poste,{}).get("specialite")
        candidats=[(f.get("competence",0),n) for n,f in self.profils.items() if n!=self.capitaine
                    and n in self.sim.vies and self.sim.vies[n].sante>.2 and f.get("specialite")==specialite]
        return max(candidats)[1] if candidats else "Service de quart"

    def confier_service(self,service,mode):
        if service not in SERVICES or mode not in MODES:raise ValueError("Service ou mode inconnu")
        _,poste=SERVICES[service]
        if mode=="officier" and not self.poste_actif(poste):raise ValueError("Il faut un officier nommé et apte")
        if mode=="ia" and (service not in ("navigation","machines","intendance") or not self.automate_actif()):
            raise ValueError("Automate opérationnel et autorisé nécessaire")
        self.delegations[service]=mode
        self.propositions_bord=[p for p in self.propositions_bord if p["service"]!=service]
        self.sim.noter(f"Consigne de service : {SERVICES[service][0]} — {MODES[mode]}.")
        self.actualiser_commandement()

    def automate_actif(self):
        return any(m.capable and porte(m.fiche,"pilote",m.objet.type,("automate",)) for m in self.sim.machines.values())

    def autoriser_navigation(self,mode):
        if mode not in ("prudent","rapide","derive"):raise ValueError("Plan de vol inconnu")
        if not self.mission or self.mission["phase"]!="route":raise ValueError("Aucune navigation active")
        self.instructions["navigation"]=mode
        self.navigation(mode!="derive")
        self.sim.noter("Plan de vol approuvé : "+mode+".")
        self.propositions_bord=[p for p in self.propositions_bord if p["service"]!="navigation"]

    def _proposer(self,service,code,texte,raison):
        mode=self.delegations[service];_,poste=SERVICES[service]
        if mode=="direct":return
        if mode=="officier" and not self.poste_actif(poste) or mode=="ia" and not self.automate_actif():
            self.delegations[service]=mode="validation"
        if self.refus_bord.get(service+":"+code,0)>self.sim.vol.propre:return
        if any(p["service"]==service and p["code"]==code for p in self.propositions_bord):return
        self.sequence_bord+=1
        avis={"id":self.sequence_bord,"service":service,"code":code,"qui":self.responsable(service),"texte":texte,"raison":raison}
        if mode in ("officier","ia") and code in ("prudent","personnel"):self._appliquer_avis(avis)
        else:self.propositions_bord.append(avis)

    def _appliquer_avis(self,a):
        if a["code"]=="prudent":self.autoriser_navigation("prudent")
        elif a["code"]=="personnel":self.sim.regler_repas("personnel")
        elif a["code"]=="inspection":self.instructions["inspection"]=True
        else:raise ValueError("Avis périmé")
        self.sim.noter(a["qui"]+" : "+a["texte"])

    def repondre_avis(self,id_,accepter):
        a=next((x for x in self.propositions_bord if x["id"]==id_),None)
        if not a:raise ValueError("Avis périmé")
        if accepter:self._appliquer_avis(a)
        else:
            self.refus_bord[a["service"]+":"+a["code"]]=self.sim.vol.propre+3600
            self.sim.noter("Avis refusé : "+a["texte"])
        self.propositions_bord=[p for p in self.propositions_bord if p["id"]!=id_]

    def actualiser_commandement(self):
        m=self.mission;s=self.sim
        if m and m["phase"]=="route" and not m.get("auto") and not self.instructions.get("navigation") and not getattr(self,"combat",None):
            self._proposer("navigation","prudent","Autoriser le pilote à rejoindre la destination.","Poussée et retournement bornés par les capacités du bord.")
        if not m or m["phase"]!="route" or m.get("auto"):
            self.propositions_bord=[p for p in self.propositions_bord if p["service"]!="navigation"]
        if s.mode_repas=="collectif" and any(v.faim>.8 for v in s.vies.values() if v.sante>0):
            self._proposer("intendance","personnel","Passer aux repas personnels.","Plusieurs personnes ont manqué le service.")
        if (s.feux or any(s.fuites.values())) and not self.instructions.get("inspection"):
            self._proposer("machines","inspection","Demander un rapport d'avaries.","Les équipes traitent déjà l'urgence avec leurs moyens.")
        if not s.feux and not any(s.fuites.values()):
            self.propositions_bord=[p for p in self.propositions_bord if p["code"]!="inspection"]
            self.instructions.pop("inspection",None)

    def rapports_services(self):
        s=self.sim;vivants=[v for v in s.vies.values() if v.sante>0]
        ret={k:{"nom":nom,"responsable":self.responsable(k),"officier":self.poste_actif(poste),"mode":self.delegations[k]} for k,(nom,poste) in SERVICES.items()}
        ret["navigation"]["rapport"]=f"{norme(s.vol.vitesse)/1000:.2f} km/s · "+("pilote en charge" if self.mission and self.mission.get("auto") else "en attente de consigne")
        ret["machines"]["rapport"]=f"{sum(s.fuites.values())} fuite(s), {len(s.feux)} feu(x), puissance {s.reseau['servie']:.0f}/{s.reseau['demande']:.0f}, chaleur {s.chaleur:.1f}"
        ret["intendance"]["rapport"]=f"{s.stock('rations')/max(1,len(vivants)):.1f} jours de rations · {s.mode_repas} · {s.stock('eau'):.0f} L d'eau"
        ret["medical"]["rapport"]=f"{sum(v.sante<.6 for v in vivants)} personne(s) à soigner · {len(vivants)} vivants"
        ret["transmissions"]["rapport"]="Dépêches disponibles au rapport du monde"
        ret["securite"]["rapport"]="Interventions en cours" if s.feux or any(s.fuites.values()) else "Aucun incident signalé"
        return ret

    def exporter_commandement(self):
        return {"delegations":dict(self.delegations),"instructions":dict(self.instructions),
                "propositions":deepcopy(self.propositions_bord),"refus":dict(self.refus_bord),"sequence":self.sequence_bord}
    def importer_commandement(self,d):
        self.delegations.update({k:v for k,v in d.get("delegations",{}).items() if k in SERVICES and v in MODES})
        self.instructions=dict(d.get("instructions",{}));self.propositions_bord=deepcopy(d.get("propositions",[]))
        self.refus_bord=dict(d.get("refus",{}));self.sequence_bord=int(d.get("sequence",0))
