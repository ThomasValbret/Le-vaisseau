"""D'où viennent les gens, ce qu'ils attendent, et ce qu'ils viennent en dire au capitaine.

Chacun a un ou deux morceaux d'histoire : un deuil, un mariage prévu, une faim ancienne. Ils pèsent sur ce que la personne
voudrait voir décider, à côté du caractère et de la santé. Si la porte du capitaine est ouverte, ceux que la décision touche
viennent plaider, souvent les uns contre les autres. Décider contre quelqu'un coûte ; décider sans l'avoir écouté coûte plus.

Les situations écrites ici disent dans `pour` ce que chaque choix sert ; VOIX le dit pour les missions déjà écrites. Ailleurs,
on ne plaide que sur ce qui se voit d'avance : se battre, ou prendre.
"""
from . import personnes as PE
from . import identifiants as IDS
from . import psyche as PSY
from . import vie as V
from .histoire import tirage
from .vaisseau import Interdit

# Ce qu'une décision peut servir, ou sacrifier.
CAUSES = ("secourir", "rentrer", "prudence", "gain", "verite", "devoir", "morts", "clemence")

# age : à partir de quand on peut l'avoir vécu. tient : ce que l'on en garde, par cause. dit : comment la personne le raconte.
# marque : ce que cela change ailleurs (choc : combats et morts ; usure : isolement ; faim : peur de manquer). delai : un évènement attendu.
HISTOIRES = {
    "mere_perdue": {"age": 20, "tient": {"secourir": 1.4, "morts": 0.8}, "marque": {"usure": 1.1}, "resume": "Sa mère est morte dans un vaisseau en panne, retrouvé trop tard.",
                    "dit": "Le moteur du vaisseau de ma mère a lâché, puis l'air a manqué. On l'a retrouvée six mois trop tard. Personne n'avait répondu à l'appel."},
    "mariage": {"age": 20, "tient": {"rentrer": 1.4, "prudence": 0.5}, "delai": (25, 160), "resume": "Un mariage l'attend au retour.",
                "dit": "On m'attend à terre. La date est fixée, la salle est payée, et j'ai promis d'être là."},
    "naissance": {"age": 20, "tient": {"rentrer": 1.2, "prudence": 0.7}, "delai": (30, 200), "resume": "Un enfant va naître à terre.",
                  "dit": "Mon enfant va naître. Je voudrais qu'il me connaisse autrement qu'en photo."},
    "parent_malade": {"age": 28, "tient": {"rentrer": 1.3, "gain": 0.4}, "delai": (40, 260), "resume": "Son père est malade, et le sait condamné.",
                      "dit": "Mon père est malade. Chaque jour de plus ici, c'est un jour de moins avec lui."},
    "sauve": {"age": 22, "tient": {"secourir": 1.3, "prudence": -0.3}, "resume": "A passé neuf jours dans une capsule avant qu'un équipage se détourne.",
              "dit": "J'ai passé neuf jours dans une capsule. Un cargo s'est détourné sans rien savoir de moi. C'est pour cela que je vous parle."},
    "sauvetage_rate": {"age": 26, "tient": {"prudence": 1.4, "secourir": -0.5}, "marque": {"choc": 1.2}, "resume": "A perdu trois camarades dans un sauvetage inutile.",
                       "dit": "Nous y sommes allés, une fois. Il n'y avait plus personne à sauver, et nous avons perdu trois des nôtres."},
    "faim": {"age": 18, "tient": {"prudence": 0.8, "secourir": 0.4, "gain": 0.4}, "marque": {"faim": 0.25}, "resume": "A connu la faim, enfant, dans un habitat sous blocus.",
             "dit": "Chez moi, pendant le blocus, on comptait les bouchées. Je sais ce que vaut une réserve, et ce que vaut une porte qui s'ouvre."},
    "guerre": {"age": 24, "tient": {"prudence": 0.9, "clemence": 0.9}, "marque": {"choc": 1.3}, "resume": "A combattu, et n'en parle pas.",
               "dit": "J'ai fait la guerre. On m'avait dit que ce serait court, et que c'était nécessaire."},
    "frere_pirate": {"age": 20, "tient": {"clemence": 1.4}, "resume": "Son frère est parti chez les pirates.",
                     "dit": "Mon frère est parti avec eux. Ce n'était pas un monstre. Il devait de l'argent."},
    "victime_pirates": {"age": 20, "tient": {"clemence": -1.3, "devoir": 0.4}, "marque": {"choc": 1.15}, "resume": "Son premier vaisseau a été pris par des pirates.",
                        "dit": "Mon premier bord a été pris. Nous étions quatorze. Ils en ont relâché deux."},
    "dette": {"age": 21, "tient": {"gain": 1.3, "rentrer": -0.3}, "resume": "Rembourse la dette de ses parents.",
              "dit": "Je paie encore la dette de mes parents. Une prime, pour moi, ce n'est pas du confort."},
    "faux_rapport": {"age": 26, "tient": {"verite": 1.4, "devoir": -0.2}, "resume": "A signé un jour un faux rapport d'accident.",
                     "dit": "J'ai signé un faux rapport, une fois. On me l'avait demandé poliment. J'y pense encore."},
    "radie": {"age": 28, "tient": {"devoir": 1.2, "prudence": 0.4}, "resume": "A failli perdre sa place pour une désobéissance.",
              "dit": "J'ai désobéi une fois, pour de bonnes raisons. J'ai mis six ans à retrouver un bord."},
    "station": {"age": 18, "tient": {"rentrer": -0.6, "secourir": 0.5}, "marque": {"usure": 0.8}, "resume": "A grandi dans une station, et n'a vu la Terre que deux fois.",
                "dit": "J'ai grandi dans une station. Là-bas, quand une alarme sonne, tout le monde y va. On ne demande pas qui c'est."},
    "corps_perdu": {"age": 24, "tient": {"morts": 1.5, "verite": 0.4}, "resume": "Le corps de sa sœur n'a jamais été rendu.",
                    "dit": "On ne nous a jamais rendu ma sœur. Juste une lettre. Vous ne savez pas ce que c'est, une lettre."},
    "contamination": {"age": 24, "tient": {"prudence": 1.3, "secourir": -0.3}, "resume": "A survécu à une quarantaine de quatre mois.",
                      "dit": "Quatre mois de quarantaine. Nous étions vingt au début. Il suffit d'une personne qui dit que ce n'est rien."},
}
ENSEMBLE = (("mariage", "naissance"), ("frere_pirate", "victime_pirates"), ("sauve", "sauvetage_rate"), ("parent_malade", "mere_perdue"))   # pas les deux à la fois

