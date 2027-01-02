"""La vie à bord pendant les voyages : ce qu'il y a à faire chaque jour, et ce qui arrive quand on ne le fait pas.

Chaque tâche demande des heures selon le vaisseau et l'équipage. Les spécialistes
passent d'abord, les autres aident ensuite. Une tâche négligée prend du retard,
puis abîme quelque chose de réel. Travailler ensemble rapproche, ou use.
"""

from . import detours as DT
from . import contenu as C
from . import gravite as G
from . import infirmerie as INF
from . import personnel as P
from . import personnes as PE
from . import pesanteur as PS
from .histoire import tirage

# service : la spécialité qui s'en charge. base, tuile, personne : heures par jour.
# quand : (tuiles nécessaires, équipage minimal). Une tâche apparaît le jour où elle a un sens.
# suite : ce que coûte la négligence, et ce qu'on en lit au journal.
def _t(nom, service, suite, texte, geste, base=0.0, tuile=0.0, personne=0.0, quand=((), 0)):
    return {"nom": nom, "service": service, "suite": suite, "texte": texte, "geste": geste, "base": base * 1.2, "tuile": tuile * 1.2,
            "personne": personne * 2.5, "quand": quand}  # réglé pour qu'un rythme normal suffise tout juste au départ


TACHES = {
    # Machines
    "reacteur": _t("Conduite du réacteur", "machines", ("use", "reacteur"), "Une buse du réacteur se fendille.", "écouter le réacteur, la main sur la cloison", tuile=2, quand=(("reacteur", "reacteur_fission"), 0)),
    "moteurs": _t("Réglage des moteurs", "machines", ("use", "moteur"), "Un moteur vibre, puis se dérègle.", "aligner une tuyère au dixième de millimètre", tuile=0.8, quand=(("moteur", "moteur_plasma", "moteur_ionique", "moteur_magnetoplasma"), 0)),
    "radiateurs": _t("Purge des radiateurs", "machines", ("use", "radiateur"), "Un radiateur se bouche.", "purger les radiateurs un par un", tuile=0.5, quand=(("radiateur",), 0)),
    "recycleurs": _t("Filtres à air", "machines", ("use", "recycleur"), "Un recycleur s'encrasse. L'air sent le métal.", "changer un filtre et regarder l'ancien", tuile=1.5, quand=(("recycleur",), 0)),
    "eau": _t("Recyclage de l'eau", "machines", ("malade", 4), "L'eau a mauvais goût, puis rend malade.", "goûter l'eau et noter une remarque", base=1, personne=0.08),
    "coque": _t("Ronde de coque", "machines", ("use", "coque"), "Une soudure de coque cède un peu.", "taper la coque et écouter la réponse", tuile=0.02, quand=(("coque",), 0)),
    "etancheite": _t("Joints des portes et du sas", "machines", ("use", "porte"), "Une porte étanche ne ferme plus tout à fait.", "graisser les joints des portes", tuile=0.2, quand=(("porte", "sas"), 0)),
    "ergols": _t("Contrôle des ergols", "machines", ("jours", 1), "Une fuite d'ergols oblige à ménager les moteurs.", "relever la pression des réservoirs", tuile=0.4, quand=(("reservoir", "reservoir_gaz", "reservoir_liquide"), 0)),
    "pieces": _t("Fabrication de pièces", "machines", ("credits", 150), "Il manque une pièce banale ; on la paiera cher.", "tourner une pièce à l'atelier", tuile=1.5, quand=(("atelier",), 0)),
    "automates": _t("Contrôle des automates", "machines", ("use", "automate"), "Un automate prend une habitude étrange.", "relire les décisions des automates", tuile=1, quand=(("automate",), 0)),
    "drones": _t("Entretien des drones", "machines", ("use", "hangar"), "Un drone rentre mal et abîme son berceau.", "réparer un drone que quelqu'un a baptisé", tuile=2, quand=(("hangar",), 0)),
    "navette": _t("Préparation de la navette", "machines", ("use", "navette"), "La navette refuse de démarrer.", "répéter la liste de départ de la navette", tuile=2, quand=(("navette",), 0)),
    # Navigation
    "pilotage": _t("Quart de passerelle", "navigation", ("jours", 1), "Une dérive passe inaperçue pendant un quart.", "tenir le quart de nuit devant les étoiles", base=5),
    "trajectoire": _t("Calcul de route", "navigation", ("jours", 1), "La correction de route arrive trop tard.", "refaire à la main le calcul de la machine", base=1),
    "capteurs": _t("Calage des capteurs", "navigation", ("use", "capteur"), "Un capteur ment d'un degré.", "caler un capteur sur Sirius", tuile=0.6, quand=(("capteur",), 0)),
    # Transmissions
    "radio": _t("Veille radio", "transmissions", ("rel", 1), "Un appel de l'ONU reste sans réponse.", "écouter le bruit du ciel entre deux messages", base=2.5),
    "archive": _t("Contrôle des sceaux", "transmissions", ("rel", 1), "Un sceau n'a pas été contrôlé. L'ONU le remarque.", "vérifier chaque sceau à la loupe", tuile=0.8, quand=(("archive",), 0)),
    # Médecine
    "visites": _t("Visites médicales", "medecine", ("malade", 6), "Une fièvre aurait pu être vue plus tôt.", "demander comment on dort", base=0.5, personne=0.08),
    "exercice": _t("Exercice physique", "medecine", ("fatigue", 8), "Les muscles fondent et les dos se plaignent.", "travailler contre résistance, le harnais fixé au pont", personne=0.12),
    "pharmacie": _t("Tenue de l'infirmerie", "medecine", ("malade", 3), "Un médicament est périmé.", "ranger la pharmacie par ordre d'urgence", tuile=0.5, quand=(("medical",), 0)),
    # Intendance
    "cuisine": _t("Cuisine", "intendance", ("moral", 6), "Trois jours de rations froides.", "tenter une sauce avec ce qui reste", base=0.5, personne=0.25),
    "menage": _t("Nettoyage", "intendance", ("moral", 4), "Les communs deviennent sales, et l'on s'accuse.", "chasser la poussière qui flotte", personne=0.12),
    "inventaire": _t("Inventaire", "intendance", ("vivres", 100), "Des vivres se sont perdus dans les comptes.", "compter les caisses à voix haute", base=0.6, personne=0.01),
    "veillee": _t("Veillée", "intendance", ("moral", 6), "Plus personne ne mange ensemble.", "préparer une histoire pour la veillée", base=0.3, personne=0.03),
    "cultures": _t("Cultures", "intendance", ("use", "serre"), "Une rangée de plants meurt.", "tailler les tomates", tuile=1.5, quand=(("serre",), 0)),
    "semences": _t("Banque de semences", "intendance", ("moral", 4), "Une variété emportée de la Terre est perdue.", "trier les graines dans des enveloppes", base=2, quand=(("serre",), 30)),
    "ecole": _t("École de bord", "intendance", ("moral", 4), "L'école ferme faute de volontaires.", "corriger des dictées", personne=0.02, quand=((), 80)),
    # Sécurité et armement
    "rondes": _t("Rondes", "securite", ("credits", 100), "Une cargaison est ouverte sans que l'on sache par qui.", "faire la ronde sans lampe, pour s'habituer", base=1.2),
    "alertes": _t("Exercices d'alerte", "securite", ("moral", 4), "Une fausse alerte tourne à la bousculade.", "enfiler un scaphandre en moins d'une minute", base=0.5, personne=0.03),
    "abordage": _t("Entraînement à l'abordage", "securite", ("fatigue", 5), "Les gestes de l'abordage se perdent.", "franchir un sas dans le noir", personne=0.04, quand=((), 20)),
    "armes": _t("Entretien des armes", "armement", ("use", "arme"), "Une arme s'enraye au test.", "démonter une culasse les yeux fermés", tuile=1.5, quand=(("antimissile", "arme", "lance_missiles", "affut_missiles"), 0)),
    "tir": _t("Simulation de tir", "armement", ("fatigue", 5), "L'équipe de tir perd ses réflexes.", "battre le record du simulateur", base=1.5, quand=(("antimissile", "arme", "lance_missiles", "affut_missiles"), 20)),
    # Science, réseaux, et tous
    "mesures": _t("Relevés scientifiques", "science", ("credits", 100), "Des mesures promises à une université manquent.", "attendre un éclair de rayon cosmique", base=1.5, quand=(("capteur",), 15)),
    "reseaux": _t("Audit des réseaux", "piratage", ("jours", 1), "Un programme inconnu occupait un coin de la mémoire.", "lire des lignes de code comme un journal intime", base=1.5, quand=((), 12)),
    "leurres": _t("Leurres et pièges", "piratage", ("use", "baie_intrusion"), "Un leurre se retourne contre la baie.", "construire un faux vaisseau dans la machine", tuile=2.5, quand=(("baie_intrusion",), 0)),
    "formation": _t("Formation", None, None, "", "montrer un geste, puis laisser faire", base=0.5, personne=0.08),
}
CHEFS = {"machines": "machines", "navigation": "navigation", "medecine": "medecin", "transmissions": "transmissions", "intendance": "intendance",
         "securite": "securite", "science": "science", "armement": "armement", "piratage": "hacker"}
