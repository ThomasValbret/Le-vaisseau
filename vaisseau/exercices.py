"""S'exercer au combat : le même moteur, les mêmes gens, des charges inertes.

L'exercice se joue sur une copie du bord : rien de ce qui y est touché, tiré ou tué ne l'est pour de bon. Ce qui est vrai, en revanche, c'est ce qu'il coûte
et ce que l'on y apprend. En face, nos propres drones, ou un vaisseau automatisé que loue le port. On commence là où sont les gens, sans les prévenir.
Un corps inerte lancé à plusieurs kilomètres par seconde reste un projectile : il arrive, rarement, qu'il touche.
"""
from chantier import branle_bas as BR
from chantier import objets_bord as OB
from chantier import personnes as PE
from chantier import quarts as Q
from chantier.histoire import tirage
from chantier.vaisseau import Interdit, contact

from .batiments import gabarit
from .escadrille import embarques
from .sauvegarde import equiper

CONTRE = {"drones": "nos drones", "automate": "un vaisseau automatisé"}
EN_VOL = 3               # drones que l'on fait jouer l'ennemi, au plus
LOCATION = 180           # crédits : le vaisseau automatisé et ceux qui le remettent en état
PAR_MISSILE = 12         # crédits : un propulseur vrai, une charge en béton
PAR_COMPOSANT = 4        # missiles d'exercice que l'on refait avec un lot de pièces, en route
DUREE = 120              # minutes prises à la journée, dépouillement compris
PRATIQUE = 14            # ce que l'on y gagne, voir branle_bas.py : se battre apprend plus que courir
METIER = 60              # sur 1000 : la part de ce qui lui manque que gagne celui qui tenait un pupitre
REPOS = 3                # jours avant qu'un nouvel exercice apprenne encore quelque chose à ceux des pupitres
ACCIDENT = 12            # sur 1000 : un corps inerte touche la coque
HEURT = 160              # sur 1000 : ce qu'il y laisse
SAVOIRS = {"manoeuvre": "vol", "tir": "missiles", "defense": "projectiles", "electronique": "electronique", "machines": "propulsion", "drones": "drones"}


def _drones(c):
    d = c.exporter(avec_activite=False)
    return min(EN_VOL, len(embarques(d)) or equiper(d)[1]["drones"])


def refus(c, contre):
    """Pourquoi l'on ne peut pas, ou None."""
    if contre not in CONTRE:
        return "S'exercer contre : " + ", ".join(CONTRE) + "."
    if c.vie["quarts"].get("exercice") == c.jour:
        return "Un exercice par jour suffit : l'équipage n'apprendrait plus rien."
    if BR.danger(c):
        return "Quelqu'un vient vraiment sur nous. Ce n'est pas le moment de jouer."
    if c.mission and c.etape():
        return "On attend votre décision."
    if not c.equipage:
        return "Il n'y a plus personne à exercer."
    if contre == "drones" and not _drones(c):
        return "Aucun drone en état de voler dans nos hangars."
    if contre == "automate":
        if c.mission:
            return "Seul un port loue un vaisseau automatisé."
        if c.credits < LOCATION:
            return f"Le port demande {LOCATION} crédits, il y en a {c.credits}."
    return None


def adversaires(c, contre):
    """(le premier, ceux qui l'accompagnent). Nous savons qui ils sont : nous les avons lâchés nous-mêmes."""
    if contre == "drones":
        d = {**gabarit("suiveur"), "nom": "drone d'exercice", "texte": "l'un des nôtres, réglé pour jouer l'ennemi", "su": "hostile"}
        return d, [d] * (_drones(c) - 1)
    return {**gabarit("corsaire"), "nom": "vaisseau d'exercice", "texte": "sans personne à bord, réglé pour se battre comme un corsaire", "su": "hostile"}, []


def _apprendre(c, combat):
    """Le bord entier gagne en pratique, et ceux des pupitres dans leur métier."""
    c.vie["quarts"].pop("exerce", None)              # l'appel et l'exercice sont une seule leçon : c'est la meilleure qui compte
    BR.progresser(c, PRATIQUE)
    if c.jour - c.vie["quarts"].get("lecon", -REPOS) < REPOS:
        return []
    c.vie["quarts"]["lecon"], noms = c.jour, []
    for k, uid in getattr(combat, "postes", {}).items():
        nom = combat.p.nom(uid) if uid else None
        if nom not in c.equipage:
            continue
        f = PE.de(c, nom)["competences"]
        if SAVOIRS[k] in f:
            f[SAVOIRS[k]] = min(1000, f[SAVOIRS[k]] + round(METIER * (1 - f[SAVOIRS[k]] / 1000)))
            noms.append(nom)
    return ["Ont progressé dans leur métier : " + ", ".join(noms) + "."] if noms else []


