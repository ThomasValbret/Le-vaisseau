"""Une chose interdite, et quelqu'un qui la fait quand même.

Aucun interdit n'arrête personne : il rend un acte plus rare, plus cher et secret. Deux chemins y mènent. « tete » : ceux qui
dirigent décident eux-mêmes d'une exception, parfois à leur propre loi. « dos » : quelqu'un de la maison agit sans que ses chefs
le sachent. Lequel, et à quelle fréquence, dépend de l'éthique de chacun, de ce qu'il y gagne et du risque d'être vu.

Une entorse reste secrète tant que personne ne parle. Les chefs peuvent la découvrir, puis la couvrir ou y mettre fin ; une autre
organisation peut l'apprendre, puis se taire, faire chanter, ou tout dire. Le vaisseau ne l'apprend que par le renseignement
(sujet « entorse ») ou par le scandale.

SORTES réunit tous les interdits du monde. Pour en ajouter une : où trouver ceux qui valent pour un organisme, s'ils sont encore
en vigueur, et comment les dire. Ce que l'entorse change se lit par `enfreint` là où l'interdit s'applique (reseau.py, arsenal.py).
"""

from math import exp
from random import Random

from chantier import histoire as H
from technologies.catalogue import TECHNOS
from technologies.principes import heurts

from . import ames as A
from . import arsenal as W
from . import doctrines as DO
from . import habitats as B
from . import politiques as P
from . import querelles as Q
from . import sillages as SI
from .catalogue import FACTION, OU, org
from .ondes import que

ESSAIS = 6              # organisations qui y songent chaque mois
AU_PLUS = 14            # entorses secrètes en même temps, dans tout le système
AVANT = 30              # mois joués d'avance : au départ, certaines durent déjà
MEMOIRE = 36            # mois pendant lesquels on se souvient d'une entorse révélée
PLANCHER = 0.0005       # la possibilité existe toujours, même pour le plus scrupuleux
FAVEUR = 35             # entente à partir de laquelle celui qui interdit ferme les yeux
VOIES = {"tete": "sur ordre de ceux qui dirigent", "dos": "dans le dos de ceux qui dirigent", "couvert": "avec des chefs qui le savent et se taisent"}

