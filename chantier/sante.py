"""Anatomie, lésions et physiologie individuelles, sans barre de vie.

Le moteur distingue toujours la cause, les tissus atteints et les conséquences.
Les nombres normalisés sur 1000 sont des paramètres de jeu, pas des constantes
cliniques universelles. Les durées, volumes et débits sont explicites pour que
les scénarios soient comparables et testables. Aucun raccord à l'infirmerie ou
aux combats n'est imposé : l'état vit dans ``c.vie["sante"]`` et reste en JSON.
"""

import json

from .histoire import tirage
from . import physiologie as PH
from . import sommeil as SOM
from . import immunologie as IM, pharmacologie as PK, metabolisme as MET

ECHELLE = 1000
JOUR = 1440

PROFONDEURS = ("epiderme", "derme", "hypoderme", "muscle", "os", "organe")

# Les couches décrivent le trajet possible d'une atteinte, pas une importance.
ANATOMIE = {
    "tete": {"couches": ("epiderme", "derme", "hypoderme", "os", "organe"), "sang": 24.0},
    "thorax": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os", "organe"), "sang": 80.0},
    "abdomen": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "organe"), "sang": 70.0},
    "bras_gauche": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 28.0, "membre": True},
    "bras_droit": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 28.0, "membre": True},
    "jambe_gauche": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 42.0, "membre": True},
    "jambe_droite": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 42.0, "membre": True},
    "oeil_gauche": {"couches": ("organe",), "sang": 2.0},
    "oeil_droit": {"couches": ("organe",), "sang": 2.0},
    "coeur": {"couches": ("organe",), "sang": 60.0},
    "poumon_gauche": {"couches": ("organe",), "sang": 45.0},
    "poumon_droit": {"couches": ("organe",), "sang": 45.0},
    "foie": {"couches": ("organe",), "sang": 45.0},
    "rein_gauche": {"couches": ("organe",), "sang": 25.0},
    "rein_droit": {"couches": ("organe",), "sang": 25.0},
    "estomac": {"couches": ("organe",), "sang": 15.0},
    "intestin": {"couches": ("organe",), "sang": 25.0},
    "cou": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os", "organe"), "sang": 22.0},
    "colonne": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os", "organe"), "sang": 30.0},
    "machoire": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 8.0},
    "voies_respiratoires": {"couches": ("organe",), "sang": 12.0},
    "oreille_gauche": {"couches": ("organe",), "sang": 3.0},
    "oreille_droite": {"couches": ("organe",), "sang": 3.0},
    "main_gauche": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 8.0, "membre": True},
    "main_droite": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 8.0, "membre": True},
    "pied_gauche": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 10.0, "membre": True},
    "pied_droit": {"couches": ("epiderme", "derme", "hypoderme", "muscle", "os"), "sang": 10.0, "membre": True},
    "pancreas": {"couches": ("organe",), "sang": 12.0},
    "rate": {"couches": ("organe",), "sang": 20.0},
    "gonades": {"couches": ("organe",), "sang": 8.0},
    "organe_reproducteur": {"couches": ("organe",), "sang": 10.0},
    **{k:{"couches":("organe",),"sang":v} for k,v in (("ovaire_gauche",8.),("ovaire_droit",8.),("trompe_gauche",3.),("trompe_droite",3.),("uterus",30.),("col_uterin",8.),("vagin",8.),("testicule_gauche",8.),("testicule_droit",8.),("epididyme_gauche",3.),("epididyme_droit",3.),("canal_deferent_gauche",2.),("canal_deferent_droit",2.),("prostate",8.),("penis",10.))},
}

NERFS_PARTIES = (
    "bras_gauche", "bras_droit", "jambe_gauche", "jambe_droite",
    "main_gauche", "main_droite", "pied_gauche", "pied_droit",
)
PARENT_ANATOMIE = {
    "main_gauche": "bras_gauche", "main_droite": "bras_droit",
    "pied_gauche": "jambe_gauche", "pied_droit": "jambe_droite",
}

# externe/interne : fractions du débit maximal de la partie à gravité 1000.
MECANISMES = {
    "contondant": {"ouvert": 0, "externe": 0.0, "interne": 0.20, "contamination": 0.0, "necrose": 0.08, "douleur": 0.90},
    "tranchant": {"ouvert": 1, "externe": 1.0, "interne": 0.12, "contamination": 0.28, "necrose": 0.04, "douleur": 0.85},
    "perforant": {"ouvert": 1, "externe": 0.65, "interne": 0.55, "contamination": 0.42, "necrose": 0.12, "douleur": 0.95},
    "ecrasement": {"ouvert": 1, "externe": 0.45, "interne": 0.60, "contamination": 0.45, "necrose": 0.58, "douleur": 1.00},
    "brulure": {"ouvert": 0, "externe": 0.0, "interne": 0.0, "contamination": 0.12, "necrose": 0.72, "douleur": 1.00},
    "chimique": {"ouvert": 0, "externe": 0.0, "interne": 0.0, "contamination": 0.0, "necrose": 0.65, "douleur": 0.95},
    "froid": {"ouvert": 0, "externe": 0.0, "interne": 0.0, "contamination": 0.0, "necrose": 0.70, "douleur": 0.55},
    "irradiation": {"ouvert": 0, "externe": 0.0, "interne": 0.02, "contamination": 0.0, "necrose": 0.38, "douleur": 0.20},
}

AGENTS = {
    "bacterie": {"croissance": 0.0018, "traitement": "antibiotique", "classe": "bacterie"},
    "virus": {"croissance": 0.0010, "traitement": "antiviral", "classe": "virus"},
    "champignon": {"croissance": 0.0007, "traitement": "antifongique", "classe": "champignon"},
}

REGIONS = (
    "tronc_cerebral", "thalamus", "prefrontal", "memoire",
    "moteur_gauche", "moteur_droit", "langage_production",
    "langage_comprehension", "visuel_gauche", "visuel_droit", "auditif", "cerelet",
)
CONNEXIONS = (
    ("tronc_cerebral", "thalamus"),
    ("thalamus", "prefrontal"),
    ("thalamus", "moteur_gauche"),
    ("thalamus", "moteur_droit"),
    ("prefrontal", "memoire"),
    ("prefrontal", "langage_production"),
    ("prefrontal", "langage_comprehension"),
    ("langage_production", "langage_comprehension"),
    ("thalamus", "visuel_gauche"),
    ("thalamus", "visuel_droit"),
    ("thalamus", "auditif"),
    ("cerelet", "moteur_gauche"),
    ("cerelet", "moteur_droit"),
)
NEUROLOGIQUES = {"ischemie", "necrose", "deconnexion", "axonale_diffuse"}


def _borne(x, lo=0.0, hi=ECHELLE):
    return min(hi, max(lo, x))


def _entier(x, nom="gravite"):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= ECHELLE:
        raise ValueError(f"{nom} doit être compris entre 0 et 1000.")
    return int(round(x))


def _cle(a, b):
    return "|".join(sorted((a, b)))


def _etat(c):
    etat = c.vie.setdefault("sante", {"version": 2, "gens": {}})
    etat.setdefault("version", 2)
    etat["version"] = 2
    etat.setdefault("gens", {})
    etat.setdefault("confidentialite", {
        "ethique_commandement": 800,
        "ethique_equipage": 800,
        "automatise": False,
        "securite": 700,
        "consentements": {},
        "compromission": None,
        "journal": [],
    })
    return etat


def _cerveau():
    return {
        "regions": {r: 0 for r in REGIONS},  # nécrose irréversible
        "connexions": {_cle(a, b): ECHELLE for a, b in CONNEXIONS},
        "ischemies": {},
    }


def initialiser(c, nom, minute=0, masse_kg=70.0, constitution=500):
    """Crée ou retrouve un corps. La constitution module défenses et hémostase."""
    if not nom or minute < 0 or masse_kg <= 0:
        raise ValueError("Nom, minute et masse doivent être valides.")
    constitution = _entier(constitution, "constitution")
    gens = _etat(c)["gens"]
    if nom in gens:
        p = gens[nom]
        # Les sauvegardes du premier socle restent jouables : les champs ajoutés
        # sont neutres tant qu'aucun évènement correspondant n'est déclaré.
        for cle, defaut in (
            ("maladies", []), ("expositions", []), ("amputations", {}),
            ("atrophies", {}), ("protheses", {}), ("supports", {}),
            ("rehydratation", {"jusqua": 0, "effet": 0}),
            ("environnement", {"gravite": ECHELLE, "confinement": 0}),
        ):
            p.setdefault(cle, json.loads(json.dumps(defaut)))
        p.setdefault("nerfs", {partie: ECHELLE for partie in NERFS_PARTIES})
        p.setdefault("stress", 0.0)
        p.setdefault("o2_cellulaire", p.get("oxygenation", ECHELLE))
        cerveau = p.setdefault("cerveau", _cerveau())
        for region in REGIONS:
            cerveau["regions"].setdefault(region, 0)
        for a, b in CONNEXIONS:
            cerveau["connexions"].setdefault(_cle(a, b), ECHELLE)
        cerveau.setdefault("ischemies", {})
        for exposition in p["expositions"]:
            ancienne_unite = exposition.get("unite")
            exposition.setdefault("unite_reference", ancienne_unite)
            if exposition.get("continu"):
                exposition["unite"] = {"ppm·min": "ppm", "mg·min/m³": "mg/m³"}.get(
                    ancienne_unite, ancienne_unite)
        return p
    total = round(70.0 * masse_kg, 3)  # volume sanguin de départ, paramètre de jeu
    p = {
        "minute": int(minute),
        "arrivee": int(minute),
        "masse_kg": float(masse_kg),
        "constitution": constitution,
        "sang_total_ml": total,
        "sang_ml": total,
        "apport_o2": ECHELLE,
        "oxygenation": ECHELLE,
        "o2_cellulaire": ECHELLE,
        "immunite": 600 + constitution * 350 // 1000,
        "nutrition": ECHELLE,
        "stress": 0.0,
        "analgesie": {"jusqua": 0, "effet": 0},
        "lesions": [],
        "infections": [],
        "neurologiques": [],
        "maladies": [],
        "expositions": [],
        "diagnostics": {},
        "nerfs": {partie: ECHELLE for partie in NERFS_PARTIES},
        "amputations": {},
        "atrophies": {},
        "protheses": {},
        "supports": {},
        "rehydratation": {"jusqua": 0, "effet": 0},
        "environnement": {"gravite": ECHELLE, "confinement": 0},
        "cerveau": _cerveau(),
        "anoxie_minutes": 0,
        "choc_minutes": 0,
        "decede": False,
        "cause": None,
        "journal": [],
        "prochain": 1,
    }
    gens[nom] = p
    return p


def _personne(c, nom, minute=None):
    p = initialiser(c, nom, 0 if minute is None else minute)
    if minute is not None:
        _jusqua(c, nom, p, minute)
    return p


def _identifiant(p, prefixe):
    n = p["prochain"]
    p["prochain"] += 1
    return f"{prefixe}-{n}"


def _diagnostic(p, identifiant):
    return p["diagnostics"].get(identifiant, {}).get("confirme", False)


def _degats(mecanisme, couches, profondeur, gravite):
    if profondeur not in couches:
        raise ValueError(f"Profondeur {profondeur!r} impossible pour cette partie.")
    limite = couches.index(profondeur)
    r = {}
    for i, tissu in enumerate(couches[:limite + 1]):
        progression = (i + 1) / (limite + 1)
        if mecanisme == "contondant":
            facteur = 0.25 + 0.75 * progression
        elif mecanisme == "perforant":
            facteur = 0.35 + 0.65 * progression
        elif mecanisme == "ecrasement":
            facteur = 0.70 + 0.30 * progression
        elif mecanisme in ("brulure", "chimique", "froid", "irradiation"):
            facteur = 1.10 - 0.20 * progression
        else:  # tranchant : le trajet est atteint sur toute sa profondeur
            facteur = 1.0
        total = int(round(gravite * facteur))
        necrose = int(round(total * MECANISMES[mecanisme]["necrose"]))
        r[tissu] = {
            "vivant": total - necrose,
            "necrose": necrose,          # perte fonctionnelle irréversible
            "necrotique": necrose,       # tissu mort encore présent, débridable
        }
    return r


def traumatisme(c, nom, partie, mecanisme, gravite, profondeur, minute, *,
                identifiant=None, ouvert=None, etiologie="indeterminee"):
    """Ajoute une blessure mécanique ou physico-chimique et renvoie sa fiche cachée.

    À profondeur osseuse égale, un contondant laisse par défaut la peau fermée
    alors qu'un tranchant ouvre un trajet contaminé jusqu'à l'os. ``ouvert=True``
    permet aussi de décrire une fracture ouverte d'origine contondante.
    """
    if partie not in ANATOMIE:
        raise ValueError(f"Partie anatomique inconnue : {partie}.")
    if mecanisme not in MECANISMES:
        raise ValueError(f"Mécanisme inconnu : {mecanisme}.")
    gravite = _entier(gravite)
    if not gravite:
        raise ValueError("Une lésion nulle n'est pas enregistrée.")
    p = _personne(c, nom, minute)
    if p["decede"]:
        raise ValueError("On ne peut plus blesser une personne décédée dans ce moteur.")
    prof = MECANISMES[mecanisme]
    couches = ANATOMIE[partie]["couches"]
    if profondeur=="os" and mecanisme in ("contondant","ecrasement"):
        gravite=min(1000,round(gravite*(1+.5*max(0.,1000-p.get("densite_osseuse",1000))/1000)))
    tissus = _degats(mecanisme, couches, profondeur, gravite)
    if ouvert is not None and not isinstance(ouvert, bool):
        raise ValueError("Le caractère ouvert doit être booléen ou laissé implicite.")
    if ouvert is None:
        ouvert = bool(prof["ouvert"] and couches.index(profondeur) >= 1)
        if mecanisme == "ecrasement":
            ouvert = ouvert and gravite >= 500
        if mecanisme in ("brulure", "chimique", "froid"):
            ouvert = gravite >= 700 and couches.index(profondeur) >= 2
    else:
        ouvert = ouvert and couches.index(profondeur) >= 1
    base = ANATOMIE[partie]["sang"] * (gravite / ECHELLE) ** 1.25
    externe = prof["externe"]
    contamination = prof["contamination"]
    if mecanisme == "contondant" and ouvert:
        # Une ouverture secondaire au contondant ajoute un trajet, sans changer
        # la répartition des dommages déjà calculés dans les tissus profonds.
        externe = 0.35
        contamination = 0.25
    profondeur_relative = (couches.index(profondeur) + 1) / len(couches)
    lesion = {
        "id": identifiant or _identifiant(p, "trauma"),
        "categorie": "trauma",
        "minute": int(minute),
        "partie": partie,
        "etiologie": etiologie,
        "mecanisme": mecanisme,
        "gravite": gravite,
        "profondeur": profondeur,
        "tissus": tissus,
        "ouvert": ouvert,
        "contamination": int(round(gravite * contamination)) if ouvert else 0,
        "hemorragie_externe": round(base * externe, 6) if ouvert else 0.0,
        "hemorragie_interne": round(base * prof["interne"] * profondeur_relative, 6),
        "perte_externe_ml": 0.0,
        "perte_interne_ml": 0.0,
        "hemostase": 0.0,
        "compression": {"jusqua": 0, "effet": 0},
        "garrot": {"jusqua": 0, "effet": 0},
        "garrot_minutes": 0,
        "chirurgie": False,
        "immobilise": False,
        "debride": False,
        "ferme": False,
    }
    p["lesions"].append(lesion)
    p["journal"].append({"minute": int(minute), "type": "trauma", "id": lesion["id"], "partie": partie})
    return lesion


