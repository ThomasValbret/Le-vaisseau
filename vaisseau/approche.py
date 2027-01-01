"""Avant l'assaut : parler, puis s'approcher sous les canons d'une station.

Trois temps, chacun facultatif selon la place : une négociation, des drones que l'on combat à
distance (combat.py), puis des défenses fixes. Chacune ne couvre que son côté : on peut l'éviter,
encaisser, la faire taire, la prendre ou la détruire. Leur guerre électronique répond à la vôtre. Rien ici n'écrit dans la partie : voir
campagne.assaillir.
"""

from .combat import CYBERS
from .materiel import DEFENSES, MODELES, groupe, resiste
from .moteur import ECHELLE, OrdreInvalide, clamp, pct

COTES = ("nord", "est", "sud", "ouest")
AU = {"nord": "au nord", "est": "à l'est", "sud": "au sud", "ouest": "à l'ouest"}
DU = {"nord": "du nord", "est": "de l'est", "sud": "du sud", "ouest": "de l'ouest"}
PALIERS = ("à quai", "500 km", "5 000 km", "20 000 km", "50 000 km")
PORTEE = 3             # palier à partir duquel leurs brouilleurs et leurs pirates vous atteignent
TOUCHE = (0, 600, 420, 250, 150)  # chances d'un coup, sur mille, à chaque palier
MISSIONS_DRONES = ("eclairer", "frapper", "brouiller", "escorter")
SALVE = 4              # missiles par tir
DESEMPARE = 6          # impacts après lesquels le vaisseau ne peut plus s'amarrer
PATIENCE = 4           # minutes avant que la garnison ne se renforce ; puis un automate toutes les deux minutes
ECHANGES = 3
SILENCE = {"aucun": 0, "hacker": 450, "equipe_rouge": 750}

# --- Parler ---------------------------------------------------------------------------------------
METIERS_PAROLE = {"negociation": 60, "transmissions": 45}  # part de la compétence, en % ; 25 pour les autres
AUTORITE = {"officier": 150, "sous-officier": 100, "matelot": 50}
ARGUMENTS = {
    "promettre": "Promettre la vie sauve, et un témoin qui l'écrira",
    "prouver": "Montrer ce que vous savez de leurs réserves et de leurs renforts",
    "menacer": "Dire ce qui va suivre, sans hausser la voix",
}
# Ce qui fait bouger leur chef. indice : ce qu'un bon négociateur entend.
CARACTERES = {
    "peur": {"touche": "promettre", "heurte": "menacer", "indice": "Il parle de ses gens plus que de lui. Il a peur pour eux."},
    "calcul": {"touche": "prouver", "heurte": "promettre", "indice": "Il compte à voix haute. Il ne croit que les chiffres."},
    "orgueil": {"touche": "menacer", "heurte": "prouver", "indice": "Il veut avoir tenu tête à quelqu'un de sérieux."},
}


