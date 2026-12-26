"""Le chantier et les vaisseaux, tels que la page les montre à quai. Les règles restent dans chantier/."""

from functools import lru_cache

from chantier import commandement as COM
from chantier import contenu as C
from chantier import flotte as F
from chantier import pieces as PI
from chantier import vues as VU
from chantier.vaisseau import Interdit, case, de_tuile, recette

FAMILLES = {
    "Coque et ponts": ("coque", "cloison", "porte", "sas", "pont", "chassis"),
    "Vivre à bord": ("couchette", "dortoir", "cabine", "chambre_commandant", "cuisine", "sanitaires", "carre", "salle_repos", "alcove", "medical", "cuve_g", "recycleur", "reserve_oxygene", "reserve_eau", "recycleur_eau", "vestiaire", "soute", "serre"),
    "Commander et travailler": ("pilotage", "commandement", "transmissions", "archive", "atelier", "capteur", "automate", "navette", "hangar"),
    "Énergie et chaleur": ("reacteur", "reacteur_fission", "centrale", "batteries", "condensateurs", "coeur_antimatiere", "radiateur"),
    "Se défendre": ("poste_tir", "poste_drones", "magasin_munitions", "arme", "lance_missiles", "lance_leurres", "antimissile", "bouclier", "armurerie", "baie_intrusion"),
}
APPORTS = {"energie": "énergie {:+}", "energie_moteurs": "énergie des moteurs {:+}", "evacue": "évacue {} de chaleur", "chaleur": "chauffe de {}", "poussee": "poussée {} kN", "jet": "poussée {} kN", "lateral": "translation {} kN",
           "air": "air pour {}", "couchages": "{} couchages", "passagers": "{} passager", "rations": "{} rations", "nourrit": "nourrit {} personne", "hygiene": "hygiène pour {}", "reunit": "réunit {} personnes",
           "intimite": "intimité pour {}", "immersion": "{} places", "tonnes": "{} t d'ergols", "drones": "{} drones", "missiles": "{} missiles", "antimissiles": "{} antimissiles", "leurres": "{} leurres", "pilote": "commande {} tuiles", "eau": "{} L d'eau", "debit_eau": "recycle {} L d'eau par jour", "oxygene": "{} kg d'oxygène", "loisir": "détend {} personnes"}
BILAN = (("masse", "Masse", "t"), ("energie", "Énergie de reste", ""), ("froid", "Chaleur évacuée de reste", ""), ("g", "Accélération", "g"), ("air", "Air pour", "pers."), ("couchages", "Couchages", ""), ("autonomie", "Vivres", "jours"))
COINS = 400          # cases au plus d'un seul rectangle


def famille(type_):
    return next((nom for nom, types in FAMILLES.items() if type_ in types), "Moteurs et réservoirs" if C.TUILES[type_].get("carburant") or C.TUILES[type_]["lieu"] == "exterieur" else "Autres")


def _refus(c, type_, materiau):
    try:
        c._verifier_moyens(type_, materiau)
    except Interdit as e:
        return str(e)
    return None


def _palette(c):
    r = {}
    for k, t in C.TUILES.items():
        if not c.connue(k):
            continue
        matieres = []
        for m in t["materiaux"]:
            tonnes, composants = recette(k, m)
            manque = _refus(c, k, m)
            matieres.append({"cle": m, "nom": C.MATERIAUX[m]["nom"], "refus": manque, "prix": round(tonnes * c.prix(m) + composants * c.prix_composant()), "tonnes": tonnes, "heures": None if manque else round(c._heures(k, m), 1)})
        r.setdefault(famille(k), []).append({"cle": k, "nom": t["nom"], "fonction": PI.fiche(k).fonction, "fiche": PI.decrire(PI.fiche(k))[1:], "effet": ", ".join(x.format(t[g]) for g, x in APPORTS.items() if t.get(g)),
                                             "place": "contre la coque, dehors" if t["lieu"] == "exterieur" else "sol ou paroi" if t["couche"] == "structure" else "sur un pont", "matieres": matieres})
    return [{"nom": n, "tuiles": r[n]} for n in (*FAMILLES, "Moteurs et réservoirs", "Autres") if n in r]


def _bilan(c, v):
    b = v.bilan(c.charge(), c.personnes(c.mission_suivante()))
    return {"masse": b["masse"], "energie": b["energie_produite"] - b["energie_utilisee"] + b["energie_reglable"], "froid": b["evacuation"] - b["chaleur"], "g": round(b["acceleration"] / 9.81, 4), "air": b["air"], "couchages": b["couchages"], "autonomie": b["autonomie"]}


def _comparer(avant, apres):
    return [{"nom": nom, "unite": u, "avant": avant[k], "apres": apres[k], "mal": k in ("energie", "froid") and apres[k] < 0} for k, nom, u in BILAN]


