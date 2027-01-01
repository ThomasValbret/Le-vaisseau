"""Ce qui se sait, par qui, et avec quelles erreurs.

Un renseignement est une affirmation sur le monde : un sujet, une valeur, une source, une date. Il peut être exact, dépassé,
mal lu, ou écrit pour tromper. Rien ici ne garde la réponse à côté de l'affirmation : pour savoir si elle est juste, il faut
comparer au monde d'aujourd'hui (`verite`), et le vaisseau ne le peut qu'en allant voir.

SUJETS se complète : un sujet dit où lire la vérité, comment l'écrire, et de qui il parle. « arme » lit arsenal.REGIMES,
et couvre donc toute famille d'armes qu'on y ajoute. chantier/renseignement.py dit ce que le bord en fait.
"""

from chantier import histoire as H
from technologies.catalogue import TECHNOS

from . import arsenal as SA
from . import entorses as EN
from . import habitats as B
from .catalogue import FACTION, OU, org, pluriel
from .reseau import _doute, entente

DOMAINES = {"militaire": "Militaire", "civil": "Civil", "technologique": "Technologique", "politique": "Politique", "strategique": "Stratégique"}
FORCE = 250            # points de défense d'un habitat pour un cran
VENDEURS = ("onu", "etat", "cite", "parti", "reseau", "media", "corporation", "banque", "laboratoire")
# Ce que vaut une source, de 0 à 100, avant toute expérience : c'est public, et c'est ce que dit la lettre de la cote.
METIER = {"onu": 80, "etat": 72, "cite": 60, "laboratoire": 74, "ong": 70, "banque": 64, "corporation": 58, "syndicat": 56, "media": 52, "parti": 46, "culte": 44, "reseau": 48}
AFFINITE = {  # le métier de certains les rend meilleurs sur un domaine
    ("laboratoire", "technologique"): 12, ("banque", "civil"): 12, ("corporation", "civil"): 8, ("etat", "militaire"): 8, ("onu", "civil"): 6, ("reseau", "strategique"): 22, ("reseau", "militaire"): 14, ("parti", "politique"): 14, ("media", "politique"): 10}
CRANS = {  # du plus calme au plus grave : une erreur glisse d'un cran, un mensonge va vers le pire
    "defense": ("presque sans défense", "légèrement gardé", "bien gardé", "très bien gardé", "une forteresse"),
    "stock": ("en abondance", "assez", "tout juste", "presque rien"),
    "tension": ("en bons termes", "en froid", "proches de la rupture", "prêts à se battre"),
    "sante": ("en bonne santé", "fatigué", "malade", "en train de mourir"),
}


# --- Les sujets --------------------------------------------------------------------------
def _nom(s, o):
    return org(s, o).nom


def _verbe(s, o, un, plusieurs):
    return plusieurs if pluriel(org(s, o)) else un


def _cran(valeur, seuils):
    return sum(valeur >= x for x in seuils)


def _habitats(s, region, secrets=False):
    return sorted(k for k, y in s["habitats"].items() if y["region"] == region and bool(y.get("secret")) == secrets)


def _des_maitres(s, region):
    return sorted(o for o in s["orgs"] if org(s, o).lieu == region and org(s, o).genre in (*SA.ETATS, "reseau"))


def _arme_existe(s, cle):
    return cle[0] in s["orgs"] and cle[1] in SA.REGIMES


def _dire_arme(s, cle, v):
    o, nom = cle[0], SA.REGIMES[cle[1]][0]
    return f"{_nom(s, o)} {_verbe(s, o, 'détient', 'détiennent')} en secret des {nom}" if v else f"{_nom(s, o)} ne {_verbe(s, o, 'détient', 'détiennent')} pas de {nom}"


def _dire_programme(s, cle, v):
    o, nom = cle[0], SA.REGIMES[cle[1]][0]
    return f"{_nom(s, o)} {_verbe(s, o, 'prépare', 'préparent')} en secret des {nom}" if v else f"{_nom(s, o)} ne {_verbe(s, o, 'prépare', 'préparent')} pas de {nom}"


def _dire_savoir(s, cle, v):
    o, nom = cle[0], TECHNOS[cle[1]].nom
    return f"{_nom(s, o)} {_verbe(s, o, 'maîtrise', 'maîtrisent')} « {nom} »" if v else f"{_nom(s, o)} ne {_verbe(s, o, 'maîtrise', 'maîtrisent')} pas « {nom} »"


def _dire_entorse(s, cle, v):
    o, acte = cle[0], EN.dire(s, *cle[1:])
    return f"{_nom(s, o)} {_verbe(s, o, 'passe', 'passent')} outre un interdit, en secret : {acte}" if v else f"{_nom(s, o)} {_verbe(s, o, 'respecte', 'respectent')} cet interdit : ne pas {acte}"


