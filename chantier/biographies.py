"""Expériences privées de la fiche de personnalité, aux frontières des actes.

Le monde porte les événements, les familles portent les gestes et le registre
des témoignages porte les observations. Ici on conserve ce qu'une personne en
a retenu. Un dossier ou une reprise ne déclenche jamais une acquisition.
"""
from . import histoire as H, horloge, identifiants as IDS, personnalites as PN, personnes as PE, sante


def disponible(c, nom, *, parole=False):
    """Le modèle par journées peut ne pas avoir de corps. En quarts, il en faut un."""
    if (nom != c.capitaine["nom"] and nom not in c.equipage
            or not IDS.personne(c, nom) or nom in c.perso["absents"]):
        return False
    corps = sante.corps(c, nom)
    quarts = c.vie.get("quarts")
    if quarts is not None and (nom not in quarts["gens"] or corps is None):
        return False
    if corps is None:
        return True
    if corps.get("decede") or corps.get("hors_bord"):
        return False
    cap = sante.capacites(c, nom)
    return (sante.signes(c, nom)["etat"] != "inconscient"
            and cap["cognition"] > 0 and cap["memoire"] > 0
            and (not parole or cap["communication"] > 0))


def geste_familial(c, observation, numero):
    """Consommer le premier accompagnement attesté de ce binôme, une seule fois."""
    adulte, enfant = observation["observateur"], observation["sujet"]
    ref = observation["fondement"]
    if (observation["aspect"] != "geste_familial" or observation["signal"] != "accompagnement"
            or not isinstance(ref, str) or not ref.startswith("familles:")
            or observation["date"] != horloge.instant_du_pas(c) or adulte == enfant):
        return
    nom = c.capitaine["nom"] if adulte == IDS.personne(c) else IDS.membre(c, adulte)
    if not nom or not disponible(c, nom):
        return
    fiche = c.capitaine if adulte == IDS.personne(c) else c.equipage[nom]
    if any(x["source"].get("enfant") == enfant for _, x in PN.souvenirs(fiche)):
        return
    # Avant composition avec S4, aucune pièce familiale n'est disponible.
    try:
        from .parcours_familiaux import parcours
    except ModuleNotFoundError as erreur:
        if erreur.name != __package__ + ".parcours_familiaux":
            raise
        return
    for acte in parcours(c, adulte):
        if (acte["reference"] == ref and acte["date"] == observation["date"]
                and acte["type"] == "accompagnement" and acte["role"] == "aidant"
                and acte["participants"].get("aidant") == adulte
                and acte["participants"].get("enfant") == enfant):
            source = {"reference": ref, "role": "aidant", "enfant": enfant,
                      "observation": numero, "coque": acte["coque"]}
            # Pas de confidence automatique, même sur demande d'entretien.
            axe = "solidarite" if PN.valeur(fiche, "solidarite") >= PN.valeur(fiche, "securite") else "securite"
            PN.retenir(fiche, "vecu", source, "Premier accompagnement de cet enfant.",
                       None, axe, 1, date=acte["date"])
            return


# Exercices de spécialité de l'équipage initial. Le cas étudié est un fait
# public du monde généré, jamais une présence imputée sur les lieux du fait.
PROGRAMMES = {
    "machines": {"accident", "penurie"}, "intendance": {"penurie", "embargo", "traite"},
    "navigation": {"secours", "refugies", "embargo"}, "medecine": {"refugies", "secours"},
    "transmissions": {"secours", "traite", "chute"}, "securite": {"accident", "refugies", "chute"},
    "armement": {"embargo", "traite"}, "science": {"accident", "penurie"},
}

