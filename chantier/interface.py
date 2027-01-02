"""Interface de terminal : affichage et commandes."""
import json
from collections import Counter
from math import ceil
from pathlib import Path

from societe import ecrans as E
from societe import querelles as QU
from societe import reseau as SO
from societe import sillages as SI
from societe.catalogue import FACTION, LIEUX, OU, org, trouver
from objets import configurations as CF
from technologies import filiere as FI
from technologies.catalogue import DOMAINES, INSTALLATIONS, TECHNOS, libelle_effet, MONDE

from . import eau as EAU
from . import liaisons as CND
from . import munitions as MU
from . import navigation as NAV
from . import bord3d as B3
from . import parois as PA
from . import allegeance as A
from . import armurerie as AM
from . import convoitises as CV
from . import acceleration as AC
from . import amenagement as AME
from . import besoins as B
from . import temoignages as TEM
from . import receptions_evenements as REC
from . import carte as CA
from . import tirs as TI
from . import alentours as AL
from . import approches as AP
from . import branle_bas as BR
from . import veille_monde as VM
from . import contenu as C
from . import detours as DT
from . import dossiers as D
from . import effectifs as EF
from . import service as SE
from . import flotte as F
from . import gravite as G
from . import insoumission as INS
from . import intendance as INT
from . import histoire as H
from . import machines as M
from . import commandement as COM
from . import identifiants as IDS
from . import lecture_pallas as LEC
from . import personnel as P
from . import personnes as PE
from . import interventions as IV
from . import pieces as PI
from . import tenues as TN
from .fichiers import ecrire
from . import vues as VU
from . import pesanteur as PS
from . import savoir as S
from . import plis as PL
from . import procedes as PCD
from . import renseignement as RE
from . import propulsions as PR
from . import communications as CO
from . import fautes as FA
from . import occasions as OC
from . import travaux as T
from . import vie as V
from . import vivres as VI
from .carriere import Carriere
from .vaisseau import FACES, Interdit, etage, lire_case, recette
from .vaisseau import case as en_case

AIDE = """\
VOIR      plan | etat | fiche X,Y | catalogue | materiaux | technos | mission | journal | connaissances
BÂTIR     poser TUILE X,Y [X,Y] [materiau]   ex. : poser coque 3,2 8,2 titane
          retirer X,Y | reparer | annuler     deux coins = un rectangle
          jours N | finir                     passe N jours, ou finit les travaux
          amenagements | amenager OBJET | debarrasser OBJET   salles et matériel posés à bord
          poignee poser|retirer|reparer [X,Y] [face]   câbles et poignées de traversée
          paroi poser|retirer|changer X,Y face [coque|cloison|pont] [materiau]
          conduite|cable|traversee poser X,Y face     infrastructure persistante, distincte des machines
          vanne|interrupteur UID ouvert|ferme
          raccorder UID [electricite|liquide]     enregistre le port, sans liaison automatique
ÉQUIPAGE  equipage | postes | recruter SPÉCIALITÉ N   une annonce, sans choisir
          dossier NOM                         formations, appréciation, états de service, et ce que l'on a découvert
          promouvoir NOM | nommer POSTE NOM   sous-officier, puis poste d'officier ; « abordage » est ouvert à tous
À BORD    vie | liens                         les tâches du voyage, et ce que l'on voit à table
          besoins                            repas, eau, toilettes, sommeil, compagnie, intimité et déchets ; larguer
          rythme calme|normal|force           heures de service par jour, contre la fatigue
          priorite TÂCHE|SERVICE NIVEAU       haute, normale, basse ou arret
          quart TÂCHE                         la tâche que vous partagez avec l'équipage
          plan [ÉTAGE] | pesanteur [TOURS]    les étages ; où est le bas, et la vitesse du tambour
          gravite [vol 0..100] [X,Y]          appuis, sangles, pression et prévision de vol
          munitions | munitions plein         missiles, antimissiles et leurres à bord ; en racheter à quai
          munitions missiles 6               racheter tant de missiles (ou antimissiles, leurres)
          liaison                            ce que font drones et missiles quand la liaison est coupée
          repas | repas collectif|personnel | repas matin oui|non
          vivres [ordinaire|seche|barres|pate]   ce que l'on embarque, ce que cela pèse et ce qu'on en pense
          repas attribuer NOM N               service, faim et rations supplémentaires
          familles [engager NOM]              état civil et candidatures adultes
          vss [prevention|soutien ID|protection ID|enquete ID]  signalements communiqués
          rapportmedical                      demander un rapport au médecin
          pharmacie [OBJET N]                 dernier rapport et achat à quai
          rayonnement                         mesures des dosimètres actifs
COMMANDER capitaine | verser N                vous, votre épargne, et ce que vous en donnez au vaisseau
          camp | rallier CAMP                 pour qui l'on navigue : onu, service, corsaire ou pirate
          agrandir                            achète une cale plus grande, quand l'ONU ne la donne plus
FLOTTE    vaisseaux | vaisseau MODÈLE         ce que l'on peut obtenir, et à quelles conditions
          obtenir | embarquer | restaurer | vendre MODÈLE
MONDE     carte                               où sont les ports, notre vaisseau, et ceux que l'on connaît
          navire NOM                          ce que l'on sait d'un vaisseau de la carte
          monde | pourquoi N                  les faits récents, et la chaîne de leurs causes
          nouvelles | flux                    ce que l'on entend ici, et ce qui circule
          organisations [LIEU] | organisation NOM
          factions [LIEU] | faction NOM       qui tient chaque lieu, ses réserves, et ce qu'il fait d'un inconnu
          trafic [LIEU]                       navettes, taxis, yachts, livraisons, convois et escortes
          personnalites [LIEU] | personnalite NOM   annuaire des personnalités et fonctions
          astres [LIEU] | astre NOM           le système solaire, ses gisements, ses propriétaires
          habitats [LIEU] | habitat NOM       où l'on vit, sous quelles règles, dans quelles pièces
          ondes [LIEU] | depeches [LIEU]      les réseaux saturés, et ce qui attend un garant humain
          enjeux [LIEU]                       ce qui compte en ce moment, et jusqu'à quand on peut agir
          evenements [LIEU]                   versions d'événements reçues
          populations [LIEU] | communautes [LIEU]   comment vont les gens, et ceux qui vivent à part
          politiques [LIEU] | politique [NOM]   lois et mesures ; sans nom, les deux arbres
          doctrines [LIEU] | doctrine [NOM]   la ligne de chacun, domaine par domaine
          querelles [LIEU]                    les techniques qui divisent
          servitude                           ceux qui ne peuvent pas partir, et qui les tient
          interdits [LIEU]                    ce qui est défendu, et les entorses connues
          arsenaux [LIEU]                     les armes politiques, et qui en détient
          recherche                           ce qui presse ou freine les découvertes
          concevoir CAMP OBJECTIF ASTRE BUDGET   un habitat sur mesure, sur le papier
ÉVOLUER   dotation N                          N crédits relationnels ONU contre de l'acier
          port                                ce que l'on peut acquérir ici, aujourd'hui
          technos | technos CHAMP | techno NOM
          acquerir NOM | etudier NOM | installer NOM
          filiere                             de quel moteur vient chaque moteur, et ce que l'on en a vraiment vu
          contrats | contrat NOM              signe ou résilie ; certains livrent des mises à jour
SERVIR    missions | accepter N | renoncer    ce que ce port propose, au lieu de l'ordre en cours
          regulariser                         paie le propriétaire d'une coque volée
          garant NOM | cogitateur | capitaine  qui répond des dépêches : vous, une personne formée, ou un passager
          promotion                           achète le grade suivant avec votre influence
          vol | vol MOTEUR ALLURE [APPOINT] | vol auto   quel moteur, quand le couper, ce qui le lance
          depasser G                          autorise G de plus que la limite de l'IA de bord, à vos risques
          moteurs | regler MOTEUR RÉGLAGE     poussée, sobriété, durée, allumage
          procedes [tout] | procede MOTEUR NOM  la même pièce, une autre façon de pousser
          sillages                 où les vols à explosions sont proscrits, et depuis quand
          versions [PIECE] | version PIECE COMPOSANT CHOIX  ses composants : aimants, ergol, turbine
          partir | 1, 2, 3                    part en mission, puis répond aux évènements
          sortie                              une journée de réparations dans l'espace, en mission
          reporter                            fait un courrier avant une longue mission, ou la reprend
""" + "\n".join(x.AIDE for x in (NAV, INS, P, AM, TI, AP, AL, BR, VM, CV, COM, EF, SE, CO, OC, FA, RE, TN, IV)) + """
AUTRE     sauver FICHIER | charger FICHIER | aide | quitter"""