def _entorses(s, m, l):
    """Celles qui durent, et autant de soupçons sans fondement : la liste ne dit pas lesquelles sont vraies."""
    vraies = [(x["qui"], x["sorte"], x["ref"]) for x in EN.etat(s)["cours"] if x["qui"] in s["orgs"] and org(s, x["qui"]).lieu == l]
    autres = [(o, i["sorte"], i["ref"]) for o in sorted(o for o in s["orgs"] if org(s, o).lieu == l)[m["mois"] % 5::5] for i in EN.interdits(s, m, o)[:2]]
    return list(dict.fromkeys(vraies + autres))


def _sante(s, cle):
    return _cran(-s["habitats"][cle[0]].get("sante", 60), (-55, -35, -18))


# candidats(s, m, region) : ce dont on peut parler. vrai(s, m, cle) : la vérité d'aujourd'hui. existe : l'objet est encore là.
# qui(s, cle) : ceux que cela concerne. ou(s, cle) : la région. rare : ne se vend qu'à voix basse, et cela compte dans le prix.
SUJETS = {
    "defense": {"domaine": "militaire", "crans": "defense", "prix": 1.0, "candidats": lambda s, m, l: [(h,) for h in _habitats(s, l)],
                "existe": lambda s, cle: cle[0] in s["habitats"], "vrai": lambda s, m, cle: min(4, B.defense(s, cle[0])["force"] // FORCE),
                "dire": lambda s, cle, v: f"{s['habitats'][cle[0]]['nom']} : {CRANS['defense'][v]}", "qui": lambda s, cle: [B.maison(s, s["habitats"][cle[0]]["proprio"])], "ou": lambda s, cle: s["habitats"][cle[0]]["region"]},
    "arme": {"domaine": "militaire", "crans": None, "prix": 2.2, "rare": True,
             "candidats": lambda s, m, l: [(o, g) for g, d in SA.REGIMES.items() for o in _des_maitres(s, l) if not (x := SA.titre(s, o, g)) or x["secret"]],
             "existe": _arme_existe, "vrai": lambda s, m, cle: bool(SA.titre(s, *cle)), "dire": _dire_arme, "qui": lambda s, cle: [cle[0]], "ou": lambda s, cle: org(s, cle[0]).lieu},
    "programme": {"domaine": "strategique", "crans": None, "prix": 2.4, "rare": True, "candidats": lambda s, m, l: [(o, g) for g in SA.REGIMES for o in _des_maitres(s, l) if not SA.titre(s, o, g)],
                  "existe": _arme_existe, "vrai": lambda s, m, cle: "|".join(cle) in s["armes"]["programmes"], "dire": _dire_programme, "qui": lambda s, cle: [cle[0]], "ou": lambda s, cle: org(s, cle[0]).lieu},
    "entorse": {"domaine": "politique", "crans": None, "prix": 2.0, "rare": True, "candidats": _entorses, "existe": lambda s, cle: cle[0] in s["orgs"] and EN.connu(s, *cle[1:]), "vrai": lambda s, m, cle: EN.commise(s, *cle),
                "dire": _dire_entorse, "qui": lambda s, cle: [cle[0]], "ou": lambda s, cle: org(s, cle[0]).lieu},
    "cache": {"domaine": "strategique", "crans": None, "prix": 2.6, "rare": True, "candidats": lambda s, m, l: [(h,) for h in _habitats(s, l, True)],
              "existe": lambda s, cle: cle[0] in s["habitats"], "vrai": lambda s, m, cle: True,
              "dire": lambda s, cle, v: f"{s['habitats'][cle[0]]['nom']}, un habitat qui ne figure sur aucune carte, se trouve {OU[s['habitats'][cle[0]]['region']]}",
              "qui": lambda s, cle: [B.maison(s, s["habitats"][cle[0]]["proprio"])], "ou": lambda s, cle: s["habitats"][cle[0]]["region"]},
    "savoir": {"domaine": "technologique", "crans": None, "prix": 1.4,
               "candidats": lambda s, m, l: [(o, t) for t, qui in s["savoirs"].items() if TECHNOS[t].palier >= 2 for o, n in qui.items() if n >= 90 and o in s["orgs"] and org(s, o).lieu == l],
               "existe": lambda s, cle: cle[0] in s["orgs"] and cle[1] in TECHNOS, "vrai": lambda s, m, cle: s["savoirs"].get(cle[1], {}).get(cle[0], 0) >= 90, "dire": _dire_savoir,
               "qui": lambda s, cle: [cle[0]], "ou": lambda s, cle: org(s, cle[0]).lieu},
    "stock": {"domaine": "civil", "crans": "stock", "prix": 0.7, "candidats": lambda s, m, l: [(l, q) for q in sorted(s["stocks"].get(l, {}))],
              "existe": lambda s, cle: cle[1] in s["stocks"].get(cle[0], {}), "vrai": lambda s, m, cle: _cran(-s["stocks"][cle[0]][cle[1]], (-70, -45, -22)),
              "dire": lambda s, cle, v: f"{H.maj(cle[1])}, {OU[cle[0]]} : {CRANS['stock'][v]}", "qui": lambda s, cle: [], "ou": lambda s, cle: cle[0]},
    "sante": {"domaine": "civil", "crans": "sante", "prix": 0.6, "candidats": lambda s, m, l: [(h,) for h in _habitats(s, l)], "existe": lambda s, cle: cle[0] in s["habitats"], "vrai": lambda s, m, cle: _sante(s, cle),
              "dire": lambda s, cle, v: f"À bord de {s['habitats'][cle[0]]['nom']}, le peuple est {CRANS['sante'][v]}", "qui": lambda s, cle: [B.maison(s, s["habitats"][cle[0]]["proprio"])],
              "ou": lambda s, cle: s["habitats"][cle[0]]["region"]},
    "tension": {"domaine": "politique", "crans": "tension", "prix": 1.0, "candidats": lambda s, m, l: [tuple(sorted((FACTION[l], g))) for g in H.LIEU if l in FACTION and g != FACTION[l]],
                "existe": lambda s, cle: True, "vrai": lambda s, m, cle: _cran(m["hostilite"][H.paire(*cle)], (25, 50, 75)),
                "dire": lambda s, cle, v: f"{H.maj(H.LE[cle[0]])} et {H.LE[cle[1]]} sont {CRANS['tension'][v]}", "qui": lambda s, cle: [s["pouvoir"][f] for f in cle], "ou": lambda s, cle: H.LIEU[cle[0]]},
}


def existe(s, sujet, cle):
    """L'objet dont on parle est-il encore là ? Une ville meurt, une compagnie fait faillite."""
    try:
        return sujet in SUJETS and SUJETS[sujet]["existe"](s, tuple(cle))
    except KeyError:
        return False


def verite(s, m, sujet, cle):
    return SUJETS[sujet]["vrai"](s, m, tuple(cle))


def dire(s, sujet, cle, valeur):
    return H.maj(SUJETS[sujet]["dire"](s, tuple(cle), valeur))


def concernes(s, sujet, cle):
    return [o for o in SUJETS[sujet]["qui"](s, tuple(cle)) if o in s["orgs"]]


def region(s, sujet, cle):
    return SUJETS[sujet]["ou"](s, tuple(cle))


# --- Les sources -------------------------------------------------------------------------
def metier(s, o, domaine):
    """Ce que l'on attend de cette source sur ce domaine, de 0 à 100."""
    g = org(s, o).genre
    return min(96, METIER.get(g, 45) + AFFINITE.get((g, domaine), 0))


def ment(s, r, o, vises):
    """Cette source a-t-elle écrit cela pour tromper ? Il faut une raison, et peu de scrupules."""
    haine = max((-entente(s, o, x) for x in vises if x != o), default=0)
    soi = o in vises
    envie = 0.55 if soi else 0.15 + haine / 150 if haine > 10 else 0
    return r.random() < envie * max(0, 85 - s["orgs"][o]["franchise"]) / 85


def _glisser(r, sujet, v):
    n = len(CRANS[SUJETS[sujet]["crans"]])
    return max(0, min(n - 1, v + (r.choice((-1, 1)) if 0 < v < n - 1 else 1 if v == 0 else -1)))


def _tromper(sujet, v, soi):
    """Contre un autre, on noircit. De soi, on cache."""
    crans = SUJETS[sujet]["crans"]
    if not crans:
        return not soi
    n = len(CRANS[crans]) - 1
    return max(0, v - 2) if soi else min(n, v + 2)


def observer(s, m, r, source, sujet, cle, qualite=None, age=None, *, provenance=None):
    """Ce que cette source affirme : {sujet, cle, valeur, source, mois, precision}. qualite : de 0 à 100, si ce n'est pas celle de son métier.

    precision : de 1 (« confirmé ») à 5 (« douteux »), telle que la source la donne. Celle qui ment se dit sûre d'elle."""
    x = SUJETS[sujet]
    q = metier(s, source, x["domaine"]) if qualite is None else qualite
    q *= _doute(m) if qualite is None else 1       # une époque qui ment abîme jusqu'aux sources honnêtes
    age = r.choice((0, 1, 1, 2, 3, 4, 6, 9)) if age is None else age
    v, vises = verite(s, m, sujet, cle), concernes(s, sujet, cle)
    if qualite is None and ment(s, r, source, vises):
        valeur = _tromper(sujet, v, source in vises)
        # Métadonnées privées, distinctes de la note publiée. Le marché
        # prépare son offre sans écrire dans le monde ; seule une transaction
        # effective conserve la provenance. Une saturation n'est pas un mensonge.
        if provenance is not None and valeur != v:
            cibles = sorted(o for o in vises if o != source and entente(s, source, o) < -10)
            if source in vises or cibles:
                provenance.update(acteur=source, sujet=sujet, cle=list(cle),
                                  mobile="proteger_ses_interets" if source in vises else "nuire_a_un_rival",
                                  cibles=[source] if source in vises else cibles,
                                  valeur_constatee=v, valeur_affirmee=valeur,
                                  mois_emission=m["mois"], mois_declare=m["mois"] - age)
        return {"sujet": sujet, "cle": list(cle), "valeur": valeur, "source": source, "mois": m["mois"] - age, "precision": r.choice((1, 2, 2))}
    if r.random() * 100 < (100 - q) * 0.6 + 2 * age:
        v = _glisser(r, sujet, v) if x["crans"] else not v
    doute = r.gauss((100 - q) / 18 + age / 6, 0.7)
    return {"sujet": sujet, "cle": list(cle), "valeur": v, "source": source, "mois": m["mois"] - age, "precision": max(1, min(5, round(1 + doute)))}


def choisir(s, m, r, lieu, domaine=None, rare=False):
    """(sujet, cle) dont on parle à propos de ce lieu, ou None. Ce qui est vrai et caché passe devant : on ne vend pas « rien à signaler »."""
    noms = [k for k, x in SUJETS.items() if domaine in (None, x["domaine"]) and (rare or not x.get("rare"))]
    r.shuffle(noms)
    for k in noms:
        liste = SUJETS[k]["candidats"](s, m, lieu)
        if SUJETS[k]["crans"] is None and k != "cache":
            vrais = [x for x in liste if verite(s, m, k, x)]
            liste = vrais if vrais and r.random() < 0.7 else liste
        if liste:
            return k, r.choice(liste)
    return None


# --- Ce que cela change quand on l'apprend -------------------------------------------------
INTERET = {  # genre : domaines qu'il paie, et combien
    "onu": {"militaire": 1.0, "strategique": 1.2, "civil": 0.7, "politique": 0.8, "technologique": 0.5}, "etat": {"militaire": 1.2, "strategique": 1.3, "politique": 1.0, "technologique": 0.8, "civil": 0.4},
    "cite": {"militaire": 1.0, "politique": 1.0, "civil": 0.8}, "parti": {"politique": 1.3, "strategique": 0.6}, "corporation": {"technologique": 1.4, "civil": 1.2, "strategique": 0.6}, "banque": {"civil": 1.4, "politique": 0.7},
    "laboratoire": {"technologique": 1.3}, "media": {"politique": 1.0, "strategique": 1.1, "militaire": 0.7, "civil": 0.6}, "reseau": {"militaire": 1.0, "strategique": 1.0, "civil": 0.6}, "ong": {"civil": 0.8, "strategique": 0.5},
    "syndicat": {"civil": 0.6, "politique": 0.4}, "culte": {"politique": 0.4}}


def interet(s, o, sujet, cle):
    """Ce que ce renseignement vaut pour lui, 0 s'il n'en veut pas. Chacun paie mieux ce qui touche ses ennemis, et rien de ce qu'il sait déjà de lui-même."""
    vises = concernes(s, sujet, cle)
    if o in vises:
        return 0
    return INTERET.get(org(s, o).genre, {}).get(SUJETS[sujet]["domaine"], 0) * (1 + max((-entente(s, o, x) for x in vises), default=0) / 100)


def reveler(s, m, note, par):
    """Quelqu'un d'influent sait désormais. Ce qui était caché, et vrai, éclate au grand jour. Rend le fait, ou None.

    Un réseau clandestin garde pour lui ce qu'il achète."""
    sujet, cle = note["sujet"], note["cle"]
    if org(s, par).genre == "reseau" or not existe(s, sujet, cle) or not note["valeur"]:
        return None
    if sujet == "arme":
        return SA.reveler(s, m, *cle, par=par)
    if sujet == "entorse":
        return EN.reveler(s, m, *cle, par=par)
    if sujet == "cache" and s["habitats"][cle[0]].get("secret"):
        return B.reveler_la_cache(s, m, cle[0], par)
    if sujet == "programme" and (p := s["armes"]["programmes"].get("|".join(cle))) and not p["connu"]:
        p["connu"] = True
        o = cle[0]
        return B.fait(s, m, "programme_arme", org(s, o).lieu, f"{_nom(s, par)} {_verbe(s, par, 'révèle', 'révèlent')} que {_nom(s, o)} {_verbe(s, o, 'prépare', 'préparent')} en secret des {SA.REGIMES[cle[1]][0]}", qui=o, regime=cle[1])
    return None

