"""Le pont entre la partie et l'arbre des technologies (paquet technologies/).

L'arbre décide de ce qui existe, de ce que l'on découvre et de ce que cela vaut.
Ici, on le sauvegarde, on y fait travailler l'équipage et l'on traduit ses effets.
"""

from functools import lru_cache

from technologies.bord import UTILISEE, Bord
from technologies.catalogue import TECHNOS
from technologies.monde import Monde
from technologies.partie import Arbre

from . import contenu as C
from .histoire import tirage

# Tuile visée par une installation, quand son nom diffère ici.
CIBLES = {"arme": ("arme", "antimissile"), "baie": ("hangar",), "combinaison": ("sas",), "moteur": tuple(k for k, t in C.TUILES.items() if t.keys() & {"poussee", "jet", "lateral"}),
          "reservoir": tuple(k for k, t in C.TUILES.items() if k.startswith("reservoir"))}


def cibles(techno):
    """Les tuiles dont une suffit pour installer. Un effet « tuile.champ » désigne la sienne."""
    t = TECHNOS[techno]
    if not t.cible:
        return ()
    exactes = {k.partition(".")[0] for k in t.vaisseau if "." in k} & set(C.TUILES)
    return tuple(sorted(exactes)) or CIBLES.get(t.cible, (t.cible,))


NIVEAUX = {"equipement": 2, "reseau": 2, "carlingue": 3}   # chantier nécessaire
# Port : (part de l'offre mondiale que l'on y trouve au début de la partie, en %, champs dont il est spécialiste).
PORTS = {
    "Terre": (75, ("medecine", "genetique", "calcul", "cryptographie", "diplomatie", "societe", "temoignage")),
    "Lune": (60, ("structure", "fabrication", "commerce", "transmissions", "identification", "robotique")),
    "Vénus": (40, ("physique", "materiaux", "chaleur", "ia", "corps")),
    "Mars": (50, ("agronomie", "survie", "energie", "colonies", "propulsion")),
    "Ceinture": (35, ("extraction", "geologie", "eva", "abordage", "drones", "equipe_rouge")),
}
BORNES = (-60, 150)  # un cumul de petites améliorations ne donne jamais un vaisseau gratuit


@lru_cache(maxsize=8)
def _arbre(graine):
    return Arbre(graine)


@lru_cache(maxsize=64)
def _depart(graine):
    """Effets de ce qui est à bord le premier jour : ils sont déjà dans les tuiles."""
    return Bord(Monde(_arbre(graine))).effets()


@lru_cache(maxsize=64)
def installees_au_depart(graine):
    """Ce que tout vaisseau porte déjà au début de la partie."""
    return frozenset(Bord(Monde(_arbre(graine))).installees)


def nouveau(graine, equipage):
    return Bord(Monde(_arbre(graine)), sorted(equipage))


def exporter(b):
    m = b.monde
    deja = m.arbre.connues_2155
    return {"debut": m.debut, "mois": m.mois, "connues": {k: list(v) for k, v in m.connues.items() if k not in deja}, "impasses": sorted(m.impasses),
            "soutiens": sorted(m.soutiens), "nefs": [dict(n, atouts=list(n["atouts"])) for n in m.nefs],
            "branches": sorted(b.branches), "etats": b.etats, "detenteurs": {k: sorted(v) for k, v in b.detenteurs.items()}, "installees": sorted(b.installees),
            "file": b.file, "reste": b.reste, "echecs": sorted(b.echecs), "pistes": sorted(b.pistes), "apercues": sorted(b.apercues)}


def importer(graine, d):
    b = nouveau(graine, ())
    m = b.monde
    m.debut = d.get("debut", 2155)   # avant que la date de départ ne soit écrite
    m.mois, m.impasses, m.soutiens = d["mois"], set(d["impasses"]), set(d["soutiens"])
    m.connues.update({k: tuple(v) for k, v in d["connues"].items()})
    m.nefs = [dict(n, atouts=tuple(n["atouts"])) for n in d["nefs"]]
    m._eligibles = m._calculer_eligibles()
    b.branches, b.etats, b.file, b.reste = set(d["branches"]), dict(d["etats"]), list(d["file"]), dict(d["reste"])
    b.detenteurs = {k: set(v) for k, v in d["detenteurs"].items()}
    b.installees, b.echecs, b.pistes, b.apercues = (set(d[k]) for k in ("installees", "echecs", "pistes", "apercues"))
    return b


def effets(b):
    """{grandeur: %} gagnés depuis le départ."""
    depart, total = _depart(b.arbre.graine), b.effets()
    return {k: e for k in sorted({*total, *depart}) if (e := max(BORNES[0], min(BORNES[1], round(total.get(k, 0) - depart.get(k, 0), 1))))}


def prix(id_):
    """Crédits relationnels demandés par la faction du port ; un logiciel s'achète, lui, en crédits (voir prix_licence)."""
    t = TECHNOS[id_]
    return max(2, 5 * t.palier // (2 if t.generique else 1))


def prix_licence(id_):
    """Crédits d'une licence logicielle ; None pour ce qui n'est pas un logiciel."""
    t = TECHNOS[id_]
    return max(100, 300 * t.palier // (2 if t.generique else 1)) if t.installation == "logiciel" else None


def rang(id_):
    """Grade à partir duquel un port accepte de vendre la technologie."""
    return max(0, min(3, TECHNOS[id_].palier - 1))


def composants(id_):
    t = TECHNOS[id_]
    return {"equipement": 2 + t.palier, "reseau": 4 + t.palier, "carlingue": 10 * max(1, t.palier), "reglage": 1}.get(t.installation, 0)


def en_vente(b, id_, lieu):
    """Ce port en dispose-t-il aujourd'hui ? L'offre dépend du lieu et s'élargit avec les années."""
    if not b.monde.disponible(id_, lieu):
        return False
    if b.monde.connues[id_][1] == lieu:
        return True  # née ici
    base, specialites = PORTS[lieu]
    part = base + 40 * (TECHNOS[id_].domaine in specialites) - 12 * (TECHNOS[id_].palier - 1) + b.monde.mois / 6
    return tirage(b.arbre.graine, "port", lieu, id_) % 100 < part


def offre(b, lieu):
    """Ce que le bord connaît de nom, n'a pas, et peut obtenir ici."""
    return [k for k in b.visibles() if not b.etats.get(k) and TECHNOS[k].palier and en_vente(b, k, lieu)]


def au_contrat(b, domaines, lieu):
    """La mise à jour qu'un contrat livre dans ce port, ou None. Seul un logiciel peut arriver ainsi, et jamais une pièce."""
    candidates = [k for k, t in TECHNOS.items() if t.installation == "logiciel" and t.domaine in domaines and t.palier and not b.etats.get(k)
                  and en_vente(b, k, lieu) and not any(b.etats.get(x) for x in t.exclut)]
    return min(candidates, key=lambda k: (TECHNOS[k].generique, TECHNOS[k].palier, k), default=None)


def mettre_a_jour(b, id_):
    """Livrée et installée, mais personne à bord ne sait vraiment ce qu'elle fait."""
    b.etats[id_] = UTILISEE
    b.installees.add(id_)


def nef(b):
    """La première nef : sa filière, sa vitesse, son arrivée."""
    return b.monde.nefs[0]


def retarder_nef(b, annee):
    """La nef part quand son escorte est prête, jamais avant."""
    n = nef(b)
    ecart = max(0, round(annee - n["depart"], 1))
    n["depart"], n["arrivee"] = round(n["depart"] + ecart, 1), round(n["arrivee"] + ecart, 1)
