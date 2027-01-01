"""Commander : le grade et ce qu'il ouvre, les officiers, le vivier des ports, les punitions, et ce que l'ONU reprend.

Le capitaine peut tout ordonner lui-même. Un officier relaie l'ordre dans sa spécialité et le fait mieux exécuter ; un
sous-officier sous ses ordres, mieux encore ; un mauvais officier fait pire que pas d'officier. Seul le responsable du mess
se passe d'officier : il est là depuis le premier jour.
"""
from math import ceil, floor

from . import detours as DT
from . import allegeance as A
from . import contenu as C
from . import dossiers as D
from . import effectifs as EF
from . import infirmerie as INF
from . import histoire as H
from . import personnes as PE
from . import presence as PC
from . import psyche as PSY
from . import relations as R
from . import sante as SA
from . import service as SE
from . import vie as V
from . import vivres as VI
from .vaisseau import Interdit

try:
    from . import fautes as FA  # les fautes du capitaine, et qui les apprend
except ImportError:
    FA = None

SANS_OFFICIER = "intendance"   # le mess obéit directement au capitaine
PAR_OFFICIER = 10              # personnes à bord qu'il faut pour chaque officier


def titulaire_peut_agir(c):
    """Le titulaire actuel est à bord et apte à prendre une décision.

    Les droits d'accès, la position au poste et les délégations se vérifient
    séparément. La carrière historique par jours peut ne pas avoir de corps.
    """
    nom = c.capitaine["nom"]
    if nom in c.perso["absents"]:
        return False
    corps = SA.corps(c, nom)
    quarts = c.vie.get("quarts")
    if quarts is not None and (nom not in quarts["gens"] or corps is None):
        return False
    if corps is None:
        return True
    return not corps.get("hors_bord") and SA.signes(c, nom)["etat"] not in ("deces", "inconscient")


# --- Le grade, et ce qu'il permet ---------------------------------------------------------------
def nom_grade(echelon):
    return C.CARRIERE[echelon]["nom"]


def droit(c, quoi):
    """Raison du refus, ou None. quoi : « chantier », « vaisseau:MODÈLE » ou « poste:POSTE »."""
    genre, _, x = quoi.partition(":")
    if genre == "chantier":
        if c.onu and c.echelon < C.CHANTIER:
            return f"L'ONU n'ouvre son chantier spatial qu'à partir du grade de {nom_grade(C.CHANTIER).lower()}. D'ici là : réparer, aménager, ou changer de vaisseau."
        return None
    if genre == "vaisseau":
        from . import flotte as F
        return "; ".join(F.obstacles(c, x)) or None
    if genre != "poste" or x not in C.POSTES:
        raise Interdit("Droits : chantier, vaisseau:MODÈLE, poste:POSTE.")
    p = C.POSTES[x]
    if c.onu and c.echelon < p.get("echelon", 0):
        return f"{p['nom']} : l'ONU ouvre ce poste au grade de {nom_grade(p['echelon']).lower()}."
    if c.personnes() < p["effectif"]:
        return f"{p['nom']} : poste ouvert à partir de {p['effectif']} personnes à bord."
    pris = sum(not C.POSTES[k].get("libre") for k in c.postes if k != x)
    if not p.get("libre") and pris >= c.personnes() // PAR_OFFICIER:
        return f"{p['nom']} : il faut {PAR_OFFICIER} personnes à bord par officier, vous êtes {c.personnes()} pour {pris} officier(s)."
    return None


def grades(c):
    """Où en est la carrière : {echelon, grade, reputation, aupres, eclats, suivant, manque, debloque, tous}."""
    g, f = c.suivant(), A.servi(c)
    manque = []
    if g and c.onu and not c.echelon:
        manque = ["une première mission"]
    elif g:
        manque = [f"{max(0, g['influence'] - c.relations[f])} crédits relationnels ({f}), ou {max(1, g['eclats'] - c.eclats)} mission(s) d'éclat"]
    return {"echelon": c.echelon, "grade": c.grade["nom"], "reputation": c.relations[f], "aupres": f, "eclats": c.eclats, "suivant": g and g["nom"], "manque": manque,
            "debloque": debloque(c.echelon + 1) if g else [], "tous": [x["nom"] for x in C.CARRIERE]}


