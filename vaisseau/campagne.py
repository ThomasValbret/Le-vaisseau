"""La carrière du chantier, avec de rares combats en route dont les traces restent."""

from chantier import alentours as AL
from chantier import allegeance as A
from chantier import bord3d as B3
from chantier import approches as AP
from chantier import branle_bas as BR
from chantier import liaisons as CO
from chantier import contenu as C
from chantier import detours as DT
from chantier import escortes as EC
from chantier import fautes as FA
from chantier import identite as ID
from chantier import psyche as PSY
from chantier import tenues as TENUES
from chantier import sante as SANTE
from chantier import travaux as T
from chantier import machines as M
from chantier import munitions as MU
from chantier import propulsions as PR
from chantier import quarts as Q
from chantier.histoire import tirage
from chantier.impacts import FORCE_IMPACT, frapper_coque
from chantier.traumatismes import a_bord as _a_bord, appliquer as _soigner, _atteinte
from chantier.vaisseau import contact
from chantier.interface import executer

try:
    from chantier import personnel  # matériel, implants et séquelles
except ImportError:
    personnel = None

from societe import arsenal as SA
from societe import catalogue as O
from societe import habitats as HAB
from objets.atelier import Plan

from .abordage import BUTS, Abordage, jouer_abordage
from .assaut import mener
from .batiments import gabarit, inconnu
from .combat import Combat, jouer_combat
from . import exercices as EX
from .escadrille import embarques
from .espace import Bataille, armes_du_bord
from .missiles import apres_combat
from .materiel import ARMEMENTS, armement, groupe
from .moteur import ECHELLE, clamp
from .objectifs import INTERCEPTEUR, OBJECTIFS, SCENES, conclure, conclure_assaut, conclure_scene, renfort
from .pesee import Pesee
from .sauvegarde import DRONE, TUILE_DU_MODULE, equiper, est_du_module
from .rencontres import face_a, montrer, notre_convoi, notre_escorte, passants, solder, suite, vis_a_vis
from .section import PAR_ARMURERIE, ROBOT

SANS_NOM = "personne à bord ne sait à qui il est"
JOURS_BRECHE = 2
JOURS_REMORQUAGE = 20
# Le niveau d'une grandeur, en %, donne la technologie de bord et l'IA disponibles.
CAPTEURS = ((60, "reseau"), (20, "fusion"))
IAS_DE_BORD = ((60, "militaire"), (10, "fret"))
ISSUES = {"rupture": "l'adversaire renonce", "detruit": "l'adversaire est détruit", "retourne": "l'adversaire est pris à distance",
          "croisement": "les trajectoires s'écartent", "treve": "cessez-le-feu", "reddition": "vous vous rendez", "perdu": "le vaisseau est désemparé"}


def engager(c, adversaire, lire=None, surprise=False, **mission):
    """Le combat, et chacun là où il se trouve quand il commence : voir chantier/branle_bas.py. surprise : personne n'a donné l'alerte avant le premier tir."""
    combat = _dresser(c, adversaire, lire, **mission)
    if hasattr(combat, "suivre_postes") and getattr(combat.carriere, "c", None) is c:
        combat.suivre_postes()
    elif hasattr(combat, "gagner_les_postes"):
        combat.gagner_les_postes(BR.retards(c, surprise))
    return combat


