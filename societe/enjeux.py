"""Ce qui compte en ce moment, et ce qui arrive si personne ne s'en occupe.

evenements.py dit tout ce qui se passe. Ici, on en tire les grands sujets de l'heure, un par région : la guerre qui vient, ce qui
manque, ce que l'on ne sait plus croire. Un sujet grandit tant qu'il est nourri, puis on l'oublie. Chaque organisme a ses soucis,
qui viennent de son métier et de ses valeurs : c'est lui qui cherchera un vaisseau, même pour une affaire qui se passe loin de chez lui.

Les situations les plus graves ont une échéance. Passé ce mois, un autre vaisseau s'en est chargé, ou personne n'est venu : le monde
s'en souvient dans les deux cas. Les missions du port en découlent (chantier/demandes.py).
"""

import base64
import json
import zlib
from math import log2
from random import Random

from chantier import histoire as H

from . import evenements as V
from . import habitats as B
from .catalogue import OU, org

# Sujet : (son nom, évènements qui le nourrissent, genres qui s'en soucient, valeur qui y rend sensible, sens de cette valeur)
SUJETS = {
    "guerre": ("la guerre", "tension pirates programme_arme essai proliferation vol_arme titre_arme demantelement frappe raid garde cache", "onu etat cite", "vie", 1),
    "verite": ("ce que l'on peut croire", "versions revelation accusation ecart silence mirage piratage scandale entorse", "media laboratoire onu ong", "verite", 1),
    "liberte": ("ceux qui ne sont pas libres", "servitude traite_humaine revolte_serfs affranchissement purge", "ong syndicat reseau", "liberte", 1),
    "ordre": ("la colère", "colere emeute soulevement agitation independance greve attentat", "etat cite parti onu", "liberte", -1),
    "vivres": ("ce qui manque", "penurie faim embargo accaparement surplus panique", "corporation syndicat ong", "partage", 1),
    "sante": ("ceux qui souffrent", "epidemie detresse usure catastrophe accident refugies exode abandon", "ong onu laboratoire", "vie", 1),
    "pouvoir": ("qui gouverne", "election majorite chute traite traite_armes traite_rompu renversement saisie opposition loi mesure abrogation interdiction deuil", "parti etat cite media", "verite", -1),
    "argent": ("l'argent", "krach fin rachat dette", "banque corporation", "partage", -1),
    "savoir": ("ce que l'on découvre", "querelle fuite_cerveaux apprentissage", "laboratoire corporation culte", "temps", 1),
    "essor": ("ce que l'on bâtit", "chantier germe fondation gisement epuisement communaute renouveau reemploi", "corporation etat syndicat", "essor", 1),
}
SUJET = {t: k for k, x in SUJETS.items() for t in x[1].split()}
INERTIE = 0.6      # ce qu'un sujet garde d'un mois sur l'autre
OUBLI = 8          # force au-dessous de laquelle on n'en parle plus
SUIVIES = 14       # situations dont on attend l'issue en même temps
AUTRES = 0.38      # chance qu'un autre vaisseau s'en charge à temps
GENS = ("guerre", "liberte", "ordre", "vivres", "sante")  # ce que l'on se reproche de n'avoir pas empêché
GRAVE = 55         # à partir de là, on parle de ceux qui ne sont pas venus
ENCODAGE_OCCURRENCES = "json-zlib-base64-1"


