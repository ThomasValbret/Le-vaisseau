"""Ce que le capitaine sait de ses gens : l'état civil, les formations, une appréciation, les états de service, ce que le second en dit et ce que l'on a découvert.

Il ne lit ni la confiance que chacun lui porte, ni les liens entre deux personnes : ces nombres restent
dans la partie. Le second donne son avis. Il ménage ses amis, il se trompe, et il se tait s'il vous a lâché.
"""
from . import contenu as C
from . import histoire as H
from . import infirmerie as INF
from . import medecine_bord as MB
from . import personnel as P
from . import personnes as PE
from . import vie as V

ECOLES = {"ONU": "Académie de l'ONU, Genève", "Lune": "Institut de Tycho, Lune", "Vénus": "École d'Ishtar, Vénus", "Mars": "École technique de Tharsis, Mars", "Ceinture": "École des équipages de Cérès"}
MATIERES = {
    "machines": ("Réacteurs et chaleur", "Mécanique"), "navigation": ("Mécanique orbitale", "Pilotage"), "transmissions": ("Signal et antennes", "Chiffre"),
    "medecine": ("Médecine générale", "Chirurgie"), "securite": ("Procédures d'urgence", "Enquête"), "intendance": ("Gestion des stocks", "Cycle de l'eau et de l'air"),
    "armement": ("Balistique", "Conduite de tir"), "science": ("Physique", "Méthode expérimentale"), "piratage": ("Systèmes", "Intrusion et défense"),
    "combat": ("Combat en apesanteur", "Tactique de groupe"), "negociation": ("Droit de l'espace", "Conduite d'un entretien")}
COMMUNES = ("Mathématiques", "Sorties dans le vide")
MENTIONS = ((16, "très bien"), (14, "bien"), (12, "assez bien"), (0, "passable"))
AVIS = ((800, "Je lui confierais le bord."), (600, "Rien à redire. On peut compter dessus."), (450, "Fait son travail, sans plus."), (300, "Quelque chose ne va pas. Il faudrait lui parler."), (-9999, "Méfiez-vous."))
ERREUR = 180    # de combien le second peut se tromper, sur 1000
AVEUGLE = 3     # une paire sur trois passe inaperçue


def entree(fiche, jour):
    """À l'embarquement : le niveau au sortir de l'école ne changera plus, et les états de service commencent."""
    nouvelle = {**fiche, "ecole": [fiche["competence"], fiche["technique"]], "service": {"depuis": jour, "missions": 0, "eclats": 0, "blessures": 0}}
    nouvelle.pop("entraine", None)  # une inscription au cours du bord appartient à la recrue d'origine
    return nouvelle


def compter(fiche, quoi):
    s = fiche.setdefault("service", {"depuis": 1, "missions": 0, "eclats": 0, "blessures": 0})
    s[quoi] += 1


def notes(c, nom, fiche):
    """Les notes de l'école, sur 20. Le dossier n'en garde que la mention."""
    metier, atelier = fiche.get("ecole") or (fiche["competence"], fiche["technique"])

    def note(matiere, niveau):
        return min(20, max(0, round(12 + 26 * niveau / 1000 + H.tirage(c.graine, "note", nom, matiere) % 7 - 3) / 2))
    commun = 400 + H.tirage(c.graine, "tronc commun", nom) % 401
    return {**{m: note(m, metier) for m in MATIERES[fiche["specialite"]]}, "Travaux d'atelier": note("atelier", atelier), **{m: note(m, commun) for m in COMMUNES}}


def moyenne(n):
    return round(sum(n.values()) / len(n), 1)


def origine(c, nom, fiche):
    p = fiche.get("personnalite") or {}
    if p and p.get("personne_id") == fiche.get("personne_id"):
        return p["origine"]["region"]
    return H.origine(c.monde, nom)


def promotion(c, nom, fiche):
    region = origine(c, nom, fiche)
    annee = fiche["naissance"] + 20
    if region in ECOLES and annee <= c.annee():
        return ECOLES[region], annee


def formations(c, nom, fiche):
    """Ce qui est validé, et que chacun peut lire : l'école, le pilotage, les brevets, les diplômes."""
    ecole = promotion(c, nom, fiche)
    initiale = []
    if ecole:
        m = moyenne(notes(c, nom, fiche))
        mention = next(t for seuil, t in MENTIONS if m >= seuil)
        initiale.append(f"{ecole[0]}, spécialité {fiche['specialite']}, promotion {ecole[1]}, mention {mention}")
    brevet = "Brevet d'officier" if fiche["competence"] >= C.COMPETENCE_OFFICIER else "Brevet de sous-officier" if fiche["competence"] >= C.COMPETENCE_SOUS_OFFICIER else None
    vol = PE.formation_vol(fiche)
    if vol:
        initiale.append(PE.FORMATION_G[vol][0])
    return [*initiale, *([brevet] if brevet else []),
            *(P.FORMATIONS[k]["nom"] for k in fiche.get("perso", {}).get("diplomes", ()))]