# Il y a plusieurs enseignements défendables d'un même cas.
LECONS = {
    "accident": (("securite", "Je veux pouvoir isoler une réserve avant de perdre les autres."),
                 ("solidarite", "Je voudrais former aussi les autres services aux réparations.")),
    "penurie": (("equite", "Je veux qu'on puisse vérifier qui reçoit quoi."),
                ("securite", "Je préfère immobiliser une réserve, même si cela coûte.")),
    "refugies": (("solidarite", "Je veux garder des places pour les familles en transit."),
                 ("securite", "Je veux savoir combien de personnes nous pouvons abriter sans manquer d'air.")),
    "secours": (("solidarite", "J'aimerais pouvoir partir dès le premier appel."),
                ("securite", "Je veux d'abord être sûr qu'on pourra ramener les secours.")),
    "embargo": (("autonomie", "Je veux qu'un atelier puisse se passer de son fournisseur."),
                ("institutions", "Je voudrais négocier des garanties avant le prochain départ.")),
    "traite": (("institutions", "Je veux faire respecter les accords entre ports."),
               ("verite", "Je voudrais que les équipages puissent lire les clauses.")),
    "chute": (("autonomie", "Je préfère laisser les équipes locales décider."),
              ("verite", "Je tiens à garder les ordres signés, même quand les responsables changent.")),
    "convention_ecole": (("institutions", "Je voudrais négocier une place pour nos apprentis."),
                         ("autonomie", "Je veux qu'on puisse former la relève à bord.")),
    "apprentissage": (("solidarite", "Je voudrais ouvrir notre atelier aux apprentis."),
                      ("securite", "Je veux contrôler l'établi avant de confier l'outil.")),
    "reemploi": (("autonomie", "Je veux savoir réparer avec le métal qu'il nous reste."),
                 ("securite", "Je veux pouvoir retracer la provenance des pièces.")),
    "retrait_ecole": (("equite", "Je tiens à ce que les apprentis puissent finir leur année."),
                      ("autonomie", "Je préfère travailler avec plusieurs écoles.")),
}


def formation_initiale(c):
    """Générer le travail sur archives avant le premier embarquement, jamais à l'import.

    L'école et la promotion viennent du dossier existant.
    Le choix des exercices est procédural. Ni un séjour sur place ni une
    connaissance des causes privées n'en découlent.
    """
    from . import dossiers
    archives = c.monde["faits"][:c.societe["depart"]]
    for nom, fiche in [(c.capitaine["nom"], c.capitaine), *c.equipage.items()]:
        ident = fiche["personne_id"]
        metier = fiche["specialite"]
        promotion = dossiers.promotion(c, nom, fiche)
        if not fiche.get("ecole") or not promotion:
            continue
        ecole, annee = promotion
        connus = {x["source"]["reference"] for _, x in PN.souvenirs(fiche)}
        for fait in archives:
            if (fait["type"] not in PROGRAMMES.get(metier, ()) or fait.get("secret")
                    or not fiche["naissance"] < H.annee(fait["mois"]) < annee):
                continue
            ref = "monde:" + str(fait["id"])
            if ref in connus or H.tirage(c.graine, ident, "exercice", fait["id"]) % 3:
                continue
            source = {"reference": ref, "mois_fait": fait["mois"], "ecole": ecole,
                      "formation": metier, "type": fait["type"], "extrait": H.texte(c.monde, fait)}
            axe, lecture = _lecon(fiche, source)
            texte = f"En formation, on a étudié ce dossier ({H.date(fait['mois'])}). {source['extrait']}"
            PN.retenir(fiche, "etudie", source, texte, lecture, axe, 1, annee=annee)


def _lecon(fiche, source):
    return max(LECONS[source["type"]], key=lambda x: PN.valeur(fiche, x[0]))


def _cas(sujet):
    """Seul l'exemple circule. L'école, les autres élèves et les opinions restent privés."""
    return {k: sujet[k] for k in ("reference", "mois_fait", "type", "extrait")}


