"""Historique K0 : faits passés et documents effectivement reçus.

Les systèmes métier restent seuls propriétaires des états vivants.
Aucune lecture publique ne parcourt les faits privés. Pas d'horloge locale.
"""
from copy import deepcopy
from . import horloge as HOR
from . import identifiants as IDS

CLE = "historique_temoignages"
DOCUMENTS_PRIVES = ("depeches", "confidences", "inspections", "occasions", "avis_second",
                    "relations_rapportees", "vivres", "radio", "courrier")


def _ecrire(c):
    return c.vie.setdefault(CLE, {"version": 1, "faits": [], "rapports": {}})


def _lire(c):
    return c.vie.get(CLE, {})


def fait(c, fournisseur, reference, nature, donnees):
    """Appelé par le fournisseur après un acte réel, jamais par un écran.

    Les références identifient le fait chez son fournisseur. Un instantané
    n'est pas une nouvelle autorité, ni une preuve accessible à quiconque.
    """
    r = {"fournisseur": fournisseur, "reference": reference, "nature": nature,
         "date": HOR.instant_du_pas(c), "donnees": deepcopy(donnees)}
    _ecrire(c)["faits"].append(r)


def observer(c, observateur, sujet, aspect, *, libelle, signal, perception,
             interpretation, certitude, fondement, perime_a=None):
    """Un fournisseur atteste un signal accessible à une personne précise.

    Le signal, ce qui en a été perçu et l'affirmation retenue peuvent diverger.
    Le fournisseur règle accès, compétence et durée de validité.
    """
    date = HOR.instant_du_pas(c)
    if not observateur or not sujet or not aspect or not fondement or not 0 <= certitude <= 1:
        raise ValueError("Observation sans identité, fondement ou certitude valide.")
    if perime_a is not None and perime_a <= date:
        raise ValueError("La fin de validité doit suivre l'observation.")
    observations = _ecrire(c).setdefault("observations", [])
    observations.append(deepcopy({"observateur": observateur, "sujet": sujet, "aspect": aspect, "date": date,
                                  "libelle": libelle, "signal": signal, "perception": perception,
                                  "interpretation": interpretation, "certitude": certitude,
                                  "fondement": fondement, "perime_a": perime_a}))
    if aspect == "geste_familial":
        from . import biographies
        biographies.geste_familial(c, observations[-1], len(observations))
    return len(observations)


def _piece(c, collection, reference):
    pieces = _lire(c).get(collection, ())
    if not 1 <= reference <= len(pieces):
        raise ValueError("Référence de connaissance inconnue.")
    return pieces[reference - 1]


def decider_transmission(c, observation, auteur, destinataire, *, source, canal):
    """Décision de partager une observation personnelle, sans émission."""
    doc = _piece(c, "observations", observation)
    if doc["observateur"] != auteur or not destinataire or not source or not canal:
        raise ValueError("Transmission sans auteur habilité, destinataire ou canal.")
    transmissions = _ecrire(c).setdefault("transmissions", [])
    transmissions.append({"observation": observation, "auteur": auteur, "destinataire": destinataire,
                           "source": source, "canal": canal, "decision": HOR.instant_du_pas(c)})
    return len(transmissions)


def emettre(c, reference, delai):
    """Le canal atteste le départ et son délai minimal, en secondes mondiales."""
    t = _piece(c, "transmissions", reference)
    date = HOR.instant_du_pas(c)
    if type(delai) is not int or delai < 0 or "emission" in t or date < t["decision"]:
        raise ValueError("Émission ou délai invalide.")
    t.update(emission=date, arrivee_possible=date + delai)


def clore_transmission(c, reference, *, recue):
    """Le fournisseur atteste la livraison ou la perte. Rejouer est sans effet."""
    t = _piece(c, "transmissions", reference)
    if "reception" in t or "perte" in t:
        return False
    date = HOR.instant_du_pas(c)
    if "emission" not in t or date < t["emission"] or recue and date < t["arrivee_possible"]:
        raise ValueError("Cette transmission ne peut pas être close maintenant.")
    t["reception" if recue else "perte"] = date
    return True


