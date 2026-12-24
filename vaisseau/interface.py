"""Interface texte : une seule page par quart, des commandes courtes."""

import unicodedata

from . import scenario as S
from .moteur import LIEN_FORT, LIEN_RUPTURE, OrdreInvalide, Partie, pct

ALIAS = {"r": "reparer", "t": "tenir", "v": "verifier", "c": "confirmer", "s": "soigner", "d": "repos",
         "dormir": "repos", "reposer": "repos"}
MODULES_ALIAS = {"survie": "vie", "transmissions": "com", "pont": "passerelle"}
NOMS_ORDRES = {"reparer": "réparer", "tenir": "tenir la passerelle", "verifier": "vérifier",
               "confirmer": "demander confirmation", "soigner": "soigner", "repos": "repos"}
AIDE = """COMMANDES
  1 reparer vie          Maud répare la survie (modules : reacteur, vie, passerelle, com, infirmerie)
  1 reparer vie piece    pareil, avec une pièce de rechange : bien plus efficace
  3 tenir passerelle     Solène pilote : le freinage avance presque deux fois plus vite
  5 soigner 2            Awa soigne le numéro 2
  4 verifier             Tomas contrôle le message : rapide, mais il peut se tromper
  4 confirmer            Tomas interroge le vrai expéditeur : sûr, réponse deux quarts plus tard
  2 repos                Idriss dort
  suivre / ignorer / attendre    votre décision sur le message, modifiable jusqu'à « fin »
  fin                    jouer le quart (6 heures)
  aide, quitter
Raccourcis : r, t, v, c, s, d (dormir). Exemple : 1 r vie p. Les ordres restent d'un quart à l'autre."""


def simplifier(texte):
    sans = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in sans if not unicodedata.combining(c))


def barre(valeur, largeur=10):
    plein = max(0, min(largeur, round(valeur * largeur / 1000)))
    return "#" * plein + "-" * (largeur - plein)


def decrire_effets(effets):
    """Traduit des effets en mots, dans un ordre fixe."""
    morceaux = []
    if effets.get("freinage"):
        morceaux.append(f"freinage à faire +{pct(effets['freinage'])}")
    if effets.get("air"):
        morceaux.append(f"air {effets['air'] // 10:+d} %")
    for cle, d in effets.get("modules", {}).items():
        morceaux.append(f"{S.MODULES[cle]} {d // 10:+d} %")
    if effets.get("blessure"):
        morceaux.append(f"un blessé (santé -{pct(effets['blessure'])})")
    if effets.get("pieces"):
        morceaux.append(f"{effets['pieces']:+d} pièces")
    if effets.get("rescapes"):
        morceaux.append(f"{effets['rescapes']} personnes sauvées")
    if effets.get("morts_dehors"):
        morceaux.append(f"{effets['morts_dehors']} morts dehors")
    if effets.get("confiance"):
        morceaux.append(f"confiance {effets['confiance'] // 10:+d} %")
    return ", ".join(morceaux) or "aucun effet"


def decrire_ordre(p, uid):
    """Ordre en cours et effet annoncé avant de jouer."""
    e = p.effet(uid)
    verbe, cible = e["demande"], p.ordres[uid][1]
    noms = {"reparer": f"réparer {S.MODULES.get(cible, '')}", "tenir": "tenir la passerelle",
            "verifier": "vérifier le message", "confirmer": "demander confirmation",
            "soigner": f"soigner {p.nom(cible)}" if verbe == "soigner" else "", "repos": "repos"}
    texte = noms[verbe] + (" avec une pièce" if p.ordres[uid][2] else "")
    if e["fait"] == "veiller":
        debut = "ira spontanément veiller" if verbe == "repos" else f"{texte} : REFUSERA, ira veiller"
        return f"{debut} {p.nom(e['cible'])} : santé +{pct(e['gain'])}"
    if e["refus"]:
        return f"{texte} : REFUSERA, {e['refus']} (se reposera)"
    if verbe == "reparer":
        texte += f" : module +{pct(e['gain'])}"
    elif verbe == "tenir":
        texte += f" : pilotage à {pct(e['gain'])}"
    elif verbe == "verifier":
        texte += f" : fiable à {pct(e['gain'])}"
    elif verbe == "confirmer":
        arrivee = p.quart + S.DELAI_REPONSE
        texte += f" : réponse sûre au quart {arrivee}"
        if arrivee > S.QUART_LIMITE:
            texte += " (TROP TARD pour décider)"
    elif verbe == "soigner":
        texte += f" : santé +{pct(e['gain'])}"
    return texte + f", fatigue {e['fatigue'] // 10:+d} %" + (f" [{e['ambiance']}]" if e["ambiance"] else "")