PRIORITES = {"arret": 0, "basse": 1, "normale": 2, "haute": 3}
RYTHMES = {"calme": 6, "normal": 8, "force": 10}   # heures de service par jour
ALERTE = 50      # retard à partir duquel la négligence se paie
SERIES = (30, 100, 300)
AMIS, FACHES = 40, -25


def nouvelle():
    return {"retards": {}, "series": {}, "priorites": {}, "rythme": "normal", "fatigue": 20, "quart": None, "liens": {}, "affaires": []}


# Une tournée ne double pas quand la coque double : on a déjà les outils en main et le chemin est le même.
TOURNEE, SUITE = {"coque": 50, "pieces": 1, "recycleurs": 1, "capteurs": 1, "pharmacie": 1, "radiateurs": 4, "reacteur": 1}, 0.2   # au-delà de tant de tuiles (6 pour les autres tâches), chacune ne compte plus que pour un cinquième

A_QUAI = {"armes": 1.4, "drones": 1}   # une tourelle, un bloc de tubes et un hangar se révisent à l'escale : en route, on ne fait que les surveiller


def _tournee(tache, n):
    if tache in A_QUAI:
        n = min(n, max(0.1, n - A_QUAI[tache]))
    seuil = TOURNEE.get(tache, 6)
    return n if n <= seuil else seuil + SUITE * (n - seuil)