def vue_connaissances(c):
    """Affirmations visibles du capitaine, enrichies par les seules pièces accessibles."""
    capitaine = IDS.personne(c)
    if capitaine is None:
        return []
    date = HOR.instant_du_pas(c)
    donnees = _lire(c)
    observations = donnees.get("observations", ())
    visibles = [(o, {"statut": "vu"}) for o in observations if o["observateur"] == capitaine]
    for t in donnees.get("transmissions", ()):
        if t["destinataire"] == capitaine and "reception" in t:
            visibles.append((observations[t["observation"] - 1],
                             {"statut": "rapporté", **{k: t[k] for k in ("source", "canal", "emission", "reception")}}))
    comparables = {}
    for o, _ in visibles:
        cle = o["sujet"], o["aspect"], o["date"]
        comparables.setdefault(cle, []).append(o["interpretation"])
    resultats = []
    for o, vue in visibles:
        cle = o["sujet"], o["aspect"], o["date"]
        vue.update({k: o[k] for k in ("libelle", "aspect", "date", "interpretation", "certitude", "fondement")})
        vue["périmé"] = o["perime_a"] is not None and date >= o["perime_a"]
        vue["contredit"] = any(o["interpretation"] != autre for autre in comparables[cle])
        resultats.append(vue)
    return deepcopy(resultats)


def reprendre_faute(c, f):
    """Avant la mutation d'une faute héritée, garder son dernier état connu.

    La date de commission précise n'est pas inventée. Ne pas répéter cette
    reprise à chaque transition ; les transitions nouvelles sont datées.
    """
    faits = _ecrire(c)["faits"]
    if not any(x["fournisseur"] == "fautes" and x["reference"] == f["id"]
               for x in faits):
        faits.append({"fournisseur": "fautes", "reference": f["id"],
                      "nature": "reprise_ancienne", "date": None,
                      "donnees": deepcopy(f)})


def archiver_faute(c, f, nature):
    """L'état métier de la faute reste maître des sanctions et des preuves."""
    fait(c, "fautes", f["id"], nature, f)


def _versions(c, service):
    archives = _lire(c).get("rapports", {})
    if service in archives:
        return archives[service]
    ancien = c.vie.get("rapports_bord", {}).get(service)
    return [ancien] if ancien else []


def adresse_personnelle(c, nom=None):
    identifiant = IDS.personne(c, nom)
    if identifiant is None:
        raise ValueError("Cette personne n'a pas d'identité attestée.")
    return "personne:" + identifiant


def destine_au_capitaine(c, rapport):
    identifiant = IDS.personne(c)
    return identifiant is not None and rapport.get("capitaine_id") == identifiant


def reprendre_destinataire(c):
    """Reprise de l'ancien mode à noms uniques, pour le capitaine sauvegardé.

    Ni les anciens auteurs ni les personnes absentes ne sont déduits d'un
    homonyme. Si le nom est ambigu, le document reste archivé sans accès.
    """
    nom = c.capitaine["nom"]
    if nom in c.equipage or nom in c.perso["absents"] or any(a["nom"] == nom for a in c.anciens):
        return
    interne = _lire(c)
    rapports = list(c.vie.get("rapports_bord", {}).values())
    for service in interne.get("rapports", {}).values():
        rapports.extend(service)
    for archive in c.vie.get("archives_rapports_bord", ()):
        rapports.extend(archive.get("rapports", {}).values())
    for rapport in (*rapports, *c.vie.get("journal_recu", ())):
        if rapport.get("capitaine") == nom:
            rapport.setdefault("capitaine_id", IDS.personne(c))
    for doc in interne.get("documents", ()):
        if doc.get("destinataire") == "personne:" + nom:
            doc["destinataire"] = adresse_personnelle(c)
    for fiche in c.equipage.values():
        for entree in fiche.get("decouvert", ()):
            if entree.get("destinataire") == nom:
                entree.setdefault("destinataire_id", IDS.personne(c))
    anciens_medicaux = c.vie.get("rapports_medicaux_commandement", {})
    cle_medicale = f"{nom}|{c.capitaine.get('naissance', '')}"
    medical = anciens_medicaux.get(cle_medicale)
    if medical and medical.get("source") and medical.get("capitaine", nom) == nom:
        medical.setdefault("capitaine", nom)
        medical.setdefault("capitaine_id", IDS.personne(c))
        medical.setdefault("auteur", medical["source"])
        medical.setdefault("canal", "non consigné")
        if "date" not in medical:
            medical["date"] = ((medical["jour"] - 1) * 1440 + medical["minute"]) * 60
            medical["precision_date_secondes"] = 60
        _ecrire(c)["rapports"].setdefault("medical", []).insert(0, anciens_medicaux.pop(cle_medicale))
        if not anciens_medicaux:
            del c.vie["rapports_medicaux_commandement"]


