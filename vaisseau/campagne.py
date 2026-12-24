"""La carrière du chantier, avec de rares combats en route dont les traces restent."""

from chantier import contenu as C
from chantier.histoire import tirage
from chantier.interface import AIDE, ecran_etat, ecran_mission, ecran_plan, executer

try:
    from chantier import personnel  # matériel, implants et séquelles
except ImportError:
    personnel = None

from .combat import ADVERSAIRES, Combat, jouer_combat, rencontre
from .moteur import ECHELLE, clamp
from .sauvegarde import DRONE, TUILE_DU_MODULE, equiper

FORCE_IMPACT = 700      # choc d'un missile sur la coque ; moitié pour les tuiles voisines
JOURS_BRECHE = 2
JOURS_REMORQUAGE = 20
# Le niveau d'une grandeur, en %, donne la technologie de bord et l'IA disponibles.
CAPTEURS = ((60, "reseau"), (20, "fusion"))
IAS_DE_BORD = ((60, "militaire"), (10, "fret"))
ISSUES = {"rupture": "l'adversaire renonce", "detruit": "l'adversaire est détruit", "retourne": "l'adversaire est pris à distance",
          "croisement": "les trajectoires s'écartent", "treve": "cessez-le-feu", "reddition": "vous vous rendez", "perdu": "le vaisseau est désemparé"}


def tension(c):
    """Conflits, de 0 à 100, d'après l'hostilité moyenne entre les factions. Le monde de départ est vers 5."""
    h = c.monde["hostilite"].values()
    return max(0, min(100, round((sum(h) / len(h) - 30) * 1.5)))


def croiser(c):
    """Adversaire rencontré pendant ce trajet, ou None. Jamais au premier voyage."""
    if not c.acte and not c.courriers:
        return None
    return rencontre(tirage(c.graine, "combat", c.jour, c.acte, c.courriers) % 1000, tension(c))


def engager(c, adversaire):
    """Le combat du vaisseau tel qu'il est : ses tuiles, son équipage, ses technologies."""
    p, options, _ = equiper(c.exporter())
    p.graine = f"{c.graine}|{c.jour}"

    def niveau(cle, paliers, defaut):
        return next((nom for seuil, nom in paliers if options["effets"].get(cle, 0) >= seuil), defaut)
    return Combat(p, niveau("capteurs", CAPTEURS, "optique"), niveau("ia", IAS_DE_BORD, "aucune"), adversaire, **options)


def _fuites(c):
    return sum(not etanche for _, etanche in c.vaisseau.compartiments())


