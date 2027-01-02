"""Une partie : la même matière, un arbre différent.

Ce qui ne bouge jamais : les prérequis écrits dans donnees/.
Ce que la graine décide : laquelle des voies possibles mène à une technologie, quelques détours en
plus, ce qui aide la recherche, son coût, les impasses, ce que le monde sait déjà au départ, la
filière de la première nef, et la façon dont les branches cachées se révèlent.
"""

from dataclasses import replace
from functools import cached_property
from random import Random

from .catalogue import DONNEES, SPECIFIQUES, TECHNOS

HEURES = (20, 60, 120, 220, 400, 800)
CHANCE_IMPASSE = 0.35
CHANCE_DETOUR = 0.25
CHANCE_CONNUE = 0.4          # une technologie récente (palier 2) est déjà maîtrisée quelque part au départ ; au-delà, rien ne l'est
CHANCE_GENERIQUE = 0.5       # un générique de premier rang est déjà courant au départ
# Les armes n'arrivent pas dans le même ordre d'une partie à l'autre : une partie de ce que l'on croirait acquis au départ
# manque encore, et chaque filière militaire avance à son rythme. Rien de tout cela ne touche la voie des étoiles.
DOMAINES_ARMES = ("armement", "defense", "guerre_electronique", "drones")
ARMES_ACQUISES = ("antimissile", "guidage_autonome", "tir_rapproche")
CHANCE_ARME_CONNUE = {1: 0.7, 2: 0.4}
RYTHME = 3                   # de trois fois plus lent à trois fois plus rapide que la moyenne
FILIERES = ("nef_fusion", "nef_laser", "nef_fragments", "nef_hybride")

# Branches ouvertes à la prise de commandement ; les autres se découvrent.
BRANCHES_DEPART = ("energie", "propulsion", "chaleur", "materiaux", "structure", "fabrication", "survie", "medecine", "equipage", "capteurs", "transmissions", "calcul", "commerce")
# branche cachée : (technologies qui peuvent la révéler, fait de jeu qui la révèle aussi).
# La partie retient deux technologies de chaque liste.
REVELATIONS = {
    "eva": (("coque_modulaire", "sauvetage_capsule", "double_coque", "ancrage_impact"), "sortie"),
    "cryptographie": (("balises_communes", "conteneurs", "relais_lagrange", "assurance_risque"), "message_douteux"),
    "identification": (("radio_longue_portee", "balises_communes", "signature_numerique", "liaison_laser", "analyse_signaux"), "contact_inconnu"),
    "temoignage": (("horloges_atomiques", "relais_lagrange", "balises_communes", "telemedecine"), "message_douteux"),
    "robotique": (("atelier_flexible", "titane", "impression_metal", "coque_modulaire"), "chantier"),
    "ia": (("simulateur_bord", "calculateurs_massifs", "simulation_multiphysique", "delestage"), "ia_rencontree"),
    "agronomie": (("compagnonnage", "sauvetage_capsule", "cryogenie_medicale", "colle_tissulaire"), "escale_mars"),
    "extraction": (("alliage_refractaire", "titane", "recyclage_metaux", "structures_treillis"), "escale_ceinture"),
    "geologie": (("capture_asteroide", "extraction_glace", "raffinage_solaire", "extraction_regolithe"), "escale_ceinture"),
    "diplomatie": (("assurance_risque", "ports_francs", "entrepots_orbitaux", "relais_prives"), "personnalite"),
    "societe": (("compagnonnage", "mediation", "protocole", "polyvalence"), "crise_politique"),
    "abordage": (("coque_modulaire", "sauvetage_capsule", "propulseur_dorsal", "sas_rapide"), "epave"),
    "defense": (("ancrage_impact", "double_coque", "delestage", "polyvalence"), "attaque"),
    "armement": (("tir_rapproche", "blindage_reactif", "manoeuvre_evasive", "ecran_debris", "discipline_navale"), "attaque"),
    "guerre_electronique": (("signature_numerique", "crypto_post_quantique", "antenne_reseau", "emission_furtive"), "attaque"),
    "physique": (("films_minces", "graphene", "interferometrie", "terres_rares"), "laboratoire"),
    "genetique": (("medecine_personnalisee", "agronomie_precision", "colle_tissulaire", "serre"), "epidemie"),
    "corps": (("reanimation", "medecine_long_cours", "chirurgie_robotisee", "realite_immersive"), "amputation"),
    "colonies": (("droit_commercial", "credit_distant", "entrepots_orbitaux", "coque_gonflable"), "colons"),
    "drones": (("robots_entretien", "sondes_eclaireuses", "guidage_autonome", "salve_coordonnee", "pont_automatise"), "drone_croise"),
    "equipe_rouge": (("piege_numerique", "systeme_cloisonne", "logiciel_prouve", "leurres_actifs"), "piratage_subi"),
    "interstellaire": (("voile_solaire", "assistance_gravitationnelle", "interferometrie", "migration_organisee"), "escorte_nef"),
}
# Déjà à bord au départ, mais personne ne sait vraiment les refaire.
A_BORD = ("fusion", "moteur_fusion", "tuyere_magnetique", "amarrage_automatique")