def _recu_exercice(cours, documents):
    """Retrouver la remise à ce formateur sans consulter le dossier de son maître."""
    sujet = cours["source"]
    auteur, exercice = sujet.get("formateur"), sujet.get("exercice")
    if not auteur or exercice is None:
        return None
    ref = f"formation:{auteur}:{exercice}"
    for doc in documents:
        if (doc["nature"] != "exercice_rapporte" or doc["reference"] != ref
                or doc["date"] != cours["date"]):
            continue
        d = doc["donnees"]
        if (not d.get("source") or d.get("auteur") != auteur or d.get("canal") != "formation"
                or d.get("texte") != cours["texte"]):
            continue
        # Les reçus de C n'avaient que le texte de la première transmission.
        if "cas" not in d:
            ancien = (f"En formation, {d['source']} m'a raconté cet épisode "
                      f"({H.date(sujet['mois_fait'])}). {sujet['extrait']}")
            if ancien != cours["texte"]:
                continue
        elif d["cas"] != _cas(sujet):
            continue
        return {"genre": "rapporte", "reference": ref, "date": doc["date"]}


def _exercice(c, maitre, connus, date):
    """Préférer une étude personnelle, puis les récits professionnels attestés."""
    from . import temoignages as TEM
    racontes = []
    for i, cours in PN.souvenirs(c.equipage[maitre]):
        sujet = cours["source"]
        if ("extrait" not in sujet or sujet["reference"] in connus
                or sujet.get("type") not in LECONS or cours.get("date", 0) > date):
            continue
        if cours["genre"] == "etudie":
            precision = "date" if "date" in cours else "annee"
            return i, sujet, {"genre": "etudie", precision: cours[precision]}
        if cours["genre"] == "rapporte" and "date" in cours:
            racontes.append((i, cours))
    if racontes:
        docs = TEM.documents(c, "confidences", TEM.adresse_personnelle(c, maitre))
        for i, cours in racontes:
            if recu := _recu_exercice(cours, docs):
                return i, cours["source"], recu


def eleves_a_portee(c, maitre, eleves):
    """Portée d'une démonstration de métier parmi les personnes disponibles."""
    ident = IDS.personne(c, maitre)
    eleves = [n for n in eleves if IDS.personne(c, n) != ident]
    quarts = c.vie.get("quarts")
    if quarts is None:
        return eleves
    from . import quarts as Q
    postes = quarts["gens"]
    case = postes[maitre].get("case")
    if not case:
        return []
    places = Q.cases_contact(c, case)
    return [n for n in eleves if tuple(postes[n].get("case") or ()) in places]


def transmettre_exercice(c, maitre, eleve):
    """À la leçon réussie, transmettre un seul exemple, jamais les avis privés."""
    from . import temoignages as TEM
    a, b = c.equipage.get(maitre), c.equipage.get(eleve)
    if not a or not b or a["specialite"] != b["specialite"] or a.get("personne_id") == b.get("personne_id"):
        return
    for nom, fiche in ((maitre, a), (eleve, b)):
        ident = fiche.get("personne_id")
        if (not ident or IDS.personne(c, nom) != ident or (fiche.get(PN.CLE) or {}).get("personne_id") != ident
                or not disponible(c, nom, parole=True)):
            return
    if not eleves_a_portee(c, maitre, [eleve]):
        return
    date = horloge.instant_du_pas(c)
    connus = {x["source"]["reference"] for _, x in PN.souvenirs(b)}
    choix = _exercice(c, maitre, connus, date)
    if choix is None:
        return
    i, sujet, fondement = choix
    cas = _cas(sujet)
    source = dict(cas, formateur=a["personne_id"], exercice=i)
    relais = fondement["genre"] == "rapporte"
    geste = "m'a transmis un exemple qu'on lui avait raconté" if relais else "m'a raconté cet épisode"
    texte = f"En formation, {maitre} {geste} ({H.date(cas['mois_fait'])}). {cas['extrait']}"
    reference = f"formation:{a['personne_id']}:{i}"
    TEM.verser_document(c, "confidences", reference, "exercice_rapporte",
                        {"source": maitre, "auteur": a["personne_id"], "canal": "formation",
                         "texte": texte, "cas": cas, "fondement": fondement},
                        destinataire=TEM.adresse_personnelle(c, eleve))
    axe, lecture = _lecon(b, source)
    PN.retenir(b, "rapporte", source, texte, lecture, axe, 1, date=date)
    if relais:
        # L'acte vécu est la passation, pas l'événement rapporté.
        lien = {"reference": reference, "eleve": b["personne_id"], "souvenir": i}
        if PN.valeur(a, "solidarite") > PN.valeur(a, "verite"):
            axe, lecture = "solidarite", "Je veux que les nouveaux puissent apprendre comme moi."
        else:
            axe, lecture = "verite", "Je tiens à dire quand je n'ai pas vu le dossier moi-même."
        PN.retenir(a, "vecu", lien, f"J'ai transmis à {eleve} un exemple qu'on m'avait raconté.",
                   lecture, axe, 1, date=date)