CARACTERE = {"genereux": {"secourir": 0.4}, "courageux": {"secourir": 0.3, "prudence": -0.4}, "craintif": {"prudence": 0.6}, "avare": {"gain": 0.6}, "discipline": {"devoir": 0.4},
             "protecteur": {"secourir": 0.3, "prudence": 0.2}, "loyal": {"devoir": 0.2}, "rancunier": {"clemence": -0.4}, "colerique": {"clemence": -0.2}}

PORTES = {"ouverte": "tout le monde peut venir vous voir", "second": "le second choisit qui vous dérange", "fermee": "personne ne vient"}
TOUCHE = 0.6            # à partir de là, une décision vaut la peine d'en parler
AU_PLUS = 3             # personnes qui plaident pour une même décision
RESERVE = 300           # confiance sous laquelle on ne vient plus rien vous dire
REPIT = 9               # jours entre deux demandes personnelles
ATTENTE = 12            # jours pendant lesquels une demande attend sa réponse


def _t(c, nom, *cles):
    return tirage(c.graine, "passe", nom, *cles)


def _etat(c):
    return c.vie.setdefault("passes", {"porte": "ouverte", "gens": {}, "demandes": [], "promesses": []})


def _lire(c):
    return c.vie.get("passes", {})


def porte(c):
    return _lire(c).get("porte", "ouverte")


def regler_porte(c, comment):
    if comment not in PORTES:
        raise Interdit("La porte : " + ", ".join(PORTES) + ".")
    if comment == "second" and not c.postes.get("second"):
        raise Interdit("Il faut un second pour filtrer les visites.")
    _etat(c)["porte"] = comment
    return f"Votre porte : {PORTES[comment]}."


# --- D'où l'on vient --------------------------------------------------------------------------
def histoires(c, nom):
    """Un ou deux morceaux de vie, toujours les mêmes pour la même personne, moins ce qui s'est achevé."""
    connu = _lire(c).get("gens", {}).get(nom, {})
    recits = connu["histoires"] if "histoires" in connu else _imaginer(c, nom)
    return [k for k in recits if k not in connu.get("finies", ())]


def _imaginer(c, nom):
    """Le tirage évite ce que d'autres ont déjà vécu à bord, tant qu'il reste autre chose."""
    f = PE.de(c, nom)
    enfant = (c.vie.get("familles") or {}).get("enfants", {}).get(nom)
    if enfant and enfant.get("personne_id") and enfant["personne_id"] == f.get("personne_id"):
        # Cette enfance s'est déroulée dans la partie. Ne pas tirer une
        # autre enfance, une guerre ou des parents fictifs à l'engagement.
        return []
    prises = [k for n, x in _lire(c).get("gens", {}).items() if n != nom and n in c.equipage for k in x.get("histoires", ())]
    possibles = [k for k, x in HISTOIRES.items() if c.age(f) >= x["age"]]
    if not possibles:
        return []
    possibles = [k for k in possibles if k not in prises] or possibles
    r = []
    for i in range(1 + _t(c, nom, "combien") % 2):
        k = possibles[_t(c, nom, "lequel", i) % len(possibles)]
        if k not in r and not any({k, x} == set(p) for x in r for p in ENSEMBLE):
            r.append(k)
    return r


def attribuer(c, nom):
    """Fixe le passé de la personne sans le révéler ni déclencher de demande."""
    e = _etat(c)["gens"].setdefault(nom, {"connues": [], "finies": [], "dates": {}})
    if "histoires" not in e:
        e["histoires"] = _imaginer(c, nom)
    from . import personnalites as PN
    if nom in c.equipage:
        PN.initialiser(c, nom, c.equipage[nom], e["histoires"])
    return e


def preparer(c, *, creation=False):
    """Même ordre que la journée du bord, avant toute lecture ou confidence."""
    from . import personnalites as PN
    PN.initialiser(c, c.capitaine["nom"], c.capitaine)
    for nom in sorted(c.equipage):
        attribuer(c, nom)
    if creation:
        from . import biographies
        biographies.formation_initiale(c)


def _gens(c, nom):
    """Le calendrier et les entretiens gardent la charge des échéances."""
    e = attribuer(c, nom)
    for k in histoires(c, nom):
        if "delai" in HISTOIRES[k] and k not in e["dates"]:
            mini, maxi = HISTOIRES[k]["delai"]
            e["dates"][k] = c.jour + mini + _t(c, nom, "date", k) % (maxi - mini)
    return e


def marque(c, nom, quoi, neutre=1):
    """Ce que le passé change ailleurs : multiplie un choc ou une usure, ajoute à la peur de manquer."""
    r = neutre
    for k in histoires(c, nom) if nom in c.equipage else ():
        x = HISTOIRES[k].get("marque", {}).get(quoi)
        if x is not None:
            r = r * x if neutre else r + x
    return r


def _cles_connues(c, e):
    ident = IDS.personne(c)
    privees = e.get("connues_par_id", {}).get(ident, ()) if ident is not None else ()
    return list(dict.fromkeys([*e.get("connues", ()), *privees]))


def reprendre_identites(c):
    """Migration à la reprise, jamais à la consultation.

    Les adresses historiques du bord étaient réservées. Ne réattribuer
    que les confidences du capitaine sauvegardé dont l'adresse n'est pas
    ambiguë ; garder les autres entrées comme archives non attribuées.
    Les anciennes audiences sans destinataire attesté restent invisibles.
    """
    nom, ident = c.capitaine["nom"], IDS.personne(c)
    unique = (ident is not None and nom not in c.equipage
              and nom not in c.perso.get("absents", {})
              and nom not in c.vie.get("adresses_quittees", ())
              and not any(a["nom"] == nom for a in c.anciens))
    for e in _lire(c).get("gens", {}).values():
        anciennes = e.pop("connues_par", None)
        if anciennes is None:
            continue
        if unique and nom in anciennes:
            connues = e.setdefault("connues_par_id", {}).setdefault(ident, [])
            connues[:] = list(dict.fromkeys([*connues, *anciennes[nom]]))
        # Ne jamais réexaminer ces entrées lors d'une nouvelle succession.
        e.setdefault("connues_par_heritees", {}).update(anciennes)
    for collection in ("demandes", "promesses"):
        for d in _lire(c).get(collection, ()):
            if "destinataire" not in d:
                # Aucun nom de destinataire dans les anciens fichiers.
                # Une relève antérieure interdit de supposer le titulaire.
                d["destinataire"] = ident if unique and not c.anciens else None
                d["auteur"] = IDS.personne(c, d["nom"])
    s = (c.mission or {}).get("audiences")
    if s and "capitaine_id" not in s:
        s["capitaine_id"] = ident if unique and s.get("capitaine") == nom else None


