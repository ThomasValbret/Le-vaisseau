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
            texte = f"En formation, on a étudié ce dossier de {H.date(fait['mois'])}. {source['extrait']}"
            PN.retenir(fiche, "etudie", source, texte, lecture, axe, 1, annee=annee)


def _lecon(fiche, source):
    return max(LECONS[source["type"]], key=lambda x: PN.valeur(fiche, x[0]))


def transmettre_exercice(c, maitre, eleve):
    """Pendant une leçon réussie, raconter un exemple connu, sans relire le monde."""
    from . import temoignages as TEM
    a, b = c.equipage[maitre], c.equipage[eleve]
    if (maitre == eleve or a["specialite"] != b["specialite"]
            or not disponible(c, maitre, parole=True) or not disponible(c, eleve, parole=True)):
        return
    quarts = c.vie.get("quarts")
    if quarts is not None:
        postes = quarts["gens"]
        if not postes[maitre].get("case") or postes[maitre]["case"] != postes[eleve]["case"]:
            return
    connus = {x["source"]["reference"] for _, x in PN.souvenirs(b)}
    for i, cours in PN.souvenirs(a):
        sujet = cours["source"]
        if cours["genre"] != "etudie" or "extrait" not in sujet or sujet["reference"] in connus:
            continue
        # Le formateur partage l'exemple, pas son avis intime ni ses autres souvenirs.
        source = {k: sujet[k] for k in ("reference", "mois_fait", "type", "extrait")}
        source.update(formateur=a["personne_id"], exercice=i)
        texte = f"{maitre} m'a parlé en formation de {H.date(source['mois_fait'])}. {source['extrait']}"
        TEM.verser_document(c, "confidences", f"formation:{a['personne_id']}:{i}",
                            "exercice_rapporte", {"source": maitre, "auteur": a["personne_id"],
                                                 "canal": "formation", "texte": texte},
                            destinataire=TEM.adresse_personnelle(c, eleve))
        axe, lecture = _lecon(b, source)
        PN.retenir(b, "rapporte", source, texte, lecture, axe, 1, date=horloge.instant_du_pas(c))
        return


def logement(c, fiche, foyer):
    """Un contrat crée une attache. Il ne prouve ni voyage ni résidence continue."""
    lieu = foyer["lieu"]
    source = {"reference": "foyer", "lieu": lieu, "jour": foyer["depuis"], "type": foyer["type"]}
    ancien = next((s["source"]["lieu"] for _, s in reversed(list(PN.souvenirs(fiche)))
                   if s["source"]["reference"] == "foyer"), None)
    precision = H.SUR.get("ONU" if lieu == "Terre" else lieu, f"à {lieu}")
    texte = f"J'ai pris un logement {precision}."
    if ancien and lieu != ancien:
        source["precedent"] = ancien
        texte += f" Avant, j'en avais un {H.SUR.get('ONU' if ancien == 'Terre' else ancien, 'à ' + ancien)}."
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
        precision = H.SUR.get("ONU" if lieu == "Terre" else lieu, f"à {lieu}")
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
    for cas in cours.get("programme", ()):
        axe, lecture = _lecon(fiche, cas)
        texte = f"Pendant le cours « {titre} », on a étudié ce cas de {H.date(cas['mois_fait'])}. {cas['extrait']}"
        PN.retenir(fiche, "etudie", {**cas, "mode": mode}, texte, lecture,
                   axe, 1, date=horloge.instant_du_pas(c))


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
    texte = "J'ai reçu des nouvelles de mes proches. " + pli["texte"]
    PN.retenir(PE.de(c, nom), "rapporte", source, texte,
               "Je comprends ceux qui demandent à rentrer.", "solidarite", 1,
               date=horloge.instant_du_pas(c))
