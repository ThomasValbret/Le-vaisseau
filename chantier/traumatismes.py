"""Conséquences corporelles d'un traumatisme dans le registre du monde.
Le calcul d'impact transmet une cause et une gravité ; le corps en conserve la lésion.
"""
from . import contenu as C, sante as SANTE, tenues as TENUES, personnel
from .histoire import tirage

ECHELLE = 1000

def a_bord(c, nom):
    """Le capitaine n'est pas dans l'équipage, et pourtant il peut être blessé."""
    return nom == c.capitaine["nom"] or nom in c.equipage


# Ce que l'arme fait au corps, une fois la coque passée : (mécanisme, faut-il tirer l'endroit touché). Le souffle prend le thorax ;
# un éclat ou un faisceau prend ce qu'il trouve, selon la surface de chaque partie (règle des neuf, en %).
ATTEINTES = {**dict.fromkeys(("canon", "rail", "grenaille", "guide", "percant", "eclats"), ("perforant", True)),
             **dict.fromkeys(("laser", "plasma", "micro_ondes", "tete_laser"), ("brulure", True)), **dict.fromkeys(("particules", "neutre", "muons"), ("irradiation", True)),
             "toxique": ("chimique", True)}
POISON = ("sarin", "cutanee")   # ce que répand une charge chimique ; la dose, en mg/kg, suit la gravité du coup
DOSE = (0.3, 2.2)               # mg/kg : le moins qu'une goutte dépose, et ce que la gravité ajoute. Choix d'équilibre
PATHOGENE = ("bacterie", 30, 120)        # agent, et charge semée du coup le plus léger au plus grave
CORPS = {"tete": 9, "thorax": 18, "abdomen": 18, "bras_gauche": 9, "bras_droit": 9, "jambe_gauche": 18, "jambe_droite": 18}
PANSEMENT = 24 * 60        # minutes que tient le pansement compressif posé par un voisin de poste


def _atteinte(famille, perte, adresse):
    """(partie, mécanisme, profondeur) d'une blessure reçue derrière la coque. Plus elle est grave, plus elle est profonde."""
    mecanisme, tirer = ATTEINTES.get(famille, ("contondant", False))
    if not tirer:
        return "thorax", mecanisme, "muscle"
    n = tirage(adresse, "partie", 0) % sum(CORPS.values())
    for partie, part in CORPS.items():
        if n < part:
            break
        n -= part
    couches = SANTE.ANATOMIE[partie]["couches"]
    return partie, mecanisme, couches[1 if perte < 250 else 2 if perte < 450 else 3]


def _contaminer(c, nom, famille, minute, partie, part):
    """Une charge chimique ou biologique agit sur le corps, pas sur la coque. Une tenue d'EVA en protège entièrement.

    part : la gravité du coup, de 0 à 1."""
    if nom in TENUES.portees(c):
        return False
    if famille == "toxique":
        SANTE.exposer(c, nom, POISON[0], DOSE[0] + DOSE[1] * part, POISON[1], minute, origine="combat", partie=partie)
    elif famille == "contagion":
        SANTE.infecter(c, nom, PATHOGENE[0], round(PATHOGENE[1] + (PATHOGENE[2] - PATHOGENE[1]) * part), minute, partie=partie, source="combat")
    else:
        return False
    return True


def _panser(c, nom, lesion, minute):
    """Le voisin de poste comprime ce qui saigne au-dehors. Il ne peut rien contre une hémorragie interne."""
    if lesion and lesion["hemorragie_externe"] > 0 and any(n != nom and not f.get("mort") for n, f in {**c.equipage, c.capitaine["nom"]: c.capitaine}.items()):
        SANTE.traiter(c, nom, lesion["id"], "compression", minute, duree=PANSEMENT)


def appliquer(c, pertes, evenement="combat", famille=None):
    """pertes : {nom: (santé perdue, mort)}. famille : celle de l'arme, qui décide de la blessure. Renvoie (morts, lignes) ; les blessés sont au repos."""
    morts, lignes = [], []
    for nom, (perte, mort) in pertes.items():
        if perte <= 0 or not a_bord(c, nom):
            continue
        corps = ((c.vie.get("sante") or {}).get("gens") or {}).get(nom)
        if corps is not None:
            minute = int(corps.get("minute", 0))
            partie, mecanisme, profondeur = _atteinte(famille, perte, f"{c.graine}|{evenement}|{nom}")
            cle=f"{evenement}|{nom}"
            vus=c.vie["sante"].setdefault("combats_appliques",[])
            if cle in vus:continue
            vus.append(cle)
            if _contaminer(c, nom, famille, minute, partie, min(1.0, perte / 1000)) and famille == "contagion":
                continue        # un pathogène ne blesse pas : il se multiplie
            lesion = SANTE.evenement(c, nom, f"{evenement}|{nom}", partie, mecanisme,
                                     min(1000, max(80, int(perte))), profondeur, minute, etiologie="combat")
            if getattr(c, "bord3d", None) is None:
                _panser(c, nom, lesion, minute)  # modèle abrégé historique seulement
            # Une conscience nulle n'est pas un décès. Le corps, ou un fait létal déjà résolu, le dit.
            if corps.get("decede") or mort:
                SANTE.declarer_deces(c, nom, "au combat")
                mort = True
        if mort:
            morts.append(nom)
            if corps is not None:
                corps["carriere"] = True
            continue
        jours = max(1, C.REPOS_BLESSURE * 4 * perte // ECHELLE // (2 if c.postes.get("medecin") else 1))
        if corps is None and personnel and nom in c.equipage:
            jours = personnel.repos(c, nom, jours)
            personnel.blessure(c, nom)
        if corps is not None:
            # Le corps porte déjà la lésion. Le repos n'est plus qu'une lecture.
            SANTE.projeter_repos(c, nom)
            jours = SANTE.jours_projetes(c, nom)
        elif nom in c.equipage:
            c.equipage[nom]["repos"] = max(c.equipage[nom].get("repos", 0), c.jour + jours)
        lignes.append(f"{nom} est blessé·e : {jours} jours de repos.")
    for nom in morts:
        if hasattr(c, "mourir"):
            lignes += c.mourir(nom, "au combat") or [f"{nom} est mort·e au combat."]
        else:
            c.noter(f"{nom} meurt au combat.")
            c._quitter(nom)
            lignes.append(f"{nom} est mort·e au combat.")
    if morts and "quarts" in c.vie:
        from chantier import quarts as QQ
        QQ.accorder_effectif(c)
    return morts, lignes


