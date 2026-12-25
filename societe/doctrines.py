"""Les doctrines : la ligne que tient chaque entité, domaine par domaine.

Les politiques (politiques.py) sont des mesures précises, en place ou non. Une doctrine est un cran, de 0 à 3, que
chaque entité occupe toujours : elle vient de ses valeurs, de son genre, de ses mesures, de ce que réclament les gens
et de la peur du moment. Un État applique la sienne, un parti la promet, une entreprise ou une église la suit chez elle.

Les noms des axes et les crans servent ailleurs (recherche, technologies) : niveau(s, o, axe) et ici(s, lieu, axe).
"""

from dataclasses import dataclass
from random import Random

from chantier import histoire as H

from . import ames as A
from . import habitats as B
from . import politiques as P
from .catalogue import FACTION, LIEUX, OU, au, org


@dataclass(frozen=True)
class Axe:
    id: str
    nom: str
    famille: str
    qui: tuple      # les groupes d'entités qui ont une ligne là-dessus
    crans: tuple    # de 0 à 3
    gouts: dict     # valeurs qui font monter le cran
    effets: dict    # ce que change un cran de plus dans la vie des gens (voir politiques.STATS)


# groupes : g = qui gouverne ou veut gouverner, e = entreprises, c = cultes, s = associations, syndicats, réseaux, agences
_TABLE = """
# Société
protection | protection sociale | g s c | aucune ; filet minimal ; assurances pour tous ; tout est garanti | partage+1.6 vie+0.6 | s+2 g-3 a+1
logement | logement | g e | chacun pour soi ; aidé ; garanti ; bâti et attribué | partage+1.4 temps+0.5 | b+2 g-2
vivres | eau, air et vivres | g e s | au prix du marché ; aidés ; garantis ; gratuits | partage+1.6 vie+0.8 | b+1 s+2 g-2
soins | accès aux soins | g e s c | à qui paie ; urgences seulement ; assurés ; gratuits | vie+1.2 partage+1 | s+4 g-2
travail | droit du travail | g e s | précaire ; sous contrat ; protégé ; droit à un emploi | partage+1.2 vie+0.6 temps+0.4 | b+2 g-2 a-1
ecole | école | g e c s | à qui paie ; élémentaire ; longue et gratuite ; toute la vie | temps+1.2 partage+0.8 | c+5 g-1
superieur | études supérieures | g e | réservées ; chères ; boursières ; ouvertes à tous | temps+0.8 essor+0.6 partage+0.6 | c+3 t+1
infrastructures | infrastructures | g e | à l'abandon ; réparées ; entretenues ; bâties pour cent ans | temps+1.6 essor+0.6 | a+2 s+1
# Ordre
police | police | g e c | des voisins ; police ordinaire ; surveillance ; tout est vu | liberte-1.8 | r+5 i-2
peines | justice | g | on répare ; on enferme et on réinsère ; on punit ; on élimine | liberte-1 vie-1.4 | r+4 e-1
libertes | séparation des pouvoirs | g s c | un seul décide ; pouvoirs confondus ; pouvoirs séparés ; contre-pouvoirs forts | liberte+1.6 verite+0.6 | r-4 b+1
democratie | démocratie | g s | aucune ; de façade ; représentative ; directe | liberte+1.6 partage+0.6 | e+2 r-2
identite | identité | g c s | indifférente ; reconnue ; affichée ; exclusive | liberte-1 temps-0.3 | r+2 b-1
nation | ouverture aux autres | g c s | la nation avant tout ; frontières fermées ; préférence locale ; ouvert à tous | liberte+1 partage+0.8 | e+1 r-1 a+1
# Information
presse | journalisme | g e s c | interdit ; sur autorisation ; protégé ; garanti par des témoins | verite+1.8 liberte+0.6 | i+5 r-1
information | accès à l'information | g e s c | version unique ; filtré ; libre ; tout est public | verite+1.4 liberte+1 | i+4
propagande | propagande | g e c s | aucune ; communication ; campagnes permanentes ; vérité officielle | verite-1.8 | i-4 e+1
# Croyances et morale
religion | place des cultes | g s c | interdits ; hors de la vue ; libres ; loi religieuse | temps+0.8 liberte-0.3 | e+1
bioethique | bioéthique | g e c s | aucune règle ; minimale ; encadrée ; stricte | corps-1.6 vie+1 | s+1 t-2
technoethique | éthique des techniques | g e c s | aucune règle ; minimale ; encadrée ; stricte | vie+1.2 temps+0.8 essor-0.8 | b+1 t-2
personne | droits de la personne | g e c s | des gens sont des biens ; droits pour les siens ; droits pour tous ; inviolables | vie+1.4 liberte+1 partage+0.4 | r-4 e+2
especes | les autres vivants | g e c s | matière première ; l'humain d'abord ; bêtes protégées ; tout être sensible compte | ecologie+1.4 vie+0.8 corps-0.2 | b+1
ia | intelligences artificielles | g e c s | sans limite ; déclarées ; sous contrôle humain ; aucune ne décide | corps-1.2 verite+0.8 | t-3 e+1
ecologie | écologie | g e s c | aucune ; affichée ; contraignante ; mondes intouchables | ecologie+2 temps+0.4 | s+2 a-2
# Économie
economie | part de l'État | g s | marché seul ; marché réglé ; économie mixte ; tout étatique | partage+1.6 liberte-0.3 | g-3 a-1
marches | marchés | g e | clos ; protégés ; ouverts ; sans règle | liberte+0.8 partage-1.4 | a+3 g+2
ressources | ressources | g e s | au premier qui prend ; concessions vendues ; quotas ; bien commun | partage+1 ecologie+1.2 | g-2 a-1
technologies | accès aux techniques | g e s | secret ; sous licence ; diffusées ; communes à tous | partage+1 verite+1 | t+3 g-1
recherche | recherche | g e s c | rien ; appliquée ; financée ; priorité absolue | temps+0.8 essor+1 verite+0.4 | t+3 c+1
# Espace
voyage | droit de voyager | g e | sur autorisation ; surveillé ; libre ; aidé | liberte+1.6 essor+0.4 | e+2 r-2
vols | vols spatiaux privés | g e | interdits ; réservés ; sous permis ; libres | liberte+0.8 essor+1 | e+1 a+1
expansion | colonisation | g e s c | on n'ouvre rien ; prudence ; colonies aidées ; conquête | essor+1.8 ecologie-0.6 | e+3 a-1
etoiles | voyage interstellaire | g e s c | abandonné ; veille ; programme ; priorité | essor+1.6 temps+1 | e+2
# Guerre
armee | armée | g | aucune ; défense ; forte ; en guerre permanente | vie-1.6 liberte-0.4 | r+2 a-2
flotte | flotte | g e | aucune ; garde des routes ; flotte de combat ; maîtrise de l'espace | essor+0.6 vie-1.2 | a-1
autonomes | armes autonomes | g e s c | interdites ; sous ordre humain ; libres en combat ; tout automatique | vie-1.4 corps+0.6 verite-0.3 | e-1
nucleaire | nucléaire | g e s | interdit ; civil seulement ; arsenal dissuasif ; emploi admis | vie-1.4 ecologie-0.8 essor+0.3 | a+1 e-2
"""

