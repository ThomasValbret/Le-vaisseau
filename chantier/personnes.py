"""Ce que chacun est vraiment : corps, esprit, savoir-faire, caractère, idées, santé, relations.

Tout naît du nom et de la graine, puis change avec les entraînements. Le capitaine n'en lit rien : son dossier ne montre
que les formations validées et une appréciation. Le reste se découvre, une chose à la fois, en parlant aux gens.
Attributs sur 100, compétences sur 1000. Chaque trait dit ce qu'il change, et rien d'autre que ce tableau ne le décide.
"""
from . import contenu as C
from . import histoire as H
from .vaisseau import Interdit

ATTRIBUTS = {"constitution": "constitution", "intelligence": "intelligence", "charisme": "charisme", "agilite": "agilité"}

# nom ; attribut qui aide ; métiers qui l'apprennent ; tâches du bord qu'elle améliore ; ce qu'elle sert d'autre
def _k(nom, attribut, metiers, taches=(), sert=""):
    return {"nom": nom, "attribut": attribut, "metiers": metiers, "taches": taches, "sert": sert}


COMPETENCES = {
    "vol": _k("Vol", "agilite", ("navigation",), ("pilotage", "navette"), "esquiver et piloter en combat"),
    "navigation_spatiale": _k("Navigation spatiale", "intelligence", ("navigation",), ("trajectoire",), "raccourcir le transit"),
    "propulsion": _k("Conduite des moteurs", "intelligence", ("machines",), ("reacteur", "ergols"), "tenir le poste des moteurs"),
    "propulsion_spatiale": _k("Propulsion spatiale", "intelligence", ("machines", "science"), ("moteurs",), "ralentir l'usure des moteurs"),
    "mecanique": _k("Mécanique", "agilite", ("machines",), ("radiateurs", "pieces", "etancheite"), "travailler plus vite au chantier"),
    "electronique": _k("Électronique", "intelligence", ("machines", "transmissions"), ("capteurs",), "détecter en combat"),
    "reparation": _k("Réparation", "agilite", ("machines",), ("coque",), "réparer en sortie dans l'espace"),
    "informatique": _k("Informatique", "intelligence", ("piratage", "transmissions"), ("reseaux",), "pirater et se défendre"),
    "ia": _k("Intelligence artificielle", "intelligence", ("piratage", "science"), ("automates",), "conduire les drones et les tirs assistés"),
    "communication": _k("Communication", "charisme", ("transmissions", "negociation"), ("radio",), "parler aux ports et aux adversaires"),
    "histoire_terrienne": _k("Histoire terrienne", "intelligence", ("transmissions", "negociation", "intendance"), ("archive", "veillee", "ecole"), "reconnaître un faux"),
    "politique": _k("Politique", "charisme", ("negociation",), (), "gagner plus d'influence en mission"),
    "negociation": _k("Négociation", "charisme", ("negociation",), (), "obtenir de meilleures indemnités"),
    "gestion_equipage": _k("Gestion de l'équipage", "charisme", ("intendance", "securite"), ("cuisine", "menage", "inventaire", "exercice"), "encadrer plus de monde"),
    "survie": _k("Systèmes de survie", "intelligence", ("intendance", "machines"), ("recycleurs", "eau", "cultures", "semences"), "tenir quand l'air ou l'eau manque"),
    "soins": _k("Soins", "charisme", ("medecine",), ("visites", "pharmacie"), "raccourcir les convalescences, même celles de l'esprit"),
    "premier_secours": _k("Premiers secours", "agilite", ("medecine", "securite"), ("alertes",), "stabiliser un blessé grave"),
    "medecine": _k("Médecine", "intelligence", ("medecine",), (), "découvrir l'état de santé réel"),
    "chirurgie": _k("Chirurgie", "agilite", ("medecine",), (), "éviter les séquelles"),
    "recherche": _k("Recherche", "intelligence", ("science",), ("mesures",), "étudier plus vite les technologies"),
    "armement": _k("Armement", "intelligence", ("armement",), ("armes",), "garder les armes prêtes"),
    "missiles": _k("Missiles", "intelligence", ("armement",), (), "guider les salves"),
    "laser": _k("Lasers", "intelligence", ("armement", "science"), (), "tirer au laser"),
    "projectiles": _k("Armes à projectiles", "agilite", ("armement",), ("tir",), "tirer au canon"),
    "drones": _k("Drones", "agilite", ("armement", "piratage"), ("drones",), "mener l'escadrille"),
    "furtivite": _k("Furtivité", "agilite", ("piratage", "combat"), ("leurres",), "ne pas être vu, dans l'espace ou à pied"),
    "combat_corps": _k("Combat au corps à corps", "constitution", ("combat", "securite"), ("abordage",), "se battre dans une coursive"),
    "combat_distance": _k("Combat à distance", "agilite", ("combat", "securite"), ("rondes",), "tenir une position"),
    "fusils": _k("Fusils", "agilite", ("combat",), (), "tirer de loin à l'abordage"),
    "pistolets": _k("Pistolets", "agilite", ("combat", "securite"), (), "tirer dans un couloir"),
}
ALIAS = {"piratage": ("informatique",), "droit": ("politique", "negociation"), "navigation": ("navigation_spatiale", "vol"), "machines": ("propulsion", "mecanique")}

