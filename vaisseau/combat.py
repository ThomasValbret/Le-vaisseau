"""Combat par tableaux et commandes, au pas de deux minutes.

Le combat n'a pas de statistiques propres : il lit l'équipage et les modules
d'une Partie et y écrit ses conséquences. Deux choses changent l'écran :
- la technologie décide des cases remplies et de leur précision ;
- l'IA de bord décide des prévisions et des ordres proposés.

La plupart des vaisseaux n'ont pas d'équipage : ils réagissent plus vite, mais on
peut en prendre le contrôle. À notre bord, le piratage peut prendre les drones et
faire taire l'IA, jamais les commandes tenues par des humains.

Les deux vaisseaux se croisent en ligne droite : en quelques minutes, aucune
poussée supportable ne change la trajectoire. On oriente la coque, on gère la
chaleur et on dose les salves. Toutes les valeurs sont des conventions de jeu.
"""

from math import hypot

from . import scenario as S
from .batiments import gabarit
from .materiel import ARMEMENTS, ORDINAIRE, armer
from .moteur import ECHELLE, OrdreInvalide, clamp, pct

MINUTES = 2
DUREE = 12               # nombre de pas du croisement
PORTEE_FAISCEAU = 9000   # km
PORTEE_LASER = 9000
DRONES = 4               # drones embarqués par défaut
BROUILLE = 400           # piratage à partir duquel l'adversaire est gêné

# defense : missiles engagés par salve ; esquive : part de nos chances de toucher qui
# reste ; degats : perte par coup au but ; avance : pas gagnés par ses missiles ;
# rupture : état sous lequel il renonce ; salve : missiles de plus par tir ; piratable : contrôle maximal qu'on peut
# prendre ; intrusion : sa pression sur nos liaisons, par pas.
ADVERSAIRES = {
    "chasseur": {"nom": "chasseur", "defense": 4, "esquive": 800, "degats": 170, "avance": 1, "rupture": 0,
                 "piratable": ECHELLE, "intrusion": 270,
                 "texte": "sans équipage : plus vif, ne négocie pas, mais entièrement piratable"},
    "corsaire": {"nom": "corsaire", "defense": 3, "esquive": 1000, "degats": 100, "avance": 0, "rupture": 400,
                 "piratable": 500, "intrusion": 200,
                 "texte": "habité, rare : il peut renoncer ou négocier, et reprend la main si on le pirate"},
    # Ceux des missions du port, voir objectifs.py.
    "drones": {"nom": "groupe de drones", "defense": 2, "esquive": 800, "degats": 170, "avance": 1, "rupture": 0,
               "piratable": ECHELLE, "intrusion": 270,
               "texte": "sans marque ni équipage : fragile, mais il vise aussi ceux que vous escortez"},
    "pirate": {"nom": "pirate", "defense": 3, "salve": 1, "esquive": 1000, "degats": 110, "avance": 0, "rupture": 500,
               "piratable": 500, "intrusion": 120, "cede": "coupe ses moteurs et se rend",
               "texte": "habité, mal armé : il se rend avant d'être détruit, si vos salves restent mesurées"},
    "barrage": {"nom": "barrage", "defense": 5, "salve": 2, "esquive": 850, "degats": 110, "avance": 1, "rupture": 0,
                "piratable": ECHELLE, "intrusion": 270,
                "texte": "une ligne de drones qui ferme un port : dense, patiente, et regardée par tous"},
}
CYBERS = {
    "aucun": {"nom": "Personne", "force": 0, "texte": "vos liaisons ne sont pas défendues"},
    "hacker": {"nom": "Un hacker", "force": 130, "texte": "protège les drones et l'IA, ou gêne l'adversaire"},
    "equipe_rouge": {"nom": "Une équipe rouge", "force": 280, "texte": "peut retourner un vaisseau sans équipage"},
}
# perte : risque, par drone et par pas.
MISSIONS = {
    "bord": {"nom": "à bord", "perte": 0},
    "eclairage": {"nom": "éclairage", "perte": 40},
    "interception": {"nom": "interception", "perte": 80},
    "attaque": {"nom": "attaque", "perte": 200},
    "brouillage": {"nom": "brouillage", "perte": 60},
    "leurre": {"nom": "leurre", "perte": 60},
}
PIRATAGES = {"rien": "rien", "proteger": "protéger", "attaquer": "attaquer"}
TECHNOS = {
    "optique": {"nom": "Optique ancienne", "erreur": 500, "niveau": 1,
                "texte": "mesures larges, beaucoup de cases vides"},
    "fusion": {"nom": "Fusion de capteurs", "erreur": 200, "niveau": 2,
               "texte": "mesures correctes, faux missiles mal distingués"},
    "reseau": {"nom": "Réseau de sondes", "erreur": 0, "niveau": 3,
               "texte": "mesures exactes, faux missiles démasqués"},
}
IAS = {
    "aucune": {"nom": "Aucune IA", "competence": 0, "franche": True,
               "texte": "rien à pirater, vous calculez vous-même"},
    "militaire": {"nom": "Ancienne militaire", "competence": 850, "franche": True,
                  "texte": "excellentes salves, pousse à l'affrontement"},
    "fret": {"nom": "Civile de fret", "competence": 500, "franche": True,
             "texte": "prudente, faible au tir"},
    "faction": {"nom": "Offerte par une faction", "competence": 950, "franche": False,
                "texte": "très complète, mais à qui obéit-elle ?"},
}
RAISON_FACTION = {
    "auteur": "l'IA offerte par la faction", "mobile": "son donateur arme aussi ce vaisseau",
    "occasion": "elle remplit elle-même les cases que vous lisez",
    "calcul": "des salves trop maigres passent pour de la prudence",
}
ORDRES = ("missiles", "antimissiles", "leurres", "laser", "bouclier", "radiateurs", "flanc", "reparer", "drones", "piratage")
LIBELLES = {"missiles": "Missiles à tirer", "antimissiles": "Antimissiles", "leurres": "Leurres",
            "laser": "Laser rapproché", "bouclier": "Bouclier magnétique", "radiateurs": "Radiateurs",
            "flanc": "Flanc exposé", "reparer": "Réparer", "drones": "Drones", "piratage": "Piratage"}