def _payer(c, contre, tires):
    """Les propulseurs sont vrais : à quai le port les facture, en route on les refait avec nos pièces."""
    if c.mission:
        n = OB.consommer(c, "composants", -(-tires // PAR_COMPOSANT)) if tires else 0
        return [f"Charges d'exercice : {tires} missiles refaits à l'atelier" + (f", {n} lots de pièces." if n else ", sans pièces de rechange : ils attendront.")] if tires else []
    prix = min(c.credits, tires * PAR_MISSILE + (LOCATION if contre == "automate" else 0))
    c.credits -= prix
    return [f"Le port facture {prix} crédits."] if prix else []


def _accident(c):
    if tirage(c.graine, "exercice", c.jour) % 1000 >= ACCIDENT:
        return []
    coques = sorted(k for k, d in c.vaisseau.cases.items() if d["structure"] and d["structure"]["type"] == "coque")
    ou = coques[tirage(c.graine, "exercice", c.jour, "ou") % len(coques)]
    for k in (ou, *contact(ou)):
        c.vaisseau.frapper(k, HEURT if k == ou else HEURT // 3)
    if getattr(c, "bord3d", None) is not None:
        from chantier import bord3d as B3
        B3.projeter_degats(c)
    return ["Accident : une charge inerte a frappé la coque. Personne n'est touché, mais il faudra aller voir."]


def _bilan(combat):
    """Ce que les arbitres ont compté sur la copie."""
    p, d = combat.p, combat.depart
    if getattr(p, "carriere_reelle", False):
        # Le banc d'arbitrage utilise lui aussi le registre des corps, mais celui
        # de sa copie hypothétique. Aucun stock de santé ne doit être recréé.
        touches = len(set(combat._blesses_combat) | set(combat._morts_combat))
    else:
        touches = sum(q["sante"] < d["sante"][u] for u, q in p.equipage.items())
    fin = {"detruit": "la cible est comptée détruite", "perdu": "nous sommes comptés perdus", "reddition": "vous avez arrêté l'exercice"}.get(combat.fin, "chacun a rompu")
    return f"Les arbitres comptent : {fin}, {combat.impacts} coup{'s' if combat.impacts > 1 else ''} au but sur nous, {touches} blessé{'s' if touches > 1 else ''} pour rire."


def mener(c, contre, lire, ecrire):
    """Un exercice entier. Rend la copie du combat, terminé."""
    from .campagne import engager
    from .combat import jouer_combat
    if raison := refus(c, contre):
        raise Interdit(raison)
    copie = type(c).importer(c.exporter())           # avant l'appel : chacun est où il est, et personne n'est prévenu
    lui, autres = adversaires(c, contre)
    if not BR.etat(copie):
        BR.sonner(copie, exercice=True)
    combat = engager(copie, lui, lire, surprise=True, autres=autres)
    combat.exercice, avant = True, int(combat.stocks["missiles"])
    c.vie["quarts"]["exercice"] = c.jour
    if not BR.etat(c):
        BR.sonner(c, exercice=True)
    ecrire(f"Exercice contre {CONTRE[contre]}. Les charges sont inertes, et les coups sont comptés, pas reçus.")
    if hasattr(lire, "bataille"):
        lire.bataille(combat)
    else:
        jouer_combat(combat, lire, ecrire, quittable=False)
    lignes = [_bilan(combat), *_payer(c, contre, max(0, avant - int(combat.stocks["missiles"]))), *_apprendre(c, combat), *_accident(c)]
    Q.avancer(c, DUREE, 10)
    if BR.etat(c):
        lignes.append("Le bord reste aux postes de combat jusqu’à votre ordre de rompre.")
    lignes.append(f"L'équipage est exercé à {round(BR.pratique(c))} %.")
    c.noter(f"Exercice de combat contre {CONTRE[contre]}. " + lignes[0])
    ecrire("\nFIN DE L'EXERCICE\n  " + "\n  ".join(lignes) + "\n")
    return combat


def vue(c):
    """Pour la page : {adversaire: {nom, refus}}."""
    return {k: {"nom": nom, "refus": refus(c, k)} for k, nom in CONTRE.items()}


AIDE = """\
EXERCICE  manoeuvres drones                   s'exercer au combat contre nos propres drones, charges inertes
          manoeuvres automate                 à quai, contre un vaisseau automatisé que loue le port"""