# travail : % de rendement ; loyaute : ajouté à la confiance quand on songe à trahir ; entente : ajouté à l'entente avec les autres ;
# calme : % en moins sur ce que coûte un reproche ou un choc ; ecart : chances sur mille, chaque mois, d'un manquement ; soupcon : ce que l'on en devine.
TRAITS = {
    "loyal": {"nom": "loyal", "loyaute": 150, "texte": "ne vous lâchera pas"},
    "felon": {"nom": "félon", "loyaute": -150, "ecart": 60, "texte": "vendrait le bord à qui paierait"},
    "discipline": {"nom": "discipliné", "travail": 5, "ecart": -40, "texte": "ne discute pas un ordre"},
    "indiscipline": {"nom": "indiscipliné", "travail": -5, "ecart": 70, "texte": "supporte mal les ordres"},
    "deprave": {"nom": "dépravé", "entente": -10, "ecart": 60, "texte": "dépense tout, et pas en livres"},
    "sobre": {"nom": "sobre", "ecart": -30, "texte": "ne boit pas, ne joue pas"},
    "courageux": {"nom": "courageux", "calme": 40, "texte": "garde la tête froide"},
    "craintif": {"nom": "craintif", "calme": -40, "texte": "a peur, et le cache mal"},
    "travailleur": {"nom": "travailleur", "travail": 10, "texte": "finit ce que les autres laissent"},
    "paresseux": {"nom": "paresseux", "travail": -10, "ecart": 20, "texte": "disparaît quand il y a à faire"},
    "genereux": {"nom": "généreux", "entente": 15, "texte": "donne sans compter"},
    "avare": {"nom": "avare", "entente": -10, "loyaute": -40, "texte": "pense d'abord à sa paie"},
    "patient": {"nom": "patient", "entente": 10, "calme": 20, "texte": "laisse passer les orages"},
    "colerique": {"nom": "colérique", "entente": -15, "ecart": 40, "texte": "s'emporte pour un rien"},
    "ambitieux": {"nom": "ambitieux", "travail": 6, "loyaute": -40, "texte": "veut votre place, un jour"},
    "modeste": {"nom": "modeste", "entente": 8, "loyaute": 30, "texte": "ne se met jamais en avant"},
    "protecteur": {"nom": "protecteur", "entente": 8, "loyaute": 40, "texte": "veille sur les plus jeunes"},
    "rancunier": {"nom": "rancunier", "calme": -30, "loyaute": -30, "texte": "n'oublie rien"},
}
OPPOSES = {"loyal": "felon", "discipline": "indiscipline", "deprave": "sobre", "courageux": "craintif", "travailleur": "paresseux", "genereux": "avare", "patient": "colerique", "ambitieux": "modeste", "protecteur": "rancunier"}
OPPOSES |= {b: a for a, b in OPPOSES.items()}

