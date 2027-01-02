"""Date unique de la carrière, à la seconde, indépendante de la vue et du régime de vol.

Le calendrier conserve ses champs historiques jour/minute. La seconde restante
est un état sauvegardé, non une dette de temps dans un client ou une bataille.
Le pas de calcul est choisi par les systèmes, mais ils ne possèdent pas de date.
"""
from math import ceil, isfinite
from contextvars import ContextVar

# La date de calcul d’un pas est fournie par le calendrier, jamais par un solveur.
_PAS_EN_COURS = ContextVar("pas_mondial", default=None)

JOUR = 86400
MINUTE = 60


def seconde(c):
    """Seconde déjà vécue depuis la dernière minute civile."""
    return (c.vie.get("horloge") or {}).get("seconde", 0)


def dans_le_jour(c):
    return MINUTE * (c.vie.get("quarts") or {}).get("minute", 0) + seconde(c)


def instant(c):
    """Secondes écoulées depuis le début du jour 1."""
    return (c.jour - 1) * JOUR + dans_le_jour(c)


def instant_du_pas(c):
    """Date de fin du pas en cours, sinon date civile effective.

    Le calendrier publie ce contexte transitoire aux solveurs. Il ne constitue
    pas un compteur sauvegardé ou une seconde avance du temps.
    """
    pas = _PAS_EN_COURS.get()
    return pas[1] if pas is not None and pas[0] is c else instant(c)


def echantillons_du_pas(c):
    """Échantillons transitoires partagés avec les résolveurs du pas en cours."""
    pas = _PAS_EN_COURS.get()
    return pas[2] if pas is not None and pas[0] is c else {}


def date(c):
    return c.jour + dans_le_jour(c) / JOUR


def reprendre(c):
    """Ancienne sauvegarde : conserver une fraction de minute solaire déjà vécue.

    Ne pas inventer des journées de quarts manquantes si un ancien moteur a
    accumulé une divergence plus grande. Dans ce cas le calendrier civil fait
    foi et l'origine du temps de route est recalée, sans toucher à la position.
    """
    h = c.vie.setdefault("horloge", {})
    if "seconde" in h:
        return
    solaire = c.vie.get("solaire") or {}
    reste = 0
    if c.mission and solaire.get("vol_solaire"):
        delta = round((solaire["jour0"] - c.jour) * JOUR + solaire["secondes"] - dans_le_jour(c), 6)
        if -1e-5 <= delta < MINUTE:
            reste = min(MINUTE - 1, max(0, round(delta)))
        else:
            h["ancien_ecart_solaire"] = delta
            solaire["jour0"] = date(c) - solaire["secondes"] / JOUR
    h["seconde"] = reste


def prochaine_salve(c):
    """Échéance future du registre, arrondie à la première seconde atteinte."""
    t = date(c)
    from . import registre_spatial as RS
    if RS.pas_detail(c):
        return 1
    arrivees = [x["arrive"] for x in RS.routes(c) if x["arrive"] > t]
    return max(1, ceil((min(arrivees) - t) * JOUR - 1e-6)) if arrivees else None


def avancer(c, secondes, physique, minutes, limite, interrompre=lambda: False, *,
            echeances=lambda: (), pas_fin=lambda: False):

    """Ordonne les calculs, sans connaître le voyage, les armes ni l'affichage.

    physique(dt): fait vivre les systèmes continus pendant dt secondes.
    minutes(n): traite les échéances discrètes et avance le calendrier de n minutes.
    limite(): durée de calcul souhaitée en minutes (peut varier à chaque pas).
    pas_fin(): demande un calcul à la seconde tant que le couplage le nécessite.
    Un appel partiel fait réellement avancer la physique. Un pas interrompu ne
    reporte jamais la durée non jouée. Aucun appel de lecture ne touche la date.
    """
    if (isinstance(secondes, bool) or not isinstance(secondes, (int, float))
            or not isfinite(secondes) or secondes < 0 or int(secondes) != secondes):
        raise ValueError("La durée doit être un nombre entier de secondes positif ou nul.")
    reprendre(c)
    reste = int(secondes)
    evenements = list(echeances())
    if any(e.get("pause") for e in evenements):
        return evenements
    while reste:
        q = c.vie["quarts"]
        s = seconde(c)
        # Un pas ne peut franchir une échéance journalière ni sauter la fin
        # d'une minute déjà commencée. En vol calme on groupe les minutes.
        pas = max(1, int(limite()))
        borne = MINUTE - s if s else MINUTE * min(pas - q["minute"] % pas, (JOUR // MINUTE) - q["minute"])
        h = min(reste, borne, prochaine_salve(c) or reste)
        if h > 1 and pas_fin():
            h = 1
        if s + h >= MINUTE and (s + h) % MINUTE:
            h -= (s + h) % MINUTE
        from . import registre_spatial as RS
        avant = RS.preparer_projectiles(c)
        jeton = _PAS_EN_COURS.set((c, instant(c) + h, avant))
        try:
            physique(h)
            RS.avancer_projectiles(c, avant)
            n, fraction = divmod(s + h, MINUTE)
            c.vie["horloge"]["seconde"] = fraction
            reste -= h
            if n:
                # La marche et les actes achevés pendant ces minutes ont la
                # même échéance que la physique. Le calendrier civil n'est
                # incrémenté qu'au terme de leur traitement par les quarts.
                evenements.extend(minutes(n))
        finally:
            _PAS_EN_COURS.reset(jeton)
        evenements.extend(echeances())
        if interrompre() or any(e.get("pause") for e in evenements):
            break
    return evenements
