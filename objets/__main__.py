"""Parcourir le catalogue au terminal : python3 -m objets [commande]

python3 -m objets                       combien d'objets de chaque type
python3 -m objets liste arme            les objets d'un type
python3 -m objets techno fusion_pulsee  ce sur quoi débouche une technologie
python3 -m objets fiche laser_leger     un objet
python3 -m objets modeles               les drones courants
python3 -m objets drone chassis_leger tuyere_chimique reservoir_drone pile_drone cerveau_simple canon_court
python3 -m objets plan ligne            le plan d'un drone, case par case
python3 -m objets arme canon_rail tourelle 2   une arme, sa monture, et la part laissée à l'IA (0 à 4)
python3 -m objets missiles              les munitions assemblées
python3 -m objets physique sang         ce que pèse et craint un objet
"""

import sys

from technologies.catalogue import TECHNOS

from . import armes, atelier, munitions
from .catalogue import OBJETS, TYPES, de_techno
from .drones import MODELES, PROFIL, Refus, assembler, modele
from .physique import physique


def ligne(o):
    return f"  {o.id:24} {o.nom} : {o.usage or TYPES[o.type][0]}"


def fiche(o):
    noms = [" ou ".join(TECHNOS[x].nom for x in g) for g in o.requis]
    return "\n".join([f"{o.nom}, {TYPES[o.type][0]} : {o.usage}", "  il faut : " + ", ".join(noms), "  s'améliore avec : " + (", ".join(TECHNOS[x].nom for x in o.aides) or "rien"),
                      "  valeurs : " + (", ".join(f"{k} {v}" for k, v in {**o.details, **o.valeurs}.items()) or "aucune"), f"  {o.prix} crédits, {o.composants} composants, {o.heures} h"])


def drone(d):
    p, chaud = d.profil(), d.pas_avant_surchauffe
    return "\n".join([f"{d.nom} : {d.masse} kg, {d.acceleration} g, {d.reserve} km/s de réserve, demi-tour en {d.demi_tour} s, {d.prix} crédits",
                      f"  énergie {d.total['energie']} kW pour {d.total['kw']}, " + (f"tient {chaud} pas à pleine puissance" if chaud else "évacue toute sa chaleur"),
                      "  " + ", ".join(f"{k} {p[k]}" for k in PROFIL)])


def plan(p):
    noms = {}
    for q in p.pieces:
        noms.setdefault(q["id"], "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[len(noms)])
    b = p.bilan()
    lignes = ["  " + " ".join((noms[q["id"]] if (q := p.piece_en((x, y))) else ".") if (x, y) in p.forme else " " for x in range(p.largeur)) for y in range(p.hauteur)]
    lignes += [f"  {l} {OBJETS[k].nom}" for k, l in noms.items()] + [f"  {b['acceleration']} g, demi-tour en {b['demi_tour']} s, {b['perte'] / 10:g} % de poussée perdue, {b['prix']} crédits"]
    return "\n".join([p.nom, *lignes, *(f"  tire vers {', '.join(c)} : {a['nom']}, {armes.MEDIATIONS[a['mediation']]['nom']}" for a, c in p.armes()), *(f"  attention : {x}" for x in p.avertissements())])


def principal(args):
    commande, *reste = args or ["total"]
    if commande == "total":
        for k, (nom, *_) in TYPES.items():
            print(f"  {sum(o.type == k for o in OBJETS.values()):4} {nom} [{k}]")
    elif commande == "liste" and reste and reste[0] in TYPES:
        print("\n".join(ligne(o) for o in OBJETS.values() if o.type == reste[0]))
    elif commande == "techno" and reste and reste[0] in TECHNOS:
        for titre, ids in zip(("Ouvre :", "Améliore :"), de_techno(reste[0])):
            print(titre, *(ligne(OBJETS[x]) for x in ids), sep="\n")
    elif commande == "fiche" and reste and reste[0] in OBJETS:
        print(fiche(OBJETS[reste[0]]))
    elif commande == "physique" and reste and physique(reste[0]):
        p = physique(reste[0])
        print("\n".join(f"  {k} : {v if v != () else 'rien'}" for k, v in {**vars(p), "mains": p.mains, "pile": p.pile, "fixations": p.fixations}.items() if v != ""))
    elif commande == "modeles":
        print("\n".join(drone(modele(k)) for k in MODELES))
    elif commande == "plan" and reste and reste[0] in MODELES:
        print(plan(atelier.modele(reste[0], set(TECHNOS))))
    elif commande == "arme" and reste and OBJETS.get(reste[0]) and OBJETS[reste[0]].type == "arme" and (reste + ["fixe"])[1] in armes.MONTURES:
        print("\n".join(f"  {k} : {v}" for k, v in armes.fiche(reste[0], (reste + ["fixe"])[1], int(reste[2]) if len(reste) > 2 and reste[2] in "01234" else 0).items()))
    elif commande == "missiles":
        for k in munitions.MODELES:
            m = munitions.modele(k)
            print(f"  {m.nom} : {m.masse} kg, {m.acceleration} g, portée {m.objet.valeurs['portee']} km, {', '.join(OBJETS[x].nom.lower() for x in m.pieces)}")
    elif commande == "drone" and reste:
        print(drone(assembler(reste)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        principal(sys.argv[1:])
    except Refus as e:
        sys.exit(str(e))
