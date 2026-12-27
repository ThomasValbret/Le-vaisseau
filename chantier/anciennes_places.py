"""Reprendre une partie enregistrée quand les planètes avaient des places inventées et les moteurs une puissance qu'ils n'ont pas.

Une telle partie garde sa date : elle a commencé en janvier 2155. À quai, rien d'autre ne change. En route, le vaisseau allait trop vite pour
ses vrais moteurs, vers une planète qui n'est plus là : il se retrouve au bout de sa route, à finir son accostage.
"""

from societe import orbites as R
from technologies import calendrier as CAL

from .transferts import soleil

LOIN = 1e6   # m : mille kilomètres à finir


def remettre_en_place(c):
    s = c.societe
    if "debut" in s:
        return
    s["debut"] = CAL.AVANT_LES_VRAIES_PLACES
    solaire, contenu = c.vie.get("solaire"), (c.mission or {}).get("contenu") or {}
    if not solaire or not solaire.get("integre") or not contenu.get("vers"):
        return
    from . import bord3d as B3
    port, vitesse = B3._port(c, contenu["vers"], float(solaire.get("jour0") or c.jour) + float(solaire.get("secondes") or 0) / 86400)
    solaire["position"], solaire["vitesse"] = [port[0] - LOIN, *port[1:]], list(vitesse)
    vol = c.bord3d.vol if getattr(c, "bord3d", None) else None
    if vol and solaire.get("vol_solaire"):
        vol.position, vol.champ = tuple(solaire["position"]), soleil()
        vol._vitesse(tuple(solaire["vitesse"]))
    for k in ("arrivee", "passage", "passe", "compte", "finit", "file", "coupe", "trace", "spirale", "plongee", "bas", "evasion", "porte", "etape", "coup"):   # le pilote refait sa route
        solaire.pop(k, None)
    # Si près, on finit dans le repère du port : une route entière autour du Soleil n'aurait pas de sens.
    solaire["entraine"], solaire["arrivee"] = True, float(solaire.get("secondes") or 0) + 3600
    c.noter(f"Les cartes du ciel ont été corrigées. Le pilote vous annonce déjà en vue du port ({contenu['vers']}).")