# --- Ce que l'on peut défendre -------------------------------------------------------------
# Une loi de doctrine : (sujet, cran) : (ce que fait celui qui passe outre, ce qui en retient, tentation, gain par mois, chance d'être vu, effet sur les gens du lieu)
LIGNES = {
    ("presse", 0): ("imprimer un journal que la loi défend", {"liberte": -1, "verite": -1}, 42, 0.1, 0.05, {"information": 0.3}),
    ("religion", 0): ("ouvrir ses caves à un culte interdit", {"liberte": -1}, 38, 0, 0.04, {"espoir": 0.2}),
    ("vols", 0): ("faire partir de nuit des vols privés que la loi défend", {"liberte": -0.6}, 50, 0.5, 0.07, {"aisance": 0.1}),
    ("voyage", 0): ("faire passer des gens sans autorisation de voyager", {"liberte": -1, "vie": -0.4}, 46, 0.3, 0.05, {"espoir": 0.2}),
    ("nation", 0): ("faire entrer des étrangers à qui la loi ferme la porte", {"partage": -0.6, "liberte": -0.6}, 42, 0.3, 0.05, {"espoir": 0.1}),
    ("expansion", 0): ("préparer une colonie alors que la loi n'en permet plus", {"ecologie": 0.6, "essor": -1}, 44, 0, 0.03, {}),
    ("autonomes", 0): ("mettre en service des armes qui tirent sans demander", {"vie": 1}, 44, 0, 0.03, {"repression": 0.1}),
    ("nucleaire", 0): ("faire tourner un réacteur nucléaire que la loi défend", {"ecologie": 1, "vie": 0.3}, 48, 0.4, 0.05, {"aisance": 0.1}),
    ("information", 0): ("laisser sortir des archives qui contredisent la version officielle", {"verite": -1}, 42, 0, 0.05, {"information": 0.4}),
    ("marches", 0): ("vendre au-dehors malgré un marché fermé", {"partage": 0.5}, 52, 0.6, 0.05, {"aisance": 0.1}),
    ("technologies", 0): ("céder des techniques que la loi garde secrètes", {"partage": -0.7}, 48, 0.6, 0.04, {"technique": 0.3}),
    ("ressources", 2): ("creuser au-delà des quotas", {"ecologie": 1, "partage": 0.5}, 54, 0.7, 0.05, {}),
    ("ressources", 3): ("creuser pour son compte un sol qui appartient à tous", {"ecologie": 1, "partage": 1}, 54, 0.8, 0.05, {}),
    ("ecologie", 3): ("creuser un monde que la loi déclare intouchable", {"ecologie": 1.4}, 50, 0.7, 0.05, {}),
    ("bioethique", 3): ("mener sur des gens des essais que la bioéthique défend", {"vie": 1.2, "corps": -0.5}, 50, 0.4, 0.04, {"sante": -0.2}),
    ("technoethique", 3): ("vendre des machines que personne n'a contrôlées", {"vie": 1, "temps": 0.6}, 48, 0.5, 0.05, {}),
    ("ia", 3): ("laisser une machine décider là où la loi exige quelqu'un", {"verite": 0.8, "corps": -0.8}, 54, 0.4, 0.03, {}),
    ("personne", 3): ("faire travailler des gens qui ne peuvent pas partir", {"vie": 1.2, "liberte": 1}, 50, 0.7, 0.05, {"repression": 0.3}),
    ("especes", 3): ("faire sur des bêtes des essais que la loi défend", {"vie": 0.7, "ecologie": 0.7}, 46, 0.3, 0.04, {}),
}
# Une politique en place, de l'État pour tous ceux qui vivent là, d'une maison pour les siens.
MESURES = {
    "affranchis": ("tenir des gens par une dette là où nul n'appartient à personne", {"vie": 1.2, "liberte": 1}, 50, 0.7, 0.06, {"repression": 0.3}),
    "moratoire": ("ouvrir un chantier sur un astre que la loi veut intact", {"ecologie": 1.4}, 48, 0.6, 0.05, {}),
    "corps_intact": ("greffer des corps malgré la loi", {"corps": -1}, 50, 0.5, 0.05, {"technique": 0.2}),
    "arret_ia": ("faire signer une machine à la place d'un humain", {"corps": -0.8, "verite": 0.6}, 54, 0.4, 0.03, {}),
    "quarantaine": ("faire sortir quelqu'un d'une quarantaine", {"vie": 1}, 44, 0.2, 0.06, {"sante": -0.3}),
    "censure": ("publier sans le tampon de la censure", {"verite": -1, "liberte": -0.6}, 44, 0.1, 0.05, {"information": 0.4}),
    "presse": ("faire taire des journalistes que la loi protège", {"verite": 1, "liberte": 0.6}, 46, 0, 0.07, {"information": -0.4}),
    "registres": ("tenir une seconde comptabilité", {"verite": 1.2}, 54, 0.5, 0.05, {}),
    "communs": ("vendre l'air et l'eau qui sont à tous", {"partage": 1.2, "vie": 0.6}, 48, 0.6, 0.06, {"inegalites": 0.3}),
    "impot": ("cacher une fortune à l'impôt", {"partage": 1.2}, 58, 0.6, 0.04, {"inegalites": 0.2}),
    "laicite": ("prier là où la loi le défend", {"liberte": -0.8}, 40, 0, 0.04, {"espoir": 0.1}),
    "desarmement": ("garder des armes que l'on devait fondre", {"vie": 1.2}, 48, 0, 0.04, {}),
    "comptes": ("maquiller des pertes que l'on a promis d'afficher", {"verite": 1.2}, 54, 0.3, 0.05, {}),
    "surete": ("faire signer des contrôles qui n'ont pas eu lieu", {"vie": 1, "verite": 0.6}, 54, 0.4, 0.05, {}),
    "secret": ("laisser sortir des plans que la maison garde secrets", {"partage": -0.6, "verite": -0.4}, 46, 0, 0.05, {"technique": 0.2}),
    "depollution": ("enfouir des déchets au lieu de les traiter", {"ecologie": 1.3}, 54, 0.4, 0.05, {"sante": -0.2}),
    "main_humaine": ("faire faire par des machines ce que l'on vend comme fait main", {"corps": -0.7, "verite": 0.8}, 54, 0.4, 0.04, {}),
}
assert all(x in DO.AXES for x, _ in LIGNES) and set(MESURES) <= set(P.POLITIQUES)

