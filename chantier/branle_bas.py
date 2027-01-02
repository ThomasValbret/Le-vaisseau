"""Aux postes de combat : un ordre de la vie du bord, que l'on donne quand on veut, ennemi ou pas.

Rien ne change de règles quand il tombe. Chacun lâche ce qu'il faisait, s'habille s'il dormait, et marche jusqu'à son poste dans le vrai vaisseau.
Tant qu'il tient, l'horaire ordinaire attend. Les interventions nécessaires au service (soins, secours, avaries) restent possibles ; les personnes y restent affectées et retournent au poste après leur mission.

Un bord qui s'exerce s'habille et court plus vite. Un bord que l'on appelle pour rien, trop souvent, finit par traîner.
Un engagement détaillé lit les occupants réels ; retards() reste réservé au modèle abstrait historique.
"""
from math import ceil

from . import infirmerie as INF
from . import vie as V
from .vaisseau import Interdit

# pupitre du combat : (son nom, officier, métiers qui s'en approchent, tuiles où on le tient)
PUPITRES = {
    "manoeuvre": ("manœuvre", "navigation", ("navigation",), ("pilotage",)),
    "tir": ("tir", "armement", ("armement", "combat"), ("poste_tir", "pilotage")),
    "defense": ("défense rapprochée", "securite", ("securite", "combat"), ("poste_tir", "pilotage")),
    "electronique": ("guerre électronique", "transmissions", ("transmissions", "piratage"), ("transmissions", "pilotage")),
    "machines": ("machines", "machines", ("machines",), ("reacteur", "reacteur_fission", "centrale", "pilotage")),
    "drones": ("drones", "hacker", ("piratage", "navigation"), ("poste_drones", "hangar", "pilotage")),
}
# Tous les autres : métier -> (nom du poste, tuiles).
EQUIPES = {"medecine": ("infirmerie", ("medical", "cuisine")), "combat": ("sas", ("sas", "vestiaire")), "securite": ("sas", ("sas", "vestiaire"))}
AVARIES = ("avaries", ("atelier", "vestiaire", "soute"))
CHEF = ("passerelle", ("commandement", "pilotage"))

SOMMEIL = (5.0, 2.0)     # minutes pour se lever et s'habiller : d'un bord qui n'a jamais répété, d'un bord rompu à l'exercice
VEILLE = (1.0, 0.25)     # et pour lâcher ce que l'on faisait
COURSE = 0.6             # ce qu'un bord exercé gagne en allure
PRATIQUE = 20            # sur 100 : ce qu'un équipage formé à terre sait déjà faire
GAIN, OUBLI = 8, 0.3     # par appel, une fois par jour ; perdu chaque jour
TENUE = 60               # minutes que l'on tient à son poste sans y laisser de forces
FATIGUE = 0.8            # par heure au-delà
LASSITUDE = 240          # minutes après lesquelles on en veut au commandant, encore plus à chaque heure
MEMOIRE = 10             # jours pendant lesquels une alerte pour rien se retient
TOLERE = 1               # alertes pour rien que l'on pardonne sur cette durée
AVANCE = 300             # secondes : l'officier de quart appelle dès qu'il voit quelqu'un venir


def etat(c):
    """{debut, prets, ordre} tant que l'ordre tient, sinon None."""
    return c.vie["quarts"].get("postes") if "quarts" in c.vie else None


def _maintenant(c):
    return c.jour * 1440 + c.vie["quarts"]["minute"]


def pratique(c):
    """De 0 à 100."""
    p = (c.vie.get("quarts") or {}).get("pratique")
    return PRATIQUE if p is None else max(0.0, p[0] - OUBLI * max(0, c.jour - p[1]))


def progresser(c, gain=GAIN):
    """Une fois par jour : le même jour, on ne fait que se fatiguer."""
    q = c.vie["quarts"]
    if q.get("exerce") == c.jour:
        return False
    q["exerce"], q["pratique"] = c.jour, [min(100.0, pratique(c) + gain), c.jour]
    return True


