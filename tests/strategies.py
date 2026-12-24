"""Joueurs automatiques : ils n'utilisent que ce que le joueur voit."""

from vaisseau import scenario as S
from vaisseau.moteur import OrdreInvalide


def essayer(p, uid, *ordre):
    try:
        p.ordonner(uid, *ordre)
        return p.refus(uid) is None
    except OrdreInvalide:
        return False


def gerer(p, politique):
    """Équipe raisonnable. politique : suivre, ignorer, verifier ou confirmer."""
    for u in p.vivants():
        p.ordonner(u, "repos")
    libres = [u for u in p.vivants() if p.equipage[u]["fatigue"] < 650]

    def affecter(preferes, *ordre):
        for u in preferes:
            if u in libres and essayer(p, u, *ordre):
                libres.remove(u)
                return True
            if u in libres:
                p.ordonner(u, "repos")
        return False

    if p.message_ouvert():
        if politique == "verifier" and p.controles_restants():
            affecter([4, 3], "verifier")
            if p.quart == S.QUART_MESSAGE:
                affecter([3, 6], "verifier")
        if politique == "confirmer":
            affecter([4], "confirmer")
        if politique in ("suivre", "ignorer"):
            p.decider(politique)
        elif politique == "verifier" and not p.controles_restants():
            p.decider("suivre" if p.avis_du_bord() >= 500 else "ignorer")
        elif politique == "confirmer" and any(r["nature"] == "observé" for r in p.rapports):
            p.decider("suivre" if p.avis_du_bord() >= 500 else "ignorer")
    affecter([3, 6, 2], "tenir", "passerelle")
    if p.fuite:
        affecter([1, 2], "reparer", p.panne, p.pieces > 0)
        affecter([2, 6], "reparer", p.panne, p.pieces > 1)
    blesses = [u for u in p.vivants() if p.equipage[u]["sante"] < 700 and u != 5]
    if blesses:
        affecter([5], "soigner", min(blesses, key=lambda u: p.equipage[u]["sante"]))
    for cle in sorted(("vie", "reacteur"), key=p.modules.get):
        if p.modules[cle] < 850:
            affecter([2, 1, 6, 4], "reparer", cle)


def jouer_auto(p, politique):
    while not p.fin:
        if politique != "passif":
            gerer(p, politique)
        p.jouer_quart()
    return p