# Les principes de technologies/principes.py, vus comme des valeurs.
DES_PRINCIPES = {"corps_intact": {"corps": -1}, "esprit_humain": {"corps": -1, "liberte": 0.4}, "machine_juge": {"corps": -0.6, "verite": 0.6}, "verite": {"verite": 1}, "nature": {"ecologie": 1}, "sobriete": {"ecologie": 0.8, "temps": 0.4},
                 "non_violence": {"vie": 1.2}, "partage": {"partage": 1}, "vie_privee": {"liberte": 1}, "ni_maitre": {"liberte": 1}, "propriete": {"partage": -0.6}}


def _minuscule(x):
    return x[0].lower() + x[1:]


def _couper(ref):
    return ref.split("|")


# --- Où sont les interdits : chaque liste rend [{ref, par, ou, ethique, tentation, gain, vu, duree}] --------------------------------
def _techniques(s, m, o, monde):
    l, x = org(s, o).lieu, org(s, o)
    for t, i in s["interdits"].get(l, {}).items():
        siens = {}
        for p, n in heurts(t).items():
            for v, k in DES_PRINCIPES.get(p, {"vie": 0.6}).items():
                siens[v] = siens.get(v, 0) + k * n
        envie = 44 + 12 * (TECHNOS[t].domaine in x.domaines) + 8 * (TECHNOS[t].camps().get(x.camp, 0) > 0) + 6 * (s["savoirs"].get(t, {}).get(o, 0) > 50)
        yield {"ref": f"{l}|{t}", "par": i["par"], "ou": l, "ethique": siens, "tentation": envie, "gain": 0.5, "vu": 0.05, "duree": (12, 60)}


def _armes(s, m, o, monde):
    x = org(s, o)
    envie = 24 + 8 * (x.genre in ("etat", "cite", "reseau", "corporation", "laboratoire")) + 14 * (x.lieu == "Ceinture")
    for g, r in W.REGIMES.items():
        if (g in s["armes"]["traites"] or g in W.REPANDUS) and not W.titre(s, o, g) and f"{o}|{g}" not in s["armes"]["programmes"] and W._sait_faire(s, o, g, monde):
            yield {"ref": g, "par": next(iter(s["armes"]["traites"].get(g, ())), s["pouvoir"]["ONU"]), "ou": x.lieu, "ethique": {"vie": 0.6 + r[3] / 80}, "tentation": envie + 0.2 * B.menace(m, x.lieu), "gain": 0, "vu": 0.012, "duree": None}


def _vols(s, m, o, monde):
    x = org(s, o)
    if x.genre not in ("etat", "onu", "cite", "corporation", "reseau"):
        return
    for z, i in SI.etat(s)["interdit"].items():
        if z in (x.lieu, SI.ENTRE) and (z != SI.ENTRE or x.lieu in SI.MONDES):
            yield {"ref": z, "par": s["pouvoir"][FACTION.get(z, "ONU")], "ou": x.lieu, "ethique": {"vie": 1, "ecologie": 0.5}, "tentation": 46, "gain": 2.0, "vu": 0.4, "duree": (1, 3)}


def _embargos(s, m, o, monde):
    for f in m["embargos"]:
        quoi, vendeur, _ = H.BESOINS[f]
        if any(site.split("@")[0] == o and FACTION.get(site.split("@")[1]) == vendeur for site in s["vendeurs"][quoi]):
            yield {"ref": f, "par": s["pouvoir"][vendeur], "ou": H.LIEU[vendeur], "ethique": {"partage": -0.5, "liberte": -0.3}, "tentation": 56, "gain": 1.0, "vu": 0.06, "duree": (3, 18)}


