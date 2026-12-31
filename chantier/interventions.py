"""Ce qui change une pièce du bord : bidouillage, mise à jour douteuse, remplacement. Et le génie que l'on ne se connaissait pas.

Une technologie installée vaut pour toute la série (savoir.py). Ici, on touche à un seul exemplaire : ce qu'on lui fait
s'ajoute à son histoire (« modifs »), et disparaît avec lui. Les règles sont dans docs/pieces.md.
"""
from fiches.fiche import modification
from technologies.bord import Refus
from technologies.catalogue import TECHNOS, favorable

from . import contenu as C
from . import personnes as PE
from . import pieces as PI
from . import savoir as S
from .histoire import tirage
from .vaisseau import SEUIL_MARCHE, Interdit, dire

GENIES = 50                # une personne sur tant
ESSAIS = 3                 # bidouillages au plus sur une même pièce
PIEGEES = 45               # copies piégées, sur cent
ENTREE = 40                # chances sur mille, chaque jour de route, que quelqu'un passe par une porte ouverte
EXPOSE = 25                # ce qu'une porte ouverte retire à la résistance au piratage, en %
RATE = {"resistance": -25, "tenue": -25, "usure": 50}   # ce que laisse un bidouillage raté
RELEVE = 500               # l'état que le génie rend à une machine perdue
# Ce que l'on peut pousser au-delà de la fiche, dans l'ordre : (grandeur, gain, ce que l'on en dit).
POUSSER = (("poussee", 6, "la poussée"), ("jet", 6, "la poussée"), ("lateral", 10, "la poussée"), ("evacue", 8, "la chaleur évacuée"), ("air", 8, "l'air recyclé"),
           ("nourrit", 8, "les récoltes"), ("energie_moteurs", 6, "l'électricité produite"), ("energie", 6, "l'électricité produite"))
SOBRE = ("energie", -8, "la consommation")
FORCE = {"chaleur": 10, "usure": 25}                    # une machine poussée chauffe et s'use
# Ce qui, s'il n'en marche plus aucune, condamne le bord en route : (grandeur, ce que l'on voit).
VITAL = (("air", "Plus rien ne recycle l'air."), ("energie", "Plus rien ne fait de courant."), ("evacue", "Plus rien ne refroidit le bord."), ("poussee", "Plus aucun moteur ne répond."))
NOMS = {"poussee": "poussée", "jet": "poussée", "lateral": "poussée", "evacue": "chaleur évacuée", "nourrit": "récoltes", "energie_moteurs": "électricité", "energie": "électricité", "tonnes": "contenance",
        "tenue": "tenue aux surtensions", "resistance": "résistance", "ejection": "vitesse d'éjection", "duree": "durée de service", "allumage": "temps d'allumage", "heures": "travaux"}


# --- Bidouiller -----------------------------------------------------------------------------------
def _valeur(type_, champ):
    if champ == "poussee":
        return C.TUILES[type_].get("poussee") or C.TUILES[type_].get("jet", 0)
    return C.TUILES[type_].get(champ, 0)


def _effets(c, techno, type_):
    """Ce que cette technologie change à ce type de tuile, et à lui seul, dans le monde de cette partie."""
    return {k.partition(".")[2]: n for k, n in c.bord.arbre.technos[techno].vaisseau.items() if k.partition(".")[0] == type_ and "." in k and not k.endswith(".procede")}


def _bons(type_, effets):
    return sum(abs(n) for k, n in effets.items() if favorable(f"{type_}.{k}", n))


def _pousser(type_):
    """(effets, mots) : tirer un peu plus d'une machine que ce que dit sa fiche."""
    for champ, n, mots in POUSSER:
        if C.TUILES[type_].get(champ, 0) > 0:
            return {champ: n, **FORCE}, mots
    if C.TUILES[type_].get("energie", 0) < 0:
        champ, n, mots = SOBRE
        return {champ: n}, mots
    return None


