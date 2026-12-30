"""Historique K0 : faits passés et documents effectivement reçus.

Les systèmes métier restent seuls propriétaires des états vivants. Les noms
sont les identités de carrière existantes (pas les titres ni les postes).
Aucune lecture publique ne parcourt les faits privés. Pas d'horloge locale.
"""
from copy import deepcopy
from . import horloge as HOR

CLE = "historique_temoignages"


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


def recevoir_rapport(c, service, rapport):
    """Enregistrer uniquement à la réception attestée par le fournisseur.

    Le fournisseur vérifie présence, canal et capacité du témoin. Une
    observation privée, un ordre émis ou un rapport préparé ne suffisent pas.
    Le cache historique de l'ancien format est conservé sans le réécrire.
    """
    if rapport["capitaine"] != c.capitaine["nom"]:
        raise ValueError("Le rapport n'est pas destiné au capitaine actuel.")
    if rapport["date"] != HOR.instant_du_pas(c):
        raise ValueError("La réception doit être datée par l'horloge commune.")
    archives = _ecrire(c)["rapports"]
    if service not in archives:
        archives[service] = deepcopy(_versions(c, service))
    archives[service].append(deepcopy(rapport))


def rapports_recus(c, service):
    """Versions effectivement reçues par cette personne, en ordre de réception.

    Ne révèle pas l'existence des documents d'un prédécesseur. Une ancienne
    sauvegarde ne gagne pas de savoir à la lecture. Les résultats sont copiés.
    """
    nom = c.capitaine["nom"]
    return deepcopy([r for r in _versions(c, service) if r["capitaine"] == nom])


def notices_recues(c, limite=None):
    """Lire le journal reçu existant sans jamais consulter le journal réel."""
    nom = c.capitaine["nom"]
    r = [x for x in c.vie.get("journal_recu", ()) if x["capitaine"] == nom]
    return deepcopy(r if limite is None else r[-limite:] if limite > 0 else [])


def archives(c, service, numero=None):
    """Projection terminal des documents reçus, sans accès à la vérité privée.

    Un numéro désigne une version parmi les seuls documents du capitaine.
    Les observations et mesures sont des traces rapportées, pas des diagnostics.
    """
    if service in ("depeches", "confidences", "inspections", "occasions", "avis_second", "relations_rapportees", "vivres"):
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
        return [f"{i + 1} · {x['date']} s · {x['auteur']} ({x['canal']})"
                for i, x in enumerate(r)] or ["Aucun rapport reçu pour ce service."]
    if not 1 <= numero <= len(r):
        raise ValueError("Aucun rapport reçu ne porte ce numéro.")
    x = r[numero - 1]
    lignes = [f"{service} · version {numero} · {x['date']} s · {x['auteur']} ({x['canal']})"]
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
                    destinataire="personne:" + c.capitaine["nom"])


def documents_prives(c, fournisseur):
    return documents(c, fournisseur, "personne:" + c.capitaine["nom"])


def lire_documents_prives(c, fournisseur, numero=None):
    """Projection des seuls textes effectivement acquis par le capitaine."""
    docs = documents_prives(c, fournisseur)
    if numero is not None and not 1 <= numero <= len(docs):
        raise ValueError("Aucun document reçu ne porte ce numéro.")
    choisis = enumerate(docs, 1) if numero is None else [(numero, docs[numero - 1])]
    return [f"{i} · {d['date']} s · {d['donnees']['source']} ({d['donnees']['canal']}) : "
            f"{d['donnees']['texte']}" for i, d in choisis] or ["Aucun document reçu."]


def inspections_connues(c, nom):
    """Constats de cette personne, produits uniquement par le travail achevé.

    Ce sont des observations datées, pas des diagnostics actuels. Un autre
    membre du bord ne les reçoit que par le circuit des rapports existant.
    """
    return documents(c, "inspections", "personne:" + nom)