def connaitre(c, nom, cle, *, prive=False):
    e = _gens(c, nom)
    if prive:
        if cle in _cles_connues(c, e):
            return False
        ident = IDS.personne(c)
        if ident is None:
            raise Interdit("Le destinataire de cette confidence n'est pas identifié.")
        e.setdefault("connues_par_id", {}).setdefault(ident, []).append(cle)
        return True
    if cle not in e["connues"]:
        e["connues"].append(cle)
        return True
    return False


def se_raconter(c, nom):
    """En tête à tête, quelqu'un qui vous fait confiance finit par parler de lui. Rend la phrase, ou une chaîne vide."""
    if nom not in c.equipage or c.equipage[nom]["confiance"] < 450:
        return ""
    reste = [k for k in histoires(c, nom) if k not in _cles_connues(c, _gens(c, nom))]
    if not reste or _t(c, nom, "confie", c.jour) % 100 >= 50:
        return ""
    connaitre(c, nom, reste[0], prive=True)
    texte = HISTOIRES[reste[0]]["dit"]
    from . import temoignages as TEM
    TEM.recevoir_document_prive(c, "confidences", nom, "histoire_personnelle",
                               texte, nom, "entretien individuel")
    return f" Puis : « {texte} »"


# --- Plaider ----------------------------------------------------------------------------------
# Les missions déjà écrites : ce que chaque choix veut dire pour qui l'entend, et la phrase pour le demander.
VOIX = {
    "Lire les 1 312 noms devant tous": ({"verite": 1, "morts": 1}, "Lisez-les tous. Douze familles attendent d'entendre un nom."),
    "Lire l'ancienne liste": ({"verite": -1, "morts": -0.8, "gain": 0.6}, "Lisez l'ancienne. Un préfet reconnaissant, cela sert à tout le bord."),
    "Remettre la vraie liste au préfet, sans la lire": ({"verite": 0.2, "devoir": 0.7}, "Remettez-la, et laissez-le faire. Nous portons des messages, rien de plus."),
    "Avouer, et lui dire qui l'a demandé": ({"verite": 1}, "Dites-lui. Un mensonge avoué tôt pèse moins lourd."),
    "Se taire": ({"verite": -0.8, "prudence": 0.6}, "Ne dites rien. Elle descend dans quelques jours, et nous, nous restons."),
    "La maintenir en vie sur le lit médical": ({"secourir": 1, "prudence": 0.4}, "Ne la lâchez pas. On ne laisse pas quelqu'un partir quand il reste une chance."),
    "Demander le remède par radio, au risque de révéler sa présence": ({"secourir": 0.8, "prudence": -1}, "Appelez. Quelqu'un, quelque part, entendra."),
    "Ne rien faire et consigner les faits": ({"secourir": -0.6, "devoir": -0.8, "prudence": -0.4}, ""),
    "Refuser de livrer Jun sans preuve": ({"clemence": 0.8, "verite": 0.8, "devoir": 0.2}, "Ne livrez personne sans preuve. Demain, ce pourrait être n'importe qui d'entre nous."),
    "Laisser Mars l'interroger": ({"clemence": -0.6, "devoir": 0.5, "prudence": 0.5}, "Laissez-les poser leurs questions. Refuser, c'est nous accuser tous."),
    "Comparer les sceaux avec l'archive du bord": ({"verite": 0.8, "rentrer": -0.3}, "Vérifiez. On m'a déjà fait signer quelque chose trop vite."),
    "Attendre une confirmation de la Terre": ({"verite": 0.6, "devoir": 0.8, "rentrer": -1}, "Attendez la confirmation. Un ordre douteux, on le fait répéter."),
    "Croire le second message": ({"verite": -1, "rentrer": 0.9, "devoir": 0.2}, "La signature est bonne. Livrons ce message, et rentrons."),
    "Annoncer l'accord et révéler le faux": ({"verite": 1, "prudence": -0.6}, "Dites tout. Un faux que l'on tait resservira."),
    "Annoncer l'accord et taire le faux": ({"verite": -0.8, "prudence": 0.6, "gain": 0.4}, "Annoncez l'accord, et gardez le reste. Vénus a le bras long."),
    "Annoncer que les ports restent à la Terre": ({"devoir": 0.6, "verite": -0.4}, "Lisez ce que l'on vous a transmis. Ce n'est pas à nous de choisir."),
    "Avouer que vous avez deux versions et que vous doutez": ({"verite": 1, "devoir": -0.4}, "Dites-leur que vous doutez. C'est la seule chose vraie que nous ayons."),
    "Le laisser tout dire": ({"verite": 1, "morts": 0.8}, "Laissez-le parler. Les familles de Pallas ont droit à ce qu'il sait."),
    "Lui conseiller de taire son geste": ({"verite": -1, "clemence": 0.7}, "Protégez-le. Il a obéi à un ordre, et il va porter cela toute sa vie."),
    "Prévenir l'Aurore et l'ONU": ({"devoir": 0.9, "clemence": -0.7}, "Prévenez-les. J'ai payé cher pour savoir ce que coûte un silence de ce genre."),
    "Chercher qui c'est, puis vous taire": ({"clemence": 0.9, "devoir": -0.8}, "Trouvez qui c'est, et laissez-lui sa chance. Personne ne monte là-dedans par jeu."),
    "Lui céder vos pièces de rechange": ({"secourir": 1, "prudence": -0.6, "rentrer": -0.5, "gain": -0.6}, "Donnez-leur les pièces. Une panne loin de tout, je sais comment cela finit."),
    "Promettre de tout dire à la Terre": ({"verite": 1, "devoir": 0.3}, "Promettez de tout dire. Neuf mille familles ont le droit de compter les années."),
    "Promettre de n'en parler à personne": ({"verite": -1, "clemence": 0.3}, "Gardez cela pour nous. Ils ne peuvent plus rien y changer."),
    "Dire tout ce que vous avez vu": ({"verite": 1}, "Dites tout. Les images fausses sont déjà assez nombreuses."),
    "Dire seulement que le départ fut beau": ({"verite": -0.8, "clemence": 0.3}, "Dites qu'il était beau. C'est ce qu'ils garderont."),
}


