"""La civilisation : elle découvre, elle adopte, et elle envoie des nefs vers les étoiles.

Rien n'a de date fixée. Chaque mois, toute technologie dont les prérequis sont connus a une petite
chance d'être découverte. Ses effets sur le monde montent ensuite avec son adoption.
"""

from math import sqrt
from random import Random

from .conditions import CADRES, CONDITIONS, remplies
from .catalogue import CAMPS, TECHNOS
from .partie import ORDRE

DEBUT = 2155
LIEUX = ("Terre", "Lune", "Vénus", "Mars", "Ceinture")
FOYERS = (50, 10, 5, 25, 10)   # sur cent découvertes d'avant le jeu, ou sans société pour en décider : où elles sont nées
# Durée moyenne d'attente avant découverte, en mois, selon le palier.
ATTENTE = {0: 1, 1: 80, 2: 200, 3: 360, 4: 440, 5: 480}
ATTENTE_ETOILES = {5: 140}  # la voie interstellaire, et tout ce qui y mène, a un programme et un budget à elle
ATTENTE_ETOILES_PROCHE = 80
AIDE = 1.4                  # chaque aide connue du monde
SOUTIEN = 3                 # le joueur, ou une faction, pousse un projet
ADOPTION = 36               # mois pour qu'une découverte produise tous ses effets
DIFFUSION = {0: 0, 1: 6, 2: 12, 3: 18, 4: 30, 5: 48}  # mois avant d'être vendue hors de son lieu d'origine

# Distances en années-lumière. Depuis Alpha du Centaure : calculées avec les positions des étoiles.
CENTAURE = 4.34
MONDES_VOISINS = (  # (étoile, depuis le Soleil, depuis Alpha du Centaure) ; planètes déjà connues en 2026
    ("l'étoile de Barnard", 5.96, 6.5), ("Epsilon Indi", 11.87, 9.7), ("Ross 128", 11.01, 10.4), ("Gliese 887", 10.72, 10.4),
)
# Deux d'entre elles connues dès 2155 donnent 1 % de la lumière en plus à la première nef, quatre 2 %.
ATOUTS_DEPART = ("bouclier_poussiere", "fusion_d_he3", "fusion_compacte", "conversion_directe", "striction_magnetique", "fusion_inertielle", "nanotubes", "voile_magnetique")
# On ne lance pas de nef à 50 % de la lumière avant de savoir comment la première est arrivée.
ATTEND_ARRIVEE = ("nef_demi_lumiere",)
# Encore théoriques en 2026, et pour longtemps : aucun budget n'y mène plus tôt.
PAS_AVANT = {"magnetovoile_poussee": 2180, "poussee_projectiles": 2185, "collecteur_interstellaire": 2215, "fusee_photonique": 2230, "moteur_trou_noir": 2250}
CONSTRUCTION = (5, 9)       # années de chantier d'une nef


def duree(distance, vitesse):
    """Années de voyage vues des mondes : croisière, plus trois ans perdus à accélérer et à freiner."""
    return distance / vitesse + 3


def duree_a_bord(distance, vitesse):
    """Années vécues par l'équipage pendant la croisière (relativité restreinte)."""
    return distance / vitesse * sqrt(1 - vitesse ** 2)


