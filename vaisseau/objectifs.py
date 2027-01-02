"""Les missions du port qui se règlent en combat : ce qu'il faut y réussir, et ce qu'en retient le client.

Un choix de `chantier/travaux.py` qui porte la clé « combat » nomme un objectif d'ici. Le combat
remplace alors le choc écrit : ses dégâts sont réels, et son issue décide de la paie et de l'éclat.
"""

SCENES = ("interception", "abordage", "assaut")  # étapes d'une dépêche, jouées par campagne.scene
VAINCU = ("reddition", "perdu")
CARGOS = 4
TENUE = 700              # état moyen des modules sous lequel le port vous croit vaincu

REDDITION = {"cede": "coupe ses moteurs et se rend", "texte": "habité : il se rend avant d'être détruit, si vos salves restent mesurées"}
INTERCEPTEUR = {"metier": "rodeur", "seul": True}    # celui des dépêches : « un vaisseau sans équipage quitte l'ombre d'un astéroïde »

# adversaire : ce que l'histoire impose à celui d'en face. metier et seul (sans équipage) se cherchent parmi les vaisseaux du monde, voir
# rencontres.adversaire ; cede et texte : ce que cette mission change à sa conduite. options : passées au combat. but : ce que l'équipage entend avant le premier pas.
OBJECTIFS = {
    "escorte": {"adversaire": {"metier": "rodeur", "seul": True}, "options": {"cargos": CARGOS, "couverture": 500},
                "but": "Quatre cargos vous suivent. Un missile sur deux qui passe votre défense est pour eux, et chaque cargo perdu coûte un cinquième du gain."},
    "bouclier": {"adversaire": {"metier": "rodeur", "seul": True}, "options": {"cargos": CARGOS, "couverture": 200},
                 "but": "Vous volez au milieu des cargos. Un missile sur cinq seulement leur est destiné : les autres sont pour vous."},
    "arraisonner": {"adversaire": {"metier": "rodeur", "seul": False, **REDDITION}, "options": {},
                    "but": "Le client le veut arrêté, pas détruit. Abîmez-le jusqu'à ce qu'il cède, ou appelez-le quand il faiblit. Son équipage est jeune."},
    "passer": {"adversaire": {"metier": "patrouille", "seul": True}, "options": {},
               "but": "Tenez jusqu'à ce que les trajectoires s'écartent, sans tirer sur lui : ni missiles, ni drones en attaque, ni laser sous 9 000 km. Vos modules doivent rester à 70 % en moyenne : personne ne suit une épave."},
    "percer": {"adversaire": {"metier": "patrouille", "seul": True}, "options": {},
               "but": "Ouvrez la ligne : il faut lui prendre la moitié de ses moyens avant que les trajectoires s'écartent."},
    "franchir": {"adversaire": {"metier": "patrouille", "seul": False}, "options": {},
                 "but": "Vous êtes sous le pavillon d'un autre : il suffit d'en sortir. Tenez jusqu'à ce que les trajectoires s'écartent. Si vous tirez, on saura que quelqu'un avait quelque chose à cacher."},
    "soute": {"adversaire": {"metier": "rodeur", "seul": False}, "options": {},
              "but": "Il veut votre soute entière, et ne tirera pas pour vous détruire. Tenez jusqu'à ce que les trajectoires s'écartent, ou faites-le renoncer."},
}


def _escorte(combat):
    n = CARGOS - combat.cargos
    if combat.fin in VAINCU:
        return 0.8, False, -6, "Vous n’assurez plus la couverture du convoi. Le client retient une part de la prime."
    if not n:
        return 0, True, 5, "Les quatre cargos arrivent. Ils n'ont pas dévié d'un degré."
    return n / 5, False, 2 if n == 1 else -3, f"{['', 'Un cargo ne répond', 'Deux cargos ne répondent', 'Trois cargos ne répondent', 'Aucun cargo ne répond'][n]} plus à l'appel."


def _arraisonner(combat):
    if combat.fin in VAINCU:
        return 1, False, -6, "Vous n’avez pas arrêté le pirate."
    if combat.fin == "detruit":
        return 0, False, 1, "Le vaisseau est détruit. Il n'y a plus rien à aborder."
    if combat.fin == "croisement":
        return 0.5, False, -3, "Il vous échappe, touché peut-être. Le client paie la moitié, et ne vous remercie pas."
    return 0, True, 5, "L’adversaire cesse le combat. Le bord attend la suite des opérations."


def _passer(combat):
    if combat.fin in VAINCU:
        return 0.9, False, -8, "Vous n’avez pas forcé le passage. Le port reste clos."
    if sum(combat.p.modules.values()) < TENUE * len(combat.p.modules):
        return 0.6, False, 0, "Vous passez, mais en épave. Le port regarde, et n'ouvre pas."
    if combat.tirs:
        return 0.3, False, 2, "Le port se rouvre, mais les images montrent que vous avez tiré. Chacun racontera la sienne."
    return 0, True, 10, "La ligne s'ouvre devant un équipage que tout le monde regarde, et qui n'a pas tiré."


def _percer(combat):
    if combat.fin in VAINCU:
        return 0.9, False, -8, "Vous n’avez pas forcé le passage. Le port reste clos."
    if combat.fin == "croisement" and combat.restant() > 500:
        return 0.4, False, -2, "Vous passez, et la ligne se referme derrière vous. Personne ne vous suit."
    return 0, True, 5, "Le port se rouvre, et quelqu'un comptera les morts."