def _entre(bornes, c):
    return bornes[0] + (bornes[1] - bornes[0]) * pratique(c) / 100


def allure(c):
    """Combien de fois plus vite on va à son poste qu'à son travail."""
    return 1 + COURSE * pratique(c) / 100


def danger(c):
    """Quelqu'un, dehors, donne-t-il une raison d'être aux postes ? Seulement ce que le bord en sait."""
    p = c.vie.get("poursuite")
    from . import tirs_recus as TR
    return bool(p and p["vu"]) or bool(TR.connues(c)) or bool((etat(c) or {}).get("source") == "ordinateur")


def _pour_rien(c):
    return [j for j in c.vie["quarts"].get("fausses", ()) if c.jour - j < MEMOIRE]


def reaction(c, dort):
    """Minutes entre l'appel et le premier pas. À force de crier au loup, chacun prend son temps."""
    return _entre(SOMMEIL if dort else VEILLE, c) + max(0, len(_pour_rien(c)) - TOLERE)


# --- Qui va où ------------------------------------------------------------------------------------------
def attributions(c, *, appel=False):
    """{nom: (pupitre ou None, nom du poste, tuiles)}. Les officiers d'abord, puis les métiers les plus proches, puis les équipes."""
    valides = [n for n in c.equipage if not INF.malade(c, n)]
    # La veille médicale ne doit pas vider l’infirmerie pour compléter les armes.
    medicaux = [n for n in valides if c.equipage[n]["specialite"] == "medecine" or c.postes.get("medecin") == n]
    r = {n: (None, *EQUIPES["medecine"]) for n in medicaux}
    from . import organisation
    if appel:
        organisation.reserver_postes(c, valides, r)
    reserves = {a[0] for a in r.values()}
    for k, (nom, poste, _, tuiles) in PUPITRES.items():
        if k not in reserves and (n := c.postes.get(poste)) in valides and n not in r:
            r[n] = k, nom, tuiles
    pris = {k for k, _, _ in r.values()}
    for k, (nom, _, metiers, tuiles) in PUPITRES.items():
        libres = [n for n in valides if n not in r]
        if k not in pris and libres:
            n = max(libres, key=lambda n: (c.equipage[n]["specialite"] in metiers, c.equipage[n]["competence"], n))
            r[n] = k, nom, tuiles
    for n in valides:
        if n not in r:
            r[n] = None, *EQUIPES.get(c.equipage[n]["specialite"], AVARIES)
    if not INF.malade(c, c.capitaine["nom"]):
        r[c.capitaine["nom"]] = None, *CHEF
    return r


def ordre(c, plan, nom, qui=None):
    """L'ordre qui envoie cette personne à son poste. La case ne change plus ensuite, même après minuit."""
    qui = affectations(c) if qui is None else qui
    if nom not in qui:
        raise Interdit("Cette personne n'est pas affectée aux postes de combat.")
    k, poste, tuiles = qui[nom]
    cases = sorted(cases_pupitre(plan, k)) if k else plan.postes(tuiles)
    if k and not cases:
        cases = plan.postes(tuiles)  # point d’attente, jamais un pupitre opérationnel fictif
    if not cases:
        raise Interdit("Il n'y a nulle part où tenir ce poste.")
    rang = [n for n, x in qui.items() if x[1] == poste].index(nom)
    return {"quoi": "poste", "reste": None, "case": list(cases[rang % len(cases)]), "pupitre": k, "poste": poste, "arrive": False}