# Confiance gagnée ou perdue chaque mois : selon que l'on sert l'ONU, un pays, une lettre de course ou personne.
IDEES = {
    "onusien": {"nom": "partisan de l'ONU", "onu": 6, "service": -4, "libre": -3, "corsaire": -8, "pirate": -12},
    "souverainiste": {"nom": "souverainiste", "onu": -3, "service": 6, "libre": 0, "corsaire": 3, "pirate": -4},
    "autonomiste": {"nom": "autonomiste des colonies", "onu": -4, "service": 3, "libre": 5, "corsaire": 5, "pirate": 1},
    "marchand": {"nom": "partisan du libre commerce", "onu": 0, "service": 1, "libre": 6, "corsaire": 3, "pirate": 0},
    "pacifiste": {"nom": "pacifiste", "onu": 4, "service": 0, "libre": 2, "corsaire": -8, "pirate": -10},
    "militariste": {"nom": "militariste", "onu": 1, "service": 4, "libre": -2, "corsaire": 2, "pirate": -2},
    "libertaire": {"nom": "libertaire", "onu": -4, "service": -4, "libre": 6, "corsaire": 2, "pirate": 5},
    "indifferent": {"nom": "sans opinion", "onu": 0, "service": 0, "libre": 0, "corsaire": 0, "pirate": 0},
}
RELIGIONS = ("aucune", "aucune", "aucune", "christianisme", "islam", "hindouisme", "bouddhisme", "judaïsme", "sikhisme", "religion des ancêtres")
FOI = 10            # entente gagnée entre deux personnes de même foi
ATTIRANCES = ("hétérosexuelle", "hétérosexuelle", "hétérosexuelle", "hétérosexuelle", "bisexuelle", "bisexuelle", "homosexuelle", "homosexuelle", "asexuelle")
GENRES = ("femme", "homme")
FEMMES = {"Maud", "Solène", "Awa", "Lin", "Nour", "Dalia", "Farah", "Hana", "Ilse", "Leïla", "Priya", "Rosa", "Tala", "Vera", "Wanda", "Zoé", "Aïssa"}

# travail : % ; g : % sur la tenue à l'accélération ; repos : % de convalescence en plus ; soin : peut se traiter à bord.
SANTE = {
    "hypertension": {"nom": "Hypertension", "g": -8, "travail": 0, "repos": 10},
    "dos": {"nom": "Hernie ancienne", "g": -6, "travail": -4, "repos": 10},
    "vue": {"nom": "Vue qui baisse", "g": 0, "travail": -4, "repos": 0},
    "asthme": {"nom": "Asthme", "g": -5, "travail": -2, "repos": 15},
    "diabete": {"nom": "Diabète équilibré", "g": -2, "travail": -1, "repos": 30},
    "insomnie": {"nom": "Insomnie", "g": 0, "travail": -6, "repos": 0, "soin": True},
    "depression": {"nom": "Dépression", "g": 0, "travail": -10, "repos": 10, "soin": True},
    "dependance": {"nom": "Dépendance", "g": -3, "travail": -6, "repos": 15, "soin": True},
    "os": {"nom": "Os fragilisés par l'apesanteur", "g": -8, "travail": 0, "repos": 25},
}
# Des gens haut placés. poids : ce qu'il en coûte de renvoyer leur protégé, et ce qu'ils ajoutent au dossier.
CONTACTS = (("un amiral de l'ONU", 3), ("un ministre", 3), ("une famille d'armateurs", 2), ("un syndicat des équipages", 2), ("un juge", 2), ("un journaliste", 1), ("un professeur de l'Académie", 1))
SUJETS = {"constitution": "corps", "traits": "caractère", "idee": "politique", "religion": "religion", "sante": "santé", "contact": "relations", "attirance": "vie privée", "talent": "talent caché", "dispositions": "tempérament déclaré", "valeurs": "convictions déclarées"}

SUJETS["parcours"] = "souvenir confié"
CONFIDENCES = {"dispositions", "valeurs", "parcours"}

FORMATION_G = {"chasse": ("Pilote de chasse", 2.0), "spatial": ("Vol spatial", 3.0)}
JOURS_ENTRAINEMENT = {"spatial": 60, "constitution": 45}   # une compétence : 30 jours
GAIN = 60           # points d'une compétence débutante gagnés par entraînement, bien encadré
MENEURS = 6         # personnes qui s'entraînent en même temps, une de plus par dix à bord
CONVOCATION = 10    # jours avant de reparler utilement à la même personne


def _t(c, nom, *cles):
    return H.tirage(c.graine, "personne", nom, *cles)


