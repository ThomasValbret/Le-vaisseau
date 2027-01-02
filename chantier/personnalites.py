"""Dispositions et convictions privées d'une personne réelle.

Le profil complète la fiche propriétaire (traits, idée, biographie), ne
remplace ni la santé ni le moteur politique. Une origine situe un contexte
public possible, elle n'est ni une preuve de ce que la personne a appris,
ni une allégeance, ni un vécu individuel. Pas d'horloge ni de tirage à la lecture.
"""
from . import histoire as H

CLE = "personnalite"

# Axes indépendants, signés : une personne peut être réservée ET solidaire,
# prudente ET hostile à une institution. Aucun axe n'est une qualité morale.
DISPOSITIONS = {
    "sociabilite": ("préfère travailler seul", "apprécie les échanges"),
    "discretion": ("parle volontiers de soi", "protège sa vie privée"),
    "assertivite": ("évite de prendre la parole", "défend volontiers son point de vue"),
    "curiosite": ("préfère les méthodes éprouvées", "aime explorer de nouvelles méthodes"),
    "souplesse": ("préfère un cadre constant", "s'adapte aux changements"),
    "rigueur": ("tolère les arrangements", "attache de l'importance aux procédures"),
    "conciliation": ("préfère trancher les désaccords", "cherche un compromis"),
    "incertitude": ("préfère attendre des preuves", "accepte de décider avec des informations partielles"),
    "initiative": ("préfère une consigne précise", "prend volontiers des initiatives"),
    "memoire_griefs": ("tourne facilement la page", "garde longtemps les différends en mémoire"),
}

VALEURS = {
    "solidarite": ("privilégie les obligations proches", "défend une entraide étendue"),
    "autonomie": ("préfère des décisions communes", "défend la liberté de décision locale"),
    "institutions": ("se méfie des institutions", "accorde du crédit aux institutions"),
    "securite": ("accepte davantage de risques", "privilégie la sûreté collective"),
    "equite": ("accepte des récompenses différenciées", "attache de l'importance à une répartition équitable"),
    "verite": ("accorde du poids à la confidentialité", "privilégie la transparence"),
    "interet_materiel": ("accepte des sacrifices matériels", "privilégie la sécurité économique"),
    "recours_force": ("préfère la négociation", "accepte le recours à la force"),
}

# Les traits et idées historiques contribuent, sans dicter les autres axes.
TRAITS = {
    "genereux": {"solidarite": 24, "equite": 10},
    "avare": {"interet_materiel": 24}, "protecteur": {"solidarite": 18, "securite": 15},
    "patient": {"conciliation": 22}, "colerique": {"conciliation": -22},
    "discipline": {"rigueur": 24}, "indiscipline": {"rigueur": -24, "initiative": 12},
    "ambitieux": {"assertivite": 18, "initiative": 15}, "modeste": {"assertivite": -18},
    "courageux": {"incertitude": 14}, "craintif": {"securite": 18},
    "rancunier": {"memoire_griefs": 25}, "travailleur": {"rigueur": 12},
}

IDEES = {
    "onusien": {"institutions": 28, "autonomie": -14},
    "souverainiste": {"autonomie": 25}, "autonomiste": {"autonomie": 28},
    "marchand": {"interet_materiel": 28}, "pacifiste": {"recours_force": -32},
    "militariste": {"recours_force": 28, "securite": 12},
    "libertaire": {"autonomie": 28, "institutions": -20},
}

# Contexte attesté, jamais participation inventée. Deux personnes d'un
# même milieu peuvent réagir à un même événement en sens opposés.
CONTEXTES = {
    "penurie": ("securite", "interet_materiel", "solidarite"),
    "embargo": ("autonomie", "institutions", "interet_materiel"),
    "refugies": ("solidarite", "equite"), "secours": ("solidarite", "institutions"),
    "traite": ("institutions", "autonomie", "recours_force"),
    "accident": ("securite", "rigueur"), "chute": ("institutions", "autonomie"),
}