def constater_inspection(c, nom, case, type_, texte):
    """Le fournisseur d'interventions atteste ici une inspection terminée."""
    verser_document(c, "inspections", ",".join(map(str, case)), "constat",
                    {"case": list(case), "type": type_, "texte": str(texte),
                     "source": nom, "canal": "inspection sur place"},
                    destinataire="personne:" + nom)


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
    if x["auteur"] == y["auteur"]:
        lignes.append("Même auteur : deux versions, pas deux témoins indépendants.")
    comparable = False
    ox = {(tuple(o["case"]), o["date"]): o for o in x.get("observations", ())}
    oy = {(tuple(o["case"]), o["date"]): o for o in y.get("observations", ())}
    for case, date in sorted(ox.keys() & oy.keys()):
        comparable = True
        u, v = ox[(case, date)], oy[(case, date)]
        for champ, label in (("feu", "feu observé"), ("degrade", "dégradation visible")):
            if u[champ] != v[champ]:
                lignes.append(f"{case} à {date} s : divergence ({label}, {u[champ]} / {v[champ]}).")
    if comparable and not any(" : divergence (" in l for l in lignes):
        lignes.append("Observations comparables sans divergence sur les états visibles.")
    mx, my = x.get("mesures") or {}, y.get("mesures") or {}
    if service == "navigation" and "vitesse_kms" in mx and "vitesse_kms" in my and mx.get("date") == my.get("date"):
        comparable = True
        u, v = mx["vitesse_kms"], my["vitesse_kms"]
        # Comparer la précision affichée, pas le bruit du calcul flottant.
        a_lu, b_lu = f"{u:.2f}", f"{v:.2f}"
        lignes.append(f"Vitesse à {mx['date']} s : {a_lu} / {b_lu} km/s ; "
                      + ("concordance à la précision affichée." if a_lu == b_lu else "divergence à la précision affichée."))
    if service == "intendance" and "piles" in mx and "piles" in my and mx.get("date") == my.get("date"):
        # Les inventaires sont locaux. Seules deux lignes sur la même pile
        # identifiée et au même emplacement se comparent. Ne jamais déduire
        # la disparition d'une pile de sa seule absence dans l'autre relevé.
        px = {(p["id"], p["objet"], tuple(p["case"])): p for p in mx["piles"]}
        py = {(p["id"], p["objet"], tuple(p["case"])): p for p in my["piles"]}
        for cle in sorted(px.keys() & py.keys()):
            comparable = True
            u, v = px[cle]["nombre"], py[cle]["nombre"]
            lignes.append(f"Pile {cle[0]} ({cle[1]}) en {cle[2]} à {mx['date']} s : {u} / {v} unités ; "
                          + ("concordance." if u == v else "divergence de quantité."))
        if px.keys() != py.keys():
            lignes.append("Couvertures d'inventaire différentes : une pile absente d'un relevé n'est pas une perte démontrée.")
    if not comparable:
        lignes.append("Aucune observation de même objet à la même date ; pas de contradiction établie.")
    lignes.append("Les documents ne désignent pas lequel dit vrai. Un nouvel entretien peut apporter un autre rapport.")
    return lignes


def joindre_auteur(c, service, numero):
    """Demander un nouveau rapport au témoin identifié, par le circuit existant."""
    r = _rapport_recu(c, service, numero)
    from . import cameras as CAM
    from .vaisseau import Interdit
    nom = r["auteur"]
    if nom not in c.equipage:
        raise Interdit("Cet auteur ne fait plus partie de l'équipage.")
    return CAM.demander_rapport(c, service, nom)


# --- Consultation du dossier de commandement (projection, pas un état métier) ---
CATEGORIES = {
    "machines": "Machines", "securite": "Sécurité", "navigation": "Navigation",
    "intendance": "Intendance", "renseignement": "Renseignement",
    "depeches": "Dépêches", "confidences": "Entretiens privés",
    "inspections": "Mes inspections", "occasions": "Propositions traitées",
    "avis_second": "Avis du second", "relations_rapportees": "Relations signalées",
    "vivres": "Recomptages de vivres",
}
PAR_PAGE = 12


def date_lisible(date):
    if date is None:
        return "Date précise inconnue"
    jour, seconde = divmod(int(date), HOR.JOUR)
    heure, seconde = divmod(seconde, 3600)
    minute, seconde = divmod(seconde, 60)
    return f"Jour {jour + 1}, {heure:02d}:{minute:02d}:{seconde:02d}"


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
    rapport = service in CAM.SERVICES_RAPPORTS
    if rapport:
        docs = [{"id": i, "source": r["auteur"], "date": date_lisible(r["date"]),
                 "resume": f"{len(r.get('observations', ()))} emplacement(s) observé(s) ; "
                           f"{len(r.get('inspections', ()))} constat(s) d'inspection"
                           + (" ; mesure jointe" if r.get("mesures") else "")}
                for i, r in enumerate(rapports_recus(c, service), 1)]
    elif service == "renseignement":
        docs = [{"id": r["reference"], "source": r["donnees"]["source_lue"],
                 "date": date_lisible(r["date"]),
                 "resume": (r["donnees"]["texte"] or "Affirmation ancienne")[:180]
                           + f" (mois déclaré {r['donnees']['mois']})"}
                for r in RE._origines_archive(c)]
    else:
        docs = [{"id": i, "source": r["donnees"]["source"], "date": date_lisible(r["date"]),
                 "resume": r["donnees"]["texte"][:180]}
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
            "joindre": bool(rapport and a is not None and ids[a]["source"] in c.equipage),
            "institutionnel": service == "renseignement",
            "selection": ids.get(a)}
