"""La carrière du capitaine : grades, crédits, chantier en station et missions."""
import json
import re
from collections import defaultdict
from copy import copy, deepcopy
from hashlib import sha256
from math import ceil

from societe import enjeux as ENJ
from societe import orbites as OR
from societe import querelles as QU
from societe import reseau as SO
from societe.catalogue import OU
from technologies.bord import Refus
from objets import configurations as CF
from objets.catalogue import sues
from technologies.catalogue import DOMAINES, INSTALLATIONS, TECHNOS
from technologies.partie import REVELATIONS

from . import eau as EAU
from . import escortes as EC
from . import allegeance as A
from . import bord3d as B3
from . import infirmerie as INF
from . import pesanteur as PS
from . import amenagement as AME
from . import equite as EQ
from . import intendance as INT
from . import vivres as VI
from . import armurerie as AM
from . import convoitises as CV
from . import besoins as B
from . import commandement as COM
from . import contenu as C
from . import detours as DT
from . import dossiers as D
from . import effectifs as EF
from . import service as SE
from . import evenements as EV
from . import communications as CO
from . import fautes as FA
from . import flotte as F
from . import identifiants as IDS
from . import gravite as G
from . import anciennes_places as ANC
from . import histoire as H
from . import machines as MA
from . import objets_bord as OB
from . import entorses as ENT
from . import occasions as OC
from . import personnel as P
from . import passes as PAS
from . import personnes as PE
from . import insoumission as INS
from . import interventions as IV
from . import navigation as NAV
from . import pieces as PI
from . import psyche as PSY
from . import plis as PL
from . import procedes as PCD
from . import propulsions as PR
from . import relations as R
from . import renseignement as RE
from . import receptions_evenements as REC
from . import savoir as S
from . import tirs as TI
from . import tirs_recus as TR
from . import approches as AP
from . import travaux as T
from . import vie as V
from .missions import COURRIERS, MISSIONS
from .vaisseau import FACES, Interdit, Vaisseau, contact, de_tuile, dire, recette, reperes

HEURES_QUAI = 8      # par personne et par jour de chantier
HEURES_ROUTE = 3     # temps libre en route, pour étudier
PAR_TACHE = 2        # deux personnes au plus sur une tuile
SAUVEGARDE = 10
SAUVEGARDE_ACTIVE = 11  # un ancien lecteur doit refuser, jamais perdre le calcul en silence
SAUVEGARDE_POURPARLERS = 12


PRIX_ERGOLS = 1.0   # crédits par tonne de gaz