_GENRES = {"etat": "g", "cite": "g", "parti": "g", "corporation": "e", "banque": "e", "media": "e", "laboratoire": "e", "culte": "c"}


def _lire():
    famille = ""
    for ligne in _TABLE.strip().splitlines():
        if ligne.startswith("#"):
            famille = ligne[2:]
            continue
        id_, nom, qui, crans, gouts, effets = (x.strip() for x in ligne.split("|"))
        gouts = {k: float(v) for k, v in (g.replace("-", " -").replace("+", " ").split() for g in gouts.split())}
        yield Axe(id_, nom, famille, tuple(qui.split()), tuple(x.strip() for x in crans.split(";")), gouts, {x[0]: int(x[1:]) for x in effets.split()})


AXES = {a.id: a for a in _lire()}
# Une ligne se garde en une chaîne, un chiffre par axe dans cet ordre, un tiret là où l'entité n'a rien à dire.
_RANG = {a: i for i, a in enumerate(AXES)}


def _ligne(s, o):
    """La chaîne gardée ; une entité née depuis le dernier mois reçoit la sienne ici."""
    if "doctrines" not in s["orgs"][o]:
        _fixer(s, o)
    return s["orgs"][o]["doctrines"]


def lignes_de(s, o):
    """{axe: cran} pour une entité."""
    return {a: int(c) for a, c in zip(AXES, _ligne(s, o)) if c != "-"}