# --- L'ordre --------------------------------------------------------------------------------------------
def sonner(c, exercice=False, *, source="commandant", motif=None):
    """Tout le monde à son poste. Renvoie le nombre de ceux que l'appel atteint. exercice : une vraie séance, que personne ne prend pour une fausse alerte."""
    from . import quarts as Q
    q = Q.activer(c)
    if q.get("postes"):
        raise Interdit("L'équipage est déjà aux postes de combat.")
    plan, qui, dormeurs, messages = Q.Plan(c), attributions(c, appel=True), [], []
    for nom, g in q["gens"].items():
        if nom not in qui:
            continue
        moyen, transmission = Q.canal(c, nom, plan)
        if transmission is None:
            continue
        dort = nom in c.equipage and Q.moment(c, nom) == "dormir" and not g["ordre"]
        dormeurs += [nom] * dort
        delai = reaction(c, dort) + transmission
        messages.append((g, {"dans": ceil(delai), "ordre": ordre(c, plan, nom, qui), "ensuite": False,
                             "moyen": moyen, "emetteur": c.capitaine["nom"]}))
    for g, message in messages:
        g["messages"].append(message)
    q["postes"] = {"debut": _maintenant(c), "prets": None, "danger": source == "ordinateur" or danger(c), "dormeurs": len(dormeurs),
                   "source": source, "motif": motif, "recus": [], "affectations": {n: list(x) for n, x in qui.items()}}
    if exercice:
        V._confiance(c, dormeurs, -1)
    elif not danger(c):
        q["fausses"] = [*_pour_rien(c), c.jour]
        V._confiance(c, dormeurs, -3)
        if (n := len(q["fausses"]) - TOLERE) > 0:
            V._confiance(c, c.equipage, -2 * n)
    c.noter("Aux postes de combat." + (f" Alerte automatique : {motif}." if source == "ordinateur" else "" if danger(c) else " Personne n’est en vue : c’est pour s’exercer."))
    return len(messages)


def alerter(c, *, ciblage_observe, arme_identifiee=False, ennemi_identifie=False, motif="ciblage détecté"):
    """Le dispositif de mesure appelle ce point unique avec les preuves acquises.
    Aucun contact, allumage ou balayage non qualifié ne mobilise le bord.
    L'ordre n'autorise aucun tir. Une deuxième observation ne recommence pas le réveil.
    """
    if not ciblage_observe or not (arme_identifiee or ennemi_identifie) or etat(c):
        return False
    sonner(c, source="ordinateur", motif=motif)
    return True


def trajectoire_menacante(position, vitesse, rayon):
    """Déduction à partir d'une piste mesurée dans un repère relatif :
    le mouvement instantané tend-il à traverser le volume du bord ?
    Ne lit ni l'intention ni la cible réelle enregistrée par l'arme.
    """
    v2 = sum(v*v for v in vitesse)
    if not v2:
        return False
    t = -sum(p*v for p, v in zip(position, vitesse)) / v2
    return t > 0 and sum((p+t*v)**2 for p, v in zip(position, vitesse)) <= rayon**2


def affectations(c):
    x = etat(c) or {}
    return x["affectations"] if "affectations" in x else attributions(c)


def cases_pupitre(plan, k):
    """Une installation réelle et en état. Pas la première case libre du bord."""
    from .vaisseau import contact
    for t in PUPITRES[k][3]:
        cases = {p for case, objet in plan.tuiles.get(t, ()) if objet["etat"] >= 300
                 for p in ([case] if case in plan.sol else contact(case)) if p in plan.sol}
        if cases:
            return cases
    return set()


def occupants(c, plan=None):
    """Opérateurs effectivement disponibles à leur pupitre, non les personnes en route."""
    from . import quarts as Q
    from . import operateurs as OP
    plan = plan or Q.Plan(c)
    gens = c.vie["quarts"]["gens"]
    r = {}
    for nom, (k, _, _) in affectations(c).items():
        g = gens.get(nom)
        if not k or not g or g.get("soin") or INF.malade(c, nom) or not OP.capacite(c, nom):
            continue
        o = g.get("ordre") or {}
        if tuple(g["case"]) not in cases_pupitre(plan, k):
            continue
        if (o.get("quoi") == "poste" and o.get("pupitre") == k and o.get("arrive")) or (not o and not etat(c) and Q.moment(c, nom) == "travailler"):
            r[k] = nom
    for k, rel in (etat(c) or {}).get("releves", {}).items():
        n = rel["entrant"]
        g = gens.get(n, {})
        o = g.get("ordre") or {}
        if g and n in c.equipage and not g.get("soin") and not INF.malade(c, n) and OP.capacite(c, n) and o.get("pupitre") == k and o.get("arrive") and tuple(g["case"]) in cases_pupitre(plan, k):
            r[k] = n
    return r