def _sur(lieu):
    return H.SUR.get("ONU" if lieu == "Terre" else lieu, f"à {lieu}")


def logement(c, fiche, foyer):
    """Un contrat crée une attache. Il ne prouve ni voyage ni résidence continue."""
    lieu = foyer["lieu"]
    source = {"reference": "foyer", "lieu": lieu, "jour": foyer["depuis"], "type": foyer["type"]}
    ancien = next((s["source"]["lieu"] for _, s in reversed(list(PN.souvenirs(fiche)))
                   if s["source"]["reference"] == "foyer"), None)
    texte = f"J'ai pris un logement {_sur(lieu)}."
    if ancien and lieu != ancien:
        source["precedent"] = ancien
        texte += f" Avant, j'en avais un {_sur(ancien)}."
    partage = PN.valeur(fiche, "solidarite") > PN.valeur(fiche, "autonomie")
    lecture = "Je voudrais pouvoir y recevoir les collègues." if partage else "Je tiens à avoir un endroit à moi."
    # La transaction seule ne change pas une conviction.
    PN.retenir(fiche, "vecu", source, texte, lecture, "solidarite" if partage else "autonomie",
               0, date=horloge.instant_du_pas(c))


def programme(c, cle):
    """Les pièces publiques retenues à l'inscription, sans acquisition anticipée.

    L'école étudie les précédents de sa région. L'élève n'est ni signataire
    ni nécessairement sur place. Un ancien cours ne reçoit pas de programme
    rétroactif en ouvrant la sauvegarde.
    """
    sujets = {
        "brevet": ("apprentissage", "reemploi"),
        "chantier_naval": ("apprentissage", "reemploi"),
        "droit": ("convention_ecole", "retrait_ecole"),
        "commandement": ("convention_ecole", "retrait_ecole"),
    }
    if cle not in sujets:
        return []
    try:
        from societe.origines import contextes
    except ModuleNotFoundError as erreur:
        if erreur.name != "societe.origines":
            raise
        return []
    dossiers = contextes(c.societe, c.monde, debut=0, fin=c.monde["mois"], region=c.lieu)
    return [{"reference": d["reference"], "mois_fait": d["mois"], "type": d["type"],
             "extrait": d["texte"], "habitat": d["habitat"], "region": d["region"],
             "institutions": d["institutions"], "formation": cle}
            for d in dossiers if d["type"] in sujets[cle] and d["visibilite"] == "publique"]