def _coque_connue(c):
    from . import flotte as F
    return F.coque_bord(c)


def _origine_bord(c):
    from . import flotte as F
    return {"coque": F.assurer_coque(c), "modele": getattr(c, "modele", None)}


def du_bord(c, document):
    """L'absence de référence n'est jamais une identité commune."""
    ident = _coque_connue(c)
    return ident is not None and document.get("coque") == ident


def libelle_coque(document):
    ident = document.get("coque")
    if ident is None:
        return "coque non attribuée (document ancien)"
    modele = document.get("modele")
    return f"{modele} · {ident}" if modele else ident


def conserver_cache_bord(c):
    """Avant de quitter une coque, garder les anciens reçus encore sans historique.

    Leur provenance manquante reste inconnue : l'acte de transfert ne
    prouve pas sur quelle coque ils avaient été enregistrés.
    """
    for service, rapport in c.vie.get("rapports_bord", {}).items():
        if service not in _lire(c).get("rapports", {}):
            _ecrire(c)["rapports"][service] = [deepcopy(rapport)]


def recevoir_rapport(c, service, rapport):
    """Enregistrer uniquement à la réception attestée par le fournisseur.

    Le fournisseur vérifie présence, canal et capacité du témoin. Une
    observation privée, un ordre émis ou un rapport préparé ne suffisent pas.
    Le cache historique de l'ancien format est conservé sans le réécrire.
    """
    if rapport["capitaine"] != c.capitaine["nom"] or (
            "capitaine_id" in rapport and not destine_au_capitaine(c, rapport)):
        raise ValueError("Le rapport n'est pas destiné au capitaine actuel.")
    if rapport["date"] != HOR.instant_du_pas(c):
        raise ValueError("La réception doit être datée par l'horloge commune.")
    origine = _origine_bord(c)
    if rapport.get("coque") not in (None, origine["coque"]):
        raise ValueError("Ce rapport ne concerne pas la coque occupée.")
    r = {**rapport, **origine, "capitaine_id": IDS.personne(c),
         "auteur_id": IDS.personne(c, rapport["auteur"])}
    archives = _ecrire(c)["rapports"]
    if service not in archives:
        archives[service] = deepcopy(_versions(c, service))
    archives[service].append(deepcopy(r))
    return deepcopy(r)


def rapports_recus(c, service):
    """Versions effectivement reçues par cette personne, en ordre de réception.

    Ne révèle pas l'existence des documents d'un prédécesseur. Une ancienne
    sauvegarde ne gagne pas de savoir à la lecture. Les résultats sont copiés.
    """
    return deepcopy([r for r in _versions(c, service) if destine_au_capitaine(c, r)])


def notices_recues(c, limite=None):
    """Lire le journal reçu existant sans jamais consulter le journal réel."""
    r = [x for x in c.vie.get("journal_recu", ()) if destine_au_capitaine(c, x)]
    return deepcopy(r if limite is None else r[-limite:] if limite > 0 else [])