# Les biographies existantes donnent une coloration supplémentaire aux
# convictions ; elles restent seules propriétaires de leurs effets directs.
BIOGRAPHIES = {
    "faim": {"securite": 15, "solidarite": 12},
    "station": {"solidarite": 18, "initiative": 12},
    "guerre": {"securite": 18}, "sauve": {"solidarite": 18},
    "sauvetage_rate": {"securite": 18, "incertitude": -12},
    "faux_rapport": {"verite": 22}, "dette": {"interet_materiel": 20},
    "radie": {"autonomie": 12}, "mere_perdue": {"solidarite": 18},
    "victime_pirates": {"securite": 18}, "frere_pirate": {"equite": 12},
    "contamination": {"securite": 18}, "corps_perdu": {"verite": 12},
}


def _borne(v):
    return min(100, max(-100, round(v)))


def _origine(c, nom, fiche):
    enfant = (c.vie.get("familles") or {}).get("enfants", {}).get(nom)
    if enfant and enfant.get("personne_id") == fiche.get("personne_id"):
        return {"genre": "naissance_a_bord", "region": None}
    # L'origine historique est une affiliation régionale, non un habitat
    # précis. Ne pas inventer une ville ni une organisation fréquentée.
    return {"genre": "origine_historique", "region": H.origine(c.monde, nom)}


def contexte(c, origine, naissance):
    """Faits publics de la région pendant les années de formation.

    Les faits secrets, les faits futurs et ceux d'avant la naissance
    n'entrent pas dans ce fournisseur. Ce n'est pas une mémoire vécue.
    """
    region = origine.get("region")
    if region is None or naissance is None:
        return []
    resultat = []
    for fait in c.monde.get("faits", ()):
        mois = fait.get("mois")
        if (fait.get("type") not in CONTEXTES or fait.get("secret") or mois is None
                or mois > c.monde["mois"]
                or not naissance + 12 <= H.annee(mois) <= naissance + 25
                or region not in (fait.get("f"), fait.get("g"))):
            continue
        resultat.append({"id": fait["id"], "mois": mois, "type": fait["type"]})
    return resultat


def initialiser(c, nom, fiche, histoires=()):
    """À la création, à la reprise ou à une relève réelle, jamais au dossier.

    L'identité de la fiche protège contre la copie accidentelle d'un profil
    lors d'un recrutement. Le profil ancien de la même personne est conservé.
    """
    ident = fiche.get("personne_id")
    if ident is None:
        return None
    ancien = fiche.get(CLE)
    if ancien and ancien.get("personne_id") == ident:
        return ancien
    if ancien:
        # Un modèle de recrutement copié d'une autre personne peut encore
        # contenir ses confidences. Ne pas modifier le modèle lui-même.
        fiche["decouvert"] = []
    axes = {k: (H.tirage(c.graine, ident, "personnalite", k, 0) % 81
                + H.tirage(c.graine, ident, "personnalite", k, 1) % 81 - 80)
            for k in (*DISPOSITIONS, *VALEURS)}
    influences = []
    def ajouter(genre, source, effets):
        for k, v in effets.items():
            axes[k] += v
        if effets:
            influences.append({"genre": genre, "source": source, "effets": dict(effets)})
    for t in fiche.get("traits", ()):
        ajouter("trait", t, TRAITS.get(t, {}))
    idee = fiche.get("idee")
    ajouter("idee", idee, IDEES.get(idee, {}))
    for k in histoires:
        ajouter("biographie", k, BIOGRAPHIES.get(k, {}))
    origine = _origine(c, nom, fiche)
    faits = contexte(c, origine, fiche.get("naissance"))
    # Moyen borné, sans surpondérer une longue série de crises similaires.
    totaux, nombres = {}, {}
    for fait in faits:
        for axe in CONTEXTES[fait["type"]]:
            reaction = H.tirage(c.graine, ident, "reaction", fait["id"], axe) % 25 - 12
            totaux[axe] = totaux.get(axe, 0) + reaction
            nombres[axe] = nombres.get(axe, 0) + 1
    ajouter("contexte_public", [f["id"] for f in faits],
            {k: round(v / nombres[k]) for k, v in totaux.items()})
    profil = {"personne_id": ident, "version": 1, "origine": origine,
              "metier_initial": fiche.get("specialite"), "naissance": fiche.get("naissance"),
              "contextes": faits, "influences": influences,
              "dispositions": {k: _borne(axes[k]) for k in DISPOSITIONS},
              "valeurs": {k: _borne(axes[k]) for k in VALEURS}}
    fiche[CLE] = profil
    return profil