# Vitesse de récupération du dommage réversible, en points par minute à
# oxygénation et nutrition suffisantes. La nécrose n'entre jamais dans ce calcul.
REPARATION = {
    "epiderme": 1 / (4 * JOUR),
    "derme": 1 / (7 * JOUR),
    "hypoderme": 1 / (10 * JOUR),
    "muscle": 1 / (21 * JOUR),
    "os": 1 / (42 * JOUR),
    "organe": 1 / (30 * JOUR),
}
POIDS_FONCTION = {
    "epiderme": 0.03, "derme": 0.05, "hypoderme": 0.07,
    "muscle": 0.35, "os": 0.40, "organe": 1.0,
}
NATURES_TRAITEMENTS = {
    "analgesie": "symptomatique",
    "compression": "symptomatique",
    "garrot": "symptomatique",
    "chirurgie": "etiologique",
    "reperfusion": "etiologique",
    "antibiotique": "etiologique",
    "antiviral": "etiologique",
    "antifongique": "etiologique",
    "immobilisation": "support",
    "suture": "support",
    "debridement": "support",
}


def _actif(dispositif, minute):
    return bool(dispositif and dispositif.get("jusqua", 0) > minute)


def _effet(dispositif, minute):
    return PK.effet(dispositif) if _actif(dispositif, minute) else 0.0


def _fiche(p, identifiant):
    for collection in ("lesions", "infections", "neurologiques", "maladies", "expositions"):
        for fiche in p.get(collection, ()):
            if fiche["id"] == identifiant:
                return fiche
    raise ValueError(f"Lésion ou épisode inconnu : {identifiant}.")


def _resultat(p, action, minute, applique, cible=None, raison=None):
    r = {
        "applique": bool(applique),
        "action": action,
        "nature": NATURES_TRAITEMENTS[action],
        "minute": int(minute),
        "cible": cible,
    }
    if raison:
        r["raison"] = raison
    p["journal"].append({"type": "traitement", **r})
    return r


def _integrite(p, partie, tissu=None):
    if partie not in ANATOMIE:
        raise ValueError(f"Partie anatomique inconnue : {partie}.")
    dommage = 0.0
    for lesion in p["lesions"]:
        if lesion["partie"] != partie:
            continue
        for t, etat in lesion["tissus"].items():
            if tissu is None or t == tissu:
                dommage += etat["vivant"] + etat["necrose"]
    return _borne(ECHELLE - dommage)


def _fonction_partie(p, partie):
    if ANATOMIE[partie]["couches"] == ("organe",):
        return _integrite(p, partie, "organe")
    total, poids = 0.0, 0.0
    for tissu in ANATOMIE[partie]["couches"]:
        w = POIDS_FONCTION[tissu]
        total += _integrite(p, partie, tissu) * w
        poids += w
    return total / poids if poids else ECHELLE


def _connexion(cerveau, a, b):
    return cerveau["connexions"].get(_cle(a, b), 0)


def _connectivite(cerveau, region, depart="tronc_cerebral"):
    """Meilleure chaîne fonctionnelle, sans confondre intégrité et connexion."""
    if region == depart:
        return ECHELLE
    liens = cerveau["connexions"]
    if len(liens) == len(CONNEXIONS) and min(liens.values()) >= ECHELLE:
        return ECHELLE  # aucun lien atteint : tout le réseau est relié
    scores = {r: 0.0 for r in REGIONS}
    scores[depart] = ECHELLE
    # Relaxation en largeur maximale : un réseau peut conserver un chemin de
    # contournement, mais aucun chemin ne peut être meilleur que son maillon.
    for _ in range(len(REGIONS)):
        change = False
        for a, b in CONNEXIONS:
            lien = _connexion(cerveau, a, b)
            for source, cible in ((a, b), (b, a)):
                score = scores[source] * lien / ECHELLE
                if score > scores[cible] + 1e-9:
                    scores[cible] = score
                    change = True
        if not change:
            break
    return scores[region]


def _ischemie_active(p, region):
    return max((
        n["gravite"] for n in p.get("neurologiques", ())
        if n["mecanisme"] == "ischemie" and n.get("region") == region
        and n.get("actif", False)
    ), default=0)


def _fonction_region(p, region, connectee=True):
    necrose = p["cerveau"]["regions"].get(region, 0)
    perfusion = ECHELLE - _ischemie_active(p, region)
    valeur = _borne(ECHELLE - necrose) * perfusion / ECHELLE
    if connectee and region != "tronc_cerebral":
        valeur *= _connectivite(p["cerveau"], region) / ECHELLE
    return _borne(valeur)


def neurologique(c, nom, mecanisme, minute, *, region=None, connexion=None,
                 gravite=500, identifiant=None, etiologie="indeterminee"):
    """Ajoute une ischémie, nécrose ou déconnexion sans points de vie cérébraux.

    Une déconnexion exige ``connexion=(a, b)``. Une ischémie ou une nécrose
    exige ``region``. L'atteinte axonale diffuse diminue toutes les connexions.
    """
    if mecanisme not in NEUROLOGIQUES:
        raise ValueError(f"Mécanisme neurologique inconnu : {mecanisme}.")
    gravite = _entier(gravite)
    if not gravite:
        raise ValueError("Une atteinte neurologique nulle n'est pas enregistrée.")
    p = _personne(c, nom, minute)
    if p["decede"]:
        raise ValueError("On ne peut plus léser une personne décédée dans ce moteur.")
    if mecanisme in ("ischemie", "necrose"):
        if region not in REGIONS:
            raise ValueError("Une région cérébrale valide est nécessaire.")
    if mecanisme == "deconnexion":
        if (not connexion or len(connexion) != 2
                or _cle(*connexion) not in p["cerveau"]["connexions"]):
            raise ValueError("La connexion doit appartenir au réseau cérébral déclaré.")
        region = None
    if mecanisme == "axonale_diffuse":
        region, connexion = None, None
    fiche = {
        "id": identifiant or _identifiant(p, "neuro"),
        "categorie": "neurologique",
        "minute": int(minute),
        "etiologie": etiologie,
        "mecanisme": mecanisme,
        "region": region,
        "connexion": list(connexion) if connexion else None,
        "gravite": gravite,
        "actif": mecanisme == "ischemie",
        "reperfusion": None,
    }
    cerveau = p["cerveau"]
    if mecanisme == "necrose":
        cerveau["regions"][region] = _borne(cerveau["regions"][region] + gravite)
    elif mecanisme == "deconnexion":
        cle = _cle(*connexion)
        cerveau["connexions"][cle] = min(cerveau["connexions"][cle], ECHELLE - gravite)
    elif mecanisme == "axonale_diffuse":
        for cle in cerveau["connexions"]:
            cerveau["connexions"][cle] *= (ECHELLE - gravite) / ECHELLE
    p.setdefault("neurologiques", []).append(fiche)
    p["journal"].append({
        "minute": int(minute), "type": "neurologie", "id": fiche["id"],
        "mecanisme": mecanisme,
    })
    return fiche


def infecter(c, nom, agent, charge, minute, *, partie=None, source=None,
             identifiant=None):
    """Introduit un inoculum ; contamination traumatique et infection sont distinctes."""
    if agent not in AGENTS:
        raise ValueError(f"Agent infectieux inconnu : {agent}.")
    if partie is not None and partie not in ANATOMIE:
        raise ValueError(f"Partie anatomique inconnue : {partie}.")
    charge = _entier(charge, "charge")
    if not charge:
        raise ValueError("Une infection doit avoir une charge initiale positive.")
    p = _personne(c, nom, minute)
    if p["decede"]:
        raise ValueError("Le moteur ne fait pas évoluer une infection après le décès.")
    infection = {
        "id": identifiant or _identifiant(p, "infection"),
        "categorie": "infection",
        "minute": int(minute),
        "agent": agent,
        "partie": partie,
        "source": source,
        "charge": float(charge),
        "charge_max": float(charge),
        "traitement": None,
        "resolue": False,
    }
    if AGENTS[agent].get("classe") == "bacterie":
        infection["resistances"] = {"antibiotique": IM.RESISTANCE_INITIALE}
    p["infections"].append(infection)
    p["journal"].append({
        "minute": int(minute), "type": "infection", "id": infection["id"],
        "partie": partie,
    })
    return infection


def _inflammation(p):
    return max((i["charge"] * AGENTS[i["agent"]].get("inflammation_systemique",1.)
                for i in p["infections"] if not i["resolue"]), default=0.0)


def _volume(p):
    return _borne(p["sang_ml"] / p["sang_total_ml"] * ECHELLE)


def _capacite_locale(p, partie):
    amputations = p.get("amputations", {})
    parent = PARENT_ANATOMIE.get(partie)
    amputee = bool(amputations.get(partie) or (parent and amputations.get(parent)))
    if amputee:
        protheses = p.get("protheses", {})
        if partie in protheses:
            return float(protheses[partie]["efficacite"])
        # Une prothèse de membre proximal peut inclure une fonction terminale,
        # moins performante que celle d'une prothèse spécifiquement distale.
        if parent and parent in protheses:
            return float(protheses[parent]["efficacite"]) * 0.75
        return 0.0
    valeur = _fonction_partie(p, partie)
    valeur *= p.get("nerfs", {}).get(partie, ECHELLE) / ECHELLE
    valeur *= 1 - 0.70 * p.get("atrophies", {}).get(partie, 0) / ECHELLE
    return _borne(valeur)


def _circulation(p):
    coeur = _fonction_partie(p, "coeur")
    rehydratation = _effet(p.get("rehydratation"), p["minute"])
    # Les solutés soutiennent transitoirement le remplissage, sans créer de
    # sang, arrêter une hémorragie ou restaurer le transport d'oxygène.
    volume_effectif = _borne(_volume(p) + 180 * rehydratation)
    # En dessous d'environ 35 % du volume initial, le débit efficace s'effondre.
    volémie = _borne((volume_effectif - 350) / 650 * ECHELLE)
    choc = _borne(ECHELLE - max(0.0, _inflammation(p) - 700) * 0.80)
    base = _borne(coeur * volémie * choc / (ECHELLE * ECHELLE))
    naturelle = base * _effets_contexte(p)["circulation"]
    assistance = _effet(p.get("supports", {}).get("circulatoire"), p["minute"])
    mecanique = assistance * ECHELLE * volémie / ECHELLE * (0.5 + 0.5 * choc / ECHELLE)
    return _borne(max(naturelle, mecanique))


def _respiration(p, *, sans_assistance=False):
    poumons = (_fonction_partie(p, "poumon_gauche")
               + _fonction_partie(p, "poumon_droit")) / 2
    commande = _fonction_region(p, "tronc_cerebral", connectee=False)
    voies = _capacite_locale(p, "voies_respiratoires")
    base = _borne(poumons * commande * voies / (ECHELLE * ECHELLE))
    naturelle = base * _effets_contexte(p)["respiration"]
    # Le ventilateur supplée la commande, pas le parenchyme ni les voies aériennes.
    assistance = 0. if sans_assistance else _effet(p.get("supports", {}).get("respiratoire"), p["minute"])
    mecanique = assistance * poumons * voies / ECHELLE
    return _borne(max(naturelle, mecanique))


def _douleur(p):
    douleur = 0.0
    for lesion in p["lesions"]:
        dommage = sum(t["vivant"] + t["necrose"] for t in lesion["tissus"].values())
        profondeur = 0.55 + 0.45 * (ANATOMIE[lesion["partie"]]["couches"].index(
            lesion["profondeur"]) + 1) / len(ANATOMIE[lesion["partie"]]["couches"])
        douleur += dommage * MECANISMES[lesion["mecanisme"]]["douleur"] * profondeur / 3
    douleur = _borne(douleur)
    return round(_borne(douleur * (1 - 0.85 * _effet(p["analgesie"], p["minute"]))))


def _capacites(p):
    contexte = _effets_contexte(p)
    oxy = p.get("o2_cellulaire", p["oxygenation"])
    circulation = _circulation(p)
    respiration = _respiration(p)
    tronc = _fonction_region(p, "tronc_cerebral", connectee=False)
    thalamus = _fonction_region(p, "thalamus")
    eveil_oxy = _borne((oxy - 180) / 620 * ECHELLE)
    conscience = min(eveil_oxy, (tronc + thalamus) / 2,
                     _borne((circulation - 80) / 620 * ECHELLE))
    conscience *= contexte["conscience"]
    moteur_gauche = _fonction_region(p, "moteur_gauche")  # commande le côté droit
    moteur_droit = _fonction_region(p, "moteur_droit")
    jambe_gauche = (_capacite_locale(p, "jambe_gauche")
                    + _capacite_locale(p, "pied_gauche")) / 2 * moteur_droit / ECHELLE
    jambe_droite = (_capacite_locale(p, "jambe_droite")
                    + _capacite_locale(p, "pied_droit")) / 2 * moteur_gauche / ECHELLE
    bras_gauche = (_capacite_locale(p, "bras_gauche")
                   + _capacite_locale(p, "main_gauche")) / 2 * moteur_droit / ECHELLE
    bras_droit = (_capacite_locale(p, "bras_droit")
                  + _capacite_locale(p, "main_droite")) / 2 * moteur_gauche / ECHELLE
    production = _fonction_region(p, "langage_production")
    comprehension = _fonction_region(p, "langage_comprehension")
    visuel = (_fonction_region(p, "visuel_gauche")
              + _fonction_region(p, "visuel_droit")) / 2
    yeux = (_capacite_locale(p, "oeil_gauche") + _capacite_locale(p, "oeil_droit")) / 2
    oreilles = (_capacite_locale(p, "oreille_gauche")
                + _capacite_locale(p, "oreille_droite")) / 2
    infection = _borne(ECHELLE - max(0.0, _inflammation(p) - 300) * 0.6)
    nutrition = _borne(p["nutrition"])
    reproduction = (_capacite_locale(p, "gonades")
                    * _capacite_locale(p, "organe_reproducteur") / ECHELLE)
    organes=p.get("anatomie_reproductive",())
    if "uterus" in organes:
        voies=max(min(_capacite_locale(p,"ovaire_"+cote),_capacite_locale(p,"trompe_"+("droite" if cote=="droit" else cote))) for cote in ("gauche","droit"))
        reproduction*=min(voies,_capacite_locale(p,"uterus"),_capacite_locale(p,"col_uterin"),_capacite_locale(p,"vagin"))/ECHELLE
    elif "prostate" in organes:
        voies=max(min(_capacite_locale(p,"testicule_"+cote),_capacite_locale(p,"epididyme_"+cote),_capacite_locale(p,"canal_deferent_"+cote)) for cote in ("gauche","droit"))
        reproduction*=min(voies,_capacite_locale(p,"prostate"),_capacite_locale(p,"penis"))/ECHELLE
    valeurs = {k: int(round(_borne(v))) for k, v in {
        "conscience": conscience,
        "mobilite": (jambe_gauche + jambe_droite) / 2 * conscience * contexte["motricite"] / ECHELLE * _vigueur(p),
        "manipulation": (bras_gauche + bras_droit) / 2 * contexte["motricite"] * _vigueur(p),
        "prehension_gauche": bras_gauche * contexte["motricite"],
        "prehension_droite": bras_droit * contexte["motricite"],
        "vision": visuel * yeux / ECHELLE,
        "audition": _fonction_region(p, "auditif") * oreilles / ECHELLE,
        "respiration": respiration,
        "circulation": circulation,
        "digestion": (_capacite_locale(p, "estomac") + _capacite_locale(p, "intestin")) / 2 * contexte["digestion"],
        "communication": (production + comprehension) / 2 * conscience / ECHELLE,
        "cognition": _fonction_region(p, "prefrontal") * conscience / ECHELLE * (0.5 + 0.5 * _vigueur(p)),
        "memoire": _fonction_region(p, "memoire") * conscience / ECHELLE,
        "equilibre": _fonction_region(p, "cerelet", connectee=False)
                     * (moteur_gauche + moteur_droit) / (2 * ECHELLE),
        "immunite": p["immunite"] * nutrition * infection * contexte["immunite"] / (ECHELLE * ECHELLE),
        "reproduction": reproduction * min(nutrition, oxy, infection) / ECHELLE,
    }.items()}
    valeurs["cognition"] = round(valeurs["cognition"] * PH.facteurs(p)["cognition"] * SOM.facteurs(p)["cognition"])
    valeurs["memoire"] = round(valeurs["memoire"] * SOM.facteurs(p)["memoire"])
    valeurs=PH.capacites(p,valeurs)
    for k,v in p.get("maturation",{}).items():
        if k in valeurs:valeurs[k]=round(valeurs[k]*v)
    if p.get("naissance_bord") and p.get("age_biologique",0)<18:valeurs["reproduction"]=0
    return dict.fromkeys(valeurs,0) if p["decede"] else valeurs


