"""Le catalogue : lit donnees/*.txt, y ajoute les technologies génériques.

Une ligne de donnees/ : identifiant | nom | palier | prérequis | vaisseau | civilisation

- palier : 0 (connu de tous au départ) à 5 (horizon). « ? » : la piste peut être une impasse.
  « + » après le palier : extension à découvrir, tirage indépendant des parties antérieures.
- prérequis : « a, b/c, !d » veut dire a, et b ou c (la partie tranche), et jamais à bord avec d.
- vaisseau et civilisation : une phrase, puis des effets entre crochets, en %, ou en points pour le monde.
  « moteur_ionique.duree+16 » ne touche qu'une tuile ; ses caractéristiques sont dans donnees/mecanismes.cfg.
"""

from dataclasses import dataclass, field
from pathlib import Path
import re

DONNEES = Path(__file__).parent / "donnees"

# type : (ce que c'est, faisable en voyage, heures de base). Même vocabulaire que chantier/.
INSTALLATIONS = {
    "logiciel": ("mise à jour informatique", True, 6),
    "reglage": ("petite intervention physique", True, 12),
    "equipage": ("formation ou acte médical", True, 24),
    "equipement": ("équipement à poser ou à remplacer", False, 40),
    "reseau": ("circuit qui traverse le vaisseau", False, 60),
    "carlingue": ("refonte de la carlingue", False, 240),
    "monde": ("rien à installer, l'effet vient des ports", True, 0),
}

# Effets sur le vaisseau, en %. Le booléen dit si une hausse est une bonne nouvelle.
VAISSEAU = {
    "poussee": ("poussée", True), "manoeuvre": ("manœuvre", True), "autonomie_ergols": ("autonomie en ergols", True),
    "energie": ("énergie produite", True), "chaleur": ("chaleur produite", False), "evacue": ("chaleur évacuée", True),
    "masse": ("masse", False), "resistance": ("résistance de la coque", True), "conduction": ("conduction thermique", True),
    "air": ("air", True), "eau": ("eau", True), "rations": ("durée des rations", True), "nourrit": ("récolte de la serre", True),
    "radiation": ("protection contre les radiations", True), "soin": ("soins", True), "moral": ("moral", True), "fatigue": ("fatigue", False),
    "apprentissage": ("apprentissage", True), "securite": ("sécurité à bord", True), "surveillance_bord": ("surveillance à bord", False),
    "heures": ("durée des travaux", False), "entretien": ("entretien", False), "fabrication": ("fabrication", True),
    "couts_pieces": ("prix des pièces", False), "commerce": ("revenus du commerce", True), "appuis": ("crédits relationnels", True),
    "autorite": ("autorité humaine reconnue", True), "temoignage": ("valeur du témoignage", True),
    "capteurs": ("capteurs", True), "transmission": ("transmissions", True), "discretion": ("discrétion", True),
    "brouillage": ("attaque électronique", True), "leurres": ("leurres", True), "piratage": ("résistance au piratage", True), "chiffrement": ("secret des messages", True),
    "ia": ("compétence de l'IA", True), "franchise": ("franchise de l'IA", True),
    "missiles": ("missiles", True), "energie_tir": ("armes à énergie", True), "tir": ("précision du tir", True),
    "antimissile": ("défense antimissile", True), "bouclier": ("bouclier", True),
    "endurance_g": ("accélération que le corps supporte", True), "conscience_g": ("résistance à la perte de conscience", True), "souffle_g": ("souffle sous accélération", True),
    "vaisseaux_g": ("protection du cerveau sous accélération", True), "mobilite_g": ("mobilité sous accélération", True), "tenue_g": ("tenue des fixations sous accélération", True),
}

# Effets sur la civilisation, en points. Les six premiers sont les tensions de docs/evolution.md.
MONDE = {
    "verite": "tension Vérité", "ressources": "tension Ressources", "autonomie": "tension Autonomie", "corps": "tension Corps modifiés",
    "ia": "tension Pouvoir des IA", "proxima": "tension Départ vers les étoiles",
    "colonisation": "colonisation", "demographie": "démographie", "prosperite": "prospérité", "couts": "coûts",
    "sante": "santé", "inegalites": "inégalités", "surveillance": "surveillance", "conflits": "conflits", "ecologie": "écologie",
    "croisiere": "vitesse des nefs (% de la lumière)",
}

# Ce que chaque camp politique retient d'une technologie : ses soutiens et ses opposants en découlent.
CAMPS = {
    "Fédéralistes": {"autonomie": -2, "conflits": -2, "prosperite": 1, "verite": -1},
    "Autonomistes": {"autonomie": 2, "ressources": -1, "surveillance": -1, "colonisation": 1},
    "Essaimeurs": {"proxima": 2, "colonisation": 2, "demographie": 1},
    "Humanistes": {"corps": -2, "ia": -2, "verite": -2, "inegalites": -1},
    "Transhumanistes": {"corps": 2, "ia": 1, "sante": 1},
    "Compagnies": {"prosperite": 2, "couts": -1, "inegalites": 1, "ecologie": -1},
    "Gardiens": {"ecologie": 2, "sante": 1, "conflits": -1, "ressources": -1},
    "Sécuritaires": {"surveillance": 2, "conflits": 1, "autonomie": -1},
}