def decrire_liens(p, uid):
    """Seulement les liens qui changent quelque chose."""
    autres = [u for u in p.vivants() if u != uid]
    froids = [p.nom(u) for u in autres if p.lien(uid, u) < LIEN_RUPTURE]
    proches = [p.nom(u) for u in autres if p.liens[uid, u] >= LIEN_FORT]
    return ", ".join((["en froid avec " + " et ".join(froids)] if froids else [])
                     + (["très attaché·e à " + " et ".join(proches)] if proches else []))


def lignes_message(p):
    m = S.MESSAGES[p.message]
    if not p.message_recu():
        return ["MESSAGE  rien reçu pour l'instant"]
    if p.decision:
        return [f"MESSAGE  réglé au quart {p.decision['quart']} : vous avez choisi de "
                + (m["action"] if p.decision["choix"] == "suivre" else "l'ignorer") + "."]
    reste = S.QUART_LIMITE - p.quart
    lignes = [f"MESSAGE  « {m['texte']} »",
              f"  Signé : {m['de']}. Authenticité inconnue.",
              "  " + ("DERNIER QUART pour décider ; sans réponse, il sera ignoré." if reste == 0
                      else f"À décider avant la fin du quart {S.QUART_LIMITE}.")]
    for r in p.rapports:
        if r["nature"] == "observé":
            lignes.append(f"  Quart {r['quart']}, CONFIRMÉ : {r['source']} répond en direct, "
                          + ("c'est bien son message." if r["authentique"] else "ce n'est pas son message."))
        else:
            quoi, lectures = S.CONTROLES[r["controle"]]
            lignes.append(f"  Quart {r['quart']}, {r['source']} DÉCLARE (fiable à {pct(r['fiabilite'])}) : "
                          f"{quoi} : {lectures[r['authentique']]}.")
    if p.reponse_prevue and p.reponse_prevue > p.quart:
        lignes.append(f"  Demande de confirmation envoyée, réponse au quart {p.reponse_prevue}.")
    if p.rapports:
        lignes.append(f"  D'après ces rapports, le message aurait {pct(p.avis_du_bord())} de chances d'être vrai.")
    lignes.append("  Ce que vous risquez :")
    for choix, nom in (("suivre", m["action"]), ("ignorer", "ignorer")):
        for vrai in (True, False):
            lignes.append(f"    {nom:<16} si {'VRAI' if vrai else 'FAUX'} : "
                          + decrire_effets(p.bilan_choix(choix, vrai)))
    if m["retard"]:
        lignes.append(f"    Chaque quart d'attente ajoute {pct(m['retard'])} de freinage si vous suivez.")
    choix = {"suivre": m["action"].upper(), "ignorer": "IGNORER", None: "ATTENDRE"}[p.intention]
    lignes.append(f"  Décision préparée : {choix}  (suivre / ignorer / attendre)")
    return lignes


