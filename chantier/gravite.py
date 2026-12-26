"""Pesanteur apparente sur le garant initial, couché (la poupe est du côté des x croissants) ou dressé en tour (la poupe est en bas).

Longueurs en m, accélérations en m/s², pressions absolues en Pa. Les deux
couches d'une case partagent la même atmosphère. Aucun numéro de compartiment
n'est conservé entre deux plans.
"""
from heapq import heappop, heappush
from math import exp, inf, sqrt

from . import contenu, flotte
from .vaisseau import Interdit, SEUIL_MARCHE, autour, dire, etage, lire_case

G = 9.80665
PAS = 2.0
PRESSION = 101325.0
RT_AIR = 287.05 * 293.15  # air sec à 20 °C
SEUIL_PORTE = 200.0       # verrou de sécurité, 200 N sur un vantail de 1 m²
POSTES = {"atelier": "pieces", "medical": "pharmacie", "serre": "cultures",
          "cuisine": "cuisine", "reservoir": "ergols", "reservoir_gaz": "ergols", "reservoir_liquide": "ergols", "recycleur_eau": "eau", "recycleur": "recycleurs"}


def actif(c):
    return c.modele == flotte.ORIGINE


def en_tour(vaisseau):
    """La poussée passe d'un pont à l'autre : le plancher regarde les moteurs."""
    return bool(vaisseau.axe[2])


def rang(vaisseau, case):
    """Place d'une case le long de la poussée, en cases, croissante vers la poupe."""
    return -etage(case) if en_tour(vaisseau) else case[0]


def acceleration(c):
    """m/s² en croisière : la fusion, sinon le meilleur moteur de route. Un moteur d'appoint ne compte pas."""
    a = c.vaisseau.bilan(c.charge())["acceleration"]
    if a:
        return a
    from . import propulsions as PR
    route = [k for k in PR.moteurs(c.vaisseau) if not PR.PROPULSIONS[k].get("appoint")]
    return max((PR.caracteristiques(c, k)["poussee"] for k in route), default=0.0) / PR.masse(c)


def _sol(vaisseau, case):
    s = vaisseau.cases.get(case, {}).get("structure")
    return s if s and s["etat"] >= SEUIL_MARCHE else None


def magnetique(vaisseau, case):
    """Le pont acier est supposé ferromagnétique. Le revêtement compte, pas la machine."""
    s = _sol(vaisseau, case)
    return bool(s and s["type"] == "pont" and s["materiau"] == "acier")


def cout_pas(vaisseau, case, bottes=True):
    """Secondes pour rejoindre une case voisine, hors mise en sécurité des portes."""
    s = _sol(vaisseau, case)
    if not s:
        return inf
    if s["type"] in ("porte", "sas"):
        return 3.0
    if s["type"] == "echelle":
        return 2.0   # des barreaux sous la main
    if s["type"] != "pont":
        return inf
    return 1.0 if bottes and magnetique(vaisseau, case) else 2.0  # mains courantes


def delta_p(densite, acceleration, longueur):
    """Liquide au repos. Longueur algébrique projetée sur l'axe proue → poupe."""
    return densite * acceleration * longueur


def pressions(vaisseau, acceleration):
    """Équilibre isotherme, portes fermées. Même volume d'air par case de pont.

    La pression moyenne de chaque compartiment étanche est régulée. Une brèche
    donne l'état final après vidange. Les cloisons rompues ne sont plus des
    séparations. Ni les sas ni les châssis n'ajoutent de volume habitable.
    """
    air = {}
    for zone, etanche in vaisseau.compartiments():
        pont = [p for p in zone if vaisseau.cases[p]["structure"]["type"] == "pont"]
        if not etanche or not acceleration:
            air.update(dict.fromkeys(pont, PRESSION if etanche else 0.0))
            continue
        x0 = max(rang(vaisseau, p) for p in pont)
        poids = {p: exp(acceleration * PAS * (rang(vaisseau, p) - x0) / RT_AIR) for p in pont}
        echelle = PRESSION * len(pont) / sum(poids.values())
        air.update({p: w * echelle for p, w in poids.items()})
    return air