def debloque(echelon):
    """Ce que ce grade ouvre, en clair."""
    r = [f"poste : {p['nom'].lower()}" for p in C.POSTES.values() if p.get("echelon") == echelon]
    if echelon == C.CHANTIER:
        r.append("le chantier spatial")
    if echelon and C.CARRIERE[echelon]["rang"] > C.CARRIERE[echelon - 1]["rang"]:
        g = C.GRADES[C.CARRIERE[echelon]["rang"]]
        r += [f"jusqu'à {g['effectif']} personnes payées par l'ONU", "de nouveaux vaisseaux et de nouvelles missions"]
    return r


# --- Qui relaie les ordres --------------------------------------------------------------------
def _qualite(c, nom):
    """De 0 à 1, comme meneur : le métier, la gestion d'une équipe, la présence."""
    f = PE.de(c, nom)
    return 0.5 * f["competence"] / 1000 + 0.3 * f["competences"]["gestion_equipage"] / 1000 + 0.2 * f["charisme"] / 100


def _valide(c, nom):
    return nom in c.equipage and not INF.malade(c, nom)


def domaine(c, cle):
    """{cle, nom, officier, sous_officier, efficacite}. 1000 : un ordre direct du capitaine."""
    chef = c.postes.get(V.CHEFS[cle])
    officier = chef if chef and _valide(c, chef) else None
    sous = [n for n, f in c.equipage.items() if f["grade"] == C.SOUS_OFFICIER and f["specialite"] == cle and n != chef and _valide(c, n)]
    sous = max(sous, key=lambda n: (_qualite(c, n), n), default=None) if officier or cle == SANS_OFFICIER else None
    n = 1000
    if officier:
        n += 600 * (_qualite(c, officier) - 0.35) + 60 * R.equipe(c, officier, cle)
    if sous:
        n += 400 * (_qualite(c, sous) - 0.25) + 40 * R.equipe(c, sous, cle)
    if officier and VI.derange(c, cle):
        n -= 100
    return {"cle": cle, "nom": C.POSTES[V.CHEFS[cle]]["nom"], "officier": officier, "sous_officier": sous, "efficacite": round(max(700, min(1500, n)))}


def domaines(c):
    return [domaine(c, k) for k in V.CHEFS]


def efficacite(c, cle):
    """Facteur sur le travail d'un service."""
    return domaine(c, cle)["efficacite"] / 1000 if cle in V.CHEFS else 1.0


def ordre_par(c, cle):
    """Qui relaie vos ordres dans ce domaine, ou None : vous les donnez vous-même. Un relais malhabile ne vaut pas votre voix."""
    d = domaine(c, cle)
    return (d["officier"] or d["sous_officier"]) if d["efficacite"] >= 1000 else None


