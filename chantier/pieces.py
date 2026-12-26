"""Le catalogue des pièces : machines, meubles, murs, sols, plafonds et blindage, avec une même forme de fiche.

Une seule source par grandeur. TUILES (contenu.py) dit la matière, l'électricité, la chaleur, les contenances et les
performances ; `pieces.txt` ajoute la fonction, la place prise, les températures et la tenue électrique ; `recette` pèse.
Le plafond d'une pièce est le pont de l'étage du dessus. Une salle n'a pas de fiche : elle vaut ce qui la compose.
"""
from functools import lru_cache
from pathlib import Path

from fiches.fiche import Fiche, lire, traverser

from . import contenu as C

TEXTE = lire((Path(__file__).parent / "pieces.txt").read_text(encoding="utf-8"))
MATIERES = TEXTE["materiau"]
PLAQUE = TEXTE["blindage"]["plaque"]
FACE = 4.0                 # m² d'une paroi de case
EPAISSEUR_COQUE = C.TUILES["coque"]["volume"] / FACE   # la référence des chocs : une coque d'avant garde sa résistance
MM = (10, 200)             # épaisseurs d'une plaque de blindage, en millimètres
FILM = 5.0                 # W/m²/K entre l'air et une paroi
# Clés de TUILES qui sont une contenance, et ce qu'elles contiennent.
CONTIENT = {"eau": "eau", "oxygene": "oxygene", "rations": "rations", "missiles": "missiles", "antimissiles": "antimissiles", "leurres": "leurres",
            "drones": "drones", "couchages": "couchages", "passagers": "passagers"}
COMMUNES = {"symbole", "nom", "couche", "lieu", "volume", "composants", "heures", "niveau", "rang", "energie", "energie_moteurs", "chaleur", "evacue", "materiaux",
            "techno", "resistance", "regimes", "tonnes", *CONTIENT}


def genre(type_):
    return C.TUILES[type_]["couche"]


@lru_cache(maxsize=None)
def _profite(type_):
    from technologies.catalogue import TECHNOS
    return tuple(sorted(k for k, t in TECHNOS.items() if any(e.partition(".")[0] == type_ for e in t.vaisseau)))


@lru_cache(maxsize=None)
def _modele(type_, materiau):
    from .vaisseau import recette
    t, plus, matiere = C.TUILES[type_], TEXTE[genre(type_)].get(type_), C.MATERIAUX[materiau]
    if plus is None:
        raise KeyError(f"{type_} n'a pas de ligne dans chantier/pieces.txt.")
    tonnes, composants = recette(type_, materiau)
    contenance = {nom: float(t[k]) for k, nom in CONTIENT.items() if t.get(k)}
    if t.get("tonnes"):
        contenance[f"ergols:{t['carburant']}"] = t["tonnes"] * 1000.0
    consommation, production = dict(plus.get("utilise", {})), dict(plus.get("produit", {}))
    if t.get("nourrit"):
        production["rations"] = t["nourrit"] / 24
    if t.get("debit_eau"):
        production["eau"] = consommation["eau_usee"] = t["debit_eau"] / 24
    structure = t["couche"] == "structure"
    m = MATIERES[materiau]
    return Fiche(
        id=type_, nom=t["nom"], genre=t["couche"], fonction=plus["fonction"], masse=(tonnes + composants * 0.5) * 1000, volume=plus["volume"],
        contenance={**contenance, **plus.get("contient", {})}, consommation=consommation, production=production,
        electricite=float(t.get("energie", 0) or t.get("energie_moteurs", 0)), accumule=plus.get("accumule", 0.0), chaleur=float(t.get("chaleur", 0)),
        au_local=plus.get("au_local", 1.0), evacue=float(t.get("evacue", 0)) * matiere["conduction"],
        froid=plus["froid"], chaud=min(plus["chaud"], m["chaud"]) if structure else plus["chaud"], tenue=min(plus["tenue"], m["tenue"]) if structure else plus["tenue"],
        resistance=float(matiere["resistance"]), transmission=conduire([(materiau, t["volume"] / FACE)]) if structure else 0.0, materiau=materiau,
        exige=tuple(k for k in (t.get("techno"), matiere["techno"]) if k), profite=_profite(type_), informatique=bool(plus.get("informatique")),
        propre={k: v for k, v in t.items() if k not in COMMUNES})


def fiche(type_, materiau=None):
    """Le modèle du catalogue."""
    return _modele(type_, materiau or C.TUILES[type_]["materiaux"][0])


def exemplaire(tuile):
    """La pièce qui est à bord : son modèle, changé par son histoire. Son usure reste dans `etat`."""
    f = fiche(tuile["type"], tuile["materiau"])
    return f.modifiee(tuile["modifs"]) if tuile.get("modifs") else f


def version(tuile):
    """1 à la pose ; une de plus à chaque mise à jour, remplacement ou bidouillage."""
    return 1 + len(tuile.get("modifs", ()))


def blindage(materiau, mm):
    """La fiche d'une plaque de blindage pour une face de case."""
    matiere, m = C.MATERIAUX[materiau], MATIERES[materiau]
    volume = FACE * mm / 1000
    return Fiche(id="plaque", nom=f"Blindage, {matiere['nom'].lower()}, {mm} mm", genre="blindage", fonction=PLAQUE["fonction"], masse=volume * matiere["densite"] * 1000,
                 volume=volume, froid=PLAQUE["froid"], chaud=min(PLAQUE["chaud"], m["chaud"]), tenue=m["tenue"], resistance=float(matiere["resistance"]),
                 transmission=conduire([(materiau, mm / 1000)]), materiau=materiau, exige=(matiere["techno"],) if matiere["techno"] else (), propre={"epaisseur_mm": mm})