# Les sauvegardes reconstruisent les connaissances de 2155 et les travaux de
# recherche à partir de la graine. Les nouvelles séries sont tirées à part et
# restent à découvrir, afin de conserver ces données dans les parties reprises.
GENERIQUE_HERITAGE = frozenset(
    ligne for ligne in (DONNEES / "generiques_heritage.cfg").read_text(encoding="utf-8").splitlines()
    if ligne and not ligne.startswith("#")
)
AJOUTS_GENERIQUES = {t for t, techno in TECHNOS.items() if techno.generique and t not in GENERIQUE_HERITAGE}


def _ordre():
    """Tous les identifiants, chacun après tout ce dont il pourrait dépendre. Refuse les cycles."""
    vus, ordre = {}, []

    def visiter(t):
        if vus.get(t) == 1:
            raise ValueError(f"cycle de prérequis autour de {t}")
        if t in vus:
            return
        vus[t] = 1
        for groupe in TECHNOS[t].requis:
            for r in groupe:
                visiter(r)
        vus[t] = 2
        ordre.append(t)

    for t in sorted(TECHNOS, key=lambda t: (TECHNOS[t].extension, t in AJOUTS_GENERIQUES, TECHNOS[t].palier, t)):
        visiter(t)
    return ordre


ORDRE = _ordre()


