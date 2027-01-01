"""Lecteur interne pour les biographies. Aucune attribution à une personne ni au capitaine."""

from chantier import histoire as H

from . import apprentissage as AP


def contextes(s, m, *, debut, fin, region=None, habitat=None, institution=None):
    """Actes publics de formation dans l'intervalle inclusif, en mois du monde.

    Le demandeur fournit la période réellement pertinente et les lieux attestés.
    Le lieu de naissance seul ne dit rien du domicile, de la présence ou du savoir.
    Les témoins de la signature ne sont pas des témoins de la mise en service.
    """
    resultat = []
    for n in m["faits"]:
        if n["type"] not in AP.FAITS or n.get("secret") or not debut <= n["mois"] <= min(fin, m["mois"]):
            continue
        acteurs = [n["qui"], n["partenaire"]]
        if ((region is not None and region != n["ou"]) or (habitat is not None and habitat != n["habitat"])
                or (institution is not None and institution not in acteurs)):
            continue
        cle = f"f{n['id']}"
        fiche = s["enjeux"].get("occurrences", {}).get(cle)
        resultat.append({
            "reference": f"monde:{n['id']}",
            "fait": n["id"], "mois": n["mois"], "region": n["ou"], "habitat": n["habitat"], "corps": n["corps"],
            "type": n["type"], "institutions": acteurs, "pouvoir": n["pouvoir"], "site": n["site"],
            "signataires": list(n.get("signataires", ())), "specialite": n["specialite"],
            "signatures": [dict(signature) for signature in n.get("signatures", ())],
            "effets": {k: n[k] for k in ("equipement", "avant", "apres", "production_pieces", "reserve_pieces") if k in n},
            "causes": [i for i in n["causes"] if not H.fait(m, i).get("secret")],
            "occurrence": {"cle": cle, "numero": fiche["numero"]} if fiche else None,
            "provenance": "calcul", "visibilite": "publique", "texte": H.texte(m, n),
        })
    return resultat


def demande_reemploi(s, m, habitat):
    """Le besoin matériel survit à la fin de la mission d'inspection.

    L'occurrence désigne la demande d'examen. La vérifier dans evenements
    avant toute action. Aucune quantité industrielle ne se déduit des jours.
    """
    y = s["habitats"].get(habitat)
    if not y or "convention_ecole" not in y:
        return None
    n = H.fait(m, y["convention_ecole"])
    if n["type"] != "reemploi" or n.get("secret") or not AP.ouverte(s, y, n):
        return None
    cle = f"f{n['id']}"
    fiche = s["enjeux"]["occurrences"].get(cle)
    return {"fait": n["id"], "mois": n["mois"], "habitat": habitat, "detenteur": n["qui"],
            "partenaire": n["partenaire"], "site": n["site"], "reserve_initiale_jours": n["reserve_pieces"],
            "occurrence": {"cle": cle, "numero": fiche["numero"]} if fiche else None}