def _lois(s, m, o, monde):
    l = org(s, o).lieu
    maitre = DO.maitre(s, l)
    for (axe, cran), x in LIGNES.items():
        if DO.niveau(s, maitre, axe) == cran:
            yield _regle(f"{axe}|{cran}|{l}", maitre, l, x)


def _mesures(s, m, o, monde):
    l = org(s, o).lieu
    maitre = DO.maitre(s, l)
    for par in dict.fromkeys((maitre, o)):
        for p in s["orgs"][par].get("politiques", ()):
            if p in MESURES:
                yield _regle(f"{p}|{par}", par, l, MESURES[p])


def _regle(ref, par, l, x):
    return {"ref": ref, "par": par, "ou": l, "ethique": x[1], "tentation": x[2], "gain": x[3], "vu": x[4], "duree": (6, 48), "effet": x[5]}


# --- Les dire, et savoir s'ils valent encore --------------------------------------------------
def _dire_loi(s, ref):
    axe, cran, l = _couper(ref)
    return f"{LIGNES[axe, int(cran)][0]}, {OU[l]}"


def _loi_tient(s, m, ref):
    axe, cran, l = _couper(ref)
    return DO.niveau(s, DO.maitre(s, l), axe) == int(cran)


def _mesure_tient(s, m, ref):
    p, par = _couper(ref)
    return p in s["orgs"].get(par, {}).get("politiques", ())


DES = {"métaux": "des métaux", "eau": "de l'eau", "pièces": "des pièces", "azote": "de l'azote", "vivres": "des vivres"}
assert set(DES) == {x[0] for x in H.BESOINS.values()}
SORTES = {
    "technique": {"liste": _techniques, "dire": lambda s, ref: f"se servir {OU[_couper(ref)[0]]} d'une technique interdite, {_minuscule(TECHNOS[_couper(ref)[1]].nom)}", "tient": lambda s, m, ref: Q.interdite(s, _couper(ref)[1], _couper(ref)[0])},
    "arme": {"liste": _armes, "dire": lambda s, ref: f"se procurer des {W.REGIMES[ref][0]}", "tient": lambda s, m, ref: ref in s["armes"]["traites"] or ref in W.REPANDUS},
    "vol": {"liste": _vols, "dire": lambda s, ref: "faire voler un vaisseau aux explosions nucléaires " + ("entre la Terre, la Lune et Mars" if ref == SI.ENTRE else OU[ref]), "tient": lambda s, m, ref: ref in SI.etat(s)["interdit"]},
    "embargo": {"liste": _embargos, "dire": lambda s, ref: f"livrer {DES[H.BESOINS[ref][0]]} {OU[H.LIEU[ref]]} malgré l'embargo", "tient": lambda s, m, ref: ref in m["embargos"]},
    "loi": {"liste": _lois, "dire": _dire_loi, "tient": _loi_tient},
    "mesure": {"liste": _mesures, "dire": lambda s, ref: MESURES[_couper(ref)[0]][0], "tient": _mesure_tient},
}


def interdits(s, m, o, monde=None):
    """Tout ce que cet organisme n'a pas le droit de faire en ce moment, et pourrait faire, y compris ce qu'il s'interdit lui-même.
    monde : les techniques connues ; sans lui, on ne compte pas les armes qui en demandent une."""
    return [{"sorte": k, **x} for k, sorte in SORTES.items() for x in sorte["liste"](s, m, o, monde)]


def en_vigueur(s, m, sorte, ref):
    return SORTES[sorte]["tient"](s, m, ref)


def dire(s, sorte, ref):
    """À l'infinitif : « publier sans le tampon de la censure »."""
    return SORTES[sorte]["dire"](s, ref)