def ecart_porte(air, case):
    """Écart maximal des pressions qui bordent une porte intérieure."""
    pressions = [air[p] for p in autour(case) if p in air]
    return max(pressions, default=0) - min(pressions, default=0)


def _porte_sure(air, case):
    voisins = [air[p] for p in autour(case) if p in air]
    return bool(voisins) and min(voisins) > 0 and ecart_porte(air, case) <= SEUIL_PORTE


def chemin(vaisseau, depart, arrivee, acceleration=0.0, bottes=True):
    """Trajet intérieur le plus rapide, sans scaphandre ni franchissement du sas."""
    air = pressions(vaisseau, acceleration)

    def passage(p):
        duree = cout_pas(vaisseau, p, bottes)
        if duree == inf:
            return inf
        if p in air:
            return duree if air[p] > 0 else inf
        type_ = _sol(vaisseau, p)["type"]
        if type_ == "echelle" or type_ == "porte" and _porte_sure(air, p):
            return duree
        return inf

    if passage(depart) == inf or passage(arrivee) == inf:
        raise Interdit("Départ ou arrivée impraticable sans scaphandre.")
    file, temps, avant = [(0.0, depart)], {depart: 0.0}, {}
    while file:
        t, p = heappop(file)
        if t != temps[p]:
            continue
        if p == arrivee:
            trajet = [p]
            while p != depart:
                p = avant[p]
                trajet.append(p)
            return t, trajet[::-1]
        for q in vaisseau.voisines(p):
            prochain = t + passage(q)
            if prochain < temps.get(q, inf):
                temps[q], avant[q] = prochain, p
                heappush(file, (prochain, q))
    raise Interdit("Aucun chemin intérieur sûr. Vérifiez portes et pressions.")


def sieges(vaisseau):
    """Sièges sanglés, intégrés aux postes et aux couchages convertibles."""
    air = pressions(vaisseau, 0)
    places = {"pilotage": 1, "commandement": 1, "poste_tir": 1, "poste_drones": 1, "cabine": contenu.TUILES["cabine"]["passagers"],
              **{k: contenu.TUILES[k]["couchages"] for k in ("couchette", "dortoir", "chambre_commandant")}}
    return {p: places[t["type"]] for p, t in vaisseau.tuiles()
            if t["type"] in places and t["etat"] >= SEUIL_MARCHE and air.get(p)
            and _sol(vaisseau, p)}


def empechements(c, mission):
    if not actif(c):
        return []
    places = sum(sieges(c.vaisseau).values())
    n = c.personnes(mission)
    if places < n:
        return [f"Sièges à sangles utilisables pour {places} personnes sur {n}. Vérifiez les ponts et les couchages."]
    return []


def paires_bottes(c):
    return int(((getattr(c, "vie", None) or {}).get("bottes") or {}).get("paires", 0))


def bottes(c):
    """Le drapeau du bord n'autorise plus rien seul : il faut la technique, des paires, puis l'accord."""
    if not c.technos["bottes_magnetiques"] or paires_bottes(c) <= 0:
        return False
    return bool(c.vie.get("gravite", {}).get("bottes", False))


def ajuster_taches(c, besoins):
    """Les mains occupées et les outils à arrimer allongent le travail aux postes."""
    if not actif(c):
        return
    total, sans_appui = {}, {}
    for p, t in c.vaisseau.tuiles():
        k = POSTES.get(t["type"])
        if k not in besoins:
            continue
        sol = _sol(c.vaisseau, p)
        if not sol or sol["type"] != "pont":
            continue  # châssis automatisé
        total[k] = total.get(k, 0) + 1
        if not bottes(c) or not magnetique(c.vaisseau, p):
            sans_appui[k] = sans_appui.get(k, 0) + 1
    for k, n in sans_appui.items():
        besoins[k] *= 1 + 0.25 * n / total[k]


def poste_sous_vide(c, type_):
    """Un choix de mission peut exiger un équipement intact mais inaccessible sans air."""
    if not actif(c) or type_ not in ("medical", "atelier", "archive", "transmissions", "baie_intrusion"):
        return False
    air = pressions(c.vaisseau, 0)
    return not any(air.get(p) for p, t in c.vaisseau.tuiles()
                   if t["type"] == type_ and t["etat"] >= SEUIL_MARCHE)


