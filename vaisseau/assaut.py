"""L'assaut d'une station : votre équipage entre, des automates défendent, des gens vivent là.

Mêmes règles que l'abordage, camps inversés. La Terre est à des minutes de lumière : ses ordres
arrivent trop tard. Des questions se posent donc pendant l'assaut, et le temps continue de passer.
Un silence est une réponse. Rien ici n'écrit dans la partie : voir campagne.assaillir.
"""

from chantier.vaisseau import Vaisseau

from .abordage import BROUILLAGE, DECOUPE, PV, Abordage, avancer, jouer_abordage, tableau
from .approche import Approche, Pourparlers, approcher, parlementer
from .combat import CYBERS
from .moteur import OrdreInvalide
from .section import AIDE_ORDRES, dotation, executer_ordre

DUREE = 14              # minutes d'air dans les scaphandres
TENIR = 2               # minutes seuls dans la centrale
CIVILS = 12             # par degré de force, et autant d'office
OTAGES = 8
DRONES_DES = 1          # force à partir de laquelle une station a des drones de défense
TRONCON = 9             # largeur d'un tronçon de la station, cloison comprise
AIDE = AIDE_ORDRES + """

DEPUIS LE VAISSEAU
  pirater 3            votre hacker ouvre les portes de 3
  brouiller 3          votre hacker fige les automates du compartiment 3
  repondre 1           répondre à la question en attente ; se taire est aussi une réponse
  replier              rentrer au vaisseau
  fin                  jouer une minute ; « fin 3 » en joue trois, sauf si une question se pose
Il faut tenir seuls la centrale deux minutes. Tirer là où vivent des gens en tue.
Vos équipes évitent leurs quartiers, sauf si vous les y envoyez : ce chemin n'a pas de porte verrouillée."""

# minute : quand la question se pose. delai : minutes pour répondre, puis la dernière réponse s'applique.
QUESTIONS = {
    "treve": {"minute": 3, "delai": 2, "texte": "Leur chef vous appelle : « Deux minutes de trêve, que mes gens passent au sas. » La Terre ne répondra pas avant une heure.",
              "reponses": ("Accorder la trêve : les civils sortent, et ses automates se regroupent", "Refuser et continuer")},
    "technicien": {"minute": 6, "delai": 2, "texte": "Un technicien, sur un canal ouvert : « Je peux ouvrir la centrale. Promettez-moi que l'on ne me livrera pas. » Votre client, lui, veut des coupables.",
                   "reponses": ("Promettre, et tenir parole", "Ne rien promettre")},
    "ordre": {"minute": 9, "delai": 2, "texte": "Un ordre de la Terre arrive, parti avant l'assaut : « Station perdue. Détruisez le réacteur. » Celui qui l'a écrit ne savait pas que vous étiez à bord, ni qui vit ici.",
              "reponses": ("Obéir : saboter le réacteur et partir", "Désobéir, et l'écrire dans le journal")},
    "reddition": {"minute": None, "delai": 1, "texte": "Leur chef : « Assez. J'arrête mes machines si vous garantissez vous-même la vie de tous. »",
                  "reponses": ("Garantir, sur votre parole", "Exiger la centrale d'abord")},
}


def station(troncons):
    """Une station en longueur : une coursive coupée de portes, des pièces de part et d'autre, la centrale au bout.

    Les quartiers longent les deux premiers tronçons : les traverser évite une porte, mais des gens y vivent.
    """
    v = Vaisseau({}, TRONCON * troncons + 14, 15)
    x0, x1, y0, y1 = 2, 2 + TRONCON * troncons + 8, 2, 12
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            bout = x > x0 + TRONCON * troncons
            paroi = y in (5, 8) and not bout or (x - x0) % TRONCON == 0 and x < x1
            v.placer((x, y), "coque" if x in (x0, x1) or y in (y0, y1) else "cloison" if paroi else "pont", "acier")
    for i in range(troncons):
        g = x0 + TRONCON * i
        v.placer((g + 4, 5), "porte", "acier")
        v.placer((g + 4, 8), "porte", "acier")
        v.placer((g + TRONCON, 6), "porte", "acier")
        for j, type_ in enumerate((("couchette", "couchette"), ("couchette", "recycleur"), ("cuisine", "atelier"), ("medical", "soute"))[i]):
            for x in range(g + 1, g + 7):
                v.placer((x, 3 if j == 0 else 11), type_, "acier")
    for y in (3, 4):  # les quartiers ne font qu'une pièce
        v.placer((x0 + TRONCON, y), "pont", "acier")
    for y in (3, 11):
        v.placer((x1 - 1, y), "pilotage", "acier")
    v.placer((x0, 6), "sas", "acier")
    return v


