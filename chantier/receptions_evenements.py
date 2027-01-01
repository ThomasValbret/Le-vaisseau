"""Versions d'événements attestées au bord ou remises au titulaire."""

from societe import reseau

from . import commandement, flotte, histoire, horloge, identifiants, temoignages


FOURNISSEUR = "versions_evenements"
NATURE = "version_recue"


def attester_reception(c, nouvelle, lieu_ecoute):
    """Consigner une version au retour de reseau.avancer, après _a_bord."""
    _, _, version, source = nouvelle["recues"][reseau.BORD]
    date = horloge.instant_du_pas(c)
    fait = nouvelle["fait"]
    reference = {"nouvelle": nouvelle["id"], "fait": fait,
                 "lieu": nouvelle.get("lieu"), "reception": date}
    contredit = []
    if nouvelle["type"] == "dementi" and version != reseau.NIEE and fait is not None:
        contredit = histoire.fait(c.monde, fait)["causes"]
    temoignages.verser_document(
        c, FOURNISSEUR, reference, NATURE,
        {"texte": reseau.version(c.monde, nouvelle, version), "source": source,
         "canal": "radio" if lieu_ecoute is None else "à quai", "contredit": contredit},
        destinataire="bord:" + flotte.assurer_coque(c),
    )


def versions_recues(c, *, lieu=None, fait=None):
    """Lire les pièces accessibles, de la plus ancienne à la plus récente."""
    if identifiants.personne(c) is None or not commandement.titulaire_peut_agir(c):
        return []
    coque = flotte.coque_bord(c)
    documents = temoignages.documents(c, FOURNISSEUR, "bord:" + coque) if coque else []
    documents.extend(temoignages.documents_prives(c, FOURNISSEUR))
    versions = []
    for document in documents:
        if document["nature"] != NATURE or document["date"] is None:
            continue
        reference = document["reference"]
        if (lieu is not None and reference["lieu"] != lieu
                or fait is not None and reference["fait"] != fait):
            continue
        donnees = document["donnees"]
        versions.append({"reference": reference, "contenu": donnees["texte"],
                         "provenance": {"source": donnees["source"], "canal": donnees["canal"]},
                         "date_reception": document["date"], "destinataire": document["destinataire"],
                         "contredit": donnees.get("contredit", [])})
    return sorted(versions, key=lambda version: version["date_reception"])