def compacter(s):
    """Image de sauvegarde. Le moteur garde ses dictionnaires et leurs références."""
    enjeux = s["enjeux"]
    if "occurrences" not in enjeux:
        return s
    occurrences = {cle: enjeux[cle] for cle in ("occurrences", "historique_occurrences") if cle in enjeux}
    donnees = json.dumps(occurrences, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    copie = {cle: valeur for cle, valeur in enjeux.items() if cle not in occurrences}
    copie["occurrences"] = {"encodage": ENCODAGE_OCCURRENCES,
                            "donnees": base64.b64encode(zlib.compress(donnees)).decode("ascii")}
    return {**s, "enjeux": copie}


def decompacter(s):
    """Restaure le bloc sur une copie de sauvegarde ou accepte les dictionnaires historiques."""
    enjeux = s["enjeux"]
    bloc = enjeux.get("occurrences", {})
    if not isinstance(bloc, dict):
        raise ValueError("Le registre d’occurrences de cette sauvegarde est illisible.")
    if "encodage" not in bloc:
        return
    try:
        if bloc["encodage"] != ENCODAGE_OCCURRENCES:
            raise ValueError("encodage inconnu")
        zip_ = zlib.decompressobj()
        donnees = zip_.decompress(base64.b64decode(bloc["donnees"], validate=True))
        if not zip_.eof or zip_.unused_data:
            raise ValueError("bloc incomplet ou suivi de données")
        occurrences = json.loads(donnees)
        if (not isinstance(occurrences, dict) or not isinstance(occurrences.get("occurrences"), dict)
                or set(occurrences) - {"occurrences", "historique_occurrences"}
                or not isinstance(occurrences.get("historique_occurrences", {}), dict)
                or "historique_occurrences" in enjeux):
            raise ValueError("registre invalide")
    except (KeyError, TypeError, ValueError, zlib.error) as erreur:
        raise ValueError("Le registre d’occurrences de cette sauvegarde est illisible.") from erreur
    enjeux.update(occurrences)


def nouveau(s, m):
    s["enjeux"] = {"sujets": {}, "attendues": {}, "occurrences": {}}
    affaires = V.actualiser(s, m)
    cours = V.selectionner(s, m, affaires.values())
    _attendre(s, m, affaires.values())
    _mesurer(s, m, cours, 1)
    for x in s["enjeux"]["sujets"].values():
        x["avant"] = x["force"]


def _attendre(s, m, cours):
    x = s["enjeux"]["attendues"]
    # La première promotion ou l'expertise est datée par son ouverture, même si aucune
    # offre n'est affichée. À son terme, actualiser la rend caduque sans
    # tirer au sort l'intervention d'un vaisseau.
    autres = sum(not a.get("naturelle") for a in x.values())
    for e in sorted(cours, key=lambda e: (-e["gravite"], e["id"])):
        if e["id"] in x:
            continue
        if e["type"] in ("apprentissage", "reemploi"):
            x[e["id"]] = {"depuis": e["depuis"], "limite": e["fin"] - 1, "naturelle": True,
                          "occurrence": V.reference(s, e)}
        elif autres < SUIVIES:
            autres += 1
            x[e["id"]] = {"depuis": m["mois"], "limite": m["mois"] + 2 + (100 - e["gravite"]) // 25,
                          "occurrence": V.reference(s, e)}


def _reprendre_echeances(s, cours):
    x = s["enjeux"]["attendues"]
    for cle, a in list(x.items()):
        if cle not in cours:
            del x[cle]
            continue
        ref = V.reference(s, cours[cle])
        if "occurrence" not in a and s["regles"].get(cle, -1) < a["depuis"]:
            a["occurrence"] = ref
        if a.get("occurrence") != ref:
            del x[cle]


def reprendre(s, m):
    """Rattache les échéances anciennes encore valables à l'état sauvegardé."""
    if "occurrences" not in s["enjeux"]:
        _reprendre_echeances(s, V.actualiser(s, m))


def _cle(e):
    return f"{SUJET[e['type']]}|{e['lieu']}"


def _mesurer(s, m, evenements, part=1 - INERTIE):
    bruts, x = {}, s["enjeux"]["sujets"]
    for e in evenements:
        bruts.setdefault(_cle(e), []).append(e["gravite"])
    for cle in sorted({*bruts, *x}):
        n = bruts.get(cle)
        brut = min(100, max(n) + 5 * log2(len(n))) if n else 0
        y = x.setdefault(cle, {"force": 0.0, "avant": 0.0, "depuis": m["mois"]})
        y["avant"], y["force"] = y["force"], round((1 - part) * y["force"] + part * brut, 1)
        if y["force"] < OUBLI and not n:
            del x[cle]


def avancer(s, m):
    """Le mois passe : les sujets montent ou retombent, et les échéances tombent."""
    r, x = Random(f"enjeux|{s['graine']}|{m['mois']}"), s["enjeux"]
    cours = V.actualiser(s, m)
    _reprendre_echeances(s, cours)
    dues = [i for i, a in x["attendues"].items() if not a.get("naturelle") and m["mois"] > a["limite"]]
    for i in dues:
        _echeance(s, m, r, cours[i])
    if dues:
        cours = V.actualiser(s, m)
        _reprendre_echeances(s, cours)
    _attendre(s, m, cours.values())
    _mesurer(s, m, V.selectionner(s, m, cours.values()))


def _echeance(s, m, r, e):
    besoin, venu = r.choice(e["besoins"]), r.random() < AUTRES
    ref = V.reference(s, e)
    issue = V.resoudre(s, m, e["id"], besoin, venu, a_echeance=True)
    if issue and e["gravite"] >= GRAVE and SUJET[e["type"]] in GENS:
        texte = suite(e["texte"])
        fait = B.fait(s, m, "reponse" if venu else "abandonnes", e["lieu"], f"un vaisseau a répondu à temps : {texte}" if venu else f"personne n'est venu à temps : {texte}", habitat=e["habitat"], occurrence=ref)
        V.rattacher_fait_d_effet(s, ref, fait["id"])


def suite(texte):
    """La même phrase, après deux points."""
    texte = texte.rstrip(".")
    return texte[0].lower() + texte[1:] if texte.startswith(("Le ", "La ", "Les ", "L'", "Un ", "Une ", "Des ", "À ", "On ", "Sur ", "Dans ", "Pénurie ", "Entre ")) else texte


# --- Lire --------------------------------------------------------------------------------
def souci(s, o, sujet):
    """De -60 à 90 : combien ce sujet occupe cet organisme."""
    _, _, genres, valeur, sens = SUJETS[sujet]
    return 35 * (org(s, o).genre in genres.split()) + sens * s["orgs"][o]["culture"][valeur] / 2


def force(s, e):
    """Le poids d'un évènement dans l'esprit des gens : sa gravité, et celle du sujet dont il fait partie."""
    return 0.6 * e["gravite"] + 0.4 * s.get("enjeux", {}).get("sujets", {}).get(_cle(e), {}).get("force", 0)


def limite(s, e):
    """Le dernier mois où un vaisseau peut encore changer quelque chose."""
    a = s.get("enjeux", {}).get("attendues", {}).get(e["id"])
    ref = V.reference(s, e)
    return a["limite"] if a and a.get("occurrence", ref) == ref else e["fin"]


def principaux(s, m, lieu=None, combien=8):
    """[{sujet, lieu, nom, force, monte, depuis, pire, evenements, concernes}], du plus fort au moins fort."""
    par = {}
    for e in V.en_cours(s, m, lieu):
        par.setdefault(_cle(e), []).append(e)
    r = []
    for cle, x in s["enjeux"]["sujets"].items():
        sujet, l = cle.split("|")
        if cle in par:
            la = sorted(s["orgs"], key=lambda o: (-souci(s, o, sujet) - s["orgs"][o]["influence"] / 5 - 30 * (org(s, o).lieu == l), o))[:3]
            r.append({"sujet": sujet, "lieu": l, "nom": SUJETS[sujet][0], "force": x["force"], "monte": x["force"] - x["avant"], "depuis": x["depuis"], "pire": par[cle][0], "evenements": len(par[cle]), "concernes": la})
    return sorted(r, key=lambda y: (-y["force"], y["sujet"], y["lieu"]))[:combien]


def ecran(s, m, lieu=None):
    """Ce dont on parle, et ce que l'on attend."""
    lignes = ["CE QUI COMPTE EN CE MOMENT. Force de 0 à 100."]
    for y in principaux(s, m, lieu):
        sens = "monte" if y["monte"] > 3 else "retombe" if y["monte"] < -3 else "dure"
        e = y["pire"]
        lignes.append(f"  {y['force']:3.0f}  {H.maj(y['nom'])}, {OU[y['lieu']]} : cela {sens}, depuis {H.date(y['depuis'])}.")
        lignes.append(f"       {e['texte'].rstrip('.')}. " + (f"On cherche un vaisseau jusqu'en {H.date(limite(s, e))}." if e["id"] in s["enjeux"]["attendues"] else ""))
        lignes.append(f"       Cela occupe {', '.join(org(s, o).nom for o in y['concernes'])}.")
    oublies = [n for n in m["faits"][-120:] if n["type"] == "abandonnes" and m["mois"] - n["mois"] <= 12 and lieu in (None, n.get("ou"))][-3:]
    return "\n".join(lignes + (["", "PERSONNE N'EST VENU"] + [f"  {H.date(n['mois'])} : {n['texte']}." for n in oublies] if oublies else []) + ["Les missions de ce port en découlent : missions."])


assert set(SUJET) == set(V.FAITS) | set(V.ETATS), set(SUJET) ^ (set(V.FAITS) | set(V.ETATS))