def causes(choix):
    """{cause: ce que ce choix lui donne}. Écrit pour ce choix, ou déduit du peu que l'on en sait avant de le faire :
    se battre et prendre. Les autres effets sont des suites, et personne à bord ne les connaît."""
    if "pour" in choix:
        return choix["pour"]
    if choix["texte"] in VOIX:
        return VOIX[choix["texte"]][0]
    dur = "combat" in choix or "assaut" in choix
    r = {"prudence": -1.0 * dur, "clemence": -0.6 * dur, "gain": 1.0 * (choix.get("effets", {}).get("butin", 0) > 0)}
    return {k: x for k, x in r.items() if x}


def _demande(choix):
    texte = choix["texte"]
    if texte in VOIX:
        return VOIX[texte][1]         # vide : personne à bord ne le demanderait
    if "demande" in choix:
        return choix["demande"]
    return f"Si vous me demandez mon avis : {texte[0].lower()}{texte[1:]}."


def _tient(c, nom):
    """{cause: poids} pour cette personne, et la part qui vient de son histoire."""
    poids, sources = {}, {}
    for k in histoires(c, nom):
        for cause, x in HISTOIRES[k]["tient"].items():
            poids[cause] = poids.get(cause, 0) + x
            sources.setdefault(cause, []).append((abs(x), k))
    fiche = PE.de(c, nom)
    for t in fiche["traits"]:
        for cause, x in CARACTERE.get(t, {}).items():
            poids[cause] = poids.get(cause, 0) + x
    from . import personnalites as PN
    for cause, x in PN.poids_decision(fiche).items():
        poids[cause] = poids.get(cause, 0) + x
    return poids, sources


def avis(c, nom, choix):
    """(meilleur choix, ce que chaque choix lui vaut par rapport à la moyenne, l'histoire qui l'explique ou None)."""
    poids, sources = _tient(c, nom)
    tous = [causes(x) for x in choix]
    notes = [sum(poids.get(k, 0) * x for k, x in y.items()) for y in tous]
    moyenne = sum(notes) / len(notes)
    ecarts = [n - moyenne for n in notes]
    i = max(range(len(notes)), key=lambda j: ecarts[j])
    apport = {}                      # quelle histoire pousse vers ce choix-là plutôt que vers les autres
    for cause, xs in sources.items():
        ici = tous[i].get(cause, 0) - sum(y.get(cause, 0) for y in tous) / len(tous)
        for _, k in xs:
            apport[k] = apport.get(k, 0) + HISTOIRES[k]["tient"][cause] * ici
    k = max(apport, key=apport.get, default=None)
    # Les convictions peuvent déplacer la préférence. Si elle reste celle
    # d'un souvenir précis, son enjeu personnel compte aussi pour la prise
    # de parole. Garder l'ordre des options et la somme nulle des écarts.
    if k and 0 < ecarts[i] < apport[k]:
        vecu = [sum(HISTOIRES[k]["tient"].get(a, 0) * v for a, v in offre.items())
                for offre in tous]
        if vecu[i] == max(vecu):
            echelle = apport[k] / ecarts[i]
            ecarts = [v * echelle for v in ecarts]
    return i, ecarts, k if k and apport[k] >= 0.3 else None


def _ouverts(c):
    if c.etape().get("prive"):   # ce qui se dit porte fermée ne se plaide pas
        return []
    return [(i, x) for i, (x, obstacle) in enumerate(c.choix()) if not obstacle]


def _cle(c):
    return f"{c.mission['contenu']['id']}|{c.mission['etape']}|{c.mission.get('depart', 0)}"


def plaideurs(c):
    """[{nom, choix, texte, dit}] : ceux qui viennent vous voir avant cette décision. La liste est faite une fois."""
    if not c.mission or not c.etape() or not c.etape().get("choix"):
        return []
    s = c.mission.get("audiences")
    if s and s["cle"] == _cle(c):
        return audiences_recues(c)
    ouverts, comment, tous = _ouverts(c), porte(c), []
    if len(ouverts) >= 2 and comment != "fermee":
        for nom in sorted(c.equipage):
            i, ecarts, k = avis(c, nom, [x for _, x in ouverts])
            f = c.equipage[nom]
            timide = 0.3 * ("modeste" in f["traits"]) + 0.3 * ("craintif" in f["traits"])
            if k and _demande(ouverts[i][1]) and ecarts[i] >= TOUCHE + timide and f["confiance"] >= RESERVE and f.get("repos", 0) <= c.jour:
                tous.append((ecarts[i], nom, i, k))
    tous.sort(key=lambda x: (-x[0], x[1]))
    if comment == "second":          # il ne dérange que pour l'essentiel, et pas contre lui-même
        second = c.postes.get("second")
        tous = [x for x in tous if x[1] == second or c.equipage[x[1]]["confiance"] >= 450][:1]
    dites, uniques = set(), []       # une même histoire ne se raconte pas deux fois
    for x in tous:
        if x[3] not in dites:
            dites.add(x[3])
            uniques.append(x)
    tous, gardes = uniques, []       # d'abord une voix par avis, puis les plus touchés
    for x in tous:
        if x[2] not in {y[2] for y in gardes}:
            gardes.append(x)
    gardes = (gardes + [x for x in tous if x not in gardes])[:AU_PLUS]
    gens, premiers = [], {}
    for _, nom, i, k in gardes:
        n, x = ouverts[i]
        connaitre(c, nom, k, prive=True)
        demande = f"Je vous demande la même chose que {premiers[n]}." if n in premiers else _demande(x)
        premiers.setdefault(n, nom)
        dit = HISTOIRES[k]["dit"] + " " + demande
        gens.append({"nom": nom, "choix": n, "texte": x["texte"], "dit": dit})
        from . import temoignages as TEM
        TEM.recevoir_document_prive(c, "confidences", nom, "plaidoyer", dit, nom, "audience")
    c.mission["audiences"] = {"cle": _cle(c), "gens": gens, "capitaine": c.capitaine["nom"],
                             "capitaine_id": IDS.personne(c),
                             "auteurs": {x["nom"]: IDS.personne(c, x["nom"]) for x in gens}}
    if gens:
        c.noter(("Vient" if len(gens) == 1 else "Viennent") + " vous parler avant votre décision : " + ", ".join(x["nom"] for x in gens) + ".")
    return gens


