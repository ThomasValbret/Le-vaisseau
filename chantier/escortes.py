"""Ceux qui font route avec nous.

Un vaisseau d'escorte n'est pas fait pour la bataille : c'est une coque du registre (societe/coques.py), avec son propriétaire, son âge et ses
cicatrices. Il attendait à quai, il part le même jour que nous, la carte le montre, nos capteurs le voient. Son voyage est inscrit comme tous les
autres ; il porte seulement avec = AVEC_NOUS, et sa place est la nôtre. Au combat, il vient tel qu'il est, et ce qu'il y perd lui reste.
Il nous quitte à l'arrivée, ou dès que nous lui avons tiré dessus.
"""
from random import Random

from societe import coques as Q
from societe import orbites as R
from societe.catalogue import org

from . import allegeance as A
from . import histoire as H
from . import identite as ID

EN_ETAT = 600            # sur 1000 : en dessous, personne n'envoie un vaisseau en protéger un autre
CONVOI = 4               # cargos que nous confie une mission de convoi


def _voyages(c):
    return [n for n in c.societe.get("navires", ()) if n.get("avec") == Q.AVEC_NOUS]


def compagnons(c):
    """[coque] de ceux qui voyagent avec nous, tels qu'ils sont aujourd'hui."""
    return [q for n in _voyages(c) if (q := Q.coque(c.societe, n)) and not q.get("fin")]


def escorte(c):
    """Ceux qui voyagent avec nous pour se battre."""
    return [q for q in compagnons(c) if q["metier"] in Q.ARMES]


def convoi(c):
    """Ceux que nous gardons."""
    return [q for q in compagnons(c) if q["metier"] not in Q.ARMES]


def attendent(c, m, metier="patrouille", combien=None):
    """[coque] : ceux qui sont à quai et que le client enverrait avec nous, les siens d'abord, le plus fort en tête."""
    s, qui = c.societe, m.get("client")
    prises = {n.get("coque") for n in s.get("navires", ())}

    def convient(q):
        if q["metier"] != metier or q["lieu"] != m.get("de", c.lieu) or q.get("fin") or q["etat"] < EN_ETAT or q["id"] in prises or q["proprio"] not in s["orgs"]:
            return False
        return q["proprio"] == qui or qui in s["orgs"] and s["ententes"].get(H.paire(q["proprio"], qui), 0) > 30 and not A.hostile(c, q)
    return sorted((q for q in s.get("coques", {}).values() if convient(q)), key=lambda q: (q["proprio"] != qui, -Q.force(q), q["id"]))[:m.get("escorte", 0) if combien is None else combien]


def partir(c):
    """Le jour du départ. S'il manque quelqu'un à quai, le client fait sortir un vaisseau que le registre ne connaissait pas encore."""
    m = c.mission["contenu"]
    if c.mission.get("escortee") or not (m.get("escorte") or m.get("type") == "convoi"):
        return
    c.mission["escortee"] = True
    s, r, mois, de = c.societe, Random(f"escorte|{c.graine}|{c.jour}"), c.monde["mois"], m.get("de", c.lieu)
    from societe.navires import NOMS
    proprio = m.get("client") if m.get("client") in s["orgs"] else next((o for o in sorted(s["orgs"]) if org(s, o).genre == "onu"), None)
    ceux = []
    for metier, combien in (("patrouille", m.get("escorte", 0)), ("cargo", CONVOI if m.get("type") == "convoi" else 0)):
        groupe = attendent(c, m, metier, combien)
        while proprio and len(groupe) < combien:
            groupe.append(Q.nouvelle(s, c.monde, f"{r.choice(NOMS)} {r.randint(2, 99)}", proprio, metier, de, mois))
        ceux += groupe
    for q in ceux:
        s["numero"] = s.get("numero", 0) + 1
        n = {"id": f"n{s['numero']}", "nom": q["nom"], "genre": q["metier"], "proprio": q["proprio"], "de": de, "vers": m.get("vers", de), "depart": R.mois_du_jour(s, c.jour), "arrivee": 0.0, "charge": None, "clandestin": False,
             "avec": Q.AVEC_NOUS, "coque": q["id"]}
        q["lieu"], q["depuis"] = None, int(mois)
        s["navires"].append(n)
        ID.apprendre(c, n, canal="radio", fondement="présentation au départ du convoi", source=q["nom"])
    _dater(c)
    if ceux:
        c.noter("Font route avec nous : " + ", ".join(dire(c, q) for q in ceux) + ".")


def _dater(c):
    """Ils arriveront quand nous arriverons, quoi qu'il nous arrive en chemin."""
    fin = c.jour + max(1, c.mission["duree"] - c.mission["jours"]) + 1
    for n in _voyages(c):
        n["arrivee"] = round(R.mois_du_jour(c.societe, fin), 4)


def jour(c):
    if c.mission:
        partir(c)                 # une partie commencée quand l'escorte n'était encore qu'un nombre
        _dater(c)
    else:
        arriver(c, c.lieu)


def arriver(c, lieu):
    """Le voyage est fini : chacun s'amarre et reprend sa vie."""
    for n in _voyages(c):
        from societe.navires import en_derive
        if en_derive(n):
            n.pop("avec", None)
            continue
        if q := Q.coque(c.societe, n):
            q["lieu"], q["depuis"] = lieu, c.monde["mois"]
        c.societe["navires"].remove(n)


def quitter(c, coque):
    """Il ne voyage plus avec nous. Il est encore là, et suit la même route, mais pour son compte."""
    for n in _voyages(c):
        if n["coque"] == coque:
            del n["avec"]
            return True
    return False


def dire(c, q):
    etat = "" if q["etat"] >= 850 else ", déjà marqué" if q["etat"] >= 500 else ", très abîmé"
    return f"{Q.NOM_METIER[q['metier']]} {q['nom']}, {org(c.societe, q['proprio']).nom}{etat}"
