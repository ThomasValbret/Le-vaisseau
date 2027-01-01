"""La radio et les occasions, telles que la page les montre. Les règles restent dans chantier/.

La réponse met le temps de la lumière à revenir, et ses effets avec elle : l'horloge du bord la remet à ce moment-là
(communications.recevoir).
"""

from chantier import communications as CO
from chantier import fautes as F
from chantier import identifiants as IDS
from chantier import occasions as O
from chantier import quarts as Q
from chantier.vaisseau import Interdit


def _minute(c):
    return c.jour * Q.JOUR + c.vie["quarts"]["minute"]


def ouvertes(c):
    """Numéros des occasions en cours, pour savoir s'il en vient une."""
    return {o["id"] for o in F.etat(c)["occasions"]}


def nouvelles(c, avant):
    """Ce que l'on vient de nous proposer depuis le dernier pas. avant : ouvertes(c) d'alors."""
    return [{"type": "occasion", "texte": f"On vous propose quelque chose : {o['titre'][0].lower() + o['titre'][1:]}.", "qui": None, "case": None, "pause": True} for o in F.etat(c)["occasions"] if o["id"] not in avant]


def agir(c, d):
    """dire, pretexter, saisir, avouer, etouffer. Renvoie ce qu'il faut dire tout de suite."""
    faire = d["faire"]
    if faire == "dire":
        r = CO.parler(c, d["qui"], d["sujet"], d["choix"])
        return CO.partie(r) if r["reponse"] is None else "\n".join([r["reponse"], *r["suites"]])
    if faire == "pretexter":
        return CO.pretexter(c, d["pretexte"])
    if faire == "saisir":
        r = O.saisir(c, d["id"], d["choix"])
        return "\n".join([r["reponse"], *r["suites"]])
    if faire in ("avouer", "etouffer"):
        return (F.avouer if faire == "avouer" else F.etouffer)(c, d["id"])
    raise Interdit("Demande inconnue.")


def radio(c, qui=None):
    """Qui l'on peut joindre, ce que l'on peut dire à celui que l'on a choisi, et les derniers échanges."""
    liste, e, maintenant = CO.interlocuteurs(c, qui), F.etat(c), _minute(c)
    face = next((x for x in liste if x["id"] == qui), None)
    return {"liste": [{k: x[k] for k in ("id", "nom", "lieu", "camp", "genre", "delai_min", "humeur")} for x in liste], "qui": face and face["id"], "sujets": CO.sujets(c, face["id"]) if face else [],
            "echanges": [{"nom": x["nom"], "dit": x["dit"], **({"reponse": x["reponse"], "suites": x["suites"]} if x["lue"] else {"dans": max(1, x["arrive"] - maintenant)})}
                         for x in reversed(c.vie.get("radio", ())) if x.get("capitaine_id") == IDS.personne(c) and "perte" not in x],
            "pretexte": e["pretexte"], "risque": CO.risque_pretexte(c), "pretextes": {} if c.onu else {k: p["nom"] for k, p in CO.PRETEXTES.items()},
            "soute": {"tonnes": CO.tonnage(c), "place": CO.capacite(c), "quoi": [[q, round(n, 1)] for q, n in CO.soute(c).items()]},
            "detenus": {"places": CO.places(c), "gens": [{"nom": d["nom"], "sorte": d["sorte"], "jours": c.jour - d["jour"], "valeur": d["valeur"]} for d in e["detenus"]]}}


def tentations(c):
    """Ce que l'on vous propose, ce que vous cachez, et ce qui s'est su."""
    return {"ouvertes": O.occasions(c), "secretes": [{"id": f["id"], "texte": f["texte"].removeprefix("avoir "), "sorte": F.SORTES[f["sorte"]], "palier": F.palier(f["gravite"]), "bruit": F.bruit(c, f), "prix": F.prix_du_silence(c, f) if f["preuve"] else None} for f in F.secretes(c)],
            "sues": [{"texte": f["texte"].removeprefix("avoir "), "par": f["par"], "peine": f["peine"]} for f in F.etat(c)["fautes"] if f["sue"] is not None and f["qui"] == c.capitaine["nom"]]}