def audiences_recues(c):
    """Lecture pure : une audience adressée au prédécesseur n'est pas réentendue."""
    s = (c.mission or {}).get("audiences") or {}
    ident = IDS.personne(c)
    if ident is None or s.get("capitaine_id") != ident:
        return []
    return s.get("gens", [])


def juger(c, numero):
    """Après la décision, et avant ses effets : chacun la mesure à ce qu'il porte. numero : le choix, compté à partir de zéro."""
    ouverts = _ouverts(c)
    rangs = [n for n, _ in ouverts]
    if len(ouverts) < 2 or numero not in rangs:
        return []
    recus = plaideurs(c)
    auteurs = (c.mission.get("audiences") or {}).get("auteurs", {})
    # Le témoignage subsiste après un départ, mais aucune conséquence
    # relationnelle ne doit s'appliquer à un autre titulaire ou homonyme.
    entendus = {}
    for x in recus:
        nom = IDS.membre(c, auteurs.get(x["nom"]))
        if nom is not None:
            entendus[nom] = x["choix"]
    dits = []
    for nom in sorted(c.equipage):
        i, ecarts, k = avis(c, nom, [x for _, x in ouverts])
        x = ecarts[rangs.index(numero)]
        if not k or max(ecarts) - min(ecarts) < TOUCHE or abs(x) < 0.25:
            continue
        points = round(min(25, 14 * x) if x > 0 else max(-40, 22 * x))
        if points < 0:
            points = round(points * (0.6 if nom in entendus else 1.2 if porte(c) == "fermee" else 1))
        V._confiance(c, [nom], points)
        PSY.secouer(c, nom, points / 5)
        if nom in entendus:
            dits.append(f"{nom} " + ("vous remercie d'un signe de tête." if entendus[nom] == numero else "n'a pas obtenu ce qu'il fallait, mais vous l'avez écouté·e." if points > -15 else "sort sans un mot. Cette décision restera entre vous."))
    noms = sorted(entendus)
    for j, a in enumerate(noms):     # ils se sont affrontés devant vous
        for b in noms[j + 1:]:
            if entendus[a] != entendus[b]:
                V.lier(c, a, b, -4, "veillee")
    c.mission.pop("audiences", None)
    return dits


# --- Ce que l'on trouve en route ----------------------------------------------------------------
def _ch(texte, demande, pour, *suites, **plus):
    """suites : (chances sur cent, ce qui arrive, effets). Le sort est tiré au départ ; la page ne le montre pas.
    detour : (jours d'approche, où l'on va). On y va vraiment, avec les ergols que cela coûte, et l'on n'apprend la suite que sur place."""
    return {"texte": texte, "demande": demande, "pour": pour, "suites": suites, **plus}