# --- Le vivier des ports ------------------------------------------------------------------------
def _candidat(c, i):
    n = H.tirage(c.graine, "vivier", c.lieu, c.jour - c.quai, i)
    s = C.SPECIALITES[(i + H.tirage(c.graine, "vivier", c.lieu, c.jour - c.quai)) % len(C.SPECIALITES)]
    j = n % (len(C.PRENOMS) * len(C.NOMS))
    nom = f"{C.PRENOMS[j % len(C.PRENOMS)]} {C.NOMS[j // len(C.PRENOMS)]}"
    competence = 300 + n // 1000 % 351 + 200 * (n // 10**7 % 6 == 0)
    fiche = {"specialite": s, "competence": competence, "technique": competence if s == "machines" else 100 + n // 10**4 % 251,
             "grade": C.SOUS_OFFICIER if competence >= C.COMPETENCE_SOUS_OFFICIER and n // 10**8 % 3 == 0 else C.MATELOT, "confiance": 500, **c._etat_civil(nom, 20, 22)}
    return nom, PE.de(c, nom, fiche)


def _viviers(c):
    """{id: (nom, fiche)} de ceux qui cherchent un bord ici, pendant cette escale."""
    pris = {c.capitaine["nom"], *c.equipage, *(a["nom"] for a in c.anciens), *c.perso["absents"]}
    r = {}
    for i in range(C.LIEUX[c.lieu]["niveau"] * C.RECRUES_PAR_NIVEAU[c.rang]):
        nom, fiche = _candidat(c, i)
        if i not in c.vie.get("engages", ()) and nom not in pris:
            pris.add(nom)
            r[i] = nom, fiche
    return r


def _prix(c, fiche):
    influence = (fiche["competence"] >= C.COMPETENCE_OFFICIER) + (fiche["competence"] >= 750) + PE.poids(fiche)
    gratuit = c.onu and c.personnes() < c.effectif()
    credits_ = 0 if gratuit else C.PRIX_RECRUE
    return {"influence": influence, "credits": credits_, "sans_influence": C.PRIX_RECRUE + 400 * influence}


def _peut_tenir(c, fiche, poste):
    p = C.POSTES[poste]
    return not p.get("libre") and p["specialite"] in (None, fiche["specialite"]) and fiche["competence"] >= C.COMPETENCE_OFFICIER and droit(c, f"poste:{poste}") is None and poste not in c.postes


def vivier(c):
    """Ce que l'on lit sur ceux qui cherchent un bord dans ce port : leurs formations, une appréciation, et rien d'autre."""
    if c.mission:
        return []
    return [{"id": i, "nom": nom, "age": c.age(f), "grade": f["grade"], "specialite": f["specialite"], "formations": D.formations(c, nom, f), "appreciation": PE.appreciation(f),
             "prix": _prix(c, f), "postes_possibles": [k for k in C.POSTES if _peut_tenir(c, f, k)]} for i, (nom, f) in _viviers(c).items()]


def engager(c, id_, poste=None, payer="influence"):
    """Prend quelqu'un du vivier, avec votre influence ou, si vous préférez, seulement avec de l'argent."""
    c._a_quai()
    tous = _viviers(c)
    if id_ not in tous:
        raise Interdit("Cette personne ne cherche pas de bord ici. Tapez vivier.")
    nom, fiche = tous[id_]
    if c.places() < 1:
        raise Interdit(f"{c.lieu} ne vous laissera engager personne d'autre pendant cette escale.")
    if poste and not _peut_tenir(c, fiche, poste):
        raise Interdit(droit(c, f"poste:{poste}") or f"{nom} ne peut pas tenir ce poste.")
    p, f = _prix(c, fiche), A.servi(c)
    influence, credits_ = (p["influence"], p["credits"]) if payer == "influence" else (0, p["sans_influence"])
    if influence > c.relations[f]:
        raise Interdit(f"Il faut {influence} crédits relationnels ({f}), vous en avez {c.relations[f]}. Ou {p['sans_influence']} crédits : engager {id_} credits.")
    if credits_ > c.credits:
        raise Interdit(f"Il faut {credits_} crédits, vous en avez {c.credits}.")
    c.relations[f] -= influence
    c.credits -= credits_
    c.vie.setdefault("engages", []).append(id_)
    nom = c.embaucher(nom, fiche)
    if poste:
        c.nommer(poste, nom)
    return nom


def cout_renvoi(c, nom):
    """{influence, credits} : le dossier à remplir, les amis à calmer, et l'indemnité de départ."""
    nom = c._personne(nom)
    f = PE.de(c, nom)
    return {"influence": 1 + 2 * PE.poids(f) + (f["grade"] == C.OFFICIER), "credits": 2 * C.SOLDES[f["grade"]]}


def renvoyer(c, nom):
    """Débarque quelqu'un. Ceux qui ont des amis haut placés coûtent cher, et le bord regarde."""
    c._a_quai()
    nom = c._personne(nom)
    p, f = cout_renvoi(c, nom), A.servi(c)
    if c.relations[f] < p["influence"]:
        raise Interdit(f"Renvoyer {nom} demande {p['influence']} crédits relationnels ({f}), vous en avez {c.relations[f]}. Quelqu'un tient à cette personne." if p["influence"] > 2 else
                       f"Renvoyer {nom} demande {p['influence']} crédits relationnels ({f}), vous en avez {c.relations[f]}.")
    c.relations[f] -= p["influence"]
    c.credits = max(0, c.credits - p["credits"])
    motif = any(m["nom"] == nom and GRAVITE.get(m["sorte"], 0) >= 3 for m in PE.manquements(c))  # le bord sait pourquoi
    R.reagir(c, "renvoyer_motive" if motif else "renvoyer", nom)
    if not motif:
        amis = [n for n in c.equipage if n != nom and R.lien(c, n, nom) >= V.AMIS]
        if amis:
            A.grief(c, "renvoi", f"le renvoi de {nom}, sans raison", amis)
    c._quitter(nom)
    c.noter(f"{nom} quitte le bord, avec {p['credits']} crédits d'indemnité.")
    return nom


# --- Punir ------------------------------------------------------------------------------------
# dur : ce que la peine vaut, à comparer à la faute ; jours : sans service ; solde : part de la paie retenue.
PEINES = {
    "blame": {"nom": "Blâme", "dur": 1, "texte": "Une phrase au dossier."},
    "corvee": {"nom": "Corvées", "dur": 2, "texte": "Quinze jours de nettoyage. Le bord est plus propre."},
    "retenue": {"nom": "Retenue sur la paie", "dur": 3, "solde": 1.0, "texte": "Un mois de paie revient à la caisse."},
    "arrets": {"nom": "Arrêts", "dur": 4, "jours": 5, "texte": "Cinq jours enfermé, et un quart à faire à sa place."},
    "retrograder": {"nom": "Perte du grade", "dur": 5, "texte": "Redevient matelot, et perd son poste."},
}
GRAVITE = {"absence": 2, "insolence": 2, "ivresse": 3, "bagarre": 3, "vol": 4, "mutinerie": 5, "sexisme": 3}


def punir(c, nom, peine, motif=None):
    """Punit quelqu'un. Sans manquement à punir, ou bien trop fort, le bord y voit une injustice."""
    if peine not in PEINES:
        raise Interdit("Peines : " + ", ".join(PEINES) + ".")
    nom = c._personne(nom)
    f, p = PE.de(c, nom), PEINES[peine]
    fautes = [m for m in PE.manquements(c) if m["nom"] == nom and motif in (None, m["sorte"])]
    if peine == "retrograder" and f["grade"] == C.MATELOT:
        raise Interdit(f"{nom} est déjà matelot.")
    pire = max(fautes, key=lambda m: GRAVITE[m["sorte"]], default=None)
    juste = bool(pire) and p["dur"] <= GRAVITE[pire["sorte"]] + 1
    if pire:
        c.vie["manquements"].remove(pire)
        SE.repare(c, pire)
    if peine == "corvee":
        c.vie["retards"]["menage"] = max(0, c.vie["retards"].get("menage", 0) - 40)
    if "solde" in p:
        n = min(f.get("epargne", 0), C.SOLDES[f["grade"]])
        f["epargne"] -= n
        c.credits += n
    if "jours" in p:
        f["repos"] = max(f.get("repos", 0), c.jour + p["jours"])
    if peine == "retrograder":
        c.postes = {k: x for k, x in c.postes.items() if x != nom}
        f["grade"] = C.MATELOT
    R.reagir(c, "punir" if juste else "punir_a_tort", nom)
    c.vie["discipline"] = max(0, min(100, discipline(c) + (6 if juste else -4)))
    if juste:
        f["puni"] = c.jour
    c.noter(f"{p['nom']} pour {nom}. " + (p["texte"] if juste else "Le bord trouve la peine trop lourde." if pire else "Personne ne comprend pourquoi."))
    return c.journal[-1][1]


def discipline(c):
    return c.vie.get("discipline", 50)


# --- Chaque mois, chaque jour -------------------------------------------------------------------
def mois(c):
    avant = {(m["nom"], m["jour"]) for m in c.vie.get("manquements", [])}
    restent = {(m["nom"], m["jour"]) for m in PE.manquements(c)}
    if avant - restent:  # on a laissé passer
        R.reagir(c, "laisser_faire")
        c.vie["discipline"] = max(0, discipline(c) - 5)
    PE.mois(c)
    R.mois(c)
    EF.mois(c)
    SE.mois(c)
    _demasquer(c)
    examiner(c)


def journee(c):
    PE.journee(c)
    EF.jour(c)
    PC.jour(c)
    SE.jour(c)


IMPREVUS = (
    ("Un nuage de débris barre la route.", "le contourne sans perdre une heure", 2, 0),
    ("Une éruption solaire approche.", "oriente la soute vers le Soleil à temps", 1, 0),
    ("Un cargo en perdition coupe votre trajectoire.", "refait le calcul en quatre minutes", 1, 0),
    ("Les relevés de position se contredisent.", "retrouve l'erreur : une horloge en avance", 2, 0),
    ("Un caillou que nulle carte ne connaît.", "le voit avant l'alarme", 0, 350),
)


def imprevus(c):
    """Un jour de route. L'IA tient le cap ; devant l'imprévu elle ralentit ou encaisse. L'officier de navigation, lui, l'évite."""
    n = H.tirage(c.graine, "imprevu", c.jour)
    if n % 45:
        return
    texte, geste, jours, choc = IMPREVUS[n // 100 % len(IMPREVUS)]
    chef = c.postes.get("navigation")
    adresse = PE.aptitude(c, "navigation_spatiale", chef) if chef and _valide(c, chef) else 0
    if chef and n // 1000 % 100 < (40 + 60 * adresse) * (0.6 + 0.4 * SE.tenue(c, "navigation")):
        c.noter(f"{texte} {chef} {geste}.")
        return
    if jours:
        cout = DT.retarder(c, jours)
    suite = ("L'IA de bord coupe la poussée par prudence. " + (cout or f"{jours} jour(s) de plus.")) if jours else "L'IA de bord l'a vu trop tard."
    c.noter(f"{texte} {suite}")
    if choc:
        c._choc(choc)


# --- Ce que l'ONU reprend -------------------------------------------------------------------------
def sanctionner(c, gravite, motif):
    """Une faute du capitaine est établie. gravite de 1 à 100. Rend le nom de la peine."""
    f = A.servi(c)
    if not c.onu:  # les autres camps ne jugent pas, ils se souviennent
        c.relations[f] -= ceil(gravite / 5)
        c.noter(f"{H.maj(H.LE.get(f, f))} vous tient rigueur : {motif}.")
        return "rancune"
    if gravite >= 75:
        c.vie["renvoi"] = motif
        c.noter(f"L'ONU engage votre renvoi : {motif}. L'ordre vous attend au prochain port.")
        return "renvoi"
    if gravite >= 50 and c.echelon > 1:
        c.relations["ONU"] -= gravite // 10
        c.echelon -= 1
        c.eclats = 0
        c.noter(f"L'ONU vous rétrograde : {c.grade['nom'].lower()}. Motif : {motif}.")
        return "rang"
    perte = ceil(gravite / 5) if gravite < 25 else ceil(gravite / 2.5)
    c.relations["ONU"] -= perte
    c.noter(f"{'Blâme' if gravite < 25 else 'Sanction'} de l'ONU : {motif}. {perte} crédits relationnels perdus.")
    return "blame" if gravite < 25 else "influence"


def examiner(c):
    """L'ONU juge ce qu'elle vient d'apprendre."""
    for x in FA.apprises(c) if FA else ():
        FA.juger(c, x["id"], sanctionner(c, x["gravite"], x["texte"].rstrip(".")))


def pretendants(c):
    """Ceux qui pourraient reprendre le commandement, le plus indiqué d'abord."""
    ordre = (C.OFFICIER, C.SOUS_OFFICIER, C.MATELOT)
    premier = c.successeur()
    return sorted(c.equipage, key=lambda n: (n != premier, ordre.index(c.equipage[n]["grade"]), -c.equipage[n]["competence"], n))


# --- Le double jeu ----------------------------------------------------------------------------
PRETEXTES = {
    "avarie": "une antenne grillée et un sas bloqué",
    "quarantaine": "une fièvre à bord, et une quarantaine",
    "secret": "un ordre scellé que vous ne pouvez pas lire à voix haute",
}


def masquer(c, camp):
    """Prend une lettre de course en gardant le drapeau de l'ONU. L'ONU paie encore, tant qu'elle ne voit rien."""
    c.allegeance.update(statut="corsaire", camp=camp, masque=True, soupcon=10, pretexte=None, depuis=c.jour)
    c.choisie, c.reportee = None, False
    c.relations[camp] += 5
    c.noter(f"Vous gardez le drapeau de l'ONU, et une lettre de course {H.DE[camp]} dans un tiroir. Ne parlez plus à l'ONU que de loin.")


def pretexter(c, pretexte):
    """Répond à l'ONU par radio. Le même prétexte deux fois de suite ne trompe plus personne."""
    a = c.allegeance
    if not a.get("masque"):
        raise Interdit("Vous n'avez rien à cacher à l'ONU.")
    if pretexte not in PRETEXTES:
        raise Interdit("Prétextes : " + ", ".join(PRETEXTES) + ".")
    if not c.vaisseau.nombre("transmissions"):
        raise Interdit("Il faut une antenne pour mentir de loin.")
    if a.get("parle") is not None and c.jour - a["parle"] < 20:
        raise Interdit("L'ONU vient de vous entendre. Rappeler si vite éveillerait les soupçons.")
    adresse = max(PE.aptitude(c, "communication"), PE.aptitude(c, "charisme", c.capitaine["nom"]))
    gagne = floor(8 + 22 * adresse) if pretexte != a["pretexte"] else -15
    a.update(pretexte=pretexte, parle=c.jour, soupcon=max(0, min(100, a["soupcon"] - gagne)))
    c.noter(f"Par radio, vous invoquez {PRETEXTES[pretexte]}. " + ("On vous croit." if gagne > 0 else "« Encore ? » dit la voix."))
    return c.journal[-1][1]


def _demasquer(c):
    a = c.allegeance
    if not a.get("masque"):
        return
    a["soupcon"] = min(100, a["soupcon"] + 6 + 12 * (C.LIEUX[c.lieu]["faction"] == "ONU" and not c.mission))
    if H.tirage(c.graine, "masque", c.jour) % 100 < a["soupcon"] - 50:
        demasquer(c)


def demasquer(c):
    """L'ONU apprend tout. On reste corsaire, mais au grand jour."""
    a = c.allegeance
    camp = a["camp"]
    a.update(statut="onu", camp=None, masque=False)
    c.noter("L'ONU a compris. Votre nom est lu sur toutes les fréquences.")
    c.relations["ONU"] -= 15
    A.changer(c, "corsaire", camp)


# --- L'écran et les commandes --------------------------------------------------------------------
AIDE = """
CARRIÈRE  grades                              votre grade, le suivant, et ce qu'il ouvre
          vivier | engager N [POSTE] [credits] | renvoyer NOM
          domaines                            qui relaie vos ordres, et ce qu'on y gagne
          convoquer NOM | ecouter NOM         parler seul à seul, ou l'envoyer au médecin
          confidences [N]                    les confidences reçues par ce capitaine
          entrainer QUOI NOM [NOM…] | entrainements
          manquements | punir NOM PEINE       blame, corvee, retenue, arrets ou retrograder
          masque | excuse MOTIF               mentir à l'ONU quand on est corsaire en secret"""


def ecouter(c, nom):
    """Une heure avec le médecin, porte fermée. On n'en sort pas guéri, mais moins seul."""
    nom = c._personne(nom)
    f = PE.de(c, nom)
    soignants = [n for n, x in c.equipage.items() if n != nom and x["specialite"] == "medecine" and _valide(c, n)]
    if not soignants:
        raise Interdit("Il faut quelqu'un du service médical, en état de travailler.")
    if c.jour - f.get("ecoute", -30) < 30:
        raise Interdit(f"{nom} a déjà vu quelqu'un ce mois-ci.")
    f["ecoute"] = c.jour
    qui = max(soignants, key=lambda n: (PE.aptitude(c, "soins", n), n))
    R._bouger(c, nom, 25)
    PSY.examiner(c, nom)
    mal = [s for s in f["sante"] if PE.SANTE[s].get("soin")]
    if mal and H.tirage(c.graine, "ecoute", nom, c.jour) % 100 < 20 + 50 * PE.aptitude(c, "soins", qui):
        f["sante"].remove(mal[0])
        f["decouvert"] = [d for d in f["decouvert"] if d["sujet"] != "sante" or d.get("destinataire")]
        c.noter(f"{nom} sort de chez {qui} et demande ce qu'il y a à manger. C'est bon signe.")
    else:
        c.noter(f"{nom} parle longtemps avec {qui}.")
    return c.journal[-1][1]


def _ecran_grades(c):
    g = grades(c)
    lignes = [f"{c.titre()}. Réputation ({g['aupres']}) : {g['reputation']}. Missions d'éclat : {g['eclats']}."]
    lignes += [f"  {'>' if i == c.echelon else ' '} {x}" for i, x in enumerate(g["tous"])]
    if g["suivant"]:
        lignes += [f"Pour devenir {g['suivant'].lower()} : {' ; '.join(g['manque'])}."] + [f"  ouvre {x}" for x in g["debloque"]]
    return "\n".join(lignes)


def _ecran_vivier(c):
    lignes = [f"{c.lieu} : {c.places()} engagement(s) encore possible(s) pendant cette escale."]
    for x in vivier(c):
        prix = ", ".join(([f"{x['prix']['influence']} infl."] if x["prix"]["influence"] else []) + ([f"{x['prix']['credits']} cr."] if x["prix"]["credits"] else [])) or "gratuit"
        lignes.append(f"  {x['id']:3} {x['nom']:18} {x['age']} ans  {x['grade']:13} {x['specialite']:13} {x['appreciation']:20} {prix}" + (f"  [{', '.join(x['postes_possibles'])}]" if x["postes_possibles"] else ""))
        lignes.append("      " + " ; ".join(x["formations"]))
    return "\n".join(lignes)


def _ecran_domaines(c):
    return "\n".join(f"  {d['cle']:14} {d['officier'] or '-':18} {d['sous_officier'] or '-':18} {d['efficacite'] / 10:.0f} %" for d in domaines(c)) + "\n  100 % : vous donnez l'ordre vous-même."


def commande(c, cmd, args):
    """Texte à lire, ou None si la commande n'est pas d'ici."""
    def reste(n=0):
        if len(args) <= n:
            raise Interdit("Il manque un nom.")
        return " ".join(args[n:])
    if cmd == "grades":
        return _ecran_grades(c)
    if cmd == "vivier":
        return _ecran_vivier(c)
    if cmd == "domaines":
        return _ecran_domaines(c)
    if cmd == "engager":
        if not args or not args[0].isdigit():
            raise Interdit("Exemple : engager 3, ou engager 3 navigation")
        poste = next((a for a in args[1:] if a != "credits"), None)
        if poste and poste not in C.POSTES:
            raise Interdit("Postes : " + ", ".join(C.POSTES) + ".")
        return f"{engager(c, int(args[0]), poste, 'credits' if 'credits' in args[1:] else 'influence')} monte à bord."
    if cmd in ("renvoyer", "debarquer"):
        renvoyer(c, reste())
        return c.journal[-1][1]
    if cmd == "convoquer":
        nom = reste()
        if "quarts" in c.vie:
            from . import quarts as Q
            n, moyen, delai = Q.ordonner(c, nom, {"quoi": "parler", "cible": c.capitaine["nom"]})
            return f"Entretien demandé à {n} par {moyen}. L'entretien reste à tenir."
        return PE.convoquer(c, nom)
    if cmd == "confidences":
        from . import temoignages as TEM
        if len(args) > 1 or args and not args[0].isdigit():
            raise Interdit("Exemple : confidences 2.")
        try:
            return "\n".join(TEM.lire_documents_prives(c, "confidences", int(args[0]) if args else None))
        except ValueError as e:
            raise Interdit(str(e)) from None
    if cmd == "ecouter":
        return ecouter(c, reste())
    if cmd == "entrainements":
        return "\n".join(f"  {k:20} {x}" for k, x in PE.entrainements().items()) + "".join(f"\n{n} : encore {c.equipage[n]['entraine']['reste']} jour(s)." for n in PE.en_formation(c))
    if cmd == "entrainer":
        reste(1)
        PE.entrainer(c, args[1:], args[0])
        return "À l'entraînement : " + ", ".join(PE.en_formation(c)) + "."
    if cmd == "manquements":
        return "\n".join(f"  jour {m['jour']} : {m['texte']}." for m in PE.manquements(c)) or "Rien à punir."
    if cmd == "punir":
        reste(1)
        return punir(c, " ".join(args[:-1]), args[-1])
    if cmd == "masque":
        a = c.allegeance
        return f"L'ONU vous croit encore sien. Soupçons : {'faibles' if a['soupcon'] < 35 else 'forts' if a['soupcon'] < 60 else 'graves'}." if a.get("masque") else "Vous n'avez rien à cacher à l'ONU."
    if cmd == "excuse":
        return pretexter(c, reste())
    return None