def diplome(c, fiche, cle, titre, cours):
    """Le diplôme est délivré, même si le titulaire est encore à terre."""
    mode = cours.get("mode", "place")
    if mode == "place":
        lieu = cours["lieu"]
        precision = _sur(lieu)
    else:
        lieu, precision = None, "à distance"
    source = {"reference": "diplome:" + cle, "mode": mode, "lieu": lieu}
    axe, lecture = {
        "secourisme": ("solidarite", "Je veux participer aux secours."),
        "temoin": ("verite", "Je veux pouvoir répondre de mes propres observations."),
        "chantier_naval": ("autonomie", "Je voudrais pouvoir réparer sans retourner au chantier."),
        "droit": ("equite", "Je veux que chacun puisse défendre sa part."),
        "commandement": ("institutions", "Je veux prendre la responsabilité d'une équipe."),
    }.get(cle, ("autonomie", "J'aimerais travailler sans supervision."))
    PN.retenir(fiche, "etudie", source, f"J'ai suivi la formation « {titre} » {precision}.",
               lecture, axe, 1, date=horloge.instant_du_pas(c))
    date = horloge.instant_du_pas(c)
    recits = {s["source"]["reference"]: (i, s) for i, s in PN.souvenirs(fiche)
              if s["genre"] == "rapporte" and "formateur" in s["source"] and s["date"] <= date}
    for cas in cours.get("programme", ()):
        axe, lecture = _lecon(fiche, cas)
        texte = f"Pendant le cours « {titre} », on a étudié ce cas ({H.date(cas['mois_fait'])}). {cas['extrait']}"
        source = dict(cas, mode=mode)
        if cas["reference"] in recits:
            i, recit = recits[cas["reference"]]
            source["recit_anterieur"] = i
            if recit["source"]["extrait"] == cas["extrait"]:
                lecture = "Je reconnais l'exemple qu'on m'avait raconté. " + lecture
            else:
                lecture = "Le récit et le dossier diffèrent. Je voudrais vérifier les deux versions."
                axe = "verite"
        PN.retenir(fiche, "etudie", source, texte, lecture, axe, 1, date=date)


def lien(c, a, b, tache, geste, *, amis):
    """Les deux participants peuvent tirer des leçons différentes de leur travail."""
    if a == b or not all(disponible(c, nom) for nom in (a, b)):
        return
    for nom, autre in ((a, b), (b, a)):
        fiche = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
        source = {"reference": "liens:" + tache, "autre": IDS.personne(c, autre), "amis": amis}
        if amis:
            texte = f"Avec {autre}, on a appris à se faire confiance en travaillant ensemble."
            lecture = f"Je voudrais qu'on continue à {geste} ensemble."
            axe = "solidarite"
        else:
            texte = f"Depuis notre différend, {autre} et moi ne nous parlons plus."
            if PN.valeur(fiche, "conciliation") > PN.valeur(fiche, "memoire_griefs"):
                axe, lecture = "equite", "J'aimerais qu'un tiers nous écoute tous les deux."
            else:
                axe, lecture = "autonomie", "Je préfère qu'on nous laisse travailler séparément."
        PN.retenir(fiche, "vecu", source, texte, lecture, axe, 1, date=horloge.instant_du_pas(c))


def reponse(c, nom, demande, oui):
    if not disponible(c, nom):
        return
    source = {"reference": "demande:" + demande["cle"], "jour": demande["jour"],
              "commandant": IDS.personne(c), "accord": oui}
    texte = "On a accepté ma demande." if oui else "On a refusé ma demande."
    lecture = "Je me sens soutenu par le bord." if oui else "Je compte moins sur la hiérarchie."
    PN.retenir(c.equipage[nom], "vecu", source, texte, lecture, "institutions",
               1 if oui else -1, date=horloge.instant_du_pas(c))


def promesse(c, nom, engagement, port):
    """Le retour se constate à bord, sans en déduire ce qui se passe à terre."""
    tenu = port is not None
    source = {"reference": "promesse:" + engagement["cle"], "jour": engagement["date"],
              "promis_par": engagement["destinataire"], "port": port}
    texte = f"Nous étions à quai ({port}) le jour convenu." if tenu else "Nous étions en vol le jour convenu."
    lecture = "On a tenu parole." if tenu else "On m'avait promis de rentrer à temps."
    PN.retenir(PE.de(c, nom), "vecu", source, texte, lecture, "institutions",
               1 if tenu else -1, date=horloge.instant_du_pas(c))


def nouvelle(c, nom, pli):
    """Le souvenir porte la date de remise, le message conserve sa provenance."""
    source = {k: pli[k] for k in ("reference", "jour", "emission", "source", "canal")}
    texte = f"Mes proches m'ont écrit « {pli['texte']} »."
    PN.retenir(PE.de(c, nom), "rapporte", source, texte,
               "Je comprends ceux qui demandent à rentrer.", "solidarite", 1,
               date=horloge.instant_du_pas(c))