def besoins(c):
    """{tâche: heures par jour} pour ce vaisseau et cet équipage."""
    n, compte, savoir = c.personnes(), {}, PE.savoirs(c)
    for _, t in c.vaisseau.tuiles():
        compte[t["type"]] = compte.get(t["type"], 0) + 1
    b = {}
    for k, t in TACHES.items():
        tuiles, effectif = t["quand"]
        presentes = _tournee(k, sum(compte.get(x, 0) * C.TUILES[x].get("entretien", 1) * (c.vaisseau.facteur(x, "rayonnement") if k == "reacteur" else 1) for x in tuiles))   # une batterie de réservoirs se relève d'un coup ; un générateur qui irradie peu se visite sans attendre
        if n >= effectif and (presentes or not tuiles):
            b[k] = (t["base"] + t["tuile"] * presentes + t["personne"] * n) * PE.facilite(savoir, k) * (max(0.4, 1 + c.effet("entretien")) if t["service"] == "machines" else 1)
    G.ajuster_taches(c, b)
    prise = PS.tenir(c)
    if prise < 1:
        b = {k: n / prise for k, n in b.items()}
    return b


def priorite(c, k):
    p = c.vie["priorites"]
    return PRIORITES[p.get(k) or p.get(TACHES[k]["service"]) or "normale"]


