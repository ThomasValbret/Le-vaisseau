"""Un vaisseau du monde devant nous : ce que ses tuiles, ses technologies et ses titres donnent à la bataille.

Les armes se lisent avec armes_du_bord, les yeux avec regards.equipement : les mêmes fonctions que pour la Parole.
Le résultat est un dictionnaire, dont les champs sont ceux d'ADVERSAIRES (table) et de FICHES (fiche).
"""

from chantier import chantier_naval as N
from chantier import contenu as C
from objets import detection as D
from societe import coques as Q

from .espace import armes_du_bord
from .moteur import ECHELLE
from .regards import equipement

TEXTES = {"cargo": "un cargo : il fuit plus volontiers qu'il ne tire", "passagers": "des passagers à bord, et peu de quoi les défendre",
          "patrouille": "habité, armé, et il fait son métier", "rodeur": "il vit de ce qu'il prend : il renonce quand cela coûte trop"}
SEUL = "sans équipage : il ne négocie pas, mais se pirate entièrement"


def permises(savoirs, etape):
    """Ses technologies, sans celles de détection qui ont plus d'une étape d'avance sur le bord : voir detection.etape_adverse."""
    return savoirs - {t for e in D.ETAPES[etape + 2:] for t in e["technos"]}


def _elan(v):
    """m/s² en manœuvre : ce que donnent les moteurs chimiques, ou à défaut les autres poussés à leur régime de combat."""
    masse = v.bilan()["masse"]
    vif = v.somme("jet")
    lent = sum(C.TUILES[k].get("poussee", 0) * C.TUILES[k].get("regime", 1) * v.nombre(k) for k in ("moteur", "moteur_plasma"))
    return max(vif, lent) / masse if masse else 0


def dictionnaire(s, monde, coque, etape):
    """etape : celle de la détection à notre bord, de 0 à 4. La coque ne change pas ; ce qu'elle subit revient par chantier_naval.rendre."""
    v, a = N.dessiner(s, monde, coque), Q.axes(coque)
    savoirs = permises(N.sues(s, monde, coque), etape)
    b = armes_du_bord({"vaisseau": v.exporter(), "savoir": {"etats": dict.fromkeys(savoirs, 1)}, "acceleration": _elan(v)}, tuple(coque.get("interdits", ())))
    vision, seul, arme = equipement(savoirs, v.nombre("capteur")), a["automatisation"] >= Q.SEUL, N.capacites(v)
    # Le magasin range les antimissiles ; les tubes des coques sans magasin ne comptent que s'il porte vraiment un lanceur.
    tubes = b["tubes"] if arme["lanceurs"] else 0
    missiles, contre = v.somme("missiles") if tubes else 0, v.somme("antimissiles") if arme["antimissiles"] else 0
    crocs = 18 * tubes + 14 * len(b["montures"])
    parois = [t for _, t in v.tuiles() if t["type"] == "coque"]
    dure = sum(C.MATERIAUX[t["materiau"]]["resistance"] * t["etat"] / 1000 for t in parois) / len(parois)
    return {
        "cle": coque["id"], "coque": coque["id"], "nom": f"{Q.NOM_METIER[coque['metier']]} {coque['nom']}", "texte": SEUL if seul else TEXTES[coque["metier"]],
        "table": {"defense": min(8, 1 + arme["antimissiles"]), "esquive": max(750, min(1000, round(700 + arme["masse"] / 12))), "degats": min(200, 40 + crocs),
                  "rupture": 0 if seul else round({"cargo": 700, "passagers": 800, "patrouille": 350, "rodeur": 500}[coque["metier"]] * (1.2 - a["militarisation"] / 200)),
                  "piratable": ECHELLE if seul else round(ECHELLE * (.35 + a["automatisation"] / 300)), "intrusion": min(500, 40 + 120 * arme["intrusion"] + a["technique"])},
        "fiche": {"masse": arme["masse"], "acc": round(2 * b["acc"], 2), "missiles": missiles, "tubes": tubes, "recharge": round(380 - 1.2 * a["technique"]), "contre": contre, "canaux": b["canaux"] if contre else 0,
                  "rapprochee": b["rapprochee"], "montures": tuple(b["montures"]), "cap": "approche" if coque["metier"] in ("patrouille", "rodeur") else "balistique"},
        "blindage": max(500, min(950, round(950 - dure * .45))),
        "yeux": vision["yeux"], "ombres": vision["ombres"], "leurres": vision["leurres"] if arme["leurres"] else None,
        "ia": min(900, round(a["automatisation"] * 6 + a["technique"] * 3)) if etape >= 4 else 0,
        "etat": coque["etat"], "sues": sorted(savoirs), "titres": list(coque.get("interdits", ())),
    }