class Arbre:
    def __init__(self, graine):
        self.graine = str(graine)
        r = Random(f"arbre|{graine}")
        self.filiere = r.choice(FILIERES)
        self.technos = {}        # id : Techno, avec des prérequis tranchés
        self.requis = {}         # id : prérequis de cette partie
        self.detours = {}        # id : prérequis ajouté par la partie
        self.aides = {}          # id : technologies qui raccourcissent l'étude
        self.heures = {}
        self.impasses = set()    # la piste ne mène nulle part, on ne l'apprend qu'en essayant
        self.fermees = set()     # plus aucun chemin n'y mène dans ce monde
        par_domaine = {}
        for id_ in ORDRE:
            t = TECHNOS[id_]
            tirage = Random(f"arbre|{graine}|{id_}") if t.extension or id_ in AJOUTS_GENERIQUES else r
            if t.impasse_possible and tirage.random() < CHANCE_IMPASSE:
                self.impasses.add(id_)
            perdues = self.impasses | self.fermees
            choisis, sans_issue = [], id_ in FILIERES and id_ != self.filiere
            for groupe in t.requis:
                libres = [x for x in groupe if x not in perdues]
                sans_issue |= not libres
                choisis.append(tirage.choice(libres or groupe))
            choisis = list(dict.fromkeys(choisis))
            if sans_issue:
                self.fermees.add(id_)
                self.impasses.discard(id_)
            voisins = [x for x in par_domaine.get(t.domaine, ()) if x not in choisis and x not in perdues and TECHNOS[x].palier]
            plus_simples = [x for x in voisins if TECHNOS[x].palier < t.palier and not set(TECHNOS[x].exclut)]
            if plus_simples and (t.generique and t.palier > 1 or not t.generique and t.palier > 1 and tirage.random() < CHANCE_DETOUR):
                self.detours[id_] = tirage.choice(plus_simples)
                choisis.append(self.detours[id_])
            self.requis[id_] = tuple(choisis)
            aides = [x for x in voisins if x not in choisis]
            self.aides[id_] = tuple(tirage.sample(aides, min(len(aides), tirage.randint(0, 2)))) if t.palier else ()
            self.heures[id_] = round(HEURES[t.palier] * tirage.uniform(0.8, 1.25) * (0.4 if t.generique else 1))
            if t.generique:
                ampleur = tirage.choice((1, 2, 2, 3))  # les effets de base sont pairs
                t = replace(t, vaisseau={k: v * ampleur // 2 for k, v in t.vaisseau.items()})
            elif not t.extension:
                # Une extension ne change ni les détours ni les aides des autres entrées.
                par_domaine.setdefault(t.domaine, []).append(id_)
            self.technos[id_] = t
        self.revelations = {b: tuple(r.sample(candidats, 2)) for b, (candidats, _) in REVELATIONS.items()}
        self._militaires(Random(f"armes|{graine}"))
        self.connues_2155 = self._connues(r)

    def _militaires(self, r):
        """Le retard et le rythme de chaque technologie militaire dans cette partie."""
        etoiles = {x for t in TECHNOS if TECHNOS[t].domaine == "interstellaire" for x in self.ancetres(t)}
        gardees = etoiles.union(ARMES_ACQUISES, *(self.ancetres(t) for t in ARMES_ACQUISES))
        libres = [t for t in ORDRE if TECHNOS[t].domaine in DOMAINES_ARMES and TECHNOS[t].palier and not TECHNOS[t].generique and t not in gardees]
        ajouts = [t for t in libres if TECHNOS[t].extension]
        libres = [t for t in libres if not TECHNOS[t].extension]
        self.rythme = {t: RYTHME ** r.uniform(-1, 1) for t in libres}
        self.en_retard = {t for t in libres if r.random() > CHANCE_ARME_CONNUE.get(TECHNOS[t].palier, 1)}   # le monde ne les a pas encore au départ
        for t in ajouts:
            self.rythme[t] = RYTHME ** Random(f"armes|{self.graine}|{t}").uniform(-1, 1)

    def _connues(self, r):
        connues = set()
        for id_ in ORDRE:
            t = self.technos[id_]
            if t.extension or id_ in AJOUTS_GENERIQUES or id_ in self.fermees | self.impasses or not set(self.requis[id_]) <= connues:
                continue
            if t.generique:
                su = t.palier == 1 and r.random() < CHANCE_GENERIQUE
            else:
                su = t.palier < 2 or t.palier == 2 and t.domaine != "interstellaire" and r.random() < CHANCE_CONNUE
                su = su and id_ not in self.en_retard
            if su:
                connues.add(id_)
        return frozenset(connues)

    @cached_property
    def suites(self):
        """id : ce que la technologie ouvre dans cette partie."""
        s = {t: [] for t in TECHNOS}
        for t, requis in self.requis.items():
            for x in requis:
                s[x].append(t)
        return s

    def ancetres(self, id_):
        vus, a_voir = set(), [id_]
        while a_voir:
            for x in self.requis[a_voir.pop()]:
                if x not in vus:
                    vus.add(x)
                    a_voir.append(x)
        return vus


__all__ = ["Arbre", "SPECIFIQUES", "TECHNOS"]