def protege(c, nom):
    """Une affectation de combat subsiste jusqu’à une permission explicite."""
    return bool(etat(c)) and nom in affectations(c)


def recu(c, nom):
    """La mobilisation connue du capitaine n'est pas un ordre déjà entendu."""
    x = etat(c) or {}
    return nom in x.get("recus", affectations(c))


def intervention(c, nom, o):
    """Une tâche de secours compatible avec l'affectation, pas une dispense.

    Un médecin soigne sur place ; un technicien peut quitter les machines pour
    une avarie réelle, même s'il est le seul mécanicien. Pas d'ordre ordinaire
    déguisé en intervention. Le contrôle des cibles et trajets reste aux quarts.
    """
    if not protege(c, nom) or nom not in c.equipage or INF.malade(c, nom):
        return False
    k, poste, _ = affectations(c)[nom]
    metier = c.equipage[nom].get("specialite")
    quoi = o.get("quoi")
    if quoi == "soigner":
        from . import aptitudes as AP, familles as FAM
        cible = o.get("cible")
        return (poste == "infirmerie" or metier == "medecine" or c.postes.get("medecin") == nom) and (
            cible in c.vie["quarts"]["gens"] and cible != nom and AP.facteur(c, nom, "soigner") > 0
            and (INF.besoin_soin(c, cible) or AP.urgent(c, cible) or FAM.travail(c, cible)))
    if quoi == "porter":
        cible = o.get("cible")
        return poste in ("avaries", "infirmerie", "sas") and cible in c.vie["quarts"]["gens"] and cible != nom and INF.malade(c, cible)
    if quoi == "colmater":
        sim = getattr(c, "bord3d", None)
        cell = sim.plan.cases.get(tuple(o.get("case3d", ()))) if sim is not None else None
        surface = cell.surface(tuple(o.get("face", ()))) if cell is not None else None
        return (poste == "avaries" or metier == "machines" or k == "machines") and bool(surface and surface.etat < 300)
    if quoi == "reparer":
        from . import quarts as Q
        t = c.vaisseau.dessus(tuple(o["case"])) if "case" in o else None
        return (poste == "avaries" or metier == "machines" or k == "machines") and bool(t and t["etat"] < Q.remise(t["type"]))
    if quoi == "eteindre":
        from . import objets_bord as OB
        return (poste in ("avaries", "sas") or metier == "machines" or k == "machines") and bool(OB.etat(c)["feux"])
    return False


def partir_en_intervention(c, plan, nom, o):
    """Remplace temporairement l'ordre de poste, sans effacer l'affectation."""
    if not intervention(c, nom, o):
        return False
    g = c.vie["quarts"]["gens"][nom]
    poste = g["ordre"] if (g["ordre"] or {}).get("quoi") == "poste" else next((a for a in g["file"] if a["quoi"] == "poste"), None)
    if poste is None:
        poste = ordre(c, plan, nom)
        # Avant l'arrivée au poste, conserver les tâches ordinaires suspendues.
        if g["ordre"] and not g["ordre"].get("intervention"):
            g.setdefault("avant", []).append(g["ordre"])
        g.setdefault("avant", []).extend(a for a in g["file"] if a["quoi"] != "poste")
    if (poste.get("pupitre"), poste.get("poste")) != tuple(affectations(c)[nom][:2]):
        poste = ordre(c, plan, nom)
    # Une intervention ne peut pas faire reprendre les tâches suspendues.
    g["messages"] = [m for m in g["messages"] if m["ordre"]["quoi"] != "poste"]
    g.update(ordre={**o, "intervention": True}, file=[{**poste, "arrive": False}], chemin=[])
    return True


