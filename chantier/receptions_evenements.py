"""Versions d'événements attestées au bord ou remises au titulaire."""

from societe import reseau

from . import commandement, flotte, histoire, horloge, identifiants, temoignages


FOURNISSEUR = "versions_evenements"
NATURE = "version_recue"


def attester_reception(c, nouvelle, lieu_ecoute, *, canal=None):
    """Consigner la version à son arrivée, par le réseau ou par une remise de registre."""
    _, fiabilite, version, source = nouvelle["recues"][reseau.BORD]
    date = horloge.instant_du_pas(c)
    fait = nouvelle["fait"]
    reference = {"nouvelle": nouvelle["id"], "fait": fait,
                 "lieu": nouvelle.get("lieu"), "reception": date}
    contredit = []
    if nouvelle["type"] == "dementi" and version != reseau.NIEE and fait is not None:
        contredit = histoire.fait(c.monde, fait)["causes"]
    donnees = {"texte": reseau.version(c.monde, nouvelle, version), "source": source,
               "canal": canal or ("radio" if lieu_ecoute is None else "à quai"),
               "fiabilite": fiabilite, "contredit": contredit}
    # Seuls les renvois portés par le message sont transmissibles. La liste
    # des causes du fait réel peut notamment dévoiler un auteur clandestin.
    if nouvelle.get("causes"):
        donnees["causes"] = nouvelle["causes"]
    temoignages.verser_document(c, FOURNISSEUR, reference, NATURE, donnees,
                                destinataire="bord:" + flotte.assurer_coque(c))


def _pieces(c):
    if identifiants.personne(c) is None or not commandement.titulaire_peut_agir(c):
        return []
    coque = flotte.coque_bord(c)
    documents = temoignages.documents(c, FOURNISSEUR, "bord:" + coque) if coque else []
    documents.extend(temoignages.documents_prives(c, FOURNISSEUR))
    return sorted((d for d in documents if d["nature"] == NATURE and d["date"] is not None),
                  key=lambda d: d["date"])


def versions_recues(c, *, lieu=None, fait=None):
    """Lire les pièces accessibles, de la plus ancienne à la plus récente."""
    versions = []
    for document in _pieces(c):
        reference = document["reference"]
        if (lieu is not None and reference["lieu"] != lieu
                or fait is not None and reference["fait"] != fait):
            continue
        donnees = document["donnees"]
        versions.append({"reference": reference, "contenu": donnees["texte"],
                         "provenance": {"source": donnees["source"], "canal": donnees["canal"]},
                         "date_reception": document["date"], "destinataire": document["destinataire"],
                         "contredit": donnees.get("contredit", [])})
    return versions


def faits_recus(c, *, fait=None):
    """Chronique de carrière. Pour un numéro donné, remonter les seuls renvois reçus."""
    pieces = _pieces(c)
    contestes = {n for p in pieces for n in p["donnees"].get("contredit", ())}

    def ligne(piece):
        n = piece["reference"]["fait"]
        d = piece["donnees"]
        prefixe = f"[{n}] " if n is not None else ""
        confiance = f" · fiabilité {d['fiabilite']} %" if "fiabilite" in d else ""
        statut = "Version contestée" if n in contestes else "Version rapportée"
        return (f"{prefixe}{piece['date']} s · {d['source']} ({d['canal']}){confiance}"
                f" · {statut} · {d['texte']}")

    if fait is None:
        return [ligne(p) for p in reversed(pieces)] or ["Aucune version reçue pour cette consultation."]

    par_fait = {}
    for p in pieces:
        par_fait.setdefault(p["reference"]["fait"], []).append(p)
    if fait not in par_fait:
        return ["Le bord n'a rien entendu de tel. Tapez monde."]
    lignes, vus, suite = [], set(), [fait]
    while suite:
        numero = suite.pop()
        if numero in vus:
            continue
        vus.add(numero)
        for piece in par_fait[numero]:
            lignes.append(ligne(piece))
            donnees = piece["donnees"]
            for cle, motif in (("causes", "Cause rapportée"), ("contredit", "Contredit")):
                for autre in donnees.get(cle, ()):
                    if autre in par_fait:
                        lignes.append(f"  {motif} · [{autre}]")
                        suite.append(autre)
    if len(vus) == 1:
        lignes.append("  Aucune cause documentée dans les versions reçues.")
    return lignes