SITUATIONS = {
    "detresse": ("Un signal de détresse, très faible, à deux jours de votre route. La balise tourne depuis des semaines. {medecin} donne peu de chances de trouver quelqu'un en vie.", (
        _ch("Se détourner", "Allez voir. Même s'il n'y a plus personne, quelqu'un doit y aller.", {"secourir": 1, "rentrer": -1, "prudence": -0.4, "morts": 0.6},
            (18, "Deux personnes respirent encore dans le sas, serrées l'une contre l'autre. Elles ne lâchent pas la main qu'on leur tend.", {"service": 10, "bouches": 2, "rel": {"ONU": 3}}),
            (100, "Il n'y a plus d'air à bord depuis longtemps. Vous relevez les noms, et vous éteignez la balise.", {"service": 3, "choc_moral": 5}), detour=(2, "la balise")),
        _ch("Relayer le signal et garder le cap", "On nous attend. Relayez l'appel, quelqu'un de plus proche ira.", {"secourir": -0.5, "rentrer": 0.8, "prudence": 0.4, "devoir": 0.4},
            (35, "Un remorqueur répond qu'il s'en charge. Vous n'aurez jamais la suite.", {}), (100, "Personne ne répond à votre relais. La balise s'éteint le surlendemain.", {"choc_moral": 3})),
        _ch("Garder le cap et ne rien écrire", "Personne ne saura. Nous n'avons pas les moyens d'un détour.", {"secourir": -1, "rentrer": 0.8, "verite": -1, "devoir": -0.6},
            (100, "Le journal de bord ne dit rien. À table, on parle d'autre chose, un peu trop fort.", {"service": -2, "choc_moral": 4})))),
    "epave": ("Une épave dérive près de votre route. Le registre la dit perdue avec onze personnes. Sa soute est encore fermée.", (
        _ch("Ramener les corps", "Ramenez-les. Il y a onze familles qui n'ont reçu qu'une lettre.", {"morts": 1, "rentrer": -0.6, "gain": -0.3},
            (100, "Onze housses dans la soute froide. Personne ne siffle plus en travaillant, et personne ne regrette.", {"service": 6, "rel": {"ONU": 3}, "choc_moral": 3}), detour=(1, "l'épave")),
        _ch("Prendre la cargaison", "Ce qui est dans cette soute ne sert plus à personne. À nous, si.", {"gain": 1, "morts": -0.9, "prudence": -0.3, "devoir": -0.3},
            (70, "Des pièces, en bon état. Quelqu'un a refermé les yeux du capitaine avant de sortir.", {"butin": 900}), (100, "La soute était vide. Vous n'êtes pas les premiers.", {}), detour=(1, "l'épave")),
        _ch("Signaler sa position et passer", "Signalez-la, et rentrons.", {"rentrer": 0.6, "prudence": 0.4, "devoir": 0.4, "morts": -0.3}, (100, "Un accusé de réception, et un numéro de dossier.", {"service": 1})))),
    "quarantaine": ("Un petit habitat demande des médicaments. Il est en quarantaine : une fièvre, trente malades, aucun médecin.", (
        _ch("Livrer au sas, sans entrer", "Donnez-leur ce qu'on peut, à travers le sas. Nous ne sommes pas obligés d'entrer.", {"secourir": 0.6, "prudence": 0.2, "rentrer": -0.3},
            (100, "Une main gantée ramasse les caisses. On vous fait signe derrière la vitre.", {"service": 4, "medicaments": 3, "rel": {"ONU": 2}}), detour=(1.5, "l'habitat")),
        _ch("Envoyer quelqu'un soigner sur place", "Ils n'ont pas de médecin, et nous en avons. Laissez-nous y aller.", {"secourir": 1, "prudence": -1, "rentrer": -0.8},
            (75, "Une nuit et un jour sans dormir. Vingt-huit personnes s'en sortent.", {"service": 9, "medicaments": 5, "rel": {"ONU": 4}}),
            (100, "On les a soignés. La fièvre est remontée à bord avec l'équipe.", {"service": 7, "medicaments": 6, "malades": 2}), detour=(1.5, "l'habitat")),
        _ch("Ne pas approcher", "N'y allez pas. Une seule personne contaminée, et c'est nous qu'on laisse dehors.", {"secourir": -1, "prudence": 1, "rentrer": 0.4}, (100, "Ils ont remercié, poliment, comme on remercie quelqu'un qui n'est pas venu.", {"rel": {"ONU": -2}, "choc_moral": 3})))),
    "clandestin": ("On trouve quelqu'un derrière un panneau de la soute. Dix-sept ans, pas de papiers, et quatre jours sans manger.", (
        _ch("Garder l'enfant à bord jusqu'à l'arrivée", "C'est une bouche de plus, voilà tout. Nous avons tous eu dix-sept ans.", {"clemence": 0.8, "secourir": 0.7, "prudence": -0.4, "devoir": -0.4},
            (80, "Au bout d'une semaine, la cuisine n'a jamais été aussi propre.", {"bouches": 1}), (100, "Un matin, le coffre de la réserve est ouvert, et une portion manque. On vous regarde.", {"bouches": 2})),
        _ch("L'enfermer et prévenir les autorités", "Le règlement est clair. Si l'on commence à choisir, on ne s'arrête plus.", {"devoir": 0.9, "clemence": -0.8, "secourir": -0.3}, (100, "On vous attendra au quai. L'enfant ne pose plus de questions.", {"service": 3, "bouches": 1})),
        _ch("Le déclarer comme membre d'équipage", "Donnez-lui un nom sur le rôle. C'est une ligne, rien de plus.", {"verite": -0.8, "clemence": 1, "devoir": -0.8}, (100, "Vous écrivez une date de naissance. Elle tombe bien.", {"service": -1, "bouches": 1})))),
    "tempete": ("Le Soleil vient de cracher une tempête. Elle sera sur vous dans trois jours. Une station abandonnée peut servir d'abri, à deux jours.", (
        _ch("Se dérouter vers l'abri", "Prenez l'abri. Une dose reçue ne se rend pas.", {"prudence": 1, "rentrer": -0.9}, (100, "Dix-neuf heures dans une station noire. Quelqu'un a retrouvé un jeu de cartes, sans les rois.", {}), detour=(2, "la station abandonnée")),
        _ch("Continuer, tout le monde au centre du vaisseau", "Serrons-nous au milieu et passons. Nous l'avons déjà fait.", {"prudence": -0.6, "rentrer": 0.9, "devoir": 0.3},
            (65, "Dix-neuf heures les uns contre les autres. Les compteurs restent raisonnables.", {"fatigue": 8}), (100, "Les compteurs ont chanté toute la nuit. Deux personnes vomissent au matin.", {"fatigue": 12, "malades": 2})))),
    "deserteur": ("Une navette vous demande de l'aide. Le pilote avoue vite : il a quitté une bande de pirates cette nuit, avec leur carnet de rendez-vous.", (
        _ch("Le prendre sous votre protection", "Il a fait le plus difficile. Ne le renvoyez pas là-bas.", {"clemence": 1, "secourir": 0.5, "prudence": -0.3}, (100, "Il parle pendant six heures. Il connaît le nom de chacun de ceux qu'il a volés.", {"service": 4, "bouches": 1})),
        _ch("Le livrer avec son carnet", "Il paiera ce qu'il a fait. D'autres n'ont pas eu le choix de partir la nuit.", {"clemence": -1, "devoir": 0.7, "gain": 0.3}, (100, "On vous félicite. Il n'a pas demandé pourquoi.", {"service": 6, "credits": 400})),
        _ch("Garder le carnet et le laisser repartir", "Prenez le carnet. Le reste ne nous regarde pas.", {"clemence": 0.2, "gain": 0.7, "secourir": -0.6, "devoir": -0.4}, (100, "Sa navette a pour huit jours d'air. Il le savait en partant.", {"credits": 700, "choc_moral": 2})))),
    "proces_verbal": ("Un cargo a percuté une balise et tué deux techniciens. Son capitaine vous demande de signer que vous n'avez rien vu. Vos capteurs ont tout enregistré.", (
        _ch("Transmettre l'enregistrement", "Transmettez-le. Un faux, on le porte plus longtemps qu'un procès.", {"verite": 1, "devoir": 0.6, "morts": 0.6, "gain": -0.5, "rentrer": -0.3}, (100, "Deux familles auront une réponse. Le capitaine du cargo ne vous salue plus.", {"service": 6, "rel": {"ONU": 2}})),
        _ch("Signer, contre dédommagement", "Cela ne les ramènera pas. Et l'argent, lui, servira.", {"verite": -1, "gain": 1, "devoir": -0.8, "morts": -0.5}, (100, "La signature est belle. Vous l'avez soignée sans savoir pourquoi.", {"credits": 1200, "service": -4})),
        _ch("Dire que l'enregistrement est illisible", "Ne nous mêlons pas de cela. On nous attend.", {"verite": -0.6, "rentrer": 0.6, "prudence": 0.3}, (100, "Personne n'insiste. C'est presque pire.", {"service": -1})))),
    "obseques": ("Un vieux navigateur que tout le monde connaissait vient de mourir à bord d'un cargo voisin. Son équipage vous invite à la cérémonie, avant de le confier au vide.", (
        _ch("S'arrêter et y assister", "Une journée. On lui doit bien une journée.", {"morts": 1, "rentrer": -0.6, "devoir": -0.2}, (100, "Quarante personnes en silence dans une soute. Puis quelqu'un raconte une histoire drôle.", {"reconfort": 4}), detour=(1, "l'autre cargo")),
        _ch("Envoyer un message et garder le cap", "Un message suffira. Il aurait compris, lui, qu'on ait un horaire.", {"morts": -0.5, "rentrer": 0.7, "devoir": 0.5}, (100, "Votre message est lu pendant la cérémonie, entre deux autres.", {})))),
}
SOUVENT = 45            # voyages sur cent où l'on croise quelque chose
COURT = 3               # jours : en dessous, il ne se passe rien


