"""Première parole. La mission porte l'acte en cours, le calendrier du monde le date."""
from . import bord3d as B3, commandement as COM, detours as DT, horloge as H, identifiants as IDS
from .vaisseau import Interdit


DUREE = 2 * 60 * H.MINUTE


def concerne(c, choix):
    # L'effet identifie aussi le texte des anciennes sauvegardes, sans dépendre du rang.
    return ("quarts" in c.vie and c.mission["contenu"].get("id") == "premiere_parole"
            and c.etape()["moment"] == "arrivee" and choix["effets"].get("drapeau") == "parole_tenue")


def _sur_place(c):
    # L'enveloppe du rendez-vous suffit pour la lecture. Elle n'atteste aucun accès au quai.
    return B3.au_port(c) or DT.port_amarrage(c) == c.mission["contenu"]["vers"]


def commencer(c):
    lecteur = IDS.personne(c)
    if lecteur is None or not COM.titulaire_peut_agir(c):
        raise Interdit("Le titulaire ne peut pas lire les noms.")
    if not _sur_place(c):
        raise Interdit("Le vaisseau n’est pas au rendez-vous.")
    c.mission["lecture_pallas"] = {"lecteur": lecteur, "debut": H.instant(c), "etape": c.mission["etape"]}
    return ["Vous commencez la lecture des 1 312 noms. Elle prendra deux heures."]


def reste(c):
    """Secondes encore nécessaires ou None en l'absence de lecture. Lecture sans effet."""
    acte = (c.mission or {}).get("lecture_pallas")
    if acte:
        return max(0, acte["debut"] + DUREE - H.instant(c))


def actualiser(c):
    """Une interruption rouvre le choix sans terminer le travail à la place du lecteur."""
    acte = (c.mission or {}).get("lecture_pallas")
    if not acte:
        return
    if (acte["etape"] != c.mission["etape"] or acte["lecteur"] != IDS.personne(c)
            or not COM.titulaire_peut_agir(c) or not _sur_place(c)):
        del c.mission["lecture_pallas"]
        return
    if reste(c):
        return
    # Restituer l'étape avant le jugement ordinaire et consommer l'acte une seule fois.
    del c.mission["lecture_pallas"]
    if c.etape():
        for numero, (choix, obstacle) in enumerate(c.choix(), 1):
            if not obstacle and concerne(c, choix):
                return c._appliquer_choix(numero, choix)
