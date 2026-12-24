"""Interface de terminal : affichage et commandes."""
import json
from pathlib import Path

from . import contenu as C
from . import histoire as H
from . import vie as V
from .carriere import Carriere
from .vaisseau import Interdit, recette

AIDE = """\
VOIR      plan | etat | fiche X,Y | catalogue | materiaux | technos | mission | journal
BÂTIR     poser TUILE X,Y [X,Y] [materiau]   ex. : poser coque 3,2 8,2 titane
          retirer X,Y | reparer | annuler     deux coins = un rectangle
          jours N | finir                     passe N jours, ou finit les travaux
ÉQUIPAGE  equipage | postes | recruter SPÉCIALITÉ N | debarquer NOM
          promouvoir NOM | nommer POSTE NOM   sous-officier, puis poste d'officier
À BORD    vie | liens                         les tâches du voyage, et qui s'entend avec qui
          rythme calme|normal|force           heures de service par jour, contre la fatigue
          priorite TÂCHE|SERVICE NIVEAU       haute, normale, basse ou arret
          quart TÂCHE                         la tâche que vous partagez avec l'équipage
MONDE     monde | pourquoi N                  les faits récents, et la chaîne de leurs causes
ÉVOLUER   dotation N                          N crédits relationnels ONU contre de l'acier
          acquerir TECHNO | etudier TECHNO | installer TECHNO
SERVIR    partir | 1, 2, 3                    part en mission, puis répond aux évènements
          sortie                              une journée de réparations dans l'espace, en mission
          reporter                            fait un courrier avant une longue mission, ou la reprend
AUTRE     sauver FICHIER | charger FICHIER | aide | quitter"""


def case(texte):
    try:
        x, y = texte.split(",")
        return int(x), int(y)
    except ValueError:
        raise Interdit(f"Case attendue sous la forme X,Y : « {texte} ».") from None