# --- Passer à l'acte ---------------------------------------------------------------------------
def scrupule(valeurs, ethique):
    """De -100 à 100 : ce qui retient de commettre cet acte précis, d'après ce à quoi l'on tient. Négatif : on le ferait par principe."""
    total = sum(abs(k) for k in ethique.values())
    return sum(k * valeurs.get(v, 0) for v, k in ethique.items()) / total if total else 0


def penchant(valeurs, ethique, tentation=50, risque=50, loyaute=50):
    """La chance de passer outre, jamais nulle ni certaine. valeurs : de -100 à 100 ; tentation, risque et loyauté : de 0 à 100."""
    x = tentation - 0.5 * risque - 0.5 * scrupule(valeurs, ethique) - 0.4 * loyaute
    return min(1 - PLANCHER, max(PLANCHER, 1 / (1 + exp((70 - x) / 15))))


def ose(s, m, o, ethique, tentation, risque, r):
    """None, ou qui passe à l'acte dans cette maison : "tete", ceux qui dirigent, ou "dos", quelqu'un qu'ils ne surveillent pas.

    Les chefs suivent la conduite de la maison (sa culture, moins ce que la pression lui fait oublier). Dans leur dos, on a ses
    propres valeurs, et ce qui retient est la cohésion : une maison qui se défait n'est plus obéie."""
    e = s["orgs"][o]
    if r.random() < penchant(A.conduite(s, m, o), ethique, tentation, risque, e["franchise"]):
        return "tete"
    lui = {v: A.borne(x + r.gauss(0, 35)) for v, x in e["culture"].items()}
    return "dos" if r.random() < penchant(lui, ethique, tentation, risque, e["cohesion"]) else None


# --- Le registre ---------------------------------------------------------------------------------
def etat(s):
    """{"numero", "cours": [secrètes], "sues": [révélées]}. Une vieille sauvegarde commence avec un registre vide."""
    return s.setdefault("entorses", {"numero": 0, "cours": [], "sues": []})


def nouveau(s, m, monde=None):
    """Au départ, certaines durent depuis longtemps."""
    r = Random(f"entorses|depart|{s['graine']}")
    for i in range(AVANT, 0, -1):
        for _ in range(ESSAIS):
            x = _songer(s, m, r, r.choice(sorted(s["orgs"])), monde)
            if x and x["fin"] is not None:
                x["depuis"], x["fin"] = m["mois"] - i, x["fin"] - i
    e = etat(s)
    e["cours"] = [x for x in e["cours"] if x["fin"] is None or x["fin"] > m["mois"]]


def enfreint(s, o, sorte, ref):
    """L'entorse secrète de cet organisme, ou None. C'est la vérité : l'écran ne la montre pas."""
    return next((x for x in etat(s)["cours"] if x["qui"] == o and x["sorte"] == sorte and x["ref"] == ref), None)


def commise(s, o, sorte, ref):
    """En cours, ou révélée il y a peu."""
    return bool(enfreint(s, o, sorte, ref)) or any((x["qui"], x["sorte"], x["ref"]) == (o, sorte, ref) for x in etat(s)["sues"])


def connu(s, sorte, ref):
    """Sait-on encore dire de quoi il s'agit ? Une maison qui avait fait la règle peut avoir disparu."""
    return sorte in SORTES and (sorte != "mesure" or _couper(ref)[1] in s["orgs"])


def fautifs(s, sorte, ref):
    return [x["qui"] for x in etat(s)["cours"] if x["sorte"] == sorte and x["ref"] == ref]


def commencer(s, m, r, o, i, voie):
    """Inscrit une entorse. i : une fiche de interdits()."""
    e = etat(s)
    e["numero"] += 1
    x = {"id": e["numero"], "qui": o, "sorte": i["sorte"], "ref": i["ref"], "par": i["par"], "ou": i["ou"], "voie": voie, "depuis": m["mois"], "fin": None if i["duree"] is None else m["mois"] + r.randint(*i["duree"]),
         "gain": i["gain"], "vu": i["vu"], "effet": i.get("effet", {}), "savent": []}
    e["cours"].append(x)
    if i["sorte"] == "arme":
        s["armes"]["programmes"][f"{o}|{i['ref']}"] = {"fin": m["mois"] + round(W.REGIMES[i["ref"]][2] * r.uniform(0.5, 1.2)), "connu": False, "entorse": x["id"]}
    return x


