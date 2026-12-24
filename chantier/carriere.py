"""La carrière du capitaine : grades, crédits, chantier en station et missions."""
import json
from hashlib import sha256

from . import contenu as C
from .missions import COURRIERS, MISSIONS
from .vaisseau import Interdit, Vaisseau, recette

HEURES_QUAI = 8      # par personne et par jour de chantier
HEURES_ROUTE = 3     # temps libre en route, pour étudier
PAR_TACHE = 2        # deux personnes au plus sur une tuile
SAUVEGARDE = 1


class Carriere:
    def __init__(self, graine="parole"):
        self.graine = str(graine)
        self.jour, self.lieu = 1, "Terre"
        self.vaisseau = Vaisseau.depart()
        self.credits, self.service = 150, 0
        self.relations = {f: 0 for f in C.FACTIONS} | {"ONU": 10}
        self.stock = {m: 0.0 for m in C.MATERIAUX} | {"acier": 20.0}
        self.technos = {t: C.INCONNU for t in C.TECHNOLOGIES}
        self.poses = {t: 0 for t in C.TECHNOLOGIES}
        self.technique = {n: p["technique"] for n, p in C.EQUIPAGE.items()}
        self.travaux, self.drapeaux = [], []
        self.acte, self.courriers = 0, 0   # missions écrites puis courriers terminés
        self.mission = None                # {"n" ou "courrier", "etape", "retard", "duree"}
        self.quai = 0                      # jours passés à quai depuis la dernière mission
        self.journal = []

    # --- Lecture ----------------------------------------------------------------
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
        return C.MATERIAUX[materiau]["prix"] * C.LIEUX[self.lieu]["prix"].get(materiau, 1)

    def mission_suivante(self):
        """La mission écrite si le grade et le lieu conviennent, sinon un courrier qui en rapproche."""
        ecrite = MISSIONS[self.acte] if self.acte < len(MISSIONS) else None
        pret = ecrite and self.rang >= ecrite.get("grade", 0)
        if pret and self.lieu == ecrite["de"]:
            return ecrite
        n = int.from_bytes(sha256(f"{self.graine}|courrier|{self.courriers}".encode()).digest()[:4], "big")
        autres = [l for l in C.LIEUX if l != self.lieu]
        vers = ecrite["de"] if pret else autres[n % len(autres)]
        return {"id": "courrier", "titre": "Courrier scellé", "de": self.lieu, "vers": vers, "delai": 60, "indemnite": 60,
                "ordre": COURRIERS[n // 7 % len(COURRIERS)], "etapes": ()}

    def personnes(self, mission=None):
        return len(C.EQUIPAGE) + 1 + (mission or {}).get("passagers", 0)

    def empechements(self):
        """Tout ce qui interdit le départ pour la mission suivante."""
        m, v = self.mission_suivante(), self.vaisseau
        p = v.problemes(self.personnes(m))
        if any(t["action"] != "etudier" for t in self.travaux):
            p.append("Des travaux sont en cours.")
        if v.somme("passagers") < m.get("passagers", 0):
            p.append("Il manque une cabine de passager.")
        duree = v.duree_trajet(m["de"], m["vers"], self.charge())
        if duree:
            b = v.bilan(self.charge(), self.personnes(m))
            if b["autonomie"] < duree:
                p.append(f"Vivres pour {b['autonomie']} jours, le trajet en demande {duree}.")
            if b["ergols"] < duree:
                p.append(f"Ergols pour {b['ergols']} jours, le trajet en demande {duree}.")
        return p

    # --- Chantier -----------------------------------------------------------------
    def _a_quai(self):
        if self.mission:
            raise Interdit("Impossible en mission : il faut être à quai.")

    def _heures(self, type_, materiau):
        """La technologie la moins bien connue décide : deux fois plus long si elle est seulement utilisée."""
        etats = [self.technos[k] for k in (C.TUILES[type_].get("techno"), C.MATERIAUX[materiau]["techno"]) if k]
        return C.TUILES[type_]["heures"] * {C.UTILISE: 2, C.COMPRIS: 1, C.MAITRISE: 0.75}[min(etats, default=C.COMPRIS)]

    def _verifier_moyens(self, type_, materiau):
        t, m, niveau = C.TUILES[type_], C.MATERIAUX[materiau], C.LIEUX[self.lieu]["niveau"]
        for techno in (t.get("techno"), m["techno"]):
            if techno and self.technos[techno] == C.INCONNU:
                raise Interdit(f"Technologie inconnue : {C.TECHNOLOGIES[techno]['nom']}.")
            if techno and self.technos[techno] == C.UTILISE and niveau < 3:
                raise Interdit(f"{C.TECHNOLOGIES[techno]['nom']} : l'équipage ne la comprend pas encore, il faut un chantier de niveau 3.")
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
        v, taches = self.prevu(), []
        for c in cases:
            v.verifier_pose(c, type_, materiau)
            t = {"action": "poser", "type": type_, "materiau": materiau, "x": c[0], "y": c[1], "reste": 0}
            self._appliquer(v, t)
            taches.append(t)
        self._verifier_moyens(type_, materiau)
        for t in taches:
            t["reste"] = self._heures(type_, materiau)
        tonnes, composants = (n * len(taches) for n in recette(type_, materiau))
        manque = max(0.0, tonnes - self.stock[materiau])
        cout = round(manque * self.prix(materiau) + composants * C.PRIX_COMPOSANT + 0.499)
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
                cout += part * (tonnes * self.prix(t["materiau"]) + composants * C.PRIX_COMPOSANT)
                taches.append({"action": "reparer", "couche": couche, "x": c[0], "y": c[1],
                               "reste": round(C.TUILES[t["type"]]["heures"] * part, 1)})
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
                self.credits += composants * C.PRIX_COMPOSANT
            rendus += 1
        return rendus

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
        if t["action"] == "etudier":
            self.technos[t["techno"]] = max(self.technos[t["techno"]], C.COMPRIS)
            self.noter(f"L'équipage comprend maintenant : {C.TECHNOLOGIES[t['techno']]['nom']}.")
            return
        ancienne = self._appliquer(self.vaisseau, t)
        if ancienne:  # on récupère la moitié du matériau
            tonnes, _ = recette(ancienne["type"], ancienne["materiau"])
            self.stock[ancienne["materiau"]] = round(self.stock[ancienne["materiau"]] + tonnes / 2, 3)
        if t["action"] == "poser":
            for techno in {C.TUILES[t["type"]].get("techno"), C.MATERIAUX[t["materiau"]]["techno"]} - {None}:
                self.poses[techno] += 1
                if self.technos[techno] == C.COMPRIS and self.poses[techno] >= C.POSES_POUR_MAITRISER:
                    self.technos[techno] = C.MAITRISE
                    self.noter(f"L'équipage maîtrise : {C.TECHNOLOGIES[techno]['nom']}.")

    def _travailler(self, heures, en_route):
        """Un jour : chacun prend la première tâche libre, les plus habiles d'abord."""
        occupes = {}
        for nom in sorted(self.technique, key=lambda n: (-self.technique[n], n)):
            reste = heures
            for t in list(self.travaux):
                if reste <= 0:
                    break
                if (en_route and t["action"] != "etudier") or occupes.get(id(t), 0) >= PAR_TACHE:
                    continue
                occupes[id(t)] = occupes.get(id(t), 0) + 1
                efficacite = self.technique[nom] / 1000
                passe = min(reste, t["reste"] / efficacite)
                t["reste"] -= passe * efficacite
                t["commence"] = True
                reste -= passe
                if t["reste"] <= 1e-9:
                    self.travaux = [u for u in self.travaux if u is not t]
                    self._finir(t)
            # La pratique fait progresser, de moins en moins vite.
            self.technique[nom] = min(1000, self.technique[nom] + (heures - reste) * (1000 - self.technique[nom]) / 5000)

    def passer(self, jours):
        self._a_quai()
        if jours < 1:
            raise Interdit("Il faut au moins un jour.")
        delai = self.mission_suivante()["delai"]
        for _ in range(jours):
            self.jour += 1
            self.quai += 1
            self._travailler(HEURES_QUAI, False)
            if self.quai > delai and (self.quai - delai) % 5 == 1:
                self.relations["ONU"] -= 1
                self.noter("L'ONU s'impatiente : 1 crédit relationnel perdu.")

    def estimer(self):
        """Jours de chantier restants, calculés avec les vraies règles."""
        essai = Carriere.importer(self.exporter())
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
        if techno not in C.TECHNOLOGIES:
            raise Interdit(f"Technologie inconnue : {techno}.")
        t = C.TECHNOLOGIES[techno]
        if self.technos[techno]:
            raise Interdit("Vous l'avez déjà.")
        if self.rang < t["rang"]:
            raise Interdit(f"Grade requis : {C.GRADES[t['rang']]['nom']}.")
        for f, n in t["cout"].items():
            if self.relations[f] < n:
                raise Interdit(f"Il faut {n} crédits relationnels ({f}), vous en avez {self.relations[f]}.")
        for f, n in t["cout"].items():
            self.relations[f] -= n
        self.technos[techno] = C.UTILISE

    def etudier(self, techno):
        if self.technos.get(techno) != C.UTILISE:
            raise Interdit("On étudie une technologie acquise et pas encore comprise.")
        if any(t.get("techno") == techno for t in self.travaux):
            raise Interdit("L'étude est déjà en cours.")
        self.travaux.append({"action": "etudier", "techno": techno, "reste": C.TECHNOLOGIES[techno]["etude"]})

    # --- Missions -------------------------------------------------------------------
    def noter(self, texte):
        self.journal.append([self.jour, texte])

    def partir(self):
        self._a_quai()
        obstacles = self.empechements()
        if obstacles:
            raise Interdit("Départ refusé :\n- " + "\n- ".join(obstacles))
        m = self.mission_suivante()
        duree = self.vaisseau.duree_trajet(m["de"], m["vers"], self.charge())
        self.mission = {"contenu": m, "etape": -1, "duree": duree, "jours": 0}
        self.noter(f"Départ de {m['de']} vers {m['vers']} : {m['titre']}.")
        self._avancer()

    def etape(self):
        """L'évènement en attente d'un choix, ou None."""
        return self.mission and self.mission["contenu"]["etapes"][self.mission["etape"]]

    def choix(self):
        """[(choix, raison de l'impossibilité ou None)], sans les options encore secrètes."""
        return [(c, None if not c.get("exige") or self.vaisseau.nombre(c["exige"]) else f"il faut : {C.TUILES[c['exige']]['nom'].lower()}")
                for c in self.etape()["choix"] if c.get("si") in (None, *self.drapeaux)]

    def _route(self, jours):
        for _ in range(jours):
            self.jour += 1
            self.mission["jours"] += 1
            self.credits += self.grade["solde"]
            self._travailler(HEURES_ROUTE, True)

    def _avancer(self):
        m, etapes = self.mission, self.mission["contenu"]["etapes"]
        m["etape"] += 1
        while m["etape"] < len(etapes) and etapes[m["etape"]].get("si") not in (None, *self.drapeaux):
            m["etape"] += 1
        fini = m["etape"] >= len(etapes)
        if fini or etapes[m["etape"]]["moment"] == "arrivee":
            self._route(max(0, m["duree"] - m["jours"]))
        elif m["jours"] == 0:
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
        e, resultat = choix["effets"], [choix["suite"]]
        for f, n in e.get("rel", {}).items():
            self.relations[f] += n
        avant = self.rang
        self.service += e.get("service", 0)
        self.credits += e.get("credits", 0)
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
        protege = 0.6 if self.vaisseau.nombre("bouclier") else 1  # il dévie la part ionisée du souffle
        avant = sum(not e for _, e in self.vaisseau.compartiments())
        touchees = [self.vaisseau.frapper((x, y), int(force * protege))]
        touchees += [self.vaisseau.frapper(c, int(force * protege) // 2) for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))]
        touchees = [t for t in touchees if t]
        lignes = [f"Impact en {x},{y} : {len(touchees)} tuiles touchées, la pire à {min(t['etat'] for t in touchees) // 10} %."]
        if sum(not e for _, e in self.vaisseau.compartiments()) > avant:
            self.mission["duree"] += 2
            lignes.append("Un compartiment s'ouvre sur le vide. Les portes étanches tiennent ; colmater coûte deux jours.")
        self.noter(lignes[0])
        return lignes

    def _terminer(self):
        m = self.mission["contenu"]
        self.lieu, self.quai = m["vers"], 0
        self.credits += m["indemnite"]
        if m["id"] == "courrier":
            self.courriers += 1
            avant = self.rang
            self.service += 4
            self.relations["ONU"] += 2
            self.relations[C.LIEUX[self.lieu]["faction"]] += 2
            if self.rang > avant:
                self.noter(f"Promotion : {self.grade['nom']}.")
        else:
            self.acte += 1
        self.noter(f"Arrivée : {m['vers']}. Mission accomplie, {m['indemnite']} crédits d'indemnité.")
        self.mission = None

    # --- Sauvegarde -------------------------------------------------------------------
    CHAMPS = ("graine", "jour", "lieu", "credits", "service", "relations", "stock", "technos", "poses", "technique",
              "travaux", "drapeaux", "acte", "courriers", "mission", "quai", "journal")

    def exporter(self):
        d = {k: getattr(self, k) for k in self.CHAMPS}
        if self.mission:  # le contenu se retrouve à partir de l'avancement
            d["mission"] = {k: v for k, v in self.mission.items() if k != "contenu"}
        return json.loads(json.dumps({"version": SAUVEGARDE, "vaisseau": self.vaisseau.exporter(), **d}))

    @classmethod
    def importer(cls, d):
        if d.get("version") != SAUVEGARDE:
            raise Interdit("Cette sauvegarde vient d'une autre version.")
        p = cls(d["graine"])
        d = json.loads(json.dumps(d))
        for k in cls.CHAMPS:
            setattr(p, k, d[k])
        p.vaisseau = Vaisseau.importer(d["vaisseau"])
        if p.mission:
            p.mission["contenu"] = p.mission_suivante()
        return p
