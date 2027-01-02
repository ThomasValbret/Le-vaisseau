"""Les salles et le matériel de objets/ que l'on installe à bord : sièges de poussée, tableau électrique, magasins…

Une salle occupe quelques cases de pont libres. Un matériel se pose dans sa salle, ou sur la tuile du même nom.
Chacun ne s'installe qu'une fois. Un objet qui a sa propre tuile dans contenu.py se pose au chantier, à sa case, et non ici. Ses effets s'ajoutent à ceux des technologies, tant que son support existe.
"""
from math import ceil

from objets.catalogue import OBJETS, accessibles, sues
from objets.fabrication import caracteristiques
from societe import arsenal as AR

from . import contenu as C
from . import savoir as S
from .vaisseau import SEUIL_MARCHE, Interdit

CASES = 6            # cases de pont libres que prend une salle
EQUIPE = 40          # heures de travail faites en un jour
REVENTE = 2          # on récupère la moitié du prix
TYPES = ("salle", "materiel")
DEJA = ("energie", "chaleur", "masse")  # comptés par la fiche de la tuile


def _support(v, id_):
    """Ce qui porte cet aménagement est-il à bord, en état ?"""
    dans = OBJETS[id_].details.get("dans")
    return dans is None or dans in v.amenagements or dans in C.TUILES and v.nombre(dans) > 0


def places(v):
    """(salles installées, salles possibles)."""
    libres = sum(bool(d["structure"]) and d["structure"]["type"] == "pont" and not d["equipement"] for d in v.cases.values())
    return sum(OBJETS[k].type == "salle" for k in v.amenagements), libres // CASES


def nom_support(id_):
    dans = OBJETS[id_].details.get("dans")
    return None if dans is None else (OBJETS[dans].nom if dans in OBJETS else C.TUILES[dans]["nom"]).lower()


def cout(c, id_):
    o = OBJETS[id_]
    return round(o.prix + o.composants * c.prix_composant())


def duree(id_):
    return max(1, ceil(OBJETS[id_].heures / EQUIPE))


def refus(c, id_):
    """Pourquoi on ne peut pas l'installer maintenant, ou None. L'argent n'est pas compté."""
    v = c.vaisseau
    if id_ in v.amenagements:
        return "déjà à bord"
    if not _support(v, id_):
        return f"il faut d'abord : {nom_support(id_)}"
    prises, total = places(v)
    if OBJETS[id_].type == "salle" and prises >= total:
        return f"plus de place : une salle demande {CASES} cases de pont libres"
    return None


def catalogue(c):
    """[identifiants] de ce que le bord sait faire installer, salles d'abord."""
    connus = accessibles(c.bord, AR.titres(c.societe, "Parole"))
    return sorted((k for k in connus if OBJETS[k].type in TYPES and k not in C.TUILES), key=lambda k: (TYPES.index(OBJETS[k].type), OBJETS[k].nom))


def reprendre(c):
    """Ancienne sauvegarde sans fiche : seule la version au dernier enregistrement est déductible."""
    v = c.vaisseau
    for k in v.amenagements:
        if k not in v.fiches_amenagements:
            v.fiches_amenagements[k] = caracteristiques(k, sues(c.bord), ancien=True)


def valeurs(v, k, connues):
    """Un aménagement posé garde ses effets. Une offre se chiffre avec les moyens actuels."""
    if k in v.fiches_amenagements:
        return v.fiches_amenagements[k]["valeurs"]
    return OBJETS[k].ameliorees(connues)