def chantier(c, vue=None):
    """La palette, ce qui est commandé, et ce que cela change. vue : « thermique » ou « electrique », pour colorer le plan."""
    prevu, estime = c.prevu(), c.estimer() if c.travaux else None
    return {"refus": COM.droit(c, "chantier"), "niveau": C.LIEUX[c.lieu]["niveau"], "lieu": c.lieu, "palette": _palette(c), "cale": [prevu.largeur, prevu.hauteur], "etages": prevu.etages,
            "vue": vue and {"quoi": vue, **VU.vue(c, vue, prevu if c.travaux else None)},
            "travaux": [{"case": list(de_tuile(t)), "action": t["action"], "nom": C.TUILES[t["type"]]["nom"] if t.get("type") else "Blindage" if t["action"] == "blinder" else ""} for t in c.travaux if "x" in t],
            "nombre": len(c.travaux), "jours": estime, "bilan": _comparer(_bilan(c, c.vaisseau), _bilan(c, prevu)), "problemes": prevu.problemes(c.personnes(c.mission_suivante())) if c.travaux else [],
            "plaques": {"materiaux": {k: m["nom"] for k, m in C.MATERIAUX.items() if not m["techno"] or c.technos[m["techno"]] != C.INCONNU}, "mini": PI.MM[0], "maxi": PI.MM[1]},
            "stock": {C.MATERIAUX[k]["nom"]: round(n, 1) for k, n in c.stock.items() if n}}


def travailler(c, d):
    """poser, retirer (d'un coin à l'autre), defaire le dernier ordre, annuler tout. Renvoie ce qu'il faut dire."""
    faire = d["faire"]
    if faire in ("defaire", "annuler"):
        n = c.annuler(max(1, int(d.get("nombre", 1))) if faire == "defaire" else None)
        if not n:
            raise Interdit("Rien à annuler : ces travaux sont commencés.")
        return f"{n} tuile(s) décommandée(s)."
    (a, b, *haut), (x, y, *arrivee) = d["de"], d["vers"]
    z = haut[0] if haut else 0
    if any(isinstance(n, bool) or not isinstance(n, int) for n in (a, b, x, y, z)) or haut != arrivee:
        raise Interdit("Il faut une case.")
    p = c.prevu()
    if not all(0 <= i < p.largeur and 0 <= j < p.hauteur for i, j in ((a, b), (x, y))) or not 0 <= z < p.etages:
        raise Interdit(f"La cale d'ici ne va pas plus loin : {p.largeur} cases sur {p.hauteur}{f', {p.etages} étages' if p.etages > 1 else ''}.")
    cases = [case(i, j, z) for j in range(min(b, y), max(b, y) + 1) for i in range(min(a, x), max(a, x) + 1)]
    if len(cases) > COINS:
        raise Interdit(f"{COINS} cases au plus à la fois.")
    if faire == "retirer":
        cases = [k for k in cases if p.dessus(k)]
        if not cases:
            raise Interdit("Il n'y a rien ici.")
        avant = len(c.travaux)
        try:
            for k in cases:
                c.retirer(k)
        except Interdit:
            del c.travaux[avant:]
            raise
        return f"À démonter : {len(cases)} tuile(s)."
    if faire == "blinder":
        mm = d.get("mm", 50)
        if isinstance(mm, bool) or not isinstance(mm, int):
            raise Interdit("L'épaisseur se donne en millimètres.")
        r = c.blinder(PI.parois(p, cases), d.get("materiau", "acier"), mm)
        return f"Plaques de {mm} mm : {r['tuiles']} paroi(s), {r['tonnes']} t, {r['cout']} crédits, {round(r['heures'])} heures de travail." if mm else f"Plaques à démonter : {r['tuiles']} paroi(s)."
    if faire != "poser":
        raise Interdit("Demande inconnue.")
    t = C.TUILES.get(d["tuile"]) or {}
    memes = {k for k in cases if (la := p.cases.get(k, {}).get(t.get("couche"))) and (la["type"], la["materiau"]) == (d["tuile"], d.get("materiau"))}
    r = c.poser(d["tuile"], [k for k in cases if k not in memes] or cases, d.get("materiau"))      # un rectangle peut repasser sur ce qui est déjà là
    return f"{C.TUILES[d['tuile']]['nom']} : {r['tuiles']} tuile(s), {r['cout']} crédits, {round(r['heures'])} heures de travail."


# --- Les vaisseaux ---------------------------------------------------------------------------
@lru_cache(64)
def _allure(k):
    return F.composer(k).bilan(personnes=F.fiche(k)["equipage"])


def _modele(c, k):
    m, (n, monnaie), b = F.fiche(k), F.prix(c, k), _allure(k)
    return {"cle": k, "nom": F.nom(k), "texte": m["texte"], "equipage": m["equipage"], "prix": n, "monnaie": monnaie, "manque": F.obstacles(c, k), "masse": round(b["masse"]), "vivres": b["autonomie"], "g": round(b["acceleration"] / 9.81, 4)}


def flotte(c):
    return {"actuel": F.nom(c.modele), "attribue": c.propriete == "attribue", "vole": c.modele.endswith(":vole"),
            "quais": [{"cle": q["modele"], "nom": F.nom(q["modele"]), "lieu": q["lieu"], "ici": q["lieu"] == c.lieu, "abimees": F.abime(q), "attribue": q["propriete"] == "attribue"} for q in c.quais],
            "offres": [_modele(c, k) for k in F.connus(c)], "occasions": [_modele(c, k) for k in F.occasions(c)]}


def apercu(c, modele):
    """Le plan d'un vaisseau dont on parle, ou qui attend à quai."""
    q = next((q for q in c.quais if q["modele"] == modele), None)
    if q:
        return q["vaisseau"]
    if modele not in (*F.connus(c), *F.occasions(c)):
        raise Interdit("Personne ne vous parle de ce vaisseau.")
    return F.composer(modele).exporter()