def facteur_fatigue(c):
    """Effet de la fatigue du bord sur le travail, pour tous les services."""
    f = c.vie["fatigue"]
    return 1.1 if f < 10 else 1 - max(0, f - 30) / 200


def rendements(c):
    """{nom: (service, heures utiles pour une heure passée)}, selon la compétence, la confiance et la fatigue."""
    from . import service as SE  # il a besoin de ce fichier
    base = facteur_fatigue(c) * c.encadrement()[2]
    from . import commandement as COM  # il a besoin d'une partie de ce fichier
    r, relais = {}, {}
    for nom, p in c.equipage.items():
        if not INF.malade(c, nom):
            s = SE.service_de(c, nom)
            if s not in relais:
                relais[s] = COM.efficacite(c, s)
            r[nom] = s, base * (0.5 + p["competence"] / 2000) * (0.6 + 0.8 * p["confiance"] / 1000) * P.rendement(p) * PE.ardeur(p) * relais[s] * (1 if s == p["specialite"] else 0.6)
    return r


def _heures(c):
    """Heures utiles par service, aujourd'hui."""
    from . import service as SE
    h = {}
    for nom, (s, r) in rendements(c).items():
        h[s] = h.get(s, 0) + r * SE.heures(c, nom)
    return h


def couverture(c):
    """{tâche: (heures demandées, heures faites)}. Un officier en poste traite d'abord les retards de son service."""
    b = besoins(c)
    if "quarts" in c.vie:  # le temps continu compte ce qui a vraiment été fait, voir quarts.py
        faits = c.vie["quarts"]["faits"]
        return {k: (b[k], min(b[k], faits.get(k, 0))) for k in b}
    h = _heures(c)
    rang = {k: i for i, k in enumerate(TACHES)}

    def ordre(k):
        chef = c.postes.get(CHEFS.get(TACHES[k]["service"], ""))
        return -priorite(c, k), -c.vie["retards"].get(k, 0) if chef else 0, rang[k]

    actives = sorted((k for k in b if priorite(c, k)), key=ordre)
    fait = dict.fromkeys(b, 0.0)
    if c.vie["quart"] in fait:
        fait[c.vie["quart"]] = min(b[c.vie["quart"]], P.quart(c))  # le capitaine y prend sa part
    for k in actives:
        s = TACHES[k]["service"]
        if s in h:
            n = min(h[s], b[k] - fait[k])
            h[s] -= n
            fait[k] += n
    reste = sum(h.values()) * 0.6  # hors de sa spécialité, on aide moins bien
    for k in sorted(actives, key=lambda k: (-priorite(c, k), -c.vie["retards"].get(k, 0), rang[k])):
        n = min(reste, b[k] - fait[k])
        reste -= n
        fait[k] += n
    return {k: (b[k], fait[k]) for k in b}


def travail_effectif(c):
    """Part du travail prévu encore réalisable après les avaries."""
    travail = couverture(c)
    G.limiter_travail(c, travail)
    return travail