def parole(q):
    """Ce que vaut une personne à la radio, de 0 à 1000. La même règle pour le capitaine, un officier ou un négociateur."""
    from chantier import personnel
    metier = METIERS_PAROLE.get(q.get("specialite"), 25)
    return clamp(150 + AUTORITE.get(q.get("grade"), 50) + q["competence"] * metier // 100 + 5 * personnel.effet(q, "parole"))


def capitaine(d):
    return d.get("capitaine") or {"nom": "Le capitaine", "specialite": "navigation", "competence": 700, "grade": "officier"}


def voix(d):
    """{nom: fiche} de ceux qui peuvent parler : le capitaine et les valides."""
    jour, r = d.get("jour", 0), {}
    c = capitaine(d)
    r[c["nom"]] = c
    return r | {n: q for n, q in d["equipage"].items() if q.get("repos", 0) <= jour}


class Pourparlers:
    def __init__(self, d, force=0, graine="exercice", otages=False, *, reprise=None):
        """Trois échanges au plus. fin : « rendue », « canots » (les civils sortent) ou « rompus »."""
        self.d, self.force, self.graine, self.otages = d, force, graine, otages
        self.gens = voix(d)
        self.capitaine = capitaine(d)["nom"]
        self.caractere = list(CARACTERES)[self._de("caractere") % len(CARACTERES)]
        self.depart = 950 + 200 * force
        self.fin = None
        if reprise is not None:
            self.porte_parole, point = reprise
            self.refus, self.compris = point["refus"], point["compris"]
            self.dits = list(point["dits"])
            self.tours, self.journal = len(self.dits), [tuple(ligne) for ligne in point["journal"]]
            return
        poste = d.get("postes", {}).get("negociateur")
        self.porte_parole = poste if poste in self.gens else max(sorted(self.gens), key=lambda n: parole(self.gens[n]))
        self.refus = self.depart
        self.tours, self.journal, self.dits = 0, [], []
        self._noter("Leur chef répond. Il écoute, pour l'instant.")
        self._ecouter()

    def _de(self, *adresse):
        from chantier.histoire import tirage
        return tirage(self.graine, "parler", *adresse) % ECHELLE

    def _noter(self, texte):
        self.journal.append((self.tours, texte))

    def _ecouter(self):
        """Un bon négociateur entend à qui il parle."""
        self.compris = self._de("ecoute", self.porte_parole) < parole(self.gens[self.porte_parole])

    def designer(self, mot):
        from .interface import simplifier
        if self.fin or self.tours:
            raise OrdreInvalide("On ne change pas de voix au milieu d'une conversation.")
        trouves = [self.capitaine] if mot in ("capitaine", "moi") else [n for n in self.gens if simplifier(n).startswith(simplifier(mot))]
        if not mot or len(trouves) != 1:
            raise OrdreInvalide("Qui ? Donnez le début de son nom, ou « capitaine ».")
        self.porte_parole = trouves[0]
        self._ecouter()

    def dire(self, argument):
        if self.fin:
            raise OrdreInvalide("La conversation est terminée.")
        if argument not in ARGUMENTS:
            raise OrdreInvalide("Arguments : " + ", ".join(ARGUMENTS) + ".")
        self.tours += 1
        c, talent = CARACTERES[self.caractere], parole(self.gens[self.porte_parole])
        gain = talent * (100 if argument == c["touche"] else -30 if argument == c["heurte"] else 35) // 100
        gain = gain * (700 + self._de("poids", self.tours) * 6 // 10) // ECHELLE
        gain = gain // 2 if argument in self.dits else gain  # un argument répété s'use
        self.dits.append(argument)
        self.refus -= gain
        self._noter(f"{ARGUMENTS[argument]}. " + ("Un long silence. Vous avez touché juste." if argument == c["touche"] else "Le ton monte." if gain < 0 else "Il répond à côté."))
        if self.refus <= 0:
            self.fin = "rendue"
            self._noter("« J'éteins tout. Venez, et souvenez-vous de ce que vous avez dit. »")
        elif self.tours >= ECHANGES:
            self.rompre()

    def rompre(self):
        if self.fin:
            raise OrdreInvalide("La conversation est terminée.")
        if self.tours and self.refus * 2 <= self.depart:
            self.fin = "canots"
            self._noter("« Je ne me rends pas. Mais je mets les " + ("otages" if self.otages else "familles") + " dans les canots, si vous ne tirez pas dessus. »")
        else:
            self.fin = "rompus"
            self._noter("Il coupe." + (" Pendant que vous parliez, ils se sont préparés." if self.tours else ""))


# --- S'approcher -------------------------------------------------------------------------------------
class Approche:
    def __init__(self, d, force=0, graine="exercice", cyber="aucun", missiles=12, tourelles=0, effets=None, otages=False, antimissiles=12, drones=0, place=None):
        """fin : « amarre », « desempare » ou « renonce ». place : la station réelle, voir societe.habitats.defense ; sans elle, on en tire une au sort."""
        self.graine, self.cyber, self.missiles, self.otages, self.force = graine, cyber, missiles, otages, force
        self.antimissiles, self.drones, self.d = antimissiles, drones, d
        self.profil = groupe(d, drones)
        effets = effets or {}
        n = min(4, force if otages else force + 1)
        depart = self._de("cotes") % 4
        self.defenses, self.ecran, self.leurres = {}, 0, 0
        if place:
            self._fortifier(place, depart)
        for i in range(0 if place else n):  # d'abord face à face, puis les flancs
            choix = ("canon", "missiles") if i == 0 else ("laser", "mines", "canon", "missiles", "brouilleur")
            genre = choix[self._de("genre", i) % len(choix)]
            # Une IA vise mieux et se pirate ; des servants visent moins bien, et personne ne les pirate.
            self.defenses[COTES[(depart + i * 2 + i // 2) % 4]] = {"genre": genre, "etat": DEFENSES[genre]["etat"], "ia": genre != "mines" and self._de("ia", i) < 400 + 150 * force}
        self.protection = 100 + (place["protection"] if place else 130 * force)  # ce que vaut leur chiffrement
        pilotes = [q["competence"] for q in d["equipage"].values() if q["specialite"] == "navigation" and q.get("repos", 0) <= d.get("jour", 0)]
        # Tourelles, capteurs et pilote font manquer une part des tirs ; jamais tous.
        self.parade = min(600, max(pilotes, default=150) * 3 // 10 + 60 * tourelles + 4 * max(0, effets.get("capteurs", 0)))
        self.chiffrement = max(400, 1000 + 10 * (effets.get("chiffrement", 0) + effets.get("piratage", 0)))
        self.cote = COTES[depart]  # on arrive droit sur une défense : c'est pour cela qu'elle est là
        self.palier, self.minute = len(PALIERS) - 1, 0
        self.vues, self.muettes, self.images = {self.cote}, {}, set()  # images : côtés que leur guerre électronique vous montre vides
        self.impacts, self.civils, self.fin, self.journal = 0, 0, None, []
        self.escorte = False
        self._noter(f"{place['nom'] if place else 'La station'} grandit. {AU[self.cote].capitalize()}, {self._decrire(self.cote)}." + (f" Elle a aussi {', '.join(self.moyens)}." if self.moyens else ""))

    def _fortifier(self, place, depart):
        """Répartit sur les quatre côtés ce que cette station possède vraiment. Ce qui ne tient pas sur un côté renforce les autres."""
        d = {x["genre"]: x["nombre"] for x in place["defenses"]}
        rangs = [g for i in range(max(d.values(), default=0)) for g in ("canon", "missiles", "laser", "mines", "brouilleur") if d.get(g, 0) > i]
        for i, genre in enumerate(rangs):
            memes = [x for x in self.defenses.values() if x["genre"] == genre]
            if i < 4:
                self.defenses[COTES[(depart + i * 2 + i // 2) % 4]] = {"genre": genre, "etat": DEFENSES[genre]["etat"], "ia": genre != "mines" and d.get("garde_ia", 0) > 0, "unites": 1}
            elif memes:
                x = min(memes, key=lambda x: x["etat"])
                x["etat"] += 1
                x["unites"] += 1
        murs = [x for x in self.defenses.values() if x["genre"] != "mines"]
        for x in murs:
            x["etat"] += d.get("bouclier", 0)
        for x in murs[:d.get("blindage", 0)]:
            x["etat"] += 1
        for x in self.defenses.values():  # mal entretenue, une batterie lâche plus tôt
            x["etat"] = max(1, min(5, x["etat"]) - (x["etat"] > 1 and any(y["etat"] < 50 for y in place["defenses"])))
        self.ecran, self.leurres = min(700, 200 * d.get("antimissile", 0)), min(500, 150 * d.get("leurre", 0))
        self.moyens = [t for g, t in (("antimissile", "des antimissiles"), ("leurre", "des leurres"), ("bouclier", "un bouclier")) if d.get(g)]

    def _de(self, *adresse):
        from chantier.histoire import tirage
        return tirage(self.graine, "approche", *adresse) % ECHELLE

    def _noter(self, texte):
        self.journal.append((self.minute, texte))

    def _verifier(self):
        if self.fin:
            raise OrdreInvalide("L'approche est terminée.")

    def _decrire(self, cote):
        if cote not in self.actives():
            return "rien ne vous vise"
        x = self.defenses[cote]
        return DEFENSES[x["genre"]]["texte"] + ("" if x["genre"] == "mines" else ". Une IA la dirige" if x["ia"] else ". Des gens la servent")

    @property
    def alerte(self):
        """Automates de plus à l'intérieur, pour chaque deux minutes passées à tourner autour."""
        return max(0, self.minute - PATIENCE + 1) // 2

    def actives(self):
        return {c for c, x in self.defenses.items() if x["etat"] > 0}

    def brouilleur(self):
        """Un brouilleur vivant et qui n'est pas aveuglé soutient toute la station."""
        return any(self.defenses[c]["genre"] == "brouilleur" and c not in self.muettes for c in self.actives())

    def _cible(self):
        if self.cote not in self.actives():
            raise OrdreInvalide("Aucune défense de ce côté.")
        return self.defenses[self.cote]

    def _entamer(self, coups, avec):
        x = self._cible()
        x["etat"] -= coups
        nom = DEFENSES[x["genre"]]["nom"]
        if x["etat"] > 0:
            self._noter(f"{avec} : {coups} coup(s) au but. La défense tient encore ({nom}).")
            return
        morts = 0 if self.otages or x["genre"] == "mines" else self._de("debris", self.cote) % 4
        self.civils += morts
        self._noter(f"{avec} : {coups} coup(s) au but. Plus rien ne vous vise {AU[self.cote]}." + (f" Une cloison a cédé derrière : {morts} mort(s) chez les civils." if morts else ""))

    # --- Bouger -----------------------------------------------------------------------
    def tourner(self, cote):
        self._verifier()
        if cote not in COTES:
            raise OrdreInvalide("Côtés : " + ", ".join(COTES) + ".")
        ecart = (COTES.index(cote) - COTES.index(self.cote)) % 4
        if not ecart:
            raise OrdreInvalide("Vous y êtes déjà.")
        for pas in ((1, 1) if ecart == 2 else (1,) if ecart == 1 else (-1,)):  # l'autre face demande de passer par un flanc
            self.cote = COTES[(COTES.index(self.cote) + pas) % 4]
            trompe = self.cote in self.images
            self.images.discard(self.cote)
            self.vues.add(self.cote)
            self._noter(f"Vous passez {AU[self.cote]} : " + ("vos capteurs mentaient, " if trompe else "") + self._decrire(self.cote) + ".")
            self._minute(bouge=True)
            if self.fin:
                return

    def avancer(self):
        self._verifier()
        if self.palier == 1:
            raise OrdreInvalide("Vous êtes au contact : « amarrer ».")
        self.palier -= 1
        self._noter(f"Distance : {PALIERS[self.palier]}.")
        self._minute(bouge=True)

    # --- Frapper -----------------------------------------------------------------------
    def tirer(self):
        self._verifier()
        x = self._cible()
        if self.missiles < SALVE:
            raise OrdreInvalide(f"Il faut {SALVE} missiles, il en reste {self.missiles}.")
        self.missiles -= SALVE
        chance = 180 * (len(PALIERS) - self.palier)  # de loin, ses antimissiles ont le temps
        chance = chance * (ECHELLE - DEFENSES[x["genre"]]["tient"]["missile"]) // ECHELLE * (600 if self.brouilleur() else 1000) // ECHELLE
        chance = chance * (ECHELLE - self.ecran) // ECHELLE * (ECHELLE - self.leurres) // ECHELLE
        self._entamer(sum(self._de("salve", self.minute, i) < chance for i in range(SALVE)), f"{SALVE} missiles")
        self._minute()

    # --- Drones -------------------------------------------------------------------------
    def armer(self, modele):
        """Choisir ce que portent les drones, avant de les lancer."""
        self._verifier()
        if self.d.get("drones"):
            raise OrdreInvalide("Vos drones sont assemblés : ils partent comme ils sont.")
        if not self.drones or self.lances:
            raise OrdreInvalide("Vos drones sont déjà dehors." if self.lances else "Vous n'avez pas de drones.")
        if modele not in MODELES:
            raise OrdreInvalide("Modèles : " + ", ".join(MODELES) + ".")
        self.profil = groupe(self.d, self.drones, modele)

    lances, moyens = False, ()

    def envoyer(self, mission):
        """Une mission de drones, pour une minute ; l'escorte dure jusqu'au prochain ordre."""
        self._verifier()
        if mission not in MISSIONS_DRONES:
            raise OrdreInvalide("Missions : " + ", ".join(MISSIONS_DRONES) + ".")
        if not self.drones:
            raise OrdreInvalide("Vous n'avez pas de drones.")
        x = self._cible() if mission in ("frapper", "brouiller") else None
        self.lances, self.escorte, p = True, mission == "escorter", self.profil
        if mission == "eclairer":
            trouves = [c for c in COTES if c not in self.vues or c in self.images]
            vus = [c for c in trouves if self._de("eclaire", self.minute, c) < 400 + p["detection"] // 2 - 250 * self.brouilleur()]
            self.vues |= set(vus)
            self.images -= set(vus)
            self._noter("Vos drones font le tour. " + (" ".join(f"{AU[c].capitalize()}, {self._decrire(c)}." for c in vus) or "Ils ne ramènent que du bruit."))
            self._perdre(1000 - p["discretion"], 120)
        elif mission == "frapper":
            passe = p["attaque"] * (ECHELLE - resiste(x["genre"], p["genres"])) // ECHELLE * (1000, 1000, 1000, 700, 450)[self.palier] // ECHELLE * (ECHELLE - self.leurres) // ECHELLE  # de loin, on les voit venir
            self._entamer(sum(self._de("frappe", self.minute, i) < passe for i in range(self.drones)), "Vos drones")
            self._perdre(1500 - (p["esquive"] + p["blindage"]) // 2, 250)
        elif mission == "brouiller":
            if x["genre"] == "mines":
                raise OrdreInvalide("Les mines n'écoutent personne.")
            if self._de("brouille", self.minute) < min(900, p["brouillage"] * (2 + self.drones) // 4 - self.protection // 2):
                self.muettes[self.cote] = 3
                self._noter(f"Vos drones couvrent la défense {DU[self.cote]} de bruit, pour deux minutes.")
            else:
                self._noter("Elle change de fréquence plus vite que vos drones.")
            self._perdre(1000 - p["protection"], 120)
        else:
            self._noter("Vos drones se placent devant la coque.")
        self._minute()

    def _perdre(self, facteur, base):
        n = sum(self._de("perdu", self.minute, i) < base * max(200, facteur) // ECHELLE for i in range(self.drones))
        self.drones -= n
        if n:
            self._noter(f"{n} drone(s) perdu(s), il en reste {self.drones}.")

    # --- Guerre électronique ------------------------------------------------------------------
    def _force(self):
        if not SILENCE[self.cyber]:
            raise OrdreInvalide("Il faut un hacker à bord.")
        return max(100, SILENCE[self.cyber] * self.chiffrement // ECHELLE - self.protection // 2) * (600 if self.brouilleur() and self.defenses.get(self.cote, {}).get("genre") != "brouilleur" else 1000) // ECHELLE

    def brouiller(self):
        self._verifier()
        force, x = self._force(), self._cible()
        if x["genre"] == "mines":
            raise OrdreInvalide("Les mines n'écoutent personne.")
        if self._de("silence", self.minute) < force:
            self.muettes[self.cote] = 3
            self._noter(f"Votre hacker aveugle la défense {DU[self.cote]}, pour deux minutes.")
        else:
            self._noter("Votre hacker cherche encore la bonne fréquence.")
        self._minute()

    def pirater(self):
        """Prendre pour de bon une défense que dirige une IA."""
        self._verifier()
        force, x = self._force(), self._cible()
        if not x["ia"]:
            raise OrdreInvalide("Les mines n'écoutent personne." if x["genre"] == "mines" else "Des gens la servent à la main : il n'y a rien à pirater.")
        if self._de("pirate", self.minute) < force * 7 // 10:
            x["etat"] = 0
            autre = next((c for c in COTES if c in self.actives()), None)
            self._noter(f"La défense {DU[self.cote]} vous obéit." + (f" Elle se tourne vers celle {DU[autre]}." if autre else ""))
            if autre:
                self.vues.add(autre)
                self.images.discard(autre)
                self.defenses[autre]["etat"] -= 1
        else:
            self._noter("Son IA vous rejette, et prévient les autres.")
        self._minute()

    def _riposte_electronique(self):
        """Eux aussi savent mentir à vos capteurs et parler à vos drones. Un hacker, un bon chiffrement et des drones protégés y résistent."""
        if self.palier > PORTEE or not self.actives():
            return
        force = (100 + 100 * self.force + 200 * self.brouilleur()) * (ECHELLE - SILENCE[self.cyber] * 8 // 10) // self.chiffrement
        if self._de("intrusion", self.minute) >= force:
            return
        if self.lances and self.drones and self._de("liaison", self.minute) > self.profil["protection"]:
            self.drones -= 1
            self._noter(f"Un de vos drones ne répond plus, puis se retourne vers vous. Il en reste {self.drones}.")
            return
        caches = [c for c in sorted(self.actives()) if c not in self.vues]
        if caches:
            c = caches[self._de("image", self.minute) % len(caches)]
            self.images.add(c)
            self._noter(f"Vos capteurs montrent {AU[c]} un côté libre.")

    def amarrer(self):
        self._verifier()
        if self.palier != 1:
            raise OrdreInvalide(f"Trop loin : {PALIERS[self.palier]}. Il faut être à {PALIERS[1]}.")
        self.palier = 0
        self.fin = "amarre"
        self._noter("Le sas mord. Vos équipes attendent la lumière verte.")

    def renoncer(self):
        self._verifier()
        self.fin = "renonce"
        self._noter("Vous virez de bord. La station vous regarde partir.")

    # --- Une minute ---------------------------------------------------------------------------------
    def _minute(self, bouge=False):
        self.minute += 1
        if self.cote in self.actives() and self.cote not in self.muettes:
            self._subir(self.defenses[self.cote], bouge)
        self._riposte_electronique()
        self.muettes = {c: n - 1 for c, n in self.muettes.items() if n > 1}
        if self.impacts >= DESEMPARE:
            self.fin = "desempare"
            self._noter("Le vaisseau ne répond plus assez pour s'amarrer. Vous dérivez hors de portée.")

    def _subir(self, x, bouge):
        r = DEFENSES[x["genre"]]
        if self.palier > r["portee"] or not r["tirs"] or x["genre"] == "mines" and not bouge:
            return
        chance = TOUCHE[self.palier] * r["touche"] // ECHELLE * (ECHELLE - self.parade * r["esquive"] // ECHELLE) // ECHELLE
        chance = chance * (1100 if x["ia"] else 900) // ECHELLE * (1150 if self.brouilleur() else 1000) // ECHELLE
        coups = sum(self._de("batterie", self.minute, i) < min(900, chance) for i in range(r["tirs"]))
        arretes = 0
        if r["genre"] in ("missile", "essaim"):
            for i in range(min(coups, self.antimissiles // 2)):  # deux antimissiles par missile
                self.antimissiles -= 2
                arretes += self._de("anti", self.minute, i) < 600
        if self.escorte and r["genre"] != "faisceau":  # on n'arrête pas de la lumière
            arretes += sum(self._de("escorte", self.minute, i) < self.profil["interception"] // 2 for i in range(min(coups - arretes, self.drones)))
            self._perdre(1500 - (self.profil["esquive"] + self.profil["blindage"]) // 2, 150)
        coups -= arretes
        self.impacts += coups * r["degats"]
        self._noter(f"{AU[self.cote].capitalize()}, {r['nom']} : " + (f"{coups} impact(s)" if coups else "aucun impact") + (f", {arretes} arrêté(s)." if arretes else "."))


# --- Terminal ---------------------------------------------------------------------------------------------
AIDE_PAROLE = """AVANT DE TIRER, PARLER
  voix Tomas           choisir qui parle : « capitaine », un officier, ou un négociateur
  promettre            """ + ARGUMENTS["promettre"].lower() + """
  prouver              """ + ARGUMENTS["prouver"].lower() + """
  menacer              """ + ARGUMENTS["menacer"].lower() + """
  rompre               cesser de parler
Trois échanges au plus. Un argument touche leur chef, un autre le heurte ; un bon négociateur l'entend."""
AIDE_APPROCHE = f"""L'APPROCHE (une action par minute)
  avancer              se rapprocher d'un palier
  tourner est          passer d'un côté à l'autre : nord, est, sud, ouest
  tirer                {SALVE} missiles sur la défense de ce côté
  amarrer              à {PALIERS[1]}, passer à l'assaut
  renoncer             virer de bord
GUERRE ÉLECTRONIQUE, avec un hacker
  brouiller            aveugler deux minutes la défense de ce côté
  pirater              la prendre pour de bon, si une IA la dirige
DRONES
  armer frappe         avant de les lancer : {', '.join(MODELES)}
  drones eclairer      voir les autres côtés ; ou « frapper », « brouiller », « escorter »
Une défense ne couvre que son côté. Au-delà de {PATIENCE} minutes, la garnison se renforce.
Vos capteurs peuvent mentir : un côté « libre ? » n'a pas été vu de vos yeux."""


def texte_parole(p):
    q = p.gens[p.porte_parole]
    entendu = CARACTERES[p.caractere]["indice"] if p.compris else "Vous n'arrivez pas à le lire."
    return "\n".join(["", f"POURPARLERS  échange {p.tours} sur {ECHANGES}   voix : {p.porte_parole}{', capitaine' if p.porte_parole == p.capitaine != 'Le capitaine' else ''}, {pct(parole(q))}   refus : {pct(max(0, p.refus))}", f"  {entendu}",
                      *(f"  {k:10} {t}" for k, t in ARGUMENTS.items())])


def texte_approche(a):
    def etat(c):
        if c not in a.vues:
            return "libre ?" if c in a.images else "?"
        if c not in a.actives():
            return "hors service" if c in a.defenses else "libre"
        x = a.defenses[c]
        return DEFENSES[x["genre"]]["nom"] + (" muet" if c in a.muettes else "") + ("" if x["genre"] == "mines" else ", IA" if x["ia"] else ", servi à la main")
    e = {c: ("> " if c == a.cote else "") + etat(c) for c in COTES}
    return "\n".join(["", f"APPROCHE  minute {a.minute}   distance : {PALIERS[a.palier]}   impacts : {a.impacts} sur {DESEMPARE}   missiles : {a.missiles}   antimissiles : {a.antimissiles}   {CYBERS[a.cyber]['nom'].lower()} contre leurs machines", "",
                      f"{'':34}NORD {e['nord']}", "", f"  OUEST {e['ouest']:32}[ station ]   EST {e['est']}", "", f"{'':34}SUD {e['sud']}", "",
                      *([f"  Drones : {a.drones}, {a.profil['nom'].lower()}{', en escorte' if a.escorte else ''}."] if a.drones else []),
                      "  « > » : vous êtes de ce côté." + (f" Garnison renforcée : {a.alerte} automate(s) de plus." if a.alerte else "")])


def _boucle(x, titre, montrer, executer, silence, lire, ecrire):
    from .interface import simplifier
    if hasattr(lire, "scene"):
        lire.scene(x)
    ecrire(f"{titre}. Tapez « aide » pour les commandes.\n" + "\n".join(t for _, t in x.journal))
    while not x.fin:
        ecrire(montrer(x))
        while True:
            try:
                mots = simplifier(lire("\n> ")).split()
            except (EOFError, KeyboardInterrupt):
                mots = [silence]
            debut = len(x.journal)
            try:
                ecrire(executer(x, mots) or "\n".join(t for _, t in x.journal[debut:]))
            except OrdreInvalide as erreur:
                ecrire(f"Impossible : {erreur} Rien n'a changé.")
                continue
            break
    return x


def executer_parole(p, mots):
    if not mots or mots[0] in ("aide", "?"):
        return AIDE_PAROLE
    if mots[0] == "voix":
        p.designer(" ".join(mots[1:]))
        return f"{p.porte_parole} prend la radio."
    if mots[0] == "rompre":
        return p.rompre()
    return p.dire(mots[0])


def executer_approche(a, mots):
    if not mots or mots[0] in ("aide", "?"):
        return AIDE_APPROCHE
    if mots[0] == "tourner":
        return a.tourner(mots[1] if len(mots) > 1 else "")
    if mots[0] == "drones":
        return a.envoyer(mots[1] if len(mots) > 1 else "")
    if mots[0] == "armer":
        a.armer(mots[1] if len(mots) > 1 else "")
        return f"Vos drones partent armés : {a.profil['nom'].lower()}."
    actions = {"pirater": a.pirater, "avancer": a.avancer, "tirer": a.tirer, "brouiller": a.brouiller, "amarrer": a.amarrer, "renoncer": a.renoncer}
    if mots[0] not in actions:
        raise OrdreInvalide("Commande inconnue. Tapez « aide ».")
    return actions[mots[0]]()


def parlementer(p, lire=input, ecrire=print):
    return _boucle(p, "POURPARLERS", texte_parole, executer_parole, "rompre", lire, ecrire)


def approcher(a, lire=input, ecrire=print):
    return _boucle(a, "APPROCHE", texte_approche, executer_approche, "renoncer", lire, ecrire)