def capacites(c, nom):
    """Capacités réelles utilisées par le moteur, et non dossier du joueur."""
    return _capacites(_personne(c, nom))


def traiter(c, nom, cible, action, minute, *, duree=180, effet=700):
    """Applique un geste ou un médicament sans réparer les autres mécanismes.

    Les traitements empiriques sont possibles : le diagnostic n'est pas un
    verrou de jeu. Un antimicrobien non adapté retourne ``applique=False`` et
    ne modifie ni la charge ni le traitement actif de l'infection.
    """
    if action not in NATURES_TRAITEMENTS:
        raise ValueError(f"Traitement inconnu : {action}.")
    if isinstance(duree, bool) or not isinstance(duree, int) or duree <= 0:
        raise ValueError("La durée doit être un nombre entier de minutes positif.")
    effet = _entier(effet, "effet")
    p = _personne(c, nom, minute)
    if p["decede"]:
        raise ValueError("Le moteur ne traite plus une personne décédée.")
    if action == "analgesie":
        p["analgesie"] = PK.administrer(p,p.get("analgesie"),action,minute,duree,effet)
        return _resultat(p, action, minute, True)
    if not cible:
        raise ValueError("Ce traitement exige une lésion ou un épisode cible.")
    fiche = _fiche(p, cible)

    if action in ACTIONS_EXPOSITIONS:
        if fiche["categorie"] != "exposition":
            return _resultat(p, action, minute, False, cible, "cible sans exposition toxique")
        return _traiter_exposition(p, fiche, action, minute, duree, effet)

    if action in ("antibiotique", "antiviral", "antifongique"):
        if fiche["categorie"] != "infection":
            return _resultat(p, action, minute, False, cible, "cible non infectieuse")
        profil_agent = AGENTS[fiche["agent"]]
        attendu = profil_agent["traitement"]
        if profil_agent.get("interdit") == action:
            return _resultat(p, action, minute, False, cible,
                             "traitement contre-indiqué : risque de syndrome hémolytique et urémique")
        if attendu is None or action != attendu:
            return _resultat(p, action, minute, False, cible,
                             f"agent non sensible à {action} ou absence d'indication")
        if fiche["resolue"]:
            return _resultat(p, action, minute, False, cible, "infection déjà résolue")
        fiche["traitement"] = PK.administrer(p,fiche.get("traitement"),action,minute,duree,effet)
        return _resultat(p, action, minute, True, cible)

    if action == "reperfusion":
        if fiche["categorie"] != "neurologique" or fiche["mecanisme"] != "ischemie":
            return _resultat(p, action, minute, False, cible, "pas d'ischémie ciblée")
        if not fiche.get("actif"):
            return _resultat(p, action, minute, False, cible, "ischémie déjà reperfusée")
        fiche["actif"] = False
        fiche["reperfusion"] = int(minute)
        return _resultat(p, action, minute, True, cible)

    if fiche["categorie"] != "trauma":
        return _resultat(p, action, minute, False, cible, "cible non traumatique")
    lesion = fiche
    if action == "compression":
        if lesion["hemorragie_externe"] <= 0 or lesion["chirurgie"]:
            return _resultat(p, action, minute, False, cible,
                             "aucune hémorragie externe compressible")
        # Un pansement déjà posé reste : un geste plus court ne l'abrège pas.
        pose = lesion["compression"]
        garde = pose["jusqua"] > minute
        lesion["compression"] = {"jusqua": max(int(minute + duree), pose["jusqua"] if garde else 0), "effet": max(effet, pose["effet"] if garde else 0)}
    elif action == "garrot":
        if (not ANATOMIE[lesion["partie"]].get("membre")
                or lesion["hemorragie_externe"] <= 0):
            return _resultat(p, action, minute, False, cible,
                             "garrot réservé à une hémorragie externe de membre")
        lesion["garrot"] = {"jusqua": int(minute + duree), "effet": effet}
    elif action == "chirurgie":
        if lesion["hemorragie_interne"] <= 0 and lesion["hemorragie_externe"] <= 0:
            return _resultat(p, action, minute, False, cible, "aucune hémorragie à contrôler")
        lesion["chirurgie"] = True
        lesion["hemostase"] = 1.0
    elif action == "immobilisation":
        if "os" not in lesion["tissus"]:
            return _resultat(p, action, minute, False, cible, "pas d'atteinte osseuse")
        lesion["immobilise"] = True
    elif action == "suture":
        if not lesion["ouvert"]:
            return _resultat(p, action, minute, False, cible, "plaie fermée")
        if lesion["ferme"]:
            return _resultat(p, action, minute, False, cible, "plaie déjà suturée")
        lesion["ferme"] = True
        lesion["hemorragie_externe"] *= 0.20  # les vaisseaux profonds ne sont pas réparés
    elif action == "debridement":
        if not lesion["ouvert"]:
            return _resultat(p, action, minute, False, cible, "pas de trajet accessible")
        if lesion["debride"]:
            return _resultat(p, action, minute, False, cible, "plaie déjà débridée")
        lesion["debride"] = True
        lesion["contamination"] = int(round(lesion["contamination"] * 0.20))
        for tissu in lesion["tissus"].values():
            tissu["necrotique"] = 0.0  # le tissu retiré reste une perte irréversible
    else:  # garde de cohérence si la table et le code divergent un jour
        raise AssertionError(action)
    return _resultat(p, action, minute, True, cible)


def diagnostiquer(c, nom, cible, minute, *, competence=500, materiel=500, soignant=None):
    """Tente une identification ; les échecs ne révèlent aucun détail caché."""
    competence = _entier(competence, "competence")
    materiel = _entier(materiel, "materiel")
    p = _personne(c, nom, minute)
    fiche = _fiche(p, cible)
    dossier = p["diagnostics"].setdefault(cible, {"confirme": False, "essais": 0})
    if dossier["confirme"]:
        return True
    dossier["essais"] += 1
    if fiche["categorie"] == "trauma":
        accessibilite = 170 if fiche["ouvert"] else 40
    elif fiche["categorie"] == "infection":
        accessibilite = int(_borne(fiche["charge"] / 4, 0, 250))
    elif fiche["categorie"] == "exposition":
        accessibilite = 130 if fiche["origine"] != "indeterminee" else 60
    else:
        accessibilite = 100
    probabilite = int(_borne((competence + materiel) * 0.43 + accessibilite))
    if competence == ECHELLE and materiel == ECHELLE:
        probabilite = ECHELLE
    orientation = {
        "trauma": "lesion_traumatique_possible",
        "infection": "processus_infectieux_possible",
        "exposition": "exposition_toxique_possible",
        "maladie": "maladie_systemique_possible",
        "neurologique": "deficit_neurologique_possible",
    }[fiche["categorie"]]
    dossier["suspicion"] = {
        "minute": int(minute), "orientation": orientation,
        "confiance_examen": probabilite, "auteur": soignant,
    }
    reussi = tirage(c.graine, "sante", "diagnostic", nom, cible, minute) % ECHELLE < probabilite
    if not reussi:
        return False
    if fiche["categorie"] == "trauma":
        details = {
            "type": "traumatisme", "partie": fiche["partie"],
            "mecanisme": fiche["mecanisme"], "profondeur": fiche["profondeur"],
            "ouvert": fiche["ouvert"], "contamination": fiche["contamination"],
            "tissus": json.loads(json.dumps(fiche["tissus"])),
        }
    elif fiche["categorie"] == "infection":
        details = {
            "type": "infection", "agent": fiche["agent"],
            "partie": fiche["partie"], "charge": round(fiche["charge"], 3),
        }
    elif fiche["categorie"] == "exposition":
        details = {
            "type": "exposition", "substance": fiche["substance"],
            "dose": fiche["dose"], "unite": fiche["unite"], "voie": fiche["voie"],
            "origine": fiche["origine"], "niveau": round(fiche["niveau"], 4),
        }
    elif fiche["categorie"] == "maladie":
        details = {
            "type": "maladie", "maladie": fiche["type"],
            "etiologie": fiche["etiologie"], "gravite": fiche["gravite"],
        }
    else:
        details = {
            "type": "neurologique", "etiologie": fiche.get("etiologie", "indeterminee"),
            "mecanisme": fiche["mecanisme"], "region": fiche.get("region"),
            "connexion": fiche.get("connexion"), "gravite": fiche["gravite"],
        }
    dossier.update(confirme=True, minute=int(minute), details=details, auteur=soignant)
    p["journal"].append({"minute": int(minute), "type": "diagnostic", "id": cible})
    return True


def _debits(p, lesion):
    if lesion.get("hemostase") >= 1 or lesion.get("cicatrisee"):
        return 0.,0.
    externe = lesion["hemorragie_externe"] * (1 - lesion["hemostase"])
    interne = lesion["hemorragie_interne"] * (1 - lesion["hemostase"])
    if lesion["chirurgie"]:
        externe = interne = 0.0
    externe *= 1 - 0.90 * _effet(lesion["compression"], p["minute"])
    externe *= 1 - 0.99 * _effet(lesion["garrot"], p["minute"])
    return max(0.0, externe), max(0.0, interne)


def debit_sanguin(c, nom):
    """Débits instantanés cachés en mL/min, séparés selon leur destination."""
    p = _personne(c, nom)
    externe = interne = 0.0
    for lesion in p["lesions"]:
        e, i = _debits(p, lesion)
        externe += e
        interne += i
    return {"externe": round(externe, 6), "interne": round(interne, 6)}


SYMPTOMES_PUBLICS = {
    "depression_respiratoire_combinee": "depression_respiratoire",
    "bronchospasme_beta_bloquant": "bronchospasme",
    "bronchospasme_infectieux": "bronchospasme",
    "cardiotoxicite_cocaine_ethanol": "trouble_cardiaque",
    "convulsions_sur_fievre": "convulsions",
    "confusion_hypoglycemique": "confusion",
    "asphyxie_combinee": "detresse_respiratoire",
}


def _symptomes_observables(contexte):
    publics = {}
    for nom, niveau in contexte["symptomes"].items():
        # Un risque futur ou une atteinte d'organe demande un examen : ce ne
        # sont pas des signes directement visibles dans le canal observation.
        if "risque" in nom or nom.endswith("_possible") or "toxicite_differee" in nom:
            continue
        nom_public = SYMPTOMES_PUBLICS.get(nom, nom)
        publics[nom_public] = max(publics.get(nom_public, 0), niveau)
    return dict(sorted(publics.items()))


def signes(c, nom):
    """Signes observables ; aucun agent, trajet profond ou diagnostic caché."""
    p = _personne(c, nom)
    cap = _capacites(p)
    contexte = _effets_contexte(p)
    plaies = []
    for lesion in p["lesions"]:
        if not lesion["ouvert"]:
            continue
        externe, _ = _debits(p, lesion)
        plaies.append({
            "partie": lesion["partie"],
            "ouverte": not lesion["ferme"],
            "saignement": "abondant" if externe >= 15 else "modere" if externe >= 3 else "faible" if externe > 0.05 else "absent",
        })
    if p["decede"]:
        etat = "deces"
    elif cap["conscience"] < 150:
        etat = "inconscient"
    elif cap["conscience"] < 600:
        etat = "obnubile"
    else:
        etat = "conscient"
    return {
        "etat": etat,
        "douleur": _douleur(p),
        "plaies": plaies,
        "fievre": _inflammation(p) >= 200,
        "paleur": _volume(p) < 750 or MET.transport(p)<.75,
        "essoufflement": p.get("o2_cellulaire", p["oxygenation"]) < 750,
        "mobilite": cap["mobilite"],
        "communication": cap["communication"],
        "symptomes": _symptomes_observables(contexte),
        "decede": p["decede"],
    }


def resume(c, nom, canal="observation", minute=None):
    """Vue joueur filtrée par canal, consentement, éthique et compromission."""
    if canal not in ("observation", "medical", "patient", "commandement", "public", "externe"):
        raise ValueError("Canal d'information médical inconnu.")
    p = _personne(c, nom)
    if minute is None:
        minute = p["minute"]
    if isinstance(minute, bool) or not isinstance(minute, int) or minute < p["minute"]:
        raise ValueError("La consultation ne peut pas précéder l'état courant.")
    return resume_avec_acces(c, nom, canal, minute)


def regler_oxygene(c, nom, apport, minute):
    """Règle l'oxygène disponible dans le milieu ou le ventilateur (0 à 1000)."""
    apport = _entier(apport, "apport_o2")
    p = _personne(c, nom, minute)
    p["apport_o2"] = apport
    p["journal"].append({"minute": int(minute), "type": "oxygene", "apport": apport})


def exporter(c):
    """Copie strictement JSON de l'état médical, sans révélateur automatique."""
    return json.loads(json.dumps(_etat(c)))


def _decede(p, cause):
    if p["decede"]:
        return
    p["decede"] = True
    p["cause"] = cause
    p["journal"].append({
        "minute": int(p["minute"] + 1), "type": "deces", "cause": cause,
    })


CAILLOT = 5.0        # mL/min


