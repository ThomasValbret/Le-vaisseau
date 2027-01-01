"""Tactique Honor Harrington, raccordée au vaisseau et à son unique horloge.

Le moteur espace conserve salves, croisement, capteurs, pupitres et IA.
La position tactique du bord est une projection du mouvement Vol3D.
Les états de module et de personne sont des lectures du bord, les pertes
sont écrites immédiatement dans les objets et les personnes réels.
"""
from math import atan2,degrees,hypot,sqrt
from .escadrille import PLACE
from .espace import TUBES_AFFUT,Bataille,POUSSEE_COMBAT,MISSILES,PAS,PUPITRES,armes_du_bord
from .moteur import Partie,clamp,ECHELLE,OrdreInvalide
from .registre_bord import RegistreBord
from chantier import acceleration as AC, operateurs as OP
from .sauvegarde import TUILE_DU_MODULE,METIERS,PROFANE,equiper,est_du_module
from .arsenal import permis,choisir_tourelles
from .regards import equipement
from . import scenario as S
from chantier.spatial3d import G,ZERO,qrot,unit,dot,cross,sub,add,mul,norme
from chantier.personnes import au_combat, de
from chantier import bord3d as B3
from chantier import horloge as H
from chantier import identifiants as IDS
from chantier import branle_bas as BR
from chantier import quarts as Q
from chantier import capacites3d as CAP
from chantier import liaisons as CO
from chantier import machines as M
from chantier import munitions as MU
from chantier import echeances_armes as EA
from chantier import tourelles as TU
from chantier import cadences_defense as CD
from chantier import drones_monde as DM
from chantier import contre_mesures as CM
from chantier import tirs_directs as TD, pistes_spatiales as PS, registre_spatial as RS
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
        carriere_depart=getattr(partie,"c",None)
        if carriere_depart is not None:
            p=RegistreBord(carriere_depart,self._module)
        else:
            p=Partie(f"{partie.graine}|combat|{s.vol.propre:.0f}")
            modele=p.equipage[next(iter(p.equipage))]
            p.equipage={}
            for i,(nom,v) in enumerate(s.vies.items(),1):
                f=partie.profils.get(nom,{})
                metier=f.get("specialite","passager");talent=int(f.get("competence",150))
                p.equipage[i]={**modele,"nom":nom,"role":metier,"sante":clamp(v.sante*1000),
                    "fatigue":clamp(v.fatigue*1000),"confiance":clamp(f.get("confiance",550)),
                    "competences":{"technique":clamp(au_combat(f,"technique",int(f.get("technique",150)))),
                        **{k:clamp(au_combat(f,k,talent if metier in ms else PROFANE)) for k,ms in METIERS.items()}}}
            p.pieces=int(s.stock("composants"))
            p.modules={k:self._module(k) for k in TUILE_DU_MODULE}
        self.ids_montures=[m.uid for m in s.machines.values() if CAP.porte(m.fiche,"arme",m.objet.type,("arme",))]
        lanceurs=[m for m in s.machines.values() if m.objet.type!="magasin_munitions" and CAP.porte(m.fiche,"missiles",m.objet.type,("lance_missiles","affut_missiles"))]
        affuts=[m.uid for m in lanceurs if m.objet.type=="affut_missiles" for _ in range(TUBES_AFFUT)]
        self.ids_tubes=[m.uid for m in lanceurs if m.objet.type!="affut_missiles" for _ in range(3)]+affuts   # les orientables à la fin, voir espace.py
        orientables=len(affuts)
        self.ids_radiateurs=[m.uid for m in s.machines.values() if m.fiche.get("evacue")]
        def n(champ, repli):
            return sum(m.capable and CAP.porte(m.fiche, champ, m.objet.type, repli) for m in s.machines.values())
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
            hist=armes_du_bord(carriere.exporter(avec_activite=False),SA.titres(carriere.societe,SA.BORD))
            supports = TU.supports_bord(carriere)
            from .espace import armement as choix_armement
            montures = choisir_tourelles(len(supports), frozenset(hist["sues"]), hist["titres"],
                                         choix_armement(carriere.exporter(avec_activite=False))["tourelles"])
            self._supports_montures = TU.repartir(montures, supports)
            # Un index de tableau n'est jamais l'identité de son matériel.
            self.ids_montures = [supports[g[0]]["machine"].uid if g and supports[g[0]]["machine"] else None
                                 for g in self._supports_montures]
            tubes_migres=bool(lanceurs)
            hangars_migres=any(CAP.porte(m.fiche,"drones",m.objet.type,("hangar",)) for m in s.machines.values())
            # Une machine absente n'est pas une machine détruite. On ne reprend
            # le catalogue historique que tant que le volume n'a pas encore l'arme.
            if not tubes and not tubes_migres:
                tubes,orientables=hist["tubes"],hist["orientables"]
            charges=hist["charges"] or charges
            sues=frozenset(hist["sues"]) or sues
            # La réserve de carrière est l'état canonique : voir chantier/munitions.py.
            _,options,_=equiper(carriere.exporter(avec_activite=False),exercice=False)
            missiles,antimissiles,leurres=(options[k] for k in ("missiles","antimissiles","leurres"))
            ammo=dict(hist["soute"])
            # Le stock typé déjà acquis ne dépend pas du choix d'armement de ce calcul.
            pesee=AC.VueAcceleration(carriere)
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
            bord["titres"]=hist["titres"]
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
            antimissiles=antimissiles,tourelles=len(montures),armement=armement,
            horloge=(lambda: H.instant_du_pas(carriere)) if carriere is not None else None,**mission)
        if carriere is not None:
            self._charges_bord = list(charges)
            self._echeances_communes = True
            self._actualiser_echeances()
            MU.constater(carriere, self.soute)
            self._stocks_reels()
        self._ids_drones={id(plan):uid for (uid,_),plan in zip(appareils,self.flotte)}
        self._drones_init=list(self.flotte)
        for plan in self.flotte:
            d=partie.drones_3d[self._ids_drones[id(plan)]]
            for k,n in d["coups"].items():self._coups[id(plan),k]=n
        self.ids_montures=self.ids_montures[:len(self.montures)]
        if carriere is not None:
            self._montures_communes = True
            self._reprendre_montures_tiers()
            self._reprendre_defense()
            self._leurres_communs = True
            self._reprendre_leurres()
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
            H.reprendre(carriere)
            B3.suivre_vol(carriere, 0.0, piloter=False)
        self.evenements_bord = []
        self.origine=s.vol.position;self.temps_origine=s.vol.temps
        self._parois_dites = {}           # {module: dizaine de % déjà annoncée}, pour ne pas le redire à chaque obus
        self.ex=unit(qrot(s.vol.attitude,s.plan.axe))
        ref=(0,0,1) if abs(self.ex[2])<.9 else (0,1,0)
        self.ey=unit(cross(ref,self.ex))
        self.vref=sub(s.vol.vitesse,mul(self.ex,self.nous.vx*1000))
        self.pause=True
        self._vu_journal=0
        self.ancrage = None
        etat = (mission.get("geometrie") or {}).get("ancrage")
        if carriere is not None and (carriere.vie.get("solaire") or {}).get("vol_solaire"):
            from .ancrage import Ancrage, capturer
            from societe import navires as N
            coque = self.adversaires[0].gabarit.get("coque")
            if etat is None and coque and (n := N.voyage(carriere.societe, coque)):
                etat = capturer(carriere, n)
            if etat and coque == etat["coque"]:
                self.ancrage = Ancrage(self, etat)
                from .projectiles_registre import SalvesRegistre
                self.salves = SalvesRegistre(self, self.ancrage.repere)
                self._initialiser_pistes_monde()
                self._reprendre_coques_monde()
                if all(a in self.ancrage.acteurs for a in self.batiments):
                    from .contres_registre import ContresRegistre
                    self.contres = ContresRegistre(self)
        if carriere is not None:
            from .leurres_registre import SosiesRegistre
            self.sosies = SosiesRegistre(self)
        self._relire()
        if carriere is not None:
            self.suivre_postes()

    def _id_monde(self, acteur):
        if getattr(self, "ancrage", None) is None:
            return None
        return "bord" if acteur is self.bord else self.ancrage.acteurs.get(acteur)

    def _relever_piste_monde(self, observateur, cible, qualite, source):
        o, x = self._id_monde(observateur), self._id_monde(cible)
        if not o or not x or o == x:
            return
        c = self.carriere.c
        t = H.instant_du_pas(c)
        mesure, depart = RS.etat_cible(c, x, t), RS.etat_cible(c, o, t)
        if mesure and depart:
            PS.relever(c, o, x, mesure[0], norme(sub(mesure[0], depart[0])), qualite, source)

    def _initialiser_pistes_monde(self):
        c = self.carriere.c
        for a in self.batiments:
            ident = self._id_monde(a)
            if ident and a.apercu and PS.lire(c, "bord", ident) is None:
                self._relever_piste_monde(self.bord, a, a.solution, "contact acquis à la sélection")
        ident = self._id_monde(self.vise)
        if ident:
            TD.materialiser(c, ident)

    def _distance_piste(self, observateur, cible):
        """Le choix d'une cible lit les mesures de cet observateur."""
        o, x = self._id_monde(observateur), self._id_monde(cible)
        if not o or not x:
            return super()._distance_piste(observateur, cible)
        from .regards import PERDUE
        c = self.carriere.c
        p = PS.estimer(c, o, x)
        depart = RS.etat_cible(c, o, H.instant_du_pas(c))
        return norme(sub(p['p'], depart[0])) / 1000 if p and p['age'] < PERDUE and depart else float('inf')

    def _choisir_proie(self, m):
        a = super()._choisir_proie(m)
        if self._id_monde(m) and a and self._id_monde(a):
            if self._distance_piste(m, a) == float('inf'):
                return None
            TD.materialiser(self.carriere.c, self._id_monde(m))
            TD.materialiser(self.carriere.c, self._id_monde(a))
        return a

    def _urgence(self, a):
        if not self._id_monde(a):
            return super()._urgence(a)
        # Pas de bonus de priorité fondé sur un état de coque non mesuré.
        return self._distance_piste(self.bord, a)

    def _projection_piste(self, a):
        """Coordonnées affichables de la mesure, jamais du plan réel."""
        ident = self._id_monde(a)
        if not ident:
            return None
        p = PS.estimer(self.carriere.c, "bord", ident)
        if not p:
            return None
        from .mobile import Mobile
        r = self.ancrage.repere
        x, y, z, vx, vy, vz = r.coordonnees(p['p'], p['v'] or (0, 0, 0))
        m = Mobile(x, y, vx, vy)
        m.z, m.vz = z, vz
        return m, p

    def _vue_piste(self, a, vue):
        projection = self._projection_piste(a)
        if projection is None:
            return
        from .espace import croisement
        m, p = projection
        connue = p['v'] is not None
        t, passe = croisement(self.nous, m) if connue else (None, None)
        vue.update(x=m.x, y=m.y, z=m.z, vx=m.vx if connue else None,
                   vy=m.vy if connue else None, vz=m.vz if connue else None,
                   vitesse_connue=connue, distance=round(self.nous.distance(m)),
                   flou=max(vue.get('flou', 0), p['marge'] / 1000),
                   date_piste=p['mesure_instant'], marge_vitesse=p['marge_v'],
                   source_piste=p['source'],
                   croisement={'dans': round(t) if t is not None else None,
                               'distance': round(passe) if passe is not None else None})

    def vue_adverses(self):
        r = super().vue_adverses()
        for a in self.batiments:
            x = next((v for v in r if v['id'] == a.id), None)
            if x is not None:
                self._vue_piste(a, x)
        return r

    def tableau(self):
        r = super().tableau()
        self._vue_piste(self._a, r['lui'])
        p = self._projection_piste(self._a)
        if p:
            from math import atan2, degrees, hypot
            m, mesure = p
            dx, dy, vx, vy = self.nous.vers(m)
            r.update(distance=r['lui']['distance'],
                     vitesse=round(hypot(vx, vy), 1) if mesure['v'] is not None else None,
                     cap_lui=round(degrees(atan2(dy, dx))) % 360,
                     retard=round(r['lui']['distance'] / 299792.458, 2),
                     croisement=r['lui']['croisement'])
        return r

    def _vue_visee(self, x, a):
        with self._sur(self._de_preference(x.get('contre'))):
            p = self._projection_piste(self._a)
            if p is None:
                return super()._vue_visee(x, a)
            m, mesure = p
            # Ne pas calculer une probabilité à partir de la vitesse réelle.
            return {'contre': self._a.id if self._a is not self.vise else None,
                    'distance': round(self.nous.distance(m)), 'chance': None,
                    'piste_complete': mesure['v'] is not None}

    def _reprendre_coques_monde(self):
        """Les anciens dégâts agrégés encore dans un instantané sont versés
        une fois. Ensuite le score tactique est une projection de la coque.
        """
        if getattr(self, "ancrage", None) is None:
            return
        for a in self.batiments:
            ident = self._id_monde(a)
            q = TD.coque(self.carriere.c, ident) if ident else None
            if q is None:
                continue
            if not getattr(a, "_etat_coque_commun", False):
                q["etat"] = clamp(q["etat"] * a.ennemi / ECHELLE)
                a._etat_coque_commun = True
                a._etat_coque_reference = max(1, a.gabarit.get("etat", q["etat"]))
        self._actualiser_coques_monde()

    def _actualiser_coques_monde(self):
        for a in getattr(self, "batiments", ()):
            if getattr(a, "_etat_coque_commun", False):
                q = TD.coque(self.carriere.c, self._id_monde(a))
                a.ennemi = clamp(q["etat"] * ECHELLE / a._etat_coque_reference) if q else 0

    def _blesser_lui(self, e):
        # Les impacts historiques non encore convertis gardent leurs effets
        # agrégés, mais ne sont plus à solder une seconde fois en fin de scène.
        a = self._a
        q = TD.coque(self.carriere.c, self._id_monde(a)) if getattr(a, "_etat_coque_commun", False) else None
        avant = a.ennemi
        super()._blesser_lui(e)
        if q is not None and avant:
            q["etat"] = min(q["etat"], clamp(q["etat"] * a.ennemi / avant))
            self._actualiser_coques_monde()

    def _le_revoir(self):
        super()._le_revoir()
        if self._a.apercu:
            self._relever_piste_monde(self.bord, self._a, self.solution, "contact acquis par la veille")

    def _etre_suivis(self, tir):
        super()._etre_suivis(tir)
        self._relever_piste_monde(self._a, self.bord, self.solution_lui, "émission observée" if tir else "veille tierce")

    def _relever_piste_tierce(self, observateur, cible, qualite):
        self._relever_piste_monde(observateur, cible, qualite, "veille tierce")

    def _designer(self, a):
        super()._designer(a)
        ident = self._id_monde(a)
        if ident:
            TD.materialiser(self.carriere.c, ident)

    def _annoncer_les_postes(self):
        if getattr(self.carriere, "c", None) is None:
            super()._annoncer_les_postes()

    @property
    def postes(self):
        c = getattr(self.carriere, "c", None)
        if c is None:
            return self._postes_exercice
        presents = BR.occupants(c)
        return {k: presents.get(k) for k in PUPITRES}

    @postes.setter
    def postes(self, valeur):
        if getattr(self.carriere, "c", None) is None:
            self._postes_exercice = valeur

    def _armer_pupitres(self, noms):
        if getattr(self.carriere, "c", None) is None:
            return super()._armer_pupitres(noms)
        return self.postes

    def delegue(self, k):
        c = getattr(self.carriere, "c", None)
        if c is None:
            return super().delegue(k)
        u = self.postes.get(k)
        return bool(u and u in c.postes.values())

    def _reprendre_decisions_pupitres(self):
        c = getattr(self.carriere, 'c', None)
        if c is None:
            return
        from chantier import decisions_pupitres as DP
        ancien = getattr(self, '_commandant_decisions', None)
        note, succession = DP.rattacher(c, self.modes, self.force, self.reflexion)
        self.modes, self.force, self.reflexion = note['modes'], note['force'], note['reflexion']
        self._commandant_decisions = note['capitaine_id']
        if succession or (ancien is not None and ancien != note['capitaine_id']):
            self.propositions.clear()
            self._refus.clear()
            # Une autorisation non exécutée de l'ancien commandant ne suit
            # pas le nouveau. Les tirs déjà émis continuent dans le registre.
            for x in self.montures:
                x['choisie'] = False
                x['emploi'] = 'cesse'
        delegues = note['delegues']
        postes_delegues = [k for k, mode in self.modes.items() if mode == "officier"]
        presents = self.postes if postes_delegues else {}
        for k in postes_delegues:
            nom = presents.get(k)
            if k not in delegues or nom and IDS.personne(c, nom) != delegues[k]:
                self.modes[k] = "valider"
                self.force.pop(k, None)
                delegues.pop(k, None)
                self.propositions = [p for p in self.propositions if p["pupitre"] != k]
        return note

    def _reflechir(self):
        self._reprendre_decisions_pupitres()
        return super()._reflechir()

    def suivre_postes(self):
        if getattr(self.carriere, "c", None) is None:
            return
        self._reprendre_decisions_pupitres()
        self.prise.clear()
        for k, u in self.postes.items():
            if self.modes[k] == "officier" and u and not self.delegue(k):
                self.modes[k] = "valider"
        self.propositions = [p for p in self.propositions if not self.vide(p["pupitre"])]
        self._placer_veilleurs()

    def _present_au_poste(self, k):
        u = self.postes.get(k)
        return bool(u and self.p.capacite(u) > 0)

    def aisance(self, k):
        if getattr(self.carriere, "c", None) is None:
            return super().aisance(k)
        if self.modes[k] == "ia" and self.ia_sait(k):
            from .combat import IAS
            return IAS[self.ia]["competence"]
        u = self.postes.get(k)
        return self.p.efficacite(u, PUPITRES[k]["competence"]) if u else 0

    def vide(self, k):
        if getattr(self.carriere, "c", None) is None:
            return super().vide(k)
        return not (self._present_au_poste(k) or self.modes[k] == "ia" and self.ia_sait(k))

    def _liaison_commandement(self, pupitre):
        c = getattr(self.carriere, "c", None)
        if c is None: return
        self._reprendre_decisions_pupitres()
        from chantier import quarts as Q
        if self.modes.get(pupitre) == "ia" and self.ia_sait(pupitre):
            # Une IA ne fournit pas une télécommande indépendante du réseau.
            if c.vaisseau.nombre("transmissions"): return
        nom = self.postes.get(pupitre)
        if not nom or Q.canal(c, nom)[1] != 0:
            raise OrdreInvalide("Pas de liaison immédiate avec ce pupitre. Rejoignez l’opérateur ou rétablissez la transmission ; aucun ordre tactique n’est exécuté à distance sans canal.")

    def confier(self, k, mode):
        note = self._reprendre_decisions_pupitres()
        # Le choix « je valide » est une politique du capitaine, pas un ordre
        # exécuté au pupitre ni une présence inventée. L’exécution reste gardée.
        if mode == "ia":
            c=getattr(self.carriere, "c", None)
            if c is not None and not c.vaisseau.nombre("transmissions"):
                self._liaison_commandement(k)
        elif mode == "officier":
            self._liaison_commandement(k)
        super().confier(k, mode)
        if note is not None:
            if mode == "officier":
                note["delegues"][k] = IDS.personne(self.carriere.c, self.postes[k])
            else:
                note["delegues"].pop(k, None)

    def forcer(self, pupitre, ordre):
        self._liaison_commandement(pupitre)
        if getattr(self.carriere, "c", None) is not None and pupitre in PUPITRES and self.vide(pupitre):
            raise OrdreInvalide("Ce pupitre n'est pas tenu. Mobilisez un opérateur ou confiez-le à une IA capable.")
        return super().forcer(pupitre, ordre)

    def _proposition_recue(self, id_):
        self._reprendre_decisions_pupitres()
        p = self._trouver(id_)
        k = p['pupitre']
        if self.vide(k):
            raise OrdreInvalide("Cette proposition n'est plus celle de l'opérateur en poste.")
        references = self._references_proposition(k, p["ordre"])
        if references is None or references != p.get("references"):
            raise OrdreInvalide("Les personnes, contacts ou supports ne correspondent plus à cette proposition.")
        self._liaison_commandement(k)
        return p

    def _references_proposition(self, k, ordre):
        c = getattr(self.carriere, "c", None)
        nom = self.postes.get(k)
        auteur = IDS.personne(c, nom) if c is not None and nom else None
        if auteur is None:
            return None
        references = {"auteur": auteur, "commandant": IDS.personne(c)}
        cibles = {champ: ordre[champ] for champ in ("viser", "contre", "de", "interroger", "appui")
                  if ordre.get(champ) is not None}
        if (("charge" in ordre or ordre.get("emploi") == "attaque") and "contre" not in cibles
                or k == "manoeuvre" and ordre.get("mode") != "balistique" and "de" not in cibles):
            cibles["cible_par_defaut"] = self.vise.id
        for champ, adresse in cibles.items():
            try:
                cible = self._adverse(adresse)
            except OrdreInvalide:
                return None
            identifiant = self._id_monde(cible)
            if identifiant is None:
                return None
            references[champ] = identifiant
        if "monture" in ordre:
            supports = TU.supports_bord(c)
            groupe = self._supports_montures[ordre["monture"]]
            ids = [supports.get(cle, {}).get("support") for cle in groupe]
            if not ids or any(not isinstance(s, dict) or not s.get("composant_id") for s in ids):
                return None
            references["monture"] = [s["composant_id"] for s in ids]
        return references

    def refuser(self, id_):
        if getattr(self.carriere, 'c', None) is not None:
            self._proposition_recue(id_)
            self._present()
        return super().refuser(id_)

    def affecter(self, k, uid):
        if getattr(self.carriere, "c", None) is None:
            return super().affecter(k, uid)
        self._en_cours()
        if k not in PUPITRES or uid not in self.p.vivants():
            raise OrdreInvalide("Il faut un pupitre et quelqu'un pour le tenir.")
        c = self.carriere.c
        if not BR.etat(c):
            raise OrdreInvalide("Donnez d'abord l'ordre de mobilisation pour réaffecter les postes de combat.")
        BR.reaffecter(c, k, self.p.nom(uid))
        self.suivre_postes()

    def _placer_veilleurs(self):
        if getattr(self.carriere, "c", None) is None:
            return super()._placer_veilleurs()
        presents = {self.postes[k] for k in PUPITRES if self._present_au_poste(k)}
        for x in self.appareils:
            if x["qui"] in presents or x["qui"] == "ia" and self.ia_active():
                continue
            x["qui"] = "ia" if self.ia_active() else self.postes.get("electronique") if self._present_au_poste("electronique") else None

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
            marche={m.objet.type for m in s.machines.values() if m.capable}
            self.pointage,self.guidage=MU.valeur(marche,"poste_tir"),MU.valeur(marche,"poste_drones")
            self._actualiser_montures()
            self._actualiser_echeances()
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
            if u not in s.machines or not s.machines[u].capable:self.tubes[i]=max(self.tubes[i],self.instant+2)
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
        if getattr(self.carriere, "c", None) is None:
            self._present()
            return super().valider(id_)
        p = self._proposition_recue(id_)
        self._present()
        self._appliquer(p['pupitre'], p['ordre'])
        if p in self.propositions:
            self.propositions.remove(p)

    def _peser(self, g):
        if getattr(self.carriere, "c", None) is None:
            return super()._peser(g)
        # L'exposition et la protection du bord sont traitées par le vol réel.
        return False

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
        if carriere is not None:
            B3.avancer_sous_ordres(carriere, 1)
        else:
            s.avancer(1)
        v=s.vol
        d=sub(sub(v.position,self.origine),mul(self.vref,v.temps-self.temps_origine))
        dv=sub(v.vitesse,self.vref)
        if self.ancrage is None:
            self.nous.x,self.nous.y=dot(d,self.ex)/1000,dot(d,self.ey)/1000
            self.nous.vx,self.nous.vy=dot(dv,self.ex)/1000,dot(dv,self.ey)/1000
        a=qrot(v.attitude,v.acceleration)
        self.acc_nous=norme(a)/1000
        nez=qrot(v.attitude,s.plan.axe)
        self.nez=degrees(atan2(dot(nez,self.ey),dot(nez,self.ex)))%360
        self.tourne=int(norme(demande)>1e-8 and norme(accel)<1e-8)
        self._relire()
        if carriere is None:
            self._avant_sante={u:q["sante"] for u,q in self.p.equipage.items()}
        self._avant_montures={x["id"]:x["etat"] for x in self.montures}
        self._avant_capteurs=[x["etat"] for x in self.appareils]
        self._avant_radiateurs=self.radiateurs
        self._avant_chaleur=self.chaleur

    def _abimer(self,module,perte,cause):
        carriere = getattr(self.carriere, "c", None)
        if carriere is not None:
            reel = min(max(0, perte), self.p.modules[module])
            if reel:
                self._porter_module(module, reel, cause)
                self._noter(f"{cause} : {module}, état {self.p.modules[module]/10:.0f} %.")
            return
        s=self.sim;machines=[m for m in s.machines.values() if est_du_module(m.objet.type,module) and m.objet.etat>0]
        if machines and perte>0:
            m=machines[self._de("degat3d",module,self.instant,len(self.journal))%len(machines)]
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
            m = machines[self._de("degat3d", module, self.instant, len(self.journal)) % len(machines)]
            m.objet.etat = max(0, m.objet.etat - perte)
            s.noter(f"{cause} : {m.objet.nom} en {m.case}, état {m.objet.etat:.0f}/1000.")
        B3.projeter_degats(c)
        s.alimenter()
        self._degats_directs = True

    def _toutes_les_deux_minutes(self):
        # Les réparations et la fatigue relèvent des personnes et du bord réel.
        self._jouer_drones(self.ordres)
        self._jouer_piratage(*self.bilan_piratage())
        if getattr(self.carriere,"c",None) is not None:
            self._harceler()
            self._placer_veilleurs()

    def _chauffer(self,acc):
        if getattr(self.carriere,"c",None) is not None:
            return super()._chauffer(acc)
        # La chaleur de fond et les radiateurs sont calculés dans Simulation3D.
        # Les tirs et l'activité tactique ajoutent leurs contributions propres.
        self.chaleur=clamp(self.chaleur+getattr(self,"_chaud",0.)+self.chaleur_capteurs()/PAS)
        self._chaud=0.

    def avancer(self, secondes=1):
        self.evenements_bord = []
        return super().avancer(secondes)

    def _croisement_termine(self):
        """Les navires ancrés gardent leurs manœuvres quand les trajectoires s'écartent."""
        return self.ancrage is None and super()._croisement_termine()

    def _seconde(self):
        c = getattr(self.carriere, "c", None)
        if c is None:
            return self._physique_seconde()
        ev = Q.avancer_secondes(c, 1, physique=lambda _: self._physique_seconde())
        self._actualiser_coques_monde()
        self.evenements_bord.extend(ev)
        if H.seconde(c) == 0 or ev:
            self._synchroniser_bord()
        # Le calendrier peut avoir consommé du matériel APRÈS le calcul local.
        MU.constater(c)
        self._stocks_reels()
        if any(e.get("pause") for e in self.evenements_bord):
            self.arret = True

    def _physique_seconde(self):
        self._actualiser_munitions()
        self._actualiser_coques_monde()
        self._relire()
        impacts=self.impacts
        super()._seconde()
        s=self.sim
        carriere = getattr(self.carriere, "c", None)
        if carriere is None:
            for u,q in self.p.equipage.items():
                n=q["nom"];v=s.vies.get(n)
                perte_pts = max(0, self._avant_sante.get(u, q["sante"]) - q["sante"])
                if v:
                    v.sante=max(0.,v.sante-perte_pts/1000)
                    if v.sante<=0:v.tache="décédé"
        if carriere is None:
            for x,u in zip(self.montures,self.ids_montures):
                if u in s.machines:
                    m=s.machines[u];m.objet.etat=max(0,m.objet.etat-max(0,self._avant_montures[x["id"]]-x["etat"]))
        for x,u,avant in zip(self.appareils,self.ids_capteurs,self._avant_capteurs):
            if u in s.machines and x["etat"]<avant:
                m=s.machines[u];m.objet.etat=max(0,m.objet.etat-(avant-x["etat"]))
        perte=max(0,self._avant_radiateurs-self.radiateurs)
        if perte and self.ids_radiateurs:
            u=self.ids_radiateurs[self._de("radiateur3d",self.instant)%len(self.ids_radiateurs)]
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
        if self.fin == "perdu" and self.peut_liberer_drones():
            self._solder_drones()
        s.reconcilier();s.alimenter();self._relire()
        for _,texte in self.journal[self._vu_journal:]:s.noter(texte)
        self._vu_journal=len(self.journal)
        if carriere is not None and Q.accorder_effectif(carriere):
            self.suivre_postes()

    def _atteindre_personne(self, uid, perte, direct, famille, *, releve=True):
        if getattr(self.carriere, "c", None) is None:
            return super()._atteindre_personne(uid, perte, direct, famille, releve=releve)
        self._blesser(uid, perte, direct, famille)
        self.suivre_postes()

    def _blesser(self, nom, perte, mort, famille=None):
        from chantier.traumatismes import appliquer
        c = self.carriere.c
        _, lignes = appliquer(c, {nom: (perte, mort)}, f"combat|{getattr(self, 'identifiant', self.instant)}|{self.instant}|{len(c.journal)}|{len(self.journal)}", famille)
        for ligne in lignes:
            self._noter(ligne)
        corps = SANTE.corps(c, nom)
        if mort or corps and corps.get("decede"):
            if nom not in self._morts_combat:
                self._morts_combat.append(nom)
        elif nom not in self._blesses_combat:
            self._blesses_combat.append(nom)
        return lignes

    def _synchroniser_bord(self):
        """Les tâches et soins ont déjà été exécutés sur le bord commun."""
        c = self.carriere.c
        B3.synchroniser(c, piloter=False)
        MU.constater(c)
        self._stocks_reels()
        self._relire()
        self.suivre_postes()

    @property
    def _munitions_canoniques(self):
        return getattr(self.carriere, "c", None) is not None

    def _actualiser_echeances(self):
        if not self._munitions_canoniques:
            return
        tubes = EA.supports(self.carriere.c)
        self.tubes = [EA.date(t) for t in tubes]
        self.orientables = sum(t[2] for t in tubes)

    def _recharger_tubes(self, indices):
        if not self._munitions_canoniques:
            return super()._recharger_tubes(indices)
        tubes = EA.supports(self.carriere.c)
        EA.inscrire([tubes[i] for i in indices], self.instant + self.recharge)
        self._actualiser_echeances()

    def _reprendre_defense(self):
        """Une ancienne sauvegarde active peut encore porter les dates privées."""
        c = self.carriere.c
        if not getattr(self, "_defense_commune", False):
            CD.inscrire(c, "contre", self.pret_contre)
            CD.inscrire(c, "proche", self.pret_proche)
            for a in self.batiments:
                with self._sur(a):
                    q = self._coque_montures()
                    if q is not None:
                        CD.inscrire(c, "contre", self.pret_lui, q)
            self._defense_commune = True
        self._actualiser_defense()
        for a in self.batiments:
            with self._sur(a):
                self._actualiser_defense_lui()

    def _actualiser_defense(self):
        if self._munitions_canoniques:
            c = self.carriere.c
            self.pret_contre = CD.lire(c, "contre")
            self.pret_proche = CD.lire(c, "proche")

    def _echeance_defense(self, genre, fin):
        if not self._munitions_canoniques:
            return super()._echeance_defense(genre, fin)
        CD.inscrire(self.carriere.c, genre, fin)
        self._actualiser_defense()

    def _actualiser_defense_lui(self):
        if self._munitions_canoniques:
            q = self._coque_montures()
            if q is not None:
                self.pret_lui = CD.lire(self.carriere.c, "contre", q)

    def _echeance_defense_lui(self, fin):
        q = self._coque_montures() if self._munitions_canoniques else None
        if q is None:
            return super()._echeance_defense_lui(fin)
        CD.inscrire(self.carriere.c, "contre", fin, q)
        self._actualiser_defense_lui()

    def _engager_proche_lui(self):
        if not self._munitions_canoniques:
            return super()._engager_proche_lui()
        q = self._coque_montures()
        if q is None:
            return 0 if self._a.gabarit.get("coque") else super()._engager_proche_lui()
        return CD.engager_proche_tiers(self.carriere.c, q)

    def _reprendre_leurres(self):
        """Ancienne sauvegarde active : seul l'effet déjà payé est repris."""
        c = self.carriere.c
        if not getattr(self, "_leurres_communs", False):
            if self.leurres_jusqu > self.instant:
                lot = getattr(self, "_lot_largue", self.lot())
                debut = getattr(self, "_debut_largage", self.leurres_jusqu - CM.duree(self.leurres_genre, lot))
                CM.reprendre(c, self.leurres_genre, lot, debut, self.leurres_jusqu)
            for a in self.batiments:
                with self._sur(a):
                    q = self._coque_montures()
                    if q is None or not self.vision_lui["leurres"]:
                        continue
                    q.setdefault("munitions", {}).setdefault("leurres", self._lots_lui)
                    if self.lot_lui:
                        CM.reprendre(c, "complet", self.lot_lui, self.lot_lui_t,
                                    self.lot_lui_t + CM.duree("complet", self.lot_lui), q)
            self._leurres_communs = True
        self._actualiser_leurres()
        for a in self.batiments:
            with self._sur(a):
                self._actualiser_leurres_lui()

    def _actualiser_leurres(self):
        if not self._munitions_canoniques:
            return
        note = CM.lire(self.carriere.c)
        self.leurres_genre = note["genre"] if note else "complet"
        self.leurres_jusqu = note["fin"] if note else -1
        self._lot_largue = note["lot"] if note else None
        self._debut_largage = note["debut"] if note else 0

    def _larguer_leurres(self, genre):
        if not self._munitions_canoniques:
            return super()._larguer_leurres(genre)
        from chantier.vaisseau import Interdit
        if self.vide("defense"):
            raise OrdreInvalide("Le pupitre de défense n'est pas tenu.")
        try:
            note = CM.lancer_bord(self.carriere.c, genre, self.lot())
        except Interdit as e:
            raise OrdreInvalide(str(e)) from e
        self._actualiser_leurres()
        self._stocks_reels()
        return note["fin"] - note["debut"]

    def _actualiser_leurres_lui(self):
        if not self._munitions_canoniques:
            return
        q = self._coque_montures()
        if q is None:
            if self._a.gabarit.get("coque"):
                self.lot_lui, self.lot_lui_t, self._lots_lui = None, 0, 0
            return
        note = CM.lire(self.carriere.c, q)
        self.lot_lui, self.lot_lui_t = (note["lot"], note["debut"]) if note else (None, 0)
        self._lots_lui = q.get("munitions", {}).get("leurres", self.f.get("leurres_stock", 0))

    def _leurrer_lui(self, arrivee):
        if not self._munitions_canoniques:
            return super()._leurrer_lui(arrivee)
        q = self._coque_montures()
        if q is None:
            if not self._a.gabarit.get("coque"):
                return super()._leurrer_lui(arrivee)
            return
        self._actualiser_leurres_lui()
        if arrivee >= 60 or self.lot_lui or not self._lots_lui or not self.vision_lui["leurres"]:
            return
        from objets import detection as D
        note = CM.lancer_tiers(self.carriere.c, q, D.leurres(self.vision_lui["leurres"]))
        self._actualiser_leurres_lui()
        if note and self._a.apercu:
            self._noter(f"{self._avec('Le', self._a)} se dédouble : {note['lot']['nombre'] + 1} échos pareils.")

    def _pistes_salves_bord(self):
        """Acquisitions de la veille existante, sans vitesse inventée.

        La règle de visibilité des salves reste celle du jeu historique.
        La position vraie entre dans la mesure, pas dans la décision de tir.
        """
        c = self.carriere.c
        t = H.instant_du_pas(c)
        depart = RS.etat_cible(c, 'bord', t)
        if not depart:
            return []
        r = []
        for s in self.salves:
            f = getattr(s, 'fiche', None)
            if s.camp != 'ennemi' or not f or f.get('terminal') or not self.vue(s) or not s.objets:
                continue
            if f['instant'] != t:
                continue
            PS.relever(c, 'bord', s.id, f['p'], norme(sub(f['p'], depart[0])),
                       min(1000, self.mesures()['niveau'] * self.pointage // 3), 'veille des salves')
            piste = PS.estimer(c, 'bord', s.id)
            if piste and piste['v'] is not None:
                r.append((norme(sub(piste['p'], depart[0])) / 1000, s, piste))
        return sorted(r, key=lambda x: (x[0], x[1].id))

    def _defendre(self):
        if self._id_monde(self.bord):
            self._pistes_salves_bord()  # même si aucune monture n'est prête
        return super()._defendre()

    def _tirer_monture_defensive(self, x):
        a = self.arme(x)
        if not a['defense'] or self.surchauffe() or (self.posture == 'profil' and x['id'] % 2):
            return
        c = self.carriere.c
        for d, s, piste in self._pistes_salves_bord():
            if d >= min(3000, a['portee']):
                continue
            chance = a['defense'] * (500 + self.aisance('tir') // 2) // ECHELLE * self.pointage // ECHELLE
            f = TD.preparer(c, 'bord', s.id, piste, a, nature_cible='salve',
                            qualite_tir=self.aisance('defense') * self.pointage // ECHELLE,
                            puissance=self._part('energie_tir') / ECHELLE,
                            efficacite=chance, discrimination={1: 0, 2: 400, 3: 1000}[self.mesures()['niveau']],
                            supports=self._supports_montures[x['id']])
            if not f or not self._engager_monture(x, max(3, a['cadence'] // 3)):
                return
            TD.inscrire(c, f)
            self._chaud = getattr(self, '_chaud', 0.) + a['chaleur'] * a['cadence'] / PAS / 3
            return

    def _tirer_monture(self, x):
        if x['emploi'] == 'defense' and self._id_monde(self.bord):
            return self._tirer_monture_defensive(x)
        ident = self._id_monde(self._a)
        if not ident or x["emploi"] != "attaque":
            return super()._tirer_monture(x)
        if (self.posture == "profil" and x["id"] % 2) or self.surchauffe() or self.piste_lui:
            return
        if not self._tirable(self._a, self._choix_monture(x, self._a)):
            return
        c = self.carriere.c
        a = self.arme(x)
        piste = PS.estimer(c, "bord", ident)
        from .regards import PERDUE
        if not piste or piste["age"] >= PERDUE:
            return
        f = TD.preparer(c, "bord", ident, piste, a, puissance=self._part("energie_tir") / ECHELLE,
                        qualite_tir=self.aisance("tir") * self.pointage // ECHELLE, supports=self._supports_montures[x["id"]])
        if not f or not self._engager_monture(x, a["cadence"]):
            return
        TD.inscrire(c, f)
        self.tirs += 1
        # Un tir ne donne pas une mesure parfaite à tous les observateurs.
        self._chaud = getattr(self, "_chaud", 0.) + a["chaleur"] * a["cadence"] / PAS
        self._noter(f"{a['nom']} {x['id'] + 1} : tir émis.")

    def _emettre_monture_lui(self, x, a, i, d, proie, sol):
        origine, cible = self._id_monde(self._a), self._id_monde(proie)
        if not origine or not cible:
            return super()._emettre_monture_lui(x, a, i, d, proie, sol)
        c = self.carriere.c
        piste = PS.estimer(c, origine, cible)
        from .regards import PERDUE
        if not piste or piste["age"] >= PERDUE:
            return False
        groupes = self.f.get("montures_supports", ())
        f = TD.preparer(c, origine, cible, piste, a, qualite_tir=max(0, 500 - self.sourd // 2), supports=groupes[i] if i < len(groupes) else ())
        from .espace import CADENCE_LUI
        if not f or not self._engager_monture_lui(x, a["cadence"] * CADENCE_LUI):
            return False
        TD.inscrire(c, f)
        return True

    def _reprendre_montures(self):
        """Migration des instantanés anciens, jamais un retour à zéro des dates."""
        c = self.carriere.c
        supports = TU.supports_bord(c)
        if not getattr(self, "_montures_communes", False):
            # Les UID historiques sont connus du volume chargé. En l'absence
            # d'un appariement certain, conserver les dates sur tous les
            # candidats plutôt que de rendre une arme prête par erreur.
            par_uid = {x["machine"].uid: k for k, x in supports.items() if x["machine"]}
            groupes = TU.repartir([x["type"] for x in self.montures], supports)
            ambigus = []
            for i, x in enumerate(self.montures):
                uid = self.ids_montures[i] if i < len(self.ids_montures) else None
                if par_uid.get(uid) in groupes[i]:
                    TU.inscrire(supports, groupes[i], x["pret"])
                else:
                    ambigus.append(x["pret"])
            if ambigus:
                TU.inscrire(supports, tuple(supports), max(ambigus))
            self._supports_montures = groupes
            self._montures_communes = True
        self._reprendre_montures_tiers()
        self._actualiser_montures()

    def _actualiser_montures(self):
        if not self._munitions_canoniques:
            return
        supports = TU.supports_bord(self.carriere.c)
        for x, cles in zip(self.montures, self._supports_montures):
            etat, pret = TU.lire(supports, cles)
            x["etat"], x["pret"] = clamp(etat) if self.pointage else 0, pret

    def _engager_monture(self, x, duree):
        if not self._munitions_canoniques:
            return super()._engager_monture(x, duree)
        pupitre = "defense" if x["emploi"] == "defense" else "tir"
        if self.vide(pupitre):
            return False
        cles = self._supports_montures[x["id"]]
        ok = TU.engager(self.carriere.c, cles, duree)
        self._actualiser_montures()
        return ok

    def _endommager_monture(self, x, perte):
        if not self._munitions_canoniques:
            return super()._endommager_monture(x, perte)
        TU.abimer(TU.supports_bord(self.carriere.c), self._supports_montures[x["id"]], perte)
        self._actualiser_montures()

    def _coque_montures(self):
        return self.carriere.c.societe.get("coques", {}).get(self._a.gabarit.get("coque"))

    def _reprendre_montures_tiers(self):
        """Les coques réelles gardent leurs propres dates, même hors sélection."""
        from .rencontres import dictionnaire
        from objets import detection as D
        c = self.carriere.c
        for a in self.batiments:
            with self._sur(a):
                q = self._coque_montures()
                if q is None:
                    continue
                if "montures_supports" not in self.f:
                    # Ancien instantané : reconstruire les emplacements. Ne
                    # pas donner le délai d'une arme fantôme à un nouveau canon.
                    f = dictionnaire(c.societe, c.bord.monde, q, D.etape(self.sues))["fiche"]
                    anciens = list(self.montures_lui)
                    self.f["montures_supports"] = f["montures_supports"]
                    self.f["montures_refonte"] = f["montures_refonte"]
                    self.f["montures"] = f["montures"]
                    self.montures_lui = [{"type": k, "pret": 0} for k in f["montures"]]
                    for i, x in enumerate(self.montures_lui):
                        cles = self.f["montures_supports"][i]
                        date = max((y["pret"] for y in anciens if y["type"] == x["type"]), default=0)
                        TU.inscrire_tiers(q, cles, date)
                self._actualiser_montures_lui()

    def _actualiser_montures_lui(self):
        if not self._munitions_canoniques:
            return
        q = self._coque_montures()
        if q is not None:
            for x, cles in zip(self.montures_lui, self.f.get("montures_supports", ())):
                x["pret"] = TU.date_tiers(q, cles)

    def _engager_monture_lui(self, x, duree):
        if not self._munitions_canoniques:
            return super()._engager_monture_lui(x, duree)
        q = self._coque_montures()
        if q is None:
            # Une coque réelle disparue ne devient pas un adversaire fictif.
            return False if self._a.gabarit.get("coque") else super()._engager_monture_lui(x, duree)
        i = next(i for i, y in enumerate(self.montures_lui) if y is x)
        groupes = self.f.get("montures_supports", ())
        ok = (self.f.get("montures_refonte") == q["refonte"] and i < len(groupes)
              and TU.engager_tiers(self.carriere.c, q, groupes[i], duree))
        self._actualiser_montures_lui()
        return ok

    def _actualiser_munitions(self):
        if not self._munitions_canoniques:
            return
        c = self.carriere.c
        r = MU.etat(c)
        # Compatibilité avec un instantané antérieur : une ancienne réserve non
        # typée se lit selon l'armement acquis, jamais selon un cache périmé.
        if not hasattr(self, "_charges_bord"):
            self._charges_bord = armes_du_bord(c.exporter(avec_activite=False), SA.titres(c.societe, SA.BORD))["charges"]
        soute = r["soute"]
        if not soute and r["missiles"]:
            from .arsenal import charger
            from .espace import armement
            soute = charger(r["missiles"], self._charges_bord, armement(c.exporter(avec_activite=False))["soute"])
        # Les modèles non utilisables restent dans le magasin réel.
        self.soute = {k: n for k, n in soute.items() if k in self._charges_bord and k in MISSILES}
        self.stocks = {k: r[k] for k in MU.GENRES}

    def _debiter_munitions(self, genre, nombre, lots=None):
        if not self._munitions_canoniques:
            return super()._debiter_munitions(genre, nombre, lots)
        from chantier.vaisseau import Interdit
        try:
            if genre == "missiles" and not MU.etat(self.carriere.c)["soute"]:
                MU.constater(self.carriere.c, self.soute)
            MU.debiter(self.carriere.c, genre, nombre, lots)
        except Interdit as e:
            raise OrdreInvalide(str(e)) from e
        self._stocks_reels()

    def _stocks_reels(self):
        self._actualiser_munitions()
        # Le volume affiche le magasin : une vieille projection ne peut le recréditer.
        for k in list(self.sim.stocks):
            if k.startswith("missile:"):
                self.sim.stocks[k] = 0.0
        for k,n in self.soute.items():self.sim.stocks["missile:"+k]=float(n)
        self.sim.stocks["antimissiles"]=float(self.stocks["antimissiles"])
        self.sim.stocks["leurres"]=float(self.stocks["leurres"])

    def _appliquer(self,pupitre,o):
        self._actualiser_munitions()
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
            c = getattr(self.carriere, "c", None)
            if c is not None and self.ancrage is not None and p in self.flotte:
                g = self._groupe_de[id(p)]
                # L'ancien groupe ne possède que deux composantes ; la
                # composante normale commune est celle du plan du porteur.
                rep = self.ancrage.repere
                DM.memoriser(c, d, rep.place(g.x, g.y, self.nous.z), rep.vecteur(g.vx, g.vy, self.nous.vz),
                             self.mission(g), self._id_monde(self._cible_de(g)))
                d["vol_autonome"] = False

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
        if hasattr(self.salves, "liberer"):
            self.salves.liberer()
        for g in self.groupes:self._affecter(g,"bord")
        c = getattr(self.carriere, "c", None)
        self.evenements_bord = []
        def pas(_):
            self._pas_du_banc()
            self._mouvement_bord((0.,0.));self._voler_drones();self._etat_drones()
        for _ in range(secondes):
            if c is None:
                pas(1)
            else:
                self.evenements_bord.extend(Q.avancer_secondes(c, 1, physique=pas))
                if H.seconde(c) == 0:
                    self._synchroniser_bord()
            if self._drones_amarres or not self.flotte or any(e.get("pause") for e in self.evenements_bord):break

    def _drones_du_monde(self):
        return getattr(self.carriere, "c", None) is not None and self.ancrage is not None

    def peut_liberer_drones(self):
        """Tous les drones sortis disposent d'une trajectoire mondiale."""
        return self._drones_du_monde() and all(
            self._groupe_de[id(p)].amarre or DM.ancre(self.carriere.drones_3d[self._ids_drones[id(p)]])
            for p in self.flotte)

    def solder_drones(self):
        if hasattr(self.salves, "liberer"):
            self.salves.liberer()
        self._solder_drones()

    def _solder_drones(self):
        if getattr(self, "_drones_soldes", False):
            return
        monde = self._drones_du_monde()
        # Le dernier pas de défaite a déjà mémorisé les appareils. Une reprise
        # plus tardive conserve cette date et la dernière piste du porteur.
        if not monde or self.fin != "perdu":
            self._etat_drones()
        for p in self.flotte:
            d = self.carriere.drones_3d[self._ids_drones[id(p)]]
            amarre = self._groupe_de[id(p)].amarre
            if amarre and (monde or self.fin != "perdu"):
                continue
            if not amarre and monde and DM.detacher(d):
                continue
            d["statut"] = "abandonné"
            self.sim.noter("Drone non récupéré : " + p.nom)
        self._drones_soldes = True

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

    def retour(self):
        if getattr(self.carriere, "c", None) is None:
            return super().retour()
        return [f"Bilan du bord : {len(self._morts_combat)} décès constaté(s), {len(self._blesses_combat)} personne(s) touchée(s). Les dégâts et soins restent dans le monde."]

    def rendre(self):
        if getattr(self.carriere, "c", None) is not None:
            if self.fin:
                raise OrdreInvalide("Le combat est terminé.")
            self._finir("reddition", f"Vous vous rendez. Le {self.lui['nom']} exige la reddition.")
            return
        super().rendre()
        # Le banc 3D vide les composants à la reddition. La carrière garde ses piles :
        # campagne.appliquer écrit déjà les suites du combat.
        if getattr(self.carriere,"c",None) is None:
            self.sim.prendre("composants",self.sim.stock("composants"))