def _songer(s, m, r, o, monde=None):
    """Quelqu'un, dans cette maison, pense à une seule chose défendue, et la fait ou non."""
    e = etat(s)
    if len(e["cours"]) >= AU_PLUS or sum(x["qui"] == o for x in e["cours"]) >= 2:
        return None
    liste = [i for i in interdits(s, m, o, monde) if not enfreint(s, o, i["sorte"], i["ref"])]
    if not liste:
        return None
    sorte = r.choice(sorted({k["sorte"] for k in liste}))      # d'abord le genre d'interdit : trois familles d'armes ne pèsent pas trois fois
    liste = [k for k in liste if k["sorte"] == sorte]
    i = r.choices(liste, [max(1, k["tentation"] - 20) for k in liste])[0]
    voie = ose(s, m, o, i["ethique"], i["tentation"] + 0.15 * A.pression(s, m, o), min(100, 25 + 500 * i["vu"]), r)
    return commencer(s, m, r, o, i, voie) if voie else None


# --- Qui le sait, et ce qu'il en fait --------------------------------------------------------------
def _entente(s, x, y):
    return 100 if x == y else s["ententes"].get(H.paire(x, y), 0)


def _brouiller(s, x, y, combien):
    if x != y and H.paire(x, y) in s["ententes"]:
        s["ententes"][H.paire(x, y)] = max(-100, s["ententes"][H.paire(x, y)] - combien)


def _finir(s, x):
    e = etat(s)
    e["cours"] = [y for y in e["cours"] if y["id"] != x["id"]]
    if x["sorte"] == "arme":
        p = s["armes"]["programmes"].get(cle := f"{x['qui']}|{x['ref']}")
        if p and p.get("entorse") == x["id"]:
            del s["armes"]["programmes"][cle]


def _chefs(s, m, r, x):
    """Ceux qui dirigent découvrent ce qui se fait dans leur dos. Ils couvrent, arrêtent en silence, ou l'annoncent eux-mêmes."""
    o, e = x["qui"], s["orgs"][x["qui"]]
    conduite = A.conduite(s, m, o)
    if r.random() < 0.25 + max(0, -conduite["verite"]) / 200 + 0.2 * (x["gain"] >= 0.5):
        x["voie"] = "couvert"
        return None
    e["cohesion"] = max(0, e["cohesion"] - 6)
    if r.random() < max(0, conduite["verite"]) / 120 + e["franchise"] / 400:
        return reveler(s, m, o, x["sorte"], x["ref"], o)
    if x["sorte"] == "arme":
        W.rendre(s, m, o, x["ref"])
    _finir(s, x)
    return None


def _apprendre(s, m, r, x):
    """Une autre maison l'apprend : celle qui interdit, celles dont c'est le métier, celles qui en veulent au fautif."""
    autres = [o for o in sorted(s["orgs"]) if o != x["qui"] and o not in x["savent"]]
    poids = [1 + 8 * (o == x["par"]) + 3 * (org(s, o).genre in ("media", "reseau", "onu", "etat")) + max(0, -_entente(s, o, x["qui"])) / 25 for o in autres]
    if autres:
        x["savent"].append(r.choices(autres, poids)[0])


def _parler(s, m, r, x):
    """Chacun de ceux qui savent se tait, se fait payer, ou parle. Rend le fait, ou None."""
    for o in [o for o in x["savent"] if o in s["orgs"]]:
        lien = _entente(s, o, x["qui"])
        if lien >= FAVEUR:
            continue            # il ferme les yeux, même si la loi est la sienne
        if org(s, o).genre == "reseau":
            du = min(1, B.bourse(s, x["qui"]))
            B.bourse(s, x["qui"], -du)
            B.bourse(s, o, du)
            continue
        if r.random() < 0.04 + 0.1 * (o == x["par"]) + 0.06 * (org(s, o).genre == "media") + max(0, -lien) / 600:
            return reveler(s, m, x["qui"], x["sorte"], x["ref"], o)
    return None