def _evoluer_lesion(c, nom, p, lesion):
    minute = p["minute"]
    contexte = _effets_contexte(p)
    # L'hémostase dépend de la coagulation et des gestes locaux ; elle ne
    # répare ni les tissus ni l'os. La chirurgie a déjà fixé l'hémostase à 1.
    if not lesion["chirurgie"] and lesion["hemostase"] < 1:
        naturelle = (0.00008 + 0.00016 * p["constitution"] / ECHELLE) * contexte["coagulation"]
        # Un petit vaisseau se bouche seul en une heure environ ; au-delà de CAILLOT mL/min, le sang emporte le caillot.
        # Comprimer aide donc deux fois : la main ralentit le sang, et le caillot tient.
        naturelle += 0.02 * max(0.0, 1 - sum(_debits(p, lesion)) / CAILLOT) ** 2 * contexte["coagulation"]
        compression = 0.003 * _effet(lesion["compression"], minute)
        lesion["hemostase"] = _borne(lesion["hemostase"] + naturelle + compression, 0, 1.)
    externe, interne = _debits(p, lesion)
    total = externe + interne
    if total > 0 and p["sang_ml"] > 0:
        facteur = min(1.0, p["sang_ml"] / total)
        externe *= facteur
        interne *= facteur
        lesion["perte_externe_ml"] += externe
        lesion["perte_interne_ml"] += interne
        MET.perte_sang(p,externe+interne)
        p["sang_ml"] = max(0.0, p["sang_ml"] - externe - interne)

    garrot = _effet(lesion["garrot"], minute)
    if garrot:
        lesion["garrot_minutes"] += 1
        if lesion["garrot_minutes"] > 120:
            # Au-delà du délai de jeu choisi, l'arrêt prolongé de perfusion
            # ajoute une perte irréversible, sans transformer le garrot en soin.
            for tissu in ("hypoderme", "muscle"):
                if tissu in lesion["tissus"]:
                    ajout = 0.12 * garrot
                    lesion["tissus"][tissu]["necrose"] += ajout
                    lesion["tissus"][tissu]["necrotique"] += ajout

    if p["oxygenation"] > 500 and _volume(p) > 500 and _inflammation(p) < 800:
        for tissu, etat in lesion["tissus"].items():
            # REPARATION est une fraction de tissu par minute, les dégâts sont sur 1000.
            vitesse = ECHELLE * REPARATION[tissu]
            if tissu == "os":
                vitesse *= 1.0 if lesion["immobilise"] else 0.12
            elif lesion["ouvert"] and not lesion["ferme"]:
                vitesse *= 0.55
            vitesse *= (0.5 + p["nutrition"] / (2 * ECHELLE))
            vitesse *= 0.5 + p["oxygenation"] / (2 * ECHELLE)
            vitesse *= contexte["cicatrisation"] * p.get("facteur_repos", 1.0)
            # Une atteinte importante requiert un soutien régulier ; au mieux on
            # retrouve la vitesse nominale du tissu. Jamais de bonus surnaturel.
            if lesion["gravite"] >= 500:
                vitesse *= .65 + .35 * _effet(p.get("soutien_tissulaire"), minute)
            etat["vivant"] = max(0.0, etat["vivant"] - vitesse)

    # La fermeture naturelle concerne la peau ; les dommages profonds et
    # les séquelles restent dans la même fiche anatomique.
    peau=[t for k,t in lesion["tissus"].items() if k in ("epiderme","derme")]
    if peau and all(t["vivant"]<=1e-8 and t["necrotique"]<=1e-8 for t in peau):
        lesion["ferme"]=True
        lesion["contamination"]=0
    if all(t["vivant"]<=1e-8 and t["necrotique"]<=1e-8 for t in lesion["tissus"].values()):
        lesion["cicatrisee"]=True
        lesion["hemostase"]=1.
        lesion["contamination"]=0
    if lesion["contamination"] > 0 and not lesion["ferme"]:
        deja = any(i.get("source") == lesion["id"] for i in p["infections"])
        if not deja:
            risque = lesion["contamination"] * (0.35 if lesion["debride"] else 1.0)
            # Le tirage est indexé par la minute absolue : avancer par blocs ne
            # change donc jamais la suite d'événements ni sa reproductibilité.
            if tirage(c.graine, "sante", "contamination", nom,
                      lesion["id"], minute) % 1_000_000 < 2 * risque:
                infecter(c, nom, "bacterie", max(20, int(lesion["contamination"] // 5)),
                         minute, partie=lesion["partie"], source=lesion["id"])


def _charge_sans_antimicrobien(p,infection,charge):
    immunite = _capacites(p)["immunite"] / ECHELLE
    profil=AGENTS[infection["agent"]]
    # Les infections autolimitées acquièrent une réponse immunitaire adaptative ;
    # elles ne sont pas un sepsis croissant par défaut.
    if IM.reponse(p,infection,profil,immunite):
        defense=max(.08,p["immunite"]/1000* _effets_contexte(p)["immunite"])
        return charge-charge*.003*defense-.06*defense
    croissance = profil["croissance"] * (1.15 - immunite)
    return charge+charge*croissance-.02*immunite


def _evoluer_infection(p, infection):
    if infection["resolue"]:
        return
    charge = infection["charge"]
    traitement = infection.get("traitement")
    if _actif(traitement, p["minute"]):
        # Seul le traitement validé pour cet agent a pu être enregistré. Les
        # fractions sensibles et résistantes restent un seul épisode agrégé :
        # la seconde continue à croître ou à être contrôlée par l'immunité.
        effet = _effet(traitement,p["minute"])
        sensibilite=IM.sensibilite(infection,traitement["type"])
        sensible=charge*sensibilite*(1-0.004*effet)-0.05*sensibilite
        resistant=charge*(1-sensibilite)
        if resistant>0:resistant=_charge_sans_antimicrobien(p,infection,resistant)
        charge=sensible+resistant
        IM.selectionner(infection,traitement["type"],effet)
    else:
        charge=_charge_sans_antimicrobien(p,infection,charge)
    infection["charge"] = _borne(charge, 0, 1800)
    infection["charge_max"] = max(infection["charge_max"], infection["charge"])
    if infection["charge"] < 1:
        infection["charge"] = 0.0
        infection["resolue"] = True
        infection["minute_resolution"] = p["minute"]
        # La fin de la maladie ne fait pas disparaître le médicament déjà absorbé.
        if not PK.actif_metabolique(infection.get("traitement")):
            infection["traitement"] = None


def _evoluer_cerveau(p):
    for fiche in p.get("neurologiques", ()):
        if fiche["mecanisme"] != "ischemie" or not fiche.get("actif"):
            continue
        region = fiche["region"]
        # Pénombre : progression graduée selon le déficit de perfusion, pas une
        # mort instantanée de toute l'aire. La nécrose accumulée est définitive.
        progression = 3.0 * (fiche["gravite"] / ECHELLE) ** 2
        p["cerveau"]["regions"][region] = _borne(
            p["cerveau"]["regions"][region] + progression)


def _evoluer_oxygene(p):
    # Seuls le souffle et le sang comptent ici, et cette ligne se joue à chaque minute de chaque corps.
    cap = {"respiration": int(round(_borne(_respiration(p)))), "circulation": int(round(_borne(_circulation(p))))}
    contexte = _effets_contexte(p)
    cible = (p["apport_o2"] * cap["respiration"] * cap["circulation"]
             * contexte["transport_o2"] / (ECHELLE * ECHELLE))
    vitesse = 0.18 if cible < p["oxygenation"] else 0.08
    p["oxygenation"] = _borne(p["oxygenation"] + (cible - p["oxygenation"]) * vitesse)
    cible_cellulaire = cible * contexte["utilisation_o2"]
    cellulaire = p.get("o2_cellulaire", p["oxygenation"])
    vitesse = 0.18 if cible_cellulaire < cellulaire else 0.08
    p["o2_cellulaire"] = _borne(cellulaire + (cible_cellulaire - cellulaire) * vitesse)
    if p["o2_cellulaire"] < 200:
        p["anoxie_minutes"] += 1
        for region, vitesse in (("memoire", 10), ("prefrontal", 8), ("tronc_cerebral", 4)):
            p["cerveau"]["regions"][region] = _borne(
                p["cerveau"]["regions"][region] + vitesse)
    else:
        p["anoxie_minutes"] = max(0, p["anoxie_minutes"] - 2)
    if _inflammation(p) > 1400 and cap["circulation"] < 250:
        p["choc_minutes"] += 1
    else:
        p["choc_minutes"] = max(0, p["choc_minutes"] - 1)

    if p["cerveau"]["regions"]["tronc_cerebral"] >= ECHELLE:
        _decede(p, "destruction du tronc cérébral")
    elif (_fonction_partie(p, "coeur") <= 0
          and _effet(p.get("supports", {}).get("circulatoire"), p["minute"]) <= 0):
        _decede(p, "destruction cardiaque")
    elif _volume(p) <= 250:
        _decede(p, "hémorragie et effondrement circulatoire")
    elif p["anoxie_minutes"] >= 10:
        _decede(p, "anoxie cérébrale prolongée")
    elif p["choc_minutes"] >= 120:
        _decede(p, "choc septique réfractaire")


def _minute(c, nom, p):
    if p["decede"]:
        return
    PH.accumuler_gravite(p,1)
    PH.journee(c, nom, p, p["minute"] + 1)
    for exposition in list(p.get("expositions", ())):
        _evoluer_exposition(c, nom, p, exposition)
    for lesion in list(p["lesions"]):
        _evoluer_lesion(c, nom, p, lesion)
    # Une seule progression à la minute du corps ; les traitements gardent
    # leur état de concentration dans leur fiche historique.
    if (p["lesions"] or p["infections"] or p.get("maladies") or p.get("soif",0)
        or p.get("o2_cellulaire",1000)<500 or PK.actif_metabolique(p.get("analgesie"))
        or MET.actif(p) or IM.microbiote_actif(p) or p["nutrition"]<350
        or p.get("masse_erythrocytaire",1)<1):
        ctx=_effets_contexte(p)
        rein,foie=ctx["clairance_renale"],ctx["clairance_hepatique"]
        MET.avancer(p,rein,foie)
        PK.avancer(p.get("analgesie"),rein,foie)
        for infection in p["infections"]:
            PK.avancer(infection.get("traitement"),rein,foie)
            if infection["resolue"] and not PK.actif_metabolique(infection.get("traitement")):
                infection["traitement"]=None
        IM.avancer_microbiote(p,PK.concentrations(p).get("antibiotique",0.))
    for infection in p["infections"]:
        _evoluer_infection(p, infection)
    # Une perte digestive aggrave la dette hydrique existante, pas un choc
    # septique fictif. Un apport réel la compense via abreuver().
    pertes=sum(AGENTS[i["agent"]].get("perte_hydrique",0.)*min(1.,i["charge"]/300)/JOUR
               for i in p["infections"] if not i["resolue"] and p["minute"]-i["minute"]>=AGENTS[i["agent"]]["incubation"])
    if pertes:
        p["soif"]=p.get("soif",0.)+pertes
        if p["soif"]>=SOIF:_decede(p,"déshydratation")
    # Remplacement lent du volume sanguin lorsque la perte est maîtrisée.
    # Pas de restitution instantanée, ni de création pendant l’hémorragie.
    if (p["nutrition"]>=650 and p.get("soif",0)<1 and not any(sum(_debits(p,l))>1e-8 for l in p["lesions"])):
        p["sang_ml"]=min(p["sang_total_ml"],p["sang_ml"]+p["sang_total_ml"]*.025/JOUR)
    _evoluer_cerveau(p)
    _evoluer_environnement(p)
    _evoluer_oxygene(p)


def _stable(p):
    """Vrai pour un corps sain et au repos : une minute de plus n'y change rien."""
    milieu = p.get("environnement") or {}
    return (not PK.actif_metabolique(p.get("analgesie")) and p.get("masse_erythrocytaire",1)>=1
            and not MET.actif(p) and not IM.microbiote_actif(p) and p["nutrition"]>=350
            and p["sang_ml"]>=p["sang_total_ml"] and not (p["lesions"] or p["infections"] or p.get("expositions") or p.get("neurologiques") or p.get("maladies") or p.get("supports"))
            and p["apport_o2"] == p["oxygenation"] == p.get("o2_cellulaire", p["oxygenation"]) == ECHELLE
            and not p["anoxie_minutes"] and not p["choc_minutes"] and not p.get("stress", 0)
            and p.get("syncope_jusqua", 0) <= p["minute"]
            and milieu.get("gravite", ECHELLE) >= 200 and milieu.get("confinement", 0) < 700
            and all(effet["jusqua"] <= p["minute"] for effet in (p["analgesie"], p["rehydratation"])))


def _jusqua(c, nom, p, minute):
    if isinstance(minute, bool) or not isinstance(minute, int) or minute < p["minute"]:
        raise ValueError("Le temps médical est absolu, entier et ne peut pas reculer.")
    if p["decede"]:
        p["minute"] = minute
        return
    while p["minute"] < minute:
        stable = _stable(p)
        _minute(c, nom, p)
        p["minute"] += 1
        if stable and _stable(p):
            # Ne jamais sauter une échéance biologique modifiant les fonctions.
            limite = p.get("minute_biologique", minute) + JOUR - 1
            prochain=min(minute,max(p["minute"],limite))
            PH.accumuler_gravite(p,prochain-p["minute"])
            p["minute"]=prochain


JEUNE = 42             # jours sans rien manger avant d'en mourir
CONVALESCENCE = 20     # jours de repas complets pour refaire toutes ses réserves


def nourrir(c, nom, part):
    """Compte un jour de repas : part, de 0 (rien) à 1 (à sa faim). Appelé une fois par jour du bord."""
    p = corps(c, nom)
    if not p or p["decede"]:
        return
    part = min(1.0, max(0.0, part))
    p["nutrition"] = _borne(p["nutrition"] + (ECHELLE / CONVALESCENCE if part >= 0.9 else -(1 - part) * ECHELLE / JEUNE))
    if p["nutrition"] < 1e-6:
        _decede(p, "mort de faim")


SOIF = 4               # jours sans rien boire avant d'en mourir


def abreuver(c, nom, part):
    """Compte un jour d'eau : part, de 0 (rien) à 1 (à sa soif). La soif affaiblit dès le premier jour."""
    p = corps(c, nom)
    if not p or p["decede"]:
        return
    soif = max(0.0, p.get("soif", 0.0) - 2.0) if part >= 0.9 else p.get("soif", 0.0) + (1 - max(0.0, part))
    if soif or "soif" in p:
        p["soif"] = soif
    if soif >= SOIF:
        _decede(p, "mort de soif")


def _vigueur(p):
    """Ce qu'il reste de forces à un corps qui a faim ou soif. Les premiers jours de faim ne se voient pas."""
    return min(1.0, 0.2 + 0.8 * _borne(p["nutrition"]) / 750, 1.0 - 0.8 * min(1.0, p.get("soif", 0.0) / SOIF))


def evenement(c, nom, cle, partie, mecanisme, gravite, profondeur, minute, *, etiologie="indeterminee"):
    """Applique une blessure une seule fois pour une clé d'évènement. Renvoie la fiche, ou None si déjà vue."""
    vus = _etat(c).setdefault("evenements", [])
    cle_personne = f"{nom}|{cle}"
    if cle in vus or cle_personne in vus:
        return None
    p = initialiser(c, nom, minute)
    if p["decede"]:
        return None
    lesion = traumatisme(c, nom, partie, mecanisme, gravite, profondeur, minute, etiologie=etiologie)
    vus.append(cle_personne)
    return lesion


def declarer_deces(c, nom, cause):
    """Marque le décès anatomique. Renvoie vrai seulement à la première fois."""
    p = initialiser(c, nom)
    if p["decede"]:
        return False
    _decede(p, cause)
    return True


def avancer(c, minutes=1, *, avant_minute=None, debut_bord=None):
    """Avance les corps. Le bord peut injecter une exposition simultanée avant chaque minute."""
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 0:
        raise ValueError("La durée doit être un nombre entier de minutes positif ou nul.")
    avant = {nom: len(p["journal"]) for nom, p in _etat(c)["gens"].items()}
    if debut_bord is not None:
        # Le corps possède un curseur d’intégration, pas une horloge qui
        # s’ajoute à celle du jeu. Rattraper une entrée ancienne sans rejouer.
        avancer_jusqua_bord(c,debut_bord)
        if avant_minute is None:
            for nom,p in list(_etat(c)["gens"].items()):
                if not p.get("hors_bord") and p["minute"]<debut_bord+minutes:
                    _jusqua(c,nom,p,debut_bord+minutes)
        else:
            for i in range(minutes):
                avant_minute(i)
                for nom,p in sorted(_etat(c)["gens"].items()):
                    if not p.get("hors_bord") and p["minute"]<debut_bord+i+1:
                        _jusqua(c,nom,p,debut_bord+i+1)
    elif avant_minute is None:
        for nom, p in _etat(c)["gens"].items():
            if not p.get("hors_bord"):
                _jusqua(c, nom, p, p["minute"] + minutes)
    else:
        # Toutes les expositions de la minute n’utilisent que les états au début
        # de cette minute, jamais un corps déjà avancé de plusieurs minutes.
        for i in range(minutes):
            avant_minute(i)
            for nom, p in sorted(_etat(c)["gens"].items()):
                if not p.get("hors_bord"):
                    _jusqua(c, nom, p, p["minute"] + 1)
    return [
        json.loads(json.dumps(e))
        for nom, p in _etat(c)["gens"].items()
        for e in p["journal"][avant.get(nom,0):]
    ]


def journee(c, jours=1):
    """Raccourci de simulation : une journée vaut exactement 1 440 minutes."""
    if isinstance(jours, bool) or not isinstance(jours, int) or jours < 0:
        raise ValueError("Le nombre de journées doit être un entier positif ou nul.")
    return avancer(c, jours * JOUR)


def presente(c):
    """Vrai quand les corps anatomiques tiennent déjà le bord. N'ouvre pas la santé."""
    gens = ((getattr(c, "vie", None) or {}).get("sante") or {}).get("gens")
    return bool(gens)


def corps(c, nom):
    return (((getattr(c, "vie", None) or {}).get("sante") or {}).get("gens") or {}).get(nom)


def charge(p):
    """Charge encore ouverte : tissus atteints et infections non résolues."""
    if not p or p.get("decede"):
        return 10000.0 if p and p.get("decede") else 0.0
    total = 0.0
    for lesion in p.get("lesions", ()):
        total += sum(t["vivant"] + t["necrose"] for t in lesion["tissus"].values())
    for infection in p.get("infections", ()):
        if not infection.get("resolue"):
            total += float(infection.get("charge", 0))
    return total


def vivant(p):
    """Dommage encore réversible. La nécrose reste, mais elle ne tient pas le repos à elle seule."""
    if not p or p.get("decede"):
        return 0.0
    total = 0.0
    for lesion in p.get("lesions", ()):
        total += sum(t["vivant"] for t in lesion["tissus"].values())
    for infection in p.get("infections", ()):
        if not infection.get("resolue"):
            total += float(infection.get("charge", 0))
    return total


def atteint(c, nom):
    """Indisponible dès qu'un corps suivi n'est plus en état de servir."""
    p = corps(c, nom)
    if not p:
        return False
    if p.get("decede"):
        return True
    from . import aptitudes as AP
    return AP.repos_necessaire(c, nom)


def jours_projetes(c, nom):
    """Lecture du repos, tirée du corps. Ce n'est pas un second registre."""
    p = corps(c, nom)
    if not p or p.get("decede"):
        return 0
    reste = vivant(p)
    if reste < 20 and not atteint(c, nom):
        return 0
    return max(1, int(round(reste / 135)))


def projeter_repos(c, nom):
    """Écrit le repos comme simple reflet du corps, pour les écrans qui le lisent encore."""
    f = c.capitaine if nom == c.capitaine["nom"] else c.equipage.get(nom)
    if not f:
        return 0
    jours = jours_projetes(c, nom)
    if jours:
        f["repos"] = c.jour + jours
        f["repos_corps"] = True
    elif f.pop("repos_corps", False):
        f["repos"] = min(int(f.get("repos", 0) or 0), c.jour)
    return jours


def blesser_jours(c, nom, jours, cle=None):
    """Ouvre une lésion de bord dont le dommage réversible se lit ensuite en jours de repos.

    Ce n'est pas un trauma de combat : la lésion ne saigne pas, pour que le repos suive la cicatrisation.
    """
    jours = max(1, int(jours))
    minute = int((corps(c, nom) or {}).get("minute") or ((c.vie.get("quarts") or {}).get("minute") or 0))
    manque = max(0, jours - jours_projetes(c, nom))
    base = cle or f"repos|{c.jour}|{nom}|{jours}|{minute}"
    n = 0
    while manque > 0 and n < 6:
        part = min(manque, 19)
        gravite = min(1000, max(1, int(round(part * 51))))
        lesion = evenement(c, nom, f"{base}|{n}", "thorax", "contondant", gravite, "muscle", minute, etiologie="bord")
        if lesion:
            lesion["hemorragie_interne"] = 0.0
            lesion["hemorragie_externe"] = 0.0
        manque = max(0, jours - jours_projetes(c, nom))
        n += 1
        if not lesion:
            break
    return projeter_repos(c, nom)


def absorber_repos(c):
    """Un repos encore écrit sans lésion devient une atteinte du corps, puis le repos n'est plus qu'une projection."""
    if not presente(c):
        return
    noms = [c.capitaine["nom"], *c.equipage]
    for nom in noms:
        f = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
        reste = max(0, int(f.get("repos", 0) or 0) - c.jour)
        if reste and not atteint(c, nom) and not (corps(c, nom) or {}).get("decede"):
            blesser_jours(c, nom, reste, cle=f"repos|{c.jour}|{nom}|{reste}")
        else:
            projeter_repos(c, nom)


def soutien_tissulaire(c, nom, qualite, duree=1440):
    """Conditions de réparation maintenues par un soin réellement effectué."""
    p = corps(c, nom)
    if p and not p["decede"]:
        p["soutien_tissulaire"] = {"jusqua": p["minute"] + duree, "effet": _entier(qualite)}


def regler_repos(c, nom, facteur):
    """Facteur de récupération borné : ni réparation instantanée ni nécrose effacée."""
    p = corps(c, nom)
    if p and not p.get("decede"):
        p["facteur_repos"] = max(0.0, min(1.0, float(facteur)))


def assister_cicatrisation(c, nom, jours):
    """Compatibilité ancienne API : règle les conditions, ne soustrait plus de dégâts."""
    regler_repos(c, nom, jours)


def avancer_jusqua_bord(c, minute):
    """Rattrape l’horloge de carrière, en respectant les échéances de naissance.
    Une naissance dans un jour sauté ne décale pas l’âge ni le corps du bébé
    à la fin du jour. Les nouveaux corps vivent le reliquat de ce même jour.
    """
    from . import familles as FAM, medecine_bord as MB
    MB.interrompre_avance_agregee(c, minute)
    dates=sorted({g["fin_travail"] for g in FAM.lire(c).get("grossesses",{}).values()
                  if g.get("etat")=="travail" and g["fin_travail"]<=minute})
    for date in dates:
        _rattraper_corps(c,date)
        FAM.actualiser_travail(c,minute=date)
    _rattraper_corps(c,minute)


def _rattraper_corps(c, minute):
    from . import detours as DT

    repos_au_port = getattr(c, "lieu", None) is not None and DT.port_amarrage(c) is not None
    for nom, p in list(((c.vie.get("sante") or {}).get("gens") or {}).items()):
        if not p.get("hors_bord") and p["minute"] < minute:
            debut = p["minute"]
            if not p["decede"] and ("quarts" in c.vie or "sommeil" in p):
                phase = int(p.get("sommeil", {}).get("phase", 360))
                from . import service as SE
                heures = SE.sommeil(SE.heures(c, nom)) if hasattr(c, "equipage") and hasattr(c, "capitaine") and "rythme" in c.vie else 8.
                if not p.get("naissance_bord"):
                    heures=SOM.duree_planifiee(p,heures,libre=repos_au_port)
                if p.get("naissance_bord"):
                    from . import familles as FAM
                    heures=FAM.sommeil_heures(c,nom) or heures
                # Intercaler les effets plutôt que d'appliquer la fin de journée
                # rétroactivement à tous les tissus. Pas de temps médical fixe.
                while p["minute"] < minute and not p["decede"]:
                    fin = min(minute, p["minute"] + 60)
                    SOM.rattraper(p, p["minute"], fin, phase, heures=heures)
                    PH.rayonnement(c,p,fin-p["minute"],nom=nom)
                    _jusqua(c, nom, p, fin)
            _jusqua(c, nom, p, minute)


def avancer_nuit_si_besoin(c):
    """Une nuit d'infirmerie fait avancer les corps qui n'ont pas déjà vécu la journée."""
    if not presente(c):
        return
    etat = c.vie["sante"]
    gens = etat.get("gens") or {}
    if not gens:
        return
    from . import intendance as INT
    avancer_jusqua_bord(c, INT.minute(c))


# ---------------------------------------------------------------------------
# Étiologies, maladies chroniques, expositions et interactions
# ---------------------------------------------------------------------------

MALADIES = {
    "mucoviscidose":{"organe":"poumon_gauche","description":"sécrétions visqueuses et malabsorption"},
    "drepanocytose":{"organe":None,"description":"hémoglobine et crises vaso-occlusives"},
    "phenylcetonurie":{"organe":None,"description":"métabolisme de la phénylalanine"},
    "hemophilie":{"organe":None,"description":"déficit héréditaire de coagulation"},
    "hypercholesterolemie_familiale":{"organe":None,"description":"risque cardiovasculaire héréditaire"},
    "huntington":{"organe":"tete","description":"neurodégénérescence héréditaire"},
    "mitochondriopathie":{"organe":None,"description":"métabolisme énergétique mitochondrial"},
    "diabete": {"organe": "pancreas", "description": "régulation glycémique et défenses"},
    "apnee_sommeil": {"organe":"voies_respiratoires","description":"interruptions respiratoires nocturnes"},
    "insomnie": {"organe":None,"description":"difficulté d’endormissement et maintien du sommeil"},
    "cancer_radio_induit": {"organe":None,"description":"pathologie tumorale différée après irradiation"},
    "asthme": {"organe": "voies_respiratoires", "description": "bronchoconstriction"},
    "embolie_pulmonaire": {"organe": "poumon_gauche", "description": "obstruction vasculaire pulmonaire"},
    "insuffisance_cardiaque": {"organe": "coeur", "description": "réserve de débit"},
    "insuffisance_renale": {"organe": "rein_gauche", "description": "clairance rénale"},
    "insuffisance_hepatique": {"organe": "foie", "description": "métabolisme et coagulation"},
    "anemie": {"organe": None, "description": "transport de l'oxygène"},
    "coagulopathie": {"organe": None, "description": "hémostase"},
    "epilepsie": {"organe": None, "description": "seuil convulsif"},
    "immunodepression": {"organe": "rate", "description": "défenses anti-infectieuses"},
    "trouble_anxieux": {"organe": None, "description": "retentissement psychique"},
    "alzheimer": {"organe": "tete", "description": "neurodégénérescence cognitive progressive"},
    "parkinson": {"organe": "tete", "description": "neurodégénérescence motrice progressive"},
    "sla": {"organe": "tete", "description": "atteinte progressive des motoneurones"},
}

AGENTS.update({
    "salmonella": {
        "croissance": 0.0014, "traitement": "antibiotique", "classe": "bacterie",
        "incubation": 12 * 60, "symptomes": ((60, "diarrhee"), (180, "fievre"), (260, "dehydratation")),
    },
    "campylobacter": {
        "croissance": 0.0013, "traitement": "antibiotique", "classe": "bacterie",
        "incubation": 36 * 60, "symptomes": ((60, "diarrhee"), (180, "fievre"), (300, "sanglante")),
    },
    "e_coli_stec": {
        "croissance": 0.0011, "traitement": None, "classe": "bacterie",
        "interdit": "antibiotique", "incubation": 48 * 60,
        "symptomes": ((50, "crampes"), (160, "diarrhee_sanglante"), (500, "risque_shu")),
    },
    "listeria": {
        "croissance": 0.0009, "traitement": "antibiotique", "classe": "bacterie",
        "incubation": 24 * 60, "symptomes": ((80, "fievre"), (300, "neurologique"), (600, "sepsis")),
    },
    "shigella": {
        "croissance": 0.0015, "traitement": "antibiotique", "classe": "bacterie",
        "incubation": 24 * 60, "symptomes": ((50, "diarrhee"), (200, "fievre"), (350, "dehydratation")),
    },
    "vibrio_cholerae": {
        "croissance": 0.0017, "traitement": "antibiotique", "classe": "bacterie",
        "incubation": 12 * 60, "symptomes": ((40, "diarrhee_aqueuse"), (180, "dehydratation"), (500, "choc")),
    },
    "clostridium_perfringens": {
        "croissance": 0.0016, "traitement": None, "classe": "bacterie",
        "incubation": 8 * 60, "symptomes": ((50, "crampes"), (160, "diarrhee")),
    },
    "norovirus": {
        "croissance": 0.0011, "traitement": None, "classe": "virus",
        "incubation": 12 * 60, "symptomes": ((40, "vomissements"), (120, "diarrhee"), (300, "dehydratation")),
        "reponse_jours": 1.5, "inflammation_systemique": .12, "perte_hydrique": .6, "charge_cas": 250,
    },
    "hepatite_a": {
        "croissance": 0.0004, "traitement": None, "classe": "virus",
        "incubation": 15 * JOUR, "symptomes": ((80, "fatigue"), (250, "ictere"), (500, "atteinte_hepatique")),
    },
    "candida": {
        "croissance": 0.0008, "traitement": "antifongique", "classe": "champignon",
        "incubation": 0, "symptomes": ((200, "fievre"), (600, "sepsis")),
    },
    "hepatite_b": {"croissance": 0.0003, "traitement": "antiviral", "classe": "virus",
        "incubation": 60*JOUR, "symptomes": ((100,"fatigue"),(300,"ictere"),(600,"atteinte_hepatique"))},
    "aspergillus": {
        "croissance": 0.0006, "traitement": "antifongique", "classe": "champignon",
        "incubation": 0, "symptomes": ((160, "toux"), (400, "insuffisance_respiratoire")),
    },
})
IM.completer(AGENTS)
for _agent in AGENTS.values():
    _agent.setdefault("classe", "bacterie")
    _agent.setdefault("incubation", 0)
    _agent.setdefault("symptomes", ((200, "fievre"), (600, "sepsis")))
    _agent.setdefault("interdit", None)


def _tox(classe, unite, reference, voies, elimination, symptomes, effets=None,
         clairance="hepatique", **options):
    """Profil de scénario ; la référence n'est pas une recommandation posologique."""
    d = {
        "classe": classe,
        "unite": unite,
        "reference": float(reference),
        "voies": voies,
        "elimination": elimination,
        "clairance": clairance,
        "symptomes": tuple(symptomes),
        "effets": effets or {},
        "charbon": 0.5,
        "continu": False,
    }
    d.update(options)
    return d


# voie : (biodisponibilité, vitesse de résorption par minute)
PER_OS = {"ingestion": (0.90, 0.025)}
IV = {"intraveineuse": (1.0, 1.0)}
TOXIQUES = {
    "paracetamol": _tox("medicament", "mg/kg", 150,
        {**PER_OS, **IV}, 0.0015, ((0.25, "nausees"), (0.8, "risque_hepatotoxique_differe")),
        clairance="hepatique", charbon=0.75),
    "morphine": _tox("opioide", "mg/kg", 1.0,
        {**PER_OS, **IV, "intramusculaire": (0.9, 0.08)}, 0.0035,
        ((0.15, "miosis"), (0.35, "somnolence"), (0.8, "depression_respiratoire"), (1.5, "coma")),
        {"conscience": (0.35, 0.85), "respiration": (0.65, 0.92)}, clairance="mixte"),
    "heroine": _tox("opioide", "mg/kg", 0.5,
        {**IV, "intramusculaire": (0.9, 0.10), "inhalation": (0.7, 0.20)}, 0.006,
        ((0.15, "miosis"), (0.30, "somnolence"), (0.7, "depression_respiratoire"), (1.3, "coma")),
        {"conscience": (0.30, 0.90), "respiration": (0.55, 0.95)}, clairance="mixte"),
    "tramadol": _tox("opioide_serotonergique", "mg/kg", 3.0, PER_OS, 0.0025,
        ((0.20, "somnolence"), (0.60, "depression_respiratoire"), (0.9, "convulsions")),
        {"conscience": (0.35, 0.75), "respiration": (0.70, 0.70)}, clairance="mixte"),
    "diazepam": _tox("benzodiazepine", "mg/kg", 1.0,
        {**PER_OS, **IV, "intramusculaire": (0.8, 0.06)}, 0.0007,
        ((0.20, "somnolence"), (0.65, "ataxie"), (1.1, "coma")),
        {"conscience": (0.25, 0.85), "motricite": (0.55, 0.35)}),
    "ethanol": _tox("alcool", "g/kg", 1.0, PER_OS, 0.0009,
        ((0.20, "desinhibition"), (0.55, "ataxie"), (0.9, "vomissements"), (1.5, "coma")),
        {"conscience": (0.35, 0.85), "motricite": (0.35, 0.60), "respiration": (1.2, 0.65)}),
    "cocaine": _tox("stimulant", "mg/kg", 2.0,
        {**PER_OS, **IV, "intranasale": (0.7, 0.08), "inhalation": (0.8, 0.20)}, 0.010,
        ((0.15, "tachycardie"), (0.45, "agitation"), (0.75, "douleur_thoracique"), (1.1, "convulsions")),
        {"circulation": (0.55, 0.65), "conscience": (0.90, 0.45)}),
    "methamphetamine": _tox("stimulant_serotonergique", "mg/kg", 1.0,
        {**PER_OS, **IV, "inhalation": (0.8, 0.18)}, 0.0020,
        ((0.20, "tachycardie"), (0.50, "hyperthermie"), (0.80, "agitation"), (1.2, "convulsions")),
        {"circulation": (0.55, 0.55), "conscience": (0.85, 0.55)}),
    "insuline": _tox("hypoglycemiant", "UI/kg", 0.5,
        {**IV, "sous_cutanee": (0.85, 0.035), "intramusculaire": (0.9, 0.06)}, 0.008,
        ((0.20, "sueurs"), (0.45, "tremblements"), (0.70, "confusion_hypoglycemique"), (1.0, "convulsions")),
        {"conscience": (0.45, 0.95)}, clairance="renale"),
    "warfarine": _tox("anticoagulant", "mg/kg", 0.2, PER_OS, 0.00008,
        ((0.35, "saignements"), (0.9, "hemorragie")), {"coagulation": (0.20, 0.85)}),
    "heparine": _tox("anticoagulant", "UI/kg", 100,
        {**IV, "sous_cutanee": (0.9, 0.04)}, 0.003,
        ((0.30, "saignements"), (0.8, "hemorragie")), {"coagulation": (0.15, 0.90)}, clairance="renale"),
    "ibuprofene": _tox("ains", "mg/kg", 10, PER_OS, 0.003,
        ((0.40, "douleurs_gastriques"), (0.9, "saignements")), {"coagulation": (0.60, 0.35)}, clairance="renale"),
    "sertraline": _tox("isrs", "mg/kg", 5, PER_OS, 0.00025,
        ((0.35, "agitation"), (0.65, "tremblements"), (0.9, "syndrome_serotoninergique"))),
    "phenelzine": _tox("imao", "mg/kg", 1.0, PER_OS, 0.00008,
        ((0.35, "insomnie"), (0.65, "hypertension"), (0.9, "syndrome_serotoninergique"))),
    "propranolol": _tox("beta_bloquant", "mg/kg", 2.0,
        {**PER_OS, **IV}, 0.004,
        ((0.30, "bradycardie"), (0.65, "hypotension"), (1.0, "choc_cardiogenique")),
        {"circulation": (0.25, 0.85)}),
    "lithium": _tox("thymoregulateur", "mmol/kg", 1.0, PER_OS, 0.0008,
        ((0.25, "tremblements"), (0.55, "confusion"), (0.9, "convulsions")),
        {"conscience": (0.45, 0.75), "motricite": (0.25, 0.40)}, clairance="renale"),
    "monoxyde_carbone": _tox("gaz_asphyxiant", "ppm·min", 20000,
        {"inhalation": (1.0, 1.0)}, 0.0030,
        ((0.20, "cephalees"), (0.45, "vertiges"), (0.75, "confusion"), (1.25, "perte_conscience")),
        {"transport_o2": (0.10, 0.92), "conscience": (0.70, 0.65), "circulation": (0.80, 0.45)},
        clairance="pulmonaire", continu=True, charbon=0.0),
    "cyanure": _tox("asphyxiant_cellulaire", "mg/kg", 1.0,
        {**PER_OS, **IV, "inhalation": (1.0, 1.0), "cutanee": (0.5, 0.03)}, 0.004,
        ((0.15, "anxiete"), (0.35, "tachypnee"), (0.65, "confusion"), (0.9, "coma")),
        {"utilisation_o2": (0.10, 0.96), "conscience": (0.50, 0.80)},
        clairance="hepatique", references={"inhalation": 1000}, unites={"inhalation": "ppm·min"},
        continu=True, charbon=0.2),
    "chlore": _tox("irritant", "ppm·min", 3000, {"inhalation": (1.0, 1.0)}, 0.010,
        ((0.15, "toux"), (0.40, "brulure_oculaire"), (0.70, "bronchospasme"), (1.0, "oedeme_pulmonaire")),
        {"respiration": (0.20, 0.90)}, clairance="pulmonaire", continu=True, local="voies_respiratoires", charbon=0.0),
    "phosgene": _tox("irritant_retarde", "ppm·min", 3000, {"inhalation": (1.0, 1.0)}, 0.006,
        ((0.20, "irritation"), (0.65, "oedeme_retarde"), (1.0, "insuffisance_respiratoire")),
        {"respiration": (0.35, 0.85)}, clairance="pulmonaire", continu=True, local="poumon_gauche", delai=180, charbon=0.0),
    "ammoniac": _tox("irritant", "ppm·min", 5000, {"inhalation": (1.0, 1.0)}, 0.012,
        ((0.15, "toux"), (0.45, "brulure_oculaire"), (0.75, "laryngospasme")),
        {"respiration": (0.20, 0.85)}, clairance="pulmonaire", continu=True, local="voies_respiratoires", charbon=0.0),
    "sarin": _tox("organophosphore", "mg/kg", 1.0,
        {"inhalation": (1.0, 1.0), "cutanee": (0.8, 0.015), **PER_OS, **IV}, 0.0015,
        ((0.10, "miosis"), (0.25, "salivation"), (0.45, "bronchospasme"), (0.65, "fasciculations"), (0.85, "convulsions")),
        {"respiration": (0.25, 0.95), "conscience": (0.55, 0.85), "motricite": (0.45, 0.75)},
        continu=True, references={"inhalation": 100, "cutanee": 1.0, "ingestion": 1.0, "intraveineuse": 1.0},
        unites={"inhalation": "mg·min/m³"}, charbon=0.3),
    "vx": _tox("organophosphore", "mg/kg", 0.1,
        {"inhalation": (1.0, 1.0), "cutanee": (0.9, 0.008), **PER_OS, **IV}, 0.0010,
        ((0.10, "miosis"), (0.25, "salivation"), (0.45, "bronchospasme"), (0.65, "fasciculations"), (0.85, "convulsions")),
        {"respiration": (0.25, 0.96), "conscience": (0.55, 0.88), "motricite": (0.45, 0.80)},
        continu=True, references={"inhalation": 10, "cutanee": 0.1, "ingestion": 0.1, "intraveineuse": 0.1},
        unites={"inhalation": "mg·min/m³"}, charbon=0.3),
    "moutarde_soufre": _tox("vesicant", "mg", 1.0,
        {"inhalation": (1.0, 1.0), "cutanee": (0.8, 0.02), "oculaire": (1.0, 0.05)}, 0.002,
        ((0.20, "erytheme"), (0.45, "brulures_retardees"), (0.75, "detresse_respiratoire")),
        {"respiration": (0.35, 0.80)}, continu=True,
        references={"inhalation": 1000, "cutanee": 1.0, "oculaire": 0.1},
        unites={"inhalation": "ppm·min", "cutanee": "mg/cm²", "oculaire": "mg"},
        local="voies_respiratoires", delai=120, charbon=0.0),
    "caustique": _tox("corrosif", "unité/kg", 1.0,
        {**PER_OS, "cutanee": (0.2, 0.01), "oculaire": (0.1, 0.02), "inhalation": (0.8, 0.10)}, 0.001,
        ((0.10, "brulure"), (0.45, "douleur_intense"), (0.75, "perforation_risque")),
        {"respiration": (0.50, 0.55)},
        locaux={"ingestion": "estomac", "inhalation": "voies_respiratoires"}, charbon=0.0),
    "methanol": _tox("alcool_toxique", "g/kg", 1.0, {**PER_OS, **IV}, 0.0012,
        ((0.20, "ebriete"), (0.55, "acidose_retardee"), (0.75, "troubles_visuels"), (1.0, "cecit_risque")),
        {"conscience": (0.45, 0.70)}, delai=360),
    "ethylene_glycol": _tox("alcool_toxique", "g/kg", 1.0, {**PER_OS, **IV}, 0.0010,
        ((0.20, "ebriete"), (0.55, "acidose_retardee"), (0.80, "atteinte_renale")),
        {"conscience": (0.50, 0.60)}, clairance="mixte", delai=360),
    "toxine_botulinique": _tox("toxine_alimentaire", "unité/kg", 1.0,
        {**PER_OS, "inhalation": (1.0, 0.10), **IV}, 0.0005,
        ((0.20, "ptosis"), (0.35, "diplopie"), (0.55, "dysphagie"), (0.75, "paralysie_descendante"), (0.95, "insuffisance_respiratoire")),
        {"motricite": (0.25, 0.95), "respiration": (0.55, 0.90)}, charbon=0.0),
    "enterotoxine_staphylococcique": _tox("toxine_alimentaire", "unité/kg", 1.0, PER_OS, 0.020,
        ((0.15, "vomissements"), (0.40, "crampes"), (0.75, "dehydratation")),
        {"digestion": (0.10, 0.85)}, charbon=0.0),
    "toxine_cereulide": _tox("toxine_alimentaire", "unité/kg", 1.0, PER_OS, 0.018,
        ((0.15, "vomissements"), (0.45, "crampes"), (0.85, "atteinte_hepatique_rare")),
        {"digestion": (0.10, 0.85)}, charbon=0.0),
    "aflatoxine": _tox("mycotoxine", "mg/kg", 1.0, PER_OS, 0.0002,
        ((0.40, "troubles_digestifs"), (0.75, "hepatotoxicite_differee")), delai=JOUR),
    "saxitoxine": _tox("phycotoxine", "unité/kg", 1.0,
        {**PER_OS, "inhalation": (1.0, 0.12)}, 0.004,
        ((0.20, "paresthesies"), (0.45, "faiblesse"), (0.70, "paralysie"), (0.90, "insuffisance_respiratoire")),
        {"motricite": (0.30, 0.90), "respiration": (0.55, 0.90)}, charbon=0.2),
}

ACTIONS_EXPOSITIONS = {
    "naloxone": {"classes": {"opioide", "opioide_serotonergique"}, "mode": "recepteur"},
    "n_acetylcysteine": {"substances": {"paracetamol"}, "mode": "protection"},
    "hydroxocobalamine": {"substances": {"cyanure"}, "mode": "elimination"},
    "atropine": {"classes": {"organophosphore"}, "mode": "symptomes"},
    "pralidoxime": {"classes": {"organophosphore"}, "mode": "reactivation"},
    "fomepizole": {"substances": {"methanol", "ethylene_glycol"}, "mode": "metabolisme"},
    "glucose": {"classes": {"hypoglycemiant"}, "mode": "recepteur"},
    "vitamine_k": {"substances": {"warfarine"}, "mode": "recepteur", "delai": 240},
    "protamine": {"substances": {"heparine"}, "mode": "recepteur"},
    "dialyse": {"substances": {"methanol", "ethylene_glycol", "lithium"}, "mode": "elimination"},
    "oxygene_100": {"substances": {"monoxyde_carbone"}, "mode": "elimination"},
    "antitoxine_botulinique": {"substances": {"toxine_botulinique"}, "mode": "elimination"},
    "charbon_active": {"mode": "reservoir"},
    "decontamination": {"mode": "decontamination"},
}
NATURES_TRAITEMENTS.update({
    "naloxone": "mecanistique", "n_acetylcysteine": "mecanistique",
    "hydroxocobalamine": "etiologique", "atropine": "symptomatique",
    "pralidoxime": "mecanistique", "fomepizole": "mecanistique",
    "glucose": "symptomatique", "vitamine_k": "mecanistique",
    "protamine": "mecanistique", "dialyse": "etiologique",
    "oxygene_100": "etiologique", "antitoxine_botulinique": "etiologique",
    "charbon_active": "support", "decontamination": "support",
})


def maladie(c, nom, type_maladie, gravite, minute, *, etiologie="indeterminee",
            identifiant=None):
    """Ajoute une maladie active, sans la confondre avec son mécanisme ou ses signes."""
    if type_maladie not in MALADIES:
        raise ValueError(f"Maladie inconnue : {type_maladie}.")
    gravite = _entier(gravite)
    if not gravite:
        raise ValueError("Une maladie nulle n'est pas enregistrée.")
    p = _personne(c, nom, minute)
    fiche = {
        "id": identifiant or _identifiant(p, "maladie"),
        "categorie": "maladie",
        "type": type_maladie,
        "minute": int(minute),
        "etiologie": etiologie,
        "gravite": gravite,
        "active": True,
        "controle": None,
    }
    p.setdefault("maladies", []).append(fiche)
    p["journal"].append({"minute": int(minute), "type": "maladie", "id": fiche["id"]})
    return fiche


def exposer(c, nom, substance, dose, voie, minute, *, duree=60,
            origine="accident", partie=None, identifiant=None):
    """Crée une exposition en dose réelle de scénario, avec voie et durée explicites.

    Pour une inhalation continue, ``dose`` est la concentration ambiante et la
    dose cumulée résulte de la concentration multipliée par le temps. Pour les
    autres voies, elle est la dose administrée dans l'unité du profil.
    """
    if substance not in TOXIQUES:
        raise ValueError(f"Substance inconnue : {substance}.")
    profil = TOXIQUES[substance]
    if voie not in profil["voies"]:
        raise ValueError(f"Voie {voie!r} non prévue pour {substance}.")
    if isinstance(dose, bool) or not isinstance(dose, (int, float)) or dose <= 0:
        raise ValueError("La dose doit être strictement positive.")
    if isinstance(duree, bool) or not isinstance(duree, int) or duree <= 0:
        raise ValueError("La durée doit être un entier positif de minutes.")
    if voie in ("cutanee", "oculaire") and partie not in ANATOMIE:
        raise ValueError("Une exposition cutanée ou oculaire exige une partie anatomique.")
    p = _personne(c, nom, minute)
    reference = profil.get("references", {}).get(voie, profil["reference"])
    bio, vitesse = profil["voies"][voie]
    continu = profil["continu"] and voie == "inhalation"
    reservoir = 0.0 if continu else dose / reference * bio
    unite_reference = profil.get("unites", {}).get(voie, profil["unite"])
    unite_dose = {"ppm·min": "ppm", "mg·min/m³": "mg/m³"}.get(
        unite_reference, unite_reference) if continu else unite_reference
    exposition = {
        "id": identifiant or _identifiant(p, "exposition"),
        "categorie": "exposition",
        "substance": substance,
        "classe": profil["classe"],
        "minute": int(minute),
        "age": 0,
        "origine": origine,
        "dose": float(dose),
        "unite": unite_dose,
        "unite_reference": unite_reference,
        "reference": reference,
        "voie": voie,
        "duree": int(duree),
        "continu": continu,
        "partie": partie,
        "reservoir": reservoir,
        "apport": dose / reference * bio if continu else 0.0,
        "niveau": 0.0,
        "pic": 0.0,
        "dose_absorbee": 0.0,
        "antidotes": [],
        "lesions_creees": [],
    }
    p.setdefault("expositions", []).append(exposition)
    p["journal"].append({
        "minute": int(minute), "type": "exposition", "id": exposition["id"],
        "origine": origine, "voie": voie,
    })
    return exposition


def exposer_aliment(c, nom, agent, dose, minute, *, origine="alimentation"):
    """Distingue toxine déjà formée dans l'aliment et agent vivant ingéré."""
    if agent in TOXIQUES and TOXIQUES[agent]["classe"] in (
            "toxine_alimentaire", "mycotoxine", "phycotoxine"):
        return exposer(c, nom, agent, dose, "ingestion", minute, origine=origine)
    if agent in AGENTS:
        return infecter(c, nom, agent, dose, minute, partie="abdomen", source=origine)
    raise ValueError(f"Agent alimentaire inconnu : {agent}.")


def lesion_nerveuse(c, nom, partie, gravite, minute, *, etiologie="compression"):
    if partie not in NERFS_PARTIES:
        raise ValueError("Cette partie n'a pas de nerf périphérique déclaré.")
    gravite = _entier(gravite)
    p = _personne(c, nom, minute)
    p["nerfs"][partie] = _borne(p["nerfs"][partie] - gravite)
    p["journal"].append({
        "minute": int(minute), "type": "nerf", "partie": partie,
        "etiologie": etiologie,
    })
    return p["nerfs"][partie]


def amputer(c, nom, partie, minute, *, etiologie="chirurgie"):
    if partie not in ANATOMIE or ANATOMIE[partie]["couches"] == ("organe",) and partie not in (
            "gonades", "organe_reproducteur", "oeil_gauche", "oeil_droit"):
        raise ValueError("Cette amputation n'est pas représentée dans le modèle.")
    p = _personne(c, nom, minute)
    p.setdefault("amputations", {})[partie] = etiologie
    p["journal"].append({"minute": int(minute), "type": "amputation", "partie": partie})


def prothese(c, nom, partie, minute, *, efficacite=700):
    """Pose ou remplace une prothèse après perte d'un membre ou de son parent.

    L'efficacité regroupe qualité, interface et état du matériel. Elle ne modifie
    ni l'amputation, ni les lésions biologiques, ni la commande cérébrale.
    """
    if partie not in NERFS_PARTIES:
        raise ValueError("Les prothèses fonctionnelles sont déclarées pour les membres.")
    efficacite = _entier(efficacite, "efficacite")
    p = _personne(c, nom, minute)
    parent = PARENT_ANATOMIE.get(partie)
    if not (p["amputations"].get(partie) or (parent and p["amputations"].get(parent))):
        raise ValueError("Une prothèse exige l'amputation de la partie ou de son parent.")
    fiche = {"partie": partie, "pose": int(minute), "efficacite": efficacite}
    p["protheses"][partie] = fiche
    p["journal"].append({
        "minute": int(minute), "type": "prothese", "partie": partie,
        "efficacite": efficacite,
    })
    return fiche


def assistance(c, nom, mode, minute, *, duree=180, effet=700):
    """Maintient temporairement une fonction, sans traiter sa cause."""
    if mode not in ("respiratoire", "circulatoire", "rehydratation"):
        raise ValueError("Mode d'assistance inconnu.")
    if isinstance(duree, bool) or not isinstance(duree, int) or duree <= 0:
        raise ValueError("La durée d'assistance doit être un entier positif.")
    effet = _entier(effet, "effet")
    p = _personne(c, nom, minute)
    if p["decede"]:
        raise ValueError("Le moteur ne traite plus une personne décédée.")
    dispositif = {"jusqua": int(minute + duree), "effet": effet}
    if mode == "rehydratation":
        p["rehydratation"] = dispositif
    else:
        p["supports"][mode] = dispositif
    p["journal"].append({
        "minute": int(minute), "type": "assistance", "mode": mode,
        "jusqua": dispositif["jusqua"], "effet": effet,
    })
    return dispositif


def arreter_assistance(c, nom, mode, minute):
    """Arrête immédiatement un support ; les lésions et agents demeurent."""
    if mode not in ("respiratoire", "circulatoire", "rehydratation"):
        raise ValueError("Mode d'assistance inconnu.")
    p = _personne(c, nom, minute)
    dispositif = (p["rehydratation"] if mode == "rehydratation"
                  else p["supports"].get(mode))
    if not _actif(dispositif, minute):
        return False
    dispositif["jusqua"] = int(minute)
    p["journal"].append({"minute": int(minute), "type": "arret_assistance", "mode": mode})
    return True


def regler_milieu(c, nom, minute, *, gravite=None, confinement=None):
    """Conditions durables ; la microgravité agit ensuite par le temps réel écoulé."""
    p = _personne(c, nom, minute)
    p.setdefault("environnement", {"gravite": ECHELLE, "confinement": 0})
    if gravite is not None:
        p["environnement"]["gravite"] = _entier(gravite, "gravite")
    if confinement is not None:
        p["environnement"]["confinement"] = _entier(confinement, "confinement")


def avc_ischemique(c, nom, region, gravite, minute, *, origine="thrombose"):
    """AVC (étiologie clinique) → ischémie (mécanisme) → déficit (manifestation)."""
    return neurologique(c, nom, "ischemie", minute, region=region, gravite=gravite,
                        etiologie=f"avc_ischemique:{origine}")


def chaine_causale(c, nom, cible):
    """Expose la chaîne enregistrée sans transformer le mécanisme en étiologie."""
    p = _personne(c, nom)
    fiche = _fiche(p, cible)
    manifestations = []
    cap = _capacites(p)
    region = fiche.get("region")
    if region == "moteur_gauche" and cap["prehension_droite"] < 500:
        manifestations.append("hemiplegie_droite")
    if region == "moteur_droit" and cap["prehension_gauche"] < 500:
        manifestations.append("hemiplegie_gauche")
    if region == "prefrontal" and cap["cognition"] < 700:
        manifestations.append("trouble_cognitif")
    if region == "memoire" and cap["memoire"] < 700:
        manifestations.append("trouble_mnestique")
    if fiche["categorie"] == "exposition":
        manifestations.extend(sorted(_effets_contexte(p)["symptomes"]))
    categorie = fiche["categorie"]
    if categorie == "trauma":
        etiologie = fiche.get("etiologie", "indeterminee")
        mecanisme = fiche["mecanisme"]
    elif categorie == "infection":
        etiologie = f"infection:{fiche['agent']}"
        mecanisme = "proliferation_et_reaction_infectieuse"
    elif categorie == "exposition":
        etiologie = f"intoxication:{fiche['substance']}"
        mecanisme = fiche["classe"]
    elif categorie == "maladie":
        etiologie = fiche.get("etiologie", "indeterminee")
        mecanisme = fiche["type"]
    else:
        etiologie = fiche.get("etiologie", "indeterminee")
        mecanisme = fiche["mecanisme"]
    resultat = {
        "id": cible,
        "etiologie": etiologie,
        "mecanisme": mecanisme,
        "manifestations": manifestations,
    }
    if categorie in ("infection", "exposition"):
        resultat["origine"] = fiche.get("source", fiche.get("origine"))
    return resultat


def _signe(contexte, nom, niveau):
    if niveau > 0:
        contexte["symptomes"][nom] = max(
            contexte["symptomes"].get(nom, 0), int(round(_borne(niveau, 0, 1000))))


def _interaction(contexte, identifiant):
    if identifiant not in contexte["interactions"]:
        contexte["interactions"].append(identifiant)


def _antidote(exposition, action, minute):
    delai = ACTIONS_EXPOSITIONS[action].get("delai", 0)
    return max((a["effet"] / ECHELLE for a in exposition["antidotes"]
                if a["type"] == action and a["jusqua"] > minute
                and minute - a["debut"] >= delai), default=0.0)


def _antidote_preventif(exposition, action, delai):
    return max((a["effet"] / ECHELLE for a in exposition["antidotes"]
                if a["type"] == action and a["debut"] - exposition["minute"] <= delai),
               default=0.0)


def _classes_actives(p):
    classes = {}
    for e in p.get("expositions", ()):
        niveau = _niveau_pharmacologique(p, e)
        if niveau <= 0.03:
            continue
        classe = TOXIQUES[e["substance"]]["classe"]
        classes.setdefault(classe, 0.0)
        classes[classe] += niveau
    return classes


def _niveau_pharmacologique(p, exposition):
    niveau = exposition["niveau"]
    for action, regle in ACTIONS_EXPOSITIONS.items():
        if regle.get("mode") not in ("recepteur", "symptomes", "reactivation"):
            continue
        effet = _antidote(exposition, action, p["minute"])
        if effet:
            reduction = {"recepteur": 0.90, "symptomes": 0.55, "reactivation": 0.75}[regle["mode"]]
            niveau *= 1 - reduction * effet
    return max(0.0, niveau)


def _effets_contexte(p):
    """Effets et interactions, calculés sans lire les capacités (pas de boucle)."""
    ctx = {
        "respiration": 1.0, "circulation": 1.0, "conscience": 1.0,
        "motricite": 1.0, "digestion": 1.0, "immunite": 1.0,
        "coagulation": 1.0, "cicatrisation": 1.0,
        "clairance_renale": 1.0, "clairance_hepatique": 1.0,
        "transport_o2": 1.0, "utilisation_o2": 1.0,
        "symptomes": {}, "interactions": [],
    }
    for cle, facteur in PH.facteurs(p).items():
        if cle in ctx:
            ctx[cle] *= facteur
    for cle, facteur in SOM.facteurs(p).items():
        if cle in ctx:
            ctx[cle] *= facteur
    for effets in (MET.facteurs(p),PK.effets(p)):
        for cle,facteur in effets.items():ctx[cle]*=facteur
    for signe,niveau in MET.symptomes(p).items():_signe(ctx,signe,niveau)
    # Indice de récupération digestive du sujet, sans créer d’agent infectieux.
    ctx["digestion"]*=IM.facteur_digestif(p)
    if p["lesions"]:
        ctx["clairance_renale"]*=(_fonction_partie(p,"rein_gauche")+_fonction_partie(p,"rein_droit"))/2000
        ctx["clairance_hepatique"]*=_fonction_partie(p,"foie")/1000
    if p.get("syncope_jusqua", 0) > p["minute"]:
        ctx["conscience"] *= .05
    gest=p.get("grossesse_physio",{})
    terme=max(0.,min(1.,gest.get("jour",0)/266))
    ctx["motricite"]*=1-.15*terme**2
    if gest.get("travail"):ctx["motricite"]*=.35
    if p.get("postpartum_jusqua",0)>p["minute"]:
        ctx["motricite"]*=1-.18*min(1.,(p["postpartum_jusqua"]-p["minute"])/(14*1440))
    t = p.get("temperature_centrale", 37.)
    if t < 35:
        _signe(ctx, "hypothermie", (35-t)*150)
    elif t > 38.5:
        _signe(ctx, "hyperthermie", (t-38.5)*200)
    if p.get("dose_recente_mgy",0.)>=500:
        _signe(ctx,"fatigue",min(1000.,p["dose_recente_mgy"]/3))
        if p["dose_recente_mgy"]>=1000:
            _signe(ctx,"nausees",min(1000.,p["dose_recente_mgy"]/4))
    if p.get("charge_decompression",0.) >= 100:
        _signe(ctx, "douleurs_articulaires", min(1000., p["charge_decompression"]))
    if p.get("stress", 0) >= 400:
        _signe(ctx, "stress_de_confinement", p["stress"])
    maladies = {m["type"]: m["gravite"] / ECHELLE for m in p.get("maladies", ()) if m["active"]}
    for type_maladie, g in maladies.items():
        if type_maladie == "insuffisance_cardiaque":
            ctx["circulation"] *= 1 - 0.65 * g
        elif type_maladie == "insuffisance_renale":
            ctx["clairance_renale"] *= 1 - 0.85 * g
            ctx["immunite"] *= 1 - 0.20 * g
        elif type_maladie == "insuffisance_hepatique":
            ctx["clairance_hepatique"] *= 1 - 0.80 * g
            ctx["coagulation"] *= 1 - 0.55 * g
        elif type_maladie == "diabete":
            ctx["immunite"] *= 1 - 0.25 * g
            ctx["cicatrisation"] *= 1 - 0.40 * g
        elif type_maladie == "immunodepression":
            ctx["immunite"] *= 1 - 0.85 * g
        elif type_maladie == "embolie_pulmonaire":
            ctx["circulation"] *= 1-.55*g
            ctx["transport_o2"] *= 1-.30*g
            _signe(ctx, "dyspnee", 800*g)
        elif type_maladie == "asthme":
            ctx["respiration"] *= 1 - 0.15 * g
        elif type_maladie == "mucoviscidose":
            ctx["respiration"]*=1-.4*g;ctx["digestion"]*=1-.45*g;ctx["immunite"]*=1-.2*g
        elif type_maladie == "drepanocytose":
            ctx["transport_o2"]*=1-.45*g;ctx["circulation"]*=1-.25*g
        elif type_maladie == "phenylcetonurie":
            ctx["conscience"]*=1-.18*g
        elif type_maladie == "hemophilie":
            ctx["coagulation"]*=1-.9*g
        elif type_maladie == "hypercholesterolemie_familiale":
            ctx["circulation"]*=1-.12*g
        elif type_maladie == "huntington":
            ctx["motricite"]*=1-.6*g
        elif type_maladie == "mitochondriopathie":
            ctx["utilisation_o2"]*=1-.45*g;ctx["motricite"]*=1-.3*g
        elif type_maladie == "anemie":
            ctx["transport_o2"] *= 1 - 0.70 * g
        elif type_maladie == "coagulopathie":
            ctx["coagulation"] *= 1 - 0.85 * g
        elif type_maladie == "cancer_radio_induit":
            ctx["transport_o2"] *= 1-.25*g
            ctx["immunite"] *= 1-.25*g
            _signe(ctx,"fatigue",500*g)
        elif type_maladie == "apnee_sommeil" and p.get("sommeil",{}).get("stade") not in (None,"veille"):
            ctx["respiration"] *= 1-.25*g
        elif type_maladie == "trouble_anxieux":
            _signe(ctx, "anxiete", 300 + 500 * g)
    if "insuffisance_renale" in maladies and "insuffisance_hepatique" in maladies:
        ctx["clairance_renale"] *= 0.85
        ctx["clairance_hepatique"] *= 0.85
        _interaction(ctx, "retentissement_mutuel_rein_foie")
    if "insuffisance_cardiaque" in maladies and "insuffisance_renale" in maladies:
        ctx["circulation"] *= 0.90
        ctx["clairance_renale"] *= 0.90
        _interaction(ctx, "interaction_cardio_renale")
    if "insuffisance_cardiaque" in maladies and "anemie" in maladies:
        ctx["transport_o2"] *= 0.90
        _signe(ctx, "intolerance_a_l_effort", 650)
        _interaction(ctx, "anemie_et_insuffisance_cardiaque")
    if "insuffisance_hepatique" in maladies and "coagulopathie" in maladies:
        ctx["coagulation"] *= 0.75
        _signe(ctx, "saignements_anormaux", 650)
        _interaction(ctx, "coagulopathie_aggravee_par_foie")
    if "diabete" in maladies and "immunodepression" in maladies:
        ctx["immunite"] *= 0.80
        _interaction(ctx, "immunodeficience_combinee")

    for infection in p["infections"]:
        if infection["resolue"]:
            continue
        profil = AGENTS[infection["agent"]]
        age = p["minute"] - infection["minute"]
        charge = infection["charge"]
        if age >= profil["incubation"]:
            for seuil, symptome in profil["symptomes"]:
                _signe(ctx, symptome, (charge - seuil) / max(100, 2 * seuil) * 1000)
        if age >= profil["incubation"] and charge*profil.get("inflammation_systemique",1.) >= 200:
            _signe(ctx, "fievre", (charge*profil.get("inflammation_systemique",1.) - 100) / 2)
        if "diabete" in maladies:
            ctx["immunite"] *= 0.85
            ctx["cicatrisation"] *= 0.80
            _interaction(ctx, "diabete_infection")
        if "asthme" in maladies and (infection.get("partie") in (
                "poumon_gauche", "poumon_droit", "voies_respiratoires")
                or infection["agent"] == "virus"):
            ctx["respiration"] *= 0.80
            _signe(ctx, "bronchospasme_infectieux", 500)
            _interaction(ctx, "asthme_infection_respiratoire")
        if "epilepsie" in maladies and charge >= 200:
            _signe(ctx, "convulsions_sur_fievre", charge)
            _interaction(ctx, "epilepsie_fievre")

    classes = {}
    for exposition in p.get("expositions", ()):
        profil = TOXIQUES[exposition["substance"]]
        niveau = _niveau_pharmacologique(p, exposition)
        if niveau <= 0.001:
            continue
        classe = profil["classe"]
        classes[classe] = classes.get(classe, 0.0) + niveau
        for seuil, symptome in profil["symptomes"]:
            _signe(ctx, symptome, (niveau - seuil) / max(0.2, 2 - seuil) * 1000)
        for cible, (seuil, penalite) in profil["effets"].items():
            intensite = _borne((niveau - seuil) / max(0.2, 2 - seuil), 0, 1)
            if cible in ctx:
                ctx[cible] *= 1 - penalite * intensite

    sedatifs = [classes.get(k, 0.0) for k in ("opioide", "opioide_serotonergique", "benzodiazepine", "alcool")]
    presents = [x for x in sedatifs if x > 0.03]
    if len(presents) >= 2 and sum(presents) > 0.20:
        facteur = min(0.65, 0.18 * (len(presents) - 1) * sum(presents))
        ctx["respiration"] *= 1 - facteur
        ctx["conscience"] *= 1 - facteur
        _signe(ctx, "depression_respiratoire_combinee", 600 + 300 * facteur)
        _interaction(ctx, "synergie_depressants_snc")
    serotoninergiques = [v for k, v in classes.items()
                         if k in ("isrs", "imao", "opioide_serotonergique", "stimulant_serotonergique", "thymoregulateur")]
    if len([v for v in serotoninergiques if v > 0.03]) >= 2 and sum(serotoninergiques) > 0.30:
        _signe(ctx, "syndrome_serotoninergique", min(1000, 400 + 400 * sum(serotoninergiques)))
        _signe(ctx, "hyperthermie", 500)
        _signe(ctx, "clonus", 600)
        ctx["circulation"] *= 0.85
        ctx["conscience"] *= 0.75
        _interaction(ctx, "syndrome_serotoninergique_association")
    if "asthme" in maladies and classes.get("beta_bloquant", 0) > 0.03:
        ctx["respiration"] *= 0.65
        _signe(ctx, "bronchospasme_beta_bloquant", 700)
        _interaction(ctx, "asthme_beta_bloquant")
    if classes.get("anticoagulant", 0) > 0.03 and (
            classes.get("ains", 0) > 0.03 or classes.get("isrs", 0) > 0.03):
        ctx["coagulation"] *= 0.65
        _signe(ctx, "risque_hemorragique_medicamenteux", 650)
        _interaction(ctx, "anticoagulant_ains_ou_isrs")
    if classes.get("stimulant", 0) > 0.03 and classes.get("alcool", 0) > 0.03:
        ctx["circulation"] *= 0.85
        _signe(ctx, "cardiotoxicite_cocaine_ethanol", 600)
        _interaction(ctx, "cocaine_ethanol_cocaethylene")
    if "insuffisance_renale" in maladies and classes.get("ains", 0) > 0.03:
        ctx["clairance_renale"] *= 0.75
        _signe(ctx, "aggravation_renale_possible", 550)
        _interaction(ctx, "ains_sur_insuffisance_renale")
    if "coagulopathie" in maladies and classes.get("anticoagulant", 0) > 0.03:
        ctx["coagulation"] *= 0.70
        _signe(ctx, "saignements_anormaux", 700)
        _interaction(ctx, "anticoagulant_sur_coagulopathie")
    if "insuffisance_cardiaque" in maladies and (
            classes.get("stimulant", 0) > 0.03
            or classes.get("stimulant_serotonergique", 0) > 0.03):
        ctx["circulation"] *= 0.85
        _signe(ctx, "aggravation_cardiaque", 600)
        _interaction(ctx, "stimulant_sur_insuffisance_cardiaque")
    if "asthme" in maladies and any(classes.get(k, 0) > 0.30 for k in (
            "opioide", "opioide_serotonergique", "benzodiazepine", "alcool")):
        ctx["respiration"] *= 0.85
        _signe(ctx, "aggravation_respiratoire", 600)
        _interaction(ctx, "sedatifs_sur_asthme")
    if "anemie" in maladies and classes.get("gaz_asphyxiant", 0) > 0.03:
        ctx["transport_o2"] *= 0.85
        _interaction(ctx, "monoxyde_carbone_sur_anemie")
    if (classes.get("gaz_asphyxiant", 0) > 0.03
            and classes.get("asphyxiant_cellulaire", 0) > 0.03):
        ctx["conscience"] *= 0.85
        _signe(ctx, "asphyxie_combinee", 700)
        _interaction(ctx, "monoxyde_carbone_et_cyanure")
    if classes.get("organophosphore", 0) > 0.03 and any(
            classes.get(k, 0) > 0.03 for k in ("opioide", "opioide_serotonergique", "benzodiazepine", "alcool")):
        ctx["respiration"] *= 0.80
        _signe(ctx, "depression_respiratoire_combinee", 750)
        _interaction(ctx, "organophosphore_et_depresseur_respiratoire")
    rehydratation = _effet(p.get("rehydratation"), p["minute"])
    if rehydratation and "dehydratation" in ctx["symptomes"]:
        niveau = int(round(ctx["symptomes"]["dehydratation"] * (1 - 0.65 * rehydratation)))
        if niveau:
            ctx["symptomes"]["dehydratation"] = niveau
        else:
            del ctx["symptomes"]["dehydratation"]
    return ctx


def interactions(c, nom):
    """Interactions réelles pour le moteur, distinctes d'un diagnostic du joueur."""
    return tuple(_effets_contexte(_personne(c, nom))["interactions"])


def _creer_lesion_toxique(c, nom, p, exposition, cle, partie, gravite):
    """Crée puis aggrave une lésion selon la dose absorbée, sans la régénérer."""
    cible = min(ECHELLE, int(round(gravite)))
    if cible <= 0:
        return
    identifiant = f"{exposition['id']}-{cle}"
    existante = next((l for l in p["lesions"] if l["id"] == identifiant), None)
    couches = ANATOMIE[partie]["couches"]
    profondeur = "organe" if "organe" in couches else "muscle" if "muscle" in couches else couches[-1]
    if existante is None:
        lesion = traumatisme(c, nom, partie, "chimique", cible, profondeur,
                             p["minute"], identifiant=identifiant)
        lesion["etiologie"] = f"exposition:{exposition['substance']}"
        lesion["gravite_cumulee"] = cible
        exposition["lesions_creees"].append(cle)
        return
    supplement = cible - existante.get("gravite_cumulee", existante["gravite"])
    if supplement <= 0:
        return
    degats = _degats("chimique", couches, profondeur, supplement)
    for tissu, ajout in degats.items():
        for champ in ("vivant", "necrose", "necrotique"):
            existante["tissus"][tissu][champ] += ajout[champ]
    existante["gravite"] = cible
    existante["gravite_cumulee"] = cible


def _evoluer_exposition(c, nom, p, exposition):
    profil = TOXIQUES[exposition["substance"]]
    voie = exposition["voie"]
    _, vitesse = profil["voies"][voie]
    if exposition["continu"] and exposition["age"] < exposition["duree"]:
        exposition["reservoir"] += exposition["apport"]
    transfert = exposition["reservoir"] * min(1.0, vitesse)
    exposition["reservoir"] -= transfert
    exposition["niveau"] += transfert
    exposition["dose_absorbee"] += transfert

    contexte = _effets_contexte(p)
    clairance = profil["clairance"]
    if clairance == "mixte":
        # Métabolisme hépatique puis élimination rénale des métabolites : une
        # insuffisance de l'un des deux organes ne met pas l'autre à zéro.
        organe = (0.65 * contexte["clairance_hepatique"]
                  + 0.35 * contexte["clairance_renale"])
    else:
        organe = contexte.get(f"clairance_{clairance}", 1.0)
    acceleration = 1.0
    for action, regle in ACTIONS_EXPOSITIONS.items():
        if regle.get("mode") == "elimination":
            acceleration += 5 * _antidote(exposition, action, p["minute"])
    exposition["niveau"] = max(0.0, exposition["niveau"] * (
        1 - profil["elimination"] * organe * acceleration))
    exposition["pic"] = max(exposition["pic"], exposition["niveau"])
    exposition["age"] += 1

    age = exposition["age"]
    dose = exposition["dose_absorbee"]
    substance = exposition["substance"]
    if substance == "paracetamol" and age >= 12 * 60 and dose >= 0.70:
        protection = _antidote_preventif(exposition, "n_acetylcysteine", 8 * 60)
        hepatique = next((m["gravite"] / ECHELLE for m in p.get("maladies", ())
                          if m["type"] == "insuffisance_hepatique" and m["active"]), 0)
        gravite = 650 * (dose - 0.60) * (1 + hepatique) * (1 - 0.85 * protection)
        _creer_lesion_toxique(c, nom, p, exposition, "hepatite", "foie", gravite)
    elif substance == "methanol" and age >= profil["delai"] and dose >= 0.40:
        protection = _antidote_preventif(exposition, "fomepizole", profil["delai"])
        gravite = 700 * (dose - 0.30) * (1 - 0.90 * protection)
        _creer_lesion_toxique(c, nom, p, exposition, "oeil_gauche", "oeil_gauche", gravite)
        _creer_lesion_toxique(c, nom, p, exposition, "oeil_droit", "oeil_droit", gravite)
    elif substance == "ethylene_glycol" and age >= profil["delai"] and dose >= 0.40:
        protection = _antidote_preventif(exposition, "fomepizole", profil["delai"])
        gravite = 650 * (dose - 0.30) * (1 - 0.90 * protection)
        _creer_lesion_toxique(c, nom, p, exposition, "rein_gauche", "rein_gauche", gravite)
        _creer_lesion_toxique(c, nom, p, exposition, "rein_droit", "rein_droit", gravite)
    elif substance == "aflatoxine" and age >= profil["delai"] and dose >= 0.60:
        _creer_lesion_toxique(c, nom, p, exposition, "hepatite", "foie", 500 * (dose - 0.50))

    local = (exposition.get("partie") or profil.get("locaux", {}).get(voie)
             or profil.get("local"))
    if local:
        delai = profil.get("delai", 0)
        if age >= max(1, delai) and dose >= 0.50:
            gravite = 700 * (dose - 0.40)
            _creer_lesion_toxique(c, nom, p, exposition, f"local-{local}", local, gravite)
            if substance == "phosgene" and local == "poumon_gauche":
                _creer_lesion_toxique(c, nom, p, exposition, "local-poumon_droit", "poumon_droit", gravite)


def _traiter_exposition(p, exposition, action, minute, duree, effet):
    regle = ACTIONS_EXPOSITIONS[action]
    profil = TOXIQUES[exposition["substance"]]
    if "substances" in regle and exposition["substance"] not in regle["substances"]:
        return _resultat(p, action, minute, False, exposition["id"], "substance non ciblée")
    if "classes" in regle and exposition["classe"] not in regle["classes"]:
        return _resultat(p, action, minute, False, exposition["id"], "classe toxique non ciblée")
    if action == "charbon_active":
        if exposition["voie"] != "ingestion":
            return _resultat(p, action, minute, False, exposition["id"], "voie non digestive")
        if exposition["age"] > 120 or _capacites(p)["conscience"] < 250:
            return _resultat(p, action, minute, False, exposition["id"], "trop tardif ou risque d'inhalation")
        adsorption = profil["charbon"]
        if adsorption <= 0:
            return _resultat(p, action, minute, False, exposition["id"], "substance non adsorbée ou corrosive")
        exposition["reservoir"] *= 1 - adsorption * effet / ECHELLE
        return _resultat(p, action, minute, True, exposition["id"])
    if action == "decontamination":
        if exposition["voie"] not in ("cutanee", "oculaire", "inhalation"):
            return _resultat(p, action, minute, False, exposition["id"], "pas de réservoir externe")
        if exposition["continu"]:
            exposition["duree"] = exposition["age"]  # retrait de l'atmosphère contaminée
        exposition["reservoir"] *= 1 - 0.90 * effet / ECHELLE
        return _resultat(p, action, minute, True, exposition["id"])
    exposition["antidotes"].append({
        "type": action, "debut": int(minute), "jusqua": int(minute + duree), "effet": effet,
    })
    return _resultat(p, action, minute, True, exposition["id"])


def _evoluer_environnement(p):
    milieu = p.get("environnement", {"gravite": ECHELLE, "confinement": 0})
    if milieu["gravite"] < 200:
        # Atrophie très progressive, paramétrée pour les longues missions.
        for partie in NERFS_PARTIES:
            p["atrophies"][partie] = _borne(p["atrophies"].get(partie, 0) + 0.0008)
    if milieu["confinement"] >= 700:
        p["stress"] = _borne(p.get("stress", 0) + 0.002)
    else:
        p["stress"] = _borne(p.get("stress", 0) - 0.001)
    # La nutrition n'est jamais déduite ici : cela évite toute double peine
    # avec le moteur des repas déjà présent dans main.


def _conf(c):
    conf = _etat(c)["confidentialite"]
    conf.setdefault("ethique_commandement", 800)
    conf.setdefault("ethique_equipage", 800)
    conf.setdefault("automatise", False)
    conf.setdefault("securite", 700)
    conf.setdefault("consentements", {})
    conf.setdefault("compromission", None)
    conf.setdefault("journal", [])
    return conf


def regler_confidentialite(c, *, ethique_commandement=None, ethique_equipage=None,
                           automatise=None, securite=None):
    """Règles d'accès fournies par le jeu, sans grade ou poste codé en dur."""
    conf = _conf(c)
    for cle, valeur in (("ethique_commandement", ethique_commandement),
                        ("ethique_equipage", ethique_equipage),
                        ("securite", securite)):
        if valeur is not None:
            conf[cle] = _entier(valeur, cle)
    if automatise is not None:
        if not isinstance(automatise, bool):
            raise ValueError("L'automatisation doit être booléenne.")
        conf["automatise"] = automatise


def consentir(c, nom, canal, autorise=True):
    if canal not in ("commandement", "public", "medical"):
        raise ValueError("Canal de consentement inconnu.")
    _personne(c, nom)
    if not isinstance(autorise, bool):
        raise ValueError("Le consentement doit être booléen.")
    consentements = _conf(c)["consentements"].setdefault(nom, {})
    consentements[canal] = autorise


def attaque_informatique(c, minute, gravite, *, duree=60):
    """Résout une attaque contre le dossier, sans révéler la santé non enregistrée."""
    if isinstance(minute, bool) or not isinstance(minute, int) or minute < 0:
        raise ValueError("Minute absolue invalide.")
    gravite = _entier(gravite, "attaque")
    if isinstance(duree, bool) or not isinstance(duree, int) or duree <= 0:
        raise ValueError("Durée d'attaque invalide.")
    conf = _conf(c)
    surface = 100 if conf["automatise"] else 0
    probabilite = int(_borne(gravite - conf["securite"] + surface))
    succes = tirage(c.graine, "sante", "cyber", minute, gravite) % ECHELLE < probabilite
    conf["derniere_attaque"] = {"minute": int(minute), "succes": succes}
    if succes:
        conf["compromission"] = {
            "debut": int(minute), "jusqua": int(minute + duree), "gravite": gravite,
        }
    return succes


def _compromission_active(c, minute):
    compromission = _conf(c)["compromission"]
    return bool(compromission and compromission["debut"] <= minute < compromission["jusqua"])


def _acces_diagnostics(c, nom, canal, minute):
    conf = _conf(c)
    if canal in ("medical", "patient"):
        return True
    consentements = conf["consentements"].get(nom, {})
    if canal == "commandement":
        if consentements.get("commandement"):
            return True
        if conf["automatise"]:
            return False  # la politique est appliquée sans arbitrage informel
        ethique = (conf["ethique_commandement"] + conf["ethique_equipage"]) / 2
        if ethique >= 600:
            return False
        probabilite = int(_borne((600 - ethique) / 600 * ECHELLE))
        return tirage(c.graine, "sante", "indiscretion", nom) % ECHELLE < probabilite
    if canal == "public":
        return bool(consentements.get("public"))
    if canal == "externe":
        return _compromission_active(c, minute)
    return False


def resume_avec_acces(c, nom, canal, minute):
    p = _personne(c, nom)
    autorise = _acces_diagnostics(c, nom, canal, minute)
    conf = _conf(c)
    conf["journal"].append({
        "minute": int(minute), "nom": nom, "canal": canal, "diagnostics": autorise,
    })
    return {
        "nom": nom,
        "signes": signes(c, nom),
        "diagnostics": [
            {"id": identifiant, **json.loads(json.dumps(d))}
            for identifiant, d in p["diagnostics"].items()
            if autorise and (d.get("confirme") or d.get("suspicion"))
        ],
        "confidentialite": {
            "canal": canal,
            "diagnostics_accessibles": autorise,
            "compromission_active": _compromission_active(c, minute),
        },
    }