@dataclass(frozen=True)
class Techno:
    id: str
    nom: str
    domaine: str
    palier: int
    requis: tuple = ()        # chaque élément est un tuple d'alternatives
    exclut: tuple = ()
    impasse_possible: bool = False
    generique: bool = False
    vaisseau: dict = field(default_factory=dict)
    monde: dict = field(default_factory=dict)
    texte_vaisseau: str = ""
    texte_monde: str = ""
    installation: str = "monde"
    cible: str | None = None  # tuile de chantier/, ou « arme », « baie », « combinaison » à venir
    extension: bool = False

    def camps(self):
        """{camp: avis}, positif si le camp soutient la technologie."""
        avis = {c: sum(poids.get(k, 0) * v for k, v in self.monde.items()) for c, poids in CAMPS.items()}
        return {c: a for c, a in avis.items() if a}

    def heures_installation(self):
        return round(INSTALLATIONS[self.installation][2] * (1 + self.palier / 2) * (0.5 if self.generique else 1))


def _effets(texte):
    phrase, _, codes = texte.partition("[")
    effets = {}
    for code in codes.rstrip("] ").split():
        cle, valeur = re.fullmatch(r"([a-z_.]+)=?([+-]?\d+)", code).groups()
        effets[cle] = int(valeur)
    return phrase.strip(), effets


def _installations():
    domaines, exceptions, courant = {}, {}, None
    for ligne in (DONNEES / "installations.cfg").read_text(encoding="utf-8").splitlines():
        if ligne.startswith("["):
            courant = ligne
        elif ligne and not ligne.startswith("#"):
            a, b, c = (x.strip() for x in ligne.split("|"))
            if courant == "[domaines]":
                domaines[a] = (b, None if c == "-" else c)
            else:
                exceptions.update({t: (a, None if b == "-" else b) for t in c.split()})
    return domaines, exceptions


def _lire():
    technos, noms = {}, {}
    par_domaine, exceptions = _installations()
    for fichier in sorted(DONNEES.glob("*.txt")):
        domaine = fichier.stem[3:]
        for ligne in fichier.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("#"):
                noms.setdefault(domaine, ligne[1:].strip())
                continue
            if not ligne.strip():
                continue
            id_, nom, palier, requis, v, m = (x.strip() for x in ligne.split("|"))
            if id_ in technos:
                raise ValueError(f"identifiant en double : {id_}")
            extension = palier.endswith("+")
            if extension:
                palier = palier[:-1]
                if not re.fullmatch(r"[1-5]\??", palier):
                    raise ValueError(f"palier d’extension invalide pour {id_}")
            requis = [x.strip() for x in requis.split(",") if x.strip()]
            tv, ev = _effets(v)
            tm, em = _effets(m)
            type_, cible = exceptions.get(id_, par_domaine[fichier.stem])
            technos[id_] = Techno(
                id_, nom, domaine, int(palier[0]), tuple(tuple(x.split("/")) for x in requis if x[0] != "!"), tuple(x[1:] for x in requis if x[0] == "!"),
                palier.endswith("?"), False, ev, em, tv, tm, type_, cible, extension)
    return technos, noms


SPECIFIQUES, DOMAINES = _lire()
# On finance une filière ou un domaine : chaque domaine de l'arbre est dans une filière et une seule.
FILIERES = {
    "energie": ("Énergie et propulsion", ("energie", "propulsion", "chaleur", "interstellaire", "physique")),
    "industrie": ("Matière et industrie", ("materiaux", "structure", "fabrication", "extraction", "geologie")),
    "vivant": ("Vivant", ("agronomie", "medecine", "genetique", "corps")),
    "habitat": ("Vie dans l'espace", ("survie", "equipage", "colonies", "eva")),
    "information": ("Information et machines", ("capteurs", "transmissions", "identification", "cryptographie", "calcul", "ia", "robotique")),
    "guerre": ("Guerre", ("armement", "defense", "guerre_electronique", "drones", "equipe_rouge", "abordage")),
    "societe": ("Société", ("societe", "commerce", "diplomatie", "temoignage")),
}
FILIERE = {d: f for f, (_, ds) in FILIERES.items() for d in ds}
assert sorted(d for _, ds in FILIERES.values() for d in ds) == sorted(DOMAINES)

from .generiques import generer, libelle_cible, signe_voulu  # noqa: E402  (a besoin de Techno)

TECHNOS = {**SPECIFIQUES, **generer(SPECIFIQUES, Techno)}


def libelle_effet(cle, valeur):
    """« +2 % de résistance de l'acier », ou « moral +5 % » pour une grandeur du bord."""
    if cle.startswith("agencement."):
        return f"permet de {libelle_cible(cle)}"
    if cle.endswith(".procede"):
        return f"permet de monter {libelle_cible(cle)}"
    return f"{valeur:+d} % {libelle_cible(cle)}" if "." in cle else f"{VAISSEAU[cle][0]} {valeur:+d} %"


def favorable(cle, valeur):
    """Vrai si l'effet est une bonne nouvelle pour le bord."""
    hausse_voulue = signe_voulu(cle) > 0 if "." in cle else VAISSEAU[cle][1]
    return (valeur > 0) == hausse_voulue