def _transmettre(c, plan, nom, o):
    from . import quarts as Q
    g = c.vie["quarts"]["gens"][nom]
    moyen, delai = Q.verifier_canal(c, nom, plan)
    g["messages"] = [m for m in g["messages"] if m["ordre"]["quoi"] != "poste"]
    g["file"] = [a for a in g["file"] if a["quoi"] != "poste"]
    g["messages"].append({"dans": max(1, ceil(delai)), "ordre": o, "ensuite": False,
                          "moyen": moyen, "emetteur": c.capitaine["nom"]})


def _releve_en_cours(x, nom):
    return any(nom in (r["entrant"], r["sortant"]) for r in x.get("releves", {}).values())


def reaffecter(c, k, nom):
    """Ordre du capitaine : le titulaire attend physiquement sa relève.

    La permission d'aller vers le nouveau poste est donnée au remplaçant ;
    son ancien poste peut être vacant pendant ce trajet. Le sortant ne part
    qu'après arrivée du remplaçant, ou s'il est physiquement hors de service.
    """
    from . import quarts as Q
    x = etat(c)
    if not x or k not in PUPITRES or nom not in c.equipage or INF.malade(c, nom):
        raise Interdit("Cette affectation n'est pas possible.")
    q, plan, qui = c.vie["quarts"], Q.Plan(c), dict(affectations(c))
    ancien = next((n for n, a in qui.items() if a[0] == k and n in q["gens"]), None)
    if ancien == nom:
        return
    if k in x.get("releves", {}) or _releve_en_cours(x, nom) or _releve_en_cours(x, ancien):
        raise Interdit("Une relève autorisée est déjà en cours pour ce poste ou cette personne.")
    Q.verifier_canal(c, nom, plan)  # avant toute mutation des affectations
    secours = qui.get(nom) or (None, *AVARIES)
    titre, _, _, tuiles = PUPITRES[k]
    qui[nom] = (k, titre, tuiles)
    o = ordre(c, plan, nom, qui)
    if ancien and not INF.malade(c, ancien):
        # Le titulaire reste affecté ; cette coexistence est un passage de consignes.
        x.setdefault("releves", {})[k] = {"entrant": nom, "sortant": ancien, "suite": list(secours)}
    elif ancien:
        qui.pop(ancien, None)
    x["affectations"] = {n: list(a) for n, a in qui.items()}
    x["prets"] = None
    _transmettre(c, plan, nom, o)
    c.noter(f"Le capitaine ordonne la relève au pupitre {titre} : {nom} s'y rend.")


def _achever_releves(c):
    """N'exécute que les relèves déjà autorisées, après constat physique."""
    from . import quarts as Q
    x = etat(c)
    if not x or not x.get("releves"):
        return
    plan, gens = Q.Plan(c), c.vie["quarts"]["gens"]
    presents = occupants(c, plan)
    for k, rel in list(x["releves"].items()):
        entrant, sortant = rel["entrant"], rel["sortant"]
        qui = x["affectations"]
        if entrant not in gens or INF.malade(c, entrant):
            if entrant in gens:
                qui[entrant] = rel["suite"]
            else:
                qui.pop(entrant, None)
            del x["releves"][k]
            c.noter(f"Relève au pupitre {PUPITRES[k][0]} interrompue ; le titulaire n'est pas relevé.")
            continue
        if presents.get(k) != entrant:
            continue
        if sortant in gens:
            qui[sortant] = rel["suite"]
            if not INF.malade(c, sortant):
                try:
                    o = ordre(c, plan, sortant, qui)
                    _transmettre(c, plan, sortant, o)
                except Interdit:
                    # Installation détruite : le prochain pas signalera l'impossibilité.
                    gens[sortant].update(ordre=None, chemin=[])
        else:
            qui.pop(sortant, None)
        del x["releves"][k]
        c.noter(f"{entrant} a rejoint le pupitre {PUPITRES[k][0]} ; {sortant} est relevé sur ordre du capitaine.")