AIDE_COMBAT = """COMMANDES DE COMBAT
  missiles 6, antimissiles 8, leurres 1     quantités pour ce pas de deux minutes
  laser oui, bouclier oui                   ou « non »
  radiateurs rentres                        ou « sortis »
  flanc infirmerie, reparer reacteur        module exposé, module réparé (ou « rien »)
  drones interception                       ou « eclairage », « attaque », « brouillage », « bord »
  piratage proteger                         ou « attaquer », « rien »
  ia        recopier les ordres proposés par l'IA
  brut      faire calculer l'équipage sans l'IA
  appeler, rendre                           négocier, ou se rendre
  fin       jouer deux minutes"""


def rencontre(tirage, conflits=0):
    """Adversaire croisé pendant un trajet, ou None. tirage : 0 à 999 ; conflits : 0 à 100.

    En paix, un trajet sur cinquante ; en guerre ouverte, un sur trois. Un sur huit est habité.
    """
    if tirage >= 20 + 3 * max(0, min(100, conflits)):
        return None
    return "corsaire" if tirage % 8 == 0 else "chasseur"


class Combat:
    @property
    def pas(self):
        return self._pas

    @pas.setter
    def pas(self, n):
        self._pas = n

    def __init__(self, partie, techno="fusion", ia="militaire", adversaire="chasseur", cyber="aucun", drones=DRONES,
                 effets=None, bouclier=True, antimissiles=28, missiles=24, tourelles=0, armement=False,
                 renfort=0, cargos=0, couverture=500, profil=None, armes="missiles", leurres=4, pointage=ECHELLE, guidage=ECHELLE):
        """effets : {grandeur: %} des technologies installées, comme au chantier. Les options suivantes décrivent l'équipement.

        renfort : défense et missiles par salve en plus chez l'adversaire. cargos : vaisseaux à protéger ;
        couverture : part, sur 1000, des missiles non arrêtés qui leur est destinée. profil : nos drones, voir materiel.groupe.
        armes : ce que porte l'adversaire, voir materiel.ARMEMENTS.
        pointage, guidage : ce que valent nos tirs et nos drones sur 1000, selon le poste qui les commande ; voir chantier/munitions.py."""
        if armes not in ARMEMENTS:
            raise OrdreInvalide("Armement inconnu. Choix : " + ", ".join(ARMEMENTS) + ".")
        if isinstance(adversaire, str) and adversaire not in ADVERSAIRES:
            raise OrdreInvalide("Adversaire inconnu. Choix : " + ", ".join(ADVERSAIRES) + ".")
        if cyber not in CYBERS:
            raise OrdreInvalide("Piratage inconnu. Choix : " + ", ".join(CYBERS) + ".")
        if techno not in TECHNOS:
            raise OrdreInvalide("Technologie inconnue. Choix : " + ", ".join(TECHNOS) + ".")
        if ia not in IAS:
            raise OrdreInvalide("IA inconnue. Choix : " + ", ".join(IAS) + ".")
        self.p, self.techno, self.ia = partie, techno, ia
        self.depart = {"drones": drones}
        if not getattr(partie, "carriere_reelle", False):
            self.depart.update(modules=dict(partie.modules), sante={u: q["sante"] for u, q in partie.equipage.items()})
        self._pas = 0
        self.stocks = {"missiles": missiles, "antimissiles": antimissiles, "leurres": leurres}
        self.pointage, self.guidage = pointage, guidage
        self.effets, self.bouclier, self.tourelles, self.armement = effets or {}, bouclier, tourelles, armement
        self.chaleur, self.radiateurs = 200, 1000
        self.gabarit = gabarit(adversaire)      # un nom connu, ou un vaisseau du monde, voir rencontres.py
        self.adversaire, self.lui = self.gabarit["cle"], armer(self.gabarit["table"], armes)
        self.armes, self.profil = armes, profil or ORDINAIRE
        self.renfort, self.cargos, self.couverture = renfort, cargos, couverture
        self.escorte = cargos      # au départ
        self.tirs = 0              # pas où l'on a ouvert le feu sur lui
        self.cyber, self.drones = cyber, drones
        self.eclaire = False       # des drones éclaireurs sont en place
        self.controle = 0          # ce que nous tenons des systèmes adverses
        self.intrusion = 0         # ce que l'adversaire tient de nos liaisons
        self.ia_muette = False
        self.ennemi = 1000
        self.vols = []             # salves en route, des deux camps
        self.impacts = 0           # missiles reçus, pour les dégâts de coque
        self.journal = []
        self.fin = None
        # Le plan de tir adverse est fixé avant le combat : rien ne s'adapte en secret.
        self._plan = {i * 2: (3 + self._de("nb", i) % 4, self._de("faux", i) % 5) for i in range(5)}
        self.ordres = {"missiles": 0, "antimissiles": 0, "leurres": 0, "laser": False, "bouclier": False,
                       "radiateurs": "sortis", "flanc": "infirmerie", "reparer": None, "drones": "bord", "piratage": "rien"}
        self._tir_ennemi()

    def _de(self, *adresse):
        return self.p._hasard("combat", *adresse)

    def _reussit(self, chance, *adresse):
        return self._de(*adresse) % ECHELLE < chance

    # --- Lecture de l'état réel -------------------------------------------------
    def distance(self, pas=None):
        return int(hypot(4000, 3500 * ((self.pas if pas is None else pas) - DUREE / 2)))

    def _poste(self, competence):
        vivants = self.p.vivants()
        return max(vivants, key=lambda u: self.p.efficacite(u, competence)) if vivants else None

    def _operateur(self, competence, module):
        uid = self._poste(competence)
        return self.p.efficacite(uid, competence) * self.p.modules[module] // ECHELLE if uid else 0

    def _part(self, *cles):
        """Facteur sur 1000 des technologies du bord : 1200 pour +20 %, jamais sous 400."""
        return max(400, round(ECHELLE + 10 * sum(self.effets.get(k, 0) for k in cles)))

    def ia_active(self):
        return self.ia != "aucune" and not self.ia_muette

    def mesures(self):
        """Capteurs du moment : des drones éclaireurs valent un niveau de technologie."""
        rangs = list(TECHNOS.values())
        return rangs[min(len(rangs) - 1, TECHNOS[self.techno]["niveau"] - (not self.eclaire))]

    # Un seul groupe ici ; escadrille.py en mène plusieurs, chacun sa mission.
    def _poids(self, mission):
        """Nos drones en mission, chacun compté pour ce qu'il y vaut sur 1000."""
        return self._en_mission(mission) * self.profil[mission]

    def _en_mission(self, mission):
        return self.drones if self.ordres["drones"] == mission else 0

    def _dehors(self):
        return bool(self.drones) and self.ordres["drones"] != "bord"

    def _protection(self):
        """Ce que vaut la liaison des drones sortis contre un intrus."""
        return self.profil["protection"]

    def defense(self):
        """Missiles que l'adversaire peut engager par salve. Drones d'attaque et piratage l'occupent."""
        occupee = self._poids("attaque") * self.guidage // 1000 // ECHELLE
        return max(0, self.lui["defense"] + self.renfort - occupee - (self.controle >= BROUILLE))

    def restant(self):
        """Ce qui reste des moyens d'en face, sur 1000."""
        return self.ennemi

    def _pression(self):
        """Force des pirates d'en face."""
        return self.lui["intrusion"]

    def bilan_piratage(self):
        """(gain de contrôle, variation de l'intrusion) pour ce pas."""
        o, uid = self.ordres, self._poste("signal")
        adresse = 500 + self.p.efficacite(uid, "signal") // 2 if uid else 0
        force = CYBERS[self.cyber]["force"] * adresse // ECHELLE * self.p.modules["com"] // ECHELLE
        prise = force if self.distance() < 16000 else force * 6 // 10
        ouverte = self._dehors() or o["piratage"] == "attaquer"
        pression = self._pression() * ECHELLE // self._part("piratage", "chiffrement") if ouverte else -50
        if ouverte and o["piratage"] != "attaquer":  # la liaison des drones vaut ce que vaut leur protection
            pression = pression * (1500 - self._protection()) // ECHELLE
        return prise if o["piratage"] == "attaquer" else 0, pression - (force * 3 // 2 if o["piratage"] == "proteger" else force // 4)

    def qualite(self, avec_ia=True):
        """Qualité du calcul de tir : opérateur, transmissions, puis aide de l'IA."""
        base = self._operateur("signal", "com")
        if not avec_ia or self.ia_muette:
            return base
        aide = IAS[self.ia]["competence"]
        return base + (ECHELLE - base) * aide // ECHELLE // 2

    def chances(self, avec_ia=True):
        q = self.qualite(avec_ia)
        # Le bouclier gêne nos propres capteurs.
        if self.ordres["bouclier"]:
            q = q * 850 // ECHELLE
        esquive = min(700, self._operateur("pilotage", "passerelle") // 4 * self._part("manoeuvre") // ECHELLE)
        impact = 650 * (ECHELLE - esquive) // self._part("brouillage", "discretion")
        tir = self._part("tir")
        return {"missile": min(950, (350 + q * 400 // ECHELLE) * self.lui["esquive"] // ECHELLE * tir // ECHELLE) * self.pointage // ECHELLE,
                "antimissile": min(950, (350 + q * 450 // ECHELLE) * tir // ECHELLE) * (ECHELLE - self.gene()) // ECHELLE * self.pointage // ECHELLE,
                "laser": min(950, (300 + q * 300 // ECHELLE) * self._part("energie_tir") // ECHELLE) * self.pointage // ECHELLE,
                "impact": min(950, impact * 85 // 100 if self.armement else impact) * (ECHELLE - self.brouillage()) // ECHELLE}

    def gene(self):
        """Part de nos antimissiles que ses brouilleurs égarent. Un bon chiffrement la réduit."""
        return self.lui.get("gene", 0) * ECHELLE // max(ECHELLE, self._part("chiffrement"))

    def brouillage(self):
        """Part de ses missiles que nos drones brouilleurs détournent."""
        return min(400, self._poids("brouillage") * self.guidage // ECHELLE // 10)

    def leurrage(self):
        """Chance, sur 1000, qu'un missile suive un leurre."""
        drones = 60 * self._en_mission("leurre")
        return min(900, 200 * min(2, self.ordres["leurres"]) * self._part("leurres") // ECHELLE + drones)

    def surchauffe(self):
        return self.chaleur >= ECHELLE

    def bilan_chaleur(self, ordres=None):
        o = ordres or self.ordres
        produite = 100 + 45 * o["missiles"] + 200 * o["laser"] + 110 * o["bouclier"]
        evacuee = 200 * self.radiateurs // ECHELLE if o["radiateurs"] == "sortis" else 40
        return produite, evacuee

    # --- Ce que les capteurs montrent ---------------------------------------------
    def _intervalle(self, vrai, *adresse):
        """Fourchette qui contient toujours la vraie valeur."""
        largeur = 2 * vrai * self.mesures()["erreur"] // self._part("capteurs")
        bas = vrai - largeur * (self._de("mesure", *adresse) % 1001) // 1000
        return bas, bas + largeur

    def menace(self):
        """Missiles qui arrivent à la fin de ce pas, tels que mesurés, toutes salves réunies."""
        mesures = [self._mesurer(v) for v in self.vols if v["camp"] == "ennemi" and v["arrive"] == self.pas + 1]
        if not mesures:
            return None

        def somme(cle):
            return None if mesures[0][cle] is None else tuple(map(sum, zip(*(m[cle] for m in mesures))))
        return {"total": somme("total"), "reels": somme("reels"), "arrive": self.pas + 1}

    def _mesurer(self, vol):
        total = self._intervalle(vol["nb"] + vol["faux"], "total", vol["id"])
        niveau = self.mesures()["niveau"]
        reels = None if niveau == 1 else (vol["nb"], vol["nb"]) if niveau == 3 else self._intervalle(vol["nb"], "reels", vol["id"])
        return {"total": total, "reels": reels, "arrive": vol["arrive"]}

    # --- Prévisions et conseils de l'IA ---------------------------------------------
    def prevision(self):
        """Ce que l'IA annonce pour les ordres actuels, d'après les seules mesures."""
        if not self.ia_active():
            return None
        c, o = self.chances(), self.ordres
        touche = max(0.0, (o["missiles"] - min(o["missiles"], self.defense()) * 7 / 10) * c["missile"] / ECHELLE)
        if self.ia == "faction":  # la case ment : elle oublie la défense adverse
            touche = o["missiles"] * c["missile"] / ECHELLE
        m = self.menace()
        impacts = 0.0
        if m:
            total = max(1, sum(m["total"]) / 2)
            reels = sum(m["reels"]) / 2 if m["reels"] else total * 0.7
            restants = reels * (1 - self.leurrage() / ECHELLE)
            if o["drones"] == "interception":
                restants *= max(0, 1 - self.drones / total * self.chasse() / ECHELLE)
            restants *= max(0, 1 - o["antimissiles"] / total * c["antimissile"] / ECHELLE)
            if o["laser"]:
                restants = max(0, restants - (2 + self.tourelles) * c["laser"] / ECHELLE)
            impacts = restants * c["impact"] / ECHELLE
        return {"touches": round(touche, 1), "impacts": round(impacts, 1)}

    def conseil(self):
        """Ordres proposés, raison et confiance affichée. None sans IA."""
        if not self.ia_active():
            return None
        m, d = self.menace(), self.distance()
        objets = round(sum(m["total"]) / 2) if m else 0
        tir = self.pas % 2 == 1 and not self.surchauffe()
        o = {"missiles": 0, "antimissiles": 0, "leurres": 0, "laser": False,
             "bouclier": self.bouclier and d < PORTEE_FAISCEAU, "radiateurs": "sortis",
             "flanc": max(("infirmerie", "com", "vie"), key=self.p.modules.get), "reparer": None,
             "drones": "interception" if m else "bord", "piratage": "rien"}
        # Une liaison presque prise se coupe : on rappelle les drones.
        expose = self.intrusion > 700
        abime = min(self.p.modules, key=self.p.modules.get)
        if self.p.modules[abime] < 700:
            o["reparer"] = abime
        if self.ia == "militaire":
            o.update(missiles=6 if tir else 0, antimissiles=objets, laser=bool(m) and self.chaleur < 700,
                     drones="attaque" if tir else o["drones"],
                     piratage="attaquer" if self.cyber == "equipe_rouge" else "proteger")
            raison = "Une salve de 6 déborde sa défense. Tirez." if tir else "Je garde la salve pour le prochain pas."
        elif self.ia == "fret":
            o.update(antimissiles=objets * 3 // 2, leurres=1 if m else 0, piratage="proteger")
            raison = "Protégez l'équipage, laissez-le passer. Je tire mal."
        else:
            expose = False  # elle se garde bien de prévenir
            o.update(missiles=3 if tir else 0, antimissiles=objets * 5 // 4, drones="eclairage", laser=bool(m) and self.chaleur < 700)
            raison = "Trois missiles suffisent, économisez le reste." if tir else "Défense optimale."
        if expose:
            o.update(drones="bord", piratage="proteger")
            raison += " Rappelez les drones : la liaison cède."
        if not self.drones:
            o["drones"] = "bord"
        if self.cyber == "aucun":
            o["piratage"] = "rien"
        for cle in ("missiles", "antimissiles", "leurres"):
            o[cle] = min(o[cle], self.stocks[cle])
        ia = IAS[self.ia]
        confiance = (ia["competence"] * (ECHELLE - self.mesures()["erreur"] // 2) // ECHELLE
                     if ia["franche"] else 970)
        return {"ordres": o, "raison": raison, "confiance": confiance}

    def calcul_equipage(self):
        """Le même calcul, à la main : plus modeste, mais sans intermédiaire."""
        uid = self._poste("signal")
        c, n = self.chances(avec_ia=False), self.ordres["missiles"]
        touches = max(0, (n - min(n, self.defense()) * 7 / 10) * c["missile"] / ECHELLE)
        texte = f"{self.p.nom(uid)} calcule sans l'IA : {n} missiles, environ {touches:.1f} au but".replace(".", ",")
        return texte + f", car sa défense en arrête jusqu'à {self.defense()} par salve."

    # --- Commandes ----------------------------------------------------------------------
    def ordonner(self, cle, valeur):
        if self.fin:
            raise OrdreInvalide("Le combat est terminé.")
        if cle in ("missiles", "antimissiles", "leurres"):
            if isinstance(valeur, bool) or not isinstance(valeur, int) or valeur < 0:
                raise OrdreInvalide("Il faut un nombre entier.")
            if valeur > self.stocks[cle]:
                raise OrdreInvalide(f"Il n'en reste que {self.stocks[cle]}.")
            if cle == "missiles" and valeur > 8:
                raise OrdreInvalide("Huit tubes seulement : 8 missiles au plus par pas.")
            if cle == "missiles" and valeur and self.surchauffe():
                raise OrdreInvalide("Surchauffe : les tubes sont verrouillés.")
        elif cle in ("laser", "bouclier"):
            if not isinstance(valeur, bool):
                raise OrdreInvalide("Répondez par oui ou non.")
            if cle == "bouclier" and valeur and not self.bouclier:
                raise OrdreInvalide("Ce vaisseau n'a pas de bouclier magnétique.")
            if cle == "laser" and valeur and self.surchauffe():
                raise OrdreInvalide("Surchauffe : le laser est verrouillé.")
        elif cle == "radiateurs":
            if valeur not in ("sortis", "rentres"):
                raise OrdreInvalide("Les radiateurs sont « sortis » ou « rentres ».")
        elif cle == "drones":
            if valeur not in MISSIONS:
                raise OrdreInvalide("Missions des drones : " + ", ".join(MISSIONS) + ".")
            if valeur != "bord" and not self.drones:
                raise OrdreInvalide("Vous n'avez plus de drones.")
        elif cle == "piratage":
            if valeur not in PIRATAGES:
                raise OrdreInvalide("Piratage : " + ", ".join(PIRATAGES) + ".")
            if valeur != "rien" and self.cyber == "aucun":
                raise OrdreInvalide("Il faut un hacker à bord.")
        elif cle == "flanc" or (cle == "reparer" and valeur is not None):
            if valeur not in S.MODULES:
                raise OrdreInvalide("Module inconnu. Choix : " + ", ".join(S.MODULES) + ".")
        elif cle != "reparer":
            raise OrdreInvalide("Commande inconnue. Tapez « aide ».")
        self.ordres[cle] = valeur

    def expliquer(self, cle):
        """Le calcul derrière une case, avec seulement les chiffres que les capteurs donnent."""
        o, c = self.ordres, self.chances()
        connu = self.mesures()["niveau"] > 1
        n = o[cle]
        if cle == "missiles":
            return (f"{n} missiles : sa défense en engage {min(n, self.defense())}, le reste passe. "
                    + (f"Un missile qui passe touche à {pct(c['missile'])}. " if connu else "Chances de toucher non mesurées. ")
                    + f"Chaleur +{pct(45 * n)}.")
        if cle == "antimissiles":
            m = self.menace()
            texte = f"{n} antimissiles, répartis entre vrais et faux missiles. "
            if m is None:
                return texte + "Rien n'arrive dans les deux minutes : ils seraient perdus."
            bas, haut = m["total"]
            return (texte + f"Objets en approche : {bas if bas == haut else f'{bas} à {haut}'}. "
                    + (f"Chacun abat sa cible à {pct(c['antimissile'])}." if connu else "Chances non mesurées."))
        if cle == "leurres":
            return f"{n} leurres : ils détournent {pct(self.leurrage())} des missiles, deux au plus comptent."
        if cle == "laser":
            return (f"Laser prêt : il vise {2 + self.tourelles} missiles au plus, et l'adversaire sous 9 000 km. Chaleur +20 %."
                    if n else "Laser éteint.")
        if cle == "bouclier":
            return ("Bouclier levé : il dévie le faisceau de particules, pas les missiles. Chaleur +11 %, visée gênée."
                    if n else "Aucun bouclier : sous 9 000 km, le faisceau de particules frappe le flanc exposé." if not self.bouclier
                    else "Bouclier baissé : sous 9 000 km, le faisceau de particules frappe le flanc exposé.")
        if cle == "radiateurs":
            return (f"Radiateurs sortis : ils évacuent {pct(200 * self.radiateurs // ECHELLE)}, mais un impact peut les arracher."
                    if n == "sortis" else "Radiateurs rentrés : à l'abri, mais 4 % évacués seulement.")
        if cle == "flanc":
            return f"{S.MODULES[n]} fait face à l'adversaire et prendra la plupart des coups."
        if cle == "drones":
            k = self.drones
            return {"bord": "Drones au hangar : à l'abri, et aucune liaison à pirater.",
                    "eclairage": f"{k} drones partent voir de près : mesures plus précises dès le prochain pas.",
                    "interception": f"{k} drones visent chacun un missile et l'abattent à {pct(self.chasse())}.",
                    "brouillage": f"{k} drones détournent les missiles : {pct(min(400, k * self.profil['brouillage'] // 10))} de chances en moins de vous toucher.",
                    "leurre": f"{k} drones se font passer pour le vaisseau : chacun peut prendre un missile à votre place, et y rester.",
            "attaque": f"{k} drones harcèlent sa défense : elle engage {k * self.profil['attaque'] // 1000} missiles de moins par salve. "
                               f"Chacun risque d'être perdu à {pct(self.risque(n))}."}[n] + (
                        "" if n == "bord" else f" Leur liaison peut être piratée : intrusion à {pct(self.intrusion)}.")
        if cle == "piratage":
            gain, variation = self.bilan_piratage()
            if n == "attaquer":
                return (f"Contrôle du {self.lui['nom']} : +{pct(gain)} par pas, "
                        + ("jusqu'à le retourner. " if self.lui["piratable"] == ECHELLE else "50 % au plus, car son équipage reprend la main. ")
                        + "Attaquer ouvre aussi une liaison vers vous.")
            return (f"Vos liaisons sont protégées : intrusion {pct(variation)} par pas." if n == "proteger" and variation < 0
                    else f"Vos liaisons sont protégées, mais l'intrusion gagne encore {pct(variation)} par pas." if n == "proteger"
                    else "Aucune action de piratage.")
        if not n:
            return "Aucune réparation."
        uid = self._poste("technique")
        return f"{self.p.nom(uid)} réparera {S.MODULES[n]} : +{pct(self.p.efficacite(uid, 'technique') * 80 // ECHELLE)}."

    def accepter_ia(self):
        c = self.conseil()
        if c is None:
            raise OrdreInvalide("L'IA est isolée." if self.ia_muette else "Aucune IA à bord.")
        for cle, valeur in c["ordres"].items():
            self.ordonner(cle, valeur)

    def appeler(self):
        if self.fin:
            raise OrdreInvalide("Le combat est terminé.")
        if self.lui["rupture"] == 0:
            self._noter("Aucune réponse : il n'y a personne à bord, et son propriétaire est loin.")
        elif self.ennemi <= 650:
            self._finir("treve", f"Le {self.lui['nom']} accepte de cesser le feu.")
        else:
            self._noter(f"Le {self.lui['nom']} refuse : il croit encore pouvoir gagner.")

    def rendre(self):
        if self.fin:
            raise OrdreInvalide("Le combat est terminé.")
        self.p.pieces = 0
        self._finir("reddition", f"Vous vous rendez. Le {self.lui['nom']} vide la soute de ses pièces et s'en va.")

    # --- Déroulement ------------------------------------------------------------------------
    def _noter(self, texte):
        self.journal.append((self.pas * MINUTES, texte))

    def _finir(self, issue, texte):
        self.fin = issue
        self._noter(texte)

    def _vol(self, pas):
        return max(1, min(3, -(-self.distance(pas) // 7500)))

    def _tir_ennemi(self):
        if self.pas in self._plan:
            nb, faux = self._plan[self.pas]
            nb = max(1, nb + self.lui.get("salve", 0) + self.renfort - (self.controle >= BROUILLE))
            self.vols.append({"id": f"E{self.pas // 2 + 1}", "camp": "ennemi", "nb": nb, "faux": faux,
                              "arrive": self.pas + max(1, self._vol(self.pas) - self.lui["avance"])})
            self._noter(f"Le {self.lui['nom']} tire : salve E{self.pas // 2 + 1}.")

    def jouer(self):
        """Joue deux minutes avec les ordres du tableau."""
        if self.fin:
            raise OrdreInvalide("Le combat est terminé.")
        o, c, t = self.ordres, self.chances(), self.pas
        piratage = self.bilan_piratage()
        produite, evacuee = self.bilan_chaleur()
        for cle in ("missiles", "antimissiles", "leurres"):
            self.stocks[cle] -= o[cle]
        if o["missiles"]:
            self.vols.append({"id": f"V{t + 1}", "camp": "nous", "nb": o["missiles"], "faux": 0,
                              "chance": c["missile"], "arrive": t + self._vol(t)})
            self._noter(f"Salve V{t + 1} : {o['missiles']} missiles partis.")
        self.tirs += bool(o["missiles"] or (o["drones"] == "attaque" and self.drones) or (o["laser"] and self.distance(t) < PORTEE_LASER))
        self.pas += 1
        arrivees = [v for v in self.vols if v["arrive"] <= self.pas]
        for v in arrivees:
            if v["camp"] == "nous":
                self._notre_salve(v)
        self._salves_ennemies([v for v in arrivees if v["camp"] == "ennemi"], o, c)
        self.vols = [v for v in self.vols if v["arrive"] > self.pas]
        if self.distance(t) < PORTEE_FAISCEAU and self.ennemi:
            perte = self.lui.get("faisceau", 110) * (2 if o["bouclier"] else 11) // 11
            self._abimer(o["flanc"], perte, "Faisceau de particules"
                         + (" dévié par le bouclier" if o["bouclier"] else ""))
        if o["laser"] and self.distance(t) < PORTEE_LASER:
            self.ennemi = clamp(self.ennemi - (60 + 30 * self.tourelles) * self._part("energie_tir") // ECHELLE)
            self._noter(f"Votre laser entaille le {self.lui['nom']}.")
        self._jouer_drones(o)
        self._jouer_piratage(*piratage)
        if o["reparer"]:
            uid = self._poste("technique")
            gain = self.p.efficacite(uid, "technique") * 80 // ECHELLE
            self.p.modules[o["reparer"]] = clamp(self.p.modules[o["reparer"]] + gain)
            self._noter(f"{self.p.nom(uid)} répare {S.MODULES[o['reparer']]} : +{pct(gain)}.")
        self.chaleur = clamp(self.chaleur + produite - evacuee)
        if self.surchauffe():
            self._noter("SURCHAUFFE : tubes et laser verrouillés tant que la chaleur ne baisse pas.")
        for uid in {self._poste(x) for x in ("signal", "pilotage", "technique")} - {None}:
            self.p.equipage[uid]["fatigue"] = clamp(self.p.equipage[uid]["fatigue"] + 25)
        for cle in ("missiles", "antimissiles", "leurres"):
            o[cle] = 0
        if self.surchauffe():
            o["laser"] = False
        self._juger()

    def risque(self, mission, profil=None):
        """Chance, sur 1000, de perdre un drone en deux minutes de cette mission."""
        profil = profil or self.profil
        return MISSIONS[mission]["perte"] * (1500 - (profil["esquive"] + profil["blindage"]) // 2) // ECHELLE

    def chasse(self, profil=None):
        """Chance, sur 1000, qu'un drone abatte le missile qu'il vise."""
        return (350 + (profil or self.profil)["interception"] // 2) * self.guidage // ECHELLE

    def _jouer_drones(self, o):
        perdus = sum(self._reussit(self.risque(o["drones"]), "drone", self.pas, i) for i in range(self.drones))
        self.drones -= perdus
        self.eclaire = o["drones"] == "eclairage" and self.drones > 0
        if perdus:
            self._noter(f"{perdus} drone{'s perdus' if perdus > 1 else ' perdu'} en {MISSIONS[o['drones']]['nom']}, "
                        f"il en reste {self.drones}.")
        if not self.drones:
            o["drones"] = "bord"

    def _drones_retournes(self):
        """L'intrus l'emporte : combien de drones sortis il nous prend."""
        if not self._dehors():
            return 0
        n, self.drones, self.eclaire = self.drones, 0, False
        self.ordres["drones"] = "bord"
        return n

    def _jouer_piratage(self, gain, variation):
        avant = self.controle
        self.controle = min(self.lui["piratable"], self.controle + gain)
        if avant < BROUILLE <= self.controle:
            self._noter(f"Vos pirates gênent le {self.lui['nom']} : une défense et un missile de moins par salve.")
        if avant < self.controle == self.lui["piratable"] < ECHELLE:
            self._noter("Son équipage débranche les réseaux et passe en manuel : vous n'irez pas plus loin.")
        self.intrusion = clamp(self.intrusion + variation)
        if self.intrusion < ECHELLE:
            return
        self.intrusion = 0
        n = self._drones_retournes()
        if n:
            self._noter(f"PIRATAGE : vos drones changent de camp ({n}).")
            self._abimer(self.ordres["flanc"], 50 * n, "Drones retournés")
        if self.ia_active():
            self.ia_muette = True
            self._noter("PIRATAGE : l'IA de bord est isolée. L'équipage tient les commandes à la main.")

    def _notre_salve(self, v):
        arretes = sum(self._reussit(700, "def", v["id"], i) for i in range(min(self.defense(), v["nb"])))
        touches = sum(self._reussit(v["chance"], "touche", v["id"], i) for i in range(v["nb"] - arretes))
        self.ennemi = clamp(self.ennemi - self.lui["degats"] * touches)
        self._noter(f"Salve {v['id']} : {v['nb']} missiles, {arretes} arrêtés, {touches} au but.")

    def _salves_ennemies(self, salves, o, c):
        """Toute la défense du pas est partagée entre les salves qui arrivent ensemble."""
        if not salves:
            return
        nom = " et ".join(v["id"] for v in salves)
        nb, faux = sum(v["nb"] for v in salves), sum(v["faux"] for v in salves)
        cible = [True] * nb + [False] * faux
        ordre = sorted(range(len(cible)), key=lambda i: self._de("ordre", nom, i))
        reels = {i for i in ordre if cible[i]}
        leurres = {i for i in reels if self._reussit(self.leurrage(), "leurre", nom, i)}
        chasses = ordre[:self.drones] if o["drones"] == "interception" else []
        leurres |= {i for i in chasses if self._reussit(self.chasse(), "chasse", nom, i)} & reels
        vises = [ordre[k % len(ordre)] for k in range(o["antimissiles"])]
        abattus = {i for k, i in enumerate(vises) if self._reussit(c["antimissile"], "anti", nom, k)} & reels
        reste = [i for i in ordre if i in reels - leurres - abattus]
        if o["laser"]:
            reste = [i for k, i in enumerate(reste) if k > 1 + self.tourelles or not self._reussit(c["laser"], "laser", nom, i)]
        if self.cargos:
            pour_eux = [i for i in reste if self._reussit(self.couverture, "cargo", nom, i)]
            reste = [i for i in reste if i not in pour_eux]
            perdus = min(self.cargos, sum(self._reussit(600, "coule", nom, i) for i in pour_eux))
            self.cargos -= perdus
            if perdus:
                self._noter(f"{perdus} cargo{'s perdus' if perdus > 1 else ' perdu'}, il en reste {self.cargos}.")
        touches = [i for i in reste if self._reussit(c["impact"], "impact", nom, i)]
        self._noter(f"Salve {nom} : {nb} vrais missiles et {faux} faux, {len(touches)} au but.")
        self.impacts += len(touches)
        for i in touches:
            exposes = sorted(S.MODULES)
            module = o["flanc"] if self._reussit(650, "ou", nom, i) else exposes[self._de("autre", nom, i) % 5]
            self._abimer(module, self.lui.get("impact", 200), "Impact")
            if o["radiateurs"] == "sortis" and self._reussit(300, "radiateur", nom, i):
                self.radiateurs = clamp(self.radiateurs - 300)
                self._noter(f"Un radiateur est arraché : évacuation à {pct(self.radiateurs)}.")
            if self.p.vivants() and self._reussit(350, "blesse", nom, i):
                vivants = self.p.vivants()
                uid = vivants[self._de("qui", nom, i) % len(vivants)]
                self.p.equipage[uid]["sante"] = clamp(self.p.equipage[uid]["sante"] - 150 - self._de("gravite", nom, i) % 500)
                self._noter(f"{self.p.nom(uid)} est touché·e : " + (f"santé {pct(self.p.equipage[uid]['sante'])}." if self.p.equipage[uid]["sante"] else "mort·e."))

    def _abimer(self, module, perte, cause):
        self.p.modules[module] = clamp(self.p.modules[module] - perte)
        self._noter(f"{cause} : {S.MODULES[module]} -{pct(perte)}, reste {pct(self.p.modules[module])}.")

    def _juger(self):
        if not self.p.vivants() or (self.p.modules["reacteur"] == 0 and self.p.modules["passerelle"] == 0):
            self._finir("perdu", "Le vaisseau ne répond plus.")
        elif self.ennemi == 0:
            self._finir("detruit", f"Le {self.lui['nom']} se disloque.")
        elif self.controle == ECHELLE:
            self._finir("retourne", f"Le {self.lui['nom']} vous obéit : il coupe ses feux et attend vos ordres.")
        elif self.ennemi <= self.lui["rupture"]:
            self._finir("rupture", f"Le {self.lui['nom']}, trop abîmé, {self.lui.get('cede', "coupe ses feux et s'éloigne")}.")
        elif self.pas >= DUREE:
            self._finir("croisement", "Les trajectoires s'écartent : vous êtes hors de portée.")
        else:
            self._tir_ennemi()

    # --- Tableaux : une même structure pour le terminal et la page ----------------------------
    def tableaux(self):
        tech, c = self.mesures(), self.chances()
        niveau, prev, avis = tech["niveau"], self.prevision(), self.conseil()

        def fourchette(paire, unite=""):
            if paire is None:
                return "?"
            a, b = paire
            return f"{a:,}{unite}".replace(",", " ") if a == b else f"{a:,} à {b:,}{unite}".replace(",", " ")

        d = self._intervalle(self.distance(), "distance", self.pas) if niveau < 3 else (self.distance(),) * 2
        contacts = [[self.lui["nom"].capitalize(), fourchette(d, " km"), "approche" if self.pas < DUREE // 2 else "s'éloigne",
                     pct(self.ennemi) if niveau == 3 else
                     ("intact" if self.ennemi > 850 else "touché" if self.ennemi > 600 else "gravement touché")
                     if niveau == 2 else "?", pct(self.controle)]]
        vols = []
        for v in sorted(self.vols, key=lambda v: v["arrive"]):
            quand = f"dans {(v['arrive'] - self.pas) * MINUTES} min"
            if v["camp"] == "nous":
                vols.append([v["id"], "vous", str(v["nb"]), str(v["nb"]), quand])
            else:
                m = self._mesurer(v)
                vols.append([v["id"], self.lui["nom"], fourchette(m["total"]), fourchette(m["reels"]), quand])
        produite, evacuee = self.bilan_chaleur()

        def dire(cle, v):
            if isinstance(v, bool):
                return "oui" if v else "non"
            if cle in ("flanc", "reparer"):
                return S.MODULES[v] if v else "rien"
            if cle == "drones":
                return MISSIONS[v]["nom"]
            if cle == "piratage":
                return PIRATAGES[v]
            return "rentrés" if v == "rentres" else str(v)

        chance = {"missiles": c["missile"], "antimissiles": c["antimissile"], "laser": c["laser"]}
        reserve = {**{k: str(v) for k, v in self.stocks.items()}, "radiateurs": pct(self.radiateurs),
                   "drones": str(self.drones), "piratage": CYBERS[self.cyber]["nom"].lower()}
        ordres = [[LIBELLES[k], dire(k, self.ordres[k]), dire(k, avis["ordres"][k]) if avis else "",
                   reserve.get(k, ""), (pct(chance[k]) if niveau > 1 else "?") if k in chance else ""] for k in ORDRES]
        previsions = [["Chaleur", pct(self.chaleur), pct(clamp(self.chaleur + produite - evacuee)),
                       f"+{pct(produite)} produits, -{pct(evacuee)} évacués"],
                      ["Missiles au but", "", f"{prev['touches']}".replace(".", ",") if prev else "?",
                       "annoncé par l'IA" if prev else "pas d'IA : tapez « brut »"],
                      ["Impacts reçus", "", f"{prev['impacts']}".replace(".", ",") if prev else "?",
                       "annoncé par l'IA, pour ce pas" if prev else "à estimer vous-même"],
                      ["Intrusion chez vous", pct(self.intrusion), pct(clamp(self.intrusion + self.bilan_piratage()[1])),
                       "à 100 %, elle prend drones sortis et IA"]]
        if self.escorte:
            previsions.append(["Cargos à protéger", f"{self.cargos} sur {self.escorte}", "", f"visés par {pct(self.couverture)} des missiles non arrêtés"])
        noms = {"signal": ("Tir et détection", "com"), "pilotage": ("Esquive", "passerelle"),
                "technique": ("Réparations", "reacteur")}
        postes = []
        for comp, (tache, module) in noms.items():
            uid = self._poste(comp)
            if uid:
                postes.append([tache, self.p.nom(uid), pct(self.p.equipage[uid]["fatigue"]),
                               pct(self.p.efficacite(uid, comp)),
                               f"{S.MODULES[module]} {pct(self.p.modules[module])}" if comp != "technique" else ""])
        return [
            {"cle": "contacts", "titre": "Contact", "colonnes": ["Contact", "Distance", "Mouvement", "État", "Piraté"], "lignes": contacts},
            {"cle": "vols", "titre": "Missiles en vol", "colonnes": ["Salve", "Camp", "Objets", "Vrais", "Arrivée"], "lignes": vols},
            {"cle": "ordres", "titre": "Ordres", "colonnes": ["Ordre", "Vous", "L'IA propose", "Réserve", "Réussite"],
             "lignes": ordres, "cles": list(ORDRES)},
            {"cle": "modules", "titre": "Modules", "colonnes": ["Module", "État"],
             "lignes": [[nom, pct(self.p.modules[k])] for k, nom in S.MODULES.items()]},
            {"cle": "previsions", "titre": "Prévision", "colonnes": ["Mesure", "Maintenant", "Dans 2 min", "Détail"], "lignes": previsions},
            {"cle": "postes", "titre": "Postes", "colonnes": ["Tâche", "Qui", "Fatigue", "Efficacité", "Matériel"], "lignes": postes},
        ]

    def retour(self):
        """Ce que le combat laisse au vaisseau."""
        lignes = [f"{S.MODULES[k]} : {pct(v)} -> {pct(self.p.modules[k])}"
                  for k, v in self.depart["modules"].items() if v != self.p.modules[k]]
        lignes += [f"{self.p.nom(u)} : santé {pct(v)} -> {pct(self.p.equipage[u]['sante'])}"
                   for u, v in self.depart["sante"].items() if v != self.p.equipage[u]["sante"]]
        if self.ia == "faction":
            r = RAISON_FACTION
            lignes += ["Les prévisions de tir étaient gonflées. Auteur : " + r["auteur"] + ".",
                       f"Mobile : {r['mobile']}.", f"Occasion : {r['occasion']}.", f"Calcul : {r['calcul']}."]
        if self.drones < self.depart["drones"]:
            lignes.append(f"Drones : {self.depart['drones']} -> {self.drones}")
        return lignes or ["Aucun dégât."]


def executer_combat(c, mots):
    """Traite une commande déjà découpée et sans accents. Renvoie le texte à afficher."""
    if not mots or mots[0] in ("aide", "?"):
        return AIDE_COMBAT
    cle, valeur = mots[0], mots[1] if len(mots) > 1 else None
    debut = len(c.journal)
    if cle in ("fin", "f"):
        c.jouer()
    elif cle == "ia":
        c.accepter_ia()
        return "Ordres de l'IA recopiés. Tapez « fin » pour les jouer."
    elif cle == "brut":
        return c.calcul_equipage()
    elif cle == "appeler":
        c.appeler()
    elif cle == "rendre":
        c.rendre()
    else:
        if cle not in ORDRES:
            raise OrdreInvalide("Commande inconnue. Tapez « aide ».")
        if valeur is None:
            raise OrdreInvalide("Il manque la valeur. Exemple : missiles 6.")
        if cle in ("missiles", "antimissiles", "leurres"):
            if not (valeur.isascii() and valeur.isdecimal()):
                raise OrdreInvalide("Il faut un nombre entier.")
            valeur = int(valeur)
        elif cle in ("laser", "bouclier"):
            valeur = {"oui": True, "non": False}.get(valeur)
        elif cle in ("flanc", "reparer"):
            valeur = {"survie": "vie", "transmissions": "com", "rien": None}.get(valeur, valeur)
        c.ordonner(cle, valeur)
        return c.expliquer(cle)
    return "\n".join(f"T+{m} min  {texte}" for m, texte in c.journal[debut:])


def texte_combat(c):
    """Tableaux mis en forme pour le terminal."""
    avis = c.conseil()
    lignes = ["", f"COMBAT  T+{c.pas * MINUTES} min   {TECHNOS[c.techno]['nom']}   IA : {IAS[c.ia]['nom']}"]
    for t in c.tableaux():
        largeurs = [max([len(col)] + [len(l[i]) for l in t["lignes"]]) for i, col in enumerate(t["colonnes"])]
        lignes += ["", t["titre"].upper(), "  " + "  ".join(x.ljust(n) for x, n in zip(t["colonnes"], largeurs)).rstrip()]
        lignes += ["  " + "  ".join(x.ljust(n) for x, n in zip(l, largeurs)).rstrip() for l in t["lignes"]] or ["  (rien)"]
    if avis:
        lignes += ["", f"IA, sûre à {pct(avis['confiance'])} : « {avis['raison']} »"]
    return "\n".join(lignes)


def jouer_combat(combat, lire=input, ecrire=print, quittable=True):
    """Boucle du terminal. Un vrai combat ne se quitte pas : sans commande, l'équipage garde ses ordres."""
    from .interface import simplifier
    ecrire("EXERCICE DE COMBAT. Tapez « aide » pour les commandes." if quittable else "COMBAT. Ce n'est pas un exercice. Tapez « aide » pour les commandes.")
    ecrire(texte_combat(combat))
    while not combat.fin:
        try:
            mots = simplifier(lire("\n> ")).split()
        except (EOFError, KeyboardInterrupt):
            ecrire("\nCombat interrompu.")
            if quittable:
                return
            while not combat.fin:
                combat.jouer()
            break
        if mots and mots[0] in ("quitter", "q"):
            if quittable:
                return
            ecrire("On ne quitte pas un combat. « rendre » ou « appeler » peuvent y mettre fin.")
            continue
        try:
            ecrire(executer_combat(combat, mots))
        except OrdreInvalide as erreur:
            ecrire(f"Impossible : {erreur} Rien n'a changé.")
            continue
        if mots and mots[0] in ("fin", "f", "ia") and not combat.fin:
            ecrire(texte_combat(combat))
    ecrire("\nAU RETOUR\n  " + "\n  ".join(combat.retour()))