def installer(c, id_):
    c._a_quai()
    if id_ not in catalogue(c):
        raise Interdit("Cet aménagement nous est inconnu. Tapez amenagements.")
    pourquoi, prix = refus(c, id_), cout(c, id_)
    if pourquoi:
        raise Interdit(f"{OBJETS[id_].nom} : {pourquoi}.")
    if prix > c.credits:
        raise Interdit(f"Il faut {prix} crédits, vous en avez {round(c.credits)}.")
    c.credits -= prix
    c.vaisseau.amenagements.append(id_)
    c.vaisseau.fiches_amenagements[id_] = caracteristiques(id_, sues(c.bord))
    c._actualiser()
    c.noter(f"Installé à bord : {OBJETS[id_].nom.lower()}.")
    c.passer(duree(id_))


def retirer(c, id_):
    c._a_quai()
    if id_ not in c.vaisseau.amenagements:
        raise Interdit("Ce n'est pas à bord.")
    portes = [k for k in c.vaisseau.amenagements if OBJETS[k].details.get("dans") == id_]
    if portes:
        raise Interdit(f"Retirez d'abord : {', '.join(OBJETS[k].nom.lower() for k in portes)}.")
    c.vaisseau.amenagements.remove(id_)
    c.vaisseau.fiches_amenagements.pop(id_, None)
    c.credits += OBJETS[id_].prix // REVENTE
    c._actualiser()
    c.noter(f"Débarqué : {OBJETS[id_].nom.lower()}.")


def actifs(v):
    """Ce qui sert vraiment aujourd'hui : les aménagements dont le support marche, et les objets posés en tuiles."""
    poses = {t["type"] for _, t in v.tuiles() if t["type"] in OBJETS and t["etat"] >= SEUIL_MARCHE and OBJETS[t["type"]].type in TYPES}
    return tuple(k for k in v.amenagements if k not in C.TUILES and _support(v, k)), tuple(sorted(poses))


def effets(c):
    """{grandeur: %} de ce qui est installé. Pour l'accélération, deux sièges ne valent pas mieux que le meilleur."""
    v, r, meilleurs = c.vaisseau, {}, {}
    connues = sues(c.bord)
    installes, poses = actifs(v)
    for k in installes + poses:
        for grandeur, n in valeurs(v, k, connues).items():
            if k in poses and grandeur in DEJA:
                continue
            if grandeur.endswith("_g"):
                cle = grandeur, OBJETS[k].details.get("dans") or k
                meilleurs[cle] = max(meilleurs.get(cle, n), n)
            else:
                r[grandeur] = r.get(grandeur, 0) + n
    for (grandeur, _), n in meilleurs.items():
        r[grandeur] = r.get(grandeur, 0) + n
    return r


def tous_effets(c):
    """Technologies et aménagements ensemble, dans les bornes du jeu."""
    r = S.effets(c.bord)
    from . import vivres as VI  # il a besoin du vaisseau, qui a besoin de ce fichier
    for k, n in (*effets(c).items(), *VI.effets(c).items()):
        r[k] = max(S.BORNES[0], min(S.BORNES[1], round(r.get(k, 0) + n, 1)))
    return r


def ecran(c):
    v, connues = c.vaisseau, sues(c.bord)
    dire = lambda k: ", ".join(f"{q.replace('_', ' ')} {n:+}" for q, n in valeurs(v, k, connues).items()) or OBJETS[k].usage
    prises, total = places(v)
    lignes = [f"À BORD, {prises} salle(s) sur {total} possible(s) :"]
    lignes += [f"  {k:26} {OBJETS[k].nom} ({dire(k)})" + ("" if _support(v, k) else "  [sans effet, il manque : " + nom_support(k) + "]") for k in v.amenagements] or ["  rien"]
    lignes.append("À INSTALLER, à quai :")
    for k in catalogue(c):
        if k not in v.amenagements:
            pourquoi = refus(c, k)
            lignes.append(f"  {k:26} {OBJETS[k].nom:34} {cout(c, k):6} cr. {duree(k):2} j  {dire(k)}" + (f"  [{pourquoi}]" if pourquoi else ""))
    lignes.append("amenager OBJET ; debarrasser OBJET rend la moitié du prix de l'objet.")
    return "\n".join(lignes)