def reveler(s, m, o, sorte, ref, par=None):
    """Le secret tombe. Rend le fait, ou None s'il n'y avait rien à révéler. par : qui le dit ; le fautif lui-même, s'il s'accuse."""
    x = enfreint(s, o, sorte, ref)
    if not x:
        return None
    aveu, dos, loi = par == o, x["voie"] == "dos", x["par"]
    if sorte == "arme" and W.titre(s, o, ref):
        W.titre(s, o, ref)["secret"] = False
        W._quitter(s, o, ref)
        W._inquieter(s, m, o, ref, 0.5 if dos else 1)
        W.titre(s, o, ref).pop("entorse", None)
    _finir(s, x)
    etat(s)["sues"].append({**x, "sue": m["mois"]})
    savait = loi in x["savent"] and loi in s["orgs"] and loi not in (o, par)
    e, nom = s["orgs"][o], org(s, o).nom
    acte, plusieurs = dire(s, sorte, ref), bool(A.verbe(s, o, "", "s"))
    cache = f", dans le dos de {'leur' if plusieurs else 'sa'} direction" if dos else ""
    if aveu:
        debut = f"{nom} {'reconnaissent' if plusieurs else 'reconnaît'} une entorse commise chez {'eux' if plusieurs else 'soi'}{cache} : {acte}"
    elif par in s["orgs"]:
        debut = f"{org(s, par).nom} {A.verbe(s, par, 'révèle', 'révèlent')} ce {que(nom)} {'faisaient' if plusieurs else 'faisait'} malgré l'interdit{cache} : {acte}"
    else:
        debut = f"on apprend ce {que(nom)} {'faisaient' if plusieurs else 'faisait'} malgré l'interdit{cache} : {acte}"
    if loi == o:
        debut += f" ; la règle était pourtant la {'leur' if plusieurs else 'sienne'}"
    elif savait:
        debut += f" ; {org(s, loi).nom} le {A.verbe(s, loi, 'savait', 'savaient')}, et n'en {A.verbe(s, loi, 'disait', 'disaient')} rien"
    n = B.fait(s, m, "entorse", x["ou"], debut, qui=o, **({"contre": par} if par in s["orgs"] and par != o else {}))
    fort = 0.3 if dos else 1.0          # on pardonne plus vite à une maison trompée qu'à des chefs qui savaient
    fort *= (1.4 if loi == o else 1) * (0.5 if aveu else 1)
    e["franchise"], e["opinion"] = max(5, e["franchise"] - 12 * fort), max(0, e["opinion"] - 10 * fort)
    if dos:
        e["cohesion"] = max(0, e["cohesion"] - 8)
    if loi in s["orgs"]:
        _brouiller(s, o, loi, round(18 * fort))
        fa, fb = FACTION.get(org(s, o).lieu), FACTION.get(org(s, loi).lieu)
        if fa and fb and fa != fb and not dos:
            H.modifier(m, H.paire(fa, fb), 3, n["id"])
    if savait:
        y = s["orgs"][loi]
        y["franchise"], y["opinion"] = max(5, y["franchise"] - 6), max(0, y["opinion"] - 5)
    if sorte == "technique" and loi == o and not dos:   # une loi que ses auteurs ne suivent pas ne tient plus
        l, t = _couper(ref)
        s["interdits"].get(l, {}).pop(t, None)
    return n


