"""Ce que le vaisseau sait : découverte progressive, file de recherche, installation, oubli."""

from random import Random

from .catalogue import INSTALLATIONS, TECHNOS, favorable
from .partie import A_BORD, BRANCHES_DEPART, REVELATIONS

INCONNUE, UTILISEE, COMPRISE, MAITRISEE = range(4)  # comme docs/evolution.md et chantier/
AIDE = 0.85                 # chaque aide déjà comprise raccourcit l'étude
APERCU_DEPART = 8           # technologies connues de nom à la prise de commandement
APERCU_ESCALE = 4           # nouvelles entendues à chaque escale
APERCU_SUITE = 3            # suites entrevues quand on comprend quelque chose
RECHERCHE_PROPRE = 5        # chercher seul ce que le monde ignore encore
PART_IMPASSE = 0.4          # part du travail faite avant de reconnaître une impasse
GAIN_IMPASSE = 0.6          # ce qu'il reste à payer sur la piste voisine éclairée par l'échec


class Refus(ValueError):
    """L'action est impossible ; le message dit pourquoi."""


class Bord:
    def __init__(self, monde, equipage=("Maud",)):
        self.monde, self.arbre = monde, monde.arbre
        self.branches = set(BRANCHES_DEPART)
        self.etats, self.detenteurs, self.installees = {}, {}, set()
        self.file = []           # identifiants, dans l'ordre d'étude
        self.reste = {}          # heures restantes des études commencées
        self.echecs = set()      # impasses reconnues à bord
        self.pistes = set()      # études éclairées par un échec
        self.apercues = set()    # technologies dont le bord a entendu parler
        for id_, t in TECHNOS.items():
            if t.palier == 0 and t.domaine in self.branches:
                self._savoir(id_, COMPRISE, equipage)
                self.installees.add(id_)
        for id_ in A_BORD:
            self.etats.setdefault(id_, UTILISEE)
            self.installees.add(id_)
        self._apercevoir(APERCU_DEPART)

    # --- Découverte progressive -----------------------------------------------------

    def vue(self, id_):
        """« visible » (nom, coût, effets), « rumeur » (on devine qu'il y a quelque chose dans cette branche) ou « cachée »."""
        if self.etats.get(id_) or id_ in self.apercues:
            return "visible"
        if TECHNOS[id_].domaine not in self.branches or id_ in self.arbre.fermees:
            return "cachée"
        return "rumeur" if all(self.etats.get(x) for x in self.arbre.requis[id_]) else "cachée"

    def _apercevoir(self, nombre, parmi=TECHNOS, filtre=lambda t: True):
        """Fait passer quelques rumeurs au clair, au plus un tiers de génériques."""
        r = Random(f"{self.arbre.graine}|apercu|{self.monde.mois}|{len(self.apercues)}")
        rumeurs = [t for t in parmi if self.vue(t) == "rumeur" and filtre(t)]
        r.shuffle(rumeurs)
        propres, generiques = [t for t in rumeurs if not TECHNOS[t].generique], [t for t in rumeurs if TECHNOS[t].generique]
        choix = (propres[:nombre - nombre // 3] + generiques[:nombre // 3] + propres[nombre - nombre // 3:])[:nombre]
        self.apercues.update(choix)
        return choix

    def escale(self, lieu):
        """Au port, on entend parler de ce que l'on y sait faire."""
        return self._apercevoir(APERCU_ESCALE, filtre=lambda t: self.monde.disponible(t, lieu))

    def visibles(self):
        return [t for t in TECHNOS if self.vue(t) == "visible"]

    def evenement(self, fait):
        """Un fait de jeu (« attaque », « epave »…) révèle les branches qui en dépendent. Rend leurs noms."""
        nouvelles = [b for b, (_, declencheur) in REVELATIONS.items() if declencheur == fait and b not in self.branches]
        self._ouvrir(nouvelles)
        return nouvelles

    def _ouvrir(self, branches):
        for b in branches:
            self.branches.add(b)
            self._apercevoir(APERCU_SUITE, [t for t in TECHNOS if TECHNOS[t].domaine == b])

    def _reveler(self):
        nouvelles = [b for b, cles in self.arbre.revelations.items() if b not in self.branches and any(self.etats.get(x, 0) >= COMPRISE for x in cles)]
        self._ouvrir(nouvelles)
        return nouvelles

    # --- Savoir ---------------------------------------------------------------------

    def _savoir(self, id_, etat, personnes):
        self.etats[id_] = max(self.etats.get(id_, 0), etat)
        self.detenteurs.setdefault(id_, set()).update(personnes)

    def _verifier(self, id_):
        if self.vue(id_) != "visible":
            raise Refus("Le bord n'a jamais entendu parler de cette technologie.")
        if id_ in self.echecs:
            raise Refus("Cette piste est une impasse, vous l'avez déjà payée.")
        for x in TECHNOS[id_].exclut:
            if self.etats.get(x):
                raise Refus(f"Incompatible à bord avec « {TECHNOS[x].nom} ».")

    def acquerir(self, id_, lieu):
        """Acheter, recevoir ou récupérer : l'équipement marche, mais seul le vendeur sait le réparer."""
        self._verifier(id_)
        if not self.monde.disponible(id_, lieu):
            raise Refus("Personne ici ne sait encore le faire.")
        self.etats[id_] = max(self.etats.get(id_, 0), UTILISEE)

    def heures(self, id_):
        """Durée d'étude pour ce bord : le monde sait-il déjà, et qu'est-ce qui aide ?"""
        h = self.arbre.heures[id_]
        for x in self.arbre.aides[id_]:
            if self.etats.get(x, 0) >= COMPRISE:
                h *= AIDE
        if id_ in self.pistes:
            h *= GAIN_IMPASSE
        return max(1, round(h * (1 if self.monde.connue(id_) else RECHERCHE_PROPRE)))

    def ajouter(self, id_):
        """Met une technologie en file, précédée de ce qu'il faut comprendre avant. Rend ce qui a été ajouté."""
        self._verifier(id_)
        if self.etats.get(id_, 0) >= COMPRISE:
            raise Refus("L'équipage la comprend déjà.")
        ajoutees = []

        def inserer(x):
            if self.etats.get(x, 0) >= COMPRISE or x in self.file or x in ajoutees:
                return
            for y in TECHNOS[x].exclut:
                if self.etats.get(y) or y in self.file or y in ajoutees:
                    raise Refus(f"« {TECHNOS[x].nom} » est incompatible à bord avec « {TECHNOS[y].nom} ».")
            for y in self.arbre.requis[x]:
                inserer(y)
            ajoutees.append(x)

        inserer(id_)
        self.file += ajoutees
        return ajoutees

    def retirer(self, id_):
        """Retire une technologie de la file, et celles qui l'attendaient. Le travail déjà fait est gardé."""
        self.file = [x for x in self.file if x != id_ and id_ not in self.arbre.ancetres(x)]

    def etudier(self, heures, personne):
        """Avance la file. Rend la liste des nouvelles : (« comprise » | « impasse » | « branche », identifiant)."""
        nouvelles = []
        while heures > 0 and self.file:
            id_ = self.file[0]
            total = self.heures(id_)
            reste = min(self.reste.get(id_, total), total)
            fin = total * (1 - PART_IMPASSE) if id_ in self.arbre.impasses else 0
            travail = min(heures, reste - fin)
            self.reste[id_], heures = reste - travail, heures - travail
            if self.reste[id_] > fin:
                break
            self.reste.pop(id_)
            if fin:
                nouvelles.append(("impasse", id_))
                self.echecs.add(id_)
                self.retirer(id_)
                self._eclairer(id_)
                continue
            self.file.pop(0)
            self._savoir(id_, COMPRISE, [personne])
            nouvelles.append(("comprise", id_))
            self._apercevoir(APERCU_SUITE, self.arbre.suites[id_])
            nouvelles += [("branche", b) for b in self._reveler()]
        return nouvelles

    def _eclairer(self, id_):
        """Un échec bien compris raccourcit une autre piste du même domaine."""
        t = TECHNOS[id_]
        voisines = [x for x, v in TECHNOS.items() if v.domaine == t.domaine and not v.generique and v.palier >= 2 and self.etats.get(x, 0) < COMPRISE
                    and x not in self.echecs | self.arbre.impasses | self.arbre.fermees | self.pistes]
        if voisines:
            self.pistes.add(Random(f"{self.arbre.graine}|echec|{id_}").choice(voisines))

    def pratiquer(self, id_):
        """À force de l'entretenir et de la modifier, on la maîtrise."""
        if self.etats.get(id_, 0) < COMPRISE:
            raise Refus("On ne maîtrise que ce que l'on comprend.")
        self.etats[id_] = MAITRISEE

    def enseigner(self, id_, eleve):
        if self.etats.get(id_, 0) < MAITRISEE:
            raise Refus("Il faut maîtriser une technologie pour l'enseigner.")
        self.detenteurs[id_].add(eleve)

    def perdre(self, personne):
        """Mort ou départ : ce que cette personne était seule à comprendre redevient seulement utilisé."""
        perdues = []
        for id_, qui in self.detenteurs.items():
            if personne in qui:
                qui.discard(personne)
                if not qui:
                    self.etats[id_] = UTILISEE
                    perdues.append(id_)
        return perdues

    # --- Installation et effets -------------------------------------------------------

    def installer(self, id_, a_quai):
        """Rend l'effet réel. Rend {type, heures, cible} pour le chantier."""
        t = TECHNOS[id_]
        if not self.etats.get(id_):
            raise Refus("Technologie inconnue à bord.")
        if id_ in self.installees:
            raise Refus("C'est déjà installé.")
        nom, en_voyage, _ = INSTALLATIONS[t.installation]
        if not a_quai and not en_voyage:
            raise Refus(f"Il faut un chantier : {nom}.")
        if not a_quai and self.etats[id_] == UTILISEE:
            raise Refus("Personne à bord ne la comprend : il faut l'installer au port.")
        self.installees.add(id_)
        return {"type": t.installation, "heures": t.heures_installation(), "cible": t.cible}

    def effets(self):
        """{grandeur: % cumulé}. Une technologie seulement utilisée donne la moitié de ses avantages, et tous ses défauts."""
        total = {}
        for id_ in self.installees | {x for x in self.etats if TECHNOS[x].installation == "monde"}:
            if TECHNOS[id_].palier == 0 and TECHNOS[id_].domaine in BRANCHES_DEPART:
                continue  # l'état de départ du vaisseau, déjà compté dans ses tuiles
            for cle, v in self.arbre.technos[id_].vaisseau.items():
                if self.etats[id_] == UTILISEE and favorable(cle, v):
                    v /= 2
                total[cle] = total.get(cle, 0) + v
        return total

    def propositions(self, nombre=5):
        """Une courte sélection à étudier, au plus deux génériques et deux par branche. Change chaque mois."""
        r = Random(f"{self.arbre.graine}|propositions|{self.monde.mois}|{len(self.etats)}")
        candidates = [t for t in self.visibles() if self.etats.get(t, 0) < COMPRISE and t not in self.file and t not in self.echecs
                      and not any(self.etats.get(x) for x in TECHNOS[t].exclut)]
        r.shuffle(candidates)
        candidates.sort(key=lambda t: not self.monde.connue(t))
        choix, generiques, branches = [], 0, {}
        for t in candidates:
            d = TECHNOS[t].domaine
            if len(choix) < nombre and branches.get(d, 0) < 2 and not (TECHNOS[t].generique and generiques >= 2):
                choix.append(t)
                generiques += TECHNOS[t].generique
                branches[d] = branches.get(d, 0) + 1
        return choix