def limiter_travail(c, travail):
    """Un poste éventé ne peut plus servir au travail ordinaire, même équipé de bottes."""
    if not actif(c):
        return
    v = c.vaisseau
    air = pressions(v, 0)
    if all(air.values()):
        return
    postes = {}
    for p, t in v.tuiles():
        k = POSTES.get(t["type"])
        if k in travail:
            # Un automate sur châssis n'a jamais eu besoin d'air.
            postes.setdefault(k, []).append(air.get(p, PRESSION) > 0)
    for k, disponibles in postes.items():
        requis, faits = travail[k]
        travail[k] = requis, min(faits, requis * sum(disponibles) / len(disponibles))


def condition(c, exercice, manoeuvres):
    """Indices de jeu collectifs de 0 à 100. L'exercice freine le déconditionnement."""
    g = c.vie.setdefault("gravite", {})
    adaptation = g.get("adaptation", 0)
    perte = g.get("deconditionnement", 0)
    g["adaptation"] = min(100, adaptation + 10)
    g["deconditionnement"] = min(100, max(0, perte + 1.0 - 1.1 * exercice))
    g["stress"] = min(100, max(0, g.get("stress", 0) - 3 + manoeuvres * (1 - adaptation / 100) * 12))
    if perte < 20 <= g["deconditionnement"]:
        c.noter("Déconditionnement musculaire. Donnez la priorité aux exercices contre résistance.")


def repos(c):
    if actif(c) and "gravite" in c.vie:
        g = c.vie["gravite"]
        # Rééducation sous charge à l'escale, sans présumer la gravité de la station.
        g["deconditionnement"] = max(0, g.get("deconditionnement", 0) - 2)
        g["stress"] = max(0, g.get("stress", 0) - 5)


def surcroit_fatigue(c):
    if not actif(c):
        return 0
    g = c.vie.get("gravite", {})
    return round(0.2 * g.get("deconditionnement", 0) + 0.1 * g.get("stress", 0))


# Les jours du calendrier existant sont arrondis. Les transitions se calculent
# en minutes à l'intérieur d'un trajet, même pour la liaison Terre-Lune.
JOUR = 1440
DEMI_TOUR = 10  # durée du retournement, moteurs principaux coupés
SECURITE = 5    # sièges à sangles pendant les transitoires


def troncons(mission, jours):
    """Bornes en minutes. Deux vols pour une escorte, un par étape sinon."""
    poids = [sqrt(d) for d in mission.get("troncons", ())]
    if not poids:
        poids = [1, 1] if mission.get("ua") else [1]
    debut = 0
    total = sum(poids)
    cumul = 0
    for poids_etape in poids:
        cumul += poids_etape
        fin = jours * JOUR * (cumul / total)
        yield debut, fin
        debut = fin


def phase(mission, jours, minute, acceleration):
    """Phase, accélération apparente vers la poupe, retenue générale requise."""
    if minute < 0 or minute >= jours * JOUR:
        return "à quai", 0.0, False
    for debut, fin in troncons(mission, jours):
        if minute < fin:
            milieu = (debut + fin) / 2
            ecart = abs(minute - milieu)
            if not acceleration:
                return "dérive sans poussée", 0.0, False
            if ecart < DEMI_TOUR / 2:
                return "retournement", 0.0, True
            sangles = min(minute - debut, fin - minute, ecart - DEMI_TOUR / 2) <= SECURITE
            return ("accélération" if minute < milieu else "freinage"), acceleration, sangles


def situation(c, pourcent=None):
    """Lecture à l'instant de jeu ou prévision sur la mission, sans mutation."""
    if pourcent is None and not c.mission:
        return "à quai", 0.0, False
    a = acceleration(c)
    if c.mission:
        m = c.mission
        mission, jours = m["contenu"], m.get("vol", m["duree"])
        minute = (m["jours"] - m.get("pauses", 0)) * JOUR
    else:
        mission = c.mission_suivante()
        jours = c.trajet(mission)
        if not jours:
            raise Interdit("Trajet impossible sans poussée.")
    if pourcent is not None:
        minute = jours * JOUR * pourcent / 100
    return phase(mission, jours, minute, a)