def _naitre(c, nom, fiche):
    """Tout ce qu'une personne est, le jour où l'on en a besoin pour la première fois."""
    corps = {a: 25 + _t(c, nom, a, 1) % 36 + _t(c, nom, a, 2) % 36 for a in ATTRIBUTS}  # 25 à 95, surtout autour de 60
    metier, niveau = fiche["specialite"], fiche["competence"]
    savoir = {}
    for k, x in COMPETENCES.items():
        n = _t(c, nom, "competence", k)
        base = niveau - 150 + n % 251 if metier in x["metiers"] else 60 + n % 241 + 250 * (n // 1000 % 12 == 0)  # parfois, un talent venu d'ailleurs
        savoir[k] = min(1000, max(20, base + 3 * (corps[x["attribut"]] - 60)))
    traits, tous = [], list(TRAITS)
    for i in range(2 + _t(c, nom, "combien") % 2):
        x = tous[_t(c, nom, "trait", i) % len(tous)]
        if x not in traits and OPPOSES[x] not in traits:
            traits.append(x)
    n = _t(c, nom, "vie")
    prenom = nom.split()[0]
    fiche.update(corps, competences=savoir, traits=traits, idee=list(IDEES)[n % len(IDEES)], religion=RELIGIONS[n // 10 % len(RELIGIONS)], attirance=ATTIRANCES[n // 1000 % len(ATTIRANCES)],
                 genre=GENRES[prenom not in FEMMES], sante=[list(SANTE)[n // 10**5 % len(SANTE)]] if _t(c,nom,"depistage_militaire") % 1000 == 0 else [], contact=n // 10**7 % len(CONTACTS) if n // 10**6 % 4 == 0 else None,
                 vol="spatial" if metier == "navigation" or n // 10**8 % 5 == 0 else "chasse", decouvert=[])
    return fiche


def de(c, nom, fiche=None):
    """La fiche complète d'une personne du bord, ou d'un candidat."""
    fiche = fiche if fiche is not None else c.capitaine if nom == c.capitaine["nom"] else c.equipage[nom]
    return fiche if "competences" in fiche else _naitre(c, nom, fiche)


def toutes(c):
    return [(n, de(c, n, f)) for n, f in [(c.capitaine["nom"], c.capitaine), *c.equipage.items()]]


# --- Ce que cela change ------------------------------------------------------------------------
def somme(fiche, cle):
    """Le caractère, et ce que l'état psychique du jour y change (voir psyche)."""
    return sum(TRAITS[t].get(cle, 0) for t in fiche.get("traits", ())) + fiche.get("esprit", {}).get("effets", {}).get(cle, 0)


def a_trait(c, nom, trait):
    return trait in de(c, nom)["traits"]


def _niveau(fiche, k):
    if k in ATTRIBUTS:
        return fiche[k] / 100
    return max(fiche["competences"][x] for x in ALIAS.get(k, (k,))) / 1000


def aptitude(c, k, qui=None):
    """De 0 à 1, une personne ou la meilleure en état de servir."""
    if k not in ATTRIBUTS and k not in COMPETENCES and k not in ALIAS:
        raise ValueError(f"Aptitude inconnue : {k}.")
    if qui:
        return min(1.0, _niveau(de(c, qui), k))
    return min(1.0, max(_niveau(f, k) for n, f in toutes(c) if f.get("repos", 0) <= c.jour or n == c.capitaine["nom"]))


def savoirs(c):
    """{compétence: niveau du meilleur en état de servir, de 0 à 1}. Le capitaine n'est compté que s'il est seul."""
    valides = [f["competences"] for f in (de(c, n, f) for n, f in c.equipage.items()) if f.get("repos", 0) <= c.jour] or [de(c, c.capitaine["nom"])["competences"]]
    return {k: max(x[k] for x in valides) / 1000 for k in COMPETENCES}


_PAR_TACHE = {t: k for k, x in COMPETENCES.items() for t in x["taches"]}


def facilite(savoir, tache):
    """Facteur sur les heures que demande une tâche : quelqu'un qui sait vraiment la faire y passe moins de temps."""
    k = _PAR_TACHE.get(tache)
    return 1.15 - 0.25 * savoir[k] if k else 1.0


# Au combat, chaque pupitre et chaque geste demande des savoirs précis. Le meilleur compte.
COMBAT = {"technique": ("propulsion", "mecanique", "reparation"), "signal": ("electronique", "armement", "missiles", "laser", "projectiles", "informatique"), "pilotage": ("vol", "drones"),
          "soin": ("premier_secours", "chirurgie", "soins"), "tir": ("fusils", "pistolets", "combat_distance"), "melee": ("combat_corps", "furtivite")}


def au_combat(fiche, geste, metier):
    """Niveau à ce geste, sur 1000. metier : ce que vaut la spécialité seule. Un talent caché sert enfin."""
    if "competences" not in fiche:
        return metier
    x = max(fiche["competences"][k] for k in COMBAT[geste])
    return max((3 * metier + x) // 4, 2 * x // 3 if x >= 500 else 0)


def ardeur(fiche):
    return max(0.1, 1 + (somme(fiche, "travail") + sum(SANTE[s]["travail"] for s in fiche.get("sante", ()))) / 100)


def entente(c, a, b):
    """Ce que les caractères et la foi ajoutent à l'entente de deux personnes, sur cent."""
    x, y = de(c, a), de(c, b)
    from . import personnalites as PN
    commun = FOI * (x["religion"] == y["religion"] != "aucune") + PN.affinite(x, y)
    return somme(x, "entente") // 2 + somme(y, "entente") // 2 + commun + (x["charisme"] + y["charisme"] - 120) // 10


def compatibles(c, a, b):
    """Deux personnes peuvent-elles se plaire ?"""
    def attire(x, y):
        g = x["attirance"]
        return g != "asexuelle" and (g == "bisexuelle" or (x["genre"] == y["genre"]) == (g == "homosexuelle"))
    x, y = de(c, a), de(c, b)
    return attire(x, y) and attire(y, x)


def reproche(fiche, points):
    """Ce qu'un reproche ou un choc coûte vraiment à cette personne."""
    return round(points * max(0.3, 1 - somme(fiche, "calme") / 100)) if points < 0 else points


def convalescence(c, nom):
    """Facteur sur les jours de repos : corps solide, maladies, soignants du bord."""
    f = de(c, nom)
    corps = 1.3 - f["constitution"] / 200 + sum(SANTE[s]["repos"] for s in f["sante"]) / 100
    return max(0.4, corps * (1.15 - 0.3 * max(aptitude(c, "soins"), aptitude(c, "premier_secours"))))


def tenue_g(fiche):
    """% de tenue à l'accélération que l'état de santé retire."""
    return sum(SANTE[s]["g"] for s in fiche["sante"])


# --- Le dossier, et ce qui se découvre -----------------------------------------------------------
def poids(fiche):
    return CONTACTS[fiche["contact"]][1] if fiche.get("contact") is not None else 0


APPRECIATIONS = ((800, "Exceptionnel"), (680, "Très bon élément"), (560, "Bon élément"), (430, "Convenable"), (0, "À suivre de près"))


def appreciation(fiche):
    """Une seule ligne, et elle flatte ceux qui ont des amis."""
    n = 0.8 * fiche["competence"] + 2 * fiche["intelligence"] + 60 * poids(fiche)
    return next(t for seuil, t in APPRECIATIONS if n >= seuil)


def _phrase(f, sujet):
    if sujet == "parcours":
        from . import personnalites as PN
        return PN.confidence(f)
    if sujet in ("dispositions", "valeurs"):
        from . import personnalites as PN
        return PN.propos(f, sujet)
    if sujet == "traits":
        reste = [t for t in f["traits"] if t not in [d.get("cle") for d in f["decouvert"]]]
        return (reste[0], f"{TRAITS[reste[0]]['nom'].capitalize()} : {TRAITS[reste[0]]['texte']}.") if reste else None
    if sujet == "talent":
        x = max(COMPETENCES, key=lambda k: f["competences"][k] - (400 if f["specialite"] in COMPETENCES[k]["metiers"] else 0))
        return (x, f"Un vrai talent : {COMPETENCES[x]['nom'].lower()}.") if f["competences"][x] >= 450 and f["specialite"] not in COMPETENCES[x]["metiers"] else ("aucun", "Pas de talent caché.")
    if sujet == "constitution":
        n = f["constitution"]
        return "corps", "Une constitution de fer." if n >= 75 else "Une constitution solide." if n >= 55 else "Une constitution fragile."
    if sujet == "sante":
        return "sante", "Santé : " + (", ".join(SANTE[s]["nom"].lower() for s in f["sante"]) or "rien à signaler") + "."
    if sujet == "contact":
        return "contact", f"Connaît {CONTACTS[f['contact']][0]}." if f["contact"] is not None else "Ne connaît personne d'important."
    if sujet == "idee":
        return "idee", f"Opinions : {IDEES[f['idee']]['nom']}."
    if sujet == "religion":
        return "religion", f"Religion : {f['religion']}."
    return "attirance", f"Orientation : {f['attirance']}."


def reste_a_decouvrir(fiche):
    sus = {d["sujet"] for d in fiche["decouvert"]}
    repetables = {"traits"} | CONFIDENCES
    return [s for s in SUJETS if (_phrase(fiche, s) if s in repetables else s not in sus)]


def decouvertes(c, fiche, destinataire=None):
    """Découvertes institutionnelles et confidences reçues par ce capitaine.

    Une adresse personnelle reste privée même si son libellé a disparu.
    Seules les entrées institutionnelles héritées se lisent sans adresse.
    """
    from . import identifiants as IDS
    identifiant = IDS.personne(c, destinataire)

    def accessible(d):
        if "destinataire_id" in d or "destinataire" in d:
            return identifiant is not None and d.get("destinataire_id") == identifiant
        if d.get("origine") in ("observation_officier", "rapport_officier"):
            return False
        sujet = d["sujet"]
        if sujet == "sante" or sujet in CONFIDENCES:
            return False
        # La constitution et la réparation de fortune (interventions._sauver)
        # sont publiques même si l'ancienne fiche dit « vous ». Pour les autres
        # sujets, ne garder que le constat attribué du second hors quarts.
        if sujet == "constitution" or (sujet == "talent" and d.get("cle") == "genie"):
            return True
        return bool(d.get("par")) and d["par"] != "vous"

    return [d for d in fiche["decouvert"] if accessible(d)]


def _fiche_connue(c, fiche, destinataire=None):
    return {**fiche, "decouvert": decouvertes(c, fiche, destinataire)}


def decouvrir(c, nom, sujet, par="vous", *, observation_officier=False):
    """Une chose de plus au dossier. Rend la phrase, ou None s'il n'y a rien de neuf."""
    f = de(c, nom)
    if sujet == "sante" and (par != "vous" or observation_officier):
        return None
    if observation_officier and sujet == "constitution":
        return None
    # Une conviction intime n'est pas déduite d'un titre, d'une apparence
    # ou de l'origine. Seule une confidence effective peut la faire connaître.
    if sujet in CONFIDENCES:
        from . import biographies as BIO, commandement as COM
        if (par != "vous" or observation_officier or not COM.titulaire_peut_agir(c)
                or not BIO.disponible(c, nom, parole=True)):
            return None
    prive = par == "vous" and sujet != "constitution"
    connu = (_fiche_connue(c, f, par) if observation_officier
             else _fiche_connue(c, f) if prive else f)
    if sujet not in SUJETS or sujet not in reste_a_decouvrir(connu):
        return None
    from . import identifiants as IDS
    if sujet == "sante":
        from . import sante as SA
        corps = SA.corps(c, nom) or {}
        entendus = (corps.get("suivi_medical") or {}).get("diagnostics_entendus", ())
        if entendus:
            texte = "Le médecin m'a parlé de " + ", ".join(a["texte"] for a in entendus) + "."
        else:
            texte = "Je n'ai rien à vous signaler sur ma santé."
        d = {"sujet": sujet, "cle": "sante", "texte": texte, "par": nom, "jour": c.jour,
             "destinataire": c.capitaine["nom"], "destinataire_id": IDS.personne(c)}
        from . import temoignages as TEM
        TEM.recevoir_document_prive(c, "confidences", nom, "entretien", texte, nom, "entretien individuel")
    else:
        cle, texte = _phrase(connu, sujet)
        d = {"sujet": sujet, "cle": cle, "texte": texte, "par": par, "jour": c.jour}
        if observation_officier:
            d.update(destinataire=par, destinataire_id=IDS.personne(c, par), origine="observation_officier")
        elif prive:
            from . import temoignages as TEM
            d.update(destinataire=c.capitaine["nom"], destinataire_id=IDS.personne(c))
            reference = nom
            if sujet == "parcours":
                d["par"] = nom
                reference = f"parcours:{IDS.personne(c, nom)}:{cle}"
            TEM.recevoir_document_prive(c, "confidences", reference, "entretien",
                                       texte, nom, "entretien individuel")
    f["decouvert"].append(d)
    return texte


def transmettre_decouvertes(c, officier):
    """Transmettre seulement les observations déjà formées par cet officier."""
    if officier != c.postes.get("second") or officier not in c.equipage:
        return 0
    from . import temoignages as TEM
    from . import identifiants as IDS
    capitaine = c.capitaine["nom"]
    auteur = IDS.personne(c, officier)
    nombre = 0
    for nom, f in c.equipage.items():
        connues = {(x["sujet"], x["cle"], x["texte"]) for x in decouvertes(c, f)
                   } if "decouvert" in f else set()
        for d in list(f.get("decouvert", ())):
            if d.get("origine") != "observation_officier" or not auteur or d.get("destinataire_id") != auteur:
                continue
            cle = d["sujet"], d["cle"], d["texte"]
            if cle in connues:
                continue
            f["decouvert"].append({**d, "destinataire": capitaine,
                                    "destinataire_id": IDS.personne(c),
                                    "origine": "rapport_officier", "jour_reception": c.jour})
            TEM.recevoir_document_prive(c, "confidences", nom, "observation_rapportee",
                                       f"{nom} : {d['texte']} (observé jour {d['jour']})",
                                       officier, "entretien individuel")
            connues.add(cle)
            nombre += 1
    return nombre


def convoquer(c, nom):
    """Parler seul à seul. Plus vous avez de charisme et de sa confiance, plus la personne se livre. Un félon ne se livre pas."""
    from . import biographies, commandement
    nom = c._personne(nom)
    if not commandement.titulaire_peut_agir(c) or not biographies.disponible(c, nom, parole=True):
        raise Interdit("Cet entretien ne peut pas avoir lieu maintenant.")
    f = de(c, nom)
    if c.jour - f.get("convoque", -CONVOCATION) < CONVOCATION:
        return f"{nom} : « Nous venons d'en parler, il me semble. »"
    f["convoque"] = c.jour
    f["confiance"] = min(1000, f["confiance"] + 10)
    from . import service as SE
    from . import dossiers as D
    nombre = D.transmettre_avis(c, nom)
    rappel = f" {nom} vous remet {nombre} appréciation(s) datée(s)." if nombre else ""
    if nombre and (observations := transmettre_decouvertes(c, nom)):
        rappel += f" Il vous rapporte {observations} observation(s) antérieure(s)."
    if dit := SE.confier(c, nom):
        return dit + rappel
    n = _t(c, nom, "convocation", c.jour)
    from . import personnalites as PN
    chance = min(100, max(0, 25 + 40 * aptitude(c, "charisme", c.capitaine["nom"])
                          + f["confiance"] / 25 - 30 * ("felon" in f["traits"]) + PN.ouverture(f)))
    sujets = reste_a_decouvrir(_fiche_connue(c, f))
    if not sujets:
        return f"{nom} n'a plus rien à vous apprendre. Vous parlez d'autre chose." + rappel
    if n % 100 >= chance:
        return f"{nom} répond poliment, et regarde la porte." + rappel
    return f"{nom} se confie. {decouvrir(c, nom, sujets[n // 100 % len(sujets)])}" + rappel


# --- S'entraîner -------------------------------------------------------------------------------
def entrainements():
    return {"spatial": "Vol spatial (+3 g au lieu de +2)", "constitution": "Condition physique", **{k: x["nom"] for k, x in COMPETENCES.items()}}


def places_entrainement(c):
    return MENEURS + c.personnes() // 10


def en_formation(c):
    return [n for n, f in c.equipage.items() if f.get("entraine")]


def formation_vol(fiche):
    """Seule une attestation personnelle de service prouve le cursus suivi."""
    acte = fiche.get("service", {}).get("formation_vol")
    if (acte and fiche.get("personne_id") and acte.get("personne_id") == fiche["personne_id"]
            and isinstance(acte.get("date"), int) and acte.get("type") in FORMATION_G):
        return acte["type"]


def entrainer(c, noms, quoi):
    """Inscrit des gens à un entraînement du bord. Il avance chaque jour, et prend du temps sur leur service."""
    if quoi not in entrainements():
        raise Interdit("Entraînements : " + ", ".join(entrainements()) + ".")
    noms = [c._personne(n) for n in noms]
    if len(set(en_formation(c)) | set(noms)) > places_entrainement(c):
        raise Interdit(f"Pas plus de {places_entrainement(c)} personnes à l'entraînement en même temps.")
    if quoi == "spatial" and any(formation_vol(de(c, n)) == "spatial" for n in noms):
        raise Interdit("Cette personne a déjà la formation au vol spatial.")
    for n in noms:
        de(c, n)["entraine"] = {"quoi": quoi, "reste": JOURS_ENTRAINEMENT.get(quoi, 30)}


def cesser(c, nom):
    c.equipage[c._personne(nom)].pop("entraine", None)


def journee(c):
    """Un jour d'entraînement pour ceux qui y sont inscrits."""
    from . import biographies as BIO, horloge
    for n in en_formation(c):
        f = de(c, n)
        e = f["entraine"]
        if f.get("repos", 0) > c.jour:
            continue
        if e["quoi"] == "spatial" and not BIO.disponible(c, n):
            continue
        e["reste"] -= 1
        if e["reste"] > 0:
            continue
        del f["entraine"]
        k = e["quoi"]
        if k == "spatial":
            f["vol"] = "spatial"
            f.setdefault("service", {"depuis": 1, "missions": 0, "eclats": 0, "blessures": 0})["formation_vol"] = {
                "personne_id": f["personne_id"], "date": horloge.instant_du_pas(c), "type": k}
        elif k == "constitution":
            f["constitution"] = min(95, f["constitution"] + 3)
        else:
            maitre = max((x["competences"][k] for m, x in toutes(c) if m != n), default=0)  # sans meilleur que soi, on progresse peu
            ecart = 1 - f["competences"][k] / 1000
            f["competences"][k] = min(1000, round(f["competences"][k] + GAIN * ecart * (1.5 if maitre > f["competences"][k] else 0.6) * (0.5 + f["intelligence"] / 100)))
        c.noter(f"{n} termine un entraînement : {entrainements()[k].split(' (')[0].lower()}.")


# --- Chaque mois -------------------------------------------------------------------------------
MANQUEMENTS = {"bagarre": "s'est battu dans une coursive", "ivresse": "a pris son quart en état d'ivresse", "vol": "s'est servi dans la réserve", "insolence": "a refusé un ordre devant témoins", "absence": "n'a pas pris son quart"}
OUBLI = 60          # jours après lesquels un manquement ne se punit plus


def manquements(c):
    """[{nom, sorte, texte, jour}] : ce que l'on peut encore punir."""
    c.vie["manquements"] = [m for m in c.vie.get("manquements", []) if m["nom"] in c.equipage and c.jour - m["jour"] <= OUBLI]
    return c.vie["manquements"]


def mois(c):
    """Les idées travaillent, les caractères se montrent, le second observe, et le lit médical soigne aussi les têtes."""
    statut, soigne = c.allegeance["statut"], c.postes.get("medecin") or any(f["specialite"] == "medecine" for f in c.equipage.values())
    for n in list(c.equipage):
        f = de(c, n)
        f["confiance"] = min(1000, max(0, f["confiance"] + IDEES[f["idee"]][statut]))
        tirage = _t(c, n, "mois", c.jour)
        tenue = 1.5 - c.vie.get("discipline", 50) / 100  # un bord tenu fait moins d'écarts, un bord lâché en fait plus
        if tirage % 1000 < (8 + somme(f, "ecart") * (1.5 if c.vie["fatigue"] > 50 else 1)) * tenue:
            sorte = list(MANQUEMENTS)[tirage // 1000 % len(MANQUEMENTS)]
            if sorte == "vol" and "objets" in c.vie.get("quarts", {}):  # le stock baisse ; on ne l'apprend que si quelqu'un l'a vu
                from . import equite as EQ
                EQ.voler(c, n, None, tirage // 10000)
            else:
                texte = f"{n} {MANQUEMENTS[sorte]}"
                manquements(c).append({"nom": n, "sorte": sorte, "texte": texte, "jour": c.jour})
                c.noter(texte + ". À vous de voir : punir, ou laisser passer.")
        for s in list(f["sante"]):
            if s == "depression" and "sante" in reste_a_decouvrir(f):
                continue  # on ne soigne pas ce que personne n'a vu
            if soigne and SANTE[s].get("soin") and tirage // 10**6 % 12 < 3 * aptitude(c, "soins") + 1:
                f["sante"].remove(s)
                f["decouvert"] = [d for d in f["decouvert"] if d["sujet"] != "sante" or d.get("destinataire")]
                c.noter(f"{n} va mieux. On en parle peu, et tout le monde l'a vu.")
    observe = c.postes.get("second")
    if observe and c.equipage[observe]["confiance"] >= 300:
        # En quarts actifs, le second rapporte ses observations à un entretien.
        prive = "quarts" in c.vie
        sujets_exclus = {"sante"} | CONFIDENCES | ({"constitution"} if prive else set())
        def a_decouvrir(n):
            fiche = de(c, n)
            sujets = reste_a_decouvrir(_fiche_connue(c, fiche, observe) if prive else fiche)
            return [s for s in sujets if s not in sujets_exclus]
        autres = {n: sujets for n in sorted(c.equipage) if n != observe
                  and (sujets := a_decouvrir(n))}
        if autres:
            n = tuple(autres)[_t(c, observe, "observe", c.jour) % len(autres)]
            sujets = autres[n]
            decouvrir(c, n, sujets[_t(c, n, "observe", c.jour) % len(sujets)], observe,
                     observation_officier=prive)