def _garder(s, o, d):
    s["orgs"][o]["doctrines"] = "".join(str(d[a]) if a in d else "-" for a in AXES)

# Ce qu'un genre ajoute à ses valeurs.
PENCHE = {
    "etat": {"police": 0.3, "armee": 0.4}, "corporation": {"bioethique": -0.7, "technoethique": -0.7, "travail": -0.5, "marches": 0.8, "technologies": -0.9, "ressources": -0.6, "presse": -0.4},
    "banque": {"marches": 0.9, "economie": -0.6}, "laboratoire": {"recherche": 1.2, "bioethique": -0.3, "technoethique": -0.3, "technologies": 0.5},
    "media": {"presse": 0.6, "information": 0.4, "propagande": 0.4}, "culte": {"bioethique": 0.8, "religion": 0.7, "propagande": 0.5, "identite": 0.6},
    "ong": {"personne": 0.5, "ecologie": 0.3}, "syndicat": {"travail": 0.9, "protection": 0.5}, "reseau": {"police": -0.8, "bioethique": -0.6, "technoethique": -0.6}, "onu": {"nation": 0.8, "nucleaire": -0.6},
}
# Une mesure en place tient le cran entre deux bornes.
BORNES = {
    "soins": {"soins": (3, 3)}, "privatisation": {"soins": (0, 1), "economie": (0, 1)}, "air_payant": {"vivres": (0, 0)}, "communs": {"vivres": (2, 3)}, "revenu": {"protection": (3, 3)},
    "fichage": {"police": (2, 3)}, "prediction": {"police": (3, 3)}, "etat_urgence": {"libertes": (0, 1), "democratie": (0, 1)}, "assemblees": {"democratie": (2, 3)}, "amnistie": {"peines": (0, 1)},
    "presse": {"presse": (2, 3)}, "garants": {"presse": (3, 3)}, "censure": {"presse": (0, 1), "information": (0, 1)}, "version": {"presse": (0, 0), "information": (0, 0), "propagande": (3, 3)},
    "marche": {"marches": (3, 3), "economie": (0, 0)}, "impot": {"economie": (1, 3)}, "planification": {"economie": (3, 3)},
    "travail_force": {"peines": (2, 3)}, "servitude": {"personne": (0, 0), "travail": (0, 0)}, "marche_humain": {"personne": (0, 0)}, "affranchis": {"personne": (2, 3)},
    "ecole": {"ecole": (2, 3)}, "etudes": {"superieur": (2, 3)}, "manuel_unique": {"information": (0, 1)},
    "recherche": {"recherche": (2, 3)}, "recherche_maison": {"recherche": (2, 3)}, "brevets_ouverts": {"technologies": (3, 3)}, "licences": {"technologies": (2, 3)}, "secret": {"technologies": (0, 0)},
    "ia_juge": {"ia": (0, 1)}, "arret_ia": {"ia": (3, 3)}, "ia_service": {"ia": (0, 2)}, "corps_libre": {"bioethique": (0, 1)}, "corps_intact": {"bioethique": (3, 3)},
    "colonies": {"expansion": (2, 3)}, "moratoire": {"expansion": (0, 0), "ecologie": (2, 3)}, "droit_depart": {"voyage": (2, 3)}, "service_colonial": {"expansion": (2, 3)},
    "conscription": {"armee": (2, 3)}, "desarmement": {"armee": (0, 1), "flotte": (0, 1), "nucleaire": (0, 1)}, "cultes_libres": {"religion": (2, 2)}, "laicite": {"religion": (0, 1)}, "foi_officielle": {"religion": (3, 3)},
}
assert set(BORNES) <= set(P.POLITIQUES) and all(a in AXES for x in BORNES.values() for a in x)


