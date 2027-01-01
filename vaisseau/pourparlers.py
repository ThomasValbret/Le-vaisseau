"""Le point d'attente des pourparlers appartient à l'occurrence de mission."""

from chantier import commandement as COM, horloge as H, identifiants as IDS, sante as SA
from chantier import evenements as CE
from chantier.vaisseau import Interdit

from .approche import ARGUMENTS, ECHANGES, Pourparlers, voix

VERSION = 1
REPONSES = (*ARGUMENTS, "voix", "rompre", "?")
ISSUES = (None, "rendue", "canots", "rompus")


def point(c):
    return c.mission and c.mission.get("pourparlers")


def _occurrence_disponible(c, point_):
    contrat = c.mission["contenu"]
    ref = point_.get("occurrence")
    if ref != contrat.get("occurrence"):
        return False
    if ref is None:
        return "evenement" not in contrat and contrat.get("type") != "evenement"
    return CE.lire_occurrence(c, point_)["etat"] == "active"


def _contexte(c, etape):
    mission = c.mission["contenu"]
    return {
        "etape": c.mission["etape"],
        "texte": etape["texte"],
        "cible": etape.get("cible") if isinstance(etape.get("cible"), str) else None,
        "station": (mission.get("etape") or {}).get("id"),
        "client": mission.get("client"),
        "force": max(0, min(3, etape.get("force", 0))),
        "otages": bool(etape.get("otages")),
    }


def _bord(c):
    equipage = {nom: fiche for nom, fiche in c.equipage.items()
                if (corps := SA.corps(c, nom)) is not None and not corps.get("hors_bord")
                and SA.signes(c, nom)["etat"] not in ("deces", "inconscient")}
    return {"capitaine": c.capitaine, "equipage": equipage, "postes": c.postes, "jour": c.jour}


def ouvrir(c, choix):
    etape = c.etape()
    contexte = _contexte(c, etape)
    indice = next(i for i, x in enumerate(etape["choix"]) if x is choix)
    contrat = c.mission["contenu"]
    if not _occurrence_disponible(c, contrat):
        raise Interdit("Cet échange n'est pas disponible dans le contexte actuel.")
    ref = contrat.get("occurrence")
    ancien = point(c)
    if (ancien and ancien.get("occurrence") == ref
            and ancien["contexte"]["etape"] == contexte["etape"] and ancien["choix"] == indice):
        raise Interdit("Cette étape a déjà un échange enregistré.")
    p = Pourparlers(_bord(c), contexte["force"], f"{c.graine}|{c.jour}", contexte["otages"])
    nouveau = {
        "version": VERSION, "date": H.instant(c), "contexte": contexte, "choix": indice,
        "option": choix["texte"], "destinataire": IDS.personne(c),
        "graine": p.graine, "voix_proposees": {nom: IDS.personne(c, nom) for nom in p.gens},
    }
    if ref is not None:
        nouveau["occurrence"] = dict(ref)
    noter(nouveau, c, p)
    c.mission["pourparlers"] = nouveau
    return p


def noter(point_, c, p):
    point_.update(
        voix=IDS.personne(c, p.porte_parole), refus=p.refus, compris=p.compris,
        dits=list(p.dits), journal=[list(ligne) for ligne in p.journal], fin=p.fin,
    )


def reprendre(c, point_):
    """Revalider l'accès à ce point, sans statuer sur la fin d'un échange."""
    if point_["fin"] or point_["destinataire"] != IDS.personne(c) or not COM.titulaire_peut_agir(c):
        return None
    if not _occurrence_disponible(c, point_):
        return None
    etape = c.etape()
    contexte = point_["contexte"]
    if (not etape or _contexte(c, etape) != contexte
            or contexte["station"] is not None and contexte["station"] not in c.societe["habitats"]
            or contexte["client"] is not None and contexte["client"] not in c.societe["orgs"]):
        return None
    indice = point_["choix"]
    if not 0 <= indice < len(etape["choix"]):
        return None
    choix = etape["choix"][indice]
    if (choix.get("combat") != "assaut" or choix["texte"] != point_["option"]
            or choix.get("si") not in (None, *c.drapeaux)):
        return None
    bord = _bord(c)
    identifiants = set(point_["voix_proposees"].values())
    bord["equipage"] = {nom: fiche for nom, fiche in bord["equipage"].items()
                        if fiche["personne_id"] in identifiants}
    noms = voix(bord)
    nom = next((nom for nom in noms if IDS.personne(c, nom) == point_["voix"]), None)
    if nom is None:
        return None
    return choix, Pourparlers(bord, contexte["force"], point_["graine"], contexte["otages"],
                             reprise=(nom, point_))


def verifier(p):
    """Valider le format, séparément de la validité actuelle de l'invitation."""
    def entier(x):
        return type(x) is int and x >= 0

    def texte(x):
        return isinstance(x, str) and bool(x)

    if not isinstance(p, dict) or type(p.get("version")) is not int or p["version"] != VERSION:
        raise Interdit("Version du point d’attente des pourparlers inconnue.")
    ref = p.get("occurrence")
    if ref is not None and (not isinstance(ref, dict) or not texte(ref.get("cle"))
                            or not entier(ref.get("numero")) or ref["numero"] == 0):
        raise Interdit("La référence d’occurrence des pourparlers est illisible.")
    contexte = p.get("contexte")
    if (not isinstance(contexte, dict)
            or not entier(contexte.get("etape")) or not isinstance(contexte.get("texte"), str)
            or not entier(contexte.get("force")) or contexte["force"] > 3
            or type(contexte.get("otages")) is not bool
            or any(cle not in contexte or contexte[cle] is not None and not texte(contexte[cle])
                   for cle in ("cible", "station", "client"))):
        raise Interdit("Le contexte des pourparlers est illisible.")
    dits, journal, proposees = p.get("dits"), p.get("journal"), p.get("voix_proposees")
    if (not entier(p.get("date")) or not entier(p.get("choix"))
            or not all(texte(p.get(cle)) for cle in ("option", "destinataire", "voix", "graine"))
            or type(p.get("refus")) is not int or type(p.get("compris")) is not bool
            or not isinstance(proposees, dict)
            or any(not texte(nom) or not texte(identifiant) for nom, identifiant in proposees.items())
            or p["voix"] not in proposees.values() or p["destinataire"] not in proposees.values()
            or "fin" not in p or p["fin"] not in ISSUES
            or not isinstance(dits, list) or len(dits) > ECHANGES
            or any(not texte(d) or d not in ARGUMENTS for d in dits)
            or not isinstance(journal, list) or not journal
            or any(not isinstance(ligne, list) or len(ligne) != 2 or not entier(ligne[0])
                   or ligne[0] > len(dits) or not texte(ligne[1]) for ligne in journal)):
        raise Interdit("Le point d’attente des pourparlers est illisible.")