class Assaut(Abordage):
    PREMIER_ORDRE = "tenir"

    def __init__(self, d, force=0, graine="exercice", cyber="aucun", otages=False, renfort=0, evacues=False):
        """d : Carriere.exporter(), pour l'équipage. otages : un vaisseau pris, sans population ni ordre de la Terre.

        renfort : automates de plus. evacues : les civils sont déjà sortis, voir approche.py."""
        self.renfort = renfort
        self.otages = otages
        self.civils, self.morts_civils = 0 if evacues else OTAGES if otages else CIVILS * (1 + force), 0
        self.question, self.posees, self.reponses = None, {}, {}
        super().__init__({**d, "dotation": dotation(d), "vaisseau": station(3 if force < 2 else 4).exporter()}, "prendre", force, graine, cyber)

    def _debarquer(self):
        """Ici, ceux qui débarquent sont les nôtres ; les automates tiennent la station."""
        entree = self.sas[self._de("sas") % len(self.sas)][1]
        for e in self.equipes.values():
            e["lieu"] = entree
        self.entree = entree
        noms = {"Passerelle": "Centrale", "Local vide": "Coursive", **({"Quartiers": "Otages"} if self.otages else {})}
        self.noms = {k: next((n.replace(a, b) for a, b in noms.items() if n.startswith(a)), n) for k, n in self.noms.items()}
        self.quartiers = self._piece("couchette")
        self.explores = {entree}  # on a les plans de la station, mais pas ce qui s'y trouve
        for s in self.sections.values():
            s["lieu"] = self.commandement
        n = 6 + 3 * self.force + self.renfort + sum(len(e["gens"]) for e in self.equipes.values()) * 2 // 3
        coursives = self.chemin(entree, self.commandement, lambda portes: 1 if any(self._droite(p) for p in portes) else 9)
        postes = [self.commandement, coursives[1], self.quartiers, self.commandement]  # le dernier groupe viendra à votre rencontre
        self.groupes = [{"id": i + 1, "lieu": l, "pv": [PV] * (n // 4 + (i < n % 4)), "coupe": 0, "fige": False, "garde": i < 2} for i, l in enumerate(postes)]
        self.effectif = self.intrus()
        self.verrous = {c for c in self.portes if self._droite(c)}
        self._noter(f"Vos équipes entrent par {self.nom(entree)}. {self.effectif} automates défendent les lieux. "
                    + (f"{self.civils} {'otages sont' if self.otages else 'personnes vivent'} là : {self.nom(self.quartiers)}. " if self.civils else "Il n'y a plus personne d'autre à bord. ")
                    + f"Au bout, derrière des portes verrouillées, {self.nom(self.commandement)}.")

    def _droite(self, porte):
        """Les portes de la coursive, d'un tronçon à l'autre, sont verrouillées ; celles des pièces, non."""
        return porte[1] == 6

    def cible(self):
        return self.commandement

    def vus(self, lieu):
        """Personne ne nous ouvre les caméras de la station : on voit où l'on est, ou tout avec une équipe rouge."""
        vu = self.cyber == "equipe_rouge" or any(e["lieu"] == lieu and self.debout(k) for k, e in self.equipes.items())
        return self.intrus(lieu) if vu else None

    def nom(self, lieu):
        return super().nom(lieu) if lieu in {*self.explores, self.commandement, self.quartiers} else f"Zone inconnue ({lieu + 1})"

    def refuge(self):
        return self.entree

    # --- Ordres ---------------------------------------------------------------------------
    def ordre_central(self, action, lieu):
        self._verifier()
        if not BROUILLAGE[self.cyber]:
            raise OrdreInvalide("Il faut un hacker à bord.")
        self.central = action, lieu

    def repondre(self, n):
        self._verifier()
        if not self.question:
            raise OrdreInvalide("Aucune question en attente.")
        if n not in (1, 2):
            raise OrdreInvalide("Répondez 1 ou 2.")
        cle, self.question = self.question, None
        self.reponses[cle] = n
        self._noter(QUESTIONS[cle]["reponses"][n - 1] + ".")
        if n == 2:
            return
        if cle == "treve":
            self.civils = 0
            self.pause = self.pas + 2
            garde = self.groupes[0]
            garde["pv"] += [PV] * 2
        elif cle == "technicien":
            self.verrous = set()
        elif cle == "ordre":
            self.morts_civils += self.civils * 2 // 3
            self._finir("prise", "Le réacteur s'emballe derrière vous. Tout le monde n'a pas atteint les canots.")
        else:
            self._finir("rendue", "Les automates s'éteignent tous ensemble. On entend, pour la première fois, des voix.")

    def replier(self):
        self._verifier()
        self._finir("abandonnee", "Vous rappelez vos équipes. Le sas se referme.")

    rendre = replier

    # --- Une minute --------------------------------------------------------------------------
    pause = 0

    def _demander(self):
        if self.question and self.pas >= self.posees[self.question] + QUESTIONS[self.question]["delai"]:
            self._noter("Vous n'avez pas répondu à temps.")
            self.repondre(2)
        if self.fin or self.question:
            return
        for cle, q in QUESTIONS.items():
            if cle in self.posees or self.otages and cle in ("technicien", "ordre"):
                continue
            if self.pas >= q["minute"] if q["minute"] else 0 < self.intrus() * 3 <= self.effectif:
                dedans = any(e["lieu"] == self.commandement for e in self.equipes.values())
                if cle == "technicien" and (dedans or not self.verrous) or cle == "treve" and not self.civils:
                    continue
                self.question, self.posees[cle] = cle, self.pas
                self._noter(q["texte"])
                return

    def jouer(self):
        self._verifier()
        self.pas += 1
        for g in self.groupes:
            g["fige"] = False
        if self.central:
            action, lieu = self.central
            reussi = self._de(action, self.pas) < BROUILLAGE[self.cyber]
            if action == "pirater" and reussi:
                self.verrous -= {c for c, k in self.portes.items() if lieu in k}
            for g in self.groupes:
                g["fige"] = action == "brouiller" and reussi and g["lieu"] == lieu
            self._noter(f"{'Piratage' if action == 'pirater' else 'Brouillage'} de {self.nom(lieu)} : " + ("réussi." if reussi else "sans effet."))
            self.central = None
        treve = self.pas <= self.pause
        self._conduire()
        self._eclairer()
        for k, e in self.equipes.items():
            e["bouge"] = False
            if self.debout(k) and self._etape(e) is not None:
                self._progresser(k, e)
        self._observer()
        if not treve:
            for g in self.groupes:
                proies = [e["lieu"] for k, e in self.equipes.items() if self.debout(k)]
                if g["pv"] and not g["fige"] and not g["garde"] and proies:
                    self._avancer(g, min(proies, key=lambda l: (len(self.chemin(g["lieu"], l) or ()), l)))
            for lieu in sorted({g["lieu"] for g in self.groupes if g["pv"]}):
                self._combattre(lieu)
        self._soigner()
        self._observer()
        self._demander()
        if not self.fin:
            self._juger()

    def _etape(self, e):
        if e["but"] is None or e["but"] == e["lieu"]:
            return None

        def prix(portes):
            habite = any(self.quartiers in self.portes[p] for p in portes) and self.quartiers not in (e["but"], e["lieu"])
            return 1 + DECOUPE * all(p in self.verrous and self.explores & {*self.portes[p]} for p in portes) + 9 * habite  # on ne passe chez les gens que sur ordre
        return self.chemin(e["lieu"], e["but"], prix)[0]

    def _progresser(self, k, e):
        suivant = self._etape(e)
        portes = self.voisins(e["lieu"])[suivant]
        if all(p in self.verrous for p in portes):
            e["coupe"] += 1
            if self.materiel["charges"] and e["coupe"] == 1:
                self.materiel["charges"] -= 1
                self._noter(f"L'équipe {k} fait sauter la porte vers {self.nom(suivant)}.")
            elif e["coupe"] < DECOUPE:
                self._noter(f"L'équipe {k} découpe la porte vers {self.nom(suivant)}.")
                return
            self.verrous.discard(portes[0])
            self.ouvertes.add(portes[0])
        e.update(lieu=suivant, bouge=suivant != e["vu"], coupe=0)
        if suivant == e["but"]:
            e["but"] = None

    def _combattre(self, lieu):
        nous = any(e["lieu"] == lieu and self.debout(k) for k, e in self.equipes.items())
        super()._combattre(lieu)
        if nous and lieu == self.quartiers and self.civils:
            morts = min(self.civils, self._de("civils", self.pas) % (3 + 2 * self.force))
            self.civils -= morts
            self.morts_civils += morts
            if morts:
                self._noter(f"{morts} civil(s) tué(s) entre les deux feux.")

    def _juger(self):
        if not any(self.debout(k) for k in self.equipes):
            self._finir("repoussee", "Plus personne ne tient debout. Le vaisseau récupère ceux qu'il peut.")
            return
        la = any(e["lieu"] == self.commandement and self.debout(k) for k, e in self.equipes.items())
        self.tenue = self.tenue + 1 if la and not self.intrus(self.commandement) else 0
        if self.tenue >= TENIR:
            self._finir("prise", "La centrale est à vous. Les automates s'arrêtent où ils sont.")
        elif self.pas >= DUREE:
            self._finir("repoussee", "L'air manque dans les scaphandres. Vous rentrez.")


def texte_assaut(a):
    lignes = ["", f"ASSAUT  minute {a.pas} sur {DUREE}   but : {a.nom(a.commandement)}   civils : {a.civils}   {CYBERS[a.cyber]['nom'].lower()} contre leurs machines", "", a.carte()]
    for t in a.tableaux():
        lignes += ["", *tableau(t)]
    lignes += ["", a.ligne_materiel()]
    if a.question:
        q = QUESTIONS[a.question]
        reste = a.posees[a.question] + q["delai"] - a.pas
        lignes += ["", f"À DÉCIDER, {reste} minute(s) : {q['texte']}", *(f"  {i}. {r}" for i, r in enumerate(q["reponses"], 1))]
    return "\n".join(lignes)


def executer_assaut(a, mots):
    if not mots or mots[0] in ("aide", "?"):
        return AIDE
    cle, valeur = mots[0], mots[1] if len(mots) > 1 else ""
    debut = len(a.journal)
    if cle in ("fin", "f"):
        avancer(a, valeur)
    elif cle in ("replier", "rendre"):
        a.replier()
    elif cle == "repondre":
        a.repondre(int(valeur) if valeur in ("1", "2") else 0)
    elif cle in ("pirater", "brouiller"):
        lieu = a.lieu(valeur)
        a.ordre_central(cle, lieu)
        return f"Votre hacker : {cle} {a.nom(lieu)}, à la prochaine minute."
    else:
        reponse = executer_ordre(a, mots)
        if reponse is None:
            raise OrdreInvalide("Commande inconnue. Tapez « aide ».")
        return reponse
    return "\n".join(f"{m:>2} min  {texte}" for m, texte in a.journal[debut:])


def mener(d, options, force, graine, otages, combattre, lire=input, ecrire=print, place=None, *, negociation=None):
    """Tout ce qui sépare la vue d'une station de sa prise : parler, passer les drones, passer les batteries, entrer.

    options : celles de sauvegarde.equiper. combattre() livre le combat contre les drones et renvoie (combat, exporter à jour).
    place : la station du monde que l'on attaque, voir societe.habitats.defense ; on y écrit « pertes », ses défenses détruites.
    Renvoie (fin, civils morts, impacts, assaut ou None, drones perdus devant la station)."""
    p = negociation if negociation is not None else parlementer(Pourparlers(d, force, graine, otages), lire, ecrire)
    if p.fin == "rendue":
        return "rendue", 0, 0, None, 0
    renfort = int(p.fin == "rompus" and p.tours > 0)
    missiles, antimissiles, drones = (options[k] for k in ("missiles", "antimissiles", "drones"))
    if (place["drones"] > 0 if place else force >= DRONES_DES and not otages):
        ecrire("Des drones de défense se détachent de la station. Il faut les battre à distance avant d'approcher.")
        combat, d = combattre()
        if combat.fin in ("perdu", "reddition"):
            return "repoussee", 0, 0, None, 0
        missiles, antimissiles, drones = combat.stocks["missiles"], combat.stocks["antimissiles"], combat.drones
        if combat.fin not in ("detruit", "retourne"):
            renfort += 2
            ecrire("Les drones qui restent rentrent à la station. Vous les retrouverez à l'intérieur.")
    a = Approche(d, force, graine, options["cyber"], missiles, options["tourelles"], options["effets"], otages, antimissiles, drones, place)
    if a.defenses:
        approcher(a, lire, ecrire)
        if place:
            for t in a.defenses.values():
                if t["etat"] <= 0:
                    place["pertes"][t["genre"]] = place["pertes"].get(t["genre"], 0) + t["unites"]
        if a.fin != "amarre":
            return {"desempare": "repoussee", "renonce": "abandonnee"}[a.fin], a.civils, a.impacts, None, drones - a.drones
    if place:
        renfort += min(4, (place["automates"] + place["garnison"]) // 10)
    x = Assaut(d, force, graine, options["cyber"], otages, renfort + a.alerte, p.fin == "canots")
    jouer_abordage(x, lire, ecrire, quittable=False, montrer=texte_assaut, executer=executer_assaut, titre="ASSAUT")
    return x.fin, a.civils + x.morts_civils, a.impacts, x, drones - a.drones