def plan(v, prevu=None):
    """Le plan en lettres ; les tuiles commandées mais pas finies sont en minuscule ou « : »."""
    lignes = ["    " + "".join(str(x // 10) if x % 10 == 0 else " " for x in range(v.largeur)),
              "    " + "".join(str(x % 10) for x in range(v.largeur))]
    for y in range(v.hauteur):
        rangee = ""
        for x in range(v.largeur):
            t = v.dessus((x, y))
            futur = prevu.dessus((x, y)) if prevu else t
            if futur != t and not (t and futur and (t["type"], t["materiau"]) == (futur["type"], futur["materiau"])):
                rangee += ":"
            elif not t:
                rangee += " "
            else:
                rangee += C.TUILES[t["type"]]["symbole"] if t["etat"] >= 300 else "x"
        lignes.append(f"{y:3} {rangee}")
    return "\n".join(lignes)


def ecran_plan(c):
    v = c.vaisseau
    presents = {t["type"] for _, t in v.tuiles()}
    legende = "  ".join(f"{t['symbole']} {t['nom'].lower()}" for k, t in C.TUILES.items() if k in presents)
    mots, lignes = legende.split("  "), [""]
    for m in mots:
        if len(lignes[-1]) + len(m) > 74:
            lignes.append("")
        lignes[-1] += m + "   "
    return "\n".join([plan(v, c.prevu()), "", *lignes, ": travaux commandés   x hors d'usage"])


def ecran_etat(c):
    b = c.vaisseau.bilan(c.charge(), c.personnes(c.mission_suivante()))
    rel = ", ".join(f"{f} {n}" for f, n in c.relations.items())
    suivant = C.GRADES[c.rang + 1]["service"] if c.rang + 1 < len(C.GRADES) else None
    stock = ", ".join(f"{n:.1f} t {m}" for m, n in c.stock.items() if n) or "vide"
    lignes = [
        f"Jour {c.jour}, {'en route' if c.mission else 'à quai : ' + c.lieu}   {c.grade['nom']}, service {c.service}" + (f"/{suivant}" if suivant else ""),
        f"Crédits {c.credits} (solde {c.grade['solde']} par jour de mission)   Relationnels : {rel}",
        f"Masse {b['masse']} t   Énergie {b['energie_utilisee']}/{b['energie_produite']}   Chaleur {b['chaleur']}/{b['evacuation']}"
        f"   Vivres {c.autonomie(c.mission_suivante())} j   Ergols {b['ergols']} j",
        f"Stock : {stock}",
    ]
    if c.travaux:
        lignes.append(f"Travaux : {len(c.travaux)} tâche(s), environ {c.estimer()} jour(s).")
    return "\n".join(lignes)


def ecran_catalogue(c):
    lignes = [f"{'TUILE':14} {'S':2} {'MASSE*':>7} {'PRIX*':>6} {'HEURES':>6} NIV  EFFET"]
    noms = {"energie": "énergie", "chaleur": "chaleur", "evacue": "évacue", "air": "air pour", "couchages": "couchages",
            "passagers": "passager", "rations": "rations", "poussee": "poussée", "poussee_jours": "jours d'ergols", "nourrit": "nourrit", "pilote": "machines pilotées", "drones": "drones"}
    inconnues = 0
    for k, t in C.TUILES.items():
        if not c.connue(k):
            inconnues += 1
            continue
        m = t["materiaux"][0]
        tonnes, comp = recette(k, m)
        effets = ", ".join(f"{n} {t[e]:+}" if e == "energie" else f"{n} {t[e]}" for e, n in noms.items() if t.get(e))
        effets += (", " if effets else "") + "marche sans air" if t.get("vide") else ""
        verrou = " [technologie requise]" if t.get("techno") and not c.technos[t["techno"]] else ""
        lignes.append(f"{k:14} {t['symbole']:2} {tonnes + comp * .5:7.1f} {tonnes * c.prix(m) + comp * C.PRIX_COMPOSANT:6.0f} "
                      f"{t['heures']:6} {t['niveau']:3}  {effets}{verrou}")
    if inconnues:
        lignes.append(f"… {inconnues} équipements restent à découvrir.")
    return "\n".join(lignes + [f"* avec le premier matériau possible, aux prix de {c.lieu}."])


def ecran_materiaux(c):
    lignes = [f"{'MATÉRIAU':12} {'t/m3':>5} {'RÉSIST.':>7} {'CONDUCT.':>8} {'PRIX/t':>7}"]
    for k, m in C.MATERIAUX.items():
        verrou = " [technologie requise]" if m["techno"] and not c.technos[m["techno"]] else ""
        lignes.append(f"{k:12} {m['densite']:5} {m['resistance'] // 10:6} % {m['conduction']:8} {c.prix(k):7.1f}{verrou}")
    return "\n".join(lignes)


def ecran_equipage(c):
    capacite, matelots, rendement = c.encadrement()
    grades = [p["grade"] for p in c.equipage.values()]
    lignes = [f"{c.personnes()} personnes à bord, vous compris. L'ONU en paie {c.grade['effectif']} ; au-delà, {C.SOLDE_RECRUE} crédit par jour et par personne.",
              f"Officiers {grades.count(C.OFFICIER)}, sous-officiers {grades.count(C.SOUS_OFFICIER)}, matelots {matelots}. "
              f"Encadrement pour {capacite} : rendement {rendement:.0%}."]
    ordre = (C.OFFICIER, C.SOUS_OFFICIER, C.MATELOT)
    postes = {n: C.POSTES[k]["nom"] for k, n in c.postes.items()}
    tries = sorted(c.equipage.items(), key=lambda e: (ordre.index(e[1]["grade"]), e[1]["specialite"], -e[1]["competence"]))
    for nom, p in tries[:40]:
        lignes.append(f"  {nom:18} {p['grade']:14} {p['specialite']:13} {p['competence'] // 10:3} %  chantier {int(p['technique']) // 10:3} %  confiance {p['confiance'] // 10:3} %  {postes.get(nom, '')}".rstrip())
    if len(tries) > 40:
        lignes.append(f"  … et {len(tries) - 40} autres.")
    return "\n".join(lignes)


def ecran_monde(c):
    m = c.monde
    lignes = [f"Le monde en {H.date(m['mois'])}", f"  {'':10}{'DIRECTION':12}{'SOUTIEN':>8}{'CRÉDIT':>8}{'RÉSERVES':>10}"]
    for f, e in m["factions"].items():
        coupe = f"  embargo : manque {H.BESOINS[f][2]}" if f in m["embargos"] else ""
        lignes.append(f"  {f:10}{e['chef']:12}{e['soutien']:8}{e['credit']:8}{e['reserve']:10}{coupe}")
    lignes += ["", "Derniers faits (pourquoi N remonte aux causes) :"]
    lignes += [f"  [{n['id']}] {H.date(n['mois'])}. {H.texte(m, n)}" for n in m["faits"][-12:]]
    return "\n".join(lignes)


def ecran_vie(c):
    v, couv = c.vie, V.couverture(c)
    besoin, fait = (sum(x[i] for x in couv.values()) for i in (0, 1))
    lignes = [f"Rythme {v['rythme']} ({V.RYTHMES[v['rythme']]} h par jour), fatigue {v['fatigue']:.0f} %. Travail du jour : {fait:.0f} h faites sur {besoin:.0f}.",
              f"Votre quart : {V.TACHES[v['quart']]['nom'].lower() if v['quart'] else 'aucun (quart TÂCHE)'}."]
    for s in (*C.SPECIALITES, None):
        taches = [k for k in couv if V.TACHES[k]["service"] == s]
        if taches:
            chef = c.postes.get(V.CHEFS.get(s, ""))
            lignes.append(f"{(s or 'tous').upper()}" + (f", dirigé par {chef}" if chef else ""))
        for k in taches:
            r = v["retards"].get(k, 0)
            etat = "négligé" if r >= V.ALERTE else "en retard" if r >= 20 else "à jour"
            p = v["priorites"].get(k) or v["priorites"].get(s) or ""
            lignes.append(f"  {k:12} {V.TACHES[k]['nom']:28} {couv[k][1]:5.1f}/{couv[k][0]:<5.1f} h  {etat:9} {v['series'].get(k, 0):4} j  {p}".rstrip())
    return "\n".join(lignes)


def ecran_liens(c):
    forts = sorted(((n, k) for k, n in c.vie["liens"].items() if abs(n) >= 10), key=lambda x: -abs(x[0]))[:20]
    mots = lambda n: "proches" if n >= V.AMIS else "s'entendent" if n > 0 else "s'évitent" if n > V.FACHES else "fâchés"
    return "\n".join(f"  {k.replace('|', ' et '):36} {n:+4}  {mots(n)}" for n, k in forts) or "Personne ne se connaît encore vraiment."


def ecran_postes(c):
    lignes, caches = [], 0
    for k, p in C.POSTES.items():
        if k not in c.postes and p["effectif"] > c.personnes() * 2:
            caches += 1
            continue
        qui = c.postes.get(k) or ("vacant" if c.personnes() >= p["effectif"] else f"dès {p['effectif']} personnes")
        lignes.append(f"  {k:14} {p['nom']:27} {qui:18} {p['effet']}")
    if caches:
        lignes.append(f"  … {caches} autres postes apparaîtront quand le bord grandira.")
    return "\n".join(lignes)


def ecran_technos(c):
    lignes = []
    for k, t in C.TECHNOLOGIES.items():
        if t["rang"] > c.rang and not c.technos[k]:
            continue
        cout = " + ".join(f"{n} {f}" for f, n in t["cout"].items())
        i = t.get("installation")
        pose = "" if not i else "  installée" if k in c.vaisseau.ameliorations else f"  à installer : {C.INSTALLATIONS[i['type']][0]}, {i['champ']} x{i['facteur']}"
        lignes.append(f"{k:18} {t['nom']:24} {C.ETATS_TECHNO[c.technos[k]]:10} coût : {cout:20} {C.GRADES[t['rang']]['nom']}{pose}")
    caches = sum(t["rang"] > c.rang and not c.technos[k] for k, t in C.TECHNOLOGIES.items())
    if caches:
        lignes.append(f"… {caches} autres technologies restent à découvrir.")
    return "\n".join(lignes)


def ecran_mission(c):
    m = c.mission["contenu"] if c.mission else c.mission_suivante()
    duree = c.trajet(m)
    lignes = [f"ORDRE DE L'ONU : {m['titre']} ({m['de']} -> {m.get('limite', m['vers'])}{', aller et retour' if m.get('ua') else ''}, {duree or '?'} jours)", m["ordre"], f"Indemnité : {m['indemnite']} crédits."]
    if not c.mission:
        obstacles = c.empechements()
        lignes += ["Départ impossible :", *("  - " + o for o in obstacles)] + (["Pour un courrier en attendant : reporter"] if m.get("reportable") else []) if obstacles else ["Le vaisseau est prêt : partir"]
    return "\n".join(lignes)


def ecran_etape(c):
    lignes = [f"--- Jour {c.jour} ---", c.etape()["texte"], ""]
    for i, (o, obstacle) in enumerate(c.choix(), 1):
        lignes.append(f"  {i}. {o['texte']}" + (f"  [{obstacle}]" if obstacle else ""))
        effets = o["effets"].get("rel")
        if effets and c.postes.get("renseignement"):
            lignes.append("     probable : " + ", ".join(f"{f} {'+' if n > 0 else '-'}" for f, n in effets.items()))
    return "\n".join(lignes)


def ecran_fiche(c, coord):
    t = c.vaisseau.dessus(coord)
    if not t:
        return "Le vide."
    f, masse = C.TUILES[t["type"]], recette(t["type"], t["materiau"])[0]
    return f"{f['nom']} en {C.MATERIAUX[t['materiau']]['nom'].lower()}, état {t['etat'] // 10} %, {masse + f['composants'] * .5:.1f} t."


def apres(c, avant):
    """Ce que le journal a gagné, puis l'évènement en attente ou l'état à quai."""
    lignes = [f"[jour {j}] {t}" for j, t in c.journal[avant:]]
    lignes += ["", ecran_etape(c)] if c.mission else ["", ecran_etat(c)]
    return "\n".join(lignes)


def executer(c, ligne):
    """Exécute une commande ; renvoie (carrière, texte, continuer)."""
    mots = ligne.split()
    if not mots:
        return c, "", True
    cmd, args = mots[0].lower(), mots[1:]
    avant = len(c.journal)

    def nombre(defaut=None):
        if not args and defaut is not None:
            return defaut
        if not args or not args[0].isdigit():
            raise Interdit("Un nombre est attendu.")
        return int(args[0])

    def argument():
        if not args:
            raise Interdit("Il manque un mot après la commande. Tapez aide.")
        return args[0]

    try:
        ecrans = {"plan": ecran_plan, "etat": ecran_etat, "catalogue": ecran_catalogue, "materiaux": ecran_materiaux,
                  "technos": ecran_technos, "equipage": ecran_equipage, "postes": ecran_postes, "monde": ecran_monde, "vie": ecran_vie, "liens": ecran_liens, "mission": ecran_mission,
                  "journal": lambda c: "\n".join(f"[jour {j}] {t}" for j, t in c.journal) or "Rien encore.", "aide": lambda c: AIDE}
        if cmd in ecrans:
            return c, ecrans[cmd](c), True
        if cmd == "quitter":
            return c, "Au revoir, capitaine.", False
        if cmd.isdigit():
            texte = "\n".join(c.choisir(int(cmd)))
            return c, texte + "\n" + apres(c, avant), True
        if cmd == "fiche":
            return c, ecran_fiche(c, case(argument())), True
        if cmd == "poser":
            type_, coins = argument(), [case(a) for a in args[1:] if "," in a]
            reste = [a for a in args[1:] if "," not in a]
            if not 1 <= len(coins) <= 2 or len(reste) > 1:
                raise Interdit("Exemple : poser coque 3,2 8,2 titane")
            (x0, y0), (x1, y1) = coins[0], coins[-1]
            if (abs(x1 - x0) + 1) * (abs(y1 - y0) + 1) > 400:
                raise Interdit("Rectangle trop grand.")
            r = c.poser(type_, [(x, y) for y in range(min(y0, y1), max(y0, y1) + 1) for x in range(min(x0, x1), max(x0, x1) + 1)], *reste)
            return c, f"{r['tuiles']} tuile(s), {r['tonnes']} t, {r['cout']} crédits. Fin des travaux dans {c.estimer()} jour(s).", True
        if cmd == "retirer":
            t = c.retirer(case(argument()))
            return c, f"Démontage commandé : {C.TUILES[t['type']]['nom'].lower()}. La moitié du matériau sera récupérée.", True
        if cmd == "reparer":
            r = c.reparer()
            aide = f" L'ONU avance {r['avance']} crédits, contre des crédits relationnels." if r["avance"] else ""
            return c, f"{r['tuiles']} réparation(s), {r['cout']} crédits.{aide}" if r["tuiles"] else "Rien à réparer.", True
        if cmd == "annuler":
            return c, f"{c.annuler()} travail(aux) annulé(s) et remboursé(s) en matériau.", True
        if cmd in ("jours", "finir"):
            n = nombre() if cmd == "jours" else c.estimer()
            if not n:
                raise Interdit("Aucun travail en cours.")
            if n > 400:
                raise Interdit("400 jours au plus.")
            c.passer(n)
            return c, apres(c, avant), True
        if cmd == "dotation":
            return c, f"L'ONU livre {c.dotation(nombre())} t d'acier.", True
        if cmd == "acquerir":
            c.acquerir(argument())
            return c, "Technologie acquise. Seul un chantier de niveau 3 sait la poser tant que l'équipage ne l'a pas étudiée.", True
        if cmd == "etudier":
            c.etudier(argument())
            return c, "Étude commencée. Elle avance à quai et en route.", True
        if cmd == "recruter":
            if len(args) > 2 or (len(args) == 2 and not args[1].isdigit()):
                raise Interdit("Exemple : recruter machines 3")
            noms = c.recruter(argument(), int(args[1]) if len(args) == 2 else 1)
            return c, "À bord : " + ", ".join(noms) + ".", True
        if cmd == "promouvoir":
            return c, f"{c.promouvoir(' '.join(args))} devient sous-officier.", True
        if cmd == "nommer":
            nom = c.nommer(argument(), " ".join(args[1:]))
            return c, f"{nom} : {C.POSTES[args[0]]['nom'].lower()}.", True
        if cmd == "debarquer":
            return c, f"{c.debarquer(' '.join(args))} quitte le bord.", True
        if cmd == "pourquoi":
            n = nombre()
            if not 0 <= n < len(c.monde["faits"]):
                raise Interdit("Ce fait n'existe pas. Tapez monde.")
            return c, "\n".join(H.pourquoi(c.monde, n)), True
        if cmd == "rythme":
            c.regler_rythme(argument())
            return c, ecran_vie(c), True
        if cmd == "priorite":
            c.regler_priorite(argument(), args[1] if len(args) > 1 else "")
            return c, ecran_vie(c), True
        if cmd == "quart":
            c.prendre_quart(argument())
            return c, f"Vous prenez votre part : {V.TACHES[args[0]]['geste']}.", True
        if cmd == "installer":
            r = c.installer(argument())
            return c, f"{H.maj(r['nom'])} : {r['taches']} tâche(s), {r['heures']} heures, {r['cout']} crédits.", True
        if cmd == "sortie":
            c.sortir()
            return c, apres(c, avant), True
        if cmd == "reporter":
            c.reporter()
            return c, ecran_mission(c), True
        if cmd == "partir":
            c.partir()
            return c, apres(c, avant), True
        if cmd == "sauver":
            Path(argument()).write_text(json.dumps(c.exporter(), ensure_ascii=False), encoding="utf-8")
            return c, "Partie sauvegardée.", True
        if cmd == "charger":
            c = Carriere.importer(json.loads(Path(argument()).read_text(encoding="utf-8")))
            return c, apres(c, len(c.journal)), True
        return c, "Commande inconnue. Tapez aide.", True
    except Interdit as e:
        return c, str(e), True
    except (OSError, ValueError, KeyError, TypeError) as e:
        return c, f"Fichier illisible : {e}", True


def jouer(c):
    print(C.PROLOGUE, "", ecran_plan(c), "", ecran_etat(c), "", ecran_mission(c), "", AIDE, sep="\n")
    continuer = True
    while continuer:
        try:
            ligne = input("\n> ")
        except (EOFError, KeyboardInterrupt):
            break
        c, texte, continuer = executer(c, ligne)
        print(texte)