def depart(c):
    if not actif(c):
        return
    m = c.mission
    m["vol"] = m["duree"]
    n = c.personnes(m["contenu"])
    c.noter(f"Allumage. {n} personnes sanglées, chargement arrimé. Le bas est vers la poupe.")


def journee(c, exercice):
    """Le moteur de carrière peut franchir plusieurs transitions en un jour."""
    if not actif(c) or not c.mission:
        return
    m = c.mission
    if "vol" not in m:
        condition(c, exercice, 0)
        return
    # Une journée d'arrêt (sortie, incident) ne fait pas avancer le profil.
    pauses = m.get("pauses", 0)
    if pauses < m["duree"] - m["vol"]:
        m["pauses"] = pauses + 1
        condition(c, exercice, 0)
        return
    t = (m["jours"] - pauses) * JOUR
    manoeuvres = 0
    for debut, fin in troncons(m["contenu"], m["vol"]):
        if t - JOUR <= debut < t:
            manoeuvres += 1
        if t - JOUR < (debut + fin) / 2 <= t:
            manoeuvres += 1
            places = sum(sieges(c.vaisseau).values())
            manque = max(0, c.personnes(m["contenu"]) - places)
            if manque:
                c.vie["fatigue"] = min(100, c.vie["fatigue"] + 5)
                c.noter(f"Manœuvre sur longes de secours pour {manque} personnes sans siège. Fatigue accrue.")
            if acceleration(c):
                c.noter("Retournement sous sangles, moteurs coupés. Freinage après rotation, appui vers la poupe.")
            else:
                c.noter("Poussée perdue. Dérive en apesanteur.")
    condition(c, exercice, manoeuvres)


def _coord(texte):
    try:
        return lire_case(texte.split(","))
    except ValueError:
        raise Interdit("Case attendue sous la forme X,Y ou X,Y,Z.") from None


def _local(v, p, a):
    air = pressions(v, a)
    s = _sol(v, p)
    if s and s["type"] == "porte":
        ecart = ecart_porte(air, p)
        etat = "franchissable" if _porte_sure(air, p) else "verrouillée, égaliser avant ouverture"
        return f"Porte {p} · écart {ecart:.2f} Pa · {etat}."
    if p not in air:
        raise Interdit("Choisissez une case de pont ou une porte intérieure.")
    if not air[p]:
        return "Compartiment éventé · 0 Pa. Accès interdit sans scaphandre."
    zone = next(z for z, _ in v.compartiments() if p in z)
    valeurs = [air[q] for q in zone if q in air]
    appui = "pont ferromagnétique" if magnetique(v, p) else "utiliser les mains courantes"
    if not s:
        appui = "support hors service"
    usage = {
        "medical": "Patient sous sangles, instruments retenus et aspiration des liquides.",
        "cuisine": "Poches scellées, distributeur à valve et cuisson en enceinte fermée.",
        "serre": "Irrigation capillaire à débit contrôlé, aération des racines.",
        "reservoir": ("Liquide vers la poupe, prise arrière immergée après stabilisation." if a else
                      "Prise capillaire pour le réamorçage, sans fond gravitaire."),
        "atelier": "Pièce bridée et outil sur longe. Reprendre le couple par un appui mécanique.",
        "recycleur": "Ventilation forcée, captage du CO₂ et séparation des condensats.",
    }.get(v.dessus(p)["type"])
    return (f"Pont {p} · {air[p]:.2f} Pa · {appui}.\n"
            f"Écart proue-poupe dans ce compartiment fermé : {max(valeurs) - min(valeurs):.2f} Pa."
            + ("\n" + usage if usage else ""))