def dispenser(c, nom):
    """Permission individuelle explicite du capitaine, sans rompre l'alerte."""
    from . import quarts as Q
    x = etat(c)
    nom = Q._personne(c, nom)
    if not x or nom not in affectations(c):
        raise Interdit("Cette personne n'est pas aux postes de combat.")
    if _releve_en_cours(x, nom):
        raise Interdit("Attendez la relève en cours ou donnez l'ordre général de rompre.")
    x["affectations"] = dict(affectations(c))
    del x["affectations"][nom]
    liberer(c.vie["quarts"]["gens"][nom])
    c.noter(f"Le capitaine dispense {nom} de son poste de combat.")
    return nom


def rompre(c):
    """Ordre explicite du capitaine : chacun reprend ce qu'il faisait."""
    from . import quarts as Q
    q = Q.activer(c)
    x = q.pop("postes", None)
    renvoyes = [n for n, g in q["gens"].items() if (g["ordre"] or {}).get("quoi") == "poste" or any(m["ordre"]["quoi"] == "poste" for m in g["messages"]) or any(o["quoi"] == "poste" for o in g["file"]) or "avant" in g]
    if not x and not renvoyes:
        raise Interdit("Personne n'est aux postes de combat.")
    for n in renvoyes:
        liberer(q["gens"][n])
    c.noter("Fin des postes de combat. Chacun retourne à ses occupations.")
    return len(renvoyes)


def liberer(g):
    avant = [o for o in g.pop("avant", ()) if o["quoi"] != "poste"] + [o for o in g["file"] if o["quoi"] != "poste"]
    g["messages"] = [m for m in g["messages"] if m["ordre"]["quoi"] != "poste"]
    if (g["ordre"] or {}).get("quoi") in (None, "poste"):
        g["ordre"], avant = (avant[0], avant[1:]) if avant else (None, [])
    g.update(file=avant, chemin=[])


def attendus(c):
    """Ceux qui ne sont pas encore à leur poste."""
    gens = c.vie["quarts"]["gens"].items()
    affectes = affectations(c)
    return [n for n, g in gens if n in affectes and not INF.malade(c, n) and
            (any(m["ordre"]["quoi"] == "poste" for m in g["messages"]) or
             not ((g["ordre"] or {}).get("quoi") == "poste" and g["ordre"].get("arrive")))]


def passer(c, dt):
    """Le temps que l'on tient. Renvoie [(texte, arrête le jeu)]."""
    x = etat(c)
    if not x:
        return []
    _achever_releves(c)
    r, tenu = [], _maintenant(c) - x["debut"]
    if x["prets"] is None and not attendus(c):
        x["prets"] = tenu
        appris = progresser(c)
        r.append((f"Tout le monde est à son poste en {max(1, tenu)} minute{'s' if tenu > 1 else ''}" + (f", dont {x['dormeurs']} qui dormaient" if x["dormeurs"] else "") + "." + (" La prochaine fois, ils iront plus vite." if appris and pratique(c) < 100 else ""), True))
    if tenu + dt > TENUE:
        c.vie["fatigue"] = min(100, c.vie["fatigue"] + FATIGUE * min(dt, tenu + dt - TENUE) / 60)
    heures = lambda m: max(0, m - LASSITUDE) // 60
    if n := heures(tenu + dt) - heures(tenu):
        V._confiance(c, c.equipage, -1 * n if danger(c) else -3 * n)
        if tenu < LASSITUDE + 60 <= tenu + dt:
            r.append((f"Cinq heures aux postes de combat. Personne n'a mangé à table ni dormi, et {'chacun serre les dents' if danger(c) else 'l’on commence à se demander pourquoi'}.", not danger(c)))
    return r


