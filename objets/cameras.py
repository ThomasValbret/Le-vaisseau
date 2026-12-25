"""Les caméras de l'intérieur : ce qu'une caméra voit, et quand elle cesse de voir.

Une caméra est un objet de type « camera ». Ce module ne connaît pas le plan du bord : l'appelant donne la distance en cases,
l'écart à l'axe en degrés, le nombre de cloisons entre elle et la chose regardée, et les conditions du lieu.
"""

from .catalogue import OBJETS

CHAMPS = {"champ": 90, "portee": 0, "nuit": 0, "fumee": 0, "mur": 0, "robustesse": 1, "piratage": 0, "watts": 0, "reserve": 0, "mobile": 0, "intime": 0, "suppose": 0}
SEUIL_MARCHE = 300      # sous cet état, sur 1000, elle ne voit plus ; comme les tuiles du chantier
CAMERAS = tuple(k for k, o in OBJETS.items() if o.type == "camera")


def fiche(id_, sues=()):
    """Toutes les grandeurs d'une caméra, avec sa version selon les technologies connues."""
    o = OBJETS[id_]
    return {"id": id_, "nom": o.nom, "dans": o.details.get("dans"), **CHAMPS, **o.ameliorees(sues)}


def integrees(tuile, sues=()):
    """Les caméras qu'un équipement de ce type porte d'origine, si l'on sait les faire."""
    return [k for k in CAMERAS if OBJETS[k].details.get("dans") == tuile and OBJETS[k].ouvert(sues)]


def en_marche(f, etat=1000, coupure=0.0):
    """coupure : heures depuis que le courant manque, 0 s'il est là."""
    return etat >= SEUIL_MARCHE and coupure <= f["reserve"]


def voit(f, distance, ecart=0, noir=False, fumee=False, cloisons=0):
    """Cette caméra, en marche, voit-elle là ? ecart : degrés entre son axe et la direction regardée."""
    return (distance <= f["portee"] and abs((ecart + 180) % 360 - 180) * 2 <= f["champ"] and cloisons <= f["mur"]
            and (not noir or bool(f["nuit"])) and (not fumee or bool(f["fumee"])))