def appliquer(c, combat):
    """Écrit les conséquences d'un combat terminé dans la carrière. Renvoie le compte rendu."""
    v, p, lignes = c.vaisseau, combat.p, []
    c.decouvrir("attaque")
    # Modules : leurs tuiles suivent ce que le combat leur a fait, en mal ou en bien.
    for module, type_ in TUILE_DU_MODULE.items():
        ecart = p.modules[module] - combat.depart["modules"][module]
        for _, t in v.tuiles():
            if t["type"] == type_:
                t["etat"] = clamp(t["etat"] + ecart)
        if ecart <= -10:
            lignes.append(f"{C.TUILES[type_]['nom']} : -{-ecart // 10} %.")
    # Coque : un point touché par missile reçu.
    avant = _fuites(c)
    coques = sorted(k for k, d in v.cases.items() if d["structure"] and d["structure"]["type"] == "coque")
    for i in range(combat.impacts):
        x, y = coques[tirage(p.graine, "coque", i) % len(coques)]
        v.frapper((x, y), FORCE_IMPACT)
        for voisine in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            v.frapper(voisine, FORCE_IMPACT // 2)
    if combat.impacts:
        lignes.append(f"Coque touchée {combat.impacts} fois.")
    retard = 0
    if _fuites(c) > avant:
        retard += JOURS_BRECHE
        lignes.append(f"Un compartiment s'ouvre sur le vide. Colmater coûte {JOURS_BRECHE} jours.")
    # Drones : un hangar vide se regarnit en le réparant.
    perdus = combat.depart["drones"] - combat.drones
    if perdus:
        lignes.append(f"Drones perdus : {perdus}. Réparer les hangars les remplace.")
        for _, t in v.tuiles():
            if t["type"] == "hangar" and t["etat"] >= DRONE // 2 and perdus:
                n = min(perdus, 2, (t["etat"] + DRONE // 2) // DRONE)
                t["etat"], perdus = clamp(t["etat"] - n * DRONE), perdus - n
    # Équipage
    c.vie["fatigue"] = min(100, c.vie["fatigue"] + 2 * combat.pas)
    morts = []
    for uid, q in p.equipage.items():
        nom, perte = q["nom"], combat.depart["sante"][uid] - q["sante"]
        if perte <= 0 or nom not in c.equipage:
            continue
        if q["sante"] == 0:
            morts.append(nom)
            continue
        jours = max(1, C.REPOS_BLESSURE * 4 * perte // ECHELLE // (2 if c.postes.get("medecin") else 1))
        if personnel:
            jours = personnel.repos(c, nom, jours)
            personnel.blessure(c, nom)
        c.equipage[nom]["repos"] = max(c.equipage[nom].get("repos", 0), c.jour + jours)
        lignes.append(f"{nom} est blessé·e : {jours} jours de repos.")
    for nom in morts:
        if hasattr(c, "mourir"):
            lignes += c.mourir(nom, "au combat") or [f"{nom} est mort·e au combat."]
        else:
            c.noter(f"{nom} meurt au combat.")
            c._quitter(nom)
            lignes.append(f"{nom} est mort·e au combat.")
    for q in c.equipage.values():
        q["confiance"] = clamp(q["confiance"] - 60 * len(morts) + (20 if combat.fin in ("rupture", "detruit", "retourne", "treve") else 0))
    # Issue
    if combat.fin == "reddition":
        pris = c.credits // 2
        c.credits -= pris
        lignes.append(f"Le {combat.lui['nom']} emporte {pris} crédits de marchandises.")
    elif combat.fin == "perdu":
        retard += JOURS_REMORQUAGE
        lignes.append(f"Le vaisseau dérive jusqu'à l'arrivée d'un remorqueur : {JOURS_REMORQUAGE} jours perdus.")
        # De quoi rentrer : l'équipage remet en marche ce qui commande et alimente le bord.
        for _, t in v.tuiles():
            if t["type"] in ("reacteur", "pilotage"):
                t["etat"] = max(t["etat"], 300)
    if retard and c.mission:
        c.mission["duree"] += retard
    c.noter(f"Combat contre un {combat.lui['nom']} : {ISSUES[combat.fin]}. "
            + (f"{combat.impacts} impacts" if combat.impacts else "Aucun impact") + (f", {len(morts)} mort(s)." if morts else "."))
    return lignes or ["Aucun dégât."]


def tour(c, ligne, lire=input, ecrire=print):
    """Une commande de la carrière, suivie du combat si le départ en provoque un."""
    a_quai = c.mission is None
    adversaire = croiser(c) if a_quai and ligne.split()[:1] and ligne.split()[0].lower() == "partir" else None
    fait = len(c.journal)
    c, texte, continuer = executer(c, ligne)
    if adversaire and any(t.startswith("Départ de") for _, t in c.journal[fait:]):
        ecrire(f"En route, un vaisseau coupe votre trajectoire : un {adversaire}, {ADVERSAIRES[adversaire]['texte']}.")
        combat = engager(c, adversaire)
        jouer_combat(combat, lire, ecrire, quittable=False)
        ecrire("\nCE QUI RESTE\n  " + "\n  ".join(appliquer(c, combat)) + "\n")
    ecrire(texte)
    return c, continuer


def jouer(c, lire=input, ecrire=print):
    ecrire("\n".join((C.PROLOGUE, "", ecran_plan(c), "", ecran_etat(c), "", ecran_mission(c), "", AIDE)))
    continuer = True
    while continuer:
        try:
            ligne = lire("\n> ")
        except (EOFError, KeyboardInterrupt):
            break
        c, continuer = tour(c, ligne, lire, ecrire)
