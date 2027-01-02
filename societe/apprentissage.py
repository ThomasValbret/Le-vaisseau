"""Formation entre institutions autour de la production d'un habitat.

La convention de l'habitat pointe sur l'acte en vigueur dans histoire.faits.
Les réserves locales se comptent en jours de besoins. Elles ne constituent
jamais un lot de ferraille triée ni des kWh disponibles pour une machine.
"""

from chantier import histoire as H

from . import ames as A
from . import factions as F
from . import habitats as B
from .catalogue import FACTION, a_ville, org
from .systeme import generer

FAITS = ("convention_ecole", "reemploi", "apprentissage", "retrait_ecole")
# Coût collectif de la remise en état des établis et de la séance pratique,
# en jours de réserves de cet habitat. Tarif du partenaire en unités de caisse.
JOURS = {"pièces": 0.1, "énergie": 0.1}
TARIF = 1


def _atelier(y):
    return (not y.get("secret") and y["population"] > 0 and y["etat"] > 0
            and y["pieces"].get("ecole", 0) > 0 and y["pieces"].get("fabrique", 0) > 0
            and y["equipements"].get("tour", 0) > 5 and y["equipements"].get("metiers", 0) > 5)


def _specialite(i):
    if i["type"] == "usine" and i["ressource"] == "pièces":
        return "maintenance"
    if i["type"] == "laboratoire":
        return "contrôle dimensionnel"


def _responsable(s, o):
    p = s["orgs"][o].get("dirigeant")
    return p if s["ames"].get(p, {}).get("org") == o else None


def _partenaires(s, m, y):
    """Le partenaire apporte les méthodes. Les établis restent sur place."""
    corps = generer(s["graine"])
    for cle, i in s["infras"].items():
        if not _specialite(i) or i["etat"] <= 5 or i["taille"] <= 0 or i["ne"] > m["mois"]:
            continue
        o = i["proprio"]
        if o not in s["orgs"] or o == y["proprio"] or corps[i["corps"]].region != y["region"]:
            continue
        accord = s["ententes"][H.paire(y["proprio"], o)]
        if accord < 0 or not _responsable(s, o):
            continue
        yield accord + i["etat"] * i["taille"], cle, o


def _signer(s, m, y):
    client = y["proprio"]
    if client not in s["orgs"] or not _responsable(s, client) or not _atelier(y):
        return
    offre = max(_partenaires(s, m, y), default=None)
    if not offre or B.bourse(s, client) < TARIF:
        return
    _, site, partenaire = offre
    cible = min(y["equipements"]["tour"], s["infras"][site]["etat"])
    if y["equipements"]["metiers"] >= cible:
        return  # cette collaboration n'améliorerait pas les postes de l'école
    specialite = _specialite(s["infras"][site])
    signataires = [_responsable(s, o) for o in (client, partenaire)]
    # L'acte garde sa teneur après une succession ou une dissolution. Les
    # fiches vivantes et leur histoire personnelle restent chez les personnes.
    signatures = [{"personne": p, "nom": s["ames"][p]["nom"], "institution": o, "maison": org(s, o).nom}
                  for p, o in zip(signataires, (client, partenaire))]
    objet = ("réviser les établis de l’école avec les apprentis de la fabrique"
             if specialite == "maintenance" else "former les apprentis au contrôle des pièces sur les établis de l’école")
    texte = f"{a_ville(y['nom'])}, {org(s, client).nom} et {org(s, partenaire).nom} s’associent pour {objet}"
    acte = B.fait(s, m, "convention_ecole", y["region"], texte, habitat=y["id"], corps=y["corps"],
                  qui=client, partenaire=partenaire, site=site, signataires=signataires, specialite=specialite,
                  pouvoir=s["pouvoir"].get(FACTION.get(y["region"])), prix=TARIF, signatures=signatures,
                  etat_etablis=y["equipements"]["metiers"], cible=cible)
    y["convention_ecole"] = acte["id"]
    for p in signataires:
        A.vivre(s["ames"][p], m["mois"], f"a signé l’accord de formation de {y['nom']} [{acte['id']}]")


