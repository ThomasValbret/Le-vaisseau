"""Lit les sauvegardes du chantier, sans dépendre de son code, sauf pour ce que valent les gens : pour les dessiner ou les emmener au combat."""

import json
from pathlib import Path

from chantier.interventions import exposer
from chantier import munitions as MU
from chantier.personnes import au_combat
from chantier.operateurs import METIERS, PROFANE

from .moteur import Partie, clamp

# Tuile dont l'état moyen donne celui d'un module du combat. Le réacteur à fission tient la place du réacteur à fusion.
TUILE_DU_MODULE = {"reacteur": "reacteur", "vie": "recycleur", "passerelle": "pilotage", "com": "transmissions", "infirmerie": "medical"}
EQUIVALENTS = {"reacteur": ("reacteur", "reacteur_fission")}
EN_MARCHE = 300      # sous cet état, une tuile ne sert plus, comme au chantier
DRONE = 500          # état d'un hangar que représente chacun de ses deux drones


class SauvegardeIllisible(ValueError):
    """Le fichier n'est pas un vaisseau construit au chantier."""


def _nom(fichier):
    return Path(fichier).stem if fichier else "La Parole"


def _plan_visible(v):
    """Les références de composants sont propres à la sauvegarde de carrière."""
    return {**v, "tuiles": [{k: valeur for k, valeur in t.items() if k != "composant_id"}
                           for t in v["tuiles"]]}


def lire_plan(fichier):
    """Lit un vaisseau sur le disque ; None : le vaisseau de départ. Voir verifier()."""
    lu = verifier(_charger(fichier), _nom(fichier))
    lu["plan"] = _plan_visible(lu["plan"])
    return lu


def _charger(fichier):
    """fichier None : une partie neuve, donc toujours le vaisseau de départ d'aujourd'hui, jamais une copie qui vieillit."""
    if fichier is None:
        from chantier.carriere import Carriere
        d = Carriere("parole").exporter()
        d["vaisseau"] = _plan_visible(d["vaisseau"])
        return d
    try:
        return json.loads(Path(fichier).read_text(encoding="utf-8"))
    except OSError as e:
        raise SauvegardeIllisible(f"Impossible de lire {fichier} : {e.strerror}.") from e
    except ValueError as e:
        raise SauvegardeIllisible(f"{fichier} n'est pas un vaisseau du chantier.") from e


def verifier(d, fichier="partie"):
    """Lit un vaisseau exporté, seul ou dans une sauvegarde du chantier, et vérifie ce que la page en dessine."""
    try:
        v = d.get("vaisseau", d)
        if v["version"] != 1:
            raise SauvegardeIllisible(f"Version de vaisseau inconnue : {v['version']}.")
        largeur, hauteur, pieces = v["largeur"], v["hauteur"], v["compartiments"]
        if not (0 < largeur <= 1000 and 0 < hauteur <= 1000):
            raise SauvegardeIllisible("Dimensions du vaisseau impossibles.")
        for i, c in enumerate(pieces):
            if c["cle"] != i or not isinstance(c["nom"], str) or not isinstance(c["modules"], list):
                raise SauvegardeIllisible(f"Compartiment {i} illisible.")
        for t in v["tuiles"]:
            c = t["compartiment"]
            if not (isinstance(t["x"], int) and isinstance(t["y"], int) and 0 <= t["x"] < largeur and 0 <= t["y"] < hauteur and isinstance(t.get("z", 0), int) and 0 <= t.get("z", 0) < v.get("etages", 1)
                    and t["couche"] in ("structure", "equipement") and (c is None or 0 <= c < len(pieces))
                    and 0 <= t["etat"] <= 1000 and all(isinstance(t[k], str) for k in ("type", "nom", "materiau"))):
                raise SauvegardeIllisible(f"Tuile illisible en {t['x']}, {t['y']}.")
        postes = {nom: poste for poste, nom in sorted(d.get("postes", {}).items(), key=lambda e: e[0] != "abordage")}  # le vrai poste passe avant la charge d'abordage
        equipage = [{"nom": n, "grade": str(q.get("grade", "")), "specialite": str(q.get("specialite", "")), "poste": postes.get(n, "")}
                    for n, q in d.get("equipage", {}).items()]
    except SauvegardeIllisible:
        raise
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise SauvegardeIllisible(f"{fichier} n'est pas un vaisseau du chantier.") from e
    return {"plan": v, "equipage": equipage, "nom": str(d.get("nom") or fichier)}