def ecran(p):
    futur, arrivee = p.prevoir(), p.arrivee_estimee()
    lignes = ["", "=" * 78,
              f"QUART {p.quart}/{S.QUARTS_MAX}   approche de Cérès, 2155   pièces : {p.pieces}"
              + (f"   rescapés : {p.rescapes}" if p.rescapes else ""),
              "=" * 78,
              f"Freinage  {barre(p.freinage * 1000 // p.requis)}  {pct(p.freinage)} sur {pct(p.requis)}"
              f"   -> {pct(futur.freinage)} à la fin du quart",
              f"Air       {barre(p.air)}  {pct(p.air)}   -> {pct(futur.air)} à la fin du quart"
              + ("   DANGER : on suffoque sous 25 %" if futur.air < 250 else ""),
              f"À ce rythme, arrivée au quart {arrivee if arrivee else '?'}"
              + ("   TROP TARD, il faut freiner plus fort" if not arrivee or arrivee > S.QUARTS_MAX else ""),
              "", "MODULES"]
    for cle, nom in S.MODULES.items():
        etat = "   EN PANNE : -9 % par quart, à remonter à 60 %" if p.fuite and cle == p.panne else ""
        lignes.append(f"  {nom:<14}{barre(p.modules[cle])}  {pct(p.modules[cle]):>5} -> "
                      f"{pct(futur.modules[cle]):>5}  [{cle}]{etat}")
    lignes += ["", "ÉQUIPAGE"]
    for uid, q in p.equipage.items():
        if q["sante"] == 0:
            lignes.append(f"  {uid} {q['nom']} : mort·e")
            continue
        c = q["competences"]
        lignes.append(f"  {uid} {q['nom']:<7}{q['role']:<20}santé {pct(q['sante']):>5}  fatigue {pct(q['fatigue']):>5}"
                      f"  confiance {pct(q['confiance']):>5}" + ("  (bâcle)" if p.bacle(uid) else ""))
        lignes.append(f"      technique {c['technique'] // 10}, pilotage {c['pilotage'] // 10}, "
                      f"signal {c['signal'] // 10}, soin {c['soin'] // 10}")
        if q["attente_etat"] == "en cours":
            lignes.append(f"      attend, avant la fin du quart {q['attente'][1]} : {q['attente'][2]}")
        liens = decrire_liens(p, uid)
        if liens:
            lignes.append(f"      {liens}")
        lignes.append(f"      > {decrire_ordre(p, uid)}")
    return "\n".join(lignes + [""] + lignes_message(p))