def groupe(s, o):
    return _GENRES.get(org(s, o).genre, "s")


def axes(s, o):
    """Les sujets sur lesquels cette entité a une ligne."""
    g = groupe(s, o)
    return [a for a in AXES.values() if g in a.qui]


def _envie(s, o, a, peur=0, peuple=None):
    """Où l'entité voudrait être, en continu, avant les bornes des mesures."""
    e = s["orgs"][o]
    x = 1.5 + sum(k * e["culture"][v] for v, k in a.gouts.items()) / 90 + PENCHE.get(org(s, o).genre, {}).get(a.id, 0)
    if a.id in ("armee", "flotte", "police", "nucleaire", "autonomes"):
        x += max(0, peur - 50) / 35
    if a.id in ("libertes", "democratie", "presse"):
        x -= max(0, peur - 65) / 60
    if peuple:  # les gens finissent par obtenir une part de ce qui leur manque
        for k, effet in a.effets.items():
            nom = P.STATS[k][0]
            manque = 45 - peuple[nom] if P.SENS[k] > 0 else peuple[nom] - 55
            x += max(0, manque) / 60 * (1 if effet * P.SENS[k] > 0 else -1)
    return x


def _borner(s, o, a, cran):
    for p in s["orgs"][o].get("politiques", ()):
        bas, haut = BORNES.get(p, {}).get(a, (0, 3))
        cran = max(bas, min(haut, cran))
    return int(max(0, min(3, cran)))


def _fixer(s, o):
    r = Random(f"doctrines|{s['graine']}|{o}")
    _garder(s, o, {a.id: _borner(s, o, a.id, round(_envie(s, o, a) + r.gauss(0, 0.45))) for a in axes(s, o)})


def nouveau(s, m):
    for o in s["orgs"]:
        _fixer(s, o)


def niveau(s, o, axe):
    """Le cran de 0 à 3 d'une entité sur un axe, ou rien si elle n'a pas de ligne là-dessus."""
    c = _ligne(s, o)[_RANG[axe]]
    return int(c) if c != "-" else None


def maitre(s, lieu):
    """Qui fait la règle ici."""
    tete = s["pouvoir"].get(FACTION.get(lieu))
    if tete:
        return tete
    ici_ = [o for o in au(s, lieu) if groupe(s, o) == "g"] or au(s, lieu)
    return max(ici_, key=lambda o: s["orgs"][o]["influence"])


def ici(s, lieu, axe):
    """Le cran qui s'applique en ce lieu : celui de qui y gouverne, ou le plus courant à défaut."""
    n = niveau(s, maitre(s, lieu), axe)
    return 1 if n is None else n


def regime(s, o):
    """Un mot pour l'ensemble : ce que l'on est quand on additionne police, pouvoirs et vote."""
    d = lignes_de(s, o)
    if "libertes" not in d or "democratie" not in d:
        return None
    ouvert, tenu = d["libertes"] + d["democratie"], d.get("police", 1) + 3 - d.get("information", 2)
    if ouvert <= 1:
        return "totalitaire" if tenu >= 4 else "autoritaire"
    if ouvert <= 3:
        return "surveillé" if tenu >= 4 else "autoritaire" if d["democratie"] == 0 else "tempéré"
    return "démocratie directe" if d["democratie"] == 3 else "démocratie"


def bilan(s, o):
    """{stat courte: points} : ce que ses doctrines font à ceux qui en dépendent, borné."""
    total = dict.fromkeys(P.STATS, 0.0)
    for id_, cran in lignes_de(s, o).items():
        for k, x in AXES[id_].effets.items():
            total[k] += x * (cran - 1.5) * 0.35
    return {k: max(-10, min(10, v)) for k, v in total.items()}