def archives(c, service, numero=None):
    """Projection terminal des documents reçus, sans accès à la vérité privée.

    Un numéro désigne une version parmi les seuls documents du capitaine.
    Les observations et mesures sont des traces rapportées, pas des diagnostics.
    """
    if service in DOCUMENTS_PRIVES:
        return lire_documents_prives(c, service, numero)
    if service == "journal":
        r = notices_recues(c)
        page = 1 if numero is None else numero
        if page < 1:
            raise ValueError("La page doit être positive.")
        fin = max(0, len(r) - 20 * (page - 1))
        debut = max(0, fin - 20)
        return [f"{i + 1} · {x['date']} s · {x['source']} ({x['canal']}) : {x['texte']}"
                for i, x in enumerate(r[debut:fin], debut)] or ["Aucune notice reçue sur cette page."]
    r = rapports_recus(c, service)
    if numero is None:
        if service == "medical":
            return [f"{i + 1} · {_date_recu_medical(x)} · {x['auteur']} · {libelle_coque(x)}"
                    for i, x in enumerate(r)] or ["Aucun rapport reçu pour ce service."]
        return [f"{i + 1} · {x['date']} s · {x['auteur']} ({x['canal']}) · {libelle_coque(x)}"
                for i, x in enumerate(r)] or ["Aucun rapport reçu pour ce service."]
    if not 1 <= numero <= len(r):
        raise ValueError("Aucun rapport reçu ne porte ce numéro.")
    x = r[numero - 1]
    if service == "medical":
        return _lire_recu_medical(x, numero)
    lignes = [f"{service} · version {numero} · {x['date']} s · {x['auteur']} ({x['canal']})",
              f"Origine : {libelle_coque(x)}." + (" Rapport d'une autre coque ou d'origine incertaine." if not du_bord(c, x) else "")]
    for o in x.get("observations", ()):
        lignes.append(f"{o['case']} · {o['date']} s : feu {'oui' if o['feu'] else 'non'}, "
                      f"dégradation visible {'oui' if o['degrade'] else 'non'}")
    for document in x.get("inspections", ()):
        d = document["donnees"]
        lignes.append(f"Inspection · {d['case']} · {document['date']} s · {d['source']} : {d['texte']}")
    m = x.get("mesures") or {}
    if "vitesse_kms" in m:
        lignes.append(f"{m['date']} s · instrument {m['instrument']} : {m['vitesse_kms']:.2f} km/s")
    if "piles" in m:
        lignes.append(f"{m['date']} s · inventaire local : {len(m['piles'])} pile(s)")
        for p in m["piles"]:
            lignes.append(str(p))
    return lignes


def verser_document(c, fournisseur, reference, nature, donnees, *, destinataire, ancien=False):
    """Trace d'un document ou de son traitement par un fournisseur existant.

    Le destinataire désigne son dossier réel, pas une personne supposée
    informée. Les appréciations sont des documents, jamais des faits vrais
    par construction. Une reprise héritée a une date précise inconnue.
    """
    r = {"fournisseur": fournisseur, "reference": reference, "nature": nature,
         "date": None if ancien else HOR.instant_du_pas(c),
         "destinataire": destinataire, "donnees": deepcopy(donnees)}
    if fournisseur in ("inspections", "vivres") and not ancien:
        r.update(_origine_bord(c))
    _ecrire(c).setdefault("documents", []).append(r)


def documents(c, fournisseur, destinataire):
    """Lecture technique des archives d'un dossier ; le fournisseur en règle l'accès."""
    return deepcopy([r for r in _lire(c).get("documents", ())
                     if r["fournisseur"] == fournisseur and r["destinataire"] == destinataire])


def references_documents(c, fournisseur, destinataire):
    return {r["reference"] for r in _lire(c).get("documents", ())
            if r["fournisseur"] == fournisseur and r["destinataire"] == destinataire}


def recevoir_document_prive(c, fournisseur, reference, nature, texte, source, canal):
    """Réception attestée par l'appelant métier, non par la lecture.

    Le texte reçu est distinct de la vérité privée. Le destinataire est
    une personne, pas le poste de capitaine ni un dossier institutionnel.
    """
    verser_document(c, fournisseur, reference, nature,
                    {"texte": str(texte), "source": source, "canal": canal},
                    destinataire=adresse_personnelle(c))


def documents_prives(c, fournisseur):
    return documents(c, fournisseur, adresse_personnelle(c))


def lire_documents_prives(c, fournisseur, numero=None):
    """Projection des seuls textes effectivement acquis par le capitaine."""
    docs = documents_prives(c, fournisseur)
    if numero is not None and not 1 <= numero <= len(docs):
        raise ValueError("Aucun document reçu ne porte ce numéro.")
    choisis = enumerate(docs, 1) if numero is None else [(numero, docs[numero - 1])]
    return [f"{i} · {d['date']} s · {d['donnees']['source']} ({d['donnees']['canal']}) : "
            f"{d['donnees']['texte']}" + (f" — {libelle_coque(d)}" if fournisseur in ("inspections", "vivres") else "")
            for i, d in choisis] or ["Aucun document reçu."]


def inspections_connues(c, nom):
    """Constats de cette personne, produits uniquement par le travail achevé.

    Ce sont des observations datées, pas des diagnostics actuels. Un autre
    membre du bord ne les reçoit que par le circuit des rapports existant.
    """
    return documents(c, "inspections", adresse_personnelle(c, nom))


def inspections_du_bord(c, nom):
    """Seuls les constats attribués à cette coque entrent dans son compte rendu."""
    return [d for d in inspections_connues(c, nom) if du_bord(c, d)]