def avancer(s, m, monde=None):
    """Un mois. Son propre hasard : aucun autre tirage du monde n'en dépend."""
    r, e = Random(f"entorses|{s['graine']}|{m['mois']}"), etat(s)
    e["sues"] = [x for x in e["sues"] if m["mois"] - x["sue"] < MEMOIRE]
    for x in list(e["cours"]):
        o = x["qui"]
        t = W.titre(s, o, x["ref"]) if x["sorte"] == "arme" else None
        if o not in s["orgs"] or not en_vigueur(s, m, x["sorte"], x["ref"]):
            _finir(s, x)        # plus personne pour la commettre, ou plus rien d'interdit
            continue
        if x["sorte"] == "arme" and (t and not t["secret"] or not t and f"{o}|{x['ref']}" not in s["armes"]["programmes"]):
            _finir(s, x)        # l'arsenal a déjà dit ce secret, ou l'arme n'est plus là
            continue
        if x["gain"]:
            B.bourse(s, o, x["gain"])
        for k, v in x["effet"].items():
            p = s["peuples"][x["ou"]]
            p[k] = round(A.borne(p[k] + v, 0, 100), 2)
        if x["voie"] == "dos" and r.random() < 0.03 + s["orgs"][o]["cohesion"] / 2500:
            _chefs(s, m, r, x)
        if not enfreint(s, o, x["sorte"], x["ref"]):
            continue
        if r.random() < x["vu"]:
            _apprendre(s, m, r, x)
        if _parler(s, m, r, x):
            continue
        if x["fin"] is not None and m["mois"] >= x["fin"]:
            _finir(s, x)        # personne ne l'a jamais su
    for _ in range(ESSAIS):
        _songer(s, m, r, r.choice(sorted(s["orgs"])), monde)


# --- Ce que l'on propose à un vaisseau -------------------------------------------------------------
def pour_un_vaisseau(s, m):
    """[(sorte, ref, acte)] : ce que l'on pourrait demander à un équipage de faire malgré la loi."""
    r = [("embargo", f, dire(s, "embargo", f)) for f in m["embargos"]]
    r += [("technique", f"{l}|{t}", f"livrer {OU[l]} de quoi se servir d'une technique interdite, {_minuscule(TECHNOS[t].nom)}") for l, siens in s["interdits"].items() for t in siens]
    r += [("arme", g, f"convoyer des {x[0]} sans les déclarer") for g, x in W.REGIMES.items() if en_vigueur(s, m, "arme", g)]
    return sorted(r)


# --- Lire -----------------------------------------------------------------------------------------
def ecran(s, m, lieu=None):
    """Ce qui est défendu, et les entorses que tout le monde connaît. Les autres se cherchent par le renseignement."""
    lieux = [lieu] if lieu else [l for l in OU if l != "Confins"]
    lignes = ["Un interdit n'arrête personne. Il se paie quand cela se sait."]
    for l in lieux:
        maitre = DO.maitre(s, l)
        siens = [dire(s, "technique", f"{l}|{t}") for t in s["interdits"].get(l, {})]
        siens += [LIGNES[k][0] for k in LIGNES if DO.niveau(s, maitre, k[0]) == k[1]] + [MESURES[p][0] for p in s["orgs"][maitre].get("politiques", ()) if p in MESURES]
        if l in SI.etat(s)["interdit"]:
            siens.append(dire(s, "vol", l))
        lignes.append(f"{H.maj(OU[l])}, {org(s, maitre).nom} {A.verbe(s, maitre, 'défend', 'défendent')} de :" if siens else f"{H.maj(OU[l])}, rien de tout cela n'est défendu.")
        lignes += [f"  {x}" for x in siens]
    if not lieu:
        partout = [dire(s, "arme", g) for g in W.REGIMES if en_vigueur(s, m, "arme", g)] + [dire(s, "embargo", f) for f in m["embargos"]] + ([dire(s, "vol", SI.ENTRE)] if SI.ENTRE in SI.etat(s)["interdit"] else [])
        lignes += ["Entre les mondes, il est défendu de :", *(f"  {x}" for x in partout)] if partout else []
    sues = [x for x in etat(s)["sues"] if x["qui"] in s["orgs"] and x["ou"] in lieux]
    lignes.append("Entorses connues :" if sues else "Aucune entorse connue ces trois dernières années. Cela ne veut pas dire qu'il n'y en a pas.")
    lignes += [f"  {H.date(x['sue'])}, {org(s, x['qui']).nom} : {dire(s, x['sorte'], x['ref'])}, {VOIES[x['voie']]}." for x in reversed(sues)]
    return "\n".join(lignes)