def _valide(s, y, acte):
    i = s["infras"].get(acte["site"])
    return (y["proprio"] == acte["qui"] and acte["qui"] in s["orgs"] and acte["partenaire"] in s["orgs"]
            and i is not None and i["proprio"] == acte["partenaire"] and i["etat"] > 5 and i["taille"] > 0
            and _specialite(i) == acte["specialite"] and _atelier(y))


def ouverte(s, y, acte):
    """Ni un repreneur ni des établis de remplacement n'héritent de la demande."""
    return y.get("convention_ecole") == acte["id"] and _valide(s, y, acte)


def _contexte(s, y, acte):
    suite = {k: acte[k] for k in ("habitat", "corps", "qui", "partenaire", "site", "specialite")}
    suite["pouvoir"] = s["pouvoir"].get(FACTION.get(y["region"]))
    return suite


def retirer(s, m, y, *, cause=None):
    """Fin de l'accord. Les outils encore utiles restent à l'école."""
    acte = H.fait(m, y.pop("convention_ecole"))
    if not y.get("secret"):
        texte = f"{a_ville(y['nom'])}, l’accord de formation en {acte['specialite']} prend fin"
        causes = [acte["id"]] if cause is None else [acte["id"], cause]
        B.fait(s, m, "retrait_ecole", y["region"], texte, causes, **_contexte(s, y, acte))


def _suite(s, m, y, acte):
    if m["mois"] <= acte["mois"]:
        return
    if not _valide(s, y, acte):
        retirer(s, m, y)
        return
    if acte["type"] == "apprentissage":
        return
    h, client, partenaire = y["id"], acte["qui"], acte["partenaire"]
    # Attendre une livraison ou une rentrée d'argent. Ni paiement partiel,
    # ni prélèvement sur les réserves vitales en situation d'alerte.
    stocks = F.reserves(s, h)
    if stocks["pièces"] < F.ALERTE and F.production(s, h)["pièces"] < 1:
        if acte["type"] == "convention_ecole":
            texte = (f"{a_ville(y['nom'])}, la fabrique ne couvre pas les besoins en pièces. "
                     f"{H.maj(org(s, client).nom)} et {org(s, partenaire).nom} demandent un examen des métaux à récupérer")
            demande = B.fait(s, m, "reemploi", y["region"], texte, [acte["id"]], **_contexte(s, y, acte),
                             reserve_pieces=stocks["pièces"], cible=acte["cible"], prix=acte["prix"])
            y["convention_ecole"] = demande["id"]
        return
    if (F.survie(s, h)[0] <= F.ALERTE or any(stocks[q] < n for q, n in JOURS.items())
            or B.bourse(s, client) < acte["prix"] or B.bourse(s, partenaire) + acte["prix"] > 100):
        return
    avant = y["equipements"]["metiers"]
    apres = min(acte["cible"], y["equipements"]["tour"], s["infras"][acte["site"]]["etat"], avant + 10)
    if apres <= avant:
        retirer(s, m, y)
        return
    for q, jours in JOURS.items():
        F.ravitailler(s, h, q, -jours)
    B.bourse(s, client, -acte["prix"])
    B.bourse(s, partenaire, acte["prix"])
    # Travail collectif sur les établis existants. Aucun fonctionnement du
    # tour, nouveau composant, savoir individuel ou enseignant téléporté.
    y["equipements"]["metiers"] = apres
    cours = ("La première promotion a remis en état les établis de l’école" if acte["specialite"] == "maintenance"
             else "La première promotion a contrôlé puis repris les réglages des établis")
    texte = f"{a_ville(y['nom'])}, l’école travaille avec {org(s, partenaire).nom}. {cours}"
    fait = B.fait(s, m, "apprentissage", y["region"], texte, [acte["id"]], **_contexte(s, y, acte),
                  jours=dict(JOURS), prix=acte["prix"], equipement="metiers", avant=avant, apres=apres,
                  production_pieces=F.production(s, h)["pièces"])
    y["convention_ecole"] = fait["id"]


def avancer(s, m):
    """À la révision des machines du lieu, puis chaque mois pour les conventions."""
    for h, y in s["habitats"].items():
        if "convention_ecole" in y:
            _suite(s, m, y, H.fait(m, y["convention_ecole"]))
        elif (m["mois"] + int(h[1:])) % 12 == 0 and y["ne"] <= m["mois"]:
            _signer(s, m, y)
