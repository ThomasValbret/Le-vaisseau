"""B1 sur composition S3 et S4. Deux états construits au même lieu."""
from copy import deepcopy
import json

from chantier import horloge, passes as P, personnalites as PN, psyche, temoignages as TEM
from chantier import parcours_familiaux as PF
from chantier.carriere import Carriere


def indicateurs(c, nom):
    fiche = c.equipage[nom]
    return deepcopy({
        "souvenirs": [s for _, s in PN.souvenirs(fiche) if s["genre"] == "rapporte"
                      or s["source"]["reference"] == "passes:naissance"],
        "confiance": fiche["confiance"],
        "equilibre": psyche._esprit(c, nom)["equilibre"],
        "valeurs": fiche[PN.CLE]["valeurs"],
        "capitaine": P.connues(c, nom),
        "parcours": PF.parcours(c, fiche["personne_id"]),
    })


def reprendre(c):
    return Carriere.importer(json.loads(json.dumps(c.exporter())))


def courrier(c, nom):
    return TEM.documents(c, "courrier", TEM.adresse_personnelle(c, nom))


def essai(mission):
    c = Carriere("date")
    nom = "Maud"
    g = P._gens(c, nom)
    g["dates"] = {"naissance": c.jour}
    g["histoires"] = ["naissance"]
    if mission:
        c.mission = {"contenu": {}, "jours": 1, "duree": 5}
    psyche.regler_courrier(c, "aucun")
    avant = indicateurs(c, nom)
    debut = len(c.journal)
    P._echeances(c, nom, g)
    apres = indicateurs(c, nom)
    differences = {k: (avant[k], v) for k, v in apres.items() if v != avant[k]}
    print("mission", mission, "avant remise", differences, c.journal[debut:])
    if differences or any("enfant" in texte for _, texte in c.journal[debut:]):
        return False
    assert P.remettre_courrier(c, nom) == 0
    assert not courrier(c, nom)
    # Fin du témoin synthétique. La reprise doit se faire dans un état normal.
    c.mission = None
    c.jour += 2
    c = reprendre(c)
    assert P.remettre_courrier(c, nom) == 0
    assert indicateurs(c, nom) == avant and not courrier(c, nom)
    psyche.regler_courrier(c, "jour")
    reception = horloge.instant_du_pas(c)
    assert P.remettre_courrier(c, nom) == 1
    document, = courrier(c, nom)
    assert document["date"] == reception
    recu = indicateurs(c, nom)
    souvenir, = recu["souvenirs"]
    print("remise", document, souvenir)
    assert souvenir["date"] == reception and souvenir["genre"] == "rapporte"
    assert recu["parcours"] == avant["parcours"]
    assert recu["capitaine"] == avant["capitaine"] and not courrier(c, None)
    assert not any("enfant" in texte for _, texte in c.journal[debut:])
    assert P.remettre_courrier(c, nom) == 0
    assert indicateurs(c, nom) == recu
    c.succeder("Solène", "relève de contrôle")
    c = reprendre(c)
    assert P.remettre_courrier(c, nom) == 0
    assert courrier(c, nom) == [document] and not courrier(c, None)
    assert not P.connues(c, nom)
    assert indicateurs(c, nom)["souvenirs"] == [souvenir]
    return True


if __name__ == "__main__":
    resultats = [essai(mission) for mission in (False, True)]
    assert all(resultats), "Conséquence personnelle ou divulgation sans présence ni réception"