def _dresser(c, adversaire, lire=None, **mission):
    """Le combat du vaisseau tel qu'il est : ses tuiles, son équipage, ses technologies.

    lire : si elle sait montrer un combat spatial (voir jeu.py), il se joue en temps réel ; sinon, par tableaux.
    En temps réel, chaque force de renfort est un engin de plus, voir adversaires.py ; par tableaux, elle grossit ses salves.
    mission["autres"] : ceux qui accompagnent l'adversaire ; ["allies"] : notre escorte ; ["neutres"] : ceux qui passaient là. Par
    tableaux, il n'y a pas de place pour les deux derniers : l'escorte s'y compte en forces de moins."""
    autres = mission.pop("autres", ())
    if hasattr(lire, "bataille"):
        autres = (*autres, *["suiveur"] * mission.pop("renfort", 0))
    else:
        mission.pop("neutres", ())
        mission.pop("geometrie", None)
        mission["cargos"] = len(mission["cargos"]) if isinstance(mission.get("cargos"), tuple) else mission.get("cargos", 0)
        mission["renfort"] = max(0, mission.get("renfort", 0) + len(autres) - len(mission.pop("allies", ())))
    detail = hasattr(lire, "bataille") and getattr(c, "bord3d", None) is not None
    p, options, _ = equiper(c.exporter(avec_activite=False), exercice=not detail)
    if p is not None:
        p.graine = f"{c.graine}|{c.jour}"

    def niveau(cle, paliers, defaut):
        return next((nom for seuil, nom in paliers if options["effets"].get(cle, 0) >= seuil), defaut)
    d = c.exporter(avec_activite=False)
    regles = {**options, **mission, "profil": groupe(d, options["drones"])}
    if hasattr(lire, "bataille"):
        d["acceleration"], moteur = PR.utile(c, habite=False, delai=10)     # un moteur plus lent à allumer ne sert pas ; les corps, eux, sont comptés par pesee.py
        if moteur:
            route, combat = PR.caracteristiques(c, moteur), PR.caracteristiques(c, moteur, True)     # les armes se servent d'abord en énergie
            d["acceleration"] *= combat["poussee"] / route["poussee"] if route["poussee"] else 1
            d["jet"] = combat["poussee"] * combat["ejection"] / 2      # kN x km/s / 2 = MW
            d["proue"] = combat["freinage"] / combat["poussee"] if combat["poussee"] else 0
        d["demi_tour"] = 60 * M.retournement(c.vaisseau, PR.masse(c))
        d["translation"] = PR.translation(c)
        if getattr(c, "bord3d", None) is not None:
            # Import tardif : partie_hybride écrit les suites par campagne.appliquer.
            from .combat3d import Combat3D
            from .partie_hybride import PartieHybride
            hybride = PartieHybride(c)
            hybride._preparer_drones()
            hybride.sim.arreter()
            return Combat3D(hybride, adversaire, techno=niveau("capteurs", CAPTEURS, "optique"), ia=niveau("ia", IAS_DE_BORD, "aucune"), cyber=regles["cyber"], effets=regles["effets"], bouclier=regles["bouclier"], armement=regles["armement"], autres=autres, **mission)
        d["pesee"] = Pesee(c)        # modèle historique
        bord = {**armes_du_bord(d, SA.titres(c.societe, SA.BORD)), "flotte": embarques(d), "conduite": CO.reglee(c)}
        return Bataille(p, niveau("capteurs", CAPTEURS, "optique"), niveau("ia", IAS_DE_BORD, "aucune"), adversaire, bord=bord, noms=c.postes, autres=autres, **regles)
    return Combat(p, niveau("capteurs", CAPTEURS, "optique"), niveau("ia", IAS_DE_BORD, "aucune"), adversaire, **regles)


def _fuites(c):
    return sum(not etanche for _, etanche in c.vaisseau.compartiments())


def _cle_scene(c, scene, prefixe):
    """Identifiant causal persistant. Rejouer la même scène ne crée pas une seconde blessure."""
    ident = getattr(scene, "identifiant", None) if scene is not None else None
    if not ident:
        c.vie["scenes"] = int(c.vie.get("scenes") or 0) + 1
        ident = f"{prefixe}|{c.vie['scenes']}"
        if scene is not None:
            scene.identifiant = ident
    return ident


def _frapper(c, graine, impacts, depuis=0):
    """Un point de la coque touché par missile ou par obus reçu. `depuis` évite de refrapper un coup déjà porté."""
    v = c.vaisseau
    for i in range(depuis, impacts):
        frapper_coque(v, graine, i)
    n = impacts - depuis
    return [f"Coque touchée {n} fois."] if n else []


def _plan_sans_id(brut):
    """Le plan exporté, sans l'identité persistante ajoutée à l'atelier."""
    if brut.get("version", 1) == 1:
        # Le plan embarqué a déjà été repris au format des pièces réalisées.
        return Plan.importer(brut).exporter()
    return {k: v for k, v in brut.items() if k != "id"}


def _drones_rentres(c, combat):
    """Les drones construits rentrent comme ils sont : abîmés, ou pas du tout. Ceux restés au hangar n'ont pas bougé."""
    a, n = c.vie["quarts"]["atelier"], combat.depart["drones"]
    if getattr(combat, "_drones_soldes", False) and getattr(combat, "_ids_drones", None):
        # Seuls les appareils participant à ce calcul peuvent changer de fiche.
        # Un appareil détaché reste déployé ; le bilan ne le remet pas en cale.
        ids = combat._ids_drones
        partis = {ids[id(p)] for p in combat._drones_init}
        registre = c.vie["drones"]
        survivants = {ids[id(p)]: p for p in combat.flotte}
        gardes = [x for x in a["drones"] if x.get("id") not in partis]
        for uid, p in survivants.items():
            d = registre[uid]
            brut = {**p.exporter(), "id": uid}
            d["plan"] = brut
            gardes.append(brut)
        for uid in partis - survivants.keys():
            registre[uid]["statut"] = "perdu"
            registre[uid]["vol_autonome"] = False
        a["drones"] = gardes
        perdus = len(partis - survivants.keys())
        return [f"Drones perdus : {perdus}. Il faudra les reconstruire."] if perdus else []
    partis = [_plan_sans_id(p.exporter()) for p in embarques(c.exporter(avec_activite=False))]
    gardes, ids_partis = [], []
    for brut in a["drones"]:
        nu = _plan_sans_id(brut)
        if nu in partis:
            partis.remove(nu)
            if brut.get("id"):
                ids_partis.append(brut["id"])
        else:
            gardes.append(brut)
    ids_combat = getattr(combat, "_ids_drones", {})
    rentres, ids_rentres = [], set()
    for p in combat.flotte:
        brut, i = p.exporter(), combat.numero(p)
        uid = ids_combat.get(id(p)) or (ids_partis[i] if i < len(ids_partis) else None)
        if uid:
            brut["id"] = uid
            ids_rentres.add(uid)
        rentres.append(brut)
    a["drones"] = rentres + gardes
    registre = c.vie.setdefault("drones", {})
    for brut in rentres:
        uid = brut.get("id")
        if not uid:
            continue
        fiche = registre.setdefault(uid, {"id": uid, "statut": "bord", "reserve": 0.0, "coups": {}, "hangar": None, "travail": 0.0})
        fiche["plan"] = brut
        if fiche.get("statut") not in ("perdu", "abandonné", "détruit"):
            fiche["statut"] = "bord"
    for uid in ids_partis:
        if uid not in ids_rentres and uid in registre:
            registre[uid]["statut"] = "perdu"
    perdus = n - len(combat.flotte)
    return [f"Drones perdus : {perdus}. Il faudra les reconstruire."] if perdus else []