def _former_avis(c, second, nom):
    """Appréciation imparfaite du second, selon le modèle relationnel existant."""
    valeur = c.equipage[nom]["confiance"] + 3 * c.vie["liens"].get(V._cle(nom, second), 0) + H.tirage(c.graine, "avis", second, nom, c.jour // 60) % (2 * ERREUR + 1) - ERREUR
    if c.equipage[second]["confiance"] < 300:
        valeur = max(valeur, 600)
    return next(t for seuil, t in AVIS if valeur >= seuil)


def transmettre_avis(c, second):
    """Au terme d'un entretien attesté par le fournisseur de personnes.

    Pas d'appréciation au simple affichage. La règle relationnelle historique
    reste une approximation du jugement humain et non une mesure de loyauté.
    """
    if second != c.postes.get("second") or second not in c.equipage:
        return 0
    from . import temoignages as TEM
    from . import sante as SA
    if "quarts" in c.vie:
        for n in (second, c.capitaine["nom"]):
            cap = SA.capacites(c, n)
            if min(cap["conscience"], cap["cognition"]) <= 0:
                return 0
    nombre = 0
    for nom in sorted(c.equipage):
        if nom == second:
            continue
        TEM.recevoir_document_prive(c, "avis_second", nom, "appreciation",
                                   _former_avis(c, second, nom), second, "entretien individuel")
        nombre += 1
    paires = _former_relations(c)
    texte = " ; ".join(f"{a} et {b} : {'semblent proches' if amis else 'semblent en froid'}"
                       for a, b, amis in paires) or "Aucune relation notable signalée."
    TEM.verser_document(c, "relations_rapportees", "bord", "appreciation",
                        {"source": second, "canal": "entretien individuel", "texte": texte,
                         "paires": [list(p) for p in paires]},
                        destinataire=TEM.adresse_personnelle(c))
    return nombre


def avis(c, nom):
    """Dernière appréciation reçue, jamais un calcul du caractère en direct."""
    if nom == c.capitaine["nom"]:
        return ""
    from . import temoignages as TEM
    docs = [x for x in TEM.documents_prives(c, "avis_second") if x["reference"] == nom]
    if docs:
        d = docs[-1]
        return f"{d['donnees']['source']}, avis reçu à {d['date']} s : « {d['donnees']['texte']} »"
    second = c.postes.get("second")
    if not second:
        return "Personne ne vous en parle : il n'y a pas de second à bord."
    if nom == second:
        return "C'est votre second. À vous de juger."
    return "Aucun avis reçu. Convoquez votre second."


def dossier(c, nom=""):
    """Tout ce que le capitaine peut lire sur quelqu'un, et rien de plus."""
    nom, p = P.trouver(c, nom)
    fiche = PE.de(c, nom, p)
    s = p.get("service", {"depuis": 1, "missions": 0, "eclats": 0, "blessures": 0})
    chef = c.capitaine["nom"]
    return {"nom": nom, "age": c.age(p), "origine": origine(c, nom, fiche), "grade": p["grade"], "specialite": p["specialite"], "postes": [C.POSTES[k]["nom"] for k, x in c.postes.items() if x == nom],
            "diplomes": formations(c, nom, p), "appreciation": PE.appreciation(fiche), "decouvert": [{k: d[k] for k in ("sujet", "texte", "par", "jour")} for d in PE.decouvertes(c, fiche)],
            "service": {"jours": c.jour - s["depuis"], **{k: s[k] for k in ("missions", "eclats", "blessures")}},
            "au_repos": INF.malade(c, nom) if nom == chef else bool(MB.repos_signales(c).get(nom)), "avis": avis(c, nom)}


def lisible(c, nom):
    """Ce que l'écran en montre : les formations validées et une appréciation. Aucune note, aucun chiffre de compétence."""
    d = dossier(c, nom)
    return {"age": d["age"], "origine": d["origine"], "formations": [x.split(", mention")[0] for x in d.get("formations", d.get("diplomes", ()))],
            "appreciation": d.get("appreciation") or next(t for seuil, t in MENTIONS if d["moyenne"] >= seuil).capitalize(), "service": d["service"], "avis": d["avis"], "decouvert": d.get("decouvert", [])}


def _former_relations(c):
    """Approximation historique de ce que le second peut remarquer à table."""
    paires = []
    for cle, n in sorted(c.vie["liens"].items()):
        if (n >= V.AMIS or n <= V.FACHES) and H.tirage(c.graine, "vu", cle, c.jour // 60) % AVEUGLE:
            paires.append((*cle.split("|"), n > 0))
    return paires


def rapport_relations(c):
    from . import temoignages as TEM
    docs = TEM.documents_prives(c, "relations_rapportees")
    return docs[-1] if docs else None


def vus(c):
    """Relations rapportées à la date du dernier entretien, jamais recalculées."""
    r = rapport_relations(c)
    return [tuple(p) for p in r["donnees"]["paires"]] if r else []


def murmures(c, bande):
    """Le second vous prévient, sans nommer personne, sauf s'il en est."""
    second = c.postes.get("second")
    return bool(bande) and bool(second) and second not in bande