def armer(fichier):
    return equiper(_charger(fichier), _nom(fichier))


def ouvrir(fichier):
    """La sauvegarde entière, vérifiée, avec un équipage : pour l'abordage."""
    d = _charger(fichier)
    equiper(d, _nom(fichier))
    return d


def tir_muet(tuiles):
    """Personne ne peut plus ordonner le tir : ni les postes de tir, ni la passerelle, qui prend leur place en visant moins bien."""
    return not MU.pointage(tuiles)


def est_du_module(type_, module):
    """Vrai si l'état de cette tuile compte dans ce module."""
    k = TUILE_DU_MODULE[module]
    return type_ in EQUIVALENTS.get(k, (k,))


def equiper(d, fichier="partie", *, exercice=True):
    """(partie, options de Combat, résumé) pour s'exercer avec un vaisseau sauvegardé."""
    lu = verifier(d, fichier)
    tuiles = lu["plan"]["tuiles"]
    effets = d.get("vaisseau", d).get("effets", {})
    if not isinstance(effets, dict) or not all(isinstance(v, (int, float)) for v in effets.values()):
        raise SauvegardeIllisible(f"{fichier} : effets des technologies illisibles.")
    if not lu["equipage"]:
        raise SauvegardeIllisible(f"{fichier} ne contient pas d'équipage : il faut une partie sauvegardée au chantier.")

    effets = exposer(d.get("graine", "exercice"), tuiles, effets)   # une copie piégée ouvre le bord à l'adversaire

    def nombre(type_):
        return sum(t["type"] == type_ and t["etat"] >= EN_MARCHE for t in tuiles)

    p = None
    if exercice:
        p = Partie(d.get("graine", "exercice"))
        for module in TUILE_DU_MODULE:
            etats = [t["etat"] for t in tuiles if est_du_module(t["type"], module)]
            p.modules[module] = sum(etats) // len(etats) if etats else 0
        try:
            fatigue = clamp(int(10 * d.get("vie", {}).get("fatigue", 20)))
            modele = p.equipage[1]
            p.equipage = {}
            for uid, (nom, q) in enumerate(d["equipage"].items(), 1):
                metier, talent = q["specialite"], clamp(int(q["competence"]))
                p.equipage[uid] = {**modele, "nom": nom, "role": metier, "fatigue": fatigue, "confiance": clamp(int(q.get("confiance", 550))),
                                   "competences": {"technique": clamp(au_combat(q, "technique", int(q["technique"]))),
                                                   **{k: clamp(au_combat(q, k, talent if metier in m else PROFANE)) for k, m in METIERS.items()}}}
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            raise SauvegardeIllisible(f"{fichier} : équipage illisible.") from e
        p.ordres = {uid: ("repos", None, False) for uid in p.equipage}
        p.liens = {(a, b): 500 for a in p.equipage for b in p.equipage if a != b}
    postes = d.get("postes", {})
    cyber = "equipe_rouge" if postes.get("equipe_rouge") and nombre("baie_intrusion") else "hacker" if postes.get("hacker") or postes.get("equipe_rouge") else "aucun"
    muet = tir_muet(tuiles)   # personne ne peut plus ordonner le tir
    options = {"cyber": cyber, "drones": sum(min(2, (t["etat"] + DRONE // 2) // DRONE) for t in tuiles if t["type"] == "hangar" and t["etat"] >= EN_MARCHE), "effets": effets, "bouclier": bool(nombre("bouclier")),
               **MU.reserve(tuiles, d.get("vie"), effets.get("missiles", 0)), "pointage": MU.pointage(tuiles), "guidage": MU.guidage(tuiles), "tourelles": 0 if muet else nombre("arme"),
               "armement": bool(postes.get("armement"))}
    if (((d.get("vie") or {}).get("quarts") or {}).get("atelier") or {}).get("drones"):
        from .escadrille import embarques
        options["drones"] = len(embarques(d))
    resume = [f"{len(lu['equipage'])} personnes", f"{options['drones']} drones" if options["drones"] else "aucun drone (il faut un hangar)",
              f"{options['missiles']} missiles", f"{options['antimissiles']} antimissiles", f"tourelles : {options['tourelles']}", "bouclier magnétique" if options["bouclier"] else "pas de bouclier",
              {"aucun": "aucun hacker", "hacker": "un hacker", "equipe_rouge": "une équipe rouge"}[cyber]]
    return p, options, {"nom": lu["nom"], "resume": ", ".join(resume)}