def idee(c, tuile):
    """{effets, techno, mots} : ce que l'équipage peut tenter sur cette pièce. None s'il n'y a rien à en tirer.

    D'abord une technique comprise à bord et pas encore installée : on en obtient la moitié. Sinon, on force la machine.
    """
    type_, faits = tuile["type"], [m for m in tuile.get("modifs", ()) if m["voie"] == "bidouillage"]
    if C.TUILES[type_]["couche"] != "equipement" or len(faits) >= ESSAIS:
        return None
    deja = {m.get("techno") for m in faits}
    sues = [k for k in PI.fiche(type_).profite if c.technos[k] >= C.COMPRIS and k not in c.bord.installees and k not in deja and _bons(type_, _effets(c, k, type_))]
    if sues:
        k = max(sues, key=lambda x: (_bons(type_, _effets(c, x, type_)), x))
        return {"techno": k, "effets": {x: n / 2 if favorable(f"{type_}.{x}", n) else n for x, n in _effets(c, k, type_).items()}, "mots": TECHNOS[k].nom.lower()}
    x = _pousser(type_)
    return {"techno": None, "effets": x[0], "mots": x[1]} if x and not any(m["effets"] == x[0] for m in faits) else None


def _aptitude(c, nom, type_):
    metier = "informatique" if PI.fiche(type_).informatique else "propulsion" if C.TUILES[type_].keys() & {"poussee", "jet", "lateral", "energie_moteurs"} else "mecanique"
    p = c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    return (PE.aptitude(c, metier, nom) + p.get("technique", 0) / 1000) / 2


def chance(c, nom, tuile, projet):
    """Réussir, sur cent. Une pièce déjà touchée pardonne moins."""
    n = 25 + 65 * _aptitude(c, nom, tuile["type"]) - 12 * sum(m["voie"] == "bidouillage" for m in tuile.get("modifs", ()))
    return max(5, min(95, round(n - (5 * TECHNOS[projet["techno"]].palier if projet["techno"] else 0))))


def _avis(n):
    return "très bonnes" if n >= 80 else "bonnes" if n >= 60 else "moyennes" if n >= 40 else "faibles"


def refus(c, nom, quoi, case, *, composant=None):
    """Pourquoi on ne peut pas bidouiller ou inspecter ici, ou None."""
    t = c.vaisseau.cases.get(tuple(case), {}).get("equipement")
    if not t:
        return "Il n'y a pas de machine ici."
    if composant is not None and t.get("composant_id") != composant:
        return "La machine désignée par cet ordre a changé."
    if quoi == "inspecter":
        return None if PI.fiche(t["type"]).informatique else f"{C.TUILES[t['type']]['nom']} : aucun programme à inspecter."
    if _inspire(c, nom, tuple(case)):
        return None
    if t["etat"] < SEUIL_MARCHE:
        return f"{C.TUILES[t['type']]['nom']} : hors d'usage. Il faut d'abord la réparer."
    return None if idee(c, t) else f"{C.TUILES[t['type']]['nom']} : personne ne voit quoi en tirer de plus."


def annoncer(c, nom, case):
    """Ce que dit la personne avant de commencer."""
    t = c.vaisseau.cases[tuple(case)]["equipement"]
    if _inspire(c, nom, tuple(case)):
        return f"{nom} ne vous écoute déjà plus."
    p = idee(c, t)
    return f"{nom} va tenter sa chance sur {p['mots']}. Ses chances, à son avis : {_avis(chance(c, nom, t, p))}. Un échec fragiliserait la pièce."


def finir(c, nom, quoi, case):
    """Le travail est fait. Renvoie ce que l'on vous en dit."""
    t = c.vaisseau.cases.get(tuple(case), {}).get("equipement")
    if not t or refus(c, nom, quoi, case):
        return f"{nom} renonce : la pièce a changé entre-temps."
    if quoi == "inspecter":
        texte, certitude = _inspecter(c, nom, t)
        from . import temoignages as TEM
        TEM.constater_inspection(c, nom, case, t["type"], texte, certitude=certitude)
        return texte
    if _inspire(c, nom, tuple(case)):
        return _sauver(c, nom, tuple(case), t)
    projet, machine = idee(c, t), C.TUILES[t["type"]]["nom"]
    if tirage(c.graine, "bidouille", nom, dire(case), c.jour, len(t.get("modifs", ()))) % 100 < chance(c, nom, t, projet):
        c.vaisseau.retoucher(tuple(case), modification("bidouillage", projet["effets"], nom, c.jour, **({"techno": projet["techno"]} if projet["techno"] else {})))
        texte = f"{machine} : {nom} a réussi. {_dire_effets(t['type'], projet['effets'])}."
    else:
        t["etat"] = max(0, t["etat"] - 100 - tirage(c.graine, "rate", nom, dire(case), c.jour) % 101)
        c.vaisseau.retoucher(tuple(case), modification("bidouillage", RATE, nom, c.jour, rate=True))
        texte = f"{machine} : {nom} a échoué. La pièce est abîmée, et elle restera fragile jusqu'à son remplacement."
    _reporter(c)
    c.noter(texte)
    return texte


