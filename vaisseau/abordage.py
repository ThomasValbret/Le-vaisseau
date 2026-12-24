"""L'abordage : des automates entrent dans le vaisseau en tuiles, l'équipage les arrête ou non.

On joue par pas d'une minute, compartiment par compartiment. Le plan vient du chantier : ses
portes, ses sas, ses parois. Les assaillants sont presque tous des machines. Ils savent ce que l'on
porte, et leur but décide de ce qu'ils font une fois sur place. Toutes les valeurs sont des
conventions de jeu. Rien ici n'écrit dans la partie : voir campagne.appliquer_abordage.
"""

from collections import deque

from .combat import CYBERS
from .moteur import ECHELLE, OrdreInvalide, clamp, pct
from .sauvegarde import EN_MARCHE

DUREE = 14             # minutes avant que leur navette ne puisse plus rentrer
EQUIPES, PAR_EQUIPE = 6, 5  # armes et scaphandres du bord
PV = 2                 # coups pour arrêter un automate
TIR_AUTOMATE = 300
ABRI = 600             # part de leurs chances contre une équipe retranchée
DECOUPE = 2            # minutes pour ouvrir une porte verrouillée
BROUILLAGE = {"aucun": 0, "hacker": 550, "equipe_rouge": 800}
ARMES = {"securite": 1000, "armement": 800}  # part de la compétence utile au combat ; un tiers pour les autres
VOISINS = ((1, 0), (-1, 0), (0, 1), (0, -1))

# tenir : minutes seuls sur place pour réussir. sort : ce que devient la dépêche.
BUTS = {
    "detruire": {"nom": "détruire la dépêche", "tenir": 1, "sort": "detruite", "fin": "Ils brûlent la dépêche sur place, et se laissent éteindre."},
    "voler": {"nom": "voler la dépêche", "tenir": 2, "sort": "volee", "fin": "Ils emportent la dépêche. Le sas claque derrière eux."},
    "changer": {"nom": "atteindre la dépêche", "tenir": 3, "sort": "changee", "fin": "Ils repartent sans rien emporter. C'est ce qui devrait vous inquiéter."},
    "prendre": {"nom": "prendre la passerelle", "tenir": 3, "sort": None, "fin": "Ils tiennent la passerelle. Le vaisseau est à eux, le temps de vider la soute."},
}
AIDE = """COMMANDES D'ABORDAGE (un pas : une minute)
  A 3                  l'équipe A va au compartiment 3, un compartiment par minute
  porter A             l'équipe A prend la dépêche avec elle
  verrouiller 3        ferme les portes de 3 : deux minutes de découpe pour eux
  ouvrir 3             les rouvre
  brouiller 3          votre hacker fige les automates du compartiment 3
  detruire             brûler vous-même la dépêche
  rendre               cesser le combat
  fin                  jouer une minute
Le poste central ne fait qu'une chose par minute : verrouiller, ouvrir ou brouiller.
Vos équipes passent les portes verrouillées. Une équipe qui n'a pas bougé est à l'abri."""