def commande(c, args):
    """Commande 'gravite' du terminal. Seul le réglage des bottes change la partie."""
    if not actif(c):
        return "Ce modèle n’a pas encore de profil de pesanteur. Le garant initial en dispose."
    if args[:2] == ["bottes", "fabriquer"]:
        n = int(args[2]) if len(args) > 2 and args[2].isdigit() else 1
        from . import pesanteur as PS
        faites = PS.fabriquer_bottes(c, n)
        return f"{faites} paire(s) de bottes magnétiques à bord. Chacun les chausse à part."
    if len(args) == 2 and args[0] == "bottes" and args[1] in ("oui", "non"):
        if args[1] == "oui" and (not c.technos["bottes_magnetiques"] or paires_bottes(c) <= 0):
            raise Interdit("Il faut la technique et des bottes vraiment à bord. Le seul ordre ne suffit pas.")
        c.vie.setdefault("gravite", {})["bottes"] = args[1] == "oui"
        return "Bottes magnétiques actives sur acier." if bottes(c) else "Bottes désactivées. Déplacement par mains courantes."
    if args == ["sieges"]:
        return "Sièges à sangles disponibles\n" + "\n".join(
            f"  {dire(p)}  {n} × {c.vaisseau.dessus(p)['type']}" for p, n in sorted(sieges(c.vaisseau).items(), key=lambda x: (etage(x[0]), x[0])))
    pourcent = None
    if args[:1] == ["vol"]:
        if len(args) < 2 or not args[1].isdecimal() or len(args[1]) > 3 or int(args[1]) > 100:
            raise Interdit("Indiquez le pourcentage du vol de 0 à 100.")
        pourcent, args = int(args[1]), args[2:]
    nom, a, sangles = situation(c, pourcent)
    v = c.vaisseau
    titre = (f"Prévision à {pourcent} % · " if pourcent is not None else "") + nom.capitalize()
    if len(args) == 1:
        return titre + "\n" + _local(v, _coord(args[0]), a)
    if len(args) == 3 and args[0] == "chemin":
        duree, cheminement = chemin(v, _coord(args[1]), _coord(args[2]), a, bottes(c))
        avis = "Attendre la fin de la manœuvre sous sangles. " if sangles else ""
        return avis + f"{duree:g} s par les appuis disponibles · " + " → ".join(dire(p) for p in cheminement)
    if args:
        raise Interdit("gravite [vol 0..100] [X,Y,Z] | gravite chemin X,Y,Z X,Y,Z | gravite bottes oui/non | gravite sieges")
    n = c.personnes(c.mission["contenu"] if c.mission else c.mission_suivante())
    g = c.vie.get("gravite", {})
    lignes = [titre + f" · {a:.4f} m/s² ({a/G:.5f} g)"]
    if a:
        lignes += [f"Bas vers la poupe ({'du haut vers le pont des moteurs' if en_tour(v) else '+x'}). Chute libre sur 2,4 m en {sqrt(4.8/a):.1f} s.",
                   f"Eau au repos sur 2 m vers la poupe : +{delta_p(1000, a, 2):.1f} Pa. Ergols vers le fond arrière.",
                   f"Eau et air à 20 °C · longueur capillaire {1000 * sqrt(0.073 / (1000 * a)):.0f} mm."]
    else:
        lignes += ["Apesanteur axiale. Pas de gradient hydrostatique. Prise d’ergols par dispositif capillaire."]
    places = sum(sieges(v).values())
    postes = sorted(sieges(v), key=lambda p: (-rang(v, p), p))
    exemple = f"gravite {dire(postes[0])} | gravite chemin {dire(postes[0])} {dire(postes[-1])}" if postes else "gravite X,Y"
    securite = "Tout le monde attaché." if sangles else "Harnais aux postes de conduite." if a else "Sangles disponibles."
    if places < n:
        securite = "Longes de secours nécessaires." if c.mission else "Départ interdit."
    lignes += [f"Sièges à sangles : {places} pour {n} personnes. {securite}",
               ("Bottes magnétiques sur acier, mains courantes ailleurs." if bottes(c) else "Mains courantes, bottes désactivées."),
               f"Adaptation {g.get('adaptation', 0):.0f}/100 · stress {g.get('stress', 0):.0f}/100 · déconditionnement {g.get('deconditionnement', 0):.0f}/100.",
               "Exercice contre résistance · ventilation forcée · repas en sachets · instruments et outils retenus.",
               f"gravite vol 25 | {exemple} | gravite bottes oui/non | gravite sieges"]
    return "\n".join(lignes)
