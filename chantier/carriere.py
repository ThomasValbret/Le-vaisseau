"""La carrière du capitaine : grades, crédits, chantier en station et missions."""
import json
from collections import defaultdict
from copy import copy, deepcopy
from hashlib import sha256

from technologies.bord import Refus
from technologies.catalogue import DOMAINES, INSTALLATIONS, TECHNOS
from technologies.partie import REVELATIONS

from . import contenu as C
from . import histoire as H
from . import personnel as P
from . import savoir as S
from . import vie as V
from .missions import COURRIERS, MISSIONS
from .vaisseau import Interdit, Vaisseau, recette

HEURES_QUAI = 8      # par personne et par jour de chantier
HEURES_ROUTE = 3     # temps libre en route, pour étudier
PAR_TACHE = 2        # deux personnes au plus sur une tuile
SAUVEGARDE = 5


class Carriere:
    def __init__(self, graine="parole"):
        self.graine = str(graine)
        self.jour, self.lieu = 1, "Terre"
        self.vaisseau = Vaisseau.depart()
        self.credits, self.service = 150, 0
        self.relations = {f: 0 for f in C.FACTIONS} | {"ONU": 10}
        self.stock = {m: 0.0 for m in C.MATERIAUX} | {"acier": 20.0}
        self.poses = {}                       # technologie -> tuiles posées par l'équipage
        self.equipage = {n: dict(p, confiance=500) for n, p in C.EQUIPAGE.items()}
        self.monde = H.nouveau(self.graine)
        self.vie = V.nouvelle()
        self.perso = P.nouveau()              # absents, places à pourvoir, testament, coffre
        self.bord = S.nouveau(self.graine, self.equipage)  # l'arbre des technologies, vu du bord
        self.capitaine = {'nom':'Capitaine','epargne':40,'competence':600,'technique':300,'specialite':'navigation'}
        for q in self.equipage.values(): q['epargne']=0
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

    # --- Lecture ----------------------------------------------------------------
    @property
    def technos(self):
        """technologie -> INCONNU, UTILISE, COMPRIS ou MAITRISE."""
        return defaultdict(int, self.bord.etats)

    @property
    def rang(self):
        return max(i for i, g in enumerate(C.GRADES) if self.service >= g["service"])

    @property
    def grade(self):
        return C.GRADES[self.rang]

    def charge(self):
        return sum(self.stock.values())

    def prevu(self):
        """Le vaisseau une fois tous les travaux finis."""
        v = self.vaisseau.copie()
        for t in self.travaux:
            self._appliquer(v, t)
        return v

    def prix(self, materiau):
        penurie = 1.25 if C.LIEUX[self.lieu]["faction"] in self.monde["embargos"] else 1
        return C.MATERIAUX[materiau]["prix"] * C.LIEUX[self.lieu]["prix"].get(materiau, 1) * penurie

    def mission_suivante(self):
        """La mission écrite si le grade et le lieu conviennent, sinon une histoire du monde, sinon un courrier.
        Si une mission écrite attend ailleurs, on ne propose que ce qui en rapproche."""
        ecrite = MISSIONS[self.acte] if self.acte < len(MISSIONS) else None
        pret = ecrite and self.rang >= ecrite.get("grade", 0)
        if pret and self.lieu == ecrite["de"] and not self.reportee:
            if ecrite["id"] != "escorte_aurore":
                return ecrite
            nef = S.nef(self.bord)
            arrivee = nef["arrivee"] + max(0, H.PARTIE + self.jour / 365 - nef["depart"])
            return {**ecrite, "ordre": f"{ecrite['ordre']} Moteur : {TECHNOS[nef['techno']].nom.lower()}. Vitesse prévue : {nef['vitesse']:.0%} de celle de la lumière. "
                                       f"Arrivée vers {arrivee:.0f}, après {nef['a_bord']:.0f} ans à bord."}
        ailleurs = ecrite["de"] if pret and self.lieu != ecrite["de"] else None
        nee = H.mission(self.monde, self.lieu, self.mois(self.jour - self.quai), self.equipage, ailleurs)
        if nee:
            return nee
        n = int.from_bytes(sha256(f"{self.graine}|courrier|{self.courriers}".encode()).digest()[:4], "big")
        autres = [l for l in C.LIEUX if l != self.lieu]
        vers = ailleurs or autres[n % len(autres)]
        return {"id": "courrier", "titre": "Courrier scellé", "de": self.lieu, "vers": vers, "delai": 60, "indemnite": 60,
                "ordre": COURRIERS[n // 7 % len(COURRIERS)], "etapes": ()}

    @staticmethod
    def mois(jour):
        """Mois du monde pour un jour de la partie, qui commence en janvier 2155."""
        return (H.PARTIE - H.DEBUT) * 12 + (jour - 1) // H.MOIS

    def _un_jour(self):
        """Le temps passe pour le bord et, chaque mois, pour le monde."""
        self.jour += 1
        while self.monde["mois"] < self.mois(self.jour):
            self._primes()
            self.capitaine['epargne'] += (40,60,85,110)[self.rang]
            for q in self.equipage.values(): q['epargne'] = q.get('epargne',0) + {'matelot':10,'sous-officier':15,'officier':24}[q['grade']]
            P.mois(self)
            self._murir()
            for quoi, id_ in self.bord.monde.avancer(1):
                if quoi == "découverte" and TECHNOS[id_].palier >= 3 and not TECHNOS[id_].generique and self.bord.vue(id_) != "cachée":
                    self.noter(f"Découverte : {TECHNOS[id_].nom}.")
            H.entrer_dans_l_ere(self.monde, self.bord.monde.effets())
            for n in H.avancer(self.monde):
                self.noter(f"Nouvelle [{n['id']}] : {H.texte(self.monde, n)}")
                if n["type"] == "chute":
                    self.decouvrir("crise_politique")
                if n["type"] == "decouvert":
                    self.relations[n["g"]] -= 8

    def personnes(self, mission=None):
        return len(self.equipage) + 1 + (mission or {}).get("passagers", 0)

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

    def trajet(self, mission):
        """Jours de mission ; une escorte (« ua ») compte l'aller et le retour."""
        jours = self.vaisseau.duree_trajet(mission["de"], mission["vers"], self.charge(), mission.get("ua"))
        jours = jours and max(1, round(jours * (1 - 0.1 * self.talent("navigation"))))
        return jours and jours * (2 if mission.get("ua") else 1)

    def autonomie(self, mission=None):
        jours = self.vaisseau.bilan(self.charge(), self.personnes(mission))["autonomie"]
        return int(jours * (1.15 if self.postes.get("intendance") else 1))

    def solde_nette(self):
        """Solde du capitaine, moins la paie de ceux que l'ONU ne prend pas en charge."""
        return self.grade["solde"] - max(0, self.personnes() - self.grade["effectif"]) * C.SOLDE_RECRUE

    def delai(self):
        return self.mission_suivante()["delai"] + (10 if self.postes.get("transmissions") else 0)

    def empechements(self):
        """Tout ce qui interdit le départ pour la mission suivante."""
        m, v = self.mission_suivante(), self.vaisseau
        p = v.problemes(self.personnes(m), self.personnes())
        if any(not self._en_route(t) for t in self.travaux):
            p.append("Des travaux sont en cours.")
        if v.somme("passagers") < m.get("passagers", 0):
            p.append("Il manque une cabine de passager.")
        p += P.empechements(self)
        duree = self.trajet(m)
        if duree:
            b = v.bilan(self.charge(), self.personnes(m))
            if self.credits + duree * self.solde_nette() < 0:
                p.append(f"Paie de l'équipage : {-duree * self.solde_nette()} crédits nécessaires, vous en avez {self.credits}.")
            seul = duree // 2 if m.get("ravitaille") else duree  # le vaisseau escorté fournit l'aller
            trajet = "retour" if m.get("ravitaille") else "trajet"
            if self.autonomie(m) < seul:
                p.append(f"Vivres pour {self.autonomie(m)} jours, le {trajet} en demande {seul}.")
            if b["ergols"] < seul:
                p.append(f"Ergols pour {b['ergols']} jours, le {trajet} en demande {seul}.")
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
        return self.rang >= t.get("rang", 0) and (not t.get("techno") or self.bord.vue(t["techno"]) == "visible")

    def _verifier_moyens(self, type_, materiau):
        if self.rang < C.TUILES[type_].get("rang", 0):
            raise Interdit(f"{C.TUILES[type_]['nom']} : l'ONU ne confie cet équipement qu'à un {C.GRADES[C.TUILES[type_]['rang']]['nom'].lower()}.")
        t, m, niveau = C.TUILES[type_], C.MATERIAUX[materiau], C.LIEUX[self.lieu]["niveau"]
        for techno in (t.get("techno"), m["techno"]):
            if techno and self.technos[techno] == C.INCONNU:
                raise Interdit(f"Technologie inconnue : {TECHNOS[techno].nom}.")
            if techno and self.technos[techno] == C.UTILISE and niveau < 3:
                raise Interdit(f"{TECHNOS[techno].nom} : l'équipage ne la comprend pas encore, il faut un chantier de niveau 3.")
        requis = max(t["niveau"], m["niveau"])
        if niveau < requis:
            raise Interdit(f"Chantier de niveau {requis} nécessaire ; {self.lieu} est au niveau {niveau}.")

    def poser(self, type_, cases, materiau=None):
        """Commande une ou plusieurs tuiles : tout est accepté, ou rien ne change."""
        self._a_quai()
        if type_ not in C.TUILES:
            raise Interdit(f"Tuile inconnue : {type_}.")
        materiau = materiau or C.TUILES[type_]["materiaux"][0]
        if materiau not in C.MATERIAUX:
            raise Interdit(f"Matériau inconnu : {materiau}.")
        # Chaque tuile doit toucher les précédentes : on repasse sur celles qui attendent.
        v, taches, reste = self.prevu(), [], list(dict.fromkeys(cases))
        while reste:
            attente, refus = [], None
            for c in reste:
                try:
                    v.verifier_pose(c, type_, materiau)
                except Interdit as e:
                    refus = refus or e
                    attente.append(c)
                    continue
                t = {"action": "poser", "type": type_, "materiau": materiau, "x": c[0], "y": c[1], "reste": 0}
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
        cout = round(manque * self.prix(materiau) + composants * self.prix_composant() + 0.499)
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
        self.travaux.append({"action": "retirer", "x": c[0], "y": c[1], "reste": C.TUILES[tuile["type"]]["heures"] / 2})
        return tuile

    def reparer(self):
        """Commande la réparation de toutes les tuiles abîmées."""
        self._a_quai()
        deja = {(t["x"], t["y"], t["couche"]) for t in self.travaux if t["action"] == "reparer"}
        taches, cout = [], 0
        for c, t in self.vaisseau.tuiles():
            couche = C.TUILES[t["type"]]["couche"]
            if t["etat"] < 1000 and (*c, couche) not in deja:
                part = (1000 - t["etat"]) / 1000
                tonnes, composants = recette(t["type"], t["materiau"])
                cout += part * (tonnes * self.prix(t["materiau"]) + composants * self.prix_composant())
                taches.append({"action": "reparer", "couche": couche, "x": c[0], "y": c[1],
                               "reste": round(C.TUILES[t["type"]]["heures"] * part, 1)})
        if "assurance_coque" in self.contrats:
            cout *= C.CONTRATS["assurance_coque"]["reparations"]
        cout = round(cout + 0.499)
        # L'ONU paie ce qui manque : un garant ne reste pas bloqué à quai.
        avance = max(0, cout - self.credits)
        self.credits -= cout - avance
        if avance:
            self.relations["ONU"] -= 1 + avance // 50
        self.travaux += taches
        return {"tuiles": len(taches), "cout": cout, "avance": avance}

    def annuler(self):
        """Abandonne les chantiers non commencés, du dernier au premier ; rend le matériau."""
        rendus = 0
        while self.travaux and self.travaux[-1]["action"] in ("poser", "retirer") and not self.travaux[-1].get("commence"):
            t = self.travaux.pop()
            if t["action"] == "poser":
                tonnes, composants = recette(t["type"], t["materiau"])
                self.stock[t["materiau"]] = round(self.stock[t["materiau"]] + tonnes, 3)
                self.credits += round(composants * self.prix_composant())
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
        cibles = S.CIBLES.get(t.cible, (t.cible,)) if t.cible else ()
        if cibles and not any(self.vaisseau.nombre(x) for x in cibles):
            raise Interdit(f"Il faut d'abord à bord : {' ou '.join(C.TUILES[x]['nom'].lower() for x in cibles)}.")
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
        return C.PRIX_COMPOSANT * (1 + self.effet("couts_pieces")) * H.cout_de_l_ere(self.monde)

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
        self.vaisseau.effets = S.effets(self.bord)

    def sortir(self):
        """Une journée de réparations dans l'espace, à deux, pendant une mission."""
        if not self.mission:
            raise Interdit("À quai, le chantier suffit : reparer.")
        if not self.vaisseau.nombre("sas"):
            raise Interdit("Aucun sas en état de marche.")
        abimees = sorted((t["etat"], c, C.TUILES[t["type"]]["couche"]) for c, t in self.vaisseau.tuiles() if t["etat"] < 1000 and self.vaisseau.dehors(c, t))
        if not abimees:
            raise Interdit("Rien à réparer dehors.")
        valides = sorted((n for n, p in self.equipage.items() if p.get("repos", 0) <= self.jour), key=lambda n: (-self.equipage[n]["technique"], n))[:2]
        if len(valides) < 2:
            raise Interdit("Il faut deux personnes valides.")
        reparables = [(c, t) for _, c, couche in abimees if self.stock[(t := self.vaisseau.cases[c][couche])["materiau"]] > 0]
        if not reparables:
            raise Interdit("La soute n'a plus le matériau nécessaire.")
        self.decouvrir("sortie")
        self.mission["duree"] += 1
        drones = self.vaisseau.somme("drones") > 0  # ils portent et éclairent : moins de risque, plus de travail
        habilete = sum(self.equipage[n]["technique"] for n in valides) / 2000
        entrainement = max(0.5, 1 - self.effet("heures") + self.effet("securite") + self.effet("metier.sortie")) * (2 if drones else 1)
        self._route(1)
        if H.tirage(self.graine, "sortie", self.jour) % 1000 < (120 - 80 * habilete) / entrainement * P.risque(self, valides):
            blesse = valides[H.tirage(self.graine, "blesse", self.jour) % 2]
            repos = P.repos(self, blesse, C.REPOS_BLESSURE // (2 if self.postes.get("medecin") else 1))
            self.equipage[blesse]["repos"] = self.jour + repos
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
        self.noter(f"Sortie dans l'espace : {valides[0]} et {valides[1]} réparent {faites} tuile(s). Un jour de plus.")
        return self.journal[-1][1]

    def _appliquer(self, v, t):
        """Effet d'un travail fini sur un vaisseau ; renvoie la tuile retirée ou remplacée."""
        c = (t.get("x"), t.get("y"))
        if t["action"] == "poser":
            ancienne = v.cases.get(c, {}).get(C.TUILES[t["type"]]["couche"])
            v.placer(c, t["type"], t["materiau"])
            return ancienne
        if t["action"] == "retirer":
            return v.retirer(c)
        if t["action"] == "reparer" and v.cases.get(c, {}).get(t["couche"]):
            v.cases[c][t["couche"]]["etat"] = 1000
        return None

    def _finir(self, t):
        if t["action"] == "installer":
            if not any(u["action"] == "installer" and u["techno"] == t["techno"] for u in self.travaux):
                if self.bord:  # absent d'une simple estimation
                    self.bord.installees.add(t["techno"])
                    self._actualiser()
                    self.noter(f"Installé à bord : {TECHNOS[t['techno']].nom}.")
            return
        ancienne = self._appliquer(self.vaisseau, t)
        if ancienne:  # on récupère la moitié du matériau
            tonnes, _ = recette(ancienne["type"], ancienne["materiau"])
            self.stock[ancienne["materiau"]] = round(self.stock[ancienne["materiau"]] + tonnes / 2, 3)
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
        chef = (1 + 0.2 * self.talent("machines")) * (1 + self.effet("fabrication")) / max(0.4, 1 + self.effet("heures"))
        for nom in sorted(self.equipage, key=lambda n: (-self.equipage[n]["technique"], n)):
            personne = self.equipage[nom]
            reste = heures if personne.get("repos", 0) <= self.jour else 0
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
        delai = self.delai()
        for _ in range(jours):
            self._un_jour()
            self.quai += 1
            V.a_quai(self)
            P.journee(self)
            self._travailler(HEURES_QUAI, False)
            self._rechercher(HEURES_QUAI / 2)
            if self.quai > delai and (self.quai - delai) % 5 == 1:
                self.relations["ONU"] -= 1
                self.noter("L'ONU s'impatiente : 1 crédit relationnel perdu.")

    def estimer(self):
        """Jours de chantier restants, calculés avec les vraies règles."""
        essai = copy(self)
        essai.bord, essai.journal, essai.vaisseau = None, [], self.vaisseau.copie()
        essai.travaux, essai.equipage, essai.stock, essai.poses = (deepcopy(x) for x in (self.travaux, self.equipage, self.stock, self.poses))
        jours = 0
        while essai.travaux and jours < 400:
            essai._travailler(HEURES_QUAI, False)
            jours += 1
        return jours

    # --- Appuis et technologies -----------------------------------------------------
    def dotation(self, points):
        """Échange des crédits relationnels de l'ONU contre de l'acier."""
        self._a_quai()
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
        return f"{licence} crédits" if licence else f"{n} crédits relationnels ({f})"

    def contrat(self, cle):
        """Signe un contrat, ou le résilie. Seule sa clause fait arriver des mises à jour."""
        self._a_quai()
        if cle not in C.CONTRATS:
            raise Interdit("Contrats : " + ", ".join(C.CONTRATS) + ".")
        if cle == "service_onu":
            raise Interdit("C'est votre contrat de travail : il ne se résilie pas pendant le premier acte.")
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
        valides = sorted((k for k, p in self.equipage.items() if p.get("repos", 0) <= self.jour), key=lambda k: (-self.equipage[k]["competence"], k))[:n]
        if not valides:
            return
        travail = heures * sum(self.equipage[k]["competence"] for k in valides) / 1000 * (1 + 0.5 * self.talent("science")) * (1 + self.effet("apprentissage"))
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
        return max(0, C.LIEUX[self.lieu]["niveau"] * C.RECRUES_PAR_NIVEAU - self.recrues)

    def recruter(self, specialite, nombre=1):
        self._a_quai()
        if specialite not in C.SPECIALITES:
            raise Interdit("Spécialités : " + ", ".join(C.SPECIALITES) + ".")
        if not 1 <= nombre <= self.places():
            raise Interdit(f"{self.lieu} propose encore {self.places()} candidat(s) pendant cette escale.")
        cout = nombre * C.PRIX_RECRUE
        if cout > self.credits:
            raise Interdit(f"Il faut {cout} crédits, vous en avez {self.credits}.")
        self.credits -= cout
        noms = []
        for _ in range(nombre):
            n = int.from_bytes(sha256(f"{self.graine}|recrue|{self.jour}|{self.lieu}|{self.recrues}".encode()).digest()[:8], "big")
            total = len(C.PRENOMS) * len(C.NOMS)
            for i in range(total + len(self.equipage) + 1):  # au-delà des noms connus, on numérote
                j = (n + i) % total
                nom = f"{C.PRENOMS[j % len(C.PRENOMS)]} {C.NOMS[j // len(C.PRENOMS)]}" + (f" {i // total + 1}" if i >= total else "")
                if nom not in self.equipage and nom not in self.perso["absents"]:
                    break
            competence = 300 + n // 1000 % 451
            technique = competence if specialite == "machines" else 100 + n // 10**6 % 251
            self.equipage[nom] = {"specialite": specialite, "competence": competence, "technique": technique, "grade": C.MATELOT, "confiance": 500, "epargne": 0}
            self.recrues += 1
            noms.append(nom)
        P.recrue(self, specialite, nombre)
        return noms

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
            raise Interdit(f"{nom} manque d'expérience : {p['competence'] // 10} %, il faut {C.COMPETENCE_SOUS_OFFICIER // 10} %.")
        p["grade"] = C.SOUS_OFFICIER
        return nom

    def nommer(self, poste, nom):
        """Donne un poste d'officier ; l'ancien titulaire redevient sous-officier."""
        if poste not in C.POSTES:
            raise Interdit("Postes : " + ", ".join(C.POSTES) + ".")
        nom, regle = self._personne(nom), C.POSTES[poste]
        p = self.equipage[nom]
        if self.personnes() < regle["effectif"]:
            raise Interdit(f"{regle['nom']} : poste ouvert à partir de {regle['effectif']} personnes à bord.")
        if regle["specialite"] and p["specialite"] != regle["specialite"]:
            raise Interdit(f"{regle['nom']} : il faut la spécialité {regle['specialite']}, {nom} a {p['specialite']}.")
        if p["competence"] < C.COMPETENCE_OFFICIER:
            raise Interdit(f"{nom} manque d'expérience : {p['competence'] // 10} %, il faut {C.COMPETENCE_OFFICIER // 10} %.")
        if nom in self.postes.values():
            raise Interdit(f"{nom} tient déjà un poste.")
        ancien = self.postes.get(poste)
        if ancien:
            self.equipage[ancien]["grade"] = C.SOUS_OFFICIER
        self.postes[poste] = nom
        p["grade"] = C.OFFICIER
        return nom

    def debarquer(self, nom):
        self._a_quai()
        nom = self._personne(nom)
        if nom in C.EQUIPAGE:
            raise Interdit(f"{nom} fait partie de l'équipage d'origine et ne débarque pas pendant le premier acte.")
        self._quitter(nom)
        return nom

    def _quitter(self, nom):
        self.postes = {k: v for k, v in self.postes.items() if v != nom}
        del self.equipage[nom]
        perdues = self.bord.perdre(nom)
        if perdues:
            self.noter(f"{nom} emporte ce que personne d'autre ne savait : {TECHNOS[perdues[0]].nom}" + (f" et {len(perdues) - 1} autres." if len(perdues) > 1 else "."))
        self._actualiser()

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
        v.largeur, v.hauteur = max(v.largeur, l), max(v.hauteur, h)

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
        self._a_quai()
        obstacles = self.empechements()
        if obstacles:
            raise Interdit("Départ refusé :\n- " + "\n- ".join(obstacles))
        m = self.mission_suivante()
        duree = self.trajet(m)
        affaire = V.etape(self)
        if affaire:  # après les évènements de la route, avant l'arrivée
            etapes = list(m["etapes"])
            i = next((i for i, e in enumerate(etapes) if e["moment"] == "arrivee"), len(etapes))
            m = {**m, "etapes": [*etapes[:i], affaire, *etapes[i:]]}
        if m.get("passagers"):
            self.decouvrir("personnalite")
        self.mission = {"contenu": m, "etape": -1, "duree": duree, "jours": 0}
        if "fait" in m:
            H.fait(self.monde, m["fait"])["porte"] = True
        self.noter(f"Départ de {m['de']} vers {m['vers']} : {m['titre']}.")
        self._avancer()

    def etape(self):
        """L'évènement en attente d'un choix, ou None."""
        return self.mission and self.mission["contenu"]["etapes"][self.mission["etape"]]

    def choix(self):
        """[(choix, raison de l'impossibilité ou None)], sans les options encore secrètes."""
        def obstacle(c):
            if c.get("exige") and not self.vaisseau.nombre(c["exige"]):
                return f"il faut : {C.TUILES[c['exige']]['nom'].lower()}"
            if -c["effets"].get("credits", 0) > self.credits:
                return f"il faut {-c['effets']['credits']} crédits"
            if c.get("poste") and not self.postes.get(c["poste"]):
                return f"poste vacant : {C.POSTES[c['poste']]['nom'].lower()}"
            return None

        return [(c, obstacle(c)) for c in self.etape()["choix"] if c.get("si") in (None, *self.drapeaux)]

    def _route(self, jours):
        for _ in range(jours):
            self._un_jour()
            self.mission["jours"] += 1
            self.credits = max(0, self.credits + self.solde_nette())
            self._travailler(HEURES_ROUTE, True)
            self._rechercher(HEURES_ROUTE)
            V.journee(self)
            P.journee(self)

    def _avancer(self):
        m, etapes = self.mission, self.mission["contenu"]["etapes"]
        m["etape"] += 1
        while m["etape"] < len(etapes) and etapes[m["etape"]].get("si") not in (None, *self.drapeaux):
            m["etape"] += 1
        fini = m["etape"] >= len(etapes)
        if fini or etapes[m["etape"]]["moment"] == "arrivee":
            self._route(max(0, m["duree"] - m["jours"]))
        elif m["jours"] == 0 and etapes[m["etape"]]["moment"] == "route":
            self._route(m["duree"] // 2)
        if fini:
            self._terminer()

    def choisir(self, numero):
        if not self.etape():
            raise Interdit("Aucun choix en attente.")
        options = self.choix()
        if not 1 <= numero <= len(options):
            raise Interdit("Ce choix n'existe pas.")
        choix, obstacle = options[numero - 1]
        if obstacle:
            raise Interdit(f"Impossible : {obstacle}.")
        self.decouvrir(*self.etape().get("decouvre", ()))
        e, resultat = choix["effets"], [choix["suite"]]
        for f, n in e.get("rel", {}).items():
            self.relations[f] += n
        avant = self.rang
        self.service += e.get("service", 0)
        self.credits = max(0, self.credits + e.get("credits", 0))
        for p in self.equipage.values() if "confiance_tous" in e else ():
            p["confiance"] = min(1000, max(0, p["confiance"] + e["confiance_tous"]))
        if "lien" in e and all(n in self.equipage for n in e["lien"][:2]):
            V.lier(self, *e["lien"], "veillee")
        for nom, delta in [*e.get("confiances", ()), *([e["confiance"]] if "confiance" in e else ())]:
            if nom in self.equipage:
                self.equipage[nom]["confiance"] = min(1000, max(0, self.equipage[nom]["confiance"] + delta))
        if "fait" in self.mission["contenu"]:
            H.appliquer(self.monde, e, self.mission["contenu"]["fait"])
        if e.get("debarque") in self.equipage:
            self._quitter(e["debarque"])
        P.appliquer(self, e)
        if "drapeau" in e:
            self.drapeaux.append(e["drapeau"])
        if "jours" in e:
            self.mission["duree"] += e["jours"]
        if "choc" in e:
            resultat += self._choc(e["choc"])
        self.noter(f"Choix : {choix['texte']}.")
        if self.rang > avant:
            resultat.append(f"Vous êtes promu : {self.grade['nom']}.")
            self.noter(f"Promotion : {self.grade['nom']}.")
        self._avancer()
        return resultat

    def _choc(self, force):
        """Un impact sur une tuile de coque, plus faible sur ses voisines."""
        coques = sorted(c for c, d in self.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "coque")
        n = int.from_bytes(sha256(f"{self.graine}|choc|{self.jour}|{self.service}".encode()).digest()[:4], "big")
        x, y = coques[n % len(coques)]
        self.decouvrir("attaque")
        protege = 0.6 if self.vaisseau.nombre("bouclier") else 1  # il dévie la part ionisée du souffle
        avant = sum(not e for _, e in self.vaisseau.compartiments())
        protege *= 0.85 if self.postes.get("armement") else 1
        touchees = [self.vaisseau.frapper((x, y), int(force * protege))]
        touchees += [self.vaisseau.frapper(c, int(force * protege) // 2) for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))]
        touchees = [t for t in touchees if t]
        lignes = [f"Impact en {x},{y} : {len(touchees)} tuiles touchées, la pire à {min(t['etat'] for t in touchees) // 10} %."]
        if sum(not e for _, e in self.vaisseau.compartiments()) > avant:
            jours = 1 if self.postes.get("securite") else 2
            self.mission["duree"] += jours
            lignes.append(f"Un compartiment s'ouvre sur le vide. Les portes étanches tiennent ; colmater coûte {jours} jour(s).")
        self.noter(lignes[0])
        return lignes

    def _terminer(self):
        m = self.mission["contenu"]
        self.lieu, self.quai, self.recrues, self.reportee = m["vers"], 0, 0, False
        self._agrandir_cale()
        part, doute = P.temoignage(self)
        if doute:
            self.noter(doute)
        self.credits += round(m["indemnite"] * (1 + self.effet("commerce")) * P.indemnite(self) * part)
        P.escale(self)
        self.decouvrir(*{"Mars": ("escale_mars",), "Ceinture": ("escale_ceinture",), "Vénus": ("laboratoire",)}.get(self.lieu, ()))
        self._mises_a_jour()
        entendues = self.bord.escale(self.lieu)
        if entendues:
            self.noter("On parle au port de : " + ", ".join(TECHNOS[t].nom.lower() for t in entendues) + ".")
        for p in self.equipage.values():  # l'expérience d'une mission, de moins en moins forte
            p["competence"] += (1000 - p["competence"]) // 40
        if m["id"] in ("courrier", "histoire"):
            self.courriers += 1
            avant = self.rang
            self.service += 4
            self.relations["ONU"] += 2
            self.relations[C.LIEUX[self.lieu]["faction"]] += 2
            if self.rang > avant:
                self.noter(f"Promotion : {self.grade['nom']}.")
            self._agrandir_cale()
        else:
            self.acte += 1
            if m["id"] == "escorte_aurore":
                H.ajouter(self.monde, "parole", H.PAROLE, "ONU", texte="L'Aurore quitte le Système solaire, escortée par La Parole")
                S.retarder_nef(self.bord, H.PARTIE + (self.jour - self.mission["duree"]) / 365)
                self.decouvrir("escorte_nef", "colons")
        self.noter(f"Arrivée : {m['vers']}. Mission accomplie, {m['indemnite']} crédits d'indemnité.")
        self.mission = None

    # --- Sauvegarde -------------------------------------------------------------------
    CHAMPS = ("graine", "jour", "lieu", "credits", "service", "relations", "stock", "poses", "equipage", "contrats", "vecus", "prochain_champ", "monde", "vie", "capitaine", "perso", "postes", "recrues",
              "travaux", "drapeaux", "acte", "courriers", "reportee", "mission", "quai", "journal")

    def exporter(self):
        d = {k: getattr(self, k) for k in self.CHAMPS}
        return json.loads(json.dumps({"version": SAUVEGARDE, "vaisseau": self.vaisseau.exporter(), "savoir": S.exporter(self.bord), **d}))

    @classmethod
    def importer(cls, d):
        if d.get("version") != SAUVEGARDE:
            raise Interdit("Cette sauvegarde vient d'une autre version.")
        p = cls(d["graine"])
        d = json.loads(json.dumps(d))
        for k in cls.CHAMPS:
            setattr(p, k, d[k])
        p.vaisseau = Vaisseau.importer(d["vaisseau"])
        p.bord = S.importer(d["graine"], d["savoir"])
        return p
