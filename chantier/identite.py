"""Qui est cet écho, et pourquoi s'en prend-il à nous ? Ce que le bord en sait, jamais ce qui est vrai.

Le registre connaît tout ; le bord, non. Un vaisseau armé n'a pas de transpondeur : à portée de nos capteurs, ce n'est d'abord qu'un écho numéroté.
On apprend son nom de trois façons : ses propriétaires nous font confiance, il s'est nommé lui-même, ou nos capteurs ont assez étudié sa coque. Cette
étude suit la loi de societe/guet.py, la même que pour ceux qui nous étudient ; un fichier de signatures l'accélère. Une coque reconnue le reste.

Savoir qui tire demande deux choses : avoir vu partir le tir, et avoir reconnu le vaisseau qui était là. Savoir pourquoi en demande une troisième :
que la raison soit publique. Une envie de pillage ou la peur d'un inconnu ne se lisent pas sur une coque.
"""
from random import Random

from objets.catalogue import OBJETS, sues as connues_a_bord
from societe import guet as G
from societe import navires as N

from . import histoire as H
from . import travaux as T

AMI = 25                 # confiance à partir de laquelle un propriétaire nous dit où sont ses vaisseaux armés
METHODE = 0.2            # ce que vaut un bord sans aucun fichier, sur 1
FICHIER = 400            # ce que vaut un fichier de signatures parfait, voir objets/donnees/15_liaisons.txt
PUBLIQUES = ("riposte", "guerre", "course")      # ces raisons-là, quiconque suit les nouvelles les devine en apprenant le nom
IGNORE = "nous ne savons pas pourquoi"


def cle(n):
    return n.get("coque") or n["id"]


def reconnus(c):
    """{coque: jour où nous avons su qui c'était}."""
    return c.vie.setdefault("reconnus", {})


def connu(c, n):
    return n["genre"] not in N.DISCRETS or cle(n) in c.vie.get("reconnus", ()) or T.contact(c, n["proprio"]) >= AMI


def echo(id_):
    """Un navire de ligne courte porte sa ligne dans son identifiant : son écho ne doit pas la dire."""
    return f"Écho {id_[1:] if id_[1:].isdigit() else 'C' + str(1000 + H.tirage(id_) % 9000)}"


def nom(c, n):
    return n["nom"] if connu(c, n) else echo(n["id"])


def savoir(c):
    """De 0 à 1 : ce que le bord sait tirer d'une coque lointaine."""
    sues = connues_a_bord(c.bord)
    fichiers = [o for o in OBJETS.values() if o.type == "liaison" and o.details["genre"] == "fichier" and o.ouvert(sues)]
    return min(1.0, METHODE + sum(o.ameliorees(sues)["analyse"] for o in fichiers) / FICHIER)


def apprendre(c, n):
    reconnus(c)[cle(n)] = c.jour


def etudier(c, n, part, sait):
    """Un jour de regards sur cet écho. part : sa distance, rapportée à notre portée. Vrai si nous savons désormais qui c'est."""
    if connu(c, n) or Random(f"{c.graine}|identite|{cle(n)}|{c.jour}").random() >= G.reconnaitre(part, sait):
        return False
    apprendre(c, n)
    return True


# --- Celui qui nous veut du mal ---------------------------------------------------------------------------
def pourquoi(sorte, phrase):
    """Ce que l'on devine de ses raisons, une fois que l'on sait qui il est. None si rien de public ne l'explique."""
    return phrase.rstrip(".") if sorte in PUBLIQUES else None


def tireur(c, t):
    """(nom, raison) de celui qui a tiré cette salve, tels que nous les savons. None : nous l'ignorons."""
    if not t["signe"]:
        return None, None
    if t["tireur"] in c.vie.get("reconnus", ()) or T.contact(c, t["proprio"]) >= AMI:
        return t["nom"], pourquoi(t["sorte"], t["raison"])
    return echo(t["navire"]), None