def _profil(fiche):
    p = fiche.get(CLE) or {}
    return p if p.get("personne_id") == fiche.get("personne_id") else {}


def valeur(fiche, axe):
    p = _profil(fiche)
    return p.get("valeurs", {}).get(axe, p.get("dispositions", {}).get(axe, 0))


def retenir(fiche, genre, source, texte, lecture, axe, sens, *, date=None, annee=None):
    """Un épisode privé sur la fiche qui porte déjà les convictions.

    La date de l'acte du bord est précise. Pour les études antérieures
    au départ, seule la période du cours est connue. Jamais de nouvelle
    date, de nouvelle influence ni de nouveau tirage à la relecture.
    """
    p = _profil(fiche)
    if not p or (date is None) == (annee is None):
        return
    avant = p["valeurs"][axe]
    ampleur = 4 + round(valeur(fiche, "souplesse") / 40)
    apres = _borne(avant + sens * ampleur)
    p["valeurs"][axe] = apres
    p["influences"].append({"genre": genre, "source": source, "texte": texte,
                            "lecture": lecture, "effets": {axe: apres - avant},
                            **({"annee": annee} if date is None else {"date": date})})


def souvenirs(fiche):
    """Lecture métier privée. L'indice est celui de l'influence sur cette fiche."""
    for i, entree in enumerate(_profil(fiche).get("influences", ())):
        if "lecture" in entree:
            yield i, entree


def confidence(fiche):
    """Une seule confidence choisie pour cet entretien, jamais le dossier brut."""
    dits = {d["cle"] for d in fiche["decouvert"] if d["sujet"] == "parcours"}
    for i, souvenir in reversed(list(souvenirs(fiche))):
        texte = f"« {souvenir['texte']} {souvenir['lecture']} »"
        if i not in dits and souvenir["lecture"] and all(d.get("texte") != texte for d in fiche["decouvert"]):
            return i, texte


def affinite(a, b):
    """Affinité d'opinions, pas lecture de la pensée ni amitié automatique."""
    if not _profil(a) or not _profil(b):
        return 5 * (a.get("idee") == b.get("idee"))
    communs = [k for k in VALEURS if k in _profil(a).get("valeurs", {})
               and k in _profil(b).get("valeurs", {})]
    if not communs:
        return 0
    ecart = sum(abs(valeur(a, k) - valeur(b, k)) for k in communs) / len(communs)
    return round(5 - ecart / 20)


def ouverture(fiche):
    """Nuance de la probabilité d'une confidence ; le canal et la confiance priment."""
    return round((valeur(fiche, "sociabilite") - valeur(fiche, "discretion")) / 16)


def poids_decision(fiche):
    """Faible contribution aux arbitrages existants, sans récit imposé.

    Le vécu reste déterminant dans passes. Une même opinion peut conduire
    à une décision différente selon les autres axes et les circonstances.
    """
    return {cause: valeur(fiche, axe) / 400 for cause, axe in {
        "secourir": "solidarite", "prudence": "securite", "verite": "verite",
        "gain": "interet_materiel", "devoir": "institutions", "clemence": "equite",
    }.items()}


def propos(fiche, sujet):
    """Formulation d'une position déclarée, sans score ni diagnostic."""
    p = _profil(fiche)
    axes = DISPOSITIONS if sujet == "dispositions" else VALEURS if sujet == "valeurs" else {}
    connus = {x.get("cle") for x in fiche.get("decouvert", ()) if x.get("sujet") == sujet}
    groupe = p.get(sujet, {})
    candidats = [k for k in axes if k in groupe and k not in connus]
    if not candidats:
        return None
    cle = max(candidats, key=lambda k: abs(groupe[k]))
    v = groupe[cle]
    phrase = axes[cle][v >= 0] if abs(v) >= 20 else "hésite selon les circonstances sur ce sujet"
    return cle, f"Se décrit ainsi ({cle.replace('_', ' ')}) : {phrase}."