class Monde:
    def __init__(self, arbre):
        self.arbre, self.mois = arbre, 0
        self.connues = {}        # id : (mois, lieu)
        self.impasses = set()    # impasses reconnues publiquement
        self.soutiens = set()
        self.elan = None         # (id) -> multiplicateur : politique, finances, éducation et idées pressent ou freinent une recherche, voir societe/
        self.berceau = None      # (id, hasard) -> lieu où la découverte se fait, voir societe/
        self.cadre = None        # (lieu) -> lois et ressources qui y valent, voir conditions.py et societe/
        self.acces = None        # (id, lieu, mois de découverte) -> bool : les organisations décident, voir societe/
        r = Random(f"monde|{arbre.graine}")
        for id_ in ORDRE:
            if id_ in arbre.connues_2155:
                # Depuis longtemps pour les plus simples, récemment et en un seul lieu pour le palier 2.
                recul = 600 if TECHNOS[id_].palier < 2 else Random(f"{arbre.graine}|recul|{id_}").randint(0, 24)
                self.connues[id_] = (-recul, self._lieu(id_))
        self._vers_les_etoiles = {t for t in TECHNOS if TECHNOS[t].domaine == "interstellaire"} | arbre.ancetres("nef_99")
        self.nefs = [self._premiere_nef(r)]
        self._eligibles = self._calculer_eligibles()

    @property
    def annee(self):
        return DEBUT + self.mois / 12

    # --- Découvertes ------------------------------------------------------------------

    def connue(self, id_):
        return id_ in self.connues

    def disponible(self, id_, lieu):
        """Peut-on l'obtenir ici ? Tout de suite là où elle est née, plus tard ailleurs."""
        if id_ not in self.connues:
            return False
        mois, origine = self.connues[id_]
        if self.acces and lieu != origine:
            return self.acces(id_, lieu, mois)
        return lieu == origine or self.mois - mois >= DIFFUSION[TECHNOS[id_].palier]

    def _calculer_eligibles(self):
        a = self.arbre
        return [t for t in ORDRE if t not in self.connues and t not in a.fermees and t not in self.impasses and all(x in self.connues for x in a.requis[t])]

    def nouvelle_arrivee(self):
        """L'année où le système solaire apprend l'arrivée de la première nef."""
        return self.nefs[0]["arrivee"] + CENTAURE

    def _lieu(self, id_):
        """Où elle est née. Un tirage par technologie : en ajouter une au catalogue ne déplace pas les autres."""
        r = Random(f"{self.arbre.graine}|naissance|{id_}")
        lieu = self.berceau(id_, r) if self.berceau else r.choices(LIEUX, FOYERS)[0]
        if id_ in self.arbre.connues_2155:
            return lieu
        permis = self.lieux_permis(id_)
        return lieu if lieu in permis or not permis else r.choices(permis, [FOYERS[LIEUX.index(x)] for x in permis])[0]

    def lieux_permis(self, id_):
        """Là où les lois et les ressources permettent de la découvrir."""
        if id_ not in CONDITIONS:
            return list(LIEUX)
        return [x for x in LIEUX if remplies(id_, self.cadre(x) if self.cadre else CADRES[x])]

    def chance(self, id_):
        """Chance d'être découverte ce mois-ci. Rien ne remplace un prérequis, ni n'avance une date plancher."""
        if not all(x in self.connues for x in self.arbre.requis[id_]) or self.annee < PAS_AVANT.get(id_, 0) or id_ in ATTEND_ARRIVEE and self.annee < self.nouvelle_arrivee() or not self.lieux_permis(id_):
            return 0
        t = TECHNOS[id_]
        c = 1 / (ATTENTE_ETOILES.get(t.palier, ATTENTE_ETOILES_PROCHE) if id_ in self._vers_les_etoiles else ATTENTE[t.palier]) * self.arbre.rythme.get(id_, 1)
        for x in self.arbre.aides[id_]:
            if x in self.connues:
                c *= AIDE
        if self.elan:
            c *= self.elan(id_)
        return min(1, c * (SOUTIEN if id_ in self.soutiens else 1))

    def decouvrir(self, id_, lieu=None):
        """Le monde apprend une technologie ; aussi quand le vaisseau publie ce qu'il a trouvé seul."""
        if id_ in self.connues or id_ in self.arbre.impasses | self.arbre.fermees:
            return
        r = Random(f"{self.arbre.graine}|decouverte|{id_}")
        self.connues[id_] = (self.mois, lieu or self._lieu(id_))
        vitesse = TECHNOS[id_].monde.get("croisiere")
        if vitesse and vitesse / 100 > max(n["vitesse"] for n in self.nefs):
            suivante = self._nef_suivante(vitesse / 100, r)  # peut remplacer la liste : les nefs encore à quai sont abandonnées
            self.nefs.append(suivante)
        self._eligibles = self._calculer_eligibles()

    def avancer(self, mois=1):
        """Rend les nouvelles du monde : [(« découverte » | « impasse », identifiant)]."""
        nouvelles = []
        for _ in range(mois):
            self.mois += 1
            r = Random(f"monde|{self.arbre.graine}|{self.mois}")
            for id_ in [t for t in self._eligibles if r.random() < self.chance(t)]:
                if id_ in self.arbre.impasses:
                    self.impasses.add(id_)
                    self._eligibles.remove(id_)
                    nouvelles.append(("impasse", id_))
                else:
                    self.decouvrir(id_)
                    nouvelles.append(("découverte", id_))
        return nouvelles

    # --- Effets -----------------------------------------------------------------------

    def effets(self):
        """{variable: points} depuis 2155. Ce que l'on savait déjà en 2155 fait partie du décor."""
        total = {}
        for id_, (mois, _) in self.connues.items():
            if id_ in self.arbre.connues_2155:
                continue
            part = min(1, (self.mois - mois) / ADOPTION)
            for cle, v in TECHNOS[id_].monde.items():
                if cle != "croisiere":
                    total[cle] = total.get(cle, 0) + v * part
        return total

    def camps(self):
        """{camp: élan} : à qui l'époque donne raison."""
        effets = self.effets()
        return {c: sum(p * effets.get(k, 0) for k, p in poids.items()) for c, poids in CAMPS.items()}

    # --- Les nefs ---------------------------------------------------------------------

    def _premiere_nef(self, r):
        atouts = [t for t in ATOUTS_DEPART if t in self.connues]
        vitesse = (TECHNOS[self.arbre.filiere].monde["croisiere"] + min(2, len(atouts) // 2)) / 100
        depart = DEBUT + r.randint(3, 11) / 12
        return self._nef(self.arbre.filiere, vitesse, depart, "le Soleil", "Alpha du Centaure", CENTAURE, atouts)

    def _nef(self, techno, vitesse, depart, origine, but, distance, atouts=()):
        return {"techno": techno, "vitesse": vitesse, "depart": round(depart, 1), "arrivee": round(depart + duree(distance, vitesse), 1), "origine": origine, "but": but,
                "distance": distance, "a_bord": round(duree_a_bord(distance, vitesse), 1), "atouts": tuple(atouts)}

    def _nef_suivante(self, vitesse, r):
        depart = self.annee + r.uniform(*CONSTRUCTION)
        if vitesse < 0.5:
            # Une nef plus rapide attend pour ne pas doubler la première : elle vient la renforcer.
            # Les chantiers encore à quai qu'elle rendrait inutiles sont abandonnés.
            arrivee = depart + duree(CENTAURE, vitesse)
            self.nefs = [n for n in self.nefs if n["depart"] <= self.annee or n["arrivee"] < arrivee]
            depart = max([depart] + [n["arrivee"] - duree(CENTAURE, vitesse) + 0.5 for n in self.nefs])
            return self._nef(None, vitesse, depart, "le Soleil", "Alpha du Centaure", CENTAURE)
        deja = {n["but"] for n in self.nefs}
        etoile, du_soleil, du_centaure = r.choice([m for m in MONDES_VOISINS if m[0] not in deja] or list(MONDES_VOISINS))
        du_large = "usine_centaure" in self.connues
        return self._nef(None, vitesse, depart, "Alpha du Centaure" if du_large else "le Soleil", etoile, du_centaure if du_large else du_soleil)