def rapport_quart(p, r):
    lignes = ["", f"--- CE QUI S'EST PASSÉ AU QUART {r['quart']} ---"]
    for e in r["equipage"]:
        nom = p.nom(e["uid"])
        fatigue = f"fatigue {pct(e['fatigue_avant'])} -> {pct(e['fatigue_apres'])}"
        if e["fait"] == "veiller":
            debut = (f"{nom} : ordre NON exécuté ({NOMS_ORDRES[e['demande']]}). Est resté·e veiller" if e["demande"] != "repos"
                     else f"{nom} veille")
            lignes.append(f"  {debut} {p.nom(e['cible'])} : santé {pct(e['avant'])} -> {pct(e['apres'])}, {fatigue}.")
        elif e["refus"]:
            lignes.append(f"  {nom} : ordre NON exécuté ({NOMS_ORDRES[e['demande']]}), {e['refus']}. "
                          f"A choisi de se reposer, {fatigue}.")
        elif e["fait"] == "reparer":
            lignes.append(f"  {nom} répare {S.MODULES[e['cible']]} : {pct(e['avant'])} -> {pct(e['apres'])}, {fatigue}."
                          + (f" [{e['ambiance']}]" if e["ambiance"] else ""))
        elif e["fait"] == "soigner":
            lignes.append(f"  {nom} soigne {p.nom(e['cible'])} : santé {pct(e['avant'])} -> {pct(e['apres'])}, {fatigue}.")
        elif e["fait"] == "verifier":
            quoi, lectures = S.CONTROLES[e["rapport"]["controle"]]
            lignes.append(f"  {nom} contrôle {quoi} et déclare : {lectures[e['rapport']['authentique']]}, {fatigue}.")
        else:
            verbe = {"tenir": "tient la passerelle", "confirmer": "envoie la demande de confirmation",
                     "repos": "se repose"}[e["fait"]]
            lignes.append(f"  {nom} {verbe}, {fatigue}.")
    lignes += ["  * " + texte for texte in r["liens"]]
    for v in r["vaisseau"]:
        if v["quoi"] == "panne":
            lignes.append(f"  PANNE COLMATÉE : {S.MODULES[p.panne]} ne se dégrade plus.")
        else:
            lignes.append(f"  {v['quoi'].capitalize()} : {pct(v['avant'])} -> {pct(v['apres'])} ({v['cause']}).")
    if p.decision and r["message"]:
        d = p.decision
        if d["subi"]:
            lignes.append("  VOUS N'AVEZ PAS TRANCHÉ : le message est ignoré d'office.")
        else:
            action = S.MESSAGES[p.message]["action"] if d["choix"] == "suivre" else "ignorer le message"
            lignes.append(f"  VOTRE DÉCISION : {action}.")
        lignes += ["  " + texte for texte in r["message"]]
        lignes.append("  Conséquences : " + decrire_effets(d["effets"]) + ".")
        lignes += raisons(d)
    lignes += ["  ! " + a for a in r["alertes"]]
    for a in r["attentes"]:
        lignes.append(f"  {p.nom(a['uid'])} attendait : {a['texte']}. "
                      f"{'Promesse tenue' if a['tenue'] else 'Attente déçue'}, "
                      f"confiance {pct(a['avant'])} -> {pct(a['apres'])}.")
    return "\n".join(lignes)


def raisons(decision):
    m = decision["mensonge"]
    if not m:
        return []
    return [f"  Pourquoi ce faux ? Auteur : {m['auteur']}.",
            f"    Mobile : {m['mobile']}.", f"    Occasion : {m['occasion']}.", f"    Calcul : {m['calcul']}."]


