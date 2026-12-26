"""Ce que chacun trouve juste ou injuste à bord, et ce que l'envie fait faire.

On compare sa part à celle des autres : la nourriture, le travail, la couche, le poste, le lieu où l'on vit, la compagnie
et les chefs. L'envie monte lentement. Haute, elle entame la confiance ; avec la faim, elle fait voler ; puis elle fait
se battre. Le caractère décide du reste. Les officiers jugent leur sort comme les autres.
"""
from . import besoins as B
from . import infirmerie as INF
from . import personnes as PE
from . import repas as RP
from . import vie as V
from . import vivres as VI
from .contenu import MATELOT, OFFICIER, SOUS_OFFICIER, TUILES
from .histoire import tirage
from .vaisseau import Interdit

SUJETS = {"nourriture": (0.30, "ne mange pas à sa faim"), "travail": (0.14, "travaille plus que les autres"), "couche": (0.10, "dort moins bien que les autres"),
          "poste": (0.12, "voit sa place tenue par moins capable"), "lieu": (0.10, "supporte mal l'endroit"), "compagnie": (0.10, "supporte mal son entourage"),
          "chefs": (0.14, "se plaint de ses chefs")}
LITS = {"chambre_commandant": 0, "cabine": 0, "alcove": 10, "couchette": 25, "dortoir": 60}
RANGS = {OFFICIER: 0, SOUS_OFFICIER: 1, MATELOT: 2}
SANS_LIT = 100
COUCHES = {"grade": "selon le grade", "tour": "à tour de rôle"}
VOLER, SE_BATTRE = 35, 55        # envie à partir de laquelle cela s'entend, puis se voit


def _lire(c):
    return c.vie.get("equite") or {}


def _etat(c):
    return c.vie.setdefault("equite", {"envies": {}, "heures": {}})


def envie(c, nom):
    return _lire(c).get("envies", {}).get(nom, 0.0)


def solitude(c, nom):
    """De 0 (cherche les autres) à 100 (se suffit). On naît ainsi."""
    return tirage(c.graine, "solitude", nom) % 101


def regler_couches(c, regle):
    if regle not in COUCHES:
        raise Interdit("Les couches se donnent selon le grade, ou à tour de rôle.")
    _etat(c)["couches"] = regle


def regle(c):
    return _lire(c).get("couches", "grade")


def couches(c):
    """{nom: type de lit}, les meilleurs d'abord."""
    lits = sorted((LITS.get(t["type"], 40), t["type"]) for _, t in c.vaisseau.tuiles() for _ in range(int(TUILES[t["type"]].get("couchages", 0))))
    noms = sorted(c.equipage)
    if _lire(c).get("couches", "grade") == "tour" and noms:
        k = c.jour // 7 % len(noms)
        noms = noms[k:] + noms[:k]
    else:
        noms.sort(key=lambda n: (RANGS.get(c.equipage[n]["grade"], 1), n))
    lits = lits[1:]              # le premier est au capitaine
    return {n: lits[i][1] if i < len(lits) else None for i, n in enumerate(noms)}


def compter_travail(c, nom, heures):
    h = _etat(c)["heures"]
    h[nom] = h.get(nom, 0.0) + heures


def peines(c):
    """{nom: {sujet: 0 à 100}} : ce que chacun endure, vu de sa place."""
    from . import commandement as COM
    from . import relations as R
    noms = sorted(c.equipage)
    if not noms:
        return {}
    repas, heures, lits = c.vie.get("repas", {}), _lire(c).get("heures", {}), couches(c)
    gens, attributions = repas.get("gens", {}), repas.get("attributions", {})
    moyenne = sum(heures.get(n, 0) for n in noms) / len(noms)
    manques, domaines, r = B.manques(c), {d["cle"]: d for d in COM.domaines(c)}, {}
    tour = _lire(c).get("couches") == "tour"
    for n in noms:
        f = PE.de(c, n)
        dette = max(0, gens.get(n, {}).get("dette", 0) - RP.RESERVE)
        faim = min(100, 100 * dette / RP._besoin(c, n)) + (20 if attributions and n not in attributions else 0)
        if (depression(c, n) or {}).get("appetit") == "coupe" and not any(n in s.get("manques", ()) for s in repas.get("hier", {}).values()):
            faim = 0                 # on ne lui a rien refusé : l'appétit n'y est plus
        chef = c.postes.get(V.CHEFS.get(f["specialite"], ""))
        d = domaines.get(f["specialite"])
        autres = [R.lien(c, n, x) for x in noms if x != n]
        foule = manques.get(f["specialite"], {})
        seul, entente = solitude(c, n) / 100, sum(autres) / len(autres) if autres else 0
        r[n] = {
            "nourriture": min(100, faim),
            "travail": 0 if not moyenne else min(100, max(0, 150 * (heures.get(n, 0) / moyenne - 1))),
            "couche": (SANS_LIT if lits[n] is None else LITS.get(lits[n], 40)) * (0.6 if tour else 1),
            "poste": min(100, max(0, (f["competence"] - c.equipage[chef]["competence"]) / 4)) if chef in c.equipage and chef != n else 0,
            "lieu": max((x for k, x in foule.items() if k in ("eau", "hygiene", "repos")), default=0),
            "compagnie": min(100, max(0, (1 - seul) * foule.get("compagnie", 0) + seul * foule.get("intimite", 0) - entente)),
            "chefs": 0 if not d or chef == n else min(100, max(0, (1000 - d["efficacite"]) / 3 - (R.lien(c, n, chef) if chef in c.equipage else 0))),
        }
    return r


