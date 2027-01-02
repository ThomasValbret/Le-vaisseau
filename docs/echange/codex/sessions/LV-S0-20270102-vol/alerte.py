"""Étude H−6, sans dépendance de production ni accès au calendrier en écriture.

L'appelant ne fournit que les reçus de manœuvre actifs du destinataire,
à la date confirmée. Tout nouvel événement, retrait ou transmission en cours
de pas doit déjà constituer une échéance du contrôleur.
"""
from dataclasses import dataclass

H6 = 6 * 3600


@dataclass(frozen=True)
class Avis:
    occurrence: str
    revision_ordre: str  # nouvelle version seulement pour une modification pertinente
    manoeuvre: int
    recu: int
    destinataire: str

    @property
    def cle(self):
        return self.destinataire, self.occurrence, self.revision_ordre


def borne(date, demande, personne, avis, signales):
    """Nombre de secondes à demander au contrôleur avant réévaluation."""
    if demande < 0:
        raise ValueError("Durée négative")
    echeances = [a.manoeuvre - H6 for a in avis if a.destinataire == personne
                 and a.recu <= date < a.manoeuvre and a.cle not in signales]
    return min(demande, max(0, min(echeances) - date)) if echeances else demande


def a_signaler(date_confirmee, personne, avis, signales):
    """À réévaluer sur les avis encore actifs après le retour du contrôleur.

    Seule la livraison effective de l'alerte au destinataire fait enregistrer
    les clés retournées, avec les reçus de la personne. Le reliquat reste
    manuel. Aucun ordre, réponse de scénario ou clic de validation requis.
    """
    return {a.cle for a in avis if a.destinataire == personne and a.recu <= date_confirmee
            and a.manoeuvre - H6 <= date_confirmee < a.manoeuvre} - set(signales)