def bilan(p):
    return {"issue": {"arrivee": f"en orbite au quart {p.quart - 1}", "derive": "fenêtre de freinage manquée",
                      "perdus": "équipage perdu"}[p.fin],
            "équipage vivant": f"{len(p.vivants())}/6", "santé moyenne": pct(sum(q["sante"] for q in p.equipage.values()) // 6),
            "air restant": pct(p.air), "réacteur": pct(p.modules["reacteur"]),
            "rescapés": str(p.rescapes), "morts dehors": str(p.morts_dehors),
            "confiance moyenne": pct(sum(p.equipage[u]["confiance"] for u in p.vivants()) // max(1, len(p.vivants())))}


def epilogue(p):
    titres = {"arrivee": "ARRIVÉE. Le vaisseau est en orbite de Cérès.",
              "derive": "DÉRIVE. Trop rapide : Cérès passe et s'éloigne.",
              "perdus": "SILENCE. Plus personne à bord ne répond."}
    lignes = ["", "=" * 78, titres[p.fin], "=" * 78]
    d = p.decision
    autre = p.autre_choix()
    if d:
        lignes.append(f"Le message était {'VRAI' if d['vrai'] else 'FAUX'}. Quand vous l'avez "
                      f"{'suivi' if d['choix'] == 'suivre' else 'ignoré'}, "
                      + (f"les rapports du bord lui donnaient {pct(d['avis'])} de chances d'être vrai."
                         if p.rapports else "personne ne l'avait vérifié."))
    trompes = [r for r in p.rapports if d and r["authentique"] != d["vrai"]]
    for r in trompes:
        lignes.append(f"{r['source']} s'était trompé·e de bonne foi sur {S.CONTROLES[r['controle']][0]}.")
    lignes += ["", f"{'':<20}{'votre partie':<30}" + ("l'autre décision" if autre else "")]
    ailleurs = bilan(autre) if autre else {}
    for cle, valeur in bilan(p).items():
        lignes.append(f"{cle:<20}{valeur:<30}{ailleurs.get(cle, '')}".rstrip())
    if autre:
        lignes.append("(L'autre colonne rejoue vos mêmes ordres, avec la décision inverse sur le message.)")
    lignes += ["", "Attentes de l'équipage :"]
    lignes += [f"  {q['nom']} : {q['attente'][2]} ({q['attente_etat']})" for q in p.equipage.values()]
    lignes.append(f"\nPour rejouer la même situation : python3 -m vaisseau --graine {p.graine}")
    return "\n".join(lignes)


def executer(p, ligne):
    """Traite une commande. Renvoie (texte à afficher, faut-il réafficher l'écran)."""
    mots = simplifier(ligne).split()
    if not mots:
        return "Tapez « aide » pour les commandes, « fin » pour jouer le quart.", False
    if mots[0] in ("aide", "?"):
        return AIDE, False
    if mots[0] in ("suivre", "ignorer", "attendre"):
        p.decider(None if mots[0] == "attendre" else mots[0])
        return lignes_message(p)[-1].strip(), False
    if mots[0] in ("fin", "f"):
        return rapport_quart(p, p.jouer_quart()), True
    if not mots[0].isdecimal():
        raise OrdreInvalide("Commande inconnue. Tapez « aide ».")
    if len(mots) < 2:
        raise OrdreInvalide("Il manque l'ordre. Exemple : 1 reparer vie.")
    uid, verbe, reste = int(mots[0]), ALIAS.get(mots[1], mots[1]), mots[2:]
    piece = bool(reste) and reste[-1] in ("piece", "p")
    if piece:
        reste = reste[:-1]
    attendus = {"reparer": 1, "soigner": 1, "tenir": 1}.get(verbe, 0)
    if verbe == "tenir" and not reste:
        reste = ["passerelle"]
    if len(reste) != attendus and verbe in ("reparer", "tenir", "soigner", "verifier", "confirmer", "repos"):
        raise OrdreInvalide("Ordre incomplet ou trop long. Tapez « aide ».")
    cible = reste[0] if reste else None
    if verbe == "soigner":
        cible = int(cible) if cible.isdecimal() else None
    else:
        cible = MODULES_ALIAS.get(cible, cible)
    p.ordonner(uid, verbe, cible, piece)
    futur = p.prevoir()
    return (f"{p.nom(uid)} > {decrire_ordre(p, uid)}\n"
            f"Fin du quart prévue : freinage {pct(futur.freinage)}, air {pct(futur.air)}. "
            f"Arrivée estimée : quart {p.arrivee_estimee() or '?'}."), False


def jouer(partie: Partie, lire=input, ecrire=print):
    """Boucle principale. Renvoie False si la partie est quittée avant la fin."""
    ecrire("LE VAISSEAU, 2155\n"
           "Vous commandez un cargo qui doit freiner pour se mettre en orbite de Cérès.\n"
           f"{S.PANNES[partie.panne]}\n"
           "Donnez un ordre à chacun, lisez l'effet annoncé, puis tapez « fin ».\n\n" + AIDE)
    ecrire(ecran(partie))
    while not partie.fin:
        try:
            ligne = lire("\n> ")
        except (EOFError, KeyboardInterrupt):
            ecrire("\nPartie interrompue.")
            return False
        if simplifier(ligne).strip() in ("quitter", "q"):
            ecrire("Partie quittée.")
            return False
        try:
            texte, rafraichir = executer(partie, ligne)
        except OrdreInvalide as erreur:
            ecrire(f"Impossible : {erreur} Rien n'a changé.")
            continue
        ecrire(texte)
        if rafraichir and not partie.fin:
            ecrire(ecran(partie))
    ecrire(epilogue(partie))
    return True