def constater_inspection(c, nom, case, type_, texte, *, certitude=1):
    """Le fournisseur d'interventions atteste ici une inspection terminée."""
    tuile = c.vaisseau.dessus(tuple(case))
    composant = IDS.assurer_composant(c.societe, tuile) if tuile and type_ == tuile["type"] else None
    observation = None
    if composant is not None:
        observation = observer(c, IDS.personne(c, nom), composant, "inspection",
                               libelle=f"{type_} en {tuple(case)}", signal="lecture sur place",
                               perception=str(texte), interpretation=str(texte),
                               certitude=certitude,
                               fondement="inspection sur place")
    verser_document(c, "inspections", ",".join(map(str, case)), "constat",
                    {"case": list(case), "type": type_, "texte": str(texte),
                     "composant_id": composant, "observation": observation,
                     "source": nom, "canal": "inspection sur place"},
                    destinataire=adresse_personnelle(c, nom))


def exposer_connaissances(c):
    lignes = []
    for vue in vue_connaissances(c):
        statuts = ", ".join([vue["statut"], *(s for s in ("périmé", "contredit") if vue[s])])
        source = f" · {vue['source']} ({vue['canal']})" if vue["statut"] == "rapporté" else ""
        lignes.append(f"{date_lisible(vue['date'])} · {statuts}{source} · {vue['libelle']} : {vue['interpretation']}")
    return lignes or ["Aucune observation accessible."]


def relever_faits_monde(c):
    """Instantanés privés du fournisseur mondial aux frontières de ses actes.

    Une date de relevé n'est pas une date d'apparition. Les faits hérités
    gardent leur mois d'origine. Le monde seul possède les fiches vivantes.
    """
    anciens = {x["reference"]: x["donnees"] for x in _lire(c).get("faits", ())
               if x["fournisseur"] == "monde"}
    for n in c.monde.get("faits", ()):
        if anciens.get(n["id"]) != n:
            fait(c, "monde", n["id"], "etat_releve", n)


def _rapport_recu(c, service, numero):
    versions = rapports_recus(c, service)
    if not 1 <= numero <= len(versions):
        raise ValueError("Aucun rapport reçu ne porte ce numéro.")
    return versions[numero - 1]


def confronter_rapports(c, service, a, b):
    """Comparer les observations de deux documents reçus sur la même case et date.

    Une différence entre deux dates n'est pas une contradiction ; une même
    source répétée ne devient pas un second témoin. Aucun état réel consulté.
    """
    if a == b:
        raise ValueError("Choisissez deux rapports différents.")
    x, y = (_rapport_recu(c, service, n) for n in (a, b))
    lignes = [f"Rapport {n} · {d['auteur']} · reçu à {d['date']} s" for n, d in ((a, x), (b, y))]
    if x.get("auteur_id") is not None and x["auteur_id"] == y.get("auteur_id"):
        lignes.append("Même auteur : deux versions, pas deux témoins indépendants.")
    details, divergences = _rapprocher_rapports(service, x, y)
    return [*lignes, *details,
            "Les documents ne désignent pas lequel dit vrai. Un nouvel entretien peut apporter un autre rapport."]