def journee(c):
    """Un jour de voyage."""
    v = c.vie
    repos = round(20 * (1 + c.effet("fatigue"))) + G.surcroit_fatigue(c)  # ce que laisse un rythme normal
    v["fatigue"] = min(100, max(0, v["fatigue"] + {"calme": -1, "normal": (v["fatigue"] < repos) - (v["fatigue"] > repos), "force": 1}[v["rythme"]]))
    from . import service as SE
    if plus := SE.surcroit(c):  # un service à court d'hommes fait des heures que personne n'a demandées
        v["fatigue"] = min(100, max(0, round(v["fatigue"] + plus, 1)))
    if c.jour % 10 == 0:  # les faveurs et les rancœurs s'estompent
        from . import vivres as VI  # il a besoin de ce fichier
        for p in c.equipage.values():
            p["confiance"] += round((min(900, 500 * (1 + c.effet("moral") - VI.lassitude(c))) - p["confiance"]) / 40)
    fetes = {}
    travail = travail_effectif(c)
    exercice, fait = travail["exercice"]
    G.journee(c, fait / exercice)
    PS.equiper(c)
    PS.journee(c)
    for k, (besoin, fait) in travail.items():
        if k not in v["retards"]:
            v["retards"][k] = 0
            if c.jour > 40:
                c.noter(f"Un nouveau travail à bord : {TACHES[k]['nom'].lower()}.")
        manque = 1 - fait / besoin
        if manque > 0.01:
            v["retards"][k] = min(100, v["retards"][k] + 8 * manque)
            if v["retards"][k] >= ALERTE:
                v["series"][k] = 0
        else:
            v["retards"][k] = max(0, v["retards"][k] - 6)
        if v["retards"][k] < ALERTE:
            v["series"][k] = v["series"].get(k, 0) + 1
            if v["series"][k] in SERIES:
                fetes.setdefault(v["series"][k], []).append(k)
        elif tirage(c.graine, "negligence", c.jour, k) % 100 < (v["retards"][k] - 40) / 8:
            _negligence(c, k)
    for n, taches in fetes.items():
        cite = taches[tirage(c.graine, "fete", c.jour) % len(taches)]
        autres = f" et {len(taches) - 1} autres tâches" if len(taches) > 1 else ""
        c.noter(f"{n} jours sans faute : {TACHES[cite]['nom'].lower()}{autres}. On fête ça : {TACHES[cite]['geste']}, c'est aussi un plaisir.")
        _confiance(c, c.equipage, 10)
    _ensemble(c)
    if priorite(c, "formation") and v["retards"]["formation"] < ALERTE:
        _former(c)


def a_quai(c):
    """La station prend le relais : on rattrape les retards et l'on dort."""
    v = c.vie
    G.repos(c)
    PS.escale(c)
    PS.equiper(c)
    v["fatigue"] = max(0, v["fatigue"] - 3)
    v["retards"] = {k: max(0, r - 10) for k, r in v["retards"].items()}


def _confiance(c, noms, delta):
    for n in noms:
        c.equipage[n]["confiance"] = min(1000, max(0, c.equipage[n]["confiance"] + delta))


def _negligence(c, k):
    t = TACHES[k]
    if not t["suite"]:
        return
    sorte, x = t["suite"]
    n = tirage(c.graine, "suite", c.jour, k)
    c.vie["retards"][k] -= 25  # on court réparer ce que l'on n'a pas entretenu
    if sorte == "use":
        types = t["quand"][0]
        cibles = sorted((p for p, tuile in c.vaisseau.tuiles() if tuile["type"] in types))
        p = cibles[n % len(cibles)]
        for tuile in c.vaisseau.cases[p].values():
            if tuile and tuile["type"] in types:
                tuile["etat"] = max(0, tuile["etat"] - 150)
    elif sorte == "malade":
        if not c.equipage:
            return
        nom = sorted(c.equipage)[n % len(c.equipage)]
        jours = x / (2 if c.postes.get("medecin") else 1) / max(0.5, 1 + c.effet("soin"))
        from . import sante as SA, hygiene as HY
        corps = SA.corps(c, nom)
        if corps and not corps["decede"]:
            HY.exposition(c, nom, 1500)
        else:
            INF.marquer(c, nom, P.repos(c, nom, jours))
        c.decouvrir("epidemie")
    elif sorte == "jours":
        DT.retarder(c, x)
    elif sorte == "vivres":
        if "objets" in c.vie.get("quarts", {}):
            from . import vivres as VI
            VI.egarer(c)
        else:
            c.credits = max(0, c.credits - x)
    elif sorte == "credits":
        c.credits = max(0, c.credits - x)
    elif sorte == "rel":
        c.relations["ONU"] -= x
    elif sorte == "fatigue":
        c.vie["fatigue"] = min(100, c.vie["fatigue"] + x)
    elif sorte == "moral":
        _confiance(c, c.equipage, -x)
    c.noter(t["texte"])


