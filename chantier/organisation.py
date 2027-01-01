"""Les créneaux sont des consignes du quart, datées par l'horloge du bord.

L'horaire fixe ce qu'on prévoit. Seul le geste accompli compte comme travail.
Le capitaine relit les envois et accusés de son propre journal.
"""
from . import branle_bas as BR, cameras as CAM, identifiants as IDS
from . import infirmerie as INF, intendance as INT, operateurs as OP, repas, service as SE, vie as V
from .vaisseau import Interdit

JOUR = 1440
ROULEMENT = {"matin": 360, "soir": 840, "nuit": 1320}


def heure(m):
    return f"{m % JOUR // 60:02} h {m % 60:02}"


def quart(m):
    return tuple(ROULEMENT)[((m - 360) % JOUR) // 480]


def debut(x):
    return ((x["jour"] or 1) - 1) * JOUR + x["minute"]


def actif(x, t):
    ecart = t - debut(x)
    return 0 <= (ecart % JOUR if x["jour"] is None else ecart) < x["duree"]


def chevauche(a, b):
    if a["jour"] is not None and b["jour"] is not None:
        return actif(a, debut(b)) or actif(b, debut(a))
    return ((a["minute"] - b["minute"]) % JOUR < b["duree"]
            or (b["minute"] - a["minute"]) % JOUR < a["duree"])


def plage(x):
    return f"{heure(x['minute'])} – {heure(x['minute'] + x['duree'])}"


def _verifier(c, n, x, g):
    if IDS.personne(c, n) != x["personne"]:
        raise Interdit("Le destinataire a changé.")
    if x["jour"] is not None and debut(x) + x["duree"] <= INT.minute(c):
        raise Interdit("Cette activité est déjà passée.")
    if any(chevauche(a, x) for a in g.get("planning", ())):
        raise Interdit("Deux activités se chevauchent pour la même personne.")
    if x["tache"] not in V.besoins(c):
        raise Interdit("Cette activité n’est pas disponible sur ce bord.")


def _avis(c, nom, x, etat, canal):
    titre = "Examen médical" if x.get("medecin") else V.TACHES[x["tache"]]["nom"]
    jour = "chaque jour" if x["jour"] is None else f"jour {x['jour']}"
    CAM.recevoir_notice(c, f"{titre} · {nom} · {jour}, {plage(x)} · {etat}.",
                        c.capitaine["nom"] if etat == "Envoyé" else nom, canal, "ordre")
    c.vie["journal_recu"][-1]["planning"] = dict(x, etat=etat)


def recevoir(c, nom, ordre, accuse):
    g = c.vie["quarts"]["gens"][nom]
    x = ordre["creneau"]
    if IDS.personne(c, nom) != x["personne"]:
        raise Interdit("Le destinataire a changé.")
    if ordre["action"] == "planifier":
        _verifier(c, nom, x, g)
        # Le service du mess ou une courte permanence ne déplace pas le lever.
        if (x["jour"] is None and x["duree"] == 480 and x["minute"] in ROULEMENT.values()
                and not g.get("fixe") and not any(a["jour"] is None and a["duree"] == 480
                                                  for a in g.get("planning", ()))):
            g["quart"] = quart(x["minute"])
        g.setdefault("planning", []).append(x.copy())
        etat = "Reçu"
    else:
        g["planning"] = [a for a in g.get("planning", ()) if a["id"] != x["id"]]
        etat = "Retiré"
    if accuse and x["auteur"] == IDS.personne(c):
        _avis(c, nom, x, etat, accuse)


def planifier(c, d):
    """Vérifier tout le groupe avant le premier envoi. Chacun reçoit à son heure."""
    from . import quarts as Q
    tache, minute, duree = d.get("tache"), d.get("minute"), d.get("duree")
    jour = d.get("jour")
    if (type(minute) is not int or not 0 <= minute < JOUR
            or type(duree) is not int or not 0 < duree <= JOUR
            or jour is not None and (type(jour) is not int or jour < c.jour)
            or not isinstance(tache, str) or tache not in V.besoins(c)):
        raise Interdit("Vérifiez l’activité, le jour et les heures.")
    noms = d.get("noms")
    if not isinstance(noms, list) or not noms or not all(isinstance(n, str) for n in noms):
        raise Interdit("Choisissez au moins une personne.")
    medecin = d.get("medecin")
    if medecin is not None:
        if jour is None or duree < 10:
            raise Interdit("Prévoyez une visite datée avec au moins dix minutes sur place.")
        if (not isinstance(medecin, str) or tache != "visites" or len(noms) != 1
                or medecin in noms or c.equipage.get(medecin, {}).get("specialite") != "medecine"):
            raise Interdit("Un examen demande un médecin et un patient distincts.")
        noms = [*noms, medecin]
    auteur = IDS.personne(c)
    plan, envois = Q.Plan(c), []
    lecture = Q._lecture_repartition(c)
    for nom in dict.fromkeys(noms):
        g = c.vie["quarts"]["gens"].get(nom)
        if (not g or nom not in c.equipage and nom != c.capitaine["nom"]
                or not IDS.personne(c, nom) or OP.capacite(lecture, nom) <= 0):
            raise Interdit("Le groupe ne peut pas recevoir la consigne. Aucun envoi.")
        x = dict(tache=tache, minute=minute, duree=duree, jour=jour,
                 auteur=auteur, personne=IDS.personne(c, nom))
        if medecin:
            x.update(medecin=IDS.personne(c, medecin), patient=IDS.personne(c, noms[0]))
        _verifier(c, nom, x, g)
        if any(m["ordre"].get("action") == "planifier" and chevauche(m["ordre"]["creneau"], x)
               for m in g["messages"]):
            raise Interdit("Une consigne en route occupe déjà ce créneau.")
        canal, delai = Q.verifier_canal(c, nom, plan, lecture=True)
        if jour is not None and debut(x) + duree <= INT.minute(c) + delai:
            raise Interdit("Le messager n’arriverait pas à temps.")
        envois.append((nom, x, canal, delai))

    numero = IDS.allouer(c.societe, "service-", "numero_service")
    for nom, x, canal, delai in envois:
        x["id"] = numero
        o = dict(quoi="consigne", action="planifier", creneau=x)
        if delai:
            _avis(c, nom, x, "Envoyé", canal)
            Q._differer_consigne(c, nom, o, canal, delai)
        else:
            Q._inscrire_consigne(c, nom, o, canal)


def retirer(c, nom, numero):
    """Le retrait d'un rendez-vous concerne le médecin et le patient."""
    from . import quarts as Q
    groupe = [x for x in connus(c) if x["id"] == numero]
    cibles = [x for x in groupe if x["nom"] == nom]
    if not cibles:
        raise Interdit("Cette activité n’est plus au programme.")
    if cibles[0].get("medecin"):
        cibles = groupe
    for x in cibles:
        Q.verifier_canal(c, x["nom"], lecture=True)
        if OP.capacite(c, x["nom"]) <= 0 or x["etat"] != "Reçu":
            raise Interdit("Le retrait ne peut pas être transmis à tout le groupe.")
    for x in cibles:
        Q._transmettre_consigne(c, x["nom"], "deprogrammer", {"creneau": x})


def connus(c):
    """Le dernier accusé du titulaire, jamais la file ou l’état de santé réel."""
    auteur, maintenant = IDS.personne(c), INT.minute(c)
    noms = {IDS.personne(c, n): n for n in [c.capitaine["nom"], *c.equipage]}
    connus = {}
    for avis in c.vie.get("journal_recu", ()):
        x = avis.get("planning")
        if not x or avis.get("capitaine_id") != auteur or x["personne"] not in noms:
            continue
        if x["jour"] is not None and debut(x) + x["duree"] <= (c.jour - 1) * JOUR:
            continue
        cle = x["id"], x["personne"]
        if x["etat"] == "Retiré":
            connus.pop(cle, None)
        else:
            connus[cle] = dict(x, nom=noms[x["personne"]], date=avis["date"], canal=avis["canal"],
                               en_plage=actif(x, maintenant))
    return sorted(connus.values(), key=lambda x: (x["minute"], x["nom"]))


def nettoyer(c, nom, g):
    if g.get("planning"):
        g["planning"] = [x for x in g["planning"] if x["personne"] == IDS.personne(c, nom)
                         and (x["jour"] is None or debut(x) + x["duree"] > INT.minute(c))]


def courant(c, g):
    if g.get("planning"):
        t = INT.minute(c)
        return next((x for x in g["planning"] if actif(x, t)), None)


def limite(c, pas):
    """Ne pas engloutir un début, une livraison ou une fin dans un grand pas."""
    if pas == 1:
        return 1
    t = INT.minute(c)
    for g in c.vie["quarts"]["gens"].values():
        if (g["ordre"] or {}).get("quoi") == "aller" or any("creneau" in m["ordre"] for m in g["messages"]):
            return 1
        for x in g.get("planning", ()):
            if actif(x, t):
                return 1
            attente = debut(x) - t
            if x["jour"] is None:
                attente %= JOUR
            if attente > 0:
                pas = min(pas, attente)
    return pas


def consultation(plan):
    """Point de rencontre dans une infirmerie en état de servir."""
    from . import quarts as Q
    for tuile, objet in plan.tuiles.get("medical", ()):
        if objet["etat"] >= Q.MARCHE:
            for case in plan.pres(tuile):
                return {case}
    return set()


def effectuer(c, plan, nom, g, x):
    """Un créneau ne dispense ni du trajet, ni d'un local, ni d'aptitude."""
    from . import quarts as Q
    k = x["tache"]
    if plan.besoins is None:
        plan.besoins = V.besoins(c)
    if (x["personne"] != IDS.personne(c, nom) or k not in plan.besoins
            or Q.allure(c, nom, k) <= 0 or SE.heures(c, nom) <= 0):
        g["fait"] = "activité en attente"
        return
    if not x.get("medecin"):
        Q._travailler(c, plan, nom, g, k, plan.dt, seance=x["id"])
        return
    salle = consultation(plan)
    # Même règle quelle que soit la place des deux personnes dans le tour.
    if salle and (tuple(g["case"]) not in salle or g.get("marche_deja")):
        plan.trajets_visite.add(nom)
    if not salle or not Q._aller(plan, g, salle):
        g["fait"] = "attend un local accessible" if not salle else "va à l’infirmerie"
        return
    g["fait"] = "à l’infirmerie"
    if x["personne"] != x["medecin"] or x.get("examine"):
        return
    patient = IDS.membre(c, x["patient"])
    if x["patient"] == IDS.personne(c):
        patient = c.capitaine["nom"]
    autre = c.vie["quarts"]["gens"].get(patient)
    if (nom in plan.trajets_visite or patient in plan.trajets_visite
            or not autre or autre.get("marche_deja") or autre["case"] != g["case"]
            or autre["ordre"] or BR.protege(c, patient)
            or autre.get("besoin") or autre.get("soin") or OP.capacite(c, nom) <= 0
            or (courant(c, autre) or {}).get("id") != x["id"]):
        return
    g["fait"] = "en consultation"
    x["minutes"] = x.get("minutes", 0) + plan.dt
    if x["minutes"] >= 10:
        INF.examiner(c, nom, patient, communique=False)
        x["examine"] = True
        x["minutes"] = 0


def designation(c, d):
    """Le plan d'alerte n'est consulté qu'au prochain appel aux postes."""
    q = c.vie["quarts"]
    if BR.etat(c):
        raise Interdit("Les postes sont tenus. Ordonnez une relève.")
    poste, periode, nom = d.get("poste"), d.get("periode"), d.get("nom")
    if not isinstance(poste, str) or poste not in postes() or periode not in (*ROULEMENT, "permanent"):
        raise Interdit("Poste ou plage inconnu.")
    tableau = q.get("veille_postes", {})
    if nom:
        if not isinstance(nom, str) or nom not in c.equipage or not IDS.personne(c, nom):
            raise Interdit("Cette personne ne figure pas au rôle.")
        if (c.equipage[nom]["specialite"] == "medecine" or c.postes.get("medecin") == nom) and poste != "infirmerie":
            raise Interdit("La veille médicale reste à l’infirmerie.")
        if poste == "infirmerie" and c.equipage[nom]["specialite"] != "medecine" and c.postes.get("medecin") != nom:
            raise Interdit("Choisissez le personnel médical.")
        for k, plages in tableau.items():
            for p, identifiant in plages.items():
                if p != periode and "permanent" not in (p, periode):
                    continue
                if k == poste and p != periode:
                    raise Interdit("Retirez d’abord la désignation qui recouvre cette plage.")
                if k != poste and identifiant == IDS.personne(c, nom):
                    raise Interdit("Cette personne est déjà prévue à un autre poste.")
        q.setdefault("veille_postes", {}).setdefault(poste, {})[periode] = IDS.personne(c, nom)
    else:
        tableau.get(poste, {}).pop(periode, None)


def postes():
    return {k: v[0] for k, v in BR.PUPITRES.items()} | {
        "infirmerie": "infirmerie", "sas": "sas", "avaries": "avaries"}


def reserver_postes(c, valides, affectations):
    q = c.vie.get("quarts", {})
    plage_actuelle = quart(q.get("minute", 0))
    for k, plages in q.get("veille_postes", {}).items():
        nom = IDS.membre(c, plages.get("permanent") or plages.get(plage_actuelle))
        if nom not in valides or nom in affectations:
            continue
        if k in BR.PUPITRES:
            titre, _, _, lieux = BR.PUPITRES[k]
            affectations[nom] = k, titre, lieux
        elif k in ("sas", "avaries"):
            affectations[nom] = None, *(BR.AVARIES if k == "avaries" else BR.EQUIPES["combat"])


def vue(c):
    q = c.vie["quarts"]
    # Les heures affichées proviennent du rôle public, pas des limitations du corps.
    h = V.RYTHMES[c.vie["rythme"]]
    service = c.vie.get("service", {})
    heures = {}
    for nom in [c.capitaine["nom"], *c.equipage]:
        prevu = h
        if nom in c.equipage and c.mission:
            plus = service.get("plus", {}).get(SE.service_de(c, nom), 0)
            prevu = SE.RELACHE if c.jour == service.get("relache") else max(SE.RELACHE, min(SE.PLAFOND, h + plus))
        heures[nom] = prevu
    sanctions = [dict(a["sanction"], jour=a["jour_decision"]) for a in c.vie.get("journal_recu", ())
                 if a.get("sanction") and a.get("capitaine_id") == IDS.personne(c)
                 and a["sanction"]["fin"] > c.jour]
    return {"planning": connus(c), "heures": heures, "roulement": ROULEMENT,
            "services": {k: {"service": V.TACHES[k]["service"], "geste": V.TACHES[k]["geste"]}
                         for k in V.besoins(c)},
            "mess": dict(repas.HORAIRES), "sanctions": sanctions, "postes": postes(),
            "veille": {k: {p: IDS.membre(c, i) for p, i in plages.items()}
                       for k, plages in q.get("veille_postes", {}).items()}}