def _rapprocher_rapports(service, x, y):
    """Même comparaison pour le dossier et les repères du commandement.

    Renvoie le texte des comparaisons et les seules divergences établies
    ENTRE DOCUMENTS, non des anomalies du monde ni des mensonges prouvés.
    """
    if x.get("coque") is None or x.get("coque") != y.get("coque"):
        return ["Coques distinctes ou origine non attestée : pas de contradiction physique établie."], []
    lignes, divergences = [], []
    comparable = False
    ox = {(tuple(o["case"]), o["date"]): o for o in x.get("observations", ())}
    oy = {(tuple(o["case"]), o["date"]): o for o in y.get("observations", ())}
    for case, date in sorted(ox.keys() & oy.keys()):
        comparable = True
        u, v = ox[(case, date)], oy[(case, date)]
        for champ, label in (("feu", "feu observé"), ("degrade", "dégradation visible")):
            if u[champ] != v[champ]:
                texte = f"{case} à {date} s : divergence ({label}, {u[champ]} / {v[champ]})."
                lignes.append(texte)
                divergences.append(texte)
    if comparable and not divergences:
        lignes.append("Observations comparables sans divergence sur les états visibles.")
    mx, my = x.get("mesures") or {}, y.get("mesures") or {}
    if service == "navigation" and "vitesse_kms" in mx and "vitesse_kms" in my and mx.get("date") == my.get("date"):
        comparable = True
        u, v = mx["vitesse_kms"], my["vitesse_kms"]
        # Comparer la précision affichée, pas le bruit du calcul flottant.
        a_lu, b_lu = f"{u:.2f}", f"{v:.2f}"
        texte = (f"Vitesse à {mx['date']} s : {a_lu} / {b_lu} km/s ; "
                 + ("concordance à la précision affichée." if a_lu == b_lu else "divergence à la précision affichée."))
        lignes.append(texte)
        if a_lu != b_lu:
            divergences.append(texte)
    if service == "intendance" and "piles" in mx and "piles" in my and mx.get("date") == my.get("date"):
        # Les inventaires sont locaux. Seules deux lignes sur la même pile
        # identifiée et au même emplacement se comparent. Ne jamais déduire
        # la disparition d'une pile de sa seule absence dans l'autre relevé.
        px = {(p["id"], p["objet"], tuple(p["case"])): p for p in mx["piles"]}
        py = {(p["id"], p["objet"], tuple(p["case"])): p for p in my["piles"]}
        for cle in sorted(px.keys() & py.keys()):
            comparable = True
            u, v = px[cle]["nombre"], py[cle]["nombre"]
            texte = (f"Pile {cle[0]} ({cle[1]}) en {cle[2]} à {mx['date']} s : {u} / {v} unités ; "
                     + ("concordance." if u == v else "divergence de quantité."))
            lignes.append(texte)
            if u != v:
                divergences.append(texte)
        if px.keys() != py.keys():
            lignes.append("Couvertures d'inventaire différentes : une pile absente d'un relevé n'est pas une perte démontrée.")
    if not comparable:
        lignes.append("Aucune observation de même objet à la même date ; pas de contradiction établie.")
    return lignes, divergences


def joindre_auteur(c, service, numero):
    """Demander un nouveau rapport au témoin identifié, par le circuit existant."""
    r = _rapport_recu(c, service, numero)
    from . import cameras as CAM
    from .vaisseau import Interdit
    if not du_bord(c, r):
        raise Interdit("Cette pièce ne concerne pas avec certitude la coque occupée.")
    nom = IDS.membre(c, r.get("auteur_id"))
    if nom is None:
        raise Interdit("L'identité de cet auteur n'est pas attestée dans l'équipage actuel.")
    return CAM.demander_rapport(c, service, nom)


# --- Consultation du dossier de commandement (projection, pas un état métier) ---
CATEGORIES = {
    "machines": "Machines", "securite": "Sécurité", "navigation": "Navigation",
    "intendance": "Intendance", "renseignement": "Renseignement",
    "medical": "Rapports médicaux reçus",
    "depeches": "Dépêches", "confidences": "Entretiens privés",
    "inspections": "Mes inspections", "occasions": "Propositions traitées",
    "avis_second": "Avis du second", "relations_rapportees": "Relations signalées",
    "vivres": "Recomptages de vivres",
    "radio": "Réponses radio", "courrier": "Courrier des proches",
}
PAR_PAGE = 12


def date_lisible(date, *, precision_secondes=1):
    if date is None:
        return "Date précise inconnue"
    jour, seconde = divmod(int(date), HOR.JOUR)
    heure, seconde = divmod(seconde, 3600)
    minute, seconde = divmod(seconde, 60)
    instant = f"Jour {jour + 1}, {heure:02d}:{minute:02d}"
    return instant if precision_secondes >= 60 else f"{instant}:{seconde:02d}"


def _date_recu_medical(recu):
    return date_lisible(recu.get("date"), precision_secondes=recu.get("precision_date_secondes", 1))