def _drones_perdus(c, perdus):
    """Un hangar vide se regarnit en le réparant. Des drones assemblés, eux, sont à refaire."""
    if not perdus:
        return []
    construits = ((c.vie.get("quarts") or {}).get("atelier") or {}).get("drones")
    if construits:
        del construits[-perdus:]
        return [f"Drones perdus : {perdus}. Il faudra les reconstruire."]
    ligne = f"Drones perdus : {perdus}. Réparer les hangars les remplace."
    for _, t in c.vaisseau.tuiles():
        if t["type"] == "hangar" and t["etat"] >= DRONE // 2 and perdus:
            n = min(perdus, 2, (t["etat"] + DRONE // 2) // DRONE)
            t["etat"], perdus = clamp(t["etat"] - n * DRONE), perdus - n
    return [ligne]


def appliquer(c, combat):
    """Écrit les conséquences d'un combat terminé dans la carrière. Renvoie le compte rendu."""
    v, p, lignes, avant = c.vaisseau, combat.p, [], getattr(combat, "_fuites_depart", None)
    if avant is None:
        avant = _fuites(c)
    c.decouvrir("attaque")
    if getattr(combat, "pesee", None):
        lignes += combat.pesee.solder()
    # Modules : leurs tuiles suivent ce que le combat leur a fait, en mal ou en bien.
    # Un combat 3D de carrière a déjà reporté ces pertes pendant l'engagement.
    if not getattr(combat, "_degats_directs", False):
        for module, type_ in TUILE_DU_MODULE.items():
            ecart = p.modules[module] - combat.depart["modules"][module]
            for _, t in v.tuiles():
                if est_du_module(t["type"], module):
                    t["etat"] = clamp(t["etat"] + ecart)
            if ecart <= -10:
                lignes.append(f"{C.TUILES[type_]['nom']} : -{-ecart // 10} %.")
    if not getattr(combat, "_impacts_directs", False):
        lignes += _frapper(c, p.graine, combat.impacts)
    retard = 0
    if _fuites(c) > avant:
        if getattr(combat, "_degats_directs", False):
            lignes.append("Un compartiment s'ouvre sur le vide. La brèche persiste jusqu'au colmatage effectif.")
        else:
            retard += JOURS_BRECHE
            lignes.append(f"Un compartiment s'ouvre sur le vide. Colmater coûte {JOURS_BRECHE} jours.")
    if getattr(combat, "_construite", False):
        lignes += _drones_rentres(c, combat)
    else:
        lignes += _drones_perdus(c, combat.depart["drones"] - combat.drones)
    # Équipage
    if not getattr(combat, "_sante_directe", False):
        c.vie["fatigue"] = min(100, c.vie["fatigue"] + min(24, 2 * combat.pas))
    if getattr(combat, "_sante_directe", False):
        from chantier import quarts as QQ
        QQ._constater_deces(c)
        morts = list(getattr(combat, "_morts_combat", ()))
        blesses = []
        for nom in getattr(combat, "_blesses_combat", ()):
            if not _a_bord(c, nom):
                continue
            SANTE.projeter_repos(c, nom)
            jours = SANTE.jours_projetes(c, nom)
            if jours:
                blesses.append(f"{nom} est blessé·e : {jours} jours de repos.")
    else:
        morts, blesses = _soigner(c, {q["nom"]: (combat.depart["sante"][uid] - q["sante"], q["sante"] == 0) for uid, q in p.equipage.items()}, _cle_scene(c, combat, "combat"))
    lignes += blesses
    PSY.choc(c, list(c.equipage), 4 + 3 * min(4, len(blesses)), "combat")
    for q in c.equipage.values():
        q["confiance"] = clamp(q["confiance"] - 60 * len(morts) + (20 if combat.fin in ("rupture", "detruit", "retourne", "treve") else 0))
    # Issue
    if combat.fin == "reddition":
        pris = c.credits // 2
        c.credits -= pris
        lignes.append(f"Le {_nom(combat)} emporte {pris} crédits de marchandises.")
    elif combat.fin == "perdu":
        if getattr(combat, "_degats_directs", False):
            lignes.append("Le vaisseau reste dans son état réel. Il faut réparer ou obtenir une assistance.")
        else:
            retard += JOURS_REMORQUAGE
            lignes.append(f"Le vaisseau dérive jusqu'à l'arrivée d'un remorqueur : {JOURS_REMORQUAGE} jours perdus.")
            for _, t in v.tuiles():
                if t["type"] in ("reacteur", "reacteur_fission", "pilotage"):
                    t["etat"] = max(t["etat"], 300)
    lignes += _tirs_fratricides(c, combat)
    solder(c, combat)
    if retard and c.mission:
        DT.retarder(c, retard)
    c.noter(f"Combat contre un {_nom(combat)} : {ISSUES[combat.fin]}. "
            + (f"{combat.impacts} impacts" if combat.impacts else "Aucun impact") + (f", {len(morts)} mort(s)." if morts else "."))
    if "missiles" in (getattr(combat, "stocks", None) or {}):
        if getattr(combat, "_munitions_canoniques", False):
            MU.constater(c)
            combat._stocks_reels()
        else:  # lecteur historique abstrait : pas encore un magasin partagé
            c.vie["munitions"] = {"missiles": int(combat.stocks["missiles"]), "antimissiles": int(combat.stocks.get("antimissiles", 0)),
                                  "soute": dict(getattr(combat, "soute", {}) or {}), "leurres": int(combat.stocks.get("leurres", 0))}
        apres_combat(c.vie.get("quarts", {}).get("armement", {}), c.vie["munitions"]["soute"])
    if getattr(c, "bord3d", None) is not None:
        # Les tuiles ont changé. On reporte leurs états, sans reconstruire le vol.
        B3.projeter_degats(c)
        B3.regime_poussee(c, 1.0)
    return lignes or ["Aucun dégât."]


def _tirs_fratricides(c, combat):
    """L'escorte perdue, et ce que nos propres armes ont touché sans que ce soit un ennemi : cela se saura, tout le monde regardait.
    Une erreur se plaide. Avoir tiré en sachant sur qui, beaucoup moins, et celui à qui il appartient ne l'oublie pas."""
    if getattr(combat, "a_l_aveugle", False):
        c.decouvrir("contact_inconnu")
    lignes = [f"Un {a.gabarit['nom']} de votre escorte ne rentrera pas." for a in getattr(combat, "pertes_amies", ())]
    offenses = getattr(combat, "offenses", ())
    for a in dict.fromkeys((*getattr(combat, "bavures", ()), *offenses)):
        ami, detruit, voulu = a.origine == "nous", a.fin == "detruit", a in offenses
        qui = f"un {a.gabarit['nom']} de l'escorte" if ami else f"un {a.gabarit['nom']} qui passait"
        proprio = c.societe.get("coques", {}).get(a.gabarit.get("coque"), {}).get("proprio")
        gravite = ((75 if ami else 70) if detruit else (30 if ami else 35)) + 25 * voulu
        FA.commettre(c, "tir_ami" if ami else "tir_neutre", gravite, ("délibérément " if voulu else "") + f"tiré sur {qui}" + (", et l'avoir détruit" if detruit else ""), envers=proprio, preuve=95 if voulu else 80)
        if proprio in c.societe["orgs"]:
            T.lier(c, proprio, -gravite)
        lignes.append((f"Vous avez fait tirer sur {qui}, en sachant qui il était" if voulu else f"Nos armes ont touché {qui}") + (". Il n'y a pas de survivant." if detruit else ". Il a tout enregistré."))
    return lignes


def _protege(c):
    """Vrai si l'on porte quelqu'un, et non un pli."""
    return bool(c.mission) and c.mission["contenu"].get("type") == "personnalite"


def aborder(c, but, force):
    """Un abordage du vaisseau tel qu'il est."""
    return Abordage(c.exporter(avec_activite=False), but, force, f"{c.graine}|{c.jour}", equiper(c.exporter(avec_activite=False))[1]["cyber"], but != "prendre" and _protege(c))


def _place_forte(c):
    """La station du monde où cette mission s'arrête, avec ce qui la défend. None pour un lieu d'histoire, et pour l'ONU, qui n'envoie que là où l'on peut réussir."""
    m = c.mission["contenu"]
    id_, client = (m.get("etape") or {}).get("id"), c.societe["orgs"].get(m.get("client"), {})
    if id_ not in c.societe["habitats"] or not client or O.org(c.societe, m["client"]).genre == "onu":
        return None
    return {**HAB.defense(c.societe, id_), "id": id_, "pertes": {}}


def assaillir(c, choix, lire, ecrire, *, negociation=None):
    """Une étape de guerre ou d'otages : parler, approcher, entrer. Écrit c.mission["assaut"] et c.mission["civils"]."""
    e = c.etape()
    if negociation is None:
        force, otages, graine = max(0, min(3, e.get("force", 0))), bool(e.get("otages")), f"{c.graine}|{c.jour}"
        ecrire(f"{choix['texte']}." + (f" Cible : {e['cible']}." if isinstance(e.get("cible"), str) else ""))
    else:
        force, otages, graine = negociation.force, negociation.otages, negociation.graine

    def combattre():
        combat = engager(c, "drones", lire, renfort=force // 2, armes=armement(graine))
        ecrire(f"Ils portent {ARMEMENTS[combat.armes]['texte']}.")
        _livrer(c, combat, lire, ecrire)
        return combat, c.exporter(avec_activite=False)
    place = None if otages else _place_forte(c)
    donnees = c.exporter(avec_activite=False)
    fin, civils, impacts, a, drones = mener(donnees, equiper(donnees)[1], force, graine, otages, combattre,
                                          lire, ecrire, place, negociation=negociation)
    if place and fin != "rendue":
        pris = fin == "prise"
        HAB.endommager(c.societe, c.monde, place["id"], place["pertes"], 15 if pris else 5, civils, place["drones"] // (1 if pris else 2), place["automates"] // 2 * pris, place["garnison"] // 2 * pris, c.mission["contenu"].get("client"))
    c.decouvrir("attaque")
    lignes = _frapper(c, graine + "|batteries", impacts) + _drones_perdus(c, drones)
    morts = []
    if a:
        morts, blesses = _soigner(c, {n: (ECHELLE - q["sante"], q["sante"] == 0) for n, q in a.gens.items()}, _cle_scene(c, a, "assaut"))
        lignes += blesses + _apres(c, a)
    for q in c.equipage.values():
        q["confiance"] = clamp(q["confiance"] - 60 * len(morts))
    if civils:
        lignes.insert(0, f"{'Otages' if otages else 'Civils'} morts : {civils}.")
    c.mission.update(assaut=fin, civils=civils)
    fins = {"prise": "place prise", "rendue": "la place se rend", "repoussee": "assaut repoussé", "abandonnee": "repli"}
    c.noter(f"Assaut : {fins[fin]}." + (f" {len(morts)} mort(s) des nôtres." if morts else "") + (f" {civils} mort(s) parmi {'les otages' if otages else 'les civils'}." if civils else ""))
    ecrire("\nCE QUI RESTE\n  " + "\n  ".join(lignes or ["Tout le monde est rentré."]) + "\n")
    conclure_assaut(choix, fin, civils)
    if "client" not in c.mission["contenu"]:
        choix["effets"].pop("contact")


def _apres(c, a):
    """Ce qu'un combat à bord laisse à ceux qui en reviennent, et ce qu'il coûte aux armureries."""
    c.vie["fatigue"] = min(100, c.vie["fatigue"] + a.pas)
    for e in a.equipes.values():
        for nom in e["gens"]:
            if nom in c.equipage:
                q = c.equipage[nom]
                q["feu"] = q.get("feu", 0) + 1
                if q["specialite"] == "combat":
                    q["competence"] = max(q["competence"], min(900, q["competence"] + 15))
    perdus = 2 * a.dotation["robots"] - a.materiel["eclaireurs"] - sum(len(e["robots"]) for e in a.equipes.values()) if a.equipes else 0
    if not perdus:
        return []
    ligne = f"Robots perdus : {perdus}. Réparer les armureries les remplace."
    for _, t in c.vaisseau.tuiles():
        if t["type"] == "armurerie" and t["etat"] >= ROBOT // 2 and perdus > 0:
            n = min(perdus, 2 * PAR_ARMURERIE)
            t["etat"], perdus = clamp(t["etat"] - n * ROBOT // 2), perdus - n
    return [ligne]


def appliquer_abordage(c, a):
    """Écrit les conséquences d'un abordage terminé. Renvoie le compte rendu."""
    lignes, avant = [], _fuites(c)
    c.decouvrir("attaque")
    morts, blesses = _soigner(c, {n: (ECHELLE - q["sante"], q["sante"] == 0) for n, q in a.gens.items()}, _cle_scene(c, a, "abordage"))
    if a.ouvertes:
        lignes.append(f"Portes découpées : {len(a.ouvertes)}.")
    for case in [*a.ouvertes, *(k for k, _ in a.percees)]:
        c.vaisseau.cases[case]["structure"]["etat"] = 0
    if _fuites(c) > avant:
        lignes.append(f"La coque est percée. Colmater coûte {JOURS_BRECHE} jours.")
        if c.mission:
            DT.retarder(c, JOURS_BRECHE)
    lignes += _apres(c, a)
    perdu = a.fin in ("pris", "reddition")
    if a.but == "prendre" and perdu:
        pris = c.credits // 2
        c.credits -= pris
        lignes.append(f"La soute est vidée : {pris} crédits de marchandises.")
    for q in c.equipage.values():
        q["confiance"] = clamp(q["confiance"] - 60 * len(morts) + (0 if perdu else 20))
    if a.but != "prendre" and c.mission:
        c.mission["depeche"] = a.sort
        garant = c.mission["contenu"].get("garant")
        # Un garant qui n'est ni le capitaine ni de l'équipage est un passager : il ne se bat pas, il reste auprès du pli.
        if garant and garant != c.capitaine["nom"] and garant not in a.gens and garant not in c.equipage and a.fin == "pris" and a.sort != "changee" and a._de("garant") < 333:
            c.mission["garant_mort"] = True
            lignes.append(f"{garant} est mort·e en refusant de lâcher prise.")
    fins = {"repousse": "repoussé", "retrait": "les assaillants manquent de temps", "brulee": "dépêche brûlée par le bord", "reddition": "vous cessez le combat"}
    c.noter(f"Abordage : {fins.get(a.fin, BUTS[a.but]['fin'])}" + ("" if a.fin == "pris" else ".") + (f" {len(morts)} mort(s)." if morts else ""))
    if getattr(c, "bord3d", None) is not None:
        B3.projeter_degats(c)
    return lignes + blesses or ["Aucun dégât."]


def _livrer_abordage(c, but, force, lire, ecrire):
    a = aborder(c, but, force)
    jouer_abordage(a, lire, ecrire, quittable=False)
    ecrire("\nCE QUI RESTE\n  " + "\n  ".join(appliquer_abordage(c, a)) + "\n")
    return a


def scene(c, choix, lire, ecrire):
    """Une étape de dépêche : l'interception, puis l'abordage si le vaisseau ne peut plus fuir. Écrit c.mission["depeche"]."""
    e = c.etape()
    but, force = e.get("but", "voler"), max(0, min(3, e.get("force", 0)))
    qui = f", pour le compte de {e['opposant']}" if isinstance(e.get("opposant"), str) else ""
    gagne = True
    if choix["combat"] == "interception":
        lui = vis_a_vis(c, choix, INTERCEPTEUR, force)
        autres = suite(c, lui, force // 2)
        combat = engager(c, lui, lire, renfort=force // 2 - len(autres), autres=autres, allies=notre_escorte(c))
        ecrire(f"{choix['texte']}. Un {combat.lui['nom']}, sans équipage, vous attend sur votre route{qui}. Il sait ce que vous portez, et il veut {BUTS[but]['nom'].replace('la dépêche', 'la personne protégée') if _protege(c) else BUTS[but]['nom']}.\n"
               "Tenez jusqu'à ce que les trajectoires s'écartent. Un vaisseau désemparé sera abordé.")
        _livrer(c, combat, lire, ecrire)
        c.mission["depeche"] = "intacte"
        if combat.fin == "reddition":
            c.mission["depeche"], gagne = BUTS[but]["sort"], False
        elif combat.fin == "perdu":
            ecrire("Le vaisseau ne répond plus. Quelque chose s'amarre.")
            gagne = _livrer_abordage(c, but, force, lire, ecrire).fin in ("repousse", "retrait")
    else:
        ecrire(f"{choix['texte']}. Des automates s'amarrent{qui}.")
        gagne = _livrer_abordage(c, but, force, lire, ecrire).fin in ("repousse", "retrait")
    conclure_scene(choix, c.mission["depeche"], gagne, _protege(c))
    if "client" not in c.mission["contenu"]:
        choix["effets"].pop("contact")


def objectif(c, ligne):
    """Le choix de mission que cette commande retient, s'il ouvre un combat et reste possible."""
    if not (c.mission and c.etape() is not None and ligne.strip().isdecimal()):
        return None
    options, n = c.choix(), int(ligne)
    choix, obstacle = options[n - 1] if 1 <= n <= len(options) else (None, None)
    return choix if choix and not obstacle and choix.get("combat") in (*OBJECTIFS, *SCENES) else None


def _livrer(c, combat, lire, ecrire, suite=None):
    if suite is not None and hasattr(lire, "suspendre"):
        lire.suspendre(combat, suite)
        return False
    if hasattr(lire, "bataille"):
        lire.bataille(combat)
    else:
        jouer_combat(combat, lire, ecrire, quittable=False)
    ecrire("\nCE QUI RESTE\n  " + "\n  ".join(appliquer(c, combat)) + "\n")
    return True


def _nom(combat):
    """Celui d'en face, tel que le bord peut l'appeler."""
    return combat.lui["nom"] if not hasattr(combat, "batiments") or combat._reconnu(combat._a) else "vaisseau inconnu"


def _nommer(c, combat, la):
    """Sa coque a-t-elle été vue d'assez près pour que l'on sache qui c'était ? Ses raisons, seulement si elles sont publiques."""
    if _nom(combat) == "vaisseau inconnu" and hasattr(combat, "batiments"):
        return c.noter("Nous ne savons toujours pas qui nous a attaqués, ni pourquoi.")
    q = c.societe["coques"][la["coque"]]
    ID.apprendre(c, {**q, "coque": q["id"], "genre": q["metier"]},
                  fondement="reconnaissance rapprochée", source="officiers du bord")
    c.noter(f"Nos officiers ont reconnu la coque de celui qui nous a attaqués : {q['nom']}, {O.org(c.societe, q['proprio']).nom}. Nous ne savons pas pourquoi il s'en est pris à nous.")


def rencontrer(c, adversaire, lire=input, ecrire=print, avec=None):
    """Un combat en route, et ce qu'il laisse. adversaire : ce qu'a écrit chantier/approches.py, {coque, autres, surprise, geometrie}. Ils étaient déjà là, et viennent
    d'un endroit précis. Pour une scène d'essai seulement, « corsaire » ou « chasseur » : le registre en désigne un.
    avec : {"allies": …, "neutres": …}, ceux qui sont là aussi, voir engager ; "su" : ce que l'on sait de lui dans une scène d'essai, voir batiments.SU."""
    avec, vu = dict(avec or {}), True
    if isinstance(adversaire, dict):
        lui, autres = montrer(c, adversaire["coque"]), [montrer(c, k) for k in adversaire["autres"]]
        avec["geometrie"], vu = adversaire["geometrie"], not adversaire["surprise"]
        if not adversaire["connu"]:            # un écho : ni son nom, ni son métier ne sont écrits dessus
            lui, *autres = [inconnu(x, "poursuivant") for x in (lui, *autres)]
            if not hasattr(lire, "bataille"):  # par tableaux, on n'étudie pas une coque : elle reste sans nom jusqu'au bout
                lui = {**lui, "nom": "vaisseau inconnu", "texte": SANS_NOM}
    else:
        lui, autres = inconnu(face_a(c, adversaire), avec.pop("su", None)), []
    lui = gabarit(lui)
    nom, texte = ("vaisseau inconnu", SANS_NOM) if lui["su"] == "poursuivant" else (lui["nom"], lui["texte"])
    if not hasattr(lire, "bataille"):
        ecrire(f"En route, un vaisseau coupe votre trajectoire : un {nom}, {texte}." if vu else f"Un {nom} tire sur vous. Personne ne l'avait vu venir : {texte}.")
    if autres and not hasattr(lire, "bataille"):
        ecrire("Il n'est pas seul : " + ("un autre le suit de près." if len(autres) == 1 else f"{len(autres)} autres le suivent de près."))
    if escorte := notre_escorte(c):
        avec["allies"] = (*avec.get("allies", ()), *escorte)
    if avec.get("allies"):
        ecrire(_presenter(avec["allies"]))
    if convoi := notre_convoi(c):
        avec["cargos"] = convoi
    if hasattr(lire, "bataille") and isinstance(adversaire, dict):
        avec.setdefault("neutres", passants(c, {adversaire["coque"], *adversaire["autres"]}))
    if vu and isinstance(adversaire, dict):
        ecrire("Pourquoi nous ? Personne ne le sait.")
    combat = engager(c, lui, lire, autres=autres, surprise=not vu, **avec)
    if not _livrer(c, combat, lire, ecrire, {"type": "rencontre", "adversaire": adversaire, "lui": lui}):
        return
    _suite_rencontre(c, combat, adversaire, ecrire)


def _suite_rencontre(c, combat, adversaire, ecrire):
    """Restitue la rencontre. Un abordage requiert une approche et un accès effectifs."""
    if isinstance(adversaire, dict) and not adversaire["connu"] and combat.fin != "perdu":
        _nommer(c, combat, adversaire)


def ouvrir_le_feu(c, id_, lire=input, ecrire=print):
    """Nous tirons les premiers, sur n'importe qui d'assez proche : un ennemi, un passant, l'un des nôtres. Le moteur est le même ; ce qui change, c'est ce qui suit."""
    n, x = AL.cible(c, id_)
    q, ami, connu = c.societe["coques"][n["coque"]], x["avis"] == "ami", x["avis"] != "inconnu" and x["avis"] != "poursuivant"
    ennemi = A.hostile(c, q)
    defend, avec, refuse = AL.camps(c, n)
    lui, *autres = [inconnu(montrer(c, k["id"]), "reconnu" if connu else "designe") for k in (q, *defend)]
    allies = tuple(g for g in notre_escorte(c) if g["coque"] in {k["id"] for k in avec})
    # Avant de rompre une escorte : l'état réel du voyage, pas un gabarit.
    from .ancrage import capturer
    cargos = notre_convoi(c)
    ancrage = capturer(c, n) if hasattr(lire, "bataille") else None
    # Capturer aussi les compagnons avant de rompre une formation.
    if ancrage:
        ancrage["compagnons"] = [capturer(c, v) for v in c.societe.get("navires", ())
                                  if v.get("coque") in {g["coque"] for g in (*autres, *allies, *cargos) if isinstance(g, dict) and "coque" in g}]
    for k in (*([q] if ami else ()), *defend, *refuse):
        EC.quitter(c, k["id"])
    ecrire(f"Vous ouvrez le feu sur {x['nom']}, à {x['distance']:_} km.".replace("_", " ")
           + (f" Prennent sa défense : {', '.join(k['nom'] for k in defend)}." if defend else "") + (f"\n{_presenter(allies)}" if allies else "") + (f"\nRefusent de tirer, et nous quittent : {', '.join(k['nom'] for k in refuse)}." if refuse else ""))
    combat = engager(c, lui, lire, autres=autres, allies=allies, cargos=notre_convoi(c), geometrie={"distance": max(0.0, x["distance"]), "vitesse": max(0.0, x["vitesse"]), "ancrage": ancrage})
    if not _livrer(c, combat, lire, ecrire, {"type": "attaque", "coque": q["id"], "contact": x, "ami": ami, "connu": connu, "ennemi": ennemi}):
        return
    _suite_attaque(c, q["id"], x, ami, connu, ennemi)


def _suite_attaque(c, coque, x, ami, connu, ennemi):
    q = c.societe["coques"][coque]
    if (AP.poursuite(c) or {}).get("coque") == q["id"]:
        c.vie.pop("poursuite")                   # c'est réglé, d'une façon ou d'une autre
    if ennemi:
        return c.noter(f"Nous avons ouvert le feu les premiers sur {x['nom']}, qui nous est hostile.")
    detruit = bool(q.get("fin"))
    qui = f"{x['genre']} {x['nom']}" + (", qui voyageait avec nous" if ami else "") if connu else "un vaisseau dont nous ne savions rien"
    gravite = (100 if ami else 95) if detruit else (55 if ami else 60)
    FA.commettre(c, "tir_ami" if ami else "tir_neutre", gravite, f"ouvert le feu sur {qui}" + (", et l'avoir détruit" if detruit else ""), envers=q["proprio"], preuve=70 if detruit else 95)
    if q["proprio"] in c.societe["orgs"]:
        T.lier(c, q["proprio"], -gravite)
    c.noter(f"Nous avons ouvert le feu sur {qui}." + (" Il n'y a pas de survivant." if detruit else " Il a tout enregistré."))


def _presenter(allies):
    noms = [a["nom"] for a in map(gabarit, allies)]
    return "À nos côtés : " + ", ".join(noms) + "."


def reprendre_assaut(c, choix, negociation, lire, ecrire):
    """Donne suite à une réponse explicite, au même choix déjà commencé."""
    numero = next(i for i, (x, _) in enumerate(c.choix(), 1) if x is choix)
    assaillir(c, choix, lire, ecrire, negociation=negociation)
    c, texte, _ = executer(c, str(numero))
    ecrire(texte)
    return c


def tour(c, ligne, lire=input, ecrire=print, *, propager_refus_choix=False):
    """Une commande de la carrière, avec le combat que provoque un départ ou un choix de mission."""
    if ligne.split()[:1] == ["manoeuvres"]:
        if len(ligne.split()) > 1:
            Q.activer(c)
            EX.mener(c, ligne.split()[1], lire, ecrire)
        else:
            ecrire(EX.AIDE)
        return c, True
    if ligne.split()[:1] == ["attaquer"]:
        if len(ligne.split()) > 1:
            ouvrir_le_feu(c, " ".join(ligne.split()[1:]), lire, ecrire)
        else:
            ecrire(AL.AIDE)
        return c, True
    choix = objectif(c, ligne)
    if choix and choix["combat"] == "assaut":
        assaillir(c, choix, lire, ecrire)
    elif choix and choix["combat"] in SCENES:
        scene(c, choix, lire, ecrire)
    elif choix:
        m, but = c.mission["contenu"], OBJECTIFS[choix["combat"]]
        tempsreel = hasattr(lire, "bataille")
        force = c.etape().get("force", renfort(m))
        EC.partir(c)
        allies = notre_escorte(c)
        lui = vis_a_vis(c, choix, but["adversaire"], force)
        if tempsreel:
            force //= 2        # le vaisseau lui-même est déjà choisi selon la force, et à la vitesse des vrais missiles un groupe est bien plus dur à défaire
        autres = suite(c, lui, force)
        options = {**but["options"], **({"cargos": notre_convoi(c)} if m.get("type") == "convoi" and "cargos" in but["options"] else {})}
        neutres = passants(c, {lui["coque"], *(x["coque"] for x in autres)} if isinstance(lui, dict) else ()) if tempsreel else ()
        combat = engager(c, lui, lire, renfort=force - len(autres), autres=autres, allies=allies, neutres=neutres, **options)
        ecrire(f"{choix['texte']}. Face à vous, un {combat.lui['nom']}, {combat.lui['texte']}.\n{but['but']}"
               + (f"\nSous votre garde : {', '.join(x['nom'] for x in options['cargos'])}." if isinstance(options.get("cargos"), tuple) and options["cargos"] else "")
               + (f"\n{_presenter(allies)}" if allies else "")
               + ((" Ouvrez une liaison pour partager ce que l'on voit, si vous voulez bien que l'on vous entende." if tempsreel else " Ils en occupent une partie. Le reste est pour vous.") if allies else "")
               + ("\nUn écho que personne n'attendait passe entre vous." if getattr(combat, "a_l_aveugle", False) else ""))
        if not _livrer(c, combat, lire, ecrire, {"type": "objectif", "ligne": ligne, "mission": m["id"], "etape": c.mission["etape"], "choix": next(i for i, x in enumerate(c.etape()["choix"]) if x is choix), "texte": choix["texte"]}):
            return c, True
        conclure(choix, combat, m["niveau"])
    c, texte, continuer = executer(c, ligne, propager_refus_choix=propager_refus_choix)
    if "quarts" not in c.vie and (la := c.vie.pop("rencontre", None)):     # au jour le jour, c'est jeu.py qui l'annonce
        rencontrer(c, la, lire, ecrire)
    ecrire(texte)
    return c, continuer


def jouer(c, lire=input, ecrire=print):
    """Ouvre le terminal de carrière sur l'état fourni."""
    from .jeu import Jeu
    from .terminal import jouer as jouer_terminal

    return jouer_terminal(Jeu(carriere=c), lire, ecrire)