def _franchir(combat):
    if combat.fin in VAINCU:
        return 0.9, False, -6, "Vous n’avez pas franchi la ligne. Le client réduit votre indemnité."
    if combat.tirs:
        return 0.2, False, -1, "Vous passez. Demain, on montrera les images, et votre client dira qu'il ne vous connaît pas."
    return 0, True, 4, "La patrouille s'arrête à une ligne que personne n'a jamais peinte. Vous étiez déjà de l'autre côté."


def _soute(combat):
    if combat.fin in VAINCU:
        return 1, False, -8, "Vous cessez de défendre la soute. Le client refuse la prime."
    return 0, True, 4, "Il renonce. Les sangles n'ont pas bougé, et chacun est allé le vérifier."


ISSUES = {"soute": _soute, "escorte": _escorte, "bouclier": _escorte, "arraisonner": _arraisonner, "passer": _passer, "percer": _percer, "franchir": _franchir}


def renfort(mission):
    """Force ajoutée à l'adversaire, d'après le niveau de l'offre au-delà du plus bas proposé."""
    from chantier.travaux import TYPES
    return max(0, min(3, mission["niveau"] - TYPES.get(mission["type"], {"grade": mission.get("grade", 0)})["grade"]))


def conclure(choix, combat, niveau):
    """Récrit le choix d'après l'issue : c'est ensuite la carrière qui l'applique, comme tout autre choix."""
    manque, eclat, contact, suite = ISSUES[choix["combat"]](combat)
    effets = {k: v for k, v in choix["effets"].items() if k not in ("choc", "eclat")}
    effets.update(manque=manque, contact=contact, service=5 + 2 * niveau if eclat else 2)
    if eclat:
        effets["eclat"] = True
    elif manque or combat.fin == "detruit":
        effets.pop("confiance_tous", None)  # personne n'est fier
    if choix["combat"] == "arraisonner" and combat.fin == "detruit":
        effets["confiance_tous"] = -40
    choix.update(effets=effets, suite=suite)
    for cle in ("exige", "poste", "combat"):  # la tourelle a pu être arrachée depuis : le choix, lui, est fait
        choix.pop(cle, None)


SUITES = {
    "intacte": "La dépêche n'a pas quitté son coffre. Le sceau est entier.",
    "lue": "La dépêche est à bord, mais quelqu'un, quelque part, en connaît le contenu.",
    "volee": "Le coffre est vide. Il vous reste ce que votre garant en a retenu.",
    "changee": "Le coffre est fermé, le sceau est en place. Rien ne manque.",  # au garant de relire
    "detruite": "Il reste de la cendre, et ce que votre garant en a retenu.",
}


SUITES_PERSONNE = {
    "intacte": "La personne protégée est à table, et demande si c'est toujours comme cela.",
    "lue": "La personne protégée est à bord. Ils ont vu son visage, et savent que c'est bien elle.",
    "volee": "La cabine est vide. Quelqu'un d'autre dira bientôt ce que cette personne aurait dit.",
    "changee": "La personne protégée est dans sa cabine. Elle dit que tout va bien.",
    "detruite": "On ferme la cabine.",
}
SUITES_ASSAUT = {
    "prise": "La place est à vous. On compte les vivants, puis les autres.",
    "rendue": "La place s'est rendue à un humain, sur sa parole.",
    "repoussee": "La place tient. On soigne, et l'on ne parle pas.",
    "abandonnee": "Vous rentrez avec tous ceux qui pouvaient rentrer.",
}


def conclure_assaut(choix, fin, civils):
    """La paie est l'affaire de la mission : ici, la réputation et ce que l'équipage a vu."""
    effets = {k: v for k, v in choix["effets"].items() if k not in ("choc", "eclat", "manque", "contact", "confiance_tous")}
    pris = fin in ("prise", "rendue")
    effets["contact"] = 5 if pris else -4
    if pris and not civils:
        effets.update(eclat=True, service=max(5, effets.get("service", 0)))
    else:
        # Le barème de l'offre inclut déjà la prime de l'exploit envisagé.
        # La conserver suffirait à recréer l'éclat dans Carriere.choisir.
        if choix["effets"].get("eclat"):
            effets.pop("service", None)
        if civils:
            effets["confiance_tous"] = -min(80, 10 + 5 * civils)
    choix.update(effets=effets, suite=SUITES_ASSAUT[fin])
    for cle in ("exige", "poste", "combat"):
        choix.pop(cle, None)


def conclure_scene(choix, sort, gagne, personne=False):
    """L'interception seule ne renseigne ni le client ni le bord sur le contenu du coffre."""
    effets = {k: v for k, v in choix["effets"].items() if k not in ("choc", "eclat", "manque", "contact")}
    if choix.get("combat") == "abordage":
        suite = (SUITES_PERSONNE if personne else SUITES)[sort]
        effets["contact"] = {"intacte": 4, "volee": -4, "detruite": -4}.get(sort, 0)
    else:
        # La lecture du pli aura ses propres conséquences. Même un contact à zéro
        # créerait une relation et le service prévu peut suffire à donner un éclat.
        suite = ""
        if not gagne:
            effets.pop("service", None)
    if sort == "intacte" and gagne:
        effets.update(eclat=True, service=max(5, effets.get("service", 0)))
    choix.update(effets=effets, suite=suite)
    for cle in ("exige", "poste", "combat"):
        choix.pop(cle, None)