def decider(s, m):
    """Chaque mois : les mesures tiennent les crans, et parfois une entité en change, d'un seul."""
    r = Random(f"doctrines|{s['graine']}|{m['mois']}")
    peur = max(m["hostilite"].values(), default=0)
    for o, e in s["orgs"].items():
        d = {id_: _borner(s, o, id_, cran) for id_, cran in lignes_de(s, o).items()}
        _garder(s, o, d)
        if r.random() > (0.08 if o in s["pouvoir"].values() else 0.02):
            continue
        l = org(s, o).lieu
        peuple = s["peuples"][l] if o in s["pouvoir"].values() else None
        ecarts = []
        for id_, cran in d.items():
            x = _envie(s, o, AXES[id_], peur, peuple)
            suivant = _borner(s, o, id_, cran + (1 if x > cran else -1))
            if abs(x - cran) > 0.85 and suivant != cran:
                ecarts.append((abs(x - cran) + r.random() * 0.3, id_, suivant))
        if not ecarts:
            continue
        _, id_, cran = max(ecarts)
        d[id_] = cran
        _garder(s, o, d)
        a = AXES[id_]
        if o in s["pouvoir"].values() and cran in (0, 3):
            B.fait(s, m, "loi", l, f"{org(s, o).nom} {A.verbe(s, o, 'change', 'changent')} de ligne {OU[l]} sur {a.nom} : {a.crans[cran]}", qui=o, doctrine=id_)


# --- Ce que l'on lit ---------------------------------------------------------------------
def fiche(s, o):
    lignes, famille = [], None
    for a in axes(s, o):
        if a.famille != famille:
            famille = a.famille
            lignes.append(f"    {famille}")
        lignes.append(f"      {a.nom:32} {a.crans[niveau(s, o, a.id)]}")
    return lignes


def ecran(s, lieu=None):
    """Sans lieu : ce qui sépare les maîtres des cinq régions. Avec : la ligne complète de qui y gouverne."""
    if lieu:
        o = maitre(s, lieu)
        tete = f"{lieu.upper()} : {H.maj(org(s, o).nom)} fait la règle" + (f" ; régime {regime(s, o)}." if regime(s, o) else ".")
        return "\n".join(["Chaque ligne va d'un extrême à l'autre en quatre crans. Détail : doctrine NOM.", tete, *fiche(s, o)])
    lignes = ["Qui fait la règle, région par région. Tout le détail : doctrines LIEU."]
    lignes += [f"  {l:9} {H.maj(org(s, maitre(s, l)).nom)}" + (f", régime {regime(s, maitre(s, l))}" if regime(s, maitre(s, l)) else "") for l in LIEUX]
    lignes.append("Là où les régions s'opposent le plus :")
    ecarts = sorted(AXES.values(), key=lambda a: -(max(ici(s, l, a.id) for l in LIEUX) - min(ici(s, l, a.id) for l in LIEUX)))
    for a in ecarts[:8]:
        bas, haut = min(LIEUX, key=lambda l: ici(s, l, a.id)), max(LIEUX, key=lambda l: ici(s, l, a.id))
        lignes.append(f"  {a.nom} : {a.crans[ici(s, haut, a.id)]} {OU[haut]}, {a.crans[ici(s, bas, a.id)]} {OU[bas]}.")
    return "\n".join(lignes)


def detail(s, id_):
    """Un axe : ses quatre crans, et qui se tient sur chacun."""
    a = AXES[id_]
    lignes = [f"{H.maj(a.nom)} ({a.famille})"]
    for n, cran in enumerate(a.crans):
        qui = sorted((o for o in s["orgs"] if niveau(s, o, id_) == n), key=lambda o: -s["orgs"][o]["influence"])
        noms = ", ".join(org(s, o).nom for o in qui[:5]) + (f" et {len(qui) - 5} autres" if len(qui) > 5 else "")
        lignes.append(f"  {n} {cran} : {noms or 'personne'}")
    return "\n".join(lignes)