def griefs(c, nom):
    """Ce qui pèse le plus à cette personne, en clair, du pire au moindre."""
    p = peines(c).get(nom, {})
    return [SUJETS[k][1] for k in sorted(p, key=lambda k: -p[k] * SUJETS[k][0]) if p[k] >= 40][:2]


def journee(c):
    """L'envie suit ce que l'on endure, et surtout ce que les autres n'endurent pas."""
    p, e = peines(c), _etat(c)
    e["heures"] = {n: h * 0.85 for n, h in e["heures"].items() if n in p}
    if not p:
        e["envies"] = {}
        return
    note = {n: sum(SUJETS[k][0] * x for k, x in q.items()) for n, q in p.items()}
    # Une faim franche pèse à elle seule : on n'a plus rien à comparer.
    note = {n: max(x, 0.8 * p[n]["nourriture"]) for n, x in note.items()}
    moyenne = sum(note.values()) / len(note)
    e["envies"] = {n: round(envie(c, n) + (min(100, x + 1.5 * max(0, x - moyenne)) - envie(c, n)) / 8, 2) for n, x in note.items()}
    if not c.mission:
        return
    for n in sorted(p):
        if n not in c.equipage:
            continue
        x, f, t = envie(c, n), PE.de(c, n), tirage(c.graine, "envie_du_jour", n, c.jour)
        if c.jour % 10 == 5 and x > 30:
            V._confiance(c, [n], -round((x - 30) / 5))
        if c.jour % 30 == 15 and "depression" not in f["sante"] and t // 10**9 % 100 < (note[n] - 25) * (0.5 + solitude(c, n) / 200):
            f["sante"].append("depression")     # personne ne le sait encore, pas même elle ou lui
            f["decouvert"] = [d for d in f["decouvert"] if d["sujet"] != "sante"]
        if INF.malade(c, n):
            continue
        if "irritabilite" in (depression(c, n) or {}).get("signes", ()) and c.jour % 7 == 3 and len(p) > 1:
            autre = [y for y in sorted(p) if y != n][t // 10**4 % (len(p) - 1)]
            V.lier(c, n, autre, -4, "veillee")
        if t % 1000 < chance_de_vol(c, n, p[n]):
            voler(c, n, p[n], t // 1000)
        elif x >= SE_BATTRE and t // 1000 % 1000 < (x - SE_BATTRE) + PE.somme(f, "ecart") / 4:
            _se_battre(c, n, p, t // 10**6)


# --- Voler ------------------------------------------------------------------------------------
def motifs(c, nom, peine=None):
    """{raison: 0 à 1}. Presque personne ne vole pour une seule raison."""
    from . import passes as PAS  # il a besoin de ce fichier
    f, peine = PE.de(c, nom), peine or peines(c).get(nom, {})
    traits, x = f["traits"], envie(c, nom)
    r = {
        "faim": max(peine.get("nourriture", 0) / 60, crainte(c)) + PAS.marque(c, nom, "faim", 0),     # qui a manqué garde des réserves
        "envie": (x - 20) / 50,
        "revolte": max(0, 450 - f["confiance"]) / 450 + 0.25 * ("indiscipline" in traits) + 0.15 * (f["idee"] == "libertaire"),
        "detresse": {"excessif": 0.7, "coupe": 0.3, "inchange": 0.3}.get((depression(c, nom) or {}).get("appetit"), 0) + 0.7 * ("dependance" in f["sante"]),
        "cupidite": 0.4 * ("avare" in traits) + 0.5 * ("felon" in traits) + 0.3 * ("deprave" in traits),
        "froideur": 0.8 * (tirage(c.graine, "froideur", nom) % 60 == 0),    # une personne sur soixante ne sent pas le tort qu'elle fait
    }
    frein = 0.3 * ("loyal" in traits) + 0.3 * ("discipline" in traits) + 0.2 * ("genereux" in traits)
    return {k: round(min(1.0, max(0.0, v - frein / 2)), 3) for k, v in r.items()}


def crainte(c):
    """De 0 à 1 : la peur de manquer. Le bord connaît le compte et la distance, et certains font des réserves."""
    if not c.mission or "objets" not in c.vie.get("quarts", {}):
        return 0.0
    besoin = VI.bouches(c) * max(1, c.mission["duree"] - c.mission["jours"])
    return min(1.0, max(0.0, 1 - VI.compte(c) / besoin)) if besoin else 0.0


def chance_de_vol(c, nom, peine=None):
    """Sur mille, pour aujourd'hui. Deux raisons qui s'ajoutent comptent bien plus qu'une seule."""
    m = [x for x in motifs(c, nom, peine).values() if x > 0]
    return sum(m) * (20 if sum(x >= 0.2 for x in m) > 1 else 4)


BUTINS = {  # raison dominante : (objet, au moins, étendue)
    "faim": ("rations", 1, 2), "envie": ("rations", 2, 3), "revolte": ("rations", 4, 5), "detresse": ("medicaments", 1, 2),
    "cupidite": ("composants", 1, 3), "froideur": ("rations", 3, 6)}


def voler(c, nom, peine=None, t=0):
    """Quelqu'un se sert. Le stock baisse toujours ; le bord ne l'apprend que si quelqu'un le voit."""
    m = motifs(c, nom, peine)
    raison = max(m, key=m.get)
    objet, mini, plage = BUTINS[raison]
    if raison == "detresse" and (depression(c, nom) or {}).get("appetit") == "excessif":
        objet = "rations"
    pris = VI.voler(c, nom, mini + t % plage, objet, raison) or objet != "rations" and VI.voler(c, nom, mini, "rations", raison)
    if not pris:
        return 0
    if raison == "revolte":          # le partage fait des complices, et calme leur envie
        for n in sorted(c.equipage):
            if n != nom and c.vie["liens"].get(V._cle(n, nom), 0) >= V.AMIS:
                _etat(c)["envies"][n] = max(0, envie(c, n) - 5)
    temoin, preuve = VI.temoin(c, nom, t // 10)
    if temoin:
        texte = f"{nom} {PE.MANQUEMENTS['vol']}"
        PE.manquements(c).append({"nom": nom, "sorte": "vol", "texte": texte, "jour": c.jour, "preuve": preuve})
        c.noter(f"{texte}. {temoin} l'a vu. À vous de voir : punir, ou laisser passer.")
    return pris


# --- La dépression n'a pas un seul visage -----------------------------------------------------
SIGNES = {"repli": 55, "lenteur": 50, "irritabilite": 35, "insomnie": 45}     # chances sur cent de présenter chacun
APPETITS = ((40, "coupe"), (62, "excessif"), (100, "inchange"))                # quatre sur dix, deux sur dix, et les autres mangent comme avant


def depression(c, nom):
    """{signes, appetit} propres à cette personne, ou None. Diagnostiquée ou non, elle ne coche jamais forcément toutes les cases."""
    if nom not in c.equipage or "depression" not in c.equipage[nom].get("sante", ()):
        return None
    n = tirage(c.graine, "appetit_depressif", nom) % 100
    return {"signes": sorted(k for k, x in SIGNES.items() if tirage(c.graine, "signe", k, nom) % 100 < x),
            "appetit": next(a for seuil, a in APPETITS if n < seuil)}


def appetit(c, nom, jour, creneau):
    """-1 : saute ce repas sans le dire. 1 : en veut une portion de plus. 0 : mange comme d'habitude. Les mauvais jours vont et viennent."""
    from . import psyche as PSY  # il a besoin de ce fichier
    d = depression(c, nom)
    if d is None or d["appetit"] == "inchange":
        return PSY.appetit(c, nom, jour, creneau)
    chance = 60 if tirage(c.graine, "mauvaise_passe", nom, jour // 7) % 3 else 15
    return 0 if tirage(c.graine, "appetit_du_jour", nom, jour, creneau) % 100 >= chance else -1 if d["appetit"] == "coupe" else 1


def noter(c, nom, sorte, preuve):
    texte = f"{nom} {PE.MANQUEMENTS[sorte]}"
    PE.manquements(c).append({"nom": nom, "sorte": sorte, "texte": texte, "jour": c.jour, "preuve": preuve})
    c.noter(texte + ". À vous de voir : punir, ou laisser passer.")


def _se_battre(c, nom, p, t):
    autres = [n for n in p if n != nom and not INF.malade(c, n)]
    if not autres:
        return
    vise = min(autres, key=lambda n: (envie(c, n) + c.vie["liens"].get(V._cle(nom, n), 0) / 2, n))   # le mieux loti, et le moins aimé
    V.lier(c, nom, vise, -20, "veillee")
    noter(c, nom, "bagarre", 100)
    if t % 3 == 0:
        INF.marquer(c, vise, 2)
        c.noter(f"{vise} garde la couchette deux jours.")


def confidence(c, nom):
    """Ce que quelqu'un dit de son sort, en tête à tête. On ne se plaint qu'à un capitaine en qui l'on croit."""
    if nom not in c.equipage:
        return ""
    x, dits = envie(c, nom), griefs(c, nom)
    if c.equipage[nom]["confiance"] < 350:
        return f"{nom} vous répond à peine."
    from . import passes as PAS  # il a besoin de ce fichier
    passe = PAS.se_raconter(c, nom)
    if not dits:
        return f"{nom} ne se plaint de rien." + passe
    return f"{nom} {' et '.join(dits)}." + (" La colère n'est pas loin." if x >= SE_BATTRE else " Cela lui reste en travers de la gorge." if x >= VOLER else "") + passe
