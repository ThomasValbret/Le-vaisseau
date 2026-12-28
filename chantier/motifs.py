"""Pourquoi quelqu'un s'en prendrait à nous. Personne n'attaque sans une raison que l'état du monde explique, et que l'on peut dire en une phrase.

Chaque motif part d'un fait que la partie a déjà écrit : une faute que l'on connaît, le tort fait à un camp, celui pour qui nous voyageons, ce que nous
portons, une caisse vide. Sans un tel fait, un vaisseau armé nous croise et passe son chemin, même s'il vit de ses prises.
"""
from societe import factions as FA
from societe.catalogue import FACTION, de, org

from . import allegeance as A
from . import convoitises as CV
from . import fautes as F
from . import histoire as H

# Chances par jour que celui qui nous a reconnus passe à l'acte. Encore faut-il qu'il ait de quoi nous atteindre.
ENVIE = {"riposte": 0.5, "guerre": 0.3, "course": 0.15, "proie": 0.1, "client": 0.05, "peur": 0.1, "rancon": 0.05}
PRENDRE = ("proie", "rancon")  # ceux qui veulent quelque chose de nous : peu de missiles, et plutôt venir que détruire de loin
RANCUNE_LONGUE = 720     # jours où l'on se venge encore d'une faute
GUERRE = 75              # hostilité entre deux camps à partir de laquelle on tire sur ceux de l'autre
COURSE = 60              # celle où un État, un parti ou une compagnie arme des vaisseaux de course, voir navires.py
ENNEMI = -45             # entente entre deux organismes sous laquelle aider l'un, c'est nuire à l'autre
AUX_ABOIS = 15           # caisse sous laquelle un armateur envoie prendre n'importe quel vaisseau
VEXANTS = ("arme", "tir_ami", "tir_neutre", "violence", "vol", "traite", "trahison")
BUTIN = {"fret": "le fret urgent que nous portons", "vaccins": "les remèdes que nous portons", "passager": "notre passager, qui vaut une rançon", "courrier_scelle": "le pli scellé que nous portons"}


def _d(texte):
    return ("d'" if texte[:1].lower() in "aeéèêiouyh" else "de ") + texte


def _nom(c, o):
    return org(c.societe, o).nom


def _maj(texte):
    return texte[:1].upper() + texte[1:]


def _cause(c, f, g):
    """Le dernier fait connu de tous entre ces deux camps, en une phrase, ou rien."""
    faits = [n for n in c.monde["faits"] if {n.get("f"), n.get("g")} == {f, g} and not n.get("secret") and n["type"] not in ("secours", "traite")]
    return f" Dernier affront, {H.date(faits[-1]['mois'])} : {H.texte(c.monde, faits[-1])}" if faits else ""


def butin(c):
    """Ce qui se prend à notre bord et se sait dehors, ou None."""
    if CV.cargaison(c) and CV.reste(c) and not c.mission["contenu"].get("secret"):
        return "ce que nous portons : " + CV.nom(CV.cargaison(c)["quoi"])
    return BUTIN.get(((c.mission or {}).get("contenu") or {}).get("type"))


def _riposte(c, q):
    fautes = [f for f in F.etat(c)["fautes"] if f["envers"] == q["proprio"] and f["sue"] is not None and f["sorte"] in VEXANTS and c.jour - f["jour"] < RANCUNE_LONGUE]
    if fautes:
        pire = max(fautes, key=lambda f: (f["gravite"], f["jour"]))
        return "riposte", f"{_nom(c, q['proprio'])} nous accuse {_d(pire['texte'])}, et veut nous le faire payer"


def _guerre(c, q):
    camp, notre = FACTION.get(org(c.societe, q["proprio"]).lieu), A.servi(c)
    if not camp or camp == notre:
        return None
    haine = c.monde["hostilite"].get(H.paire(camp, notre), 0)
    if q["metier"] == "patrouille" and c.relations.get(camp, 0) <= A.RANCUNE:
        return "guerre", f"{H.LE[camp]} nous tient pour ennemis, après tout ce que nous lui avons fait.{_cause(c, camp, notre)}"
    if not c.onu and haine >= GUERRE and q["metier"] == "patrouille":
        return "guerre", f"{H.LE[camp]} et {H.LE[notre]} se font la guerre, et nous servons {H.LE[notre]}.{_cause(c, camp, notre)}"
    if q["metier"] == "rodeur" and org(c.societe, q["proprio"]).genre != "reseau" and haine >= COURSE:
        return "course", f"{_nom(c, q['proprio'])} arme des vaisseaux de course contre {H.LE[notre]}.{_cause(c, camp, notre)}"
    return None


def _client(c, q):
    """Nous aidons quelqu'un qu'il combat : nous arrêter, c'est l'atteindre."""
    client = ((c.mission or {}).get("contenu") or {}).get("client")
    if q["metier"] == "patrouille" and client in c.societe["orgs"] and client != q["proprio"] and c.societe["ententes"].get(H.paire(client, q["proprio"]), 0) <= ENNEMI:
        return "client", f"{_nom(c, q['proprio'])} est au plus mal avec {_nom(c, client)}, et c'est pour ce client que nous voyageons"


def _proie(c, q):
    if q["metier"] != "rodeur":
        return None
    if prise := butin(c):
        return "proie", f"il veut {prise}"
    if c.societe["orgs"][q["proprio"]]["caisse"] < AUX_ABOIS:
        return "proie", f"la caisse {de(org(c.societe, q['proprio']))} est vide, et un vaisseau comme le nôtre se revend en pièces"


def raison(c, q):
    """(sorte, phrase), ou None s'il n'a rien contre nous ni rien à y gagner."""
    if q["proprio"] not in c.societe["orgs"]:
        return None
    if r := _riposte(c, q):
        return r
    if A.hostile(c, q) and (r := _guerre(c, q) or _proie(c, q)):
        return r
    camp = FACTION.get(org(c.societe, q["proprio"]).lieu)
    return _client(c, q) if camp != c.allegeance["camp"] and not (c.onu and org(c.societe, q["proprio"]).genre == "onu") else None


def politique(c, q):
    """Ce que son propriétaire fait d'un vaisseau qui tait son nom : une clé de factions.INCONNU, ou None."""
    return FA.inconnu(c.societe, c.monde, q["proprio"]) if q["proprio"] in c.societe["orgs"] else None


def raison_inconnu(c, q):
    """La même chose que raison, quand il nous a remarqués sans savoir qui nous sommes. Seule la politique des siens peut alors l'y pousser."""
    p = politique(c, q)
    if p == "tirer":
        return "peur", f"{_nom(c, q['proprio'])} craint une attaque, et ses vaisseaux tirent sur ceux qui taisent leur nom"
    if p == "ranconner":
        return "rancon", f"{_nom(c, q['proprio'])} réclame un péage à ceux qui passent sans dire leur nom, et le prend de force"
    return None