class Abordage:
    def __init__(self, d, but="voler", force=0, graine="exercice", cyber="aucun", personne=False):
        """d : Carriere.exporter(). force : 0 à 3. cyber : comme en combat. personne : on protège quelqu'un, pas un pli."""
        self.personne = personne
        if but not in BUTS:
            raise OrdreInvalide("But inconnu. Choix : " + ", ".join(BUTS) + ".")
        self.but, self.force, self.graine, self.cyber = but, force, graine, cyber
        self._lire_plan(d["vaisseau"])
        self._former(d)
        self.depeche = None if but == "prendre" else self._piece("archive", "pilotage")
        self.porteur = None
        self.commandement = self._piece("pilotage")
        self.pas, self.tenue, self.fin, self.sort, self.lue = 0, 0, None, None, False
        self.central = None            # ordre du poste central pour cette minute
        self.verrous, self.ouvertes = set(), set()  # portes ; ouvertes : découpées, pour les dégâts
        self.percees = []              # tuiles de coque découpées
        self.journal = []
        self._debarquer()

    def _de(self, *adresse):
        from chantier.histoire import tirage
        return tirage(self.graine, "abordage", *adresse) % ECHELLE

    # --- Le plan ------------------------------------------------------------------
    def _lire_plan(self, v):
        self.plan = v
        self.types, ou = {}, {}
        for t in v["tuiles"]:
            c = t["x"], t["y"]
            if t["compartiment"] is not None:
                ou[c] = t["compartiment"]
            self.types.setdefault(c, {})[t["couche"]] = t
        noms, vus = {}, {}
        for k in v["compartiments"]:
            vus[k["nom"]] = vus.get(k["nom"], 0) + 1
            noms[k["cle"]] = k["nom"] + (f" {vus[k['nom']]}" if vus[k["nom"]] > 1 else "")
        self.noms = {k: n for k, n in noms.items() if k in ou.values()}
        self.ou = ou
        self.portes, self.sas = {}, []
        self.coques = {k: [] for k in self.noms}  # tuiles de coque qui bordent un compartiment
        for c, t in self.types.items():
            s = t.get("structure")
            if not s:
                continue
            autour = sorted({ou[x] for dx, dy in VOISINS if (x := (c[0] + dx, c[1] + dy)) in ou})
            if s["type"] == "porte" and len(autour) == 2:
                self.portes[c] = tuple(autour)
            elif s["type"] == "sas" and autour:
                self.sas.append((c, autour[0]))
            elif s["type"] == "coque" and len(autour) == 1:
                self.coques[autour[0]].append(c)
        self.portes_en_marche = any(t["type"] == "transmissions" and t["etat"] >= EN_MARCHE for t in v["tuiles"])

    def _piece(self, *types):
        for type_ in types:
            for t in self.plan["tuiles"]:
                if t["type"] == type_ and t["compartiment"] is not None:
                    return t["compartiment"]
        return min(self.noms)

    def voisins(self, lieu):
        """{compartiment voisin: [portes]}"""
        r = {}
        for c, (a, b) in self.portes.items():
            if lieu in (a, b):
                r.setdefault(b if lieu == a else a, []).append(c)
        return r

    def chemin(self, de, vers, prix=lambda portes: 1):
        """Compartiments à traverser, sans le départ, ou None. prix : minutes pour passer."""
        cout, avant, file = {de: 0}, {}, deque([de])
        while file:
            a = file.popleft()
            for b, portes in sorted(self.voisins(a).items()):
                n = cout[a] + prix(portes)
                if n < cout.get(b, 999):
                    cout[b], avant[b] = n, a
                    file.append(b)
        if vers not in cout:
            return None
        route = []
        while vers != de:
            route.append(vers)
            vers = avant[vers]
        return route[::-1]

    # --- Les gens et les machines ------------------------------------------------------
    def _former(self, d):
        jour, fatigue = d.get("jour", 0), d.get("vie", {}).get("fatigue", 20)
        self.gens = {}
        for nom, q in d["equipage"].items():
            if q.get("repos", 0) > jour:
                continue
            utile = q["competence"] * ARMES.get(q["specialite"], 333) // ECHELLE
            self.gens[nom] = {"tir": (300 + utile * 45 // 100) * (200 - fatigue) // 200, "sante": ECHELLE}
        rang = sorted(self.gens, key=lambda n: (-self.gens[n]["tir"], n))
        n = max(1, min(EQUIPES, (len(rang) + 1) // 3))
        rang = rang[:n * PAR_EQUIPE]
        # Une équipe auprès de ce que l'on défend, une au sas, une à la passerelle ; les autres se lèvent.
        self.equipes = {"ABCDEF"[i]: {"gens": rang[i::n], "bouge": False, "but": None} for i in range(n)}
        cible = self._piece("pilotage") if self.but == "prendre" else self._piece("archive", "pilotage")
        entrees = [l for _, l in self.sas] or [cible]
        dortoir = self._piece("couchette", "dortoir")
        places = [cible, entrees[0], self._piece("pilotage"), dortoir, dortoir, dortoir]
        for e, lieu in zip(self.equipes.values(), places):
            e["lieu"] = lieu

    def debout(self, equipe):
        return [n for n in self.equipes[equipe]["gens"] if self.gens[n]["sante"] > 400]

    def _debarquer(self):
        n = 4 + 2 * self.force + sum(len(e["gens"]) for e in self.equipes.values()) // 4  # ils savent qui les attend
        entrees = [(c, l) for c, l in self.sas]
        murs = [(c, l) for l in sorted(self.coques) for c in self.coques[l]]
        self.groupes = []
        if not entrees or self.force >= 2 and murs:
            self.percees.append(murs[self._de("percee") % len(murs)])
        if entrees:
            entrees = [entrees[self._de("sas") % len(entrees)]]
        entrees += self.percees
        for i, (_, lieu) in enumerate(entrees):
            k = n // len(entrees) + (i < n % len(entrees))
            self.groupes.append({"id": i + 1, "lieu": lieu, "pv": [PV] * k, "coupe": 0, "fige": False})
        self._noter(f"{n} automates s'amarrent. " + " ".join(f"Entrée par {self.nom(l)}." for _, l in entrees)
                    + (" Une paroi de coque est découpée." if self.percees else ""))

    def intrus(self, lieu=None):
        return sum(len(g["pv"]) for g in self.groupes if lieu in (None, g["lieu"]))

    def nom(self, lieu):
        return f"{self.noms[lieu]} ({lieu + 1})"

    def cible(self):
        """Là où ils vont. Le sceau de la dépêche émet : la déplacer ne la cache pas."""
        if self.but == "prendre":
            return self.commandement
        return self.equipes[self.porteur]["lieu"] if self.porteur else self.depeche

    def vus(self, lieu):
        """Automates connus ici ; None si personne ne peut le dire."""
        if self.portes_en_marche:
            return self.intrus(lieu)
        proches = {lieu, *self.voisins(lieu)}
        return self.intrus(lieu) if any(e["lieu"] in proches and self.debout(k) for k, e in self.equipes.items()) else None

    # --- Ordres ------------------------------------------------------------------------
    def _verifier(self):
        if self.fin:
            raise OrdreInvalide("L'abordage est terminé.")

    def lieu(self, mot):
        if mot.isdecimal() and int(mot) - 1 in self.noms:
            return int(mot) - 1
        from .interface import simplifier
        trouves = [k for k, n in self.noms.items() if simplifier(n).startswith(mot)]
        if mot and trouves:
            return trouves[0]
        raise OrdreInvalide(f"Compartiment inconnu : de 1 à {max(self.noms) + 1}.")

    def envoyer(self, equipe, lieu):
        self._verifier()
        if equipe not in self.equipes:
            raise OrdreInvalide("Équipes : " + ", ".join(self.equipes) + ".")
        if not self.debout(equipe):
            raise OrdreInvalide(f"L'équipe {equipe} n'a plus personne debout.")
        e = self.equipes[equipe]
        if self.chemin(e["lieu"], lieu) is None:
            raise OrdreInvalide("Aucune porte n'y mène.")
        e["but"] = lieu if lieu != e["lieu"] else None

    def porter(self, equipe):
        self._verifier()
        if self.but == "prendre":
            raise OrdreInvalide("Vous ne portez pas de dépêche.")
        if equipe not in self.equipes or not self.debout(equipe):
            raise OrdreInvalide("Cette équipe ne peut rien porter.")
        if self.equipes[equipe]["lieu"] != self.cible():
            raise OrdreInvalide(f"La dépêche est ailleurs : {self.nom(self.cible())}.")
        self.porteur = equipe

    def ordre_central(self, action, lieu):
        self._verifier()
        if action == "brouiller":
            if not BROUILLAGE[self.cyber]:
                raise OrdreInvalide("Il faut un hacker à bord.")
        elif not self.portes_en_marche:
            raise OrdreInvalide("Les transmissions sont en panne : les portes n'obéissent plus.")
        elif not self.voisins(lieu):
            raise OrdreInvalide("Ce compartiment n'a pas de porte.")
        self.central = action, lieu

    def bruler(self):
        self._verifier()
        if self.but == "prendre" or self.personne:
            raise OrdreInvalide("Vous ne portez pas de dépêche.")
        if not any(e["lieu"] == self.cible() and self.debout(k) for k, e in self.equipes.items()):
            raise OrdreInvalide("Personne n'est auprès de la dépêche.")
        self._finir("brulee", "Vous brûlez la dépêche. Les automates s'arrêtent, puis reculent vers le sas.", "detruite")

    def rendre(self):
        self._verifier()
        self._finir("reddition", "Vous cessez le combat. " + BUTS[self.but]["fin"], BUTS[self.but]["sort"])

    # --- Une minute ----------------------------------------------------------------------
    def _noter(self, texte):
        self.journal.append((self.pas, self.dire(texte)))

    def dire(self, texte):
        return texte.replace("la dépêche", "la personne protégée").replace("La dépêche", "La personne protégée") if self.personne else texte

    def _finir(self, issue, texte, sort=None):
        self.fin = issue
        self.sort = sort if self.but != "prendre" else None
        self._noter(texte)

    def jouer(self):
        self._verifier()
        self.pas += 1
        for g in self.groupes:
            g["fige"] = False
        if self.central:
            action, lieu = self.central
            portes = {c for c, k in self.portes.items() if lieu in k} - self.ouvertes
            if action == "verrouiller":
                self.verrous |= portes
                self._noter(f"Portes verrouillées : {self.nom(lieu)}.")
            elif action == "ouvrir":
                self.verrous -= portes
                self._noter(f"Portes rouvertes : {self.nom(lieu)}.")
            else:
                for g in self.groupes:
                    if g["lieu"] == lieu and g["pv"]:
                        g["fige"] = self._de("brouille", self.pas, g["id"]) < BROUILLAGE[self.cyber]
                        self._noter(f"Brouillage : les automates de {self.nom(lieu)} " + ("se figent." if g["fige"] else "changent de canal."))
            self.central = None
        for k, e in self.equipes.items():
            e["bouge"] = False
            if e["but"] is not None and self.debout(k):
                e["lieu"], e["bouge"] = self.chemin(e["lieu"], e["but"])[0], True
                if e["lieu"] == e["but"]:
                    e["but"] = None
        cible = self.cible()
        for g in self.groupes:
            if g["pv"] and not g["fige"]:
                self._avancer(g, cible)
        for lieu in sorted({g["lieu"] for g in self.groupes if g["pv"]}):
            self._combattre(lieu)
        if self.porteur and not self.debout(self.porteur):
            self.depeche, self.porteur = self.equipes[self.porteur]["lieu"], None
            self._noter(f"La dépêche tombe : {self.nom(self.depeche)}.")
        self._juger()

    def _avancer(self, g, cible):
        ici = g["lieu"]
        if ici == cible or any(e["lieu"] == ici and self.debout(k) for k, e in self.equipes.items()):
            g["coupe"] = 0
            return
        route = self.chemin(ici, cible, lambda portes: 1 + DECOUPE * all(p in self.verrous for p in portes))
        if not route:
            return
        portes = self.voisins(ici)[route[0]]
        if all(p in self.verrous for p in portes):
            g["coupe"] += 1
            if g["coupe"] < DECOUPE:
                self._noter(f"Ils découpent la porte vers {self.nom(route[0])}.")
                return
            self.verrous.discard(portes[0])
            self.ouvertes.add(portes[0])
        g["coupe"], g["lieu"] = 0, route[0]

    def _combattre(self, lieu):
        presents = [(k, n) for k, e in self.equipes.items() if e["lieu"] == lieu for n in self.debout(k)]
        groupes = [g for g in self.groupes if g["lieu"] == lieu and g["pv"]]
        if not presents:
            return
        tireurs = sum(len(g["pv"]) for g in groupes if not g["fige"])
        coups = sum(self._de("tir", self.pas, n) < self.gens[n]["tir"] * (13 if all(g["fige"] for g in groupes) else 10) // 10 for _, n in presents)
        abattus = 0
        for g in groupes:
            while coups and g["pv"]:
                g["pv"][0] -= 1
                coups -= 1
                if not g["pv"][0]:
                    g["pv"].pop(0)
                    abattus += 1
        blesses = []
        for i in range(tireurs):
            k, n = presents[self._de("vise", self.pas, lieu, i) % len(presents)]
            chance = TIR_AUTOMATE if self.equipes[k]["bouge"] else TIR_AUTOMATE * ABRI // ECHELLE
            if self._de("touche", self.pas, lieu, i) < chance:
                q = self.gens[n]
                q["sante"] = clamp(q["sante"] - 250 - self._de("gravite", self.pas, lieu, i) * 45 // 100)
                blesses.append(f"{n} " + (f"{pct(q['sante'])}" if q["sante"] else "mort·e"))
        self._noter(f"{self.nom(lieu)} : {abattus} automate(s) arrêté(s), il en reste {self.intrus(lieu)}."
                    + (" Touché·e : " + ", ".join(blesses) + "." if blesses else ""))

    def _juger(self):
        cible = self.cible()
        libre = not any(e["lieu"] == cible and self.debout(k) for k, e in self.equipes.items())
        actifs = any(g["lieu"] == cible and g["pv"] and not g["fige"] for g in self.groupes)
        self.tenue = self.tenue + 1 if actifs and libre else 0
        if self.tenue >= BUTS[self.but]["tenir"]:
            self._finir("pris", BUTS[self.but]["fin"], BUTS[self.but]["sort"])
            return
        if self.tenue and self.but != "prendre":
            self.lue = True
            self._noter("Ils ont la dépêche sous les yeux.")
        sort = "lue" if self.lue else "intacte"
        if not self.intrus():
            self._finir("repousse", "Le dernier automate s'éteint. Le bord est à vous.", sort)
        elif self.pas >= DUREE:
            self._finir("retrait", "Leur navette ne peut plus attendre : ceux qui restent s'éteignent d'eux-mêmes.", sort)

    # --- Écran -------------------------------------------------------------------------------
    def carte(self):
        """Le plan du chantier : numéro de chaque compartiment, « ! » pour les automates, A à F pour les équipes, « * » pour la dépêche."""
        v = self.plan
        g = [[" "] * v["largeur"] for _ in range(v["hauteur"])]
        for (x, y), t in self.types.items():
            s = t.get("structure")
            g[y][x] = "." if (x, y) in self.ou else s["symbole"] if s else (t["equipement"]["symbole"])
        for c in self.verrous:
            g[c[1]][c[0]] = "="
        for c in self.ouvertes:
            g[c[1]][c[0]] = "/"
        for c, _ in self.percees:
            g[c[1]][c[0]] = "x"
        for k in self.noms:
            cases = sorted((c for c, l in self.ou.items() if l == k), key=lambda c: (c[1], c[0]))
            marques = [k2 for k2, e in self.equipes.items() if e["lieu"] == k and self.debout(k2)]
            if self.but != "prendre" and self.cible() == k:
                marques.append("*")
            marques += ["!"] * (self.vus(k) or 0)
            numero = str(k + 1)
            ligne = [c for c in cases if c[1] == cases[0][1]]
            for c, s in zip(ligne, numero):
                g[c[1]][c[0]] = s
            for c, s in zip([c for c in cases if c not in ligne[:len(numero)]], marques):
                g[c[1]][c[0]] = s
        return "\n".join(l for l in ("  " + "".join(l).rstrip() for l in g) if l.strip())

    def tableaux(self):
        lieux = sorted({self.cible(), *(e["lieu"] for e in self.equipes.values()), *(k for k in self.noms if self.vus(k) or len(self.noms) <= 8)})
        lignes = []
        for k in lieux:
            n = self.vus(k)
            portes = [p for l in self.voisins(k).values() for p in l]
            fermees = sum(p in self.verrous for p in portes)
            lignes.append([str(k + 1), self.noms[k], "?" if n is None else str(n), ", ".join(e for e in self.equipes if self.equipes[e]["lieu"] == k and self.debout(e)),
                           "verrouillées" if portes and fermees == len(portes) else f"{fermees} sur {len(portes)}" if fermees else "libres",
                           "leur but" if k == self.cible() else ""])
        equipes = [[k, ", ".join(f"{n} {pct(self.gens[n]['sante'])}" for n in e["gens"]), self.nom(e["lieu"]),
                    self.nom(e["but"]) if e["but"] is not None else "", ("personne" if self.personne else "dépêche") if self.porteur == k else ""] for k, e in self.equipes.items()]
        return [{"titre": "Compartiments", "colonnes": ["N°", "Nom", "Automates", "Équipes", "Portes", ""], "lignes": lignes},
                {"titre": "Équipes", "colonnes": ["", "Qui", "Où", "Va vers", "Porte"], "lignes": equipes}]


def tableau(t):
    """Un tableau aligné pour le terminal."""
    largeurs = [max([len(col)] + [len(l[i]) for l in t["lignes"]]) for i, col in enumerate(t["colonnes"])]
    return [t["titre"].upper()] + ["  " + "  ".join(x.ljust(n) for x, n in zip(l, largeurs)).rstrip() for l in (t["colonnes"], *t["lignes"])]


def texte_abordage(a):
    n = "?" if not a.portes_en_marche else a.intrus()
    lignes = ["", f"ABORDAGE  minute {a.pas} sur {DUREE}   automates : {n}   ils veulent {a.dire(BUTS[a.but]['nom'])}   {CYBERS[a.cyber]['nom'].lower()} contre leurs liaisons", "", a.carte()]
    for t in a.tableaux():
        lignes += ["", *tableau(t)]
    return "\n".join(lignes)


def executer_abordage(a, mots):
    if not mots or mots[0] in ("aide", "?"):
        return AIDE
    cle, valeur = mots[0], mots[1] if len(mots) > 1 else ""
    debut = len(a.journal)
    if cle in ("fin", "f"):
        a.jouer()
    elif cle == "rendre":
        a.rendre()
    elif cle == "detruire":
        a.bruler()
    elif cle == "porter":
        a.porter(valeur.upper())
        return a.dire(f"L'équipe {a.porteur} prend la dépêche.")
    elif cle in ("verrouiller", "ouvrir", "brouiller"):
        lieu = a.lieu(valeur)
        a.ordre_central(cle, lieu)
        return f"Poste central : {cle} {a.nom(lieu)}, à la prochaine minute."
    elif cle.upper() in a.equipes:
        lieu = a.lieu(valeur)
        a.envoyer(cle.upper(), lieu)
        return f"Équipe {cle.upper()} vers {a.nom(lieu)}."
    else:
        raise OrdreInvalide("Commande inconnue. Tapez « aide ».")
    return "\n".join(f"{m:>2} min  {texte}" for m, texte in a.journal[debut:])


def jouer_abordage(a, lire=input, ecrire=print, quittable=True, montrer=texte_abordage, executer=executer_abordage, titre="ABORDAGE"):
    """Boucle du terminal, sur le modèle de jouer_combat. L'assaut s'en sert aussi."""
    from .interface import simplifier
    ecrire(titre + (". C'est un exercice." if quittable else ". Ce n'est pas un exercice.") + " Tapez « aide » pour les commandes.")
    ecrire("\n".join(texte for _, texte in a.journal))
    ecrire(montrer(a))
    while not a.fin:
        try:
            mots = simplifier(lire("\n> ")).split()
        except (EOFError, KeyboardInterrupt):
            if quittable:
                return
            while not a.fin:
                a.jouer()
            break
        if mots and mots[0] in ("quitter", "q"):
            if quittable:
                return
            ecrire("On ne quitte pas un combat à bord. « rendre » peut y mettre fin.")
            continue
        try:
            ecrire(executer(a, mots))
        except OrdreInvalide as erreur:
            ecrire(f"Impossible : {erreur} Rien n'a changé.")
            continue
        if mots and mots[0] in ("fin", "f") and not a.fin:
            ecrire(montrer(a))
