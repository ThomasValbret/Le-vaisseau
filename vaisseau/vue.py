"""Projection de la partie pour la page : seulement ce que le capitaine peut savoir."""

from copy import deepcopy

from . import scenario as S
from .combat import ADVERSAIRES, CYBERS, IAS, MINUTES, MISSIONS, PIRATAGES, TECHNOS
from .interface import decrire_effets, decrire_liens, decrire_ordre, epilogue
from .moteur import OrdreInvalide, pct
from .plan import SALLES, exporter, places

LIEU = {"tenir": "passerelle", "verifier": "com", "confirmer": "com", "soigner": "infirmerie", "veiller": "infirmerie"}


def plan():
    return {**exporter(S.MODULES), "salles": {k: {"nom": S.MODULES.get(k, "Quartiers"), "places": places(k)} for k in SALLES}}


def lieu(p, uid):
    """Salle où cette personne passera le quart avec son ordre actuel."""
    e = p.effet(uid)
    if e["fait"] == "reparer":
        return e["cible"]
    if e["fait"] == "repos" and p.equipage[uid]["sante"] < 600:
        return "infirmerie"
    return LIEU.get(e["fait"], "quartiers")


def choix_possibles(p, uid):
    """Chaque ordre valide avec son effet annoncé, calculé sur une copie."""
    copie = deepcopy(p)
    ordres = [("repos", None, False), ("tenir", "passerelle", False)]
    for cle in S.MODULES:
        ordres += [("reparer", cle, False), ("reparer", cle, True)]
    ordres += [("soigner", u, False) for u in p.vivants() if p.equipage[u]["sante"] < 1000]
    ordres += [("verifier", None, False), ("confirmer", None, False)]
    resultat = []
    for verbe, cible, piece in ordres:
        try:
            copie.ordonner(uid, verbe, cible, piece)
        except OrdreInvalide:
            continue
        commande = " ".join(str(x) for x in (uid, verbe, cible, "piece" if piece else None) if x is not None)
        resultat.append({"commande": commande, "salle": lieu(copie, uid) if verbe == "repos" else
                         cible if verbe == "reparer" else LIEU[verbe], "texte": decrire_ordre(copie, uid)})
        texte, effet = resultat[-1]["texte"], copie.effet(uid)
        # Réparer avec ou sans pièce : deux moitiés d'une même ligne.
        demi = verbe == "reparer" and copie.pieces > 0 and not effet["refus"]
        resultat[-1].update(demi=demi, court=f"avec une pièce : +{pct(effet['gain'])}" if demi and piece
                            else f"réparer {S.MODULES[cible]} : +{pct(effet['gain'])}" + (f" [{effet['ambiance']}]" if effet["ambiance"] else "")
                            if demi else texte)
    return resultat


def _message(p):
    m = S.MESSAGES[p.message]
    if not p.message_recu():
        return {"etat": "aucun"}
    vue = {"etat": "ouvert" if p.message_ouvert() else "regle", "texte": m["texte"], "de": m["de"],
           "action": m["action"], "limite": S.QUART_LIMITE}
    if p.decision:
        vue["choix"] = m["action"] if p.decision["choix"] == "suivre" else "ignorer"
        return vue
    vue["intention"] = p.intention
    vue["avis"] = pct(p.avis_du_bord()) if p.rapports else None
    vue["reponse"] = p.reponse_prevue if p.reponse_prevue and p.reponse_prevue > p.quart else None
    vue["rapports"] = []
    for r in p.rapports:
        if r["nature"] == "observé":
            texte = f"{r['source']} répond en direct : " + ("c'est bien son message." if r["authentique"] else "ce n'est pas son message.")
        else:
            quoi, lectures = S.CONTROLES[r["controle"]]
            texte = f"{r['source']} déclare : {quoi}, {lectures[r['authentique']]} (fiable à {pct(r['fiabilite'])})."
        vue["rapports"].append({"sur": r["nature"] == "observé", "texte": texte})
    vue["risques"] = [[nom, decrire_effets(p.bilan_choix(choix, True)), decrire_effets(p.bilan_choix(choix, False))]
                      for choix, nom in (("suivre", m["action"]), ("ignorer", "ignorer"))]
    vue["retard"] = f"Chaque quart d'attente ajoute {pct(m['retard'])} de freinage si vous suivez."
    return vue


def vue_vaisseau(p):
    futur = p.prevoir()
    equipage = []
    for uid, q in p.equipage.items():
        vivant = q["sante"] > 0
        equipage.append({
            "uid": uid, "nom": q["nom"], "role": q["role"], "vivant": vivant, "sante": q["sante"],
            "fatigue": q["fatigue"], "confiance": q["confiance"], "competences": q["competences"],
            "bacle": p.bacle(uid),
            "attente": f"{q['attente'][2]}, avant la fin du quart {q['attente'][1]}"
                       if q["attente_etat"] == "en cours" else None,
            "liens": decrire_liens(p, uid) if vivant else "",
            "lieu": lieu(p, uid) if vivant else None,
            "ordre": decrire_ordre(p, uid) if vivant else "mort·e",
            "alerte": bool(vivant and not p.fin and p.effet(uid)["refus"]),
            "choix": choix_possibles(p, uid) if vivant and not p.fin else []})
    return {
        "graine": p.graine, "quart": min(p.quart, S.QUARTS_MAX), "quarts": S.QUARTS_MAX, "pieces": p.pieces,
        "rescapes": p.rescapes, "arrivee": None if p.fin else p.arrivee_estimee(),
        "freinage": p.freinage, "requis": p.requis, "freinage_prevu": futur.freinage,
        "air": p.air, "air_prevu": futur.air,
        "modules": [{"cle": k, "nom": nom, "etat": p.modules[k], "prevu": futur.modules[k],
                     "panne": p.fuite and k == p.panne} for k, nom in S.MODULES.items()],
        "equipage": equipage, "message": _message(p), "fin": p.fin,
        "epilogue": epilogue(p).strip() if p.fin else None}


def vue_combat(c):
    avis = c.conseil()
    return {"minute": c.pas * MINUTES, "techno": TECHNOS[c.techno]["nom"], "ia": IAS[c.ia]["nom"] + (" (isolée)" if c.ia_muette else ""), "ia_muette": c.ia_muette,
            "tableaux": c.tableaux(), "ordres": c.ordres, "stocks": c.stocks,
            "conseil": {"raison": avis["raison"], "confiance": pct(avis["confiance"])} if avis else None,
            "chaleur": c.chaleur, "surchauffe": c.surchauffe(), "journal": c.journal, "fin": c.fin,
            "adversaire": c.lui["nom"],
            "choix": {"radiateurs": {"sortis": "sortis", "rentres": "rentrés"}, "laser": {"non": "non", "oui": "oui"},
                      "bouclier": {"non": "non", "oui": "oui"} if c.bouclier else {"non": "aucun"}, "flanc": S.MODULES, "reparer": {"rien": "rien", **S.MODULES},
                      "drones": {k: m["nom"] for k, m in MISSIONS.items() if c.drones or k == "bord"},
                      "piratage": {k: v for k, v in PIRATAGES.items() if c.cyber != "aucun" or k == "rien"}}, "retour": c.retour() if c.fin else None}


def options_combat():
    return {nom: [{"cle": k, "nom": t["nom"][0].upper() + t["nom"][1:], "texte": t["texte"]} for k, t in table.items()]
            for nom, table in (("adversaires", ADVERSAIRES), ("technos", TECHNOS), ("ias", IAS), ("cybers", CYBERS))}
