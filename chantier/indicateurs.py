"""Lectures de carrière. Aucune mesure n'est créée en ouvrant un écran.

Une observation S3 d'aspect « organisation » ou « indicateurs_politiques »
porte dans son interprétation l'id et les seuls champs constatés. Le libellé
est celui de la pièce. Une réponse radio prouve un contact, jamais un rang.
"""
from societe.catalogue import LIEUX, trouver
from . import commandement, horloge, identifiants, receptions_evenements, temoignages


def _apte(c):
    return identifiants.personne(c) is not None and commandement.titulaire_peut_agir(c)


def _mesures(c, aspect):
    if not _apte(c):
        return []
    date = horloge.instant_du_pas(c)
    return [v for v in temoignages.vue_connaissances(c)
            if v["aspect"] == aspect and v["date"] <= date and v.get("reception", 0) <= date
            and isinstance(v["libelle"], str) and v["libelle"] and isinstance(v["interpretation"], dict)
            and isinstance(v["interpretation"].get("id"), str) and v["interpretation"]["id"]]


def _origine(v):
    etat = [v["statut"]]
    if v["statut"] == "rapporté":
        etat.append(f"{v['source']} ({v['canal']}), reçu à {v['reception']} s")
    etat.extend(k for k in ("périmé", "contredit") if v[k])
    return f"{v['date']} s · {', '.join(etat)} · {v['fondement']}"


def _champs(v, champs):
    d = v["interpretation"]
    return ", ".join(f"{nom} {d[cle]}" for cle, nom in champs if d.get(cle) is not None)


def monde(c):
    lignes = ["Indicateurs politiques connus du bord"]
    champs = (("chef", "direction"), ("soutien", "soutien"), ("credit", "crédit"),
              ("reserve", "réserves"), ("embargo", "embargo"), ("tendance", "tendance"))
    for v in _mesures(c, "indicateurs_politiques"):
        texte = _champs(v, champs)
        if texte:
            lignes.append(f"  {v['libelle']} · {texte} · {_origine(v)}")
    if len(lignes) == 1:
        lignes.append("  Direction, soutien, crédit, réserves et tendances inconnus.")
    return lignes


def _annuaire(c):
    """Séparer les identités attestées des valeurs comparables pour le classement."""
    fiches = {}
    for v in _mesures(c, "organisation"):
        d = v["interpretation"]
        fiches.setdefault(d["id"], []).append(v)
    # Une réponse privée atteste le nom à sa date. Ne pas consulter le
    # registre actuel pour compléter le lieu, les opinions ou le dirigeant.
    if _apte(c):
        for doc in reversed(temoignages.documents_prives(c, "radio")):
            ref, date = doc["reference"], doc["date"]
            if (doc["nature"] != "reponse" or not isinstance(ref, str) or not ref.startswith("org:")
                    or date is None or date > horloge.instant_du_pas(c)):
                continue
            o = ref[4:]
            if o and o not in fiches:
                fiches[o] = [{"libelle": doc["donnees"]["source"], "date": date,
                              "interpretation": {"id": o}, "statut": "rapporté",
                              "source": doc["donnees"]["source"], "canal": "radio", "reception": date,
                              "fondement": "réponse radio", "périmé": False, "contredit": False}]
    for versions in fiches.values():
        versions.sort(key=lambda v: v["date"], reverse=True)
    return fiches


def _rang(versions):
    derniere = versions[0]
    recentes = [v for v in versions if v["date"] == derniere["date"]]
    valeur = derniere["interpretation"].get("influence")
    if (type(valeur) not in (int, float) or not 0 <= valeur <= 100
            or any(v["périmé"] or v["contredit"] or v["interpretation"].get("influence") != valeur
                   for v in recentes)):
        return None
    return valeur


def _ligne(v):
    details = _champs(v, (("genre", "genre"), ("lieu", "lieu"), ("camp", "camp"),
                          ("influence", "influence"), ("direction", "direction"),
                          ("opinion", "opinion"), ("but", "but")))
    return " · ".join(x for x in (v["libelle"], details, _origine(v)) if x)


def annuaire(c, commande, mots):
    fiches = _annuaire(c)
    if commande == "organisation":
        o = trouver({k: versions[0]["libelle"] for k, versions in fiches.items()}, mots)
        if o not in fiches:
            return "Aucune organisation connue ou plusieurs correspondent. Tapez organisations."
        return "\n".join(_ligne(v) for v in fiches[o])

    lieu = trouver({l: l for l in LIEUX}, mots) if mots else None
    if mots and not lieu:
        raise ValueError("Lieux : " + ", ".join(LIEUX) + ".")
    lignes = ["Organisations connues du bord · influence selon les dernières pièces comparables"]
    for l in ([lieu] if lieu else [*LIEUX, None]):
        liste = []
        for o, versions in fiches.items():
            piece = versions[0]
            region = piece["interpretation"].get("lieu")
            if (region if isinstance(region, str) and region in LIEUX else None) != l:
                continue
            rang = _rang(versions)
            liste.append((rang is None, -(rang or 0), piece["libelle"], o))
        if not liste and l is None:
            continue
        lignes.append(l.upper() if l else "LIEU INCONNU")
        for inconnu, _, _, o in sorted(liste):
            lignes.append(("  Sans classement · " if inconnu else "  ") + _ligne(fiches[o][0]))
        if not liste:
            lignes.append("  Influence inconnue, aucune fiche accessible.")
    # Un lieu cité n'est pas le siège de la source. Une mention, même
    # institutionnelle, ne vaut ni mesure ni présence dans l'annuaire.
    sources = {}
    for v in receptions_evenements.versions_recues(c, lieu=lieu):
        pr = v["provenance"]
        if pr.get("source") and v["date_reception"] is not None and v["date_reception"] <= horloge.instant_du_pas(c):
            sources[pr["source"], pr["canal"]] = v["date_reception"]
    for (source, canal), date in sources.items():
        lignes.append(f"Source des nouvelles · {source} ({canal}) · dernière réception à {date} s")
    return "\n".join(lignes)