def _cle(a, b):
    return "|".join(sorted((a, b)))


def lier(c, a, b, delta, k):
    """Un lien change. Aux seuils, il devient une affaire du bord."""
    liens, cle = c.vie["liens"], _cle(a, b)
    avant = liens.get(cle, 0)
    apres = liens[cle] = max(-100, min(100, avant + delta))
    if avant < AMIS <= apres:
        from . import biographies
        biographies.lien(c, a, b, k, TACHES[k]["geste"], amis=True)
        c.noter(f"{a} et {b} sont devenus proches : {TACHES[k]['geste']}, cela rapproche.")
        _confiance(c, (a, b), 30)
        c.vie["affaires"].append({"type": "amis", "noms": [a, b], "tache": k})
    elif avant > FACHES >= apres:
        from . import biographies
        biographies.lien(c, a, b, k, TACHES[k]["geste"], amis=False)
        c.noter(f"{a} et {b} ne se parlent plus.")
        _confiance(c, (a, b), -30)
        c.vie["affaires"].append({"type": "dispute", "noms": [a, b], "tache": k})


def _ensemble(c):
    """Chaque jour, quelques paires partagent une tâche. La fatigue et le retard rendent l'autre insupportable."""
    v = c.vie
    actives = [k for k in v["retards"] if priorite(c, k)]
    if not actives or not c.equipage:
        return
    from . import service as SE
    serre = SE.tension(c)
    for i in range(1 + len(c.equipage) // 20):
        k = actives[tirage(c.graine, "partage", c.jour, i) % len(actives)]
        s = TACHES[k]["service"]
        noms = sorted(c.equipage)
        premiers = [n for n in noms if c.equipage[n]["specialite"] == s] or noms
        a = premiers[tirage(c.graine, "a", c.jour, i) % len(premiers)]
        # On retrouve souvent les mêmes : les quarts se ressemblent.
        voisins = sorted((n for n in noms if n != a), key=lambda n: tirage(c.graine, "quart", _cle(a, n)))[:3]
        if not voisins:
            return
        b = voisins[tirage(c.graine, "b", c.jour, i) % len(voisins)]
        entente = tirage(c.graine, "entente", _cle(a, b)) % 100 + PE.entente(c, a, b)  # des caractères qui vont ensemble, ou non
        tension = v["fatigue"] + v["retards"][k] / 2 + serre
        lier(c, a, b, 2 if entente > tension else -2, k)


def _former(c):
    """Quelqu'un apprend d'un plus habile du même service."""
    from . import biographies
    services = {}
    for n, p in c.equipage.items():
        if biographies.disponible(c, n):
            services.setdefault(p["specialite"], []).append(n)
    services = [sorted(g, key=lambda n: (-c.equipage[n]["competence"], n)) for _, g in sorted(services.items()) if len(g) > 1]
    for i in range(1 + len(c.equipage) // 20) if services else ():
        debut = tirage(c.graine, "service", c.jour, i) % len(services)
        binome = _binome_formation(c, services[debut:] + services[:debut], i)
        if binome is None:
            return
        maitre, eleve = binome
        gain = (c.equipage[maitre]["competence"] - c.equipage[eleve]["competence"]) * (1 + c.effet("apprentissage")) // 60
        gain = int(gain)
        c.equipage[eleve]["competence"] += gain
        if gain:
            biographies.transmettre_exercice(c, maitre, eleve)
            lier(c, maitre, eleve, 1, "formation")


def _binome_formation(c, services, i):
    """Si le formateur est isolé, un autre binôme peut encore travailler."""
    from . import biographies
    for groupe in services:
        for rang, maitre in enumerate(groupe[:-1]):
            eleves = biographies.eleves_a_portee(c, maitre, groupe[rang + 1:])
            if eleves:
                return maitre, eleves[tirage(c.graine, "eleve", c.jour, i) % len(eleves)]


def etape(c):
    """L'affaire du bord la plus ancienne devient un choix du capitaine, pendant le prochain voyage."""
    v = c.vie
    v["affaires"] = [a for a in v["affaires"] if all(n in c.equipage for n in a["noms"])]
    if not v["affaires"]:
        return None
    affaire = v["affaires"].pop(0)
    if affaire["type"] == "etudes":
        return P.affaire(c, affaire)
    a, b = affaire["noms"]
    nom = TACHES[affaire["tache"]]["nom"].lower()
    if affaire["type"] == "dispute":
        return {"moment": "route", "texte": f"{a} et {b} ne se parlent plus. La dispute a commencé pendant une tâche banale ({nom}). Le quart entier choisit son camp.",
                "choix": [{"texte": "Les entendre ensemble", "effets": {"jours": 1, "lien": [a, b, 35], "confiances": [[a, 40], [b, 40]]},
                           "suite": "Une heure de reproches, puis un rire malgré eux. Ce n'est pas réglé, mais c'est dit."},
                          {"texte": "Les séparer", "effets": {"lien": [a, b, 10], "quarts_bord": {"noms": [a, b], "ensemble": False}}, "suite": "Vous demandez deux quarts différents. La consigne doit encore leur parvenir."},
                          {"texte": f"Donner raison à {a}", "effets": {"lien": [a, b, -20], "confiances": [[a, 60], [b, -90]]},
                           "suite": f"{a} vous remercie. {b} ne vous regarde plus."}]}
    return {"moment": "route", "texte": f"{a} et {b} demandent à partager le même quart. Tout a commencé par une tâche banale ({nom}).",
            "choix": [{"texte": "Accepter", "effets": {"lien": [a, b, 15], "confiances": [[a, 40], [b, 40]], "quarts_bord": {"noms": [a, b], "ensemble": True}}, "suite": "Vous acceptez de les réunir au même quart. La consigne doit encore parvenir."},
                      {"texte": "Refuser : le service d'abord", "effets": {"service": 1, "confiances": [[a, -40], [b, -40]]}, "suite": "Ils obéissent, chacun de son côté."}]}



def appliquer_quarts(c, effets):
    """Une décision d'histoire émet la même consigne qu'un ordre de passerelle.

    La décision n'est ni une réception ni une dispense de poste de combat. Un
    destinataire absent ou injoignable laisse une suite explicite au capitaine.
    Les messages existants portent le délai, la sauvegarde et l'exécution.
    """
    demande = effets.get("quarts_bord")
    if not demande:
        return []
    from . import quarts as Q
    from .vaisseau import Interdit
    a, b = demande["noms"]
    if a not in c.equipage or b not in c.equipage:
        return ["La consigne de quart n'a pas été transmise : un destinataire n'est plus au rôle."]
    if not Q.actif(c):
        # Le parcours historique par journées n'est pas une ouverture de
        # passerelle. Garder l'intention, sans changer de pilote temporel ni
        # créer un bord matériel lors d'une simple réponse narrative.
        c.vie.setdefault("consignes_quart", []).append({
            "noms": [a, b], "ensemble": bool(demande["ensemble"]),
            "jour": c.jour, "auteur": c.capitaine["nom"],
        })
        return ["Consigne de quart enregistrée ; sa transmission attend la prise de service à la passerelle."]
    gens = c.vie["quarts"]["gens"]
    quart_a, quart_b = gens[a]["quart"], gens[b]["quart"]
    ensemble = demande["ensemble"]
    if (quart_a == quart_b) == ensemble:
        return ["Les horaires reçus correspondent déjà à cette décision."]
    quart = quart_a if ensemble else next(k for k in Q.QUARTS if k != quart_a)
    try:
        Q.horaire(c, b, quart)
    except Interdit as refus:
        return [f"Consigne de quart non transmise à {b} : {refus}"]
    recu = gens[b]["quart"] == quart
    return [f"{b} : consigne de quart {quart} " + ("reçue." if recu else "envoyée ; réception en attente.")]
