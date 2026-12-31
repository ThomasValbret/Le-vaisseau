"""Qui est cet écho, et pourquoi s'en prend-il à nous ? Ce que le bord en sait, jamais ce qui est vrai.

Le registre connaît tout ; le bord, non. Un vaisseau armé n'a pas de transpondeur : à portée de nos capteurs, ce n'est d'abord qu'un écho numéroté.
On apprend son nom lorsqu'un échange le déclare ou que nos capteurs ont assez étudié sa coque. Cette
étude suit la loi de societe/guet.py, la même que pour ceux qui nous étudient ; un fichier de signatures l'accélère. Une coque reconnue le reste.

Savoir qui tire demande deux choses : avoir vu partir le tir, et avoir reconnu le vaisseau qui était là. Savoir pourquoi en demande une troisième :
que la raison soit publique. Une envie de pillage ou la peur d'un inconnu ne se lisent pas sur une coque.
"""
from copy import deepcopy
from random import Random

from objets.catalogue import OBJETS, sues as connues_a_bord
from societe import guet as G
from societe import navires as N

from . import histoire as H
from . import horloge as HOR
from . import identifiants as IDS

AMI = 25                 # seuil utilisable par un fournisseur de rapports alliés
METHODE = 0.2            # ce que vaut un bord sans aucun fichier, sur 1
FICHIER = 400            # ce que vaut un fichier de signatures parfait, voir objets/donnees/15_liaisons.txt
IGNORE = "nous ne savons pas pourquoi"


def cle(n):
    return n.get("coque") or n["id"]


def reconnus(c):
    """Copies des identifications réellement portées à ce capitaine."""
    return deepcopy(c.vie.get("identifications_recues", {}).get(IDS.personne(c), {}))


def identification(c, n):
    """Une désignation de voyage ne constitue pas un identifiant de coque."""
    return deepcopy(c.vie.get("identifications_recues", {}).get(IDS.personne(c), {}).get(n.get("coque")))


def connu(c, n):
    return n["genre"] not in N.DISCRETS or identification(c, n) is not None


def echo(id_):
    """Un navire de ligne courte porte sa ligne dans son identifiant : son écho ne doit pas la dire."""
    return f"Écho {id_[1:] if id_[1:].isdigit() else 'C' + str(1000 + H.tirage(id_) % 9000)}"


def nom(c, n):
    if note := identification(c, n):
        return note["nom"]
    return n["nom"] if n["genre"] not in N.DISCRETS else echo(n["id"])


def savoir(c):
    """De 0 à 1 : ce que le bord sait tirer d'une coque lointaine."""
    sues = connues_a_bord(c.bord)
    fichiers = [o for o in OBJETS.values() if o.type == "liaison" and o.details["genre"] == "fichier" and o.ouvert(sues)]
    return min(1.0, METHODE + sum(o.ameliorees(sues)["analyse"] for o in fichiers) / FICHIER)


def apprendre(c, n, *, canal="capteurs", fondement="comparaison de signatures", source="veille du bord"):
    """Le fournisseur atteste une identification reçue pour une coque précise."""
    identifiant, coque = IDS.personne(c), n.get("coque")
    if identifiant is None or coque is None:
        return False
    date = HOR.instant_du_pas(c)
    note = {"nom": n["nom"], "genre": n["genre"], "proprio": n["proprio"],
            "date": date, "source": source, "canal": canal, "fondement": fondement}
    c.vie.setdefault("identifications_recues", {}).setdefault(identifiant, {})[coque] = note
    from . import temoignages as TEM
    TEM.verser_document(c, "identifications", coque, "identification", note,
                        destinataire=TEM.adresse_personnelle(c))
    return True


def etudier(c, n, part, sait):
    """Un jour de regards sur cet écho. part : sa distance, rapportée à notre portée. Vrai si nous savons désormais qui c'est."""
    if connu(c, n) or Random(f"{c.graine}|identite|{cle(n)}|{c.jour}").random() >= G.reconnaitre(part, sait):
        return False
    return apprendre(c, n)


def tireur(c, t):
    """(nom, raison) de celui qui a tiré cette salve, tels que nous les savons. None : nous l'ignorons."""
    if not t["signe"]:
        return None, None
    if note := identification(c, {"coque": t["tireur"]}):
        return note["nom"], None
    return echo(t["navire"]), None