def etape(c, duree):
    """Ce que l'on croisera pendant ce voyage, ou None. Chaque choix a déjà son sort, que personne ne connaît."""
    n = tirage(c.graine, "route", c.jour, len(c.journal))
    e = _etat(c)
    libres = [k for k in SITUATIONS if k not in e.get("vues", ())] or list(SITUATIONS)
    if duree < COURT or n % 100 >= SOUVENT:
        return None
    k = libres[n // 100 % len(libres)]
    e["vues"] = [*e.get("vues", ())][-5:] + [k]
    texte, choix = SITUATIONS[k]
    medecin = next((x for x in sorted(c.equipage) if c.equipage[x]["specialite"] == "medecine"), None)
    r = []
    for i, x in enumerate(choix):
        sort = tirage(c.graine, "sort", c.jour, k, i) % 100
        suite, effets = next((s, y) for seuil, s, y in x["suites"] if sort < seuil)
        y = {"texte": x["texte"], "demande": x["demande"], "pour": x["pour"], "suite": suite, "effets": dict(effets)}
        if "detour" in x:   # il faut y aller d'abord : la suite attend sur place
            y |= {"suite": "", "effets": {"detour": list(x["detour"])}, "sur_place": {"texte": suite, "effets": dict(effets)}}
        r.append(y)
    return {"moment": "route", "texte": texte.format(medecin=medecin or "Votre pilote"), "choix": r, "passe": k}


def appliquer(c, e):
    """Les effets propres à ces situations : des bouches de plus, des malades, un chagrin partagé."""
    dits, reste = [], max(1, c.mission["duree"] - c.mission["jours"]) if c.mission else 1
    if e.get("bouches") and "objets" in c.vie.get("quarts", {}):
        from . import objets_bord as OB
        pris = OB.consommer(c, "rations", e["bouches"] * reste)
        dits.append(f"D'ici à l'arrivée, il faudra compter {pris} rations de plus.")
    if e.get("medicaments") and "objets" in c.vie.get("quarts", {}):
        from . import objets_bord as OB
        dits.append(f"{OB.consommer(c, 'medicaments', e['medicaments'])} doses de médicaments en moins.")
    if e.get("fatigue"):
        c.vie["fatigue"] = min(100, c.vie["fatigue"] + e["fatigue"])
    if e.get("malades"):
        from . import infirmerie as INF
        from . import personnel as P
        noms = sorted(c.equipage, key=lambda n: _t(c, n, "malade", c.jour))[:e["malades"]]
        for n in noms:
            INF.marquer(c, n, P.repos(c, n, 5))
        dits.append(", ".join(noms) + (" sont malades." if len(noms) > 1 else " est malade."))
    for n in c.equipage:
        if e.get("choc_moral"):
            PSY.secouer(c, n, -e["choc_moral"] * marque(c, n, "choc"))
        if e.get("reconfort"):
            PSY.secouer(c, n, e["reconfort"])
    return dits


# --- Demander quelque chose pour soi --------------------------------------------------------------
DEMANDES = {
    "mariage": ("Je me marie le jour {date}. Pouvez-vous me promettre que nous serons à quai ce jour-là ?", "Promettre"),
    "naissance": ("Mon enfant doit naître vers le jour {date}. Pouvez-vous me promettre que nous serons à quai ?", "Promettre"),
    "parent_malade": ("Mon père a une mauvaise semaine. Est-ce que je peux prendre la radio, ce soir et demain soir ?", "Lui laisser la radio"),
    "dette": ("On me réclame deux cents crédits avant la fin du mois. Une avance sur ma solde, c'est possible ?", "Avancer 200 crédits"),
    "mere_perdue": ("C'est l'anniversaire de sa mort. Je voudrais une minute de silence, au changement de quart.", "Accorder la minute"),
    "corps_perdu": ("C'est aujourd'hui que ma sœur a disparu. Je voudrais ne pas travailler, juste aujourd'hui.", "Accorder la journée"),
    "guerre": ("Je dors mal en ce moment. Mettez-moi ailleurs qu'au poste de combat, si vous le pouvez, quelques semaines.", "Alléger son service"),
    "faim": ("Laissez-moi voir la réserve, de mes yeux. Je travaillerai mieux après.", "L'emmener voir la réserve"),
}
AVANCE = 200


def _adressee(c, demande):
    nom = demande["nom"]
    auteur, titulaire = IDS.personne(c, nom), IDS.personne(c)
    return (nom in c.equipage and titulaire is not None and auteur is not None
            and demande.get("destinataire", titulaire if not c.anciens else None) == titulaire
            and demande.get("auteur", auteur) == auteur)


def demandes(c):
    return [{"nom": d["nom"], "cle": d["cle"], "texte": DEMANDES[d["cle"]][0].format(date=d.get("date", "")), "oui": DEMANDES[d["cle"]][1], "reste": max(0, d["jour"] + ATTENTE - c.jour)}
            for d in _lire(c).get("demandes", ()) if _adressee(c, d)]


def repondre(c, nom, cle, oui):
    e = _etat(c)
    d = next((x for x in e["demandes"] if x["nom"] == nom and x["cle"] == cle), None)
    if d is None or not _adressee(c, d):
        raise Interdit("Cette demande n'attend plus de réponse.")
    if oui and cle == "dette":
        if c.credits < AVANCE:
            raise Interdit(f"Il vous faut {AVANCE} crédits.")
        c.credits -= AVANCE
        c.equipage[nom]["epargne"] = c.equipage[nom].get("epargne", 0) + AVANCE
    e["demandes"].remove(d)
    if not oui:
        V._confiance(c, [nom], -12)
        PSY.secouer(c, nom, -2)
        texte = f"Vous refusez. {nom} répond que c'est compris."
    else:
        V._confiance(c, [nom], 20)
        PSY.secouer(c, nom, 5)
        texte = f"Vous acceptez. {nom} vous remercie."
        if cle in ("mariage", "naissance"):
            e["promesses"].append({"nom": nom, "cle": cle, "date": d["date"],
                                    "auteur": IDS.personne(c, nom), "destinataire": IDS.personne(c)})
            texte = f"Vous promettez à {nom} d'être à quai le jour {d['date']}."
        elif cle == "mere_perdue":
            for n in c.equipage:
                PSY.secouer(c, n, 1)
        elif cle in ("corps_perdu", "parent_malade"):
            c.vie["fatigue"] = min(100, c.vie["fatigue"] + 1)       # d'autres prennent ses heures
        elif cle == "guerre":
            PSY._esprit(c, nom)["menage"] = True
    from . import biographies
    biographies.reponse(c, nom, d, oui)
    c.noter(texte)
    return texte


# Les proches à terre sont les relations déjà portées par le passé.
# Aucun nouveau parent, aucune présence au chevet ne sont déduits du quai.
NOUVELLES = {
    "naissance": ("naissance", "Ton enfant est né. Voici la première photo.", -4),
    "parent_malade": ("deces_parent", "Ton père est mort.", -14),
}


def _promesse(c, nom, engagement):
    from . import biographies, detours
    if (c.jour != engagement["date"] or engagement.get("auteur") != IDS.personne(c, nom)
            or not engagement.get("destinataire") or not biographies.disponible(c, nom)):
        return
    port = detours.port_amarrage(c)
    if port is None and not (c.vie.get("solaire") or {}).get("vol_solaire"):
        return  # Aucune preuve dans un sens ou dans l'autre.
    biographies.promesse(c, nom, engagement, port)
    if _adressee(c, engagement):
        V._confiance(c, [nom], 20 if port is not None else -45)


def _echeances(c, nom, e):
    """La date prévue passe indépendamment des déplacements et des nouvelles."""
    from . import horloge, temoignages as TEM
    for k, jour in list(e["dates"].items()):
        if c.jour < jour:
            continue
        del e["dates"][k]
        e["finies"].append(k)
        ident = IDS.personne(c, nom)
        engagement = next((p for p in _etat(c)["promesses"] if p["cle"] == k
                           and p.get("auteur") == ident and p["date"] == jour), None)
        if engagement:
            _etat(c)["promesses"].remove(engagement)
            _promesse(c, nom, engagement)
        if not ident:
            continue
        ref = f"passes:{k}:{ident}:{jour}"
        nature = NOUVELLES[k][0] if k in NOUVELLES else "date_mariage"
        TEM.fait(c, "passes", ref, nature, {"jour": jour, "personne": ident})
        if k in NOUVELLES:
            e.setdefault("courrier", []).append({
                "reference": ref, "cle": k, "jour": jour, "destinataire": ident,
                "source": "Proches à terre", "canal": "courrier familial",
                "emission": horloge.instant_du_pas(c), "texte": NOUVELLES[k][1]})


def remettre_courrier(c, nom):
    """Distribution privée au rythme choisi dans le service des transmissions."""
    from . import biographies, horloge, temoignages as TEM
    e = _lire(c).get("gens", {}).get(nom, {})
    attente = e.get("courrier")
    cadence = PSY.courrier(c)
    if not attente or cadence == "aucun" or not c.vaisseau.nombre("transmissions"):
        return 0
    sim = getattr(c, "bord3d", None)
    if sim is not None and not any(m.capable and m.objet.type == "transmissions"
                                  for m in sim.machines.values()):
        return 0
    if not biographies.disponible(c, nom):
        return 0
    date = horloge.instant_du_pas(c)
    delai = (7 if cadence == "semaine" else 1) * horloge.JOUR
    for pli in attente:
        if (pli["destinataire"] != IDS.personne(c, nom)
                or date < max(pli["emission"], e.get("derniere_remise", 0)) + delai):
            continue
        TEM.verser_document(c, "courrier", pli["reference"], NOUVELLES[pli["cle"]][0],
                            pli, destinataire=TEM.adresse_personnelle(c, nom))
        attente.remove(pli)
        e["derniere_remise"] = date
        biographies.nouvelle(c, nom, pli)
        PSY.secouer(c, nom, NOUVELLES[pli["cle"]][2])
        return 1
    return 0


def journee(c):
    from . import biographies, commandement
    e = _etat(c)
    # Une personne en formation à terre conserve son passé sans participer à la vie du bord.
    e["gens"] = {n: x for n, x in e["gens"].items()
                 if n in c.equipage or n in c.perso["absents"] or n == c.capitaine["nom"]}
    e["promesses"] = [p for p in e["promesses"] if p["nom"] in c.equipage]
    for n in sorted(c.equipage):
        _echeances(c, n, _gens(c, n))
        remettre_courrier(c, n)
    titulaire = c.capitaine["nom"]
    if titulaire in e["gens"]:
        _echeances(c, titulaire, e["gens"][titulaire])
        remettre_courrier(c, titulaire)
    for d in [d for d in e["demandes"] if d["nom"] not in c.equipage or c.jour - d["jour"] > ATTENTE]:
        e["demandes"].remove(d)
        if _adressee(c, d):
            V._confiance(c, [d["nom"]], -8)
            c.noter(f"{d['nom']} n'attend plus votre réponse.")
    if (porte(c) == "fermee" or c.jour < e.get("prochaine", 0) or e["demandes"]
            or not commandement.titulaire_peut_agir(c)):
        return
    possibles = []
    for n in sorted(c.equipage):
        if not biographies.disponible(c, n, parole=True):
            continue
        x = _gens(c, n)
        for k in histoires(c, n):
            if k in DEMANDES and k not in x.get("demandees", ()) and c.equipage[n]["confiance"] >= (450 if porte(c) == "second" else RESERVE):
                possibles.append((_t(c, n, "vient", c.jour), n, k))
    e["prochaine"] = c.jour + REPIT + tirage(c.graine, "repit", c.jour) % REPIT
    if possibles:
        _, n, k = min(possibles)
        x = _gens(c, n)
        x.setdefault("demandees", []).append(k)
        connaitre(c, n, k, prive=True)
        d = {"nom": n, "cle": k, "jour": c.jour,
             "auteur": IDS.personne(c, n), "destinataire": IDS.personne(c)}
        if k in x["dates"]:
            d["date"] = x["dates"][k]
        e["demandes"].append(d)
        c.noter(f"{n} demande à vous parler.")


def connues(c, nom):
    """Ce que vous savez de son histoire. Regarder ne change rien."""
    e = _lire(c).get("gens", {}).get(nom, {})
    return [HISTOIRES[k]["resume"] for k in _cles_connues(c, e)]


def vue(c):
    engagements = [f"{p['nom']} : à quai le jour {p['date']}"
                   for p in _lire(c).get("promesses", ()) if _adressee(c, p)]
    return {"porte": porte(c), "portes": PORTES, "demandes": demandes(c), "promesses": engagements}