def case(texte):
    try:
        return lire_case(texte.split(","))
    except ValueError:
        raise Interdit(f"Case attendue sous la forme X,Y ou X,Y,ÉTAGE : « {texte} ».") from None


def plan(v, prevu=None, z=0):
    """Le plan d'un étage en lettres ; les tuiles commandées mais pas finies sont en minuscule ou « : »."""
    lignes = ["    " + "".join(str(x // 10) if x % 10 == 0 else " " for x in range(v.largeur)),
              "    " + "".join(str(x % 10) for x in range(v.largeur))]
    for y in range(v.hauteur):
        rangee = ""
        for x in range(v.largeur):
            t = v.dessus(en_case(x, y, z))
            futur = prevu.dessus(en_case(x, y, z)) if prevu else t
            if futur != t and not (t and futur and (t["type"], t["materiau"]) == (futur["type"], futur["materiau"])):
                rangee += ":"
            elif not t:
                rangee += " "
            else:
                rangee += C.TUILES[t["type"]]["symbole"] if t["etat"] >= 300 else "x"
        lignes.append(f"{y:3} {rangee}")
    return "\n".join(lignes)


def ecran_plan(c, z=None):
    """Le plan. Sans étage donné, la coupe des étages de la proue à la poupe quand il y en a plusieurs."""
    v = c.vaisseau
    n = max(v.niveaux(), c.prevu().niveaux())
    if z is None and n > 1:
        return ecran_etages(c, n)
    z = z or 0
    if not 0 <= z < max(n, v.etages):
        raise Interdit(f"Étages de 0 à {n - 1}.")
    presents = {t["type"] for _, t in v.tuiles()}
    legende = "  ".join(f"{t['symbole']} {t['nom'].lower()}" for k, t in C.TUILES.items() if k in presents)
    mots, lignes = legende.split("  "), [""]
    for m in mots:
        if len(lignes[-1]) + len(m) > 74:
            lignes.append("")
        lignes[-1] += m + "   "
    return "\n".join([*([f"Étage {z}"] if n > 1 else []), plan(v, c.prevu(), z), "", *lignes, ": travaux commandés   x hors d'usage"])


def ecran_etages(c, n):
    """Ce que l'on trouve à chaque étage. Sous poussée, on monte vers la proue."""
    v, lignes = c.vaisseau, []
    for z in reversed(range(n)):
        types = Counter(t["type"] for k, t in v.tuiles() if etage(k) == z and C.TUILES[t["type"]]["couche"] == "equipement")
        lignes.append(f"  {z:3}  " + (", ".join(f"{C.TUILES[k]['nom'].lower()}{f' × {m}' if m > 1 else ''}" for k, m in types.most_common(8)) or "vide"))
    pose = "La poussée monte vers le haut de cette liste : on y marche comme sur Terre." if v.axe[2] else "Les étages sont couchés le long de la poussée."
    return "\n".join([f"{n} ÉTAGES", *lignes, pose, "plan ÉTAGE montre un étage."])


def lecture_restante(c):
    """La relève ne reçoit pas la progression de l'ancien lecteur entre deux pas."""
    acte = (c.mission or {}).get("lecture_pallas")
    if acte and COM.titulaire_peut_agir(c) and acte["lecteur"] == IDS.personne(c):
        return LEC.reste(c)


def ecran_etat(c):
    b = c.vaisseau.bilan(c.charge(), c.personnes(c.mission_suivante()))
    rel = ", ".join(f"{f} {n}" for f, n in c.relations.items())
    stock = ", ".join(f"{n:.1f} t {m}" for m, n in c.stock.items() if n) or "vide"
    situation = "en route" if c.mission else "à quai : " + c.lieu
    if lecture_restante(c) is not None:
        situation = "lecture des noms en cours"
    lignes = [
        f"Jour {c.jour}, {situation}   {c.capitaine['nom']}, {c.titre()}",
        f"Caisse du vaisseau {c.credits} cr. ({c.budget() - c.paie_du_vaisseau():+} par mois" + (f", dette {c.dette}" if c.dette else "") + (f", paies en retard {c.arrieres}" if c.arrieres else "") + f")   Votre épargne {c.capitaine['epargne']} cr.",
        f"Crédits relationnels : {rel}",
        f"Masse {b['masse']} t   Énergie {b['energie_utilisee'] - b['energie_reglable']}/{b['energie_produite']}" + (f" (moteurs {b['energie_reglable']}, sur le reste)" if b["energie_reglable"] else "") + f"   Chaleur {b['chaleur']}/{b['evacuation']}"
        f"   Vivres {c.autonomie(c.mission_suivante())} j   " + (", ".join(f"{n:.0f} t {PR.CARBURANTS[k]}" for k, n in b["carburants"].items() if n) if b["energie_reglable"] else f"Ergols {b['ergols']} j"),
        f"Stock : {stock}",
    ]
    if c.travaux:
        lignes.append(f"Travaux : {len(c.travaux)} tâche(s), environ {c.estimer()} jour(s).")
    return "\n".join(lignes)


def ecran_catalogue(c):
    lignes = [f"{'TUILE':14} {'S':2} {'MASSE*':>7} {'PRIX*':>6} {'HEURES':>6} NIV  EFFET"]
    noms = {"energie": "énergie", "chaleur": "chaleur", "evacue": "évacue", "air": "air pour", "couchages": "couchages",
            "passagers": "passager", "rations": "rations", "poussee": "poussée", "tonnes": "t de carburant", "jet": "kN de poussée", "lateral": "kN de côté", "nourrit": "nourrit", "pilote": "machines pilotées", "drones": "drones", "missiles": "missiles"}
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
        lignes.append(f"{k:14} {t['symbole']:2} {tonnes + comp * .5:7.1f} {tonnes * c.prix(m) + comp * c.prix_composant():6.0f} "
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


def _note(n):
    return f"{n:g}".replace(".", ",")


def ecran_equipage(c):
    capacite, matelots, rendement = c.encadrement()
    grades = [p["grade"] for p in c.equipage.values()]
    lignes = [f"{c.personnes()} personnes à bord, vous compris. Paies : {sum(c.soldes().values())} crédits par mois, dont {c.paie_du_vaisseau()} à la charge du vaisseau.",
              f"Officiers {grades.count(C.OFFICIER)}, sous-officiers {grades.count(C.SOUS_OFFICIER)}, matelots {matelots}. "
              f"Encadrement pour {capacite} : rendement {rendement:.0%}."]
    ordre = (C.OFFICIER, C.SOUS_OFFICIER, C.MATELOT)
    postes = {n: ", ".join(C.POSTES[k]["nom"] for k, x in c.postes.items() if x == n) for n in c.postes.values()}
    tries = sorted(c.equipage.items(), key=lambda e: (ordre.index(e[1]["grade"]), e[1]["specialite"], e[0]))
    for nom, p in tries[:40]:
        lignes.append(f"  {nom:18} {C.RANGS_COMBAT[p['grade']] if p['specialite'] == 'combat' else p['grade']:14} {p['specialite']:13} {PE.appreciation(PE.de(c, nom)):20} épargne {p['epargne']:5}  {postes.get(nom, '')}".rstrip())
    if len(tries) > 40:
        lignes.append(f"  … et {len(tries) - 40} autres.")
    return "\n".join(lignes)


def ecran_capitaine(c):
    p = c.capitaine
    lignes = [f"{p['nom']}, {c.age(p)} ans. A grandi {H.SUR[H.origine(c.monde, p['nom'])]}. {c.titre()}, à bord de La Parole.",
              f"Paie : {c.grade['solde']} crédits par mois. Épargne : {p['epargne']} crédits (verser N pour aider le vaisseau).",
              f"Si vous mourez, {c.successeur() or 'un inconnu'} prendra le commandement, et vous avec."]
    g = c.suivant()
    if g:
        f = A.servi(c)
        lignes.append(f"Grade suivant : {g['nom']}, après une première mission." if c.onu and not c.echelon else f"Grade suivant : {g['nom']}. Contre {g['influence']} crédits relationnels ({f}), vous en avez {c.relations[f]}. Ou par {g['eclats']} missions d'éclat, vous en avez {c.eclats}.")
    recents = list(dict.fromkeys(g["texte"] for g in reversed(c.griefs)))[:4]
    if recents:
        lignes.append("On vous reproche : " + " ; ".join(recents) + ".")
    return "\n".join(lignes + [f"  Avant vous : {a['nom']}, {a['cause']} (jour {a['jour']})." for a in c.anciens])


def ecran_camp(c):
    s = c.statut()
    n = f"{s['paie']:.0%} des paies jusqu'à {c.effectif()} personnes, {c.budget()} crédits de budget par mois"
    lignes = [f"La Parole est {A.nom(c)}, depuis le jour {c.allegeance['depuis']}.", f"Prise en charge : {n}." if s["paie"] else "Personne ne paie pour vous : paies, vivres et ergols sortent de la caisse."]
    if c.onu:
        lignes.append(f"L'ONU vous donne {c.relations['ONU']} crédits relationnels. À {A.RENVOI_ONU}, elle vous retire le vaisseau.")
    fermes = [l for l in C.LIEUX if A.refuse(c, l)]
    if fermes:
        lignes.append("Ports fermés : " + ", ".join(fermes) + ".")
    for statut, camp, refus in A.offres(c):
        lignes.append(f"  rallier {statut:9} {H.LE[camp] if camp else ''}".rstrip() + (f"   [{refus}]" if refus else ""))
    meneur, bande = A.mutins(c)
    if D.murmures(c, bande):
        lignes.append(f"{c.postes['second']} vous prévient : on parle bas dans les coursives, et l'on se tait quand vous entrez.")
    return "\n".join(lignes)


def ecran_monde(c):
    m = c.monde
    lignes = [f"Le monde en {H.date(m['mois'])}", f"  {'':10}{'DIRECTION':12}{'SOUTIEN':>8}{'CRÉDIT':>8}{'RÉSERVES':>10}"]
    for f, e in m["factions"].items():
        coupe = f"  embargo : manque {H.BESOINS[f][2]}" if f in m["embargos"] else ""
        lignes.append(f"  {f:10}{e['chef']:12}{e['soutien']:8}{e['credit']:8}{e['reserve']:10}{coupe}")
    ere = sorted(((v, k) for k, v in m.get("ere", {}).items() if abs(v) >= 3), key=lambda x: -abs(x[0]))[:6]
    if ere:
        lignes.append("  L'époque, depuis le départ : " + ", ".join(f"{MONDE[k]} {v:+.0f}" for v, k in ere) + ".")
    camps = sorted(c.bord.monde.camps().items(), key=lambda x: -x[1])
    lignes.append(f"  Camp porté par l'époque : {camps[0][0]}. En recul : {camps[-1][0]}." if ere else "  Aucun camp ne domine encore.")
    lignes += ["", "Derniers faits connus du bord, avec leur fiabilité (pourquoi N remonte aux causes) :"]
    connus = [(n, v) for n in m["faits"][-60:] if (v := SO.vu_du_bord(c.societe, m, n))]
    lignes += [f"  [{n['id']}] {H.date(n['mois'])}, {v[1]} %. {v[0]}" for n, v in connus[-12:]]
    return "\n".join(lignes)


def ecran_vie(c):
    v, couv = c.vie, V.travail_effectif(c)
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


def ecran_besoins(c):
    b = B.bilan(c)

    def dire(x):
        return "comblé" if x < 25 else "correct" if x < 45 else "manque" if x < B.DUR else "GRAVE"
    lignes = ["Le bord : " + " ; ".join(f"{B.NOMS[k].lower()} {dire(x)}" for k, x in b["bord"].items()) + ".",
              *(f"  {s:14} {len(g['noms']):3} pers.  humeur {g['humeur']:3} %  le plus dur : {B.NOMS[max(g['manques'], key=g['manques'].get)].lower()}" for s, g in b["groupes"].items()),
              f"Déchets : {_virgule(b['dechets'])} t, place pour {_virgule(b['place'])} t. En route, larguer les jette dans l'espace."]
    if INT.actif(c) or c.vie.get("repas"):
        lignes.append(INT.commande(c, []))
    return "\n".join(lignes + [f"{a} et {z} vivent ensemble." for a, z in b["couples"]])


def _virgule(x):
    return f"{x:.2f}".replace(".", ",")


def ecran_liens(c):
    rapport = D.rapport_relations(c)
    if rapport is None:
        return "Aucun compte rendu de relations reçu. Convoquez votre second."
    d = rapport["donnees"]
    return f"{d['source']}, rapport reçu à {rapport['date']} s : {d['texte']}."


def ecran_dossier(c, nom=""):
    d = c.dossier(nom)
    s, grade = d["service"], C.RANGS_COMBAT[d["grade"]] if d["specialite"] == "combat" else d["grade"]
    postes = [p.lower() for p in d["postes"]]
    repos = ""
    if d["au_repos"]:
        repos = " Au repos." if d["nom"] == c.capitaine["nom"] else " Repos signalé dans le dernier rapport médical."
    origine = f"A grandi {H.SUR[d['origine']]}." if d["origine"] else "Naissance à bord."
    lignes = [f"{d['nom']}, {d['age']} ans, {', '.join([grade, *postes])}. {origine}" + repos,
              *(f"  {x}" for x in d["diplomes"]),
              f"Appréciation : {d['appreciation'].lower()}.", *(f"  {x['texte']} (jour {x['jour']}, par {x['par']})" for x in d["decouvert"]),
              f"À bord depuis {s['jours']} jour(s). Missions : {s['missions']}, dont {s['eclats']} d'éclat. Blessures : {s['blessures']}."]
    return "\n".join(lignes + [d["avis"]] * bool(d["avis"]))


def ecran_postes(c):
    lignes, caches = [], 0
    for k, p in C.POSTES.items():
        if k not in c.postes and p["effectif"] > c.personnes() * 2:
            caches += 1
            continue
        refus = COM.droit(c, f"poste:{k}")
        qui = c.postes.get(k) or ("vacant" if not refus else "fermé")
        lignes.append(f"  {k:14} {p['nom']:27} {qui:18} {p['effet'] if qui != 'fermé' else refus.partition(' : ')[2]}")
    if caches:
        lignes.append(f"  … {caches} autres postes apparaîtront quand le bord grandira.")
    return "\n".join(lignes)


def _ligne_techno(c, k):
    t = TECHNOS[k]
    prix = S.prix_licence(k)
    cout = f"{prix} cr." if prix else f"{S.prix(k)} rel."
    vente = cout if S.en_vente(c.bord, k, c.lieu) else "pas en vente ici"
    fait = "installée" if k in c.bord.installees else C.ETATS_TECHNO[c.technos[k]]
    return f"  {k:26} {t.nom[:38]:38} {fait:10} {c.bord.heures(k):4} h  {vente}"


def ecran_technos(c):
    b = c.bord
    lignes = []
    if b.file:
        lignes += ["À L'ÉTUDE"] + [_ligne_techno(c, k) for k in b.file[:8]] + ([f"  … et {len(b.file) - 8} autres"] if len(b.file) > 8 else [])
    a_poser = [k for k in b.etats if k not in b.installees and TECHNOS[k].installation != "monde" and TECHNOS[k].palier]
    if a_poser:
        lignes += ["ACQUISES, À INSTALLER"] + [_ligne_techno(c, k) for k in a_poser[:12]]
    lignes += ["PISTES DU MOMENT"] + [_ligne_techno(c, k) for k in b.propositions(8)]
    champs = sorted(DOMAINES[d].lower() for d in b.branches)
    lignes += [f"Champs ouverts ({len(champs)}) : {', '.join(champs)}.", "D'autres se découvriront en étudiant, en voyageant et en vivant.",
               "techno NOM pour une fiche, technos CHAMP pour tout ce que l'on en connaît."]
    return "\n".join(lignes)


def ecran_champ(c, mot):
    d = next((d for d in c.bord.branches if d == mot or DOMAINES[d].lower().startswith(mot)), None)
    if not d:
        raise Interdit("Champ inconnu, ou pas encore découvert.")
    connues = [k for k in c.bord.visibles() if TECHNOS[k].domaine == d]
    rumeurs = sum(c.bord.vue(k) == "rumeur" for k, t in TECHNOS.items() if t.domaine == d)
    return "\n".join([DOMAINES[d].upper(), *(_ligne_techno(c, k) for k in connues), f"  … et {rumeurs} rumeurs."])


def ecran_techno(c, k):
    if k not in TECHNOS or c.bord.vue(k) != "visible":
        raise Interdit("Le bord n'a jamais entendu parler de cette technologie.")
    t = c.bord.arbre.technos[k]
    lignes = [f"{t.nom}, {DOMAINES[t.domaine].lower()}, palier {t.palier}", _ligne_techno(c, k), f"  Installation : {INSTALLATIONS[t.installation][0]}."]
    if S.prix_licence(k) and not c.technos[k] and not c.mission:
        lignes.append(f"  Une copie sans licence se trouve sur les docks : copie {k}. Personne n'en garantit l'origine.")
    if t.vaisseau:
        lignes.append("  À bord : " + (t.texte_vaisseau + " : " if t.texte_vaisseau else "") + ", ".join(libelle_effet(*e) for e in t.vaisseau.items()) + ".")
    if t.texte_monde:
        lignes.append(f"  Dans le monde : {t.texte_monde}.")
    manque = [x for x in c.bord.arbre.requis[k] if c.technos[x] < C.COMPRIS]
    if manque:
        lignes.append("  À comprendre avant : " + ", ".join(TECHNOS[x].nom.lower() if c.bord.vue(x) == "visible" else "quelque chose d'encore inconnu" for x in manque) + ".")
    return "\n".join(lignes)


def ecran_port(c):
    offre = S.offre(c.bord, c.lieu)
    return "\n".join([f"{c.lieu}, {H.date(c.monde['mois'])} : ce port propose {len(offre)} technologies dont vous avez entendu parler. L'offre change avec les années.",
                      *(_ligne_techno(c, k) + ("  [interdit ici, vendu sous le comptoir]" if QU.interdite(c.societe, k, c.lieu) else "") for k in offre[:30])] + ([f"  … et {len(offre) - 30} autres : technos CHAMP"] if len(offre) > 30 else []))


def ecran_contrats(c):
    lignes = ["Rien n'arrive seul à bord. Un contrat peut comprendre des mises à jour informatiques, livrées en accostant."]
    for k, x in C.CONTRATS.items():
        plus = f" ; réparations à {x['reparations']:.0%} du prix" if "reparations" in x else ""
        lignes.append(f"  {k:20} {x['nom']:36} {x['prime']:3} cr. par mois  {'signé' if k in c.contrats else '-':6} {', '.join(DOMAINES[d].lower() if d in c.bord.branches else '?' for d in x['domaines'])}{plus}")
    return "\n".join(lignes)


def ecran_mission(c):
    m = c.mission["contenu"] if c.mission else c.mission_suivante()
    duree = c.trajet(m)
    lignes = [f"{'ORDRE' if c.onu else 'TRAVAIL'} : {m['titre']} ({m['de']} -> {m['etape']['nom'] + ' -> ' if 'etape' in m else ''}{m.get('limite', m['vers'])}{', aller et retour' if m.get('ua') else ''}, {duree or '?'} jours)", m["ordre"], f"Indemnité : {m['indemnite']} crédits." + (f" Influence : {m['influence']}." if m.get("influence") else "") + ("" if c.statut()["ravitaille"] or c.mission else f" Vivres, ergols et quais : {c.frais(m)} crédits.")]
    if m.get("type") == "depeche":
        g = m.get("garant") or PL.garant(c)
        lignes.append(f"Garant : {g}, dont la parole vaut {PL.foi(c, g)} sur 100." + ("" if c.mission else " Pour en changer : garant NOM, garant cogitateur, garant capitaine."))
    if not c.mission and c.en_attente():
        ecrite, manque = c.en_attente()
        lignes.append(f"L'ONU vous garde une mission, « {ecrite['titre']} », pour le jour où le vaisseau pourra la faire : {', '.join(manque)}.")
    if not c.mission and duree:
        lignes.append(f"Vol : {_vol(c.plan(m))}. Pour en changer : vol.")
    if not c.mission:
        lignes += RE.dire_dossier(c, m) if "client" in m else []
        obstacles = c.empechements()
        lignes += ["Départ impossible :", *("  - " + o for o in obstacles)] + (["Pour un courrier en attendant : reporter"] if m.get("reportable") else []) if obstacles else ["Le vaisseau est prêt : partir"]
    return "\n".join(lignes)


def _g(a):
    return _note(float(f"{a / PR.G:.2g}")) + " g"


def _tonnes(p):
    return ", ".join(f"{_note(n)} t {PR.nom_carburant(k)}" for k, n in p["tonnes"].items()) or "sans ergols"


def _vol(p):
    jours = f"{p['jours']} jour{'s' * (p['jours'] > 1)}" + (f" ({p['jours_bord']} à bord)" if p["jours_bord"] != p["jours"] else "")
    lance = f", lancée par : {PR.PROPULSIONS[p['appoint']]['nom'].lower()}" if p.get("appoint") else ""
    fort = AC.palier(max(p["acceleration"], p.get("lance", {}).get("acceleration", 0.0)) / PR.G)
    corps = f", {AC.PALIERS[fort - 1][1]} pendant les poussées" if fort else ""
    regime = f" ({p['regime']})" if p.get("regime") else f" (fort aux deux bouts, puis {p['deux_temps']['nom']} en route)" if p.get("deux_temps") else ""
    return f"{PR.PROPULSIONS[p['moteur']]['nom']}{regime}, {PR.ALLURES[p['allure']]['nom'].lower()}{lance} : {jours}, {_tonnes(p)}, {_g(p['acceleration'])}{corps}"


def _proscrit(c, m, p):
    zones = PR.infraction(c, m, p["moteur"], p.get("appoint"))
    return f", PROSCRIT {SI.dire(zones)}" if zones else ""


def ecran_vol(c):
    if c.mission:
        p = c.mission["plan"]
        phase, a = PR.phase(p, min(1, c.mission["jours"] / c.mission["duree"]))
        ici, m = PR.situer(p, PR.instant(c)), c.mission
        lignes = [f"{_vol(p)}.", f"En ce moment : {phase}, {_g(a)}, {ici['vitesse']:.0f} km/s. Arrivée dans {max(0, m['duree'] - m['jours'])} jour(s)."]
        restes = ", ".join(f"{_note(round(n, 1))} t {PR.nom_carburant(k)}" for k, n in PR.reste(c).items())
        lignes += [f"Il reste {restes}."] if restes else []
        suites = PR.suites(c)
        if any(not s["refus"] for s in suites):
            lignes.append("Changer de façon de voler : vol MOTEUR ALLURE.")
        for s in suites:
            nom = f"{s['moteur']} {s['allure']}"
            lignes.append(f"   {nom:24} " + (f"impossible, {s['refus']}" if s["refus"] else f"arrivée dans {s['jours'] - m['jours']} jour(s)" + "".join(f", {_note(n)} t {PR.nom_carburant(k)}" for k, n in s["tonnes"].items())))
        return "\n".join(lignes)
    m = c.mission_suivante()
    choisi, tous = c.plan(m), PR.plans(c, m)
    memes = lambda p: (p["moteur"], p["allure"]) == (choisi["moteur"], choisi["allure"])
    lignes = [f"De {m['de']} à {m['vers']}. Choisir : vol MOTEUR ALLURE [APPOINT]. Laisser faire le pilote : vol auto."]
    if NAV.ordres(c):
        lignes.append("Les étapes ordonnées sont dans l'écran route.")
    nav = c.postes.get("navigation")
    rapide = next((p for p in tous if not p["refus"]), None)
    if nav and choisi and rapide and rapide.get("jours") and choisi.get("jours") and rapide["jours"] < choisi["jours"]:
        lignes.append(f"{nav} recommande {_vol(rapide)}. Le choix reste le vôtre.")
    elif nav:
        lignes.append(f"{nav} n'a pas de trajet plus court que celui retenu.")
    lignes += [f" {'>' if memes(p) else ' '} {p['moteur'] + ' ' + p['allure']:24} {_vol(choisi if memes(p) else p)}" + (", bridée pour l'équipage" if p["bridee"] else "") + _proscrit(c, m, p) for p in tous if not p["refus"]]
    ouverts, fermes = {p["moteur"] for p in tous if not p["refus"]}, {}
    for p in sorted(tous, key=lambda p: len(p["refus"] or "")):
        if p["moteur"] not in ouverts or p["allure"] == "voile_frein" and p["refus"]:
            fermes.setdefault(p["moteur"], p)  # pour chaque moteur, ce qui manque le moins
    if fermes:
        lignes += ["Impossible pour ce voyage :", *(f"   {p['moteur'] + ' ' + p['allure']:24} {p['refus']}" for p in fermes.values())]
    for k in PR.appoints(c):
        dv, tonnes = PR.elan(c, k, PR.limite(c, m))
        lignes.append(f"Appoint {k} : {_note(round(dv / 1000, 2))} km/s gagnés au départ, {_note(round(tonnes, 1))} t brûlées.")
    if not rapide and tous:
        attente = PR.prochain_depart(c, m)
        lignes.append(f"Les planètes ne sont pas en place. Chargé comme aujourd'hui, ce vaisseau pourra partir dans {attente} jours." if attente else "Aucune date de départ ne convient dans les deux ans qui viennent, avec ces réserves.")
    nom, n = PR.fragile(c)
    heure, dix = (_note(round(PR.limite(c, m)(h) / PR.G, 1)) for h in (1, 240))
    lignes.append(f"L'IA de bord accepte {heure} g pendant une heure, {dix} g pendant dix jours. Le corps le plus fragile, celui de {nom}, tient {_note(round(n, 1))} g pendant une heure.")
    plus = c.vie.get("g_valides", 0)
    lignes.append(f"Vous avez validé {plus} g de plus, jusqu'à la prochaine arrivée. Revenir à la limite : depasser 0." if plus else "Aller au-delà est votre décision : depasser G.")
    if choisi and choisi.get("vol"):
        risque = AC.en_danger(c, choisi["acceleration"] / PR.G, PR._affilee(choisi), m)
        lignes += [f"En danger pendant ce vol : {', '.join(f'{q} (tient {_note(round(s, 1))} g)' for q, s in risque)}."] if risque else []
    return "\n".join(lignes)


def ecran_moteurs(c):
    lignes = [f"Masse au départ {PR.masse(c):.0f} t, dont {sum(c.vaisseau.carburants().values()):.0f} t de carburant.",
              f"  {'':14}{'poussée':>10}{'éjection':>14}{'dure':>13}{'s’allume en':>13}{'plein':>8}  réglage"]
    for k in PR.moteurs(c.vaisseau):
        x = PR.caracteristiques(c, k)
        minutes = x["allumage"]
        dure = "sans limite" if x["duree"] > 9000 else PR._heures(x["duree"])
        jet = f"{_note(round(x['ejection'], 1 if x['ejection'] < 10 else None))} km/s" if x["ejection"] else "sans ergols"
        lignes.append(f"  {k:14}{x['poussee']:7.0f} kN{jet:>14}{dure:>13}{f'{minutes * 60:.0f} s' if minutes < 1 else f'{minutes:.0f} min':>13}{x['tonnes']:6.0f} t  {c.reglages.get(k, 'standard')}")
        types = [t for t in PR.PROPULSIONS[k]["tuiles"] if c.vaisseau.nombre(t)]
        demande, tenus = M.equipe(c, types)
        besoin, dispo = M.energie(c.vaisseau, types)
        ou = Counter(o for _, _, o in M.montes(c.vaisseau, types))
        lignes.append(f"  {'':14}énergie : {M.SOURCES[C.TUILES[types[0]]['source']]}" + (f", {besoin:.0f} demandés au bord sur {dispo:.0f} libres" if besoin else "") + " ; équipe : " + (f"{_note(round(demande, 1))} demandé(s), {_note(round(tenus, 1))} tenu(s)" if demande else "personne, on commande à distance")
                      + " ; " + ", ".join(f"{n} en {o}" for o, n in sorted(ou.items())))
        for t in types:
            if t in PCD.MM.PROCEDES:
                rs = PCD.regimes(c.vaisseau, t)
                lignes.append(f"  {'':14}procédé : {PCD.monte(c.vaisseau, t).nom.lower()}" + (" ; aussi " + " ; ".join(PCD.dire_regime(r) for r in rs[1:]) if len(rs) > 1 else "") + ("" if rs else f" ; {PCD.trop_petit(c.vaisseau, [t])}"))
    tour = M.retournement(c.vaisseau, PR.masse(c))
    lignes += [f"Se retourner pour freiner prend {_note(round(tour, 1))} minutes." if tour < 1e4 else "Rien ne permet de se retourner."] + [f"À revoir : {x}" for x in M.avis(c)]
    a = PR.translation(c)
    lignes.append(f"Translation : {_note(round(a, 3))} m/s², {PR.esquive(c):.0%} des chocs évités." if a else "Aucune tuyère de translation : on tourne avec les moteurs principaux.")
    lignes.append("Changer un réglage, deux jours à quai : regler MOTEUR RÉGLAGE. " + " ; ".join(f"{k} ({', '.join(f'{q} {n:+} %' for q, n in x.items())})" for k, x in PR.REGLAGES.items() if x) + ".")
    return "\n".join(lignes)


def _gain(m):
    return f"{m['indemnite']:6} cr.  influence {m['influence']:2}"


def ecran_missions(c):
    if c.mission:
        return "Vous êtes déjà en mission."
    lignes = [f"{c.lieu} propose :"]
    for i, m in enumerate(c.offres(), 1):
        manque = T.obstacles(c, m)
        lignes.append(f"  {i}. {m['titre']:26} {m['vers']:9} {m['etape']['nom'] if 'etape' in m else '':20} {c.trajet(m) or '?':>3} j  {_gain(m)}  niveau {m['niveau'] + 1}  {org(c.societe, m['client']).nom} ({T.contact(c, m['client']):+})"
                      + ("  [quête]" if "quete" in T.TYPES.get(m["type"], {}) else "") + f"  [{T.difficulte(c, m)}" + (f" : {', '.join(manque)}" if manque else "") + "]")
        if "objet" in m:
            lignes.append(f"       {m['objet']}")
        lignes += [f"       {x}" for x in RE.dire_dossier(c, m)]
    if len(lignes) == 1:
        lignes = ["Personne ne propose rien ici."]
    lignes.append("L'influence va à la faction du client, et pour moitié à celle que vous servez.")
    if c.choisie:
        lignes.append(f"Acceptée : {c.choisie['titre']}. Pour la rendre : renoncer.")
    else:
        m = c.mission_suivante()
        lignes.append(f"Sans choix de votre part : {m['titre']}, vers {m['vers']}, {m['indemnite']} crédits.")
    return "\n".join(lignes)


def ecran_vaisseaux(c):
    lignes = [f"À bord de La Parole : {F.nom(c.modele).lower()}, " + ("attribué, à rendre si vous en changez." if c.propriete == "attribue" else "à vous.")]
    for q in c.quais:
        n = F.abime(q)
        lignes.append(f"  à quai, {q['lieu']:9} {q['modele']:14} {F.nom(q['modele'])}" + (f", {n} tuiles à réparer" if n else ", en état") + (", attribué" if q["propriete"] == "attribue" else ""))
    lignes.append("Ce dont on parle à un capitaine de votre rang :")
    for k in F.connus(c):
        n, monnaie = F.prix(c, k)
        manque = F.obstacles(c, k)
        lignes.append(f"  {k:14} {F.nom(k):30} {F.MODELES[k]['equipage']:3} pers.  {n:6} {'influence' if monnaie == 'influence' else 'crédits  '}  " + (f"il manque {len(manque)} condition(s)" if manque else "disponible ici"))
    for k in F.occasions(c):
        n, _ = F.prix(c, k)
        manque = F.obstacles(c, k)
        lignes.append(f"  À voix basse : {k:22} {F.nom(k)}, {n} crédits, " + (" ; ".join(manque) if manque else "disponible ici"))
    return "\n".join(lignes + ["vaisseau MODÈLE pour le plan et les conditions."])


def ecran_vaisseau(c, k):
    if k not in (*F.connus(c), *F.occasions(c)):
        raise Interdit("Modèles connus : " + ", ".join(F.connus(c)) + ".")
    m, v = F.fiche(k), F.composer(k)
    b, (n, monnaie), manque = v.bilan(personnes=m["equipage"]), F.prix(c, k), F.obstacles(c, k)
    o = org(c.societe, m["origine"])
    lignes = [f"{m['nom']}. {m['texte']}", f"Origine : {o.nom}, {OU[o.lieu]}.", "", plan(v), "",
              f"Équipage {m['equipage']}, au moins {ceil(m['equipage'] * F.EQUIPAGE_MINIMAL)}. Masse {b['masse']:.0f} t. Vivres {b['autonomie']} jours, ergols {b['ergols']} jours. Terre-Mars en {v.duree_trajet('Terre', 'Mars')} jours.",
              f"Prix : {n} " + (f"crédits relationnels ({FACTION[o.lieu]}). Il vous est attribué : on le rend quand on en change." if monnaie == "influence" else "crédits. Il est à vous.")]
    if manque:
        return "\n".join(lignes + ["Il manque :", *("  - " + x for x in manque)])
    return "\n".join(lignes + [f"Pour le prendre : obtenir {k}"])


def ecran_etape(c):
    lignes = [f"--- Jour {c.jour} ---", c.etape()["texte"], ""]
    for i, (o, obstacle) in enumerate(c.choix(), 1):
        lignes.append(f"  {i}. {o['texte']}" + ("  [combat]" if "combat" in o else "") + (f"  [{obstacle}]" if obstacle else f"  [{DT.dire(devis)}]" if (devis := c.devis(o)) else ""))
        effets = o["effets"].get("rel")
        if effets and c.postes.get("renseignement"):
            lignes.append("     probable : " + ", ".join(f"{f} {'+' if n > 0 else '-'}" for f, n in effets.items()))
    return "\n".join(lignes)


def ecran_fiche(c, coord):
    t = c.vaisseau.dessus(coord)
    if not t:
        return "Le vide."
    lignes = PI.decrire(PI.exemplaire(t))
    lignes[1] = f"État {t['etat'] // 10} %, version {PI.version(t)}. " + lignes[1]
    if t.get("blindage"):
        lignes += PI.decrire(PI.blindage(**t["blindage"]))
    if t["type"] == "coque":
        derriere = c.vaisseau.couvre(coord)
        lignes.append(f"En combat, épargne {c.vaisseau.protection(coord) // 10} % d'un coup de plus qu'une coque nue d'aluminium. Derrière : {', '.join(derriere).lower() or 'rien de vital'}.")
    lignes += IV.histoire(c, t)
    return "\n".join(lignes)


def apres(c, avant):
    """Ce que le journal a gagné, puis l'évènement en attente ou l'état à quai."""
    lignes = [f"[jour {j}] {t}" for j, t in c.journal[avant:]]
    if c.mission and not c.etape():  # le voyage se joue minute par minute, voir quarts.py
        situation = "Lecture des noms en cours." if lecture_restante(c) is not None else "En route."
        return "\n".join([*lignes, "", situation])
    lignes += ["", ecran_etape(c)] if c.mission else ["", ecran_etat(c)]
    return "\n".join(lignes)


def _versions_evenements(c, lieu=None):
    versions = REC.versions_recues(c, lieu=lieu)
    contestes = {fait for version in versions for fait in version["contredit"]}
    return [
        {"date": version["date_reception"], **version["provenance"],
         "texte": ("Version contestée · " if version["reference"]["fait"] in contestes
                   else "Version rapportée · ") + version["contenu"]}
        for version in versions
    ]


def _texte_recu(recu):
    return f"{recu['date']} s · {recu['source']} ({recu['canal']}) · {recu['texte']}"


def evenements_recus(c, recherche=""):
    lieu = trouver({lieu: lieu for lieu in LIEUX}, recherche) if recherche else None
    if recherche and lieu is None:
        raise Interdit("Lieux : " + ", ".join(LIEUX) + ".")
    return [_texte_recu(r) for r in _versions_evenements(c, lieu)] or [
        "Aucune version reçue pour cette consultation."
    ]


def journal_recus(c, *, limite=None, page=None):
    """Consulter les notices et pièces accessibles dans l'ordre de réception."""
    recus = sorted([*TEM.notices_recues(c, limite=limite), *_versions_evenements(c)],
                   key=lambda r: r["date"])
    if page is not None:
        if page < 1:
            raise ValueError("La page doit être positive.")
        fin = max(0, len(recus) - 20 * (page - 1))
        debut = max(0, fin - 20)
        return [f"{i} · {_texte_recu(r)}" for i, r in enumerate(recus[debut:fin], debut + 1)] or [
            "Aucun reçu sur cette page."
        ]
    return [_texte_recu(r) for r in (recus if limite is None else recus[-limite:])]


def executer(c, ligne, *, propager_refus_choix=False):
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
        ecrans = {"plan": ecran_plan, "carte": CA.ecran, "capitaine": ecran_capitaine, "camp": ecran_camp, "etat": ecran_etat, "catalogue": ecran_catalogue, "materiaux": ecran_materiaux,
                  "technos": ecran_technos, "contrats": ecran_contrats, "port": ecran_port, "equipage": ecran_equipage, "postes": ecran_postes, "monde": ecran_monde, "vie": ecran_vie, "besoins": ecran_besoins, "liens": ecran_liens, "mission": ecran_mission, "missions": ecran_missions, "vol": ecran_vol, "moteurs": ecran_moteurs, "amenagements": AME.ecran, "vaisseaux": ecran_vaisseaux,
                  "journal": lambda c: "\n".join(journal_recus(c, limite=400)) or "Rien encore.",
                  "connaissances": lambda c: "\n".join(TEM.exposer_connaissances(c)), "aide": lambda c: AIDE}
        if cmd == "navire":
            argument()
            return c, CA.dossier(c, " ".join(args)), True
        if cmd == "procedes":
            return c, PCD.ecran(c, args[0].lower() if args else None), True
        if cmd == "procede":
            PCD.changer(c, argument().lower(), args[1].lower() if len(args) > 1 else "")
            return c, ecran_moteurs(c), True
        if cmd == "sillages":
            return c, SI.ecran(c.societe), True
        if cmd == "versions":
            return c, PCD.ecran_versions(c, args[0].lower() if args else None), True
        if cmd == "version":
            if len(args) < 3:
                raise Interdit("Exemple : version reacteur aimants haute_temperature. Les choix : versions reacteur.")
            PCD.changer_version(c, args[0].lower(), args[1], args[2])
            return c, PCD.ecran_versions(c, args[0].lower()), True
        if cmd == "regler":
            c.regler(argument().lower(), args[1].lower() if len(args) > 1 else "")
            return c, ecran_moteurs(c), True
        if cmd == "vol" and args and c.mission:
            c.virer(args[0].lower(), args[1].lower() if len(args) > 1 else "continue")
            return c, ecran_vol(c), True
        if cmd == "vol" and args:
            c.voler(*([None] if args[0].lower() == "auto" else [a.lower() for a in args[:3]]))
            return c, ecran_vol(c), True
        if cmd == "route":
            return c, NAV.commande(c, args), True
        if cmd == "pesanteur":
            return c, PS.commande(c, args), True
        if cmd == "plan" and args and args[0].isdigit():
            return c, ecran_plan(c, int(args[0])), True
        if cmd == "plan" and args and args[0].lower() in VU.NOMS:
            z = int(args[1]) if len(args) > 1 and args[1].isdigit() else None
            return c, VU.ecran(c, args[0].lower(), z), True
        if cmd == "gravite":
            if args[:2] == ["bottes", "oui"] and not c.technos["bottes_magnetiques"]:
                raise Interdit("Personne ne sait encore faire des bottes magnétiques : il faut le découvrir.")
            if args[:2] == ["bottes", "oui"] and G.paires_bottes(c) <= 0:
                raise Interdit("Il faut d'abord fabriquer des bottes. Le drapeau du bord ne suffit pas.")
            return c, G.commande(c, args), True
        if cmd == "munitions":
            return c, MU.commande(c, args), True
        if cmd == "liaison":
            try:
                return c, CND.commande(c, args), True
            except ValueError as e:
                raise Interdit(str(e)) from None
        if cmd == "eau":
            return c, EAU.commande(c, args), True
        if cmd == "vivres":
            return c, VI.commande(c, args), True
        if cmd == "filiere":
            return c, FI.ecran(c.bord.arbre, c.bord.monde.connues), True
        if cmd == "repas":
            return c, INT.commande(c, args), True
        if cmd == "familles":
            from . import familles as FAM
            if args:
                if args[0]!="engager":raise Interdit("familles [engager NOM]")
                return c,FAM.engager(c," ".join(args[1:])),True
            return c,"\n".join(f"{e['nom']} : {e['age']:.2f} ans, personne à charge"+(f" ; candidature {e['candidature']}" if e["candidature"] else "") for e in FAM.registre(c)) or "Aucune personne à charge déclarée.",True
        if cmd == "vss":
            from . import protection_personnes as PP
            if not args:return c,"\n".join(f"{r['id']} : {r['etat']}" for r in PP.vue(c)) or "Aucun signalement communiqué.",True
            return c,PP.commander(c,args[0],args[1] if len(args)>1 else None),True
        if cmd == "rapportmedical":
            from . import medecine_bord as MB
            d=MB.demander_rapport(c)
            entete = f"Rapport de {d['source']} · jour {d['jour']} · {d['canal']}."
            diagnostics = [f"{n} · {' ; '.join(x)}" for n, x in d["diagnostics"].items()]
            avis = [f"{n} · {a['texte']}" for n, a in d["avis_psychologiques"].items()]
            return c, "\n".join([entete, *diagnostics, *avis]), True
        if cmd == "pharmacie":
            from . import quarts as Q, medecine_bord as MB
            if args:
                if len(args)!=2:
                    raise Interdit("pharmacie OBJET N")
                n = MB.acheter(c, args[0], int(args[1]))
                return c,f"{n} unité(s) livrée(s).",True
            if not Q.actif(c):
                return c,"Le stock physique est disponible dans les quarts.",True
            d=MB.vue_bord(c) or {}
            return c,"\n".join(f"{s['nom']} : {s['nombre']}" for s in d.get("stocks",[])) or "Aucun rapport de pharmacie reçu.",True
        if cmd == "rayonnement":
            from . import medecine_bord as MB
            d=MB.vue_bord(c) or {}
            lignes=[f"{m['nom']} : {m['mesure']['valeur']} mGy/j" for m in d.get("appareils",[]) if m["type"]=="dosimetre_medical" and "mesure" in m]
            return c,"\n".join(lignes) or "Aucune mesure communiquée. Demandez un rapport médical.",True
        if cmd == "technos" and args:
            return c, ecran_champ(c, " ".join(args).lower()), True
        if cmd == "techno":
            return c, ecran_techno(c, argument()), True
        if cmd == "dossier":
            return c, ecran_dossier(c, " ".join(args)), True
        if cmd == "contrat":
            signe = c.contrat(argument())
            return c, ("Signé" if signe else "Résilié") + f" : {C.CONTRATS[args[0]]['nom']}.", True
        if cmd in ecrans:
            return c, ecrans[cmd](c), True
        texte = next((r for x in (P, AM, CV, COM, EF, SE, CO, OC, FA, RE, INS, TI, AP, AL, BR, VM) if (r := x.commande(c, cmd, args))), None)
        if texte is not None:
            return c, texte, True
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
            montage = next((a for a in reste if a in CF.CONFIGURATIONS), "fixe")
            face = next((a for a in reste if a in FACES), "sol")
            reste = [a for a in reste if a not in (montage, face)]
            if not 1 <= len(coins) <= 2 or len(reste) > 1:
                raise Interdit("Exemple : poser coque 3,2 8,2 titane")
            (x0, y0), (x1, y1), z = coins[0][:2], coins[-1][:2], etage(coins[0])
            if etage(coins[-1]) != z:
                raise Interdit("Un rectangle se pose sur un seul étage.")
            if (abs(x1 - x0) + 1) * (abs(y1 - y0) + 1) > 400:
                raise Interdit("Rectangle trop grand.")
            r = c.poser(type_, [en_case(x, y, z) for y in range(min(y0, y1), max(y0, y1) + 1) for x in range(min(x0, x1), max(x0, x1) + 1)], reste[0] if reste else None, montage, face)
            return c, f"{r['tuiles']} tuile(s), {r['tonnes']} t, {r['cout']} crédits{', ' + str(r['influence']) + ' crédits relationnels' if r['influence'] else ''}. Fin des travaux dans {c.estimer()} jour(s).", True
        if cmd == "blinder":
            coins = [case(a) for a in args if "," in a]
            reste = [a.lower() for a in args if "," not in a]
            mm = next((int(a) for a in reste if a.isdigit()), 50)
            matiere = next((a for a in reste if not a.isdigit()), "acier")
            if not coins or len(coins) > 2 or etage(coins[0]) != etage(coins[-1]):
                raise Interdit("Exemple : blinder 3,2 8,2 acier 50. Avec 0, on démonte les plaques.")
            (x0, y0), (x1, y1), z = coins[0][:2], coins[-1][:2], etage(coins[0])
            lieux = [en_case(x, y, z) for y in range(min(y0, y1), max(y0, y1) + 1) for x in range(min(x0, x1), max(x0, x1) + 1)]
            if len(lieux) > 400:
                raise Interdit("Rectangle trop grand.")
            r = c.blinder(PI.parois(c.prevu(), lieux), matiere, mm)
            return c, f"{r['tuiles']} paroi(s), {r['tonnes']} t de plaques, {r['cout']} crédits. Fin des travaux dans {c.estimer()} jour(s).", True
        if cmd == "tenues":
            return c, TN.commande(c, [a.lower() if i == 0 else a for i, a in enumerate(args)]), True
        if cmd in ("bidouiller", "inspecter"):
            return c, IV.commande(c, cmd, case(argument()), " ".join(args[1:])), True
        if cmd == "remplacer":
            r = c.remplacer(case(argument()), args[1].lower() if len(args) > 1 else None)
            return c, f"{r['nom']} : une pièce neuve, {r['cout']} crédits{', ' + str(r['influence']) + ' crédits relationnels' if r['influence'] else ''}. Fin des travaux dans {c.estimer()} jour(s).", True
        if cmd == "copie":
            return c, IV.acheter_copie(c, argument()), True
        if cmd == "retirer":
            t = c.retirer(case(argument()))
            return c, f"Démontage commandé : {C.TUILES[t['type']]['nom'].lower()}. La moitié du matériau sera récupérée.", True
        if cmd == "reparer":
            r = c.reparer()
            n = B3.reparer_prises(c) if getattr(c, "bord3d", None) is not None else 0
            aide = f" L'ONU avance {r['avance']} crédits, contre des crédits relationnels." if r["avance"] else ""
            prises = f" {n} poignée(s) remise(s) en état." if n else ""
            return c, (f"{r['tuiles']} réparation(s), {r['cout']} crédits.{aide}" if r["tuiles"] else "Rien à réparer.") + prises, True
        if cmd == "poignee":
            if not args:
                raise Interdit("Exemple : poignee poser 3,2 est")
            quoi = args[0].lower()
            if quoi == "reparer":
                if getattr(c, "bord3d", None) is None:
                    B3.ouvrir(c)
                n = B3.reparer_prises(c)
                return c, f"{n} poignée(s) remise(s) en état." if n else "Aucune poignée à réparer.", True
            if quoi not in ("poser", "retirer") or len(args) < 3:
                raise Interdit("Exemple : poignee poser 3,2 est")
            ou, face = case(args[1]), args[2].lower()
            if face not in FACES:
                raise Interdit("Faces : " + ", ".join(FACES) + ".")
            try:
                if quoi == "poser":
                    B3.poser_prise(c, ou, face, payer=True)
                    return c, f"Poignée posée en {args[1]}, face {face}.", True
                B3.retirer_prise(c, ou, face)
                return c, f"Poignée retirée en {args[1]}, face {face}.", True
            except ValueError as e:
                raise Interdit(str(e))
        if cmd == "paroi":
            if len(args) < 3:
                raise Interdit("Exemple : paroi poser 3,2 est cloison acier")
            quoi, ou, face = args[0].lower(), case(args[1]), args[2].lower()
            type_ = args[3].lower() if len(args) > 3 and args[3].lower() in PA.SORTES else None
            materiau = next((a for a in args[3:] if a in C.MATERIAUX), None)
            try:
                r = PA.commander(c, quoi, ou, face, type_, materiau)
            except Interdit:
                raise
            if quoi == "retirer":
                return c, f"Démontage commandé : {C.TUILES[r['tuile']['type']]['nom'].lower()} en {r['case']}.", True
            return c, f"{r['tuiles']} tuile(s), {r['tonnes']} t, {r['cout']} crédits. Fin des travaux dans {c.estimer()} jour(s).", True
        if cmd in ("conduite", "cable", "traversee"):
            if len(args) < 3 or args[0].lower() != "poser":
                raise Interdit(f"Exemple : {cmd} poser 3,2 est")
            ou, face = case(args[1]), args[2].lower()
            if face not in FACES:
                raise Interdit("Faces : " + ", ".join(FACES) + ".")
            try:
                uid = B3.poser_infrastructure(c, cmd, ou, face)
            except ValueError as e:
                raise Interdit(str(e))
            if uid == "travail":
                return c, f"{cmd.capitalize()} : travail engagé, matière et crédits réservés.", True
            return c, f"{cmd.capitalize()} posée : {uid}.", True
        if cmd == "raccorder":
            if not args:
                raise Interdit("Exemple : raccorder eq-3 electricite")
            domaine = args[1].lower() if len(args) > 1 else None
            try:
                port = B3.raccorder_machine(c, args[0], domaine)
            except ValueError as e:
                raise Interdit(str(e))
            return c, f"Port enregistré : {port}. Aucune liaison automatique.", True
        if cmd in ("vanne", "interrupteur"):
            if len(args) < 2 or args[1].lower() not in ("ouvert", "ouverte", "ferme", "fermee"):
                raise Interdit(f"Exemple : {cmd} UID ouvert")
            try:
                B3.commander_organe(c, args[0], args[1].lower() in ("ouvert", "ouverte"))
            except ValueError as e:
                raise Interdit(str(e))
            return c, f"{cmd.capitalize()} {args[0]} : {args[1].lower()}.", True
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
            prix = c.acquerir(argument())
            return c, f"Acquise pour {prix}. Il reste à l'installer. Sans l'étudier, on n'en tire que la moitié.", True
        if cmd == "etudier":
            file = c.etudier(argument())
            return c, "En file d'étude : " + ", ".join(TECHNOS[k].nom.lower() for k in file) + ".", True
        if cmd == "recruter":
            if len(args) > 2 or (len(args) == 2 and not args[1].isdigit()):
                raise Interdit("Exemple : recruter machines 3")
            noms = c.recruter(argument(), int(args[1]) if len(args) == 2 else 1)
            return c, "À bord : " + ", ".join(noms) + ".", True
        if cmd == "promouvoir":
            nom = c.promouvoir(" ".join(args))
            return c, f"{nom} devient {'sergent' if c.equipage[nom]['specialite'] == 'combat' else 'sous-officier'}.", True
        if cmd == "nommer":
            nom = c.nommer(argument(), " ".join(args[1:]))
            return c, f"{nom} : {C.POSTES[args[0]]['nom'].lower()}.", True
        if cmd == "pourquoi":
            n = nombre()
            if not 0 <= n < len(c.monde["faits"]):
                raise Interdit("Ce fait n'existe pas. Tapez monde.")
            vu = SO.vu_du_bord(c.societe, c.monde, H.fait(c.monde, n))
            if not vu:
                raise Interdit("Le bord n'a rien entendu de tel. Tapez monde.")
            if vu[0] != H.texte(c.monde, H.fait(c.monde, n)) or vu[1] < SO.CROIRE:
                return c, f"[{n}] {vu[0]}\n  Fiabilité {vu[1]} % : trop peu pour remonter aux causes. Il faut une meilleure source.", True
            return c, "\n".join(H.pourquoi(c.monde, n)), True
        if cmd == "nouvelles":
            return c, E.nouvelles(c.societe, c.monde), True
        if cmd == "flux":
            return c, E.flux(c.societe, c.monde, c.lieu), True
        if cmd == "evenements":
            return c, "\n".join(evenements_recus(c, " ".join(args))), True
        if cmd in E.LISTES or cmd in E.FICHES:
            if cmd in E.FICHES:
                argument()
            try:
                return c, E.ecran(c.societe, c.monde, cmd, " ".join(args)), True
            except ValueError as e:
                raise Interdit(str(e))
        if cmd == "depasser":
            try:
                AC.valider(c, int(argument()))
            except ValueError as e:
                raise Interdit(f"{e} Exemple : depasser 2, ou depasser 0 pour revenir à la limite.")
            return c, ecran_vol(c), True
        if cmd in ("amenager", "debarrasser"):
            {"amenager": AME.installer, "debarrasser": AME.retirer}[cmd](c, argument())
            return c, AME.ecran(c), True
        if cmd == "larguer":
            return c, f"{_virgule(B.larguer(c))} t larguées.", True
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
        if cmd == "verser":
            c.verser(nombre())
            return c, f"Caisse du vaisseau : {c.credits} crédits. Il vous en reste {c.capitaine['epargne']}.", True
        if cmd == "rallier":
            return c, "\n".join(c.rallier(argument().lower())), True
        if cmd == "agrandir":
            prix = c.agrandir()
            return c, f"Cale de {c.vaisseau.largeur} sur {c.vaisseau.hauteur}, pour {prix} crédits.", True
        if cmd == "vaisseau":
            return c, ecran_vaisseau(c, argument().lower()), True
        if cmd == "regulariser":
            return c, f"{F.regulariser(c)} crédits au propriétaire. La coque retrouve son nom.", True
        if cmd == "garant":
            g = PL.nommer(c, " ".join(args) or "capitaine")
            return c, f"Le garant des prochaines dépêches : {g}. Sa parole vaut {PL.foi(c, g)} sur 100.", True
        if cmd == "accepter":
            c.accepter(nombre())
            return c, ecran_mission(c), True
        if cmd == "renoncer":
            c.renoncer()
            return c, "Mission rendue. Le client s'en souviendra.", True
        if cmd == "promotion":
            c.promotion()
            return c, apres(c, avant), True
        if cmd == "obtenir":
            k = argument().lower()
            F.obtenir(c, k)
            return c, c.journal[-1][1] + (" Celui que vous quitterez vous est attribué : il sera rendu, avec ce que vous y avez bâti." if c.propriete == "attribue" else "") + f" Pour y monter : embarquer {k}", True
        if cmd == "embarquer":
            F.embarquer(c, argument().lower())
            return c, apres(c, avant), True
        if cmd == "restaurer":
            r = F.restaurer(c, argument().lower())
            return c, f"{r['tuiles']} tuiles à remettre en état, {r['cout']} crédits, environ {c.estimer()} jours." + (f" Il en restera {r['reste']}, faute de crédits." if r["reste"] else ""), True
        if cmd == "vendre":
            return c, f"Vendu {F.vendre(c, argument().lower())} crédits.", True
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
            fichier = argument()
            try:
                ecrire(fichier, json.dumps(c.exporter(), ensure_ascii=False))
            except OSError as e:
                return c, f"Sauvegarde impossible : {e.strerror or e}. La sauvegarde précédente est intacte.", True
            return c, "Partie sauvegardée.", True
        if cmd == "charger":
            c = Carriere.importer(json.loads(Path(argument()).read_text(encoding="utf-8")))
            return c, apres(c, len(c.journal)), True
        return c, "Commande inconnue. Tapez aide.", True
    except Interdit as e:
        # Le contrôleur distingue un refus de décision d'un dialogue reçu.
        if propager_refus_choix and cmd.isdigit():
            raise
        return c, str(e), True
    except (OSError, ValueError, KeyError, TypeError) as e:
        return c, f"Fichier illisible : {e}", True


def jouer(c):
    from vaisseau.campagne import jouer as jouer_carriere

    return jouer_carriere(c)
