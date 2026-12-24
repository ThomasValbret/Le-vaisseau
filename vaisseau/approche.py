"""Avant l'assaut : parler, puis s'approcher sous les canons d'une station.

Trois temps, chacun facultatif selon la place : une négociation, des drones que l'on combat à
distance (combat.py), puis des batteries fixes. Une batterie ne couvre que son côté : on peut
l'éviter, encaisser, la faire taire ou la détruire. Rien ici n'écrit dans la partie : voir
campagne.assaillir.
"""

from .combat import CYBERS
from .moteur import ECHELLE, OrdreInvalide, clamp, pct

COTES = ("nord", "est", "sud", "ouest")
PALIERS = ("à quai", "500 km", "5 000 km", "20 000 km", "50 000 km")
PORTEE = 3             # palier à partir duquel une batterie tire
TOUCHE = (0, 600, 420, 250)  # chances d'une salve de batterie, sur mille, à chaque palier
PV_BATTERIE = 2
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
    def __init__(self, d, force=0, graine="exercice", otages=False):
        """Trois échanges au plus. fin : « rendue », « canots » (les civils sortent) ou « rompus »."""
        self.d, self.force, self.graine, self.otages = d, force, graine, otages
        self.gens = voix(d)
        self.capitaine = capitaine(d)["nom"]
        poste = d.get("postes", {}).get("negociateur")
        self.porte_parole = poste if poste in self.gens else max(sorted(self.gens), key=lambda n: parole(self.gens[n]))
        self.caractere = list(CARACTERES)[self._de("caractere") % len(CARACTERES)]
        self.refus = self.depart = 950 + 200 * force
        self.tours, self.fin, self.journal, self.dits = 0, None, [], []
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
    def __init__(self, d, force=0, graine="exercice", cyber="aucun", missiles=12, tourelles=0, effets=None, otages=False):
        """fin : « amarre », « desempare » ou « renonce »."""
        self.graine, self.cyber, self.missiles, self.otages = graine, cyber, missiles, otages
        n = min(4, force if otages else force + 1)
        depart = self._de("cotes") % 4
        self.batteries = {COTES[(depart + i * 2 + i // 2) % 4]: PV_BATTERIE for i in range(n)}  # d'abord face à face, puis les flancs
        pilotes = [q["competence"] for q in d["equipage"].values() if q["specialite"] == "navigation" and q.get("repos", 0) <= d.get("jour", 0)]
        self.pilote = max(pilotes, default=150)
        # Tourelles et esquive arrêtent une part des salves ; jamais toutes.
        self.parade = min(600, self.pilote * 3 // 10 + 60 * tourelles + 4 * max(0, (effets or {}).get("capteurs", 0)))
        self.cote = COTES[depart]  # on arrive droit sur une batterie : c'est pour cela qu'elle est là
        self.palier, self.minute = len(PALIERS) - 1, 0
        self.vues, self.muettes = {self.cote}, set()
        self.impacts, self.civils, self.fin, self.journal = 0, 0, None, []
        self._noter(f"La station grandit. {'Aucune arme en vue de ce côté' if self.cote not in self.batteries else 'Une batterie vous suit déjà'}, au {self.cote}.")

    def _de(self, *adresse):
        from chantier.histoire import tirage
        return tirage(self.graine, "approche", *adresse) % ECHELLE

    def _noter(self, texte):
        self.journal.append((self.minute, texte))

    def _verifier(self):
        if self.fin:
            raise OrdreInvalide("L'approche est terminée.")

    @property
    def alerte(self):
        """Automates de plus à l'intérieur, pour chaque deux minutes passées à tourner autour."""
        return max(0, self.minute - PATIENCE + 1) // 2

    def actives(self):
        return {c for c, pv in self.batteries.items() if pv > 0}

    def tourner(self, cote):
        self._verifier()
        if cote not in COTES:
            raise OrdreInvalide("Côtés : " + ", ".join(COTES) + ".")
        ecart = (COTES.index(cote) - COTES.index(self.cote)) % 4
        if not ecart:
            raise OrdreInvalide("Vous y êtes déjà.")
        for pas in ((1, 1) if ecart == 2 else (1,) if ecart == 1 else (-1,)):  # l'autre face demande de passer par un flanc
            self.cote = COTES[(COTES.index(self.cote) + pas) % 4]
            self.vues.add(self.cote)
            self._noter(f"Vous passez au {self.cote} : " + ("une batterie." if self.cote in self.actives() else "rien ne vous vise."))
            self._minute()
            if self.fin:
                return

    def avancer(self):
        self._verifier()
        if self.palier == 1:
            raise OrdreInvalide("Vous êtes au contact : « amarrer ».")
        self.palier -= 1
        self._noter(f"Distance : {PALIERS[self.palier]}.")
        self._minute()

    def tirer(self):
        self._verifier()
        if self.cote not in self.actives():
            raise OrdreInvalide("Pas de batterie de ce côté.")
        if self.missiles < SALVE:
            raise OrdreInvalide(f"Il faut {SALVE} missiles, il en reste {self.missiles}.")
        self.missiles -= SALVE
        chance = 150 * (len(PALIERS) - self.palier)  # de loin, ses propres antimissiles ont le temps
        coups = sum(self._de("salve", self.minute, i) < chance for i in range(SALVE))
        self.batteries[self.cote] -= coups
        if self.batteries[self.cote] <= 0:
            morts = 0 if self.otages else self._de("debris", self.cote) % 4
            self.civils += morts
            self._noter(f"{coups} coups au but. La batterie du {self.cote} se tait." + (f" Une cloison a cédé derrière elle : {morts} mort(s) chez les civils." if morts else ""))
        else:
            self._noter(f"{coups} coup(s) au but. La batterie du {self.cote} tire encore.")
        self._minute()

    def brouiller(self):
        self._verifier()
        if not SILENCE[self.cyber]:
            raise OrdreInvalide("Il faut un hacker à bord.")
        if self._de("silence", self.minute) < SILENCE[self.cyber]:
            self.muettes.add(self.cote)
            self._noter(f"Votre hacker aveugle la batterie du {self.cote}, pour deux minutes.")
            self.silence = 2
        else:
            self._noter("Votre hacker cherche encore l'entrée.")
        self._minute()

    silence = 0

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

    def _minute(self):
        """La batterie qui voit le vaisseau tire."""
        self.minute += 1
        if self.cote in self.actives() and self.cote not in self.muettes and self.palier <= PORTEE:
            chance = TOUCHE[self.palier] * (ECHELLE - self.parade) // ECHELLE
            touches = sum(self._de("batterie", self.minute, i) < chance for i in range(3))
            self.impacts += touches
            self._noter(f"La batterie du {self.cote} tire : " + (f"{touches} impact(s)." if touches else "à côté."))
        if self.silence:
            self.silence -= 1
            if not self.silence:
                self.muettes.clear()
        if self.impacts >= DESEMPARE:
            self.fin = "desempare"
            self._noter("Le vaisseau ne répond plus assez pour s'amarrer. Vous dérivez hors de portée.")


# --- Terminal ---------------------------------------------------------------------------------------------
AIDE_PAROLE = """AVANT DE TIRER, PARLER
  voix Tomas           choisir qui parle : « capitaine », un officier, ou un négociateur
  promettre            """ + ARGUMENTS["promettre"].lower() + """
  prouver              """ + ARGUMENTS["prouver"].lower() + """
  menacer              """ + ARGUMENTS["menacer"].lower() + """
  rompre               cesser de parler
Trois échanges au plus. Un argument touche leur chef, un autre le heurte ; un bon négociateur l'entend."""
AIDE_APPROCHE = f"""L'APPROCHE (une action par minute)
  avancer              se rapprocher d'un palier ; les batteries tirent à partir de {PALIERS[PORTEE]}
  tourner est          passer d'un côté à l'autre : nord, est, sud, ouest
  tirer                {SALVE} missiles sur la batterie de ce côté
  brouiller            votre hacker l'aveugle deux minutes
  amarrer              à {PALIERS[1]}, passer à l'assaut
  renoncer             virer de bord
Une batterie ne couvre que son côté. Au-delà de {PATIENCE} minutes, la garnison se renforce."""


def texte_parole(p):
    q = p.gens[p.porte_parole]
    entendu = CARACTERES[p.caractere]["indice"] if p.compris else "Vous n'arrivez pas à le lire."
    return "\n".join(["", f"POURPARLERS  échange {p.tours} sur {ECHANGES}   voix : {p.porte_parole}{', capitaine' if p.porte_parole == p.capitaine != 'Le capitaine' else ''}, {pct(parole(q))}   refus : {pct(max(0, p.refus))}", f"  {entendu}",
                      *(f"  {k:10} {t}" for k, t in ARGUMENTS.items())])


def texte_approche(a):
    def etat(c):
        if c not in a.vues:
            return "?"
        if c not in a.batteries:
            return "libre"
        return "détruite" if a.batteries[c] <= 0 else ("muette" if c in a.muettes else "batterie") + f" {a.batteries[c]}/{PV_BATTERIE}"
    e = {c: ("> " if c == a.cote else "") + etat(c) for c in COTES}
    return "\n".join(["", f"APPROCHE  minute {a.minute}   distance : {PALIERS[a.palier]}   impacts : {a.impacts} sur {DESEMPARE}   missiles : {a.missiles}   {CYBERS[a.cyber]['nom'].lower()} contre leurs machines", "",
                      f"{'':16}NORD {e['nord']}", "", f"  OUEST {e['ouest']:18}[ station ]   EST {e['est']}", "", f"{'':16}SUD {e['sud']}", "",
                      "  « > » : vous êtes de ce côté." + (f" Garnison renforcée : {a.alerte} automate(s) de plus." if a.alerte else "")])


def _boucle(x, titre, montrer, executer, silence, lire, ecrire):
    from .interface import simplifier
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
    actions = {"avancer": a.avancer, "tirer": a.tirer, "brouiller": a.brouiller, "amarrer": a.amarrer, "renoncer": a.renoncer}
    if mots[0] not in actions:
        raise OrdreInvalide("Commande inconnue. Tapez « aide ».")
    return actions[mots[0]]()


def parlementer(p, lire=input, ecrire=print):
    return _boucle(p, "POURPARLERS", texte_parole, executer_parole, "rompre", lire, ecrire)


def approcher(a, lire=input, ecrire=print):
    return _boucle(a, "APPROCHE", texte_approche, executer_approche, "renoncer", lire, ecrire)