def _reporter(c):
    if getattr(c, "bord3d", None) is not None:
        from . import bord3d as B3
        B3.actualiser(c)


def _dire_effets(type_, effets):
    r = []
    for k, n in effets.items():
        nom = "consommation" if k == "energie" and C.TUILES[type_].get("energie", 0) < 0 else NOMS.get(k, k)
        r.append(f"{nom} {n:+.0f} %")
    return ", ".join(r)[:1].upper() + ", ".join(r)[1:]


# --- Les copies douteuses ---------------------------------------------------------------------------
def acheter_copie(c, techno):
    """Un logiciel sans licence, au quart du prix, sans grade ni question. Une fois sur deux ou presque, il ouvre une porte."""
    c._a_quai()
    if techno not in TECHNOS:
        raise Interdit(f"Technologie inconnue : {techno}.")
    prix = S.prix_licence(techno)
    if prix is None:
        raise Interdit("Seul un logiciel se copie.")
    if c.technos[techno]:
        raise Interdit("Vous l'avez déjà.")
    prix = max(25, prix // 4)
    if c.credits < prix:
        raise Interdit(f"Il faut {prix} crédits, vous en avez {c.credits}.")
    try:
        c.bord.acquerir(techno, c.lieu)
    except Refus as e:
        raise Interdit(str(e)) from None
    c.credits -= prix
    c.vie.setdefault("copies", {})[techno] = {"lieu": c.lieu, "jour": c.jour}
    c._actualiser()
    return f"{TECHNOS[techno].nom} : une copie, {prix} crédits, et pas de reçu. Personne ne dit d'où elle vient. Reste à l'installer."


def installee(c, techno):
    """La technologie vaut maintenant pour la série : le bricolage qui l'imitait n'ajoute plus rien. Une copie laisse sa trace dans une machine."""
    v = c.vaisseau
    for case in v.retouchees:
        for t in v.cases.get(case, {}).values():
            if t and t.get("modifs"):
                t["modifs"] = [m for m in t["modifs"] if m.get("techno") != techno or m["voie"] != "bidouillage"]
    copie = c.vie.get("copies", {}).pop(techno, None)
    if copie:
        cibles = [k for k in S.cibles(techno) if PI.fiche(k).informatique] or ["pilotage"]
        la = next((case for case, t in sorted(v.tuiles(), key=lambda x: (len(x[0]), x[0])) if t["type"] in cibles), None)
        if la:
            modif = modification("mise_a_jour", {}, "", c.jour, techno=techno, copie=copie["lieu"])
            v.retoucher(la, modif)
            from . import temoignages as TEM
            TEM.fait(c, "interventions", ",".join(map(str, la)), "copie_installee",
                     {"case": list(la), "type": v.dessus(la)["type"], "modification": modif})
    _reporter(c)


def ouverte(graine, m):
    """Vrai si cette mise à jour laisse entrer quelqu'un. L'histoire de la pièce n'en dit rien : il faut l'inspecter."""
    return bool(m.get("copie")) and not m.get("sain") and tirage(graine, "copie", m["techno"], m["jour"]) % 100 < PIEGEES


def portes(graine, tuiles):
    """Combien de portes ouvertes dans ces tuiles en marche."""
    return sum(ouverte(graine, m) for t in tuiles if t["etat"] >= SEUIL_MARCHE for m in t.get("modifs", ()))


def exposer(graine, tuiles, effets):
    """Les effets du bord en combat, portes ouvertes comprises."""
    n = min(2, portes(graine, tuiles))
    return {**effets, "piratage": effets.get("piratage", 0) - EXPOSE * n} if n else effets


def _inspecter(c, nom, t):
    copies, machine = [m for m in t.get("modifs", ()) if m.get("copie") and not m.get("sain")], C.TUILES[t["type"]]["nom"]
    if tirage(c.graine, "inspecte", nom, t["type"], c.jour) % 100 >= 30 + 70 * PE.aptitude(c, "informatique", nom):
        return f"{machine} : {nom} n'a rien trouvé, mais n'en jurerait pas.", 0.5
    trouvees = [m for m in copies if ouverte(c.graine, m)]
    for m in copies:
        m["sain"] = True
    if trouvees:
        texte = f"{machine} : {nom} a trouvé et fermé une porte, laissée par la copie achetée ici : {', '.join(sorted({m['copie'] for m in trouvees}))}."
        c.noter(texte)
        return texte, 1
    return f"{machine} : {nom} a tout relu. Le programme est sain.", 1


# --- Le génie à bord --------------------------------------------------------------------------------
def genie(c, nom):
    """Rare, et personne ne le sait : ni le dossier, ni la personne."""
    return tirage(c.graine, "genie", nom) % GENIES == 0


def perdus(c):
    """[(grandeur, mots, cases)] : ce qui condamne le bord, et les machines mortes qui le sauveraient. Seulement en route."""
    if not c.mission:
        return []
    r, machines = [], [(k, d["equipement"]) for k, d in c.vaisseau.cases.items() if d["equipement"]]
    for champ, mots in VITAL:
        siennes = [(k, t) for k, t in machines if _valeur(t["type"], champ) > 0]
        if siennes and all(t["etat"] < SEUIL_MARCHE for _, t in siennes):
            r.append((champ, mots, sorted(k for k, _ in siennes)))
    return r


def _inspire(c, nom, case):
    """La grandeur que cette personne peut sauver sur cette case, ou None."""
    if nom not in c.equipage or not genie(c, nom):
        return None
    t = c.vaisseau.cases.get(case, {}).get("equipement")
    if not t or any(m.get("genie") for m in t.get("modifs", ())):
        return None
    return next((champ for champ, _, cases in perdus(c) if case in cases), None)


def reveler(c):
    """[(texte, qui)] : quand tout est perdu, quelqu'un vient vous trouver. Une fois par situation."""
    if not c.mission:
        c.vie.pop("inspires", None)
        return []
    gens = [n for n in c.equipage if genie(c, n)]
    if not gens or not (situations := perdus(c)):
        return []
    from . import infirmerie as INF
    dits, r = c.vie.setdefault("inspires", []), []
    for champ, mots, cases in situations:
        qui = next((n for n in gens if not INF.malade(c, n) and any(_inspire(c, n, k) for k in cases)), None)
        if champ in dits or not qui:
            continue
        dits.append(champ)
        la = next(k for k in cases if _inspire(c, qui, k))
        r.append((f"{mots} {qui} vous attend, les mains déjà noires. « Laissez-moi essayer quelque chose. Personne ne le fait comme ça, mais je crois que ça peut marcher. » Pour accepter : bidouiller {dire(la)} {qui}.", qui))
    return r


def _sauver(c, nom, case, t):
    """Ce que personne d'autre n'aurait tenté. Un peu d'avance sur la technique connue, dans cette machine-là, et tant que cette personne est à bord."""
    champ, type_ = _inspire(c, nom, case), t["type"]
    champ = champ if C.TUILES[type_].get(champ) else "jet"
    avance = [k for k in PI.fiche(type_).profite if c.technos[k] < C.COMPRIS and _effets(c, k, type_).get(champ, 0) > 0]
    k = min(avance, key=lambda x: (TECHNOS[x].palier, x), default=None)
    effets = {x: n for x, n in _effets(c, k, type_).items() if favorable(f"{type_}.{x}", n)} if k else {champ: 10}
    t["etat"] = max(t["etat"], RELEVE)
    c.vaisseau.retoucher(case, modification("bidouillage", effets, nom, c.jour, genie=True, **({"techno": k} if k else {})))
    f = PE.de(c, nom)
    if not any(d["cle"] == "genie" for d in f["decouvert"]):
        f["decouvert"].append({"sujet": "talent", "cle": "genie", "texte": "Un génie, quand tout est perdu.", "par": "vous", "jour": c.jour})
    f["confiance"] = min(1000, f["confiance"] + 40)
    _reporter(c)
    texte = f"{C.TUILES[type_]['nom']} : elle repart. {nom} l'a remontée d'une façon qui n'est dans aucun manuel. {_dire_effets(type_, effets)}. Personne d'autre ne saura la régler."
    c.noter(texte)
    return texte


# --- Le temps qui passe -----------------------------------------------------------------------------
def journee(c):
    """Chaque jour : ce que l'absent réglait se dérègle, et ceux qui ont une porte s'en servent."""
    v, change = c.vaisseau, False
    for case in sorted(v.retouchees, key=lambda k: (len(k), k)):
        t = v.cases.get(case, {}).get("equipement")
        if not t or not t.get("modifs"):
            continue
        machine = C.TUILES[t["type"]]["nom"]
        partis = [m for m in t["modifs"] if m.get("genie") and m["par"] not in c.equipage]
        if partis:
            t["modifs"] = [m for m in t["modifs"] if m not in partis]
            c.noter(f"{machine} : plus personne ne sait régler ce que {partis[0]['par']} avait fait. On revient au montage d'origine.")
            change = True
        for m in t["modifs"]:
            if c.mission and ouverte(c.graine, m) and t["etat"] >= SEUIL_MARCHE and tirage(c.graine, "entree", dire(case), m["techno"], c.jour) % 1000 < ENTREE:
                t["etat"] = max(0, t["etat"] - 150)
                c.noter(f"{machine} s'arrête sans raison, force, puis repart, abîmée. Quelqu'un d'autre a la main sur ses programmes. Il faudrait l'inspecter.")
                change = True
    if change:
        _reporter(c)


# --- L'écran ----------------------------------------------------------------------------------------
VOIES = {"mise_a_jour": "mise à jour", "remplacement": "remplacement", "bidouillage": "bidouillage"}


def histoire(c, t):
    """Ce qui est arrivé à cette pièce, et ce que l'on pourrait encore en tirer."""
    r = []
    for m in t.get("modifs", ()):
        quoi = TECHNOS[m["techno"]].nom.lower() if m.get("techno") and not m.get("genie") else ""
        fin = "raté : la pièce est fragile" if m.get("rate") else _dire_effets(t["type"], m["effets"]).lower()
        r.append(f"Jour {m['jour']}, {VOIES[m['voie']]}" + (f" par {m['par']}" if m["par"] else "") + " : " + ", ".join(x for x in (
            quoi, fin, m.get("copie") and f"copie achetée ici : {m['copie']}" + (", relue et saine" if m.get("sain") else ", d'origine douteuse"), m.get("genie") and "un montage que personne d'autre ne comprend") if x) + ".")
    if C.TUILES[t["type"]]["couche"] == "equipement" and t["etat"] >= SEUIL_MARCHE and (p := idee(c, t)):
        r.append(f"À tenter, par bidouillage : {p['mots']} ({_dire_effets(t['type'], p['effets']).lower()}).")
    return r


AIDE = """PIÈCES    bidouiller X,Y,ÉTAGE [NOM]          tirer plus d'une machine ; un échec la fragilise
          inspecter X,Y,ÉTAGE [NOM]           relire ses programmes, et fermer ce qui est ouvert
          remplacer X,Y,ÉTAGE [MATÉRIAU]      à quai : une pièce neuve, sans l'histoire de l'ancienne
          copie NOM                           au port : un logiciel sans licence, au quart du prix, à vos risques"""


def commande(c, quoi, case, nom=""):
    """bidouiller ou inspecter, par la personne nommée ou par la plus capable. Un ordre si le bord vit minute par minute."""
    from . import infirmerie as INF
    from . import quarts as Q
    t = c.vaisseau.cases.get(case, {}).get("equipement")
    if nom:
        nom = c._personne(nom)
    else:
        valides = [n for n in c.equipage if not INF.malade(c, n)]
        if not valides:
            raise Interdit("Personne n'est en état de le faire.")
        nom = max(valides, key=lambda n: ((PE.aptitude(c, "informatique", n) if quoi == "inspecter" else _aptitude(c, n, t["type"])) if t else 0, n))
    if INF.malade(c, nom):
        raise Interdit(f"{nom} est blessé·e ou malade, et ne peut pas se lever.")
    if raison := refus(c, nom, quoi, case):
        raise Interdit(raison)
    mots = annoncer(c, nom, case) if quoi == "bidouiller" else f"{nom} va relire les programmes."
    if "quarts" in c.vie:
        Q.ordonner(c, nom, {"quoi": quoi, "case": list(case)})
        return mots
    return mots + "\n" + finir(c, nom, quoi, case)
