"""L'abordage : des automates entrent dans le vaisseau en tuiles, l'équipage les arrête ou non.

On joue par pas d'une minute, compartiment par compartiment. Le capitaine donne des objectifs ; ses
gens les conduisent : voir section.py. Le plan vient du chantier : ses
portes, ses sas, ses parois. Les assaillants sont presque tous des machines. Ils savent ce que l'on
porte, et leur but décide de ce qu'ils font une fois sur place. Toutes les valeurs sont des
conventions de jeu. Rien ici n'écrit dans la partie : voir campagne.appliquer_abordage.
"""

from collections import deque

from chantier import bord3d as B3
from chantier import contenu as C
from chantier import plan3d as P3
from chantier.spatial3d import AXES, Plan3D, add
from chantier.vaisseau import Vaisseau, autour, de_tuile, decaler, etage

from .combat import CYBERS
from .moteur import ECHELLE, OrdreInvalide
from .sauvegarde import EN_MARCHE
from .section import AIDE_ORDRES, TIR_ROBOT, Section, executer_ordre

DUREE = 14             # minutes avant que leur navette ne puisse plus rentrer
PV = 2                 # coups pour arrêter un automate
TIR_AUTOMATE = 300
ABRI = 600             # part de leurs chances contre une équipe retranchée
DECOUPE = 2            # minutes pour ouvrir une porte verrouillée
BROUILLAGE = {"aucun": 0, "hacker": 550, "equipe_rouge": 800}
BOUCLIER = 800         # part de leurs chances contre une équipe qui porte des boucliers

# tenir : minutes seuls sur place pour réussir. sort : ce que devient la dépêche.
BUTS = {
    "detruire": {"nom": "détruire la dépêche", "tenir": 1, "sort": "detruite", "fin": "Ils brûlent la dépêche sur place, et se laissent éteindre."},
    "voler": {"nom": "voler la dépêche", "tenir": 2, "sort": "volee", "fin": "Ils emportent la dépêche. Le sas claque derrière eux."},
    "changer": {"nom": "atteindre la dépêche", "tenir": 3, "sort": "changee", "fin": "Ils repartent sans rien emporter. C'est ce qui devrait vous inquiéter."},
    "prendre": {"nom": "prendre la passerelle", "tenir": 3, "sort": None, "fin": "Ils tiennent la passerelle."},
}
AIDE = AIDE_ORDRES + """
  A proteger           le groupe A reste auprès de la dépêche, ou de la passerelle
  A porter 5           le groupe A emporte la dépêche au compartiment 5

DEPUIS LA PASSERELLE (une action par minute)
  verrouiller 3        ferme les portes de 3 : deux minutes de découpe pour eux
  ouvrir 3             les rouvre
  brouiller 3          votre hacker fige les automates du compartiment 3
  detruire             brûler vous-même la dépêche
  rendre               cesser le combat
  fin                  jouer une minute ; « fin 3 » en joue trois
Vos équipes passent les portes verrouillées. Une équipe qui n'a pas bougé est à l'abri."""


