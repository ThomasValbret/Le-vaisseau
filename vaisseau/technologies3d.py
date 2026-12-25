"""Recherche et installations de la carrière, à partir de Bord et du catalogue.

Le travail exige une personne physiquement présente dans un local adapté,
alimenté et accessible. Le temps consommé est le temps propre du bord.
Aucun compteur de vie ni stock secondaire n'est créé.
"""
from copy import deepcopy
from chantier import savoir as S,contenu as CT
from technologies.catalogue import TECHNOS,INSTALLATIONS
from technologies.bord import UTILISEE,COMPRISE


class Technologies3D:
    def initialiser_technologies(self):
        self.chercheur=None
        self.installations_3d=[]

    def technologies_visibles(self):
        self.initialiser_monde()
        offres=set(S.offre(self.bord,self.lieu)) if self.amarre else set()
        return [{"id":k,"nom":TECHNOS[k].nom,"domaine":TECHNOS[k].domaine,
                 "etat":self.bord.etats.get(k,0),"installee":k in self.bord.installees,
                 "vente":k in offres,"licence":S.prix_licence(k),"influence":S.prix(k),
                 "installation":INSTALLATIONS[TECHNOS[k].installation][0],
                 "etude":k in self.bord.file,"heures":self.bord.reste.get(k),
                 "effets":TECHNOS[k].texte_vaisseau}
                for k in sorted(self.bord.visibles(),key=lambda k:(TECHNOS[k].domaine,TECHNOS[k].palier,k))]

    def _technologie(self,k):
        self.initialiser_monde()
        if k not in self.bord.visibles():raise ValueError("Technologie non connue du bord")
        return TECHNOS[k]

    def acheter_technologie(self,k):
        self._technologie(k)
        if not self.amarre or self.mission:raise ValueError("Acquisition à quai hors mission")
        if self.bord.etats.get(k):raise ValueError("Technologie déjà acquise")
        if CT.CARRIERE[self.echelon]["rang"]<S.rang(k):raise ValueError("Grade insuffisant")
        if not S.en_vente(self.bord,k,self.lieu):raise ValueError("Technologie indisponible dans ce port")
        faction=CT.LIEUX[self.lieu]["faction"];licence=S.prix_licence(k);cout=S.prix(k)
        if licence and self.sim.plan.budget<licence:raise ValueError("Crédits insuffisants")
        if not licence and self.relations.get(faction,0)<cout:raise ValueError("Influence insuffisante")
        self.bord.acquerir(k,self.lieu)
        if licence:self.sim.plan.budget-=licence
        else:self.relations[faction]-=cout
        self.sim.noter("Technologie acquise : "+TECHNOS[k].nom)

    def _equipier_technique(self,nom):
        if nom not in self.profils or nom not in self.sim.vies or self.sim.vies[nom].sante<=.2:
            raise ValueError("Équipier indisponible")
        return nom

    def etudier_technologie(self,k,nom):
        self._technologie(k);self._equipier_technique(nom)
        self.bord.ajouter(k);self.chercheur=nom
        self.sim.noter("Étude commandée : "+TECHNOS[k].nom+" · "+nom)

    def installer_technologie(self,k,nom):
        t=self._technologie(k);self._equipier_technique(nom)
        if t.installation=="monde":raise ValueError("Technologie du monde : rien à installer")
        if k in self.bord.installees or any(j["id"]==k for j in self.installations_3d):raise ValueError("Installation déjà faite ou commandée")
        niveau=S.NIVEAUX.get(t.installation,0)
        if niveau and (not self.amarre or CT.LIEUX[self.lieu]["niveau"]<niveau):raise ValueError("Chantier de niveau "+str(niveau)+" nécessaire")
        cibles=S.cibles(k)
        if cibles and not any(m.objet.type in cibles and m.objet.etat>=300 for m in self.sim.machines.values()):
            raise ValueError("Équipement cible absent")
        cout=S.composants(k)
        if self.sim.stock("composants")<cout:raise ValueError(f"{cout} composants nécessaires")
        # Même validation du savoir et de l'installation que le catalogue.
        resultat=self.bord.installer(k,self.amarre)
        self.bord.installees.discard(k)
        self.sim.prendre("composants",cout)
        heures=resultat["heures"]*(2 if self.bord.etats.get(k)==UTILISEE else 1)
        self.installations_3d.append({"id":k,"nom":nom,"reste":float(heures),"niveau":niveau})
        self.sim.noter("Installation commandée : "+t.nom)

    def _travail_technique(self,nom,types):
        """Une place réelle, occupée uniquement lorsque les besoins et ordres le permettent."""
        g=self.sim.plan.gens.get(nom);v=self.sim.vies.get(nom)
        if not g or not v or v.sante<=.2 or g.protection:return 0.
        if v.tache not in ("veille","attente","ordre accompli","étude","installation") or v.ordre is not None:return 0.
        choix=[]
        for m in self.sim.machines.values():
            if m.objet.type not in types or not m.capable or not self.sim.respirable(m.case):continue
            ch=self.sim.chemin(g.case,m.case)
            if ch:choix.append((len(ch),m.uid,m))
        if not choix:return 0.
        _,_,m=min(choix)
        if g.case!=m.case:
            self.sim.ordonner(nom,m.case);return 0.
        return m.service

    def avancer_technologies(self,dt):
        if self.bord is None:return
        occupes=set();change=False
        for j in list(self.installations_3d):
            n=j["nom"]
            if n in occupes or j["niveau"] and not self.amarre:continue
            f=self._travail_technique(n,("atelier","archive") if not j["niveau"] else ("atelier",))
            if not f:continue
            occupes.add(n);self.sim.vies[n].tache="installation";j["reste"]-=dt/3600*f
            if j["reste"]<=1e-9:
                self.bord.installees.add(j["id"]);self.installations_3d.remove(j);change=True
                self.sim.noter("Installation achevée : "+TECHNOS[j["id"]].nom)
        n=self.chercheur
        if n and n not in occupes and self.bord.file:
            f=self._travail_technique(n,("archive",))
            if f:
                self.sim.vies[n].tache="étude"
                for genre,k in self.bord.etudier(dt/3600*f,n):
                    self.sim.noter(f"Recherche : {genre} · {k}");change=True
        if change:self.sim.appliquer_technologies(S.effets(self.bord))

    def exporter_technologies(self):
        return {"chercheur":self.chercheur,"installations":deepcopy(self.installations_3d)}

    def importer_technologies(self,d):
        self.chercheur=d.get("chercheur")
        self.installations_3d=deepcopy(d.get("installations",[]))
