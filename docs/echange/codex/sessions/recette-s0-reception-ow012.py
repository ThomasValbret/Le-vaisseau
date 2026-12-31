"""Vérifier les traces de réception au bord et l'accès au reçu personnel."""

import json

from chantier import horloge as H, identifiants as IDS, temoignages as TEM
from chantier.carriere import Carriere
from societe import habitats as B, reseau as R
from vaisseau.jeu import Jeu


def reprendre(carriere):
    return Carriere.importer(json.loads(json.dumps(carriere.exporter())))


def verifier_reception():
    carriere = Carriere("parole")
    Jeu(carriere=carriere)
    societe, monde = carriere.societe, carriere.monde
    source = sorted(R.au(societe, "Mars"))[0]
    habitat = next(
        identifiant for identifiant, fiche in societe["habitats"].items()
        if fiche["region"] == "Mars" and not fiche.get("secret")
    )
    fait = B.fait(
        societe, monde, "catastrophe", "Mars",
        "Sinistre du témoin de réception.", habitat=habitat,
    )
    nouvelle = R._publier(
        societe, monde, fait["texte"], (), fait["id"], "catastrophe", lieu="Mars"
    )
    R._recevoir(societe, monde, nouvelle, source, 80, R.NIEE, None)
    assert R.BORD not in nouvelle["recues"]
    ecoute, = [
        texte for trace, texte in R._a_bord(societe, monde, "Mars")
        if trace["id"] == nouvelle["id"]
    ]
    reception = list(nouvelle["recues"][R.BORD])
    assert reception == [monde["mois"], 76, R.NIEE, source]
    assert ecoute.endswith(R.version(monde, nouvelle, R.NIEE))

    date = H.instant(carriere)
    destinataire = TEM.adresse_personnelle(carriere)
    # Fournisseur de recette isolé. Le reçu réel est à créer à la réception attestée.
    fournisseur = "temoin_ow012"
    reference = f"temoin-{nouvelle['id']}"
    TEM.recevoir_document_prive(
        carriere, fournisseur, reference, "version_recue", ecoute, source, "à quai"
    )
    carriere = reprendre(carriere)
    Jeu(carriere=carriere).avancer_secondes(7)
    assert H.instant(carriere) == date + 7
    document, = TEM.documents_prives(carriere, fournisseur)
    assert document["destinataire"] == destinataire
    assert document["date"] == date
    assert document["donnees"]["source"] == source
    assert document["donnees"]["texte"] == ecoute
    assert document["reference"] == reference

    carriere.succeder("Solène", "relève de recette")
    carriere = reprendre(carriere)
    assert TEM.adresse_personnelle(carriere) != destinataire
    assert TEM.documents_prives(carriere, fournisseur) == []
    nouvelle_reprise = next(
        trace for trace in carriere.societe["nouvelles"] if trace["id"] == nouvelle["id"]
    )
    assert nouvelle_reprise["recues"][R.BORD] == reception
    assert TEM.documents(carriere, fournisseur, destinataire) == [document]
    print(f"Nouvelle {nouvelle['id']}, fait {fait['id']}, réception du bord {reception}.")
    print(f"Source {source}, reçu personnel à {date} s, destinataire {destinataire}.")
    print(f"Après reprise et relève par {IDS.personne(carriere)}, le reçu reste privé.")


if __name__ == "__main__":
    verifier_reception()
