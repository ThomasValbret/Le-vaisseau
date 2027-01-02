"""Parcours privés issus de l'état civil et des actes de bord.

Un rôle dans la filiation ne prouve ni présence ni souvenir. Les observations
individuelles et leurs éventuelles remises restent chez temoignages. Aucun
lecteur de ce module ne constitue une vue du capitaine.
"""
from copy import deepcopy

from . import flotte, horloge, identifiants as IDS, temoignages


def parent(c, enfant, rang):
    """Adresse actuelle d'un parent. Ne jamais réattribuer un lien identifié."""
    ids = enfant.get("parents_ids")
    if ids is None:
        # Anciennes parties à adresses réservées. Conserver les soins historiques
        # sans créer de preuve biographique rétrospective à partir d'un nom.
        return enfant["parents"][rang]
    ident = ids[rang]
    if not ident:
        return None
    if ident == IDS.personne(c):
        return c.capitaine["nom"]
    return IDS.membre(c, ident)


def parents(c, enfant):
    return [nom for i in range(len(enfant["parents"])) if (nom := parent(c, enfant, i))]


def relais(c, enfant, candidats):
    """Entre volontaires disponibles, privilégier la continuité des soins."""
    if len(candidats) < 2:
        return candidats
    enfant_id = enfant.get("personne_id")
    disponibles = {IDS.personne(c, n): n for n in candidats}
    if enfant_id:
        for acte in reversed(c.vie["familles"]["historique"]):
            qui = acte.get("participants", {})
            if (qui.get("enfant") == enfant_id and qui.get("aidant")
                    and qui["aidant"] in disponibles):
                return [disponibles[qui["aidant"]]]
    return candidats[:1]


_ACTES = {
    "accompagnement": ("aidant", "J’ai pris soin de cet enfant."),
    "etude": ("aidant", "J’ai accompagné cet enfant pendant son étude."),
    "examen": ("soignant", "J’ai examiné cet enfant."),
}


def _accompagner(c, enfant, nom, nature):
    """Au contact effectif, ou à la fin de l'examen. Aucun diagnostic ici."""
    auteur = IDS.personne(c, nom)
    sujet = enfant.get("personne_id")
    date = horloge.instant_du_pas(c)
    case = c.vie["quarts"]["gens"].get(nom, {}).get("case")
    if (not auteur or not sujet or not case or case != enfant.get("case")
            or date < enfant.get("minute_naissance", 0) * 60):
        return
    role, texte = _ACTES[nature]
    participants = {role: auteur, "enfant": sujet}
    coque = flotte.assurer_coque(c)
    historique = c.vie["familles"]["historique"]
    # Conserver les séquences contiguës, y compris si plusieurs personnes
    # interviennent au même instant. Ne pas compter deux fois une reprise.
    for x in reversed(historique):
        if x["jour"] < c.jour:
            break
        if (x["type"] == nature and x.get("participants") == participants
                and x["coque"] == coque and x["case"] == enfant["case"]):
            if x["derniere_presence"] == date:
                return
            if nature != "examen" and x["derniere_presence"] + 60 == date:
                x["derniere_presence"] = date
                return
            break
    ref = f"familles:{sujet}:{nature}:{auteur}:{date}"
    acte = {"type": nature, "reference": ref, "jour": c.jour, "date": date,
            "derniere_presence": date, "coque": coque, "case": list(case),
            "participants": participants}
    historique.append(acte)
    # S3 peut contrôler la pièce source dès l'acquisition, par référence.
    aspect = "geste_familial" if nature == "accompagnement" else nature
    acte["observation"] = temoignages.observer(
        c, auteur, sujet, aspect, libelle=enfant["nom"], signal=nature,
        perception="participation directe", interpretation=texte,
        certitude=1, fondement=ref)


def _faits(c):
    famille = c.vie.get("familles") or {}
    for e in famille.get("enfants", {}).values():
        ident = e.get("personne_id")
        if not ident or "minute_naissance" not in e:
            continue
        acteurs = {"enfant": ident}
        for role, personne in zip(("mere", "autre_parent"), e.get("parents_ids", ())):
            if personne:
                acteurs[role] = personne
        yield {"reference": "familles:" + e["id"], "type": "naissance",
               "participants": acteurs, "date": e["minute_naissance"] * 60,
               "coque": e.get("coque_naissance")}
    for x in famille.get("historique", ()):
        if "participants" in x:
            yield x


def parcours(c, personne_id):
    """Faits objectifs et rôle propre, en secondes mondiales. Lecture interne."""
    if not personne_id:
        return []
    date = horloge.instant_du_pas(c)
    resultat = []
    for fait in _faits(c):
        if fait["date"] > date:
            continue
        for role, ident in fait["participants"].items():
            if ident == personne_id:
                resultat.append(dict(deepcopy(fait), role=role))
    return sorted(resultat, key=lambda x: x["date"])