class Abordage(Section):
    PREMIER_ORDRE = "proteger"

    def __init__(self, d, but="voler", force=0, graine="exercice", cyber="aucun", personne=False):
        """d : Carriere.exporter(). force : 0 à 3. cyber : comme en combat. personne : on protège quelqu'un, pas un pli."""
        self.personne = personne
        if but not in BUTS:
            raise OrdreInvalide("But inconnu. Choix : " + ", ".join(BUTS) + ".")
        self.but, self.force, self.graine, self.cyber = but, force, graine, cyber
        self._lire_plan(d["vaisseau"])
        self._former(d)
        self._placer()
        self.depeche = None if but == "prendre" else self._piece("archive", "pilotage")
        self.porteur = None
        self.explores, self.connu = set(self.noms), {}  # chez soi, on connaît les lieux ; reste à savoir qui s'y trouve
        self.commandement = self._piece("pilotage")
        self.pas, self.tenue, self.fin, self.sort, self.lue = 0, 0, None, None, False
        self.central = None            # ordre du poste central pour cette minute
        self.verrous, self.ouvertes = set(), set()  # portes ; ouvertes : découpées, pour les dégâts
        self.percees = []              # tuiles de coque découpées
        self.journal = []
        self._debarquer()
        self._observer()

    def _de(self, *adresse):
        from chantier.histoire import tirage
        return tirage(self.graine, "abordage", *adresse) % ECHELLE

    # --- Le plan ------------------------------------------------------------------
    def _lire_plan(self, v):
        self.plan = v
        self.types, ou = {}, {}
        for t in v["tuiles"]:
            c = de_tuile(t)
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
        def monte(c):
            return C.TUILES.get(((self.types.get(c) or {}).get("structure") or {}).get("type"), {}).get("monte")

        def pieces(c):
            """Les pièces que touche cette case. Une échelle fait partie de la pièce où elle se dresse."""
            return {ou[y] for x in autour(c) for y in ([x] if x in ou else autour(x) if monte(x) else []) if y in ou}

        for c, t in self.types.items():
            s = t.get("structure")
            if not s:
                continue
            bords = sorted(pieces(c)) if s["type"] == "porte" else sorted({ou[x] for x in autour(c) if x in ou})
            if s["type"] == "porte" and len(bords) == 2:
                self.portes[c] = tuple(bords)
            elif C.TUILES.get(s["type"], {}).get("monte"):  # une trappe : elle joint la pièce d'en bas à celle du dessus
                haut = decaler(c, 0, 0, 1)
                dessus = [ou[haut]] if haut in ou else sorted({ou[x] for x in autour(haut) if x in ou}) if haut in self.types else []
                if bords and dessus and bords[0] != dessus[0]:
                    self.portes[c] = bords[0], dessus[0]
            elif s["type"] == "sas" and bords:
                self.sas.append((c, bords[0]))
            elif s["type"] == "coque" and len(bords) == 1:
                self.coques[bords[0]].append(c)
        self.portes_en_marche = any(t["type"] == "transmissions" and t["etat"] >= EN_MARCHE for t in v["tuiles"])
        filment = v.get("cameras")                  # None : un plan qui n'en dit rien, où l'on voit tout
        self.filmes = set(self.noms) if filment is None else {ou[x] for k in filment if not k["coupee"] and (x := tuple(k.get("case", ()))) in ou}
        self._lire_volume(v)

    def _lire_volume(self, v):
        """Le volume converti du même plan. Sans conversion, la marche reste celle des portes historiques."""
        self.volume, self.cases3d, self.cases_chantier = None, {}, {}
        try:
            converti, _ = P3.convertir(Vaisseau.importer(v))
            self.volume = Plan3D.importer(converti)
            self.cases3d = B3.correspondance(Vaisseau.importer(v))
            self.cases_chantier = {tuple(p): k for k, p in self.cases3d.items()}
        except (KeyError, TypeError, ValueError):
            self.volume = None

    def _case3d(self, case):
        case = tuple(case)
        return self.cases3d.get(case) or (self.cases3d.get(case[:2]) if len(case) == 3 else None)

    def _passage_volume(self, porte, a, b):
        """Une porte ne se franchit que si le volume 3D ouvre les deux compartiments."""
        if self.volume is None:
            return True
        p = self._case3d(porte)
        if p is None or p not in self.volume.cases:
            return False
        vus = set()
        porte = tuple(porte)
        for d in AXES:
            q = add(p, d)
            if q not in self.volume.cases or not self.volume.libre(p, q):
                continue
            k = self.cases_chantier.get(tuple(q))
            if k is None:
                continue
            piece = self.ou.get(tuple(k))
            if piece in (a, b):
                vus.add(piece)
            if tuple(k) == porte or (len(tuple(k)) >= 2 and tuple(k)[:2] == porte[:2]):
                vus.update((a, b))
        return a in vus and b in vus

    def _piece(self, *types):
        for type_ in types:
            for t in self.plan["tuiles"]:
                if t["type"] == type_ and t["compartiment"] is not None:
                    return t["compartiment"]
        return min(self.noms)

    def _relie_volume(self, a, b):
        """Deux compartiments se joignent s'il existe un chemin 3D par les ouvertures."""
        if self.volume is None:
            return True
        depart = [self._case3d(k) for k, piece in self.ou.items() if piece == a]
        but = {self._case3d(k) for k, piece in self.ou.items() if piece == b}
        depart = [p for p in depart if p in self.volume.cases]
        but = {p for p in but if p in self.volume.cases}
        if not depart or not but:
            return False
        vus, file = set(depart), deque(depart)
        while file:
            p = file.popleft()
            if p in but:
                return True
            for d in AXES:
                q = add(p, d)
                if q in vus or q not in self.volume.cases or not self.volume.libre(p, q):
                    continue
                kk = self.cases_chantier.get(tuple(q))
                piece = self.ou.get(tuple(kk)) if kk is not None else None
                if piece not in (None, a, b):
                    continue
                vus.add(q)
                file.append(q)
        return False

    def voisins(self, lieu):
        """{compartiment voisin: [portes]}. Quand le volume est converti, seuls ses passages comptent."""
        r = {}
        for c, (a, b) in self.portes.items():
            if lieu in (a, b):
                autre = b if lieu == a else a
                if self.volume is not None and not (self._passage_volume(c, lieu, autre) or self._relie_volume(lieu, autre)):
                    continue
                r.setdefault(autre, []).append(c)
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
    def _placer(self):
        """Une équipe auprès de ce que l'on défend, une au sas, une à la passerelle ; les autres se lèvent."""
        cible = self._piece("pilotage") if self.but == "prendre" else self._piece("archive", "pilotage")
        entrees = [l for _, l in self.sas] or [cible]
        dortoir = self._piece("couchette", "dortoir")
        places = [cible, entrees[0], self._piece("pilotage")]
        for i, e in enumerate(self.equipes.values()):
            e["lieu"] = places[i] if i < len(places) else dortoir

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
        if self.portes_en_marche and lieu in self.filmes:
            return self.intrus(lieu)
        return self.intrus(lieu) if any(e["lieu"] == lieu and self.debout(k) for k, e in self.equipes.items()) else None

    def refuge(self):
        return self._piece("medical", "pilotage")

    def _etape(self, e):
        """Le prochain compartiment d'une équipe en marche."""
        route = self.chemin(e["lieu"], e["but"]) if e["but"] is not None and e["but"] != e["lieu"] else None
        return route[0] if route else None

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
        self._finir("reddition", "Vous cessez le combat.", "lue" if self.lue else "intacte")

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
        self._conduire()
        self._eclairer()
        for k, e in self.equipes.items():
            suivant = self._etape(e) if self.debout(k) else None
            e["bouge"] = suivant is not None and suivant != e["vu"]
            if suivant is not None:
                e["lieu"] = suivant
                if suivant == e["but"]:
                    e["but"] = None
        self._observer()
        cible = self.cible()
        for g in self.groupes:
            if g["pv"] and not g["fige"]:
                self._avancer(g, cible)
        for lieu in sorted({g["lieu"] for g in self.groupes if g["pv"]}):
            self._combattre(lieu)
        if self.porteur and not self.debout(self.porteur):
            self.depeche, self.porteur = self.equipes[self.porteur]["lieu"], None
            self._noter(f"La dépêche tombe : {self.nom(self.depeche)}.")
        self._soigner()
        self._observer()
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
        coups = sum(self._de("tir", self.pas, n) < self.gens[n]["tir"] * (13 if all(g["fige"] for g in groupes) else 10) * self.elan(k) // 10_000 for k, n in presents)
        robots = [(e, i) for e in self.equipes.values() if e["lieu"] == lieu for i in range(len(e["robots"]))]
        coups += sum(self._de("robot", self.pas, lieu, i) < TIR_ROBOT for i in range(len(robots)))
        abattus = 0
        for g in groupes:
            while coups and g["pv"]:
                g["pv"][0] -= 1
                coups -= 1
                if not g["pv"][0]:
                    g["pv"].pop(0)
                    abattus += 1
        blesses, casses = [], 0
        for i in range(tireurs):
            if robots and self._de("leurre", self.pas, lieu, i) < 500:  # les robots marchent devant
                e = robots[i % len(robots)][0]
                if e["robots"] and self._de("touche", self.pas, lieu, i) < TIR_AUTOMATE:
                    e["robots"][0] -= 1
                    if not e["robots"][0]:
                        e["robots"].pop(0)
                        casses += 1
                continue
            k, n = presents[self._de("vise", self.pas, lieu, i) % len(presents)]
            chance = TIR_AUTOMATE if self.equipes[k]["bouge"] else TIR_AUTOMATE * ABRI // ECHELLE
            if self.equipes[k].get("bouclier"):
                chance = chance * BOUCLIER // ECHELLE
            if self.gens[n]["sante"] and self._de("touche", self.pas, lieu, i) < chance:
                blesses.append(self._blesser(lieu, i, n))
        self._noter(f"{self.nom(lieu)} : {abattus} automate(s) arrêté(s), il en reste {self.intrus(lieu)}."
                    + (" Touché·e : " + ", ".join(blesses) + "." if blesses else "") + (f" Robots perdus : {casses}." if casses else ""))

    def _occupent_cible(self):
        cible = self.cible()
        libre = not any(e["lieu"] == cible and self.debout(k) for k, e in self.equipes.items())
        actifs = any(g["lieu"] == cible and g["pv"] and not g["fige"] for g in self.groupes)
        return actifs and libre

    def prise_effective(self):
        """Les assaillants ont tenu leur cible sans opposition pendant le temps requis."""
        return self.tenue >= BUTS[self.but]["tenir"] and self._occupent_cible()

    def _juger(self):
        self.tenue = self.tenue + 1 if self._occupent_cible() else 0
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
        """Le plan du chantier : numéro de chaque compartiment, « ! » pour les automates, la lettre du groupe pour ses équipes, « * » pour la dépêche."""
        v = self.plan
        haut = v["hauteur"] + 1  # les étages se suivent de la proue à la poupe, une ligne vide entre deux
        sommet = max(map(etage, self.types), default=0)
        g = [[" "] * v["largeur"] for _ in range(haut * (sommet + 1))]
        ligne_de = lambda c: haut * (sommet - etage(c)) + c[1]
        for c, t in self.types.items():
            s = t.get("structure")
            g[ligne_de(c)][c[0]] = ("." if self.ou[c] in self.explores else "?") if c in self.ou else s["symbole"] if s else (t["equipement"]["symbole"])
        for c in self.verrous:
            g[ligne_de(c)][c[0]] = "="
        for c in self.ouvertes:
            g[ligne_de(c)][c[0]] = "/"
        for c, _ in self.percees:
            g[ligne_de(c)][c[0]] = "x"
        for k in self.noms:
            cases = sorted((c for c, l in self.ou.items() if l == k), key=lambda c: (etage(c), c[1], c[0]))
            marques = [k2[0] for k2, e in self.equipes.items() if e["lieu"] == k and self.debout(k2)]
            if self.but != "prendre" and self.cible() == k:
                marques.append("*")
            marques += ["!"] * (self.vus(k) or 0)
            numero = str(k + 1)
            ligne = [c for c in cases if c[1:] == cases[0][1:]]
            for c, s in zip(ligne, numero):
                g[ligne_de(c)][c[0]] = s
            for c, s in zip([c for c in cases if c not in ligne[:len(numero)]], marques):
                g[ligne_de(c)][c[0]] = s
        return "\n".join(l for l in ("  " + "".join(l).rstrip() for l in g) if l.strip())

    def tableaux(self):
        lieux = sorted({self.cible(), *self.menaces(), *(e["lieu"] for e in self.equipes.values()), *(k for k in self.noms if len(self.noms) <= 8)})
        lignes = []
        for k in lieux:
            n, quand = self.connu.get(k, (None, 0))
            portes = [p for l in self.voisins(k).values() for p in l]
            fermees = sum(p in self.verrous for p in portes)
            lignes.append([str(k + 1), self.nom(k).rsplit(" (", 1)[0], "?" if n is None else str(n) if quand == self.pas else f"{n}, vu il y a {self.pas - quand} min", ", ".join(e for e in self.equipes if self.equipes[e]["lieu"] == k and self.debout(e)),
                           "?" if k not in self.explores else "verrouillées" if portes and fermees == len(portes) else f"{fermees} sur {len(portes)}" if fermees else "libres",
                           "leur but" if k == self.cible() else ""])
        return [{"titre": "Compartiments", "colonnes": ["N°", "Nom", "Automates", "Équipes", "Portes", ""], "lignes": lignes}, *self.tableaux_du_bord()]


def tableau(t):
    """Un tableau aligné pour le terminal."""
    largeurs = [max([len(col)] + [len(l[i]) for l in t["lignes"]]) for i, col in enumerate(t["colonnes"])]
    return [t["titre"].upper()] + ["  " + "  ".join(x.ljust(n) for x, n in zip(l, largeurs)).rstrip() for l in (t["colonnes"], *t["lignes"])]


def texte_abordage(a):
    n = "?" if not a.portes_en_marche else a.intrus()
    lignes = ["", f"ABORDAGE  minute {a.pas} sur {DUREE}   automates : {n}   ils veulent {a.dire(BUTS[a.but]['nom'])}   {CYBERS[a.cyber]['nom'].lower()} contre leurs liaisons", "", a.carte()]
    for t in a.tableaux():
        lignes += ["", *tableau(t)]
    return "\n".join([*lignes, "", a.ligne_materiel()])


def avancer(a, valeur):
    """Joue une minute, ou plusieurs ; s'arrête dès qu'une question se pose."""
    for _ in range(max(1, min(9, int(valeur))) if valeur.isdecimal() else 1):
        a.jouer()
        if a.fin or getattr(a, "question", None):
            return


def executer_abordage(a, mots):
    if not mots or mots[0] in ("aide", "?"):
        return AIDE
    cle, valeur = mots[0], mots[1] if len(mots) > 1 else ""
    debut = len(a.journal)
    if cle in ("fin", "f"):
        avancer(a, valeur)
    elif cle == "rendre":
        a.rendre()
    elif cle == "detruire":
        a.bruler()
    elif cle in ("verrouiller", "ouvrir", "brouiller"):
        lieu = a.lieu(valeur)
        a.ordre_central(cle, lieu)
        return f"Poste central : {cle} {a.nom(lieu)}, à la prochaine minute."
    else:
        reponse = executer_ordre(a, mots)
        if reponse is None:
            raise OrdreInvalide("Commande inconnue. Tapez « aide ».")
        return reponse
    return "\n".join(f"{m:>2} min  {texte}" for m, texte in a.journal[debut:])


def jouer_abordage(a, lire=input, ecrire=print, quittable=True, montrer=texte_abordage, executer=executer_abordage, titre="ABORDAGE"):
    """Boucle du terminal, sur le modèle de jouer_combat. L'assaut s'en sert aussi."""
    from .interface import simplifier
    if hasattr(lire, "scene"):
        lire.scene(a)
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