# --- Ce qu'en lit un combat --------------------------------------------------------------------------------
def retards(c, surprise=False):
    """{pupitre: (nom, secondes)} : qui le tient, et dans combien de temps il y est, d'où qu'il parte. Vide si le bord ne suit pas ses gens."""
    from . import quarts as Q
    if not Q.actif(c):
        return {}
    q, plan, r = Q.activer(c), Q.Plan(c), {}
    for nom, (k, _, _) in (qui := attributions(c)).items():
        if not k:
            continue
        g, o = q["gens"][nom], None
        if (g["ordre"] or {}).get("quoi") == "poste":
            o, attente = g["ordre"], 0
        elif m := next((m for m in g["messages"] if m["ordre"]["quoi"] == "poste"), None):
            o, attente = m["ordre"], m["dans"]
        if o and o["pupitre"] == k:
            avance = 0
        else:
            o, avance = ordre(c, plan, nom, qui), 0 if surprise else AVANCE
            attente = reaction(c, nom in c.equipage and Q.moment(c, nom) == "dormir" and not g["ordre"])
        route = [] if o["arrive"] else plan.chemin(tuple(g["case"]), [tuple(o["case"])], nom) or []
        r[k] = nom, max(0, round(60 * (attente + len(route) / (Q.PAS * allure(c))) - avance))
    return r


# --- Commandes ---------------------------------------------------------------------------------------------
AIDE = """\
POSTES    branlebas                           où en est l'équipage, et ce que valent ses exercices
DE COMBAT branlebas sonner                    tout le monde à son poste de combat, à toute heure, ennemi ou pas
          branlebas relever PUPITRE NOM       relève autorisée, après arrivée physique
          branlebas dispenser NOM             permission individuelle du capitaine
          branlebas rompre                    ordre du capitaine : chacun reprend ce qu'il faisait"""


def vue(c):
    """Pour la page."""
    x = etat(c)
    return {"tenus": bool(x), "eclairage": "alerte" if x else "normal", "source": x and x.get("source", "commandant"), "motif": x and x.get("motif"),
            "occupants": occupants(c) if "quarts" in c.vie else {},
            "depuis": x and _maintenant(c) - x["debut"], "attendus": len(attendus(c)) if x else 0, "prets": x and x["prets"], "pratique": round(pratique(c)), "pour_rien": len(_pour_rien(c)),
            "reveil": round(reaction(c, True), 1)}


def ecran(c):
    v = vue(c)
    return "\n".join([f"L'équipage est aux postes de combat depuis {v['depuis']} minutes" + (f" ; {v['attendus']} n'y sont pas encore." if v["attendus"] else ".") if v["tenus"] else "L'équipage vit selon l'horaire.",
                      f"Exercice : {v['pratique']} %. Un dormeur met {str(v['reveil']).replace('.', ',')} minutes à se mettre en route."] + ([f"Alertes sans personne en vue depuis {MEMOIRE} jours : {v['pour_rien']}. Au-delà d'une, on traîne et on murmure."] if v["pour_rien"] else []))


def commande(c, cmd, args):
    if cmd != "branlebas":
        return None
    if args[:1] == ["sonner"]:
        return f"Aux postes de combat : {sonner(c)} personnes se mettent en route."
    if args[:1] == ["relever"] and len(args) >= 3:
        from . import quarts as Q
        nom = Q._personne(c, " ".join(args[2:]))
        reaffecter(c, args[1], nom)
        return f"Relève ordonnée : {nom} rejoint le pupitre {args[1]}."
    if args[:1] == ["dispenser"] and len(args) >= 2:
        return f"{dispenser(c, ' '.join(args[1:]))} est dispensé sur ordre du capitaine."
    if args[:1] == ["rompre"]:
        return f"{rompre(c)} personnes reprennent leurs occupations."
    return AIDE if args else ecran(c)