class Carriere:
    def __init__(self, graine="parole"):
        self.graine = str(graine)
        self.jour, self.lieu = 1, "Terre"
        self.vaisseau = Vaisseau.depart()
        self.modele, self.propriete = F.ORIGINE, "attribue"  # « attribue » : à rendre ; « bord » : à nous
        self.quais = []                       # vaisseaux laissés dans les ports
        self.echelon, self.eclats = 0, 0      # grade dans C.CARRIERE, et missions d'éclat depuis la dernière promotion
        self.contacts, self.quetes = {}, []   # confiance de chaque organisation ; quêtes terminées
        self.choisie = None                   # mission acceptée au port
        self.reglages = {}                    # propulsion -> réglage des mécaniciens
        self.vol = None                       # [moteur, allure, appoint] voulus par le capitaine, ou None : le pilote choisit
        self.garant = ""                      # qui répond des dépêches : « » pour le capitaine, un nom, ou « cogitateur »
        self.credits, self.service = 1500, 0   # la caisse du vaisseau ; l'argent de chacun est dans son épargne
        self.relations = {f: 0 for f in C.FACTIONS} | {"ONU": 10}
        self.stock = {m: 0.0 for m in C.MATERIAUX} | {"acier": 20.0}
        self.poses = {}                       # technologie -> tuiles posées par l'équipage
        self.societe = {"debut": H.MOIS_DE_DEPART}   # la date, en attendant le reste du monde
        self.equipage = {n: D.entree(dict(p, confiance=500, **self._etat_civil(n, 24, 22)), 1) for n, p in C.EQUIPAGE.items()}
        n = H.tirage(self.graine, "capitaine")
        nom = f"{C.PRENOMS[n % len(C.PRENOMS)]} {C.NOMS[n // 100 % len(C.NOMS)]}"
        self.capitaine = D.entree({"nom": nom, "specialite": "navigation", "competence": 700, "technique": 200, "grade": C.OFFICIER, **self._etat_civil(nom, 34, 12), "epargne": 120}, 1)
        self.anciens = []                     # capitaines précédents : nom, jour, cause
        self.allegeance = A.nouvelle()
        self.griefs = []                      # ce que l'on reproche au capitaine
        self.arrieres, self.dus, self.dette = 0, {}, 0  # paies en retard, à qui, et ce que l'on doit aux ports
        self.promu = 0                        # dernier grade dont la refonte a été versée
        self.vie = V.nouvelle()
        self.perso = P.nouveau()              # absents, places à pourvoir, testament, coffre
        self.bord = S.nouveau(self.graine, self.equipage)  # l'arbre des technologies, vu du bord
        self.monde, self.societe = SO.origines(self.graine, self.bord.monde)
        self.societe["numero_coque_bord"] = 0
        for fiche in (self.capitaine, *self.equipage.values()):
            IDS.assurer_personne(self, fiche)
        self.vaisseau.rattacher_composants(self.societe)
        FA.etat(self)
        self.postes = dict(C.POSTES_DEPART)   # poste d'officier -> nom
        self.recrues = 0                      # engagées pendant cette escale
        self.contrats = ["service_onu"]
        self.vecus, self.prochain_champ = [], 0  # faits qui révèleront un champ de l'arbre, et quand
        self.travaux, self.drapeaux = [], []
        self.acte, self.courriers = 0, 0   # missions écrites puis courriers terminés
        self.reportee = False
        self.mission = None                # {"contenu", "etape", "duree", "jours"}
        self.quai = 0                      # jours passés à quai depuis la dernière mission
        self.journal = []
        B3.placer_solaire(self)
        PE.toutes(self)                    # chacun est quelqu'un dès le premier jour
        PAS.preparer(self, creation=True)
        PS.equiper(self)

    # --- Lecture ----------------------------------------------------------------
    @property
    def technos(self):
        """technologie -> INCONNU, UTILISE, COMPRIS ou MAITRISE."""
        return defaultdict(int, self.bord.etats)

    @property
    def rang(self):
        """De 0 à 3 : ce que l'on confie à ce grade, missions, vaisseaux et cale. Se déduit de l'échelon."""
        return C.CARRIERE[self.echelon]["rang"]

    @rang.setter
    def rang(self, n):
        self.echelon = next(i for i, g in enumerate(C.CARRIERE) if g["rang"] == n)

    @staticmethod
    def _grade(echelon):
        g = C.CARRIERE[echelon]
        return {**C.GRADES[g["rang"]], **g}

    @property
    def grade(self):
        return self._grade(self.echelon)

    def effectif(self):
        """Personnes que l'ONU paie : selon le grade, et au moins de quoi mener le vaisseau qu'elle confie."""
        return max(self.grade["effectif"], F.equipage_minimal(self) if self.propriete == "attribue" else 0)

    def charge(self):
        """Tonnes qui ne sont ni la coque ni les ergols. Vivres et matériel au quintal près : on ne repèse pas la coque à chaque repas."""
        materiel = round(OB.poids(self), 1) if "objets" in self.vie.get("quarts", {}) else 0
        return sum(self.stock.values()) + CO.tonnage(self) + EAU.tonnes(self) + materiel

    def prevu(self):
        """Le vaisseau une fois tous les travaux finis."""
        v = self.vaisseau.copie()
        for t in self.travaux:
            self._appliquer(v, t)
        return v

    def statut(self):
        s = C.STATUTS[self.allegeance["statut"]]
        return {**s, "paie": 0.5, "budget": 0.5} if self.allegeance.get("masque") else s  # l'ONU paie encore, en retard et sans regarder

    @property
    def onu(self):
        return self.allegeance["statut"] == "onu"

    def titre(self):
        return self.grade["nom"] if self.onu or self.allegeance.get("masque") else "Capitaine " + {"service": "au service", "corsaire": "corsaire", "libre": "sans pavillon", "pirate": "pirate"}[self.allegeance["statut"]] + (f" {H.DE[self.allegeance['camp']]}" if self.allegeance["camp"] else "")

    def _etat_civil(self, nom, age, ecart):
        """Naissance et économies de départ, toujours les mêmes pour une même personne."""
        n = H.tirage(self.graine, "naissance", nom)
        return {"naissance": self.annee() - age - n % ecart, "epargne": 5 + n // 100 % 40}

    def age(self, personne):
        return self.annee() - personne["naissance"]

    def prix(self, materiau):
        penurie = 1.25 if C.LIEUX[self.lieu]["faction"] in self.monde["embargos"] else 1
        return C.MATERIAUX[materiau]["prix"] * C.LIEUX[self.lieu]["prix"].get(materiau, 1) * penurie

    def mission_suivante(self):
        """Sans l'ONU, le travail se trouve au port. Sinon la mission acceptée, sinon la mission écrite si le grade et le lieu conviennent, sinon une histoire du monde, sinon un courrier.
        Si une mission écrite attend ailleurs, on ne propose que ce qui en rapproche."""
        if self.choisie:
            return self.choisie
        if INS.attendue(self):
            return INS.attendue(self)
        if not self.onu:
            return A.mission(self)
        ecrite = MISSIONS[self.acte] if self.acte < len(MISSIONS) else None
        pret = ecrite and self.rang >= ecrite.get("grade", 0) and not T.obstacles(self, ecrite)  # l'ONU ne demande que le faisable
        if pret and self.lieu == ecrite["de"] and not self.reportee:
            if ecrite["id"] != "escorte_aurore":
                return ecrite
            nef = S.nef(self.bord)
            arrivee = nef["arrivee"] + max(0, self.bord.monde.debut + self.jour / 365 - nef["depart"])
            return {**ecrite, "ordre": f"{ecrite['ordre']} Moteur : {TECHNOS[nef['techno']].nom.lower()}. Vitesse prévue : {nef['vitesse']:.0%} de celle de la lumière. "
                                       f"Arrivée vers {arrivee:.0f}, après {nef['a_bord']:.0f} ans à bord."}
        ailleurs = ecrite["de"] if pret and self.lieu != ecrite["de"] else None
        nee = H.mission(self.monde, self.lieu, self.mois(self.jour - self.quai), self.equipage, ailleurs)
        plis = [m for m in PL.depeches(self) if ailleurs in (None, m["vers"])]
        if nee and not T.obstacles(self, nee) and (self.courriers % 2 == 0 or not plis):
            return nee
        if plis:
            return plis[0]
        n = int.from_bytes(sha256(f"{self.graine}|courrier|{self.courriers}".encode()).digest()[:4], "big")
        autres = [l for l in C.LIEUX if l != self.lieu]
        autres = [l for l in autres if not T.obstacles(self, {"de": self.lieu, "vers": l})] or [min(autres, key=lambda l: C.DISTANCES.get((l, self.lieu)) or C.DISTANCES[self.lieu, l])]
        vers = ailleurs if ailleurs and not T.obstacles(self, {"de": self.lieu, "vers": ailleurs}) else autres[n % len(autres)]   # on s'en rapproche si l'on peut
        return {"id": "courrier", "titre": "Courrier scellé", "de": self.lieu, "vers": vers, "delai": 60, "indemnite": 600,
                "ordre": COURRIERS[n // 7 % len(COURRIERS)], "etapes": ()}

    def en_attente(self):
        """(mission écrite que l'ONU vous garde, ce qui manque pour l'obtenir), ou None."""
        ecrite = MISSIONS[self.acte] if self.onu and self.acte < len(MISSIONS) else None
        manque = ecrite and self.rang >= ecrite.get("grade", 0) and T.obstacles(self, ecrite)
        return (ecrite, manque) if manque else None

    def offres(self):
        """Tout ce que ce port propose : les actes à garantir, ce que le monde provoque, puis le reste."""
        nees = EV.offres(self)
        liste = PL.offres(self) + AM.offres(self) + nees + T.offres(self, {m["evenement"] for m in nees})
        return RE.regle_onu(self, liste) + RE.offres(self) + RE.regle_onu(self, CV.offres(self))

    def mois(self, jour):
        """Mois du monde pour un jour de la partie."""
        return OR.debut(self.societe) + (jour - 1) // H.MOIS

    def annee(self):
        return H.annee(self.mois(self.jour))

    def _un_jour(self):
        """Le temps passe pour le bord et, chaque mois, pour le monde."""
        self.jour += 1
        CO.recevoir(self)     # un saut d'un jour laisse à toutes les réponses le temps de revenir
        from . import sante as SA
        SA.avancer_jusqua_bord(self, INT.minute(self))
        if AME.actifs(self.vaisseau) != self.vaisseau.servent:  # une machine posée, cassée ou réparée
            self._actualiser()
        while self.monde["mois"] < self.mois(self.jour):
            from . import temoignages as TEM
            TEM.relever_faits_monde(self)
            self._mensuel()
            self._primes()
            self._murir()
            self.bord.monde.avancer(1)
            H.entrer_dans_l_ere(self.monde, self.bord.monde.effets())
            for n in H.avancer(self.monde):
                if n["type"] == "chute":
                    self.decouvrir("crise_politique")
                if n["type"] == "decouvert":
                    self.relations[n["g"]] -= 8
                    self.noter(f"Nouvelle [{n['id']}] : {H.texte(self.monde, n)}")
            for texte in (*AM.mois(self), *FA.mois(self), *CO.garder(self), *OC.rentes(self), *RE.mois(self), *ENT.mois(self)):
                self.noter(texte)
            lieu_ecoute = None if self.mission else self.lieu
            for n, texte in SO.avancer(self.societe, self.monde, self.bord.monde, lieu_ecoute):
                if n["fait"] is not None:
                    REC.attester_reception(self, n, lieu_ecoute)
                if "techno" not in n or self.bord.vue(n["techno"]) != "cachée":
                    self.noter(texte)
            if self.choisie and self.choisie["type"] == "depeche" and self.societe["depeches"].get(self.choisie["pli"], {}).get("etat") != "attend":
                self.choisie = None
                self.noter("La dépêche n'a pas attendu : un autre vaisseau garant l'a emportée.")
            TEM.relever_faits_monde(self)
        proposition = OC.jour(self)
        if proposition:
            self.noter(proposition)
        IV.journee(self)
        INS.jour(self)
        CV.jour(self)
        EC.jour(self)
        TI.jour(self)
        TR.jour(self)
        AP.jour(self)
        from . import familles as FAM, protection_personnes as PP
        FAM.journee(self)
        PP.journee(self)

    def dossier(self, nom=""):
        """Ce que le capitaine peut lire sur quelqu'un : jamais sa confiance ni ses liens."""
        return D.dossier(self, nom)

    def personnes(self, mission=None):
        from . import familles as FAM
        return len(self.equipage) + 1 + len(FAM.presents(self)) + (mission or {}).get("passagers", 0)

    def talent(self, poste):
        """Compétence de l'officier en poste, de 0 à 1 ; 0 si le poste est vacant."""
        nom = self.postes.get(poste)
        return self.equipage[nom]["competence"] / 1000 if nom else 0

    def encadrement(self):
        """(personnes encadrables, personnes à encadrer, rendement du bord)."""
        grades = [p["grade"] for p in self.equipage.values()]
        capacite = 5 + P.encadre(self) + sum(C.ENCADREMENT.get(g, 0) for g in grades) + (10 if self.postes.get("second") else 0)
        matelots = grades.count(C.MATELOT)
        return capacite, matelots, max(0.5, min(1, capacite / max(1, matelots)))

    def plan(self, mission):
        """Moteur, allure, durée et ergols du voyage tel qu'on le ferait : voir propulsions.plans."""
        return PR.plan(self, mission)

    def trajet(self, mission):
        """Jours de mission ; une escorte (« ua ») compte l'aller et le retour."""
        p = self.plan(mission)
        return p and p["jours"]

    def voler(self, moteur=None, allure="continue", appoint=None):
        """Choisit la façon de voler des prochains voyages, et l'appoint qui lance le vaisseau. Sans moteur, le pilote décide."""
        if moteur and (moteur not in PR.moteurs(self.vaisseau) or allure not in PR.PROPULSIONS[moteur]["allures"]):
            raise Interdit("Cette propulsion n'est pas montée, ou ne permet pas cette allure. Tapez vol.")
        if allure == "survol":
            raise Interdit("Sans freinage, on ne s'arrête pas : pas avec un équipage.")
        if appoint and (appoint not in PR.appoints(self) or appoint == moteur):
            raise Interdit("Appoints montés : " + (", ".join(PR.appoints(self)) or "aucun") + ".")
        self.vol = [moteur, allure, appoint] if moteur else None

    def virer(self, moteur, allure):
        """Change de moteur ou d'allure en plein vol, à partir de la vitesse et du carburant du moment."""
        return PR.virer(self, moteur, allure)

    def regler(self, moteur, reglage):
        PR.regler(self, moteur, reglage)

    def autonomie(self, mission=None):
        jours = self.vaisseau.bilan(self.charge(), self.personnes(mission))["autonomie"]
        return int(jours * (1.15 if self.postes.get("intendance") else 1))

    def delai(self):
        return self.mission_suivante()["delai"] + (10 if self.postes.get("transmissions") else 0)

    def empechements(self):
        """Tout ce qui interdit le départ pour la mission suivante."""
        m, v = self.mission_suivante(), self.vaisseau
        p = v.problemes(self.personnes(m), self.personnes())
        if any(not self._en_route(t) for t in self.travaux):
            p.append("Des travaux sont en cours.")
        if len(self.equipage) < 3:
            p.append("Il faut au moins trois personnes en plus de vous.")
        if self.personnes() < F.equipage_minimal(self):
            p.append(f"Ce vaisseau demande au moins {F.equipage_minimal(self)} personnes à bord, vous en avez {self.personnes()}.")
        p += EF.empechements(self)
        if v.somme("passagers") < m.get("passagers", 0):
            p.append("Il manque une cabine de passager.")
        p += G.empechements(self, m)
        p += P.empechements(self)
        if A.arme_refusee(self, m["vers"]):
            p.append(f"{m['vers']} n'ouvrira pas ses quais à ce que vous avez en soute. Tapez armurerie.")
        vol = self.plan(m)
        if vol and vol["refus"]:
            attente = PR.meilleur_depart(self, m) if "ergols" in vol["refus"] or "vivres" in vol["refus"] else None
            p.append(f"Trajet impossible, {vol['refus']}." + (f" Les planètes seront au mieux dans environ {attente} jours." if attente else ""))
        return p

    # --- Chantier -----------------------------------------------------------------
    def _a_quai(self):
        if self.mission:
            raise Interdit("Impossible en mission : il faut être à quai.")

    def _heures(self, type_, materiau):
        """La technologie la moins bien connue décide : deux fois plus long si elle est seulement utilisée."""
        etats = [self.technos[k] for k in (C.TUILES[type_].get("techno"), C.MATERIAUX[materiau]["techno"]) if k]
        return C.TUILES[type_]["heures"] * {C.UTILISE: 2, C.COMPRIS: 1, C.MAITRISE: 0.75}[min(etats, default=C.COMPRIS)]

    def connue(self, type_):
        """Les équipements avancés se découvrent avec les grades et les technologies."""
        t = C.TUILES[type_]
        return (not self.onu or self.rang >= t.get("rang", 0)) and (not t.get("techno") or self.bord.vue(t["techno"]) == "visible")

    def _verifier_moyens(self, type_, materiau):
        if self.onu and self.rang < C.TUILES[type_].get("rang", 0):
            raise Interdit(f"{C.TUILES[type_]['nom']} : l'ONU ne confie cet équipement qu'à un {C.GRADES[C.TUILES[type_]['rang']]['nom'].lower()}.")
        t, m, niveau = C.TUILES[type_], C.MATERIAUX[materiau], C.LIEUX[self.lieu]["niveau"]
        for techno in (t.get("techno"), m["techno"]):
            if techno and self.technos[techno] == C.INCONNU:
                raise Interdit(f"Technologie inconnue : {TECHNOS[techno].nom}.")
            if techno and self.technos[techno] == C.UTILISE and niveau < 3:
                raise Interdit(f"{TECHNOS[techno].nom} : l'équipage ne la comprend pas encore, il faut un chantier de niveau 3.")
        self._verifier_niveau(max(t["niveau"], m["niveau"]))

    def _verifier_matiere(self, materiau):
        m = C.MATERIAUX[materiau]
        if m["techno"] and self.technos[m["techno"]] == C.INCONNU:
            raise Interdit(f"Technologie inconnue : {TECHNOS[m['techno']].nom}.")
        self._verifier_niveau(m["niveau"])

    def _verifier_niveau(self, requis):
        niveau = C.LIEUX[self.lieu]["niveau"]
        if niveau < requis:
            raise Interdit(f"Chantier de niveau {requis} nécessaire ; {self.lieu} est au niveau {niveau}.")

    def poser(self, type_, cases, materiau=None, config="fixe", face="sol", remplace=False):
        """Commande une ou plusieurs tuiles : tout est accepté, ou rien ne change. Ce qui a été arraché se remet sans rien demander. remplace : la même pièce, neuve."""
        self._a_quai()
        perdues = self.vie.get("perdues", [])
        neuves = [c for c in dict.fromkeys(map(tuple, cases)) if [*c, type_] not in perdues]
        if neuves and not remplace and (refus := COM.droit(self, "chantier")):
            raise Interdit(refus)
        if type_ not in C.TUILES:
            raise Interdit(f"Tuile inconnue : {type_}.")
        materiau = materiau or C.TUILES[type_]["materiaux"][0]
        if materiau not in C.MATERIAUX:
            raise Interdit(f"Matériau inconnu : {materiau}.")
        montages = CF.disponibles(sues(self.bord))
        if config != "fixe" and (C.TUILES[type_]["couche"] != "equipement" or config not in montages):
            raise Interdit("Montages que l'on sait faire, pour un équipement : " + ", ".join(montages) + ".")
        if face not in FACES:
            raise Interdit("Parois : " + ", ".join(FACES) + ".")
        monture = {**({"config": config} if config != "fixe" else {}), **({"face": face} if face != "sol" else {})}
        # Chaque tuile doit toucher les précédentes : on repasse sur celles qui attendent.
        v, taches, reste = self.prevu(), [], list(dict.fromkeys(cases))
        while reste:
            attente, refus = [], None
            for c in reste:
                try:
                    if not remplace:
                        v.verifier_pose(c, type_, materiau)
                except Interdit as e:
                    refus = refus or e
                    attente.append(c)
                    continue
                t = {"action": "poser", "type": type_, "materiau": materiau, **reperes(c), "reste": 0, **monture}
                self._appliquer(v, t)
                taches.append(t)
            if len(attente) == len(reste):
                raise refus
            reste = attente
        self._verifier_moyens(type_, materiau)
        for t in taches:
            t["reste"] = self._heures(type_, materiau)
        tonnes, composants = (n * len(taches) for n in recette(type_, materiau))
        manque = max(0.0, tonnes - self.stock[materiau])
        cout = round(CF.prix(manque * self.prix(materiau) + composants * self.prix_composant() + 0.499, config))
        if cout > self.credits:
            raise Interdit(f"Il faut {cout} crédits, vous en avez {self.credits}.")
        influence = self.influence_pieces(type_, len(neuves))
        if influence > self.relations["ONU"]:
            raise Interdit(f"Il faut {influence} crédits relationnels à l'ONU pour ces pièces, vous en avez {self.relations['ONU']}.")
        self.relations["ONU"] -= influence
        self.credits -= cout
        self.stock[materiau] = round(self.stock[materiau] + manque - tonnes, 3)
        self.travaux += taches
        self.vie["perdues"] = [p for p in perdues if p[-1] != type_ or tuple(p[:-1]) not in {de_tuile(t) for t in taches}]
        return {"tuiles": len(taches), "tonnes": round(tonnes, 1), "cout": cout, "influence": influence, "heures": sum(t["reste"] for t in taches)}

    def remplacer(self, c, materiau=None):
        """Commande une pièce neuve à la place de l'ancienne : même modèle, sans usure ni histoire. Le plan ne change pas : aucun grade n'est demandé."""
        t = self.prevu().dessus(c)
        if not t:
            raise Interdit("Il n'y a rien ici.")
        if materiau and materiau not in C.TUILES[t["type"]]["materiaux"]:
            raise Interdit(f"{C.TUILES[t['type']]['nom']} : matériaux possibles, {', '.join(C.TUILES[t['type']]['materiaux'])}.")
        if any(x["action"] == "poser" and de_tuile(x) == tuple(c) and x["type"] == t["type"] for x in self.travaux):
            raise Interdit("Une pièce neuve est déjà commandée ici.")
        return {**self.poser(t["type"], [tuple(c)], materiau or t["materiau"], t.get("config", "fixe"), t.get("face", "sol"), remplace=True), "nom": C.TUILES[t["type"]]["nom"]}

    def influence_pieces(self, type_, nombre):
        """Ce que l'ONU demande, en crédits relationnels, pour tant de pièces neuves. Ailleurs, l'argent suffit."""
        t = C.TUILES[type_]
        return ceil(nombre * (C.INFLUENCE_PIECE[t["couche"]] * (1 + t.get("rang", 0))) - 1e-9) if self.onu else 0

    def blinder(self, cases, materiau="acier", mm=50):
        """Commande des plaques de blindage sur des parois : elles s'ajoutent à ce qui est là. 0 mm les démonte."""
        self._a_quai()
        if refus := COM.droit(self, "chantier"):
            raise Interdit(refus)
        if materiau not in C.MATERIAUX:
            raise Interdit(f"Matériau inconnu : {materiau}.")
        if mm and not PI.MM[0] <= mm <= PI.MM[1]:
            raise Interdit(f"Une plaque a de {PI.MM[0]} à {PI.MM[1]} mm d'épaisseur.")
        self._verifier_matiere(materiau)
        v, taches = self.prevu(), []
        for c in dict.fromkeys(cases):
            s = v.cases.get(c, {}).get("structure")
            if not s or s["type"] == "echelle":
                raise Interdit("Une plaque se fixe sur une coque, une cloison, un pont, une porte ou un sas.")
            voulu = {"materiau": materiau, "mm": mm} if mm else None
            if s.get("blindage") != voulu:
                tonnes = PI.blindage(materiau, mm).masse / 1000 if mm else 0.0
                taches.append({"action": "blinder", **reperes(c), "blindage": voulu, "tonnes": round(tonnes, 3), "reste": round(2 + 1.5 * tonnes, 1)})
        if not taches:
            raise Interdit("Ces plaques sont déjà en place." if mm else "Aucune plaque à démonter ici.")
        tonnes = sum(t["tonnes"] for t in taches)
        manque = max(0.0, tonnes - self.stock[materiau])
        cout = round(manque * self.prix(materiau) + 0.499) if manque else 0
        if cout > self.credits:
            raise Interdit(f"Il faut {cout} crédits, vous en avez {self.credits}.")
        self.credits -= cout
        self.stock[materiau] = round(self.stock[materiau] + manque - tonnes, 3)
        self.travaux += taches
        return {"tuiles": len(taches), "tonnes": round(tonnes, 1), "cout": cout, "heures": sum(t["reste"] for t in taches)}

    def retirer(self, c):
        self._a_quai()
        tuile = self.prevu().dessus(c)
        if not tuile:
            raise Interdit("Il n'y a rien ici.")
        if refus := COM.droit(self, "chantier"):
            raise Interdit(refus)
        self.travaux.append({"action": "retirer", **reperes(c), "reste": C.TUILES[tuile["type"]]["heures"] / 2})
        return tuile

    def reparer(self):
        """Commande la réparation de toutes les tuiles abîmées."""
        self._a_quai()
        deja = {(*de_tuile(t), t["couche"]) for t in self.travaux if t["action"] == "reparer"}
        taches, cout = [], 0
        for c, t in self.vaisseau.tuiles():
            couche = C.TUILES[t["type"]]["couche"]
            if t["etat"] < 1000 and (*c, couche) not in deja:
                part = (1000 - t["etat"]) / 1000
                tonnes, composants = recette(t["type"], t["materiau"])
                cout += part * (tonnes * self.prix(t["materiau"]) + composants * self.prix_composant())
                taches.append({"action": "reparer", "couche": couche, **reperes(c),
                               "reste": round(C.TUILES[t["type"]]["heures"] * part, 1)})
        if "assurance_coque" in self.contrats:
            cout *= C.CONTRATS["assurance_coque"]["reparations"]
        cout = round(cout + 0.499)
        # L'ONU paie ce qui manque : un garant ne reste pas bloqué à quai. Les autres s'endettent.
        avance = max(0, cout - self.credits)
        self.credits -= cout - avance
        if avance and self.onu:
            self.relations["ONU"] -= 1 + avance // 500
        else:
            self.dette += avance
        self.travaux += taches
        return {"tuiles": len(taches), "cout": cout, "avance": avance}

    def annuler(self, combien=None):
        """Abandonne les chantiers non commencés, du dernier au premier ; rend le matériau. combien : au plus, sinon tous."""
        rendus = 0
        while rendus != combien and self.travaux and self.travaux[-1]["action"] in ("poser", "retirer", "blinder") and not self.travaux[-1].get("commence"):
            t = self.travaux.pop()
            if t["action"] == "poser":
                tonnes, composants = recette(t["type"], t["materiau"])
                self.stock[t["materiau"]] = round(self.stock[t["materiau"]] + tonnes, 3)
                self.credits += round(composants * self.prix_composant())
            elif t["action"] == "blinder" and t["blindage"]:
                m = t["blindage"]["materiau"]
                self.stock[m] = round(self.stock[m] + t["tonnes"], 3)
            rendus += 1
        return rendus

    @staticmethod
    def _en_route(t):
        """Travail qui avance aussi pendant un voyage."""
        return t["action"] == "installer" and INSTALLATIONS[TECHNOS[t["techno"]].installation][1]

    def installer(self, techno):
        """Une technologie ne sert qu'une fois installée sur ce vaisseau."""
        t = TECHNOS.get(techno)
        if not t:
            raise Interdit(f"Technologie inconnue : {techno}.")
        if t.installation == "monde":
            raise Interdit("Rien à installer : ses effets viennent du monde.")
        if any(x["action"] == "installer" and x["techno"] == techno for x in self.travaux):
            raise Interdit("L'installation est déjà commandée.")
        niveau = S.NIVEAUX.get(t.installation, 0)
        if niveau and not self.mission and C.LIEUX[self.lieu]["niveau"] < niveau:
            raise Interdit(f"Chantier de niveau {niveau} nécessaire ; {self.lieu} est au niveau {C.LIEUX[self.lieu]['niveau']}.")
        cibles = S.cibles(techno)
        if cibles and not any(self.vaisseau.nombre(x) for x in cibles):
            raise Interdit(f"Il faut d'abord à bord : {' ou '.join(C.TUILES[x]['nom'].lower() for x in cibles[:3])}{' ou une autre propulsion' if len(cibles) > 3 else ''}.")
        cout = round(S.composants(techno) * self.prix_composant())
        if cout > self.credits:
            raise Interdit(f"Il faut {cout} crédits, vous en avez {self.credits}.")
        try:
            r = self.bord.installer(techno, not self.mission)
        except Refus as e:
            raise Interdit(str(e)) from None
        self.bord.installees.discard(techno)  # seulement une fois le travail fini
        self.credits -= cout
        heures = r["heures"] * (2 if self.technos[techno] == C.UTILISE else 1)
        n = 6 if t.installation == "carlingue" else 2 if niveau else 1  # plusieurs équipes sur les grands travaux
        self.travaux += [{"action": "installer", "techno": techno, "reste": heures / n} for _ in range(n)]
        return {"nom": INSTALLATIONS[t.installation][0], "taches": n, "cout": cout, "heures": heures}

    def prix_composant(self):
        """Les pièces suivent les coûts du monde et le savoir du bord."""
        return C.PRIX_COMPOSANT * self.statut()["pieces"] * (1 + self.effet("couts_pieces")) * H.cout_de_l_ere(self.monde)

    def effet(self, cle):
        """Part gagnée ou perdue grâce aux technologies du bord : 0.1 pour +10 %."""
        return self.vaisseau.effets.get(cle, 0) / 100

    def decouvrir(self, *faits):
        """Un fait vécu peut révéler un champ entier de l'arbre. Il faut du temps pour en prendre la mesure : un à la fois."""
        utiles = {fait for b, (_, fait) in REVELATIONS.items() if b not in self.bord.branches}
        self.vecus += [f for f in dict.fromkeys(faits) if f in utiles and f not in self.vecus]
        self._murir()

    def _murir(self):
        if self.vecus and self.jour >= self.prochain_champ:
            ouverts = self.bord.evenement(self.vecus.pop(0))
            for b in ouverts:
                self.noter(f"Un nouveau champ s'ouvre : {DOMAINES[b].lower()}.")
            if ouverts:
                self.prochain_champ = self.jour + C.DELAI_CHAMP

    def _actualiser(self):
        self.vaisseau.effets = PCD.appliquer(self.vaisseau, AME.tous_effets(self))
        self.vaisseau.servent = AME.actifs(self.vaisseau)

    def sortir(self):
        """Une journée de réparations dans l'espace, à deux, pendant une mission."""
        if not self.mission:
            raise Interdit("À quai, le chantier suffit : reparer.")
        if not self.vaisseau.nombre("sas"):
            raise Interdit("Aucun sas en état de marche.")
        abimees = sorted((t["etat"], c, C.TUILES[t["type"]]["couche"]) for c, t in self.vaisseau.tuiles() if t["etat"] < 980 and self.vaisseau.dehors(c, t))  # on ne sort pas pour une usure ordinaire
        if not abimees:
            raise Interdit("Rien à réparer dehors.")
        valides = sorted((n for n in self.equipage if not INF.malade(self, n)), key=lambda n: (-self.equipage[n]["technique"], n))[:2]
        if len(valides) < 2:
            raise Interdit("Il faut deux personnes valides.")
        reparables = [(c, t) for _, c, couche in abimees if self.stock[(t := self.vaisseau.cases[c][couche])["materiau"]] > 0]
        if not reparables:
            raise Interdit("La soute n'a plus le matériau nécessaire.")
        self.decouvrir("sortie")
        DT.retarder(self, 1)
        drones = self.vaisseau.somme("drones") > 0  # ils portent et éclairent : moins de risque, plus de travail
        habilete = sum(0.7 * self.equipage[n]["technique"] / 1000 + 0.3 * PE.aptitude(self, "reparation", n) for n in valides) / 2
        entrainement = max(0.5, 1 - self.effet("heures") + self.effet("securite") + self.effet("metier.sortie")) * (2 if drones else 1)
        self._route(1)
        if H.tirage(self.graine, "sortie", self.jour) % 1000 < (120 - 80 * habilete) / entrainement * P.risque(self, valides) * (1.3 - sum(PE.aptitude(self, "agilite", n) for n in valides) / 4):
            blesse = valides[H.tirage(self.graine, "blesse", self.jour) % 2]
            repos = P.repos(self, blesse, C.REPOS_BLESSURE // (2 if self.postes.get("medecin") else 1))
            from . import sante as SA
            corps = SA.corps(self, blesse)
            if corps and not corps["decede"]:
                SA.evenement(self, blesse, f"eva|{self.jour}", "bras_gauche", "contondant", 300, "muscle", corps["minute"], etiologie="accident_eva")
                SA.projeter_repos(self, blesse)
            else:
                INF.marquer(self, blesse, repos)
            D.compter(self.equipage[blesse], "blessures")
            self.decouvrir("amputation")
            self.noter(f"Sortie interrompue : {blesse} se blesse, {repos} jours de repos.")
            texte = self.journal[-1][1]
            P.blessure(self, blesse)
            return texte
        heures, faites = 2 * C.HEURES_SORTIE * habilete * entrainement, 0
        for c, t in reparables:
            tonnes, _ = recette(t["type"], t["materiau"])
            besoin = (1000 - t["etat"]) / 1000
            part = min(besoin, heures / C.TUILES[t["type"]]["heures"], self.stock[t["materiau"]] / tonnes)
            if part <= 0:
                continue
            t["etat"] = 1000 if part == besoin else min(1000, t["etat"] + int(part * 1000))
            heures -= part * C.TUILES[t["type"]]["heures"]
            self.stock[t["materiau"]] = round(max(0, self.stock[t["materiau"]] - part * tonnes), 3)
            faites += 1
        if getattr(self, "bord3d", None) is not None:
            B3.actualiser(self)
        self.noter(f"Sortie dans l'espace : {valides[0]} et {valides[1]} réparent {faites} tuile(s). Un jour de plus.")
        return self.journal[-1][1]

    def _appliquer(self, v, t):
        """Effet d'un travail fini sur un vaisseau ; renvoie la tuile retirée ou remplacée."""
        c = de_tuile(t) if "x" in t else None
        if t["action"] == "poser":
            ancienne = v.cases.get(c, {}).get(C.TUILES[t["type"]]["couche"])
            v.placer(c, t["type"], t["materiau"], t.get("config", "fixe"), t.get("face", "sol"))
            return ancienne
        if t["action"] == "retirer":
            return v.retirer(c)
        if t["action"] == "blinder":
            s = v.cases.get(c, {}).get("structure")
            avant = s and s.pop("blindage", None)
            if s and t["blindage"]:
                s["blindage"] = dict(t["blindage"])
            return {"blindage": avant} if avant else None
        if t["action"] == "reparer" and v.cases.get(c, {}).get(t["couche"]):
            v.cases[c][t["couche"]]["etat"] = 1000
        return None

    def _finir(self, t):
        if t["action"] == "installer":
            if not any(u["action"] == "installer" and u["techno"] == t["techno"] for u in self.travaux):
                if self.bord:  # absent d'une simple estimation
                    self.bord.installees.add(t["techno"])
                    IV.installee(self, t["techno"])
                    self._actualiser()
                    self.noter(f"Installé à bord : {TECHNOS[t['techno']].nom}.")
            return
        if t["action"] == "restaurer":
            if self.bord:
                F.restaurees(self, t)
            return
        ancienne = self._appliquer(self.vaisseau, t)
        if self.bord and {t.get("type"), (ancienne or {}).get("type")} & set(PCD.MM.PROCEDES):   # un moteur plus gros, ou plus petit, ne vaut plus la même chose par pièce
            self._actualiser()
        if self.bord and getattr(self, "bord3d", None) is not None:
            B3.actualiser(self)
        if ancienne:  # on récupère la moitié du matériau
            rendus = [(ancienne["materiau"], recette(ancienne["type"], ancienne["materiau"])[0])] if "type" in ancienne else []
            if ancienne.get("blindage"):
                rendus.append((ancienne["blindage"]["materiau"], PI.tonnes_blindage(ancienne)))
            for materiau, tonnes in rendus:
                self.stock[materiau] = round(self.stock[materiau] + tonnes / 2, 3)
        if t["action"] == "poser" and self.bord:
            self.decouvrir("chantier")
            for techno in {C.TUILES[t["type"]].get("techno"), C.MATERIAUX[t["materiau"]]["techno"]} - {None}:
                self.poses[techno] = self.poses.get(techno, 0) + 1
                if self.technos[techno] == C.COMPRIS and self.poses[techno] >= C.POSES_POUR_MAITRISER:
                    self.bord.pratiquer(techno)
                    self.noter(f"L'équipage maîtrise : {TECHNOS[techno].nom}.")

    def _travailler(self, heures, en_route):
        """Un jour : chacun prend la première tâche libre, les plus habiles d'abord."""
        occupes = {}
        rendement = self.encadrement()[2]
        chef = COM.efficacite(self, "machines") * (0.9 + 0.15 * PE.aptitude(self, "mecanique")) * (1 + self.effet("fabrication")) / max(0.4, 1 + self.effet("heures"))
        for nom in sorted(self.equipage, key=lambda n: (-self.equipage[n]["technique"], n)):
            personne = self.equipage[nom]
            reste = heures if not INF.malade(self, nom) else 0
            for t in list(self.travaux):
                if reste <= 0:
                    break
                if (en_route and not self._en_route(t)) or occupes.get(id(t), 0) >= PAR_TACHE:
                    continue
                occupes[id(t)] = occupes.get(id(t), 0) + 1
                efficacite = personne["technique"] / 1000 * (0.6 + 0.8 * personne["confiance"] / 1000) * rendement * chef * P.rendement(personne)
                passe = min(reste, t["reste"] / efficacite)
                t["reste"] -= passe * efficacite
                t["commence"] = True
                reste -= passe
                if t["reste"] <= 1e-9:
                    self.travaux = [u for u in self.travaux if u is not t]
                    self._finir(t)
            # La pratique fait progresser, de moins en moins vite.
            personne["technique"] = min(1000, personne["technique"] + (heures - reste) * (1000 - personne["technique"]) / 5000)

    def passer(self, jours):
        self._a_quai()
        if jours < 1:
            raise Interdit("Il faut au moins un jour.")
        from . import hygiene as HY

        delai = self.delai()
        for _ in range(jours):
            self._un_jour()
            if "solaire" in self.vie:
                port = DT.port_amarrage(self)
                if port not in C.LIEUX or A.refuse(self, port):
                    self._services_en_route()
                    continue
            self.quai += 1
            V.a_quai(self)
            if "hygiene" in self.vie:
                confort = EAU.etat(self).get("confort", 1) if EAU.actif(self) else 1
                HY.journee(self, self.jour - 1, confort)
            EAU.a_quai(self)
            B.a_quai(self)
            P.journee(self)
            COM.journee(self)
            INT.journee(self)
            PSY.journee(self)
            PAS.journee(self)
            self._travailler(HEURES_QUAI, False)
            self._rechercher(HEURES_QUAI / 2)
            if self.onu and self.quai > delai and (self.quai - delai) % 5 == 1:
                self.relations["ONU"] -= 1
                self.noter("L'ONU s'impatiente : 1 crédit relationnel perdu.")

    def estimer(self):
        """Jours de chantier restants, sur une copie. La partie réelle, son volume et ses gens ne bougent pas."""
        essai = copy(self)
        essai.bord, essai.bord3d, essai.journal, essai.vaisseau = None, None, [], self.vaisseau.copie()
        essai.travaux, essai.equipage, essai.stock, essai.poses, essai.vie, essai.capitaine = (
            deepcopy(x) for x in (self.travaux, self.equipage, self.stock, self.poses, self.vie, self.capitaine))
        jours = 0
        while essai.travaux and jours < 400:
            essai._travailler(HEURES_QUAI, False)
            jours += 1
        return jours

    # --- Appuis et technologies -----------------------------------------------------
    def dotation(self, points):
        """Échange des crédits relationnels de l'ONU contre de l'acier."""
        self._a_quai()
        if not self.onu:
            raise Interdit("L'ONU ne livre plus rien à ce vaisseau.")
        if points < 1 or points > self.relations["ONU"]:
            raise Interdit(f"Vous disposez de {max(0, self.relations['ONU'])} crédits relationnels à l'ONU.")
        self.relations["ONU"] -= points
        self.stock["acier"] = round(self.stock["acier"] + points * self.grade["dotation"], 3)
        return points * self.grade["dotation"]

    def acquerir(self, techno):
        self._a_quai()
        if techno not in TECHNOS:
            raise Interdit(f"Technologie inconnue : {techno}.")
        if self.technos[techno]:
            raise Interdit("Vous l'avez déjà.")
        if self.rang < S.rang(techno):
            raise Interdit(f"Grade requis : {C.GRADES[S.rang(techno)]['nom']}.")
        f, n, licence = C.LIEUX[self.lieu]["faction"], S.prix(techno), S.prix_licence(techno)
        try:
            self.bord._verifier(techno)
            if licence and self.credits < licence:
                raise Interdit(f"Il faut {licence} crédits, vous en avez {self.credits}.")
            if not licence and self.relations[f] < n:
                raise Interdit(f"Il faut {n} crédits relationnels ({f}), vous en avez {self.relations[f]}.")
            if not S.en_vente(self.bord, techno, self.lieu):
                raise Interdit(f"{self.lieu} n'en dispose pas aujourd'hui. Un autre port peut-être, ou plus tard.")
            self.bord.acquerir(techno, self.lieu)
        except Refus as e:
            raise Interdit(str(e)) from None
        if licence:
            self.credits -= licence
        else:
            self.relations[f] -= n
        self._actualiser()
        if QU.interdite(self.societe, techno, self.lieu):
            FA.commettre(self, "contrebande", 24, "avoir acheté une technique là où elle est interdite", envers=self.societe["pouvoir"].get(f), preuve=30)
            self.noter(f"{TECHNOS[techno].nom} : achetée sous le comptoir, {OU[self.lieu]} où la loi l'interdit. Personne ne le sait encore.")
        return f"{licence} crédits" if licence else f"{n} crédits relationnels ({f})"

    def contrat(self, cle):
        """Signe un contrat, ou le résilie. Seule sa clause fait arriver des mises à jour."""
        self._a_quai()
        if cle not in C.CONTRATS:
            raise Interdit("Contrats : " + ", ".join(C.CONTRATS) + ".")
        if cle == "service_onu" and not self.onu:
            raise Interdit("L'ONU ne vous emploie plus.")
        if cle == "service_onu":
            raise Interdit("C'est votre contrat de travail : on ne le résilie pas soi-même.")
        if cle in self.contrats:
            self.contrats.remove(cle)
            return False
        prime = C.CONTRATS[cle]["prime"]
        if self.credits < prime:
            raise Interdit(f"Il faut {prime} crédits pour le premier mois, vous en avez {self.credits}.")
        self.credits -= prime
        self.contrats.append(cle)
        return True

    def _primes(self):
        """Chaque mois. Une prime impayée met fin au contrat."""
        for cle in list(self.contrats):
            prime = C.CONTRATS[cle]["prime"]
            if prime > self.credits:
                self.contrats.remove(cle)
                self.noter(f"{C.CONTRATS[cle]['nom']} : prime impayée, contrat rompu.")
            else:
                self.credits -= prime

    def _mises_a_jour(self):
        """En accostant, chaque contrat livre au plus une mise à jour informatique."""
        for cle in self.contrats:
            techno = S.au_contrat(self.bord, C.CONTRATS[cle]["domaines"], self.lieu)
            if techno:
                S.mettre_a_jour(self.bord, techno)
                self.noter(f"Mise à jour comprise dans : {C.CONTRATS[cle]['nom'].lower().replace('onu', 'ONU')}. {TECHNOS[techno].nom} ({techno}).")
        self._actualiser()

    def etudier(self, techno):
        """Met en file d'étude, avec tout ce qu'il faut comprendre avant."""
        if techno not in TECHNOS:
            raise Interdit(f"Technologie inconnue : {techno}.")
        if techno in self.bord.file:
            raise Interdit("L'étude est déjà en file.")
        try:
            return self.bord.ajouter(techno)
        except Refus as e:
            raise Interdit(str(e)) from None

    def _rechercher(self, heures):
        """Les esprits les plus compétents font avancer la file ; deux au départ, plus à mesure que le bord grandit."""
        if not self.bord or not self.bord.file:
            return
        n = 2 + len(self.equipage) // 20
        valides = sorted((k for k in self.equipage if not INF.malade(self, k)), key=lambda k: (-self.equipage[k]["competence"], k))[:n]
        if not valides:
            return
        travail = heures * sum(self.equipage[k]["competence"] for k in valides) / 1000 * (1 + 0.5 * self.talent("science")) * (0.9 + 0.15 * PE.aptitude(self, "recherche")) * (1 + self.effet("apprentissage"))
        qui = valides[self.jour % len(valides)]
        for quoi, id_ in self.bord.etudier(travail, qui):
            if quoi == "comprise":
                self.noter(f"{qui} comprend maintenant : {TECHNOS[id_].nom} ({id_}).")
            elif quoi == "impasse":
                self.noter(f"Impasse : {TECHNOS[id_].nom}. Le temps est perdu, mais une piste voisine s'éclaire.")
            else:
                self.noter(f"Un nouveau champ s'ouvre : {DOMAINES[id_].lower()}.")
        self._actualiser()

    # --- Équipage --------------------------------------------------------------------
    def places(self):
        return max(0, C.LIEUX[self.lieu]["niveau"] * C.RECRUES_PAR_NIVEAU[self.rang] - self.recrues)

    def recruter(self, specialite, nombre=1):
        self._a_quai()
        if specialite not in C.SPECIALITES:
            raise Interdit("Spécialités : " + ", ".join(C.SPECIALITES) + ".")
        if not 1 <= nombre <= self.places():
            raise Interdit(f"{self.lieu} propose encore {self.places()} candidat(s) pendant cette escale.")
        payes = max(0, self.effectif() - self.personnes()) if self.onu else 0  # l'ONU engage à ses frais, dans la limite du grade
        cout = max(0, nombre - payes) * C.PRIX_RECRUE
        if cout > self.credits and len(self.equipage) < 3:
            self.dette, self.credits = self.dette + cout - self.credits, cout  # un bord vide trouve toujours à s'endetter
        if cout > self.credits:
            raise Interdit(f"Il faut {cout} crédits, vous en avez {self.credits}.")
        self.credits -= cout
        noms = []
        for _ in range(nombre):
            n = H.tirage(self.graine, "recrue", self.jour, self.lieu, self.recrues)
            nom = self._nom_libre(n)
            competence = 300 + n // 1000 % 451
            technique = competence if specialite == "machines" else 100 + n // 10**6 % 251
            self.embaucher(nom, {"specialite": specialite, "competence": competence, "technique": technique, "grade": C.MATELOT, "confiance": 500, **self._etat_civil(nom, 20, 22)})
            noms.append(nom)
        return noms

    def embaucher(self, nom, fiche, *, dependant=False):
        """Une personne de plus à bord, du vivier ou d'une annonce."""
        from . import familles as FAM
        nom_civil = nom
        pris = self._adresses_equipage()
        enfant = FAM.presents(self).get(nom) if dependant else None
        if dependant and (enfant is None or nom in pris):
            raise Interdit("La candidature ne correspond pas à une personne à charge disponible.")
        pris.update(n for n in FAM.enfants(self) if enfant is None or n != nom)
        numero = 2
        while nom in pris:
            nom = f"{nom_civil} ({numero})"
            numero += 1
        fiche = {**fiche, "nom_civil": nom_civil}
        fiche.pop("personne_id", None)
        if enfant is not None:
            fiche["personne_id"] = IDS.assurer_personne(self, enfant)
        IDS.assurer_personne(self, fiche)
        self.equipage[nom] = PE.de(self, nom, D.entree(fiche, self.jour))
        PAS.attribuer(self, nom)
        self.recrues += 1
        P.recrue(self, fiche["specialite"])
        from . import sante as SA, physiologie as PH
        if SA.presente(self):
            corps = SA.initialiser(self, nom, INT.minute(self))
            recrue = self.equipage[nom]
            age = self.age(recrue) if "naissance" in recrue else 30
            PH.initialiser(corps, age, graine=self.graine, nom=nom)
            corps.setdefault("minute_arrivee", INT.minute(self))
        return nom

    def _adresses_equipage(self):
        return {self.capitaine["nom"], *self.equipage, *(a["nom"] for a in self.anciens),
                *self.perso["absents"], *self.vie.get("adresses_quittees", ())}

    def _nom_libre(self, cle):
        n, total = H.tirage(self.graine, "nom", self.jour, cle), len(C.PRENOMS) * len(C.NOMS)
        pris = self._adresses_equipage() | set((self.vie.get("familles") or {}).get("enfants", {}))
        for i in range(total + len(pris) + 1):  # au-delà des noms connus, on numérote
            j = (n + i) % total
            nom = f"{C.PRENOMS[j % len(C.PRENOMS)]} {C.NOMS[j // len(C.PRENOMS)]}" + (f" {i // total + 1}" if i >= total else "")
            if nom not in pris:
                return nom

    def _personne(self, nom):
        trouves = [n for n in self.equipage if n.lower() == nom.lower()] or [n for n in self.equipage if n.lower().startswith(nom.lower())]
        if not nom or len(trouves) != 1:
            raise Interdit(f"{'Plusieurs personnes correspondent' if len(trouves) > 1 and nom else 'Personne ne correspond'} : « {nom} ».")
        return trouves[0]

    def promouvoir(self, nom):
        """Fait d'un matelot un sous-officier."""
        nom = self._personne(nom)
        p = self.equipage[nom]
        if p["grade"] != C.MATELOT:
            raise Interdit(f"{nom} est déjà {p['grade']}.")
        if p["competence"] < C.COMPETENCE_SOUS_OFFICIER:
            raise Interdit(f"{nom} n'a pas le brevet de sous-officier.")
        p["grade"] = C.SOUS_OFFICIER
        R.reagir(self, "promouvoir", nom)
        return nom

    def nommer(self, poste, nom):
        """Donne un poste d'officier ; l'ancien titulaire redevient sous-officier."""
        if poste not in C.POSTES:
            raise Interdit("Postes : " + ", ".join(C.POSTES) + ".")
        nom, regle = self._personne(nom), C.POSTES[poste]
        p = self.equipage[nom]
        if refus := COM.droit(self, f"poste:{poste}"):
            raise Interdit(refus)
        if regle["specialite"] and p["specialite"] != regle["specialite"]:
            raise Interdit(f"{regle['nom']} : il faut la spécialité {regle['specialite']}, {nom} a {p['specialite']}.")
        if regle.get("libre"):  # une charge, pas un grade
            self.postes[poste] = nom
            return nom
        if p["competence"] < C.COMPETENCE_OFFICIER:
            raise Interdit(f"{nom} n'a pas le brevet d'officier.")
        if nom in (n for k, n in self.postes.items() if not C.POSTES[k].get("libre")):
            raise Interdit(f"{nom} tient déjà un poste.")
        ancien = self.postes.get(poste)
        if ancien:
            self.equipage[ancien]["grade"] = C.SOUS_OFFICIER
        self.postes[poste] = nom
        p["grade"] = C.OFFICIER
        R.reagir(self, "promouvoir", nom)
        return nom

    def debarquer(self, nom):
        return COM.renvoyer(self, nom)

    def _quitter(self, nom):
        from . import sante as SA
        corps = SA.corps(self, nom)
        if corps:
            corps["hors_bord"] = True
        self.postes = {k: v for k, v in self.postes.items() if v != nom}
        self.vie.setdefault("adresses_quittees", []).append(nom)
        del self.equipage[nom]
        perdues = self.bord.perdre(nom)
        if perdues:
            self.noter(f"{nom} emporte ce que personne d'autre ne savait : {TECHNOS[perdues[0]].nom}" + (f" et {len(perdues) - 1} autres." if len(perdues) > 1 else "."))
        self._actualiser()

    # --- Argent ----------------------------------------------------------------------
    def crediter(self, nom, montant):
        """Verse sur l'épargne d'une personne du bord, capitaine compris."""
        p = self.capitaine if nom == self.capitaine["nom"] else self.equipage.get(nom)
        if p:
            p["epargne"] = round(p.get("epargne", 0) + montant)

    def encaisser(self, montant):
        """Une recette du vaisseau. La moitié rembourse d'abord ce que l'on doit aux ports."""
        rendu = min(self.dette, montant // 2)
        self.dette -= rendu
        self.credits += montant - rendu

    def verser(self, montant):
        """Le capitaine met de sa poche dans la caisse du vaisseau."""
        if not 1 <= montant <= self.capitaine["epargne"]:
            raise Interdit(f"Votre épargne : {self.capitaine['epargne']} crédits.")
        self.capitaine["epargne"] -= montant
        self.credits += montant

    def soldes(self):
        """{nom: paie du mois}. Le capitaine vient en premier."""
        return {self.capitaine["nom"]: self.grade["solde"], **{n: C.SOLDES[p["grade"]] for n, p in self.equipage.items()}}

    def paie_du_vaisseau(self):
        """Ce que la caisse doit payer chaque mois, une fois retirée la part prise en charge par l'ONU ou le camp."""
        soldes = list(self.soldes().values())
        n = self.effectif()
        return round(sum(soldes[:n]) * (1 - self.statut()["paie"]) + sum(soldes[n:]))

    def budget(self):
        """Versé chaque mois à la caisse. Il suit le grade, et ce que le bord sait faire des technologies."""
        comprises = sum(e >= C.COMPRIS for k, e in self.bord.etats.items() if TECHNOS[k].palier)
        return round(self.grade["budget"] * (1 + min(1, comprises / 200)) * self.statut()["budget"])

    def frais(self, m):
        """Vivres, ergols et droits de quai d'un voyage que personne ne ravitaille."""
        jours, vol = self.trajet(m) or 0, self.plan(m)
        if vol and vol.get("orbite"):   # un moteur faible file des mois sans rien brûler : on paie le gaz, pas la durée
            return round(jours * self.personnes(m) + PRIX_ERGOLS * sum(vol["tonnes"].values()))
        return round(jours * (self.personnes(m) + 0.05 * self.vaisseau.bilan(self.charge(), self.personnes(m))["masse"]))

    def _mensuel(self):
        """Le jour de paie, l'âge, et les rancunes du pays."""
        self.credits += self.budget()
        soldes, du = self.soldes(), self.paie_du_vaisseau()
        if du + self.arrieres <= self.credits:
            self.credits -= du + self.arrieres
            for n, montant in [*soldes.items(), *self.dus.items()]:
                self.crediter(n, montant)
            if self.arrieres:
                self.noter("Les paies en retard sont réglées.")
            self.arrieres, self.dus = 0, {}
        else:
            self.arrieres += du
            part = du / sum(soldes.values())
            for n, montant in soldes.items():
                self.crediter(n, montant * (1 - part))
                self.dus[n] = round(self.dus.get(n, 0) + montant * part, 1)
            for p in self.equipage.values():
                p["confiance"] = max(0, p["confiance"] - 50)
            A.grief(self, "paie", "les paies n'arrivent plus")
            self.noter(f"La caisse ne peut pas payer l'équipage : {self.arrieres} crédits en retard.")
        P.mois(self)
        A.ceux_du_pays(self)
        COM.mois(self)
        self._vieillir()

    def _butin(self, montant):
        """Une prise se partage : le camp, l'équipage, puis le vaisseau."""
        camp, bord = round(montant * self.statut()["camp"]), round(montant * C.PART_DE_PRISE)
        gens = [self.capitaine["nom"], *self.equipage]
        for n in gens:
            self.crediter(n, bord / len(gens))
        self.encaisser(montant - camp - bord)
        return f"Butin : {montant} crédits. {bord} pour l'équipage, " + (f"{camp} pour {H.LE[self.allegeance['camp']]}, " if camp else "") + f"{montant - camp - bord} pour le vaisseau."

    def suivant(self):
        """Le grade au-dessus, ou None."""
        return self._grade(self.echelon + 1) if self.echelon + 1 < len(C.CARRIERE) else None

    def _eclat(self):
        """Une action d'éclat par mission. Assez d'éclats, et le grade vient seul."""
        self.eclats += 1
        g = self.suivant()
        if g and self.eclats >= g["eclats"]:
            self._monter(f"Après {self.eclats} missions d'éclat")
        elif g:
            self.noter(f"Action d'éclat : {self.eclats} sur {g['eclats']} pour devenir {g['nom'].lower()}.")

    def _monter(self, comment):
        self.echelon += 1
        self.eclats = 0
        self.noter(f"{comment}, vous êtes promu : {self.grade['nom']}.")
        self._promouvoir_vaisseau()

    def promotion(self):
        """Achète le grade suivant avec l'influence gagnée auprès de celui que l'on sert."""
        self._a_quai()
        g, f = self.suivant(), A.servi(self)
        if self.onu and not self.echelon:
            raise Interdit("Un sous-lieutenant passe lieutenant après sa première mission.")
        if not g:
            raise Interdit("Il n'y a pas de grade plus élevé.")
        if self.relations[f] < g["influence"]:
            raise Interdit(f"{g['nom']} : il faut {g['influence']} crédits relationnels ({f}), vous en avez {self.relations[f]}. Ou {g['eclats']} missions d'éclat, vous en avez {self.eclats}.")
        self.relations[f] -= g["influence"]
        self._monter(f"Contre {g['influence']} crédits relationnels ({f})")
        return self.grade["nom"]

    def _promouvoir_vaisseau(self):
        """Un nouveau grade agrandit la cale et paie, une fois, la refonte du vaisseau."""
        self._agrandir_cale()
        while self.promu < self.rang:
            self.promu += 1
            if self.onu:
                self.credits += C.GRADES[self.promu]["refonte"]
                self.noter(f"L'ONU verse {C.GRADES[self.promu]['refonte']} crédits pour l'avenir de La Parole : un autre vaisseau, ou son chantier.")

    # --- Commandement -------------------------------------------------------------------
    def _vieillir(self):
        if not self.mission:
            for n in [n for n, p in self.equipage.items() if self.age(p) >= C.RETRAITE]:
                metier = self.equipage[n]["specialite"]
                self._quitter(n)
                self.noter(f"{n} prend sa retraite, à {C.RETRAITE} ans.")
                if self.onu:
                    EF.parti(self, n, metier, "retraite")
        age = self.age(self.capitaine)
        if age >= C.RETRAITE and H.tirage(self.graine, "age", self.jour) % 1000 < 3 * (age - C.RETRAITE + 1):
            self.mourir(None, f"mort de vieillesse à {age} ans")

    def mourir(self, nom=None, cause="victime du service"):
        """Une mort à bord. Sans nom, ou avec le sien, c'est le capitaine : la partie continue avec son successeur."""
        from . import sante as SA
        cible = self.capitaine["nom"] if nom is None else nom
        corps = SA.corps(self, cible)
        if corps:
            SA.declarer_deces(self, cible, cause)
            corps["carriere"] = True
            corps["hors_bord"] = True
        if nom in (None, self.capitaine["nom"]):
            return self.succeder(None, cause)
        nom = self._personne(nom)
        P.deuil(self, nom)
        PSY.choc(self, [n for n in self.equipage if n != nom], 6, f"mort de {nom}")
        PSY.choc(self, [n for n in self.equipage if n != nom and self.vie["liens"].get(V._cle(n, nom), 0) >= V.AMIS], 12, f"perte de {nom}")
        self._quitter(nom)
        proches = [n for n in self.equipage if self.vie["liens"].get(V._cle(n, nom), 0) >= V.AMIS]
        V._confiance(self, proches, -80)
        if proches:
            A.grief(self, "deuil", f"la mort de {nom} sous vos ordres", proches)
        self.noter(f"Le bord pleure la mort de {nom} : {cause}.")
        return [self.journal[-1][1]]

    def _encore_la(self, nom):
        """Un mort ne prend pas le commandement, même s'il figure encore au rôle."""
        corps = ((self.vie.get("sante") or {}).get("gens") or {}).get(nom) or {}
        return not corps.get("decede")

    def _releve_du_port(self):
        """Un port n'envoie quelqu'un que si l'on peut monter à bord. En vol, personne n'apparaît."""
        if self.mission:
            return False
        sim = getattr(self, "bord3d", None)
        if sim is not None and sim.gaz and not any(sim.respirable(case) for case in sim.gaz):
            return False
        return True

    def successeur(self):
        """Le second, sinon le plus gradé, sinon le plus compétent. Un mort n'est pas choisi."""
        ordre = (C.OFFICIER, C.SOUS_OFFICIER, C.MATELOT)
        vivants = {n: p for n, p in self.equipage.items() if self._encore_la(n)}
        second = self.postes.get("second")
        if second in vivants:
            return second
        return min(vivants, key=lambda n: (ordre.index(vivants[n]["grade"]), -vivants[n]["competence"], n), default=None)

    def succeder(self, nom, cause):
        """Le commandement change de mains, et le joueur avec lui. Le nouveau garde ses liens, ses économies et ses rancunes."""
        ancien, nom = self.capitaine, nom or self.successeur()
        if nom and not self._encore_la(nom):
            nom = self.successeur()
        self.anciens.append({"nom": ancien["nom"], "personne_id": ancien["personne_id"],
                             "jour": self.jour, "cause": cause})
        if self.mission and self.mission.pop("eclat", False):
            # L'action a eu lieu sous ce commandement. La relève pourra
            # encore se distinguer, sans hériter de ce fait à l'escale.
            m = self.mission["contenu"]
            self.anciens[-1]["eclat_en_cours"] = {
                k: m[k] for k in ("id", "type", "vers", "occurrence", "pli") if k in m}
            self.mission["eclat_avant_releve"] = [
                p["personne_id"] for n, p in self.equipage.items() if self._au_role_a_l_arrivee(n)]
        self.bord.perdre(ancien["nom"])
        self.dus.pop(ancien["nom"], None)
        if nom:
            fiche = self.equipage.pop(nom)
            self.postes = {k: v for k, v in self.postes.items() if v != nom}
        elif self._releve_du_port():
            # À quai, et seulement si l'on peut monter à bord : le port envoie quelqu'un.
            nom = self._nom_libre("capitaine")
            fiche = D.entree({"specialite": "navigation", "competence": 600, "technique": 200, **self._etat_civil(nom, 30, 12)}, self.jour)
        else:
            self.noter(f"{ancien['nom']} : {cause}. Plus personne ne peut prendre le commandement.")
            return [self.journal[-1][1]]
        IDS.assurer_personne(self, fiche)
        if ancien.get("personnalite"):
            self.anciens[-1]["personnalite"] = ancien["personnalite"]
        self.capitaine = {**fiche, "nom": nom, "grade": C.OFFICIER}
        from . import personnalites as PN
        PN.initialiser(self, nom, self.capitaine)
        from . import sante as SA, physiologie as PH
        if SA.presente(self):
            vieux = SA.corps(self, ancien["nom"])
            if vieux:
                vieux["hors_bord"] = True
            corps = SA.initialiser(self, nom, INT.minute(self))
            corps["hors_bord"] = False
            PH.initialiser(corps, self.age(self.capitaine) if "naissance" in self.capitaine else 30,graine=self.graine,nom=nom)
            corps.setdefault("minute_arrivee", INT.minute(self))
        P.succession(self, ancien)
        for n, p in self.equipage.items():  # chacun regarde le nouveau capitaine selon ce qu'ils ont vécu ensemble
            p["confiance"] = min(1000, max(0, round((p["confiance"] + 500) / 2 + 3 * self.vie["liens"].get(V._cle(n, nom), 0))))
        self.griefs = []
        self.service = self.eclats = 0  # le grade reste au vaisseau, l'avancement repart
        self.relations = {f: round(r * 0.6) for f, r in self.relations.items()}
        self.contacts = {o: round(r * 0.6) for o, r in self.contacts.items()}
        self.noter(f"{ancien['nom']} : {cause}. {nom} prend le commandement.")
        return [self.journal[-1][1], f"Vous êtes maintenant {nom}, {self.age(self.capitaine)} ans."]

    def _distribuer(self, m):
        """Une mission écrite cite l'équipage d'origine : on y met ceux qui ont pris la place des absents."""
        absents = [n for n in C.EQUIPAGE if n not in self.equipage]
        if not absents or not self.equipage:
            return m
        texte = json.dumps(m, ensure_ascii=False)
        for n in absents:
            if re.search(rf"\b{n}\b", texte):
                s = C.EQUIPAGE[n]["specialite"]
                autre = min(self.equipage, key=lambda x: (x in texte, self.equipage[x]["specialite"] != s, -self.equipage[x]["competence"], x))
                texte = re.sub(rf"\b{n}\b(?! [A-Z])", autre, texte)
        return json.loads(texte)

    def _avertir(self):
        a = self.allegeance
        if self.onu and self.relations["ONU"] <= A.ALERTE_ONU and not a["averti"]:
            a["averti"] = True
            self.noter("Avertissement de l'ONU : encore quelques fautes, et l'on vous retirera le vaisseau.")
        elif self.relations["ONU"] > 0:
            a["averti"] = False

    def detourner(self, lieu):
        """Le port prévu ne nous recevra plus : on change de route et l'on perd l'indemnité."""
        m = self.mission
        m["contenu"] = {**m["contenu"], "id": "libre", "vers": lieu, "indemnite": 0, "etapes": list(m["contenu"]["etapes"][:m["etape"] + 1])}
        if "voyage" in (self.vie.get("quarts") or {}):
            for k in ("passage", "etapes", "engager"):   # on ne s'arrête plus là où l'on allait
                (self.vie.get("solaire") or {}).pop(k, None)
        if DT.en_vol(self, sans_route=True):
            try:
                NAV.changer(self, NAV.droit(self, m["contenu"]))
            except Interdit as x:   # trop près d'une planète, ou trop loin de tout : le pilote cherchera en route
                self.noter(str(x))
        self.noter(f"Changement de route : {lieu}.")
        return f"Le port prévu ne vous recevra plus. Cap sur {lieu}."

    def rallier(self, quoi):
        """quoi : onu, service, corsaire, libre ou pirate, depuis le port du camp voulu. À l'ONU, on ne peut que signer en secret une lettre de course."""
        self._a_quai()
        if self.onu and (quoi != "corsaire" or not A.offres(self)):
            raise Interdit("Vous servez l'ONU. On ne la quitte que par un renvoi ou une mutinerie. Mais dans un port qui n'est pas le sien, une lettre de course peut se signer en secret.")
        offre = next((o for o in A.offres(self) if o[0] == quoi), None)
        if not offre:
            raise Interdit("Ici, vous pouvez rallier : " + ", ".join(o[0] for o in A.offres(self)) + ".")
        if offre[2]:
            raise Interdit(H.maj(offre[2]) + ".")
        if self.onu:
            COM.masquer(self, offre[1])
            return [self.journal[-1][1]]
        return A.changer(self, *offre[:2])

    # --- Vie à bord ------------------------------------------------------------------
    def regler_rythme(self, rythme):
        if rythme not in V.RYTHMES:
            raise Interdit("Rythmes : " + ", ".join(V.RYTHMES) + ".")
        self.vie["rythme"] = rythme

    def regler_priorite(self, cible, niveau):
        """cible : une tâche, ou tout un service. À 200 personnes, on dirige par service."""
        if cible not in V.besoins(self) and cible not in C.SPECIALITES:
            raise Interdit("Donnez une tâche ou un service, comme dans l'écran vie.")
        if niveau not in V.PRIORITES:
            raise Interdit("Niveaux : " + ", ".join(V.PRIORITES) + ".")
        self.vie["priorites"][cible] = niveau

    def prendre_quart(self, tache):
        if tache not in V.besoins(self):
            raise Interdit("Cette tâche n'existe pas à bord. Tapez vie.")
        self.vie["quart"] = tache

    # --- Missions -------------------------------------------------------------------
    def _agrandir_cale(self):
        """Un grade plus élevé donne accès à une cale plus grande ; elle ne rétrécit jamais."""
        v, (l, h) = self.vaisseau, self.grade["cale"]
        v.largeur, v.hauteur, v.etages = max(v.largeur, l), max(v.hauteur, h), max(v.etages, self.grade.get("etages", 1))

    def agrandir(self):
        """Sans l'ONU, la place au chantier s'achète."""
        self._a_quai()
        if self.onu:
            raise Interdit("L'ONU agrandit la cale à chaque promotion.")
        if C.LIEUX[self.lieu]["niveau"] < 3:
            raise Interdit("Chantier de niveau 3 nécessaire.")
        suite = [g for g in C.GRADES if g["cale"][0] > self.vaisseau.largeur]
        if not suite:
            raise Interdit("Aucun chantier ne propose une cale plus grande.")
        prix = suite[0]["refonte"] // 2
        if prix > self.credits:
            raise Interdit(f"Il faut {prix} crédits, vous en avez {self.credits}.")
        self.credits -= prix
        v = self.vaisseau
        v.largeur, v.hauteur, v.etages = suite[0]["cale"][0], max(v.hauteur, suite[0]["cale"][1]), max(v.etages, suite[0]["etages"])
        return prix

    def accepter(self, numero):
        """Prend une des missions proposées par le port."""
        self._a_quai()
        if self.choisie:
            raise Interdit("Une mission est déjà acceptée. Pour la rendre : renoncer.")
        offres = self.offres()
        if not 1 <= numero <= len(offres):
            raise Interdit("Cette mission n'existe pas. Tapez missions.")
        manque = T.obstacles(self, offres[numero - 1])
        if manque:
            raise Interdit("Hors de portée de ce vaisseau : " + ", ".join(manque) + ".")
        self.choisie = json.loads(json.dumps(offres[numero - 1]))
        EV.enregistrer_contrat(self, self.choisie)
        return self.choisie

    def renoncer(self):
        self._a_quai()
        if not self.choisie:
            raise Interdit("Aucune mission acceptée.")
        if self.choisie.get("de_son_chef"):
            INS.revenir(self)
            return
        T.lier(self, self.choisie["client"], -T.CONTACT)
        self.choisie = None

    def noter(self, texte):
        self.journal.append([self.jour, texte])

    def reporter(self):
        """Remet une mission trop ambitieuse à plus tard, le temps d'un courrier ; un second appel la reprend."""
        self._a_quai()
        if not self.reportee and not self.mission_suivante().get("reportable"):
            raise Interdit("Cette mission ne se reporte pas.")
        self.reportee = not self.reportee
        return self.reportee

    def partir(self):
        PS.equiper(self)
        self._a_quai()
        obstacles = self.empechements()
        if obstacles:
            raise Interdit("Départ refusé :\n- " + "\n- ".join(obstacles))
        m = self.mission_suivante()
        pret = m.get("de_son_chef") or m.get("embarquee")
        m = m if pret else PL.embarquer(self, m)
        su = RE.au_depart(self, m) | ({"agent": m["sort"]} if m.get("sort") else {})
        vol = self.plan(m)
        duree = vol["jours"]
        if not self.statut()["ravitaille"]:
            frais = self.frais(m)
            paye = min(frais, self.credits)
            self.credits -= paye
            self.dette += frais - paye
        if "quarts" in self.vie:  # l'intendant charge pour cette route-là, avec la marge demandée
            from . import objets_bord as OB
            from . import quarts as Q
            OB.ravitailler(self, Q.Plan(self))
        self._avertir()
        affaire = V.etape(self)
        if affaire:  # après les évènements de la route, avant l'arrivée
            etapes = list(m["etapes"])
            i = next((i for i, e in enumerate(etapes) if e["moment"] == "arrivee"), len(etapes))
            m = {**m, "etapes": [*etapes[:i], affaire, *etapes[i:]]}
        crise = A.etape(self)
        if crise:
            etapes = list(m["etapes"])
            i = next((i for i, e in enumerate(etapes) if e["moment"] == "arrivee"), len(etapes)) if crise["moment"] == "route" else len(etapes)
            m = {**m, "etapes": [*etapes[:i], crise, *etapes[i:]]}
        rencontre = None if self.onu and not self.acte or any(e and e.get("moment") == "route" for e in m["etapes"]) else PAS.etape(self, duree)
        if rencontre:  # une seule affaire par trajet, et jamais au premier
            m = {**m, "etapes": [rencontre, *m["etapes"]]}
        m = INS.partir(self, m) if pret else self._distribuer(OC.preparer(self, AM.preparer(self, CV.embarquer(self, m))))
        if m.get("passagers"):
            self.decouvrir("personnalite")
        self.choisie = None
        from . import hygiene as HY
        HY.retour_escale(self)
        self.mission = {"contenu": m, "etape": -1, "duree": duree, "jours": 0, "plan": vol, **su}
        self.vie.pop("solaire", None)   # repartir dans la minute de l'arrivée gardait la route du voyage fini
        B3.faire_les_pleins(self)
        PR.partir(self, vol)
        if "fait" in m:
            H.fait(self.monde, m["fait"])["porte"] = True
        self.noter(f"Départ de {m['de']} vers {m['vers']} : {m['titre']}.")
        EC.partir(self)
        G.depart(self)
        SE.repartir(self)
        self._avancer()

    def etape(self):
        """L'évènement en attente d'un choix, ou None."""
        if (self.vie.get("quarts") or {}).get("voyage"):  # on y va, minute par minute
            return None
        return self.mission and self.mission["contenu"]["etapes"][self.mission["etape"]]

    def devis(self, choix):
        """Ce que coûte en route le détour ou l'arrêt des moteurs de ce choix, d'après l'état du vol à cet instant : voir detours.py. None s'il n'y en a pas."""
        detour, jours = choix["effets"].get("detour"), choix["effets"].get("jours")
        if not self.mission or not detour and not (jours and DT.en_vol(self)):
            return None
        detour = detour or [f"coupe {jours}"]
        solaire, sim = self.vie.get("solaire") or {}, getattr(self, "bord3d", None)
        cle = (self.jour, self.mission["etape"], self.mission["duree"], solaire.get("secondes"), detour[0], sim and tuple(sim.vol.ergols.values()), sim and tuple(sorted(map(str, sim.eteints))))
        if getattr(self, "_devis", (None,))[0] != cle:   # la page le redemande sans cesse
            self._devis = cle, DT.couper(self, jours) if isinstance(detour[0], str) else DT.chiffrer(self, jours=detour[0])
        return self._devis[1]

    def choix(self):
        """[(choix, raison de l'impossibilité ou None)], sans les options encore secrètes."""
        def obstacle(c):
            if c.get("exige") and not self.vaisseau.nombre(c["exige"]):
                return f"il faut : {C.TUILES[c['exige']]['nom'].lower()}"
            if G.poste_sous_vide(self, c.get("exige")):
                return f"{C.TUILES[c['exige']]['nom']} en compartiment dépressurisé"
            if -c["effets"].get("credits", 0) > self.credits:
                return f"il faut {-c['effets']['credits']} crédits"
            if c.get("poste") and not self.postes.get(c["poste"]):
                return f"poste vacant : {C.POSTES[c['poste']]['nom'].lower()}"
            devis = self.devis(c)
            return devis and devis["refus"]

        return [(c, obstacle(c)) for c in self.etape()["choix"] if c.get("si") in (None, *self.drapeaux)]

    def _route(self, jours, *, continu=False):
        while jours > 0:
            jours -= 1
            self._un_jour()
            self.mission["jours"] += 1
            PR.surveiller(self)
            retard = self.mission.pop("retard", 0)
            if not continu:
                jours += retard  # ancien jeu au jour le jour
            # En temps continu la nouvelle durée du trajet n'est pas du temps vécu.
            self._services_en_route()

    def _services_en_route(self):
        """Les services du bord avancent aussi sans contrat."""
        self._travailler(HEURES_ROUTE, True)
        self._rechercher(HEURES_ROUTE)
        V.journee(self)
        if not EAU.a_quai(self):
            EAU.journee(self)
        B3.fuites_oxygene(self)
        B3.electrolyser(self)
        B.journee(self)
        P.journee(self)
        COM.journee(self)
        if self.mission:
            COM.imprevus(self)
        INT.journee(self)
        VI.journee(self)
        EQ.journee(self)
        PSY.journee(self)
        PAS.journee(self)

    def _avancer(self):
        m, etapes = self.mission, self.mission["contenu"]["etapes"]
        m["etape"] += 1
        while m["etape"] < len(etapes):
            e = etapes[m["etape"]]
            if "scene" in e:  # elle s'écrit maintenant, selon ce qui s'est passé
                e = etapes[m["etape"]] = CV.scene(self, e) if e["scene"].startswith("convoi_") else PL.scene(self, e)
            if e and e.get("si") in (None, *self.drapeaux):
                break
            m["etape"] += 1
        fini = m["etape"] >= len(etapes)
        jours = 0
        if fini or etapes[m["etape"]]["moment"] == "arrivee":
            jours = max(0, m["duree"] - m["jours"])
        elif etapes[m["etape"]].get("approche"):
            jours = etapes[m["etape"]]["approche"]
        elif m["jours"] == 0 and etapes[m["etape"]]["moment"] == "route":
            jours = m["duree"] // 2
        but = "arrivee" if fini or etapes[m["etape"]]["moment"] == "arrivee" else "passage" if etapes[m["etape"]].get("approche") else "route"
        reprise = m.pop("reprise", None)
        if reprise:  # le bord s'est soulevé avant cette étape : on finit le chemin
            jours = max(1, jours) if but == "arrivee" else reprise["jours"]
        # Pendant une décision au port le monde continue. Une réponse ne
        # rétablit ni le rendez-vous perdu ni les travaux encore en cours.
        attente_quai = (fini and m["contenu"].get("de") != m["contenu"].get("vers")
                         and (DT.en_vol(self, sans_route=True) or DT.amarre(self)))
        if (jours or attente_quai) and "quarts" in self.vie:  # _parvenir attendra le rendez-vous
            self.vie["quarts"]["voyage"] = {"jours": jours, "fini": fini, "but": but}
            return
        while jours > 0:
            jours -= 1
            self._route(1)
            if jours and self.gronder(jours, but):
                return
        if fini:
            self._terminer()
        else:
            PAS.plaideurs(self)

    def gronder(self, jours, but):
        """Le bord peut vous interrompre en plein trajet : voir allegeance.py. jours : ce qu'il restait avant l'étape suivante."""
        crise = A.en_route(self)
        if not crise:
            return False
        m = self.mission
        etapes, i = m["contenu"]["etapes"], m["etape"]
        m["contenu"] = {**m["contenu"], "etapes": [*etapes[:i], crise, *etapes[i:]]}
        m["reprise"] = {"jours": jours, "but": but}
        if "quarts" in self.vie:
            self.vie["quarts"]["voyage"] = None
        return True

    def _parvenir(self):
        """Fin d'un trajet joué minute par minute."""
        voyage, self.vie["quarts"]["voyage"] = self.vie["quarts"]["voyage"], None
        fini, m = voyage["fini"], self.mission
        if voyage.get("but", "arrivee") == "arrivee" and m["duree"] > m["jours"]:  # arrivé plus tôt que prévu : le trajet ne reprend pas
            m["duree"] = m["jours"]
        if fini:
            self._terminer()
        else:
            PAS.plaideurs(self)

    def choisir(self, numero):
        if not self.etape():
            raise Interdit("Aucun choix en attente.")
        options = self.choix()
        if not 1 <= numero <= len(options):
            raise Interdit("Ce choix n'existe pas.")
        choix, obstacle = options[numero - 1]
        if obstacle:
            raise Interdit(f"Impossible : {obstacle}.")
        e = choix["effets"]
        if e.get("apaiser") == "quarts":
            # La confiance entre dans la proposition. Émettre avant tout effet
            # du choix, et le laisser intact si un destinataire ne peut recevoir.
            from . import quarts as Q
            Q.accepter(self)
            # L'apaisement est déjà effectué. Ne pas modifier le choix enregistré.
            e = e.copy()
            del e["apaiser"]
        from . import temoignages as TEM
        TEM.relever_faits_monde(self)
        self.decouvrir(*self.etape().get("decouvre", ()))
        resultat = [choix["suite"]] if choix["suite"] else []
        if "detour" in e:
            (self.vie.get("solaire") or {}).pop("passe", None)
            resultat.append(DT.inscrire(self, self.devis(choix), e["detour"][1]))
            if "sur_place" in choix:   # la suite nous attend là-bas
                etapes, i = self.mission["contenu"]["etapes"], self.mission["etape"] + 1
                ici = {"moment": "route", "approche": ceil(e["detour"][0]), "texte": choix["sur_place"]["texte"],
                       "choix": [{"texte": "Reprendre la route", "suite": "", "effets": choix["sur_place"]["effets"]}]}
                self.mission["contenu"] = {**self.mission["contenu"], "etapes": [*etapes[:i], ici, *etapes[i:]]}
        resultat += PAS.juger(self, numero - 1)
        for f, n in e.get("rel", {}).items():
            self.relations[f] += n
        self.service += e.get("service", 0)
        if e.get("eclat") or e.get("service", 0) >= T.ECLAT:
            self.mission["eclat"] = True
        if "manque" in e:
            self.mission["manque"] = e["manque"]
        if "contact" in e:
            T.lier(self, self.mission["contenu"]["client"], e["contact"])
        if e.get("epave") or e.get("prise"):
            modele, epave = F.epave(self) if e.get("epave") else F.prise(self)
            self.mission["epave"] = [modele, epave.exporter()]
        self.credits = max(0, self.credits + e.get("credits", 0))
        for p in self.equipage.values() if "confiance_tous" in e else ():
            p["confiance"] = min(1000, max(0, p["confiance"] + e["confiance_tous"]))
        blesses = [n for n, d in [*e.get("confiances", ()), *([e["confiance"]] if "confiance" in e else ())] if d < 0 and n in self.equipage]
        if blesses or e.get("confiance_tous", 0) < 0:
            A.grief(self, "choix", f"« {choix['texte']} »", blesses)
        if e.get("butin") and self.allegeance.get("masque"):  # une prise fait des témoins
            self.allegeance["soupcon"] = min(100, self.allegeance["soupcon"] + 8)
        if "butin" in e:
            resultat.append(self._butin(e["butin"]))
        if "lien" in e and all(n in self.equipage for n in e["lien"][:2]):
            V.lier(self, *e["lien"], "veillee")
        for nom, delta in [*e.get("confiances", ()), *([e["confiance"]] if "confiance" in e else ())]:
            if nom in self.equipage:
                self.equipage[nom]["confiance"] = min(1000, max(0, self.equipage[nom]["confiance"] + delta))
        R.juger_choix(self, e)
        source = self.mission["contenu"].get("fait", self.mission["contenu"].get("source"))
        if source is not None:
            H.appliquer(self.monde, e, source)
            if "parole" in e and self.mission["contenu"]["id"] == "histoire":  # une nouvelle livrée, pas un acte du bord
                SO.temoigner(self.societe, self.monde, source, H.LIEU[e["parole"]["g"]], e["parole"]["type"] == "parole")
        OC.apres_choix(self, e)
        if e.get("debarque") in self.equipage:
            self._quitter(e["debarque"])
        P.appliquer(self, e)
        resultat += PL.appliquer(self, e) + AM.appliquer(self, e) + RE.appliquer(self, e) + CV.appliquer(self, e)
        resultat += PAS.appliquer(self, e)
        resultat += V.appliquer_quarts(self, e)
        if "drapeau" in e:
            self.drapeaux.append(e["drapeau"])
        if "jours" in e:
            ligne = DT.retarder(self, e["jours"], self.devis(choix) if "detour" not in e else None)
            resultat += [ligne] if ligne else []
        if "choc" in e:
            resultat += self._choc(e["choc"])
        self.noter(f"Choix : {choix['texte']}.")
        resultat += A.appliquer(self, e)
        TEM.relever_faits_monde(self)
        self._avancer()
        return resultat

    def _choc(self, force, rang=0):
        """Un impact sur une tuile de coque, plus faible sur ses voisines. rang : le combientième du même jour."""
        coques = sorted(c for c, d in self.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "coque")
        n = int.from_bytes(sha256((f"{self.graine}|choc|{self.jour}|{self.service}" + (f"|{rang}" if rang else "")).encode()).digest()[:4], "big")
        ou = coques[n % len(coques)]
        self.decouvrir("attaque")
        protege = (0.6 if self.vaisseau.nombre("bouclier") else 1) * (1 - PR.esquive(self))  # il dévie la part ionisée du souffle
        PSY.choc(self, list(self.equipage), 3, "impact")
        avant = sum(not e for _, e in self.vaisseau.compartiments())
        protege *= 0.85 if self.postes.get("armement") else 1
        touchees = [self.vaisseau.frapper(ou, int(force * protege))]
        touchees += [self.vaisseau.frapper(c, int(force * protege) // 2) for c in contact(ou)]
        touchees = [t for t in touchees if t]
        explosions = MA.exploser(self.vaisseau, [ou, *contact(ou)])
        lignes = [f"Impact en {dire(ou)} : {len(touchees)} tuiles touchées, la pire à {min(t['etat'] for t in touchees) // 10} %." + (" Un réservoir explose." if explosions else "")]
        if sum(not e for _, e in self.vaisseau.compartiments()) > avant:
            jours = 1 if self.postes.get("securite") else 2
            DT.retarder(self, jours)
            if n // 1000 % 100 < C.RISQUE_BRECHE:
                gens = [None, *sorted(self.equipage)]
                lignes += self.mourir(gens[n // 10**5 % len(gens)], "victime du vide quand la coque a cédé")
            lignes.append(f"Un compartiment s'ouvre sur le vide. Les portes étanches tiennent ; colmater coûte {jours} jour(s).")
        self.noter(lignes[0])
        return lignes

    def _au_role_a_l_arrivee(self, nom):
        """Une incapacité de commander ne retire pas du rôle de la traversée."""
        from . import sante as SA
        if nom in self.perso["absents"]:
            return False
        if nom == self.capitaine["nom"]:
            # Sans relève, la fiche du dernier titulaire reste accessible.
            # Les anciennes carrières au jour n'ont pas toujours de corps.
            identite = IDS.personne(self)
            if any(a["personne_id"] == identite if a.get("personne_id") else a["nom"] == nom
                   for a in self.anciens):
                return False
        corps = SA.corps(self, nom)
        if "quarts" in self.vie and (nom not in self.vie["quarts"]["gens"] or corps is None):
            return False
        return not corps or not (corps.get("decede") or corps.get("hors_bord"))

    def _terminer(self):
        from . import temoignages as TEM
        TEM.relever_faits_monde(self)
        m = self.mission["contenu"]
        self.lieu, self.quai, self.recrues, self.reportee = m["vers"], 0, 0, False
        self.vie["engages"] = []
        self._promouvoir_vaisseau()
        part, doute = PL.temoignage(self)
        if doute:
            self.noter(doute)
        CV.peser(self)
        gagne = round(m["indemnite"] * (1 + self.effet("commerce")) * P.indemnite(self) * part * (1 - T.manque(self)))
        retenue = A.retenue(self)
        if retenue and gagne:
            gagne = round(gagne * (1 - retenue))
            self.relations[A.servi(self)] -= 2
            self.noter(f"L'équipage a raconté son voyage sur le quai. {round(100 * retenue)} % de l'indemnité sont retenus, et l'on parle de vous.")
        self.encaisser(gagne)
        # Compter le voyage avant que l'escale n'envoie des gens étudier à terre.
        titulaire = self._au_role_a_l_arrivee(self.capitaine["nom"])
        participants = [p for nom, p in self.equipage.items() if self._au_role_a_l_arrivee(nom)]
        if titulaire:
            participants.append(self.capitaine)
        for p in participants:
            if p is not self.capitaine:
                p["competence"] += (1000 - p["competence"]) // 40
            D.compter(p, "missions")
            if self.mission.get("eclat") or (
                    p is not self.capitaine and p["personne_id"] in self.mission.get("eclat_avant_releve", ())):
                D.compter(p, "eclats")
        P.escale(self)
        F.controler(self)
        self.decouvrir(*{"Mars": ("escale_mars",), "Ceinture": ("escale_ceinture",), "Vénus": ("laboratoire",)}.get(self.lieu, ()))
        self._mises_a_jour()
        entendues = self.bord.escale(self.lieu)
        if entendues:
            self.noter("On parle au port de : " + ", ".join(TECHNOS[t].nom.lower() for t in entendues) + ".")
        if m.get("de_son_chef"):   # personne n'attendait ce vaisseau
            pass
        elif m["id"] == "libre" or not self.onu and m["id"] in ("courrier", "histoire"):
            self.courriers += 1
            if titulaire:
                self.service += 3
            if self.allegeance["camp"]:
                self.relations[self.allegeance["camp"]] += 2
        elif m["id"] in ("courrier", "histoire"):
            self.courriers += 1
            if titulaire:
                self.service += 4
            self.relations["ONU"] += 2
            self.relations[C.LIEUX[self.lieu]["faction"]] += 2
        elif m["id"] == "contrat":
            self.courriers += 1
            if titulaire:
                self.service += 3
            for phrase in (EV.terminer(self, m) or AM.terminer(self, m) or CV.terminer(self, m), CO.captures(self, m)):
                if phrase:
                    self.noter(phrase)
            recu = T.terminer(self, m)
            if recu:
                self.noter("Influence gagnée : " + ", ".join(f"{f} {n:+}" for f, n in recu.items()) + ".")
        else:
            self.acte += 1
            if m["id"] == "escorte_aurore":
                H.ajouter(self.monde, "parole", H.PAROLE, "ONU", texte="L'Aurore quitte le Système solaire, escortée par La Parole")
                S.retarder_nef(self.bord, self.bord.monde.debut + (self.jour - self.mission["duree"]) / 365)
                self.decouvrir("escorte_nef", "colons")
        if m.get("de_son_chef"):   # on n'est pas allé voir : rien ne dit si l'on nous avait bien renseignés
            self.mission["danger"] = 0
            if INS.etat(self):
                INS.etat(self)["ordre"]["sort"] = self.mission.get("agent")   # l'agent monté à bord y reste
        for phrase in RE.terminer(self, m):
            self.noter(phrase)
        if m.get("de_son_chef"):
            bilan = "Personne ne vous y attendait."
        elif T.manque(self) >= 1:
            bilan = f"Mission manquée, {gagne} crédits d'indemnité."
        elif not titulaire or self.mission.get("assaut") in ("repoussee", "abandonnee"):
            bilan = f"Règlement du bord, {gagne} crédits d'indemnité."
        else:
            bilan = f"Mission accomplie, {gagne} crédits d'indemnité."
        self.noter(f"Arrivée : {m['vers']}. {bilan}")
        remise = CV.arriver(self)
        if remise:
            self.noter(remise)
        INS.arriver(self)
        if "epave" in self.mission:
            modele, epave = self.mission["epave"]
            F.ranger(self, modele, Vaisseau.importer(epave), "bord")
            self.noter(f"Amarré à quai : {F.nom(modele).lower()}. Il est à vous, et il y a de quoi réparer.")
        eclat = self.mission.get("eclat") and not retenue and m.get("niveau", self.rang) >= self.rang - 1  # un exploit trop facile ne compte plus
        amarrage = B3.au_port(self)
        self.mission = None
        if amarrage:
            # Le dernier pas de vol est déjà joué. Détacher la route à cet
            # instant, avant toute opération de quai ou sauvegarde.
            B3.placer_solaire(self)
        EC.arriver(self, m["vers"])
        self.vie.pop("route", None)
        self.vie.pop("g_valides", None)
        # Le corps récupère avec le temps ; une arrivée ne le remet pas à zéro.
        if "quarts" not in self.vie:
            self.vie.pop("corps_g", None)
        if titulaire and self.onu and not self.echelon:
            self._monter("Pour votre première mission")
        elif titulaire and eclat:
            R.reagir(self, "exploit")
            self._eclat()
        EF.escale(self)
        COM.examiner(self)
        TEM.relever_faits_monde(self)

    # --- Sauvegarde -------------------------------------------------------------------
    CHAMPS = ("graine", "jour", "lieu", "credits", "service", "relations", "stock", "poses", "equipage", "contrats", "vecus", "prochain_champ", "monde", "societe", "vie", "perso", "postes", "recrues",
              "travaux", "drapeaux", "modele", "propriete", "quais", "echelon", "eclats", "contacts", "quetes", "choisie", "vol", "reglages", "garant", "capitaine", "anciens", "allegeance", "griefs", "arrieres", "dus", "dette", "promu", "acte", "courriers", "reportee", "mission", "quai", "journal")

    def exporter(self, *, avec_activite=True):
        """État sauvegardable ; les lecteurs techniques peuvent omettre le calcul.

        Les vues de catalogue ne sont pas des sauvegardes. Elles n'ont pas à
        parcourir un calcul en cours, notamment au milieu d'un pas physique.
        """
        d = {k: getattr(self, k) for k in self.CHAMPS}
        if avec_activite:
            d["societe"] = ENJ.compacter(d["societe"])
        sauve = json.loads(json.dumps({"version": SAUVEGARDE, "vaisseau": self.vaisseau.exporter(avec_echeances=True), "savoir": S.exporter(self.bord), **d}))
        bord = B3.exporter(self)
        if bord:
            sauve["bord3d"] = json.loads(json.dumps(bord))
        if avec_activite and (activite := getattr(self, "activite_spatiale", None)):
            from vaisseau.persistance_spatiale import exporter
            sauve["activite_spatiale"] = exporter(self, activite)
            sauve["version"] = SAUVEGARDE_ACTIVE
        if self.mission and "pourparlers" in self.mission:
            if avec_activite:
                sauve["version"] = SAUVEGARDE_POURPARLERS
            else:
                sauve["mission"].pop("pourparlers")
        return sauve

    @classmethod
    def importer(cls, d):
        version = d.get("version")
        if version not in (SAUVEGARDE, SAUVEGARDE_ACTIVE, SAUVEGARDE_POURPARLERS):
            raise Interdit("Cette sauvegarde vient d'une autre version.")
        if version != SAUVEGARDE_POURPARLERS and (version == SAUVEGARDE_ACTIVE) != ("activite_spatiale" in d):
            raise Interdit("Le format de sauvegarde et son interaction active ne correspondent pas.")
        mission = d.get("mission")
        if (version == SAUVEGARDE_POURPARLERS) != (isinstance(mission, dict) and "pourparlers" in mission):
            raise Interdit("Le format de sauvegarde et ses pourparlers ne correspondent pas.")
        if version == SAUVEGARDE_POURPARLERS:
            from vaisseau.pourparlers import verifier
            verifier(mission["pourparlers"])
        d = json.loads(json.dumps(d))
        try:
            ENJ.decompacter(d["societe"])
        except ValueError as erreur:
            raise Interdit(str(erreur)) from erreur
        # Tous les champs persistants suivent, puis le vaisseau et le savoir.
        # Ne rejouer ni l'histoire ni la génération de l'équipage à l'ouverture.
        p = cls.__new__(cls)
        for k in cls.CHAMPS:
            setattr(p, k, d[k])
        # Les premières coques de #111 consommaient la série spatiale. En
        # reprendre le maximum évite de réutiliser même une coque déjà vendue.
        p.societe.setdefault("numero_coque_bord", p.societe.get("numero_spatial", 0))
        EV.reprendre(p)
        p.vaisseau = Vaisseau.importer(d["vaisseau"])
        destinataire_ancien = "personne_id" not in p.capitaine
        for fiche in (p.capitaine, *(p.equipage[n] for n in sorted(p.equipage)),
                      *(p.perso["absents"][n]["fiche"] for n in sorted(p.perso["absents"]))):
            IDS.assurer_personne(p, fiche)
        from . import familles as FAM
        for nom, enfant in sorted(FAM.enfants(p).items()):
            if enfant.get("engage") and "personne_id" not in enfant:
                identifiant = IDS.personne(p, nom) or p.perso["absents"].get(nom, {}).get("fiche", {}).get("personne_id")
                if identifiant is not None:
                    enfant["personne_id"] = identifiant
            IDS.assurer_personne(p, enfant)
        p.vaisseau.rattacher_composants(p.societe)
        if destinataire_ancien:
            from . import temoignages as TEM
            TEM.reprendre_destinataire(p)
        p.bord = S.importer(d["graine"], d["savoir"])
        AME.reprendre(p)
        SO.brancher(p.societe, p.bord.monde)
        PAS.reprendre_identites(p)
        PAS.preparer(p)
        if d.get("bord3d"):
            B3.ouvrir(p, d["bord3d"])
        elif "quarts" in p.vie:
            B3.ouvrir(p)
        ANC.remettre_en_place(p)
        from . import registre_spatial as RS
        RS.projectiles(p)  # une seule collection, y compris les anciennes sauvegardes
        if "activite_spatiale" in d:
            from vaisseau.persistance_spatiale import importer
            p.activite_spatiale = importer(p, d["activite_spatiale"])
        return p