def _lire_recu_medical(recu, numero):
    """Formater l'instantané transmis, sans consulter le dossier clinique vivant."""
    lignes = [f"Rapport médical · version {numero} · {_date_recu_medical(recu)}",
              f"Reçu de {recu['auteur']} ({recu['canal']}).",
              f"Origine : {libelle_coque(recu)}."]
    for nom, diagnostics in recu.get("diagnostics", {}).items():
        lignes.append(f"{nom} · {' ; '.join(diagnostics)}")
        for constat in recu.get("constats", {}).get(nom, ()):
            minute = constat.get("minute_observation")
            date = date_lisible(None if minute is None else minute * 60, precision_secondes=60)
            auteur = constat.get("auteur") or "auteur non consigné"
            lignes.append(f"Examen · {constat['texte']} · {auteur} · {date}")
    for nom, avis in recu.get("avis_psychologiques", {}).items():
        lignes.append(f"{nom} · {avis['texte']}")
    for nom, mesures in recu.get("nutrition", {}).items():
        lignes.extend(f"{nom} · {mesure['nom']} · bilan du jour {mesure['jour']}"
                      for mesure in mesures.values())
    infirmerie = recu.get("infirmerie", {})
    if "lits" in infirmerie and "poses" in infirmerie:
        lignes.append(f"Infirmerie relevée · {infirmerie['lits']} lit(s) · {infirmerie['poses']} poste(s) de soin")
    for patient in infirmerie.get("patients", ()):
        lignes.append(f"{patient['nom']} · {patient['ou']} · {patient['jours']} j de soins signalés")
    for stock in recu.get("stocks", ()):
        lignes.append(f"{stock['nom']} · {stock['utilisable']}/{stock['nombre']} unités utilisables au relevé")
    for appareil in recu.get("appareils", ()):
        etat = "actif" if appareil["actif"] else "indisponible"
        mesure = appareil.get("mesure")
        if mesure:
            etat += f" · {mesure['valeur']} {mesure['unite']}"
        lignes.append(f"{appareil['nom']} · {etat} au relevé")
    return lignes