def objet(id_):
    """Une chose que l'on porte, comme une tenue d'EVA."""
    from objets.physique import physique
    p, plus = physique(id_), TEXTE["objet"][id_]
    return Fiche(id=id_, nom=p.nom, genre="objet", fonction=plus["fonction"], masse=p.masse, volume=p.litres / 1000, contenance=dict(plus.get("contient", {})),
                 froid=plus["froid"], chaud=plus["chaud"], tenue=plus["tenue"], propre={k: v for k, v in plus.items() if k in ("autonomie", "recharge", "enfiler")})


# --- Les parois ---------------------------------------------------------------------------------
def couches(tuile, resistance):
    """[(part absorbée, épaisseur)] d'une tuile frappée, blindage d'abord. resistance(materiau) : technologies comprises."""
    r = []
    b = tuile.get("blindage")
    if b:
        r.append((resistance(b["materiau"]), b["mm"] / 1000 / EPAISSEUR_COQUE))
    t = C.TUILES[tuile["type"]]
    # Seule une paroi arrête un choc par son épaisseur ; une machine encaisse comme elle peut.
    r.append((resistance(tuile["materiau"]), t["volume"] / FACE / EPAISSEUR_COQUE if t["couche"] == "structure" else 1.0))
    return r


def encaisser(force, tuile, resistance):
    """Ce que la tuile perd d'un choc de cette force."""
    return traverser(force, couches(tuile, resistance))


def conduire(epaisseurs, surface=FACE):
    """W/K à travers des couches [(matériau, mètres)], avec l'air de chaque côté."""
    return surface / (2 / FILM + sum(e / MATIERES[m]["conductivite"] for m, e in epaisseurs))


def paroi(tuile):
    """W/K que laisse passer cette paroi, blindage compris."""
    b = tuile.get("blindage")
    return conduire([(tuile["materiau"], C.TUILES[tuile["type"]]["volume"] / FACE)] + ([(b["materiau"], b["mm"] / 1000)] if b else []))


def parois(v, cases):
    """Dans un rectangle, ce que l'on blinde : les murs, ou les ponts s'il n'y a pas de mur."""
    murs = [k for k in cases if (s := v.cases.get(k, {}).get("structure")) and s["type"] in ("coque", "cloison", "porte", "sas")]
    return murs or list(cases)


def tonnes_blindage(tuile):
    b = tuile.get("blindage")
    return FACE * b["mm"] / 1000 * C.MATERIAUX[b["materiau"]]["densite"] if b else 0.0


# --- L'écran --------------------------------------------------------------------------------------
UNITES = {"eau": "L", "eau_usee": "L", "oxygene": "kg", "rations": "rations", "liquide_immersion": "L"}
NOMS = {"eau_usee": "eau usée", "oxygene": "oxygène", "combinaison": "tenues d'EVA", "liquide_immersion": "liquide d'immersion"}


def _quantites(d, par=""):
    def dire(k, n):
        if k.startswith("ergols:"):
            return f"{n / 1000:g} t d'ergols ({k.partition(':')[2]})"
        return f"{round(n, 2):g} {UNITES.get(k, '')} {NOMS.get(k, k) if k != 'rations' else ''}".replace("  ", " ").strip()
    return ", ".join(dire(k, n) + par for k, n in d.items())


def decrire(f, propres=True):
    """Les lignes d'une fiche, en clair."""
    r = [f"{f.nom} : {f.fonction}.", f"Masse {f.masse / 1000:.2f} t, volume {f.volume:g} m³" + (f", en {C.MATERIAUX[f.materiau]['nom'].lower()}" if f.materiau else "") + "."]
    if f.contenance:
        r.append(f"Contient : {_quantites(f.contenance)}.")
    if f.consommation or f.production:
        r.append("; ".join(x for x in (f.consommation and "Utilise : " + _quantites(f.consommation, " par heure"), f.production and "Produit : " + _quantites(f.production, " par heure")) if x).replace(";", " ;") + ".")
    if f.electricite or f.accumule:
        r.append("Électricité : " + ", ".join(x for x in (f.electricite and f"{'produit' if f.electricite > 0 else 'consomme'} {abs(f.electricite):g}", f.accumule and f"garde {f.accumule:g} unités × heures") if x) + ".")
    if f.chaleur or f.evacue:
        r.append("Chaleur : " + ", ".join(x for x in (f.chaleur and f"dégage {f.chaleur:g}, dont {f.chaleur * f.au_local:g} dans la pièce", f.evacue and f"jette {f.evacue:g} au-dehors") if x) + ".")
    r.append(f"Supporte : chocs {f.resistance / 10:g} %, de {f.froid:g} à {f.chaud:g} °C, surtension {f.tenue:g} sur 1000." if f.resistance else f"Supporte : de {f.froid:g} à {f.chaud:g} °C, surtension {f.tenue:g} sur 1000.")
    if f.transmission:
        r.append(f"Laisse passer {f.transmission:.0f} W par degré d'écart.")
    if f.exige:
        from technologies.catalogue import TECHNOS
        r.append("Demande : " + ", ".join(TECHNOS[k].nom for k in f.exige) + ".")
    if f.profite:
        r.append(f"{len(f.profite)} technologies peuvent l'améliorer" + (", dont des mises à jour." if f.informatique else "."))
    return r
