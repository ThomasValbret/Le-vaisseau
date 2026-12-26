"""Commander, tel que la page le montre : le grade, qui relaie les ordres, le vivier du port, la discipline et les entraînements.

Les règles sont dans chantier/commandement.py et chantier/personnes.py. Rien ici ne montre une compétence, un trait ou une confiance :
seulement les formations, une appréciation, et ce que le capitaine a découvert.
"""

from chantier import commandement as COM
from chantier import contenu as C
from chantier import effectifs as EF
from chantier import passes as PAS
from chantier import personnes as PE
from chantier import psyche as PSY
from chantier import service as SE
from chantier.vaisseau import Interdit


def reproches(c):
    """Ce que l'on peut encore punir. Regarder ne change rien à la partie."""
    return [m for m in c.vie.get("manquements", ()) if m["nom"] in c.equipage and c.jour - m["jour"] <= PE.OUBLI]


def vue(c):
    r = {"grades": COM.grades(c), "domaines": [{"nom": d["nom"], "officier": d["officier"], "sous_officier": d["sous_officier"], "effet": effet(d)} for d in COM.domaines(c)],
         "manquements": [{"nom": m["nom"], "texte": m["texte"], "jour": m["jour"]} for m in reproches(c)], "peines": {k: {"nom": p["nom"], "texte": p["texte"]} for k, p in COM.PEINES.items()},
         "entrainements": PE.entrainements(), "places": PE.places_entrainement(c), "inscrits": len(PE.en_formation(c)), "masque": bool(c.allegeance.get("masque")), "effectifs": EF.vue(c), "metiers": list(C.SPECIALITES), "service": SE.vue(c)}
    r["influence"] = c.relations[r["grades"]["aupres"]]
    r["courrier"], r["courriers"] = PSY.courrier(c), PSY.DITS
    r["passes"] = PAS.vue(c)
    if not c.mission:
        r["vivier"] = [{**{k: x[k] for k in ("id", "nom", "age", "grade", "specialite", "formations", "appreciation", "prix")}, "postes": {k: C.POSTES[k]["nom"] for k in x["postes_possibles"]}} for x in COM.vivier(c)]
        r["engagements"] = c.places()
    return r


def effet(d):
    """L'efficacité d'un service, en mots : le capitaine n'a pas de compteur, il voit le travail avancer."""
    if not d["officier"] and not d["sous_officier"]:
        return "vous donnez l'ordre vous-même"
    n = d["efficacite"]
    return "les ordres se perdent en route" if n < 950 else "ni mieux ni moins bien que sans relais" if n < 1050 else "le travail avance mieux" if n < 1200 else "tout est fait avant qu'on le demande"


def postes(c, nom):
    """{poste: nom} : les postes libres que cette personne peut tenir."""
    f, tient = c.equipage[nom], {k for k, n in c.postes.items() if n == nom}
    officier = any(not C.POSTES[k].get("libre") for k in tient)
    return {k: p["nom"] for k, p in C.POSTES.items() if k not in c.postes and p["specialite"] in (None, f["specialite"]) and (p.get("libre") or not officier and f["competence"] >= C.COMPETENCE_OFFICIER) and COM.droit(c, f"poste:{k}") is None}


def personne(c, nom):
    """Ce que l'on peut faire pour quelqu'un, ou contre."""
    if nom not in c.equipage:
        return None
    e = c.equipage[nom].get("entraine")
    return {"postes": postes(c, nom), "entraine": e and {"nom": PE.entrainements()[e["quoi"]], "reste": e["reste"]}, "manquements": [m["texte"] for m in reproches(c) if m["nom"] == nom], "renvoi": None if c.mission else COM.cout_renvoi(c, nom), **EF.personne(c, nom), **SE.personne(c, nom), "esprit": PSY.etat(c, nom), "histoire": PAS.connues(c, nom)}


def agir(c, d):
    """engager, renvoyer, nommer, punir, entrainer, cesser, ecouter, suivre, menager, courrier, porte, repondre, ou une demande d'effectifs. Renvoie ce qu'il faut dire."""
    quoi, nom = d["faire"], d.get("nom")
    if quoi == "engager":
        return f"{COM.engager(c, d['id'], d.get('poste') or None, d.get('payer', 'influence'))} monte à bord."
    if quoi == "renvoyer":
        COM.renvoyer(c, nom)
        return c.journal[-1][1]
    if quoi == "nommer":
        c.nommer(d["poste"], nom)
        return f"{nom} : {C.POSTES[d['poste']]['nom'].lower()}."
    if quoi == "punir":
        return COM.punir(c, nom, d["peine"])
    if quoi == "entrainer":
        PE.entrainer(c, [nom], d["quoi"])
        return f"{nom} commence un entraînement : {PE.entrainements()[d['quoi']].split(' (')[0].lower()}."
    if quoi == "cesser":
        PE.cesser(c, nom)
        return f"{nom} arrête l'entraînement."
    if quoi == "ecouter":
        return COM.ecouter(c, nom)
    if quoi == "suivre":
        return PSY.suivre(c, nom)
    if quoi == "menager":
        return PSY.menager(c, nom)
    if quoi == "porte":
        return PAS.regler_porte(c, d.get("comment"))
    if quoi == "repondre":
        return PAS.repondre(c, nom, d.get("cle"), bool(d.get("oui")))
    if quoi == "courrier":
        return PSY.regler_courrier(c, d.get("combien"))
    texte = EF.agir(c, d)
    if texte is None:
        texte = SE.agir(c, d)
    if texte is None:
        raise Interdit("Demande inconnue.")
    return texte