def vue_consultation(c, service="machines", page=1, a=None, b=None):
    """Sélection paginée de pièces déjà reçues, strictement en lecture.

    Le numéro reste celui du fournisseur, même lorsque d'autres pièces
    arrivent. Les notes institutionnelles ne sont pas des souvenirs privés.
    Une comparaison ne crée pas de nouveau témoignage.
    """
    from . import cameras as CAM
    from . import renseignement as RE
    if service not in CATEGORIES:
        raise ValueError("Dossier inconnu.")
    if any(type(n) is not int or n < 1 for n in (page, *[x for x in (a, b) if x is not None])):
        raise ValueError("Choisissez une page et des pièces existantes.")
    medical = service == "medical"
    rapport = not medical and service in CAM.SERVICES_RAPPORTS
    if medical:
        docs = [{"id": i, "source": r["auteur"], "date": _date_recu_medical(r),
                 "coque_courante": du_bord(c, r), "resume": libelle_coque(r)}
                for i, r in enumerate(rapports_recus(c, service), 1)]
    elif rapport:
        recus = rapports_recus(c, service)
        docs = [{"id": i, "source": r["auteur"], "date": date_lisible(r["date"]),
                 "coque_courante": du_bord(c, r),
                 "resume": libelle_coque(r) + " — " + f"{len(r.get('observations', ()))} emplacement(s) observé(s) ; "
                           f"{len(r.get('inspections', ()))} constat(s) d'inspection"
                           + (" ; mesure jointe" if r.get("mesures") else "")}
                for i, r in enumerate(recus, 1)]
    elif service == "renseignement":
        docs = [{"id": r["reference"], "source": r["donnees"]["source_lue"],
                 "date": date_lisible(r["date"]),
                 "resume": (r["donnees"]["texte"] or "Affirmation ancienne")[:180]
                           + f" (mois déclaré {r['donnees']['mois']})"}
                for r in RE._origines_archive(c)]
    else:
        docs = [{"id": i, "source": r["donnees"]["source"], "date": date_lisible(r["date"]),
                 "resume": (libelle_coque(r) + " — " if service in ("vivres", "inspections") else "")
                           + r["donnees"]["texte"][:180]}
                for i, r in enumerate(documents_prives(c, service), 1)]
    docs.reverse()
    ids = {x["id"]: x for x in docs}
    pages = max(1, (len(docs) + PAR_PAGE - 1) // PAR_PAGE)
    if page > pages or any(n is not None and n not in ids for n in (a, b)):
        raise ValueError("Cette page ou cette pièce n'est pas disponible dans votre dossier.")
    comparer = rapport or service == "renseignement"
    if b is not None and (a is None or a == b or not comparer):
        raise ValueError("Choisissez deux pièces distinctes du même dossier comparable.")
    contenu = []
    if a is not None:
        contenu = RE.archives(c, a).splitlines() if service == "renseignement" else archives(c, service, a)
    if b is not None:
        contenu = RE.confronter(c, a, b).splitlines() if service == "renseignement" else confronter_rapports(c, service, a, b)
    return {"service": service, "page": page, "pages": pages, "total": len(docs),
            "pieces": docs[(page - 1) * PAR_PAGE:page * PAR_PAGE],
            "a": a, "b": b, "contenu": contenu, "comparer": comparer,
            "joindre": bool(rapport and a is not None and ids[a]["coque_courante"]
                            and IDS.membre(c, recus[a - 1].get("auteur_id")) is not None),
            "institutionnel": service == "renseignement",
            "selection": ids.get(a)}


def reperes_commandement(c):
    """Bref état des pièces connues, sans nouvelle archive ni alarme.

    Pour chaque service : le dernier compte rendu effectivement reçu, et
    éventuellement un rapprochement avec le précédent. Ne jamais présenter
    l'absence de contradiction trouvée comme une certification de sécurité.
    Le dossier du renseignement ne fournit que les divergences déjà signalées
    par son officier, pas un calcul gratuit de la vérité ou de ses doutes.
    Les identifiants sont ceux de vue_consultation, filtrés par destinataire.
    """
    from . import cameras as CAM
    from . import renseignement as RE
    resultats = []
    for service in CAM.SERVICES_RAPPORTS:
        versions = [r for r in _versions(c, service) if destine_au_capitaine(c, r)]
        courantes = [(i, r) for i, r in enumerate(versions, 1) if du_bord(c, r)]
        if not courantes:
            continue
        numero, r = courantes[-1]
        point = {"genre": "rapport", "service": service, "a": numero, "b": None,
                 "titre": CATEGORIES[service], "source": r["auteur"],
                 "date": date_lisible(r["date"]),
                 "texte": CAM.projeter_rapport(c, service, r)["rapport"]}
        if len(courantes) > 1:
            ancien_numero, precedent = courantes[-2]
            _, ecarts = _rapprocher_rapports(service, precedent, r)
            if ecarts:
                point.update(b=ancien_numero, divergence=ecarts[0],
                             autre_source=precedent["auteur"],
                             autre_date=date_lisible(precedent["date"]),
                             nombre_divergences=len(ecarts))
        resultats.append(point)

    # Une relecture est un traitement du dossier de service, non une
    # confession du capitaine. Seule une divergence réellement remarquée
    # sur une note encore à examiner mérite un repère de ce dossier.
    actives = {n["id"] for n in RE._lire(c)["notes"]
               if n.get("doute") and n.get("juge") is None}
    docs = _lire(c).get("documents", ())
    for d in reversed(docs):
        if (d["fournisseur"], d["destinataire"], d["nature"]) != (
                "renseignement", RE.DOSSIER_ARCHIVE, "relecture"):
            continue
        donnees = d["donnees"]
        if (d["reference"] not in actives or not donnees.get("divergence_remarquee")
                or not donnees.get("officier") or not donnees.get("documents")):
            continue
        autre = donnees["documents"][0]
        if autre == d["reference"]:
            continue
        resultats.append({"genre": "relecture", "service": "renseignement",
                          "titre": "Renseignement — dossier du service",
                          "source": donnees["officier"], "date": date_lisible(d["date"]),
                          "a": d["reference"], "b": autre,
                          "texte": "Une divergence entre deux affirmations de même objet et de même mois a été signalée. Ni l'auteur de l'erreur ni son intention ne sont établis."})
        break

    # Le dernier recomptage effectivement connu peut signaler un écart
    # passé. Ne pas consulter le stock réel, ni la liste privée des larcins.
    recomptages = documents_prives(c, "vivres")
    courants = [(i, d) for i, d in enumerate(recomptages, 1) if du_bord(c, d)]
    if courants and courants[-1][1]["nature"] == "recomptage":
        numero, d = courants[-1]
        if d["donnees"].get("ecart"):
            resultats.append({"genre": "recomptage", "service": "vivres",
                              "titre": "Vivres — dernier recomptage",
                              "source": d["donnees"]["source"], "date": date_lisible(d["date"]),
                              "a": numero, "b": None,
                              "texte": d["donnees"]["texte"] + " Constat passé, pas état actuel du stock."})
    return resultats
