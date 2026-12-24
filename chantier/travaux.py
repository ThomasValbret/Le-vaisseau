"""Les missions proposées dans un port : des types, des clients, et un gain qui dépend des deux.

Chaque type rapporte sa part de crédits et sa part d'influence. Le niveau d'une offre suit le
grade : plus haut, elle paie mieux et fait plus mal. L'influence est le crédit relationnel : elle va
à la faction du client, à celui que l'on sert, et le client lui-même devient un contact.
"""

from societe import catalogue as O
from societe import habitats as B
from societe import reseau as SO

from . import allegeance as A
from . import contenu as C
from . import histoire as H

ECLAT = 8          # service gagné en un seul choix : à partir de là, c'est une action d'éclat
OFFRES = 5         # par port, en plus de l'ordre en cours
PAR_NIVEAU = 0.5   # gain de plus par niveau
CONTACT = 5        # ce que rapporte une mission tenue ; un abandon coûte autant


def _c(texte, suite, eclat=False, exige=None, poste=None, combat=None, **effets):
    r = {"texte": texte, "suite": suite, "effets": ({"eclat": True} if eclat else {}) | effets}
    return r | ({"exige": exige} if exige else {}) | ({"poste": poste} if poste else {}) | ({"combat": combat} if combat else {})


# grade : à partir duquel on la propose. credits, influence : au niveau 0, pour un trajet moyen.
# clients : genres d'organisations. libre : proposée aussi à un vaisseau sans l'ONU. quete : unique, laisse ce souvenir.
# Dans les effets, « contact » s'ajoute au client, « manque » retire cette part du gain, « choc » grandit avec le niveau.
# « combat » nomme un objectif de vaisseau/objectifs.py : le combat joué remplace alors le choc et décide de l'issue.
TYPES = {
    "fret": {"nom": "Fret urgent", "grade": 0, "credits": 1400, "influence": 0, "clients": ("corporation", "syndicat", "etat"), "libre": True,
             "ordre": "La cargaison ne supporte pas l'attente. On vous paie pour la vitesse, pas pour les questions.",
             "texte": "La cargaison bouge. Une sangle a cédé, et six tonnes glissent vers une cloison à chaque correction de cap.", "choix": (
                 _c("Couper la poussée et tout arrimer", "Une demi-journée en apesanteur, à pousser des caisses du bout des pieds.", jours=1),
                 _c("Entrer dans la soute pendant la poussée", "Deux personnes, deux câbles, et beaucoup de silence à la radio.", choc=150, confiance_tous=10),
                 _c("Larguer ce qui bouge", "Un tiers de la cargaison s'éloigne en tournant.", manque=0.35, contact=-3))},
    "courrier_scelle": {"nom": "Pli scellé", "grade": 0, "credits": 600, "influence": 3, "clients": ("onu", "etat", "banque", "parti"),
                        "ordre": "Un pli à remettre en main propre. Le sceau compte autant que le texte.",
                        "texte": "Un message signé du client vous demande d'ouvrir le pli et de le lire par radio, tout de suite.", "choix": (
                            _c("Refuser, et porter le pli fermé", "Vous n'aurez jamais la confirmation que c'était un faux."),
                            _c("Comparer la signature à l'archive", "Le sceau date d'une clé retirée. Le client vous en remerciera.", eclat=True, exige="archive", jours=2, contact=4),
                            _c("Lire le pli par radio", "Quelqu'un coupe la liaison dès le dernier mot.", contact=-6, manque=0.5))},
    "passager": {"nom": "Passager sous garde", "grade": 0, "credits": 1000, "influence": 4, "passagers": 1, "clients": ("onu", "etat", "parti", "corporation", "media"),
                 "ordre": "Quelqu'un doit arriver vivant. Son nom ne figurera dans aucun registre.",
                 "texte": "Votre passager demande à parler, seul, à un membre de l'équipage qu'il croit reconnaître.", "choix": (
                     _c("Assister à l'entretien", "Ils parlent d'une école, d'une rue, d'un chien. Rien d'autre."),
                     _c("Refuser", "Le passager n'insiste pas. À table, on évite votre regard.", confiance_tous=-10),
                     _c("Les laisser seuls, et prévenir la sécurité", "La sécurité trouve une lame sous la couchette avant qu'elle ne serve.", eclat=True, poste="securite", contact=5))},
    "vaccins": {"nom": "Remèdes à livrer", "grade": 0, "credits": 700, "influence": 5, "clients": ("ong", "onu", "laboratoire"), "libre": True,
                "ordre": "Des remèdes, sous froid. Chaque jour de retard se compte en lits occupés.",
                "texte": "La chaîne du froid lâche. Il faut choisir ce que l'on refroidit : les remèdes, ou l'équipage.", "choix": (
                    _c("Donner le froid du bord aux remèdes", "Trente-quatre degrés dans les coursives. On dort peu, mais tout arrive.", eclat=True, confiance_tous=-10, contact=4),
                    _c("Trier avec le médecin de bord", "On sauve les doses qui servent aux enfants.", poste="medecin", manque=0.15, contact=2),
                    _c("Garder le froid pour l'équipage", "La moitié des caisses ne vaut plus rien.", manque=0.5, contact=-5))},
    "sauvetage": {"nom": "Appel de détresse", "grade": 0, "credits": 500, "influence": 6, "clients": ("ong", "onu", "syndicat"), "libre": True,
                  "ordre": "Un appel relayé à la hâte. Un transport dérive sur votre route, et vous êtes le plus proche.",
                  "texte": "Le transport tourne sur lui-même. Derrière un hublot, quelqu'un compte sur ses doigts : dix-sept.", "choix": (
                      _c("S'amarrer malgré la rotation", "La coque hurle. Les dix-sept passent un par un, le plus jeune d'abord.", eclat=True, exige="sas", choc=450, confiance_tous=30, contact=6),
                      _c("Attendre que la rotation ralentisse", "Deux jours. Ils sont quinze quand le sas s'ouvre.", jours=2, contact=2),
                      _c("Leur lancer de l'air et des vivres", "Un cargo passera dans neuf jours. On ne saura pas.", manque=0.5, confiance_tous=-20))},
    "temoin": {"nom": "Aller voir", "grade": 0, "credits": 600, "influence": 5, "clients": ("media", "ong", "onu", "laboratoire"),
               "ordre": "Des images circulent, toutes différentes. Il faut quelqu'un qui aille voir, puis qui le dise.",
               "texte": "Vous avez vu. Ce n'est ni ce que montrent les images, ni ce que votre client espère entendre.", "choix": (
                   _c("Dire exactement ce que vous avez vu", "Le client pâlit, puis signe. Votre récit sera cité longtemps.", eclat=True, contact=-1),
                   _c("Dire ce que vous avez vu, sauf un détail", "Personne ne demande lequel."),
                   _c("Dire ce qu'il veut entendre", "Il double presque la somme. Quelqu'un à bord a tout noté.", contact=6, manque=-0.8, confiance_tous=-25))},
    "releves": {"nom": "Relevés scientifiques", "grade": 1, "credits": 1100, "influence": 4, "clients": ("laboratoire",), "libre": True,
                "ordre": "Des mesures à prendre loin de tout port. On vous prête des instruments, et des inquiétudes.",
                "texte": "L'instrument donne une valeur impossible. L'attendre une seconde fois demande de rester dans une zone de rayonnement.", "choix": (
                    _c("Rester, capteurs ouverts", "La valeur revient. Elle n'était pas impossible, seulement inconnue.", eclat=True, exige="capteur", jours=3, contact=6),
                    _c("Noter la valeur avec un doute", "On vous remercie de votre prudence, un peu froidement."),
                    _c("Corriger la valeur", "Les chiffres sont beaux. Ils ne servent à rien.", contact=-6))},
    "convoi": {"nom": "Escorte de convoi", "grade": 1, "credits": 2000, "influence": 3, "clients": ("corporation", "onu", "etat", "syndicat"), "libre": True,
               "ordre": "Quatre cargos partent ce soir. Restez avec eux jusqu'au bout.",
               "texte": "Des drones sans marque se glissent entre les cargos. Ils n'ont pas encore tiré.", "choix": (
                   _c("Les abattre les premiers", "Neuf éclairs. Les cargos n'ont pas dévié d'un degré.", eclat=True, exige="antimissile", combat="escorte", choc=250, contact=5),
                   _c("Se placer au milieu, transpondeur allumé", "Tirer sur vous, c'est tirer sur un témoin. Ils hésitent, puis un seul ose.", combat="bouclier", choc=500, contact=3),
                   _c("Disperser le convoi", "Trois arrivent. Le quatrième est retrouvé vide.", manque=0.3, contact=-3))},
    "inspection": {"nom": "Inspection", "grade": 1, "credits": 900, "influence": 7, "clients": ("onu", "ong"),
                   "ordre": "Une inspection, dans une station qui jure que tout va bien. Une machine s'est déjà laissé convaincre.",
                   "texte": "Les registres d'air sont parfaits. Trop. Le directeur vous propose un café, et une enveloppe.", "choix": (
                       _c("Mesurer l'air vous-même, compartiment par compartiment", "Deux niveaux entiers respirent mal. On évacue dans la nuit.", eclat=True, jours=2, contact=6),
                       _c("Signer avec des réserves", "Vos réserves tiennent en une ligne. Quelqu'un la lira peut-être."),
                       _c("Accepter l'enveloppe", "Le café est bon.", butin=1500, contact=-10, confiance_tous=-20))},
    "reparation": {"nom": "Dépannage en vol", "grade": 1, "credits": 1700, "influence": 3, "clients": ("corporation", "syndicat", "etat"), "libre": True,
                   "ordre": "Une balise de navigation est muette. Tant qu'elle se tait, tout le monde vole à l'aveugle.",
                   "texte": "La panne est à l'intérieur, là où le blindage a fondu. Le robot du client refuse d'y entrer.", "choix": (
                       _c("Refaire la pièce à l'atelier", "Une journée de copeaux et de jurons. La balise reprend au milieu d'une phrase.", eclat=True, exige="atelier", jours=2, contact=5),
                       _c("Poser une pièce standard", "Elle tiendra un an. On le note en gros."),
                       _c("Déclarer la balise perdue", "Le client enverra quelqu'un d'autre.", manque=0.6, contact=-4))},
    "enquete": {"nom": "Enquête sur un faux", "grade": 2, "credits": 1600, "influence": 7, "clients": ("onu", "ong", "media", "banque"),
                "ordre": "Un faux ordre a vidé un entrepôt. On veut savoir d'où il est parti.",
                "texte": "La piste mène à trois signatures. Deux sont fausses. La troisième appartient à un ami du client.", "choix": (
                    _c("Remonter le relais avec le hacker de bord", "L'ami est innocent : on lui a volé sa voix. Vous en avez la preuve.", eclat=True, poste="hacker", contact=8),
                    _c("Donner les trois noms", "Le client en barre un, sans rien dire."),
                    _c("Ne donner que les deux faux", "Il vous serre la main un peu trop longtemps.", contact=4, confiance_tous=-10))},
    "evacuation": {"nom": "Évacuation", "grade": 2, "credits": 1300, "influence": 11, "clients": ("onu", "ong"), "libre": True,
                   "ordre": "Un habitat perd sa pression. On cherche tout ce qui a une coque et un pilote.",
                   "texte": "Il reste cent dix personnes et quarante minutes. Vous pouvez en prendre soixante sans risque.", "choix": (
                       _c("Faire des allers et retours en navette", "Le dernier voyage repart avec les portes encore ouvertes. Cent dix.", eclat=True, exige="navette", choc=300, confiance_tous=40, contact=10),
                       _c("Prendre tout le monde, en rationnant l'air", "Trois jours sans parler, pour respirer moins. Cent huit arrivent.", eclat=True, jours=1, choc=600, confiance_tous=10, contact=6),
                       _c("Prendre soixante personnes", "On tire au sort. Vous tenez le chapeau.", confiance_tous=-40, contact=-2))},
    "mediation": {"nom": "Médiation", "grade": 2, "credits": 1500, "influence": 9, "clients": ("onu", "etat", "parti", "syndicat"),
                  "ordre": "Deux camps ne se parlent plus que par avocats. On propose votre table, parce qu'elle n'est à personne.",
                  "texte": "Le deuxième soir, une délégation menace de partir. L'autre sourit.", "choix": (
                      _c("Retarder l'arrivée jusqu'à un accord", "Au sixième jour, on signe, surtout par fatigue.", eclat=True, poste="transmissions", jours=6, contact=6),
                      _c("Leur lire à voix haute ce qu'ils risquent", "Un accord court, froid, et tenable."),
                      _c("Laisser partir la délégation", "La table reste mise.", manque=0.4, contact=-4))},
    "piraterie": {"nom": "Chasse aux pirates", "grade": 2, "credits": 3400, "influence": 5, "clients": ("etat", "corporation", "onu"),
                  "ordre": "Un vaisseau sans pavillon prend un cargo par mois. On veut que cela cesse.",
                  "texte": "Vous le trouvez, moteurs froids. Son équipage est plus jeune que le vôtre, et sa soute est pleine de vivres.", "choix": (
                      _c("Le désarmer d'un tir, puis l'aborder", "La tourelle parle une fois. On trouve des enfants dans la cale, et des registres.", eclat=True, exige="arme", combat="arraisonner", choc=350, contact=5),
                      _c("Négocier leur reddition", "Ils se rendent à un humain, pas à une machine. C'est écrit dans le rapport.", jours=2, choc=200, contact=2),
                      _c("Les laisser filer", "Vous n'avez rien vu. Le client non plus, donc.", manque=0.8, contact=-6, confiance_tous=10))},
    "blocus": {"nom": "Levée de blocus", "grade": 3, "credits": 4200, "influence": 12, "clients": ("onu", "etat"),
               "ordre": "Un port est fermé depuis onze semaines. On vous demande d'y entrer le premier, au vu de tous.",
               "texte": "La ligne de drones s'allume. Une voix calme vous donne une minute pour faire demi-tour.", "choix": (
                   _c("Avancer, transpondeur allumé, sans tirer", "La minute passe. Puis une autre. La ligne s'ouvre devant un équipage que tout le monde regarde.", eclat=True, combat="passer", choc=900, confiance_tous=30, contact=10),
                   _c("Percer avec vos drones", "Onze secondes de lumière. Le port se rouvre, et quelqu'un comptera les morts.", eclat=True, exige="hangar", combat="percer", choc=400, contact=5),
                   _c("Faire demi-tour", "La voix vous remercie.", manque=0.9, contact=-8))},
    "sommet": {"nom": "Sommet à bord", "grade": 3, "credits": 3600, "influence": 16, "passagers": 4, "clients": ("onu", "etat"),
               "ordre": "Quatre dirigeants acceptent de se voir, mais dans aucun port. On leur a proposé votre bord.",
               "texte": "Une alerte d'incendie sonne pendant la séance. Elle est fausse. Les quatre gardes ont déjà la main à la ceinture.", "choix": (
                   _c("Entrer seul, et s'asseoir entre eux", "Personne ne tire sur l'hôte. On reprend à la page douze.", eclat=True, contact=10),
                   _c("Faire tenir la porte par la sécurité", "On fouille tout le monde, dignement. L'accord sera moins ambitieux.", poste="securite", contact=4),
                   _c("Interrompre le sommet", "Chacun rentre avec sa version.", manque=0.5, contact=-8))},
    "epave": {"nom": "Épave à récupérer", "grade": 0, "credits": 300, "influence": 1, "clients": ("syndicat", "corporation", "reseau", "ong"), "libre": True, "rare": 8,
              "ordre": "Un vaisseau perdu, que personne ne veut payer pour chercher. Qui le ramène peut le garder.",
              "texte": "Il est là, éventré, étonnamment entier. Une tasse flotte encore dans la passerelle.", "choix": (
                  _c("Le prendre en remorque", "Il vous suit au bout d'un câble, lentement, comme un animal blessé.", exige="sas", jours=8, epave=True, confiance_tous=10),
                  _c("Démonter ce qui se vend", "Trois jours de clés et de lampes frontales.", jours=3, butin=2200),
                  _c("Relever la position, et laisser les morts en paix", "Le client enverra un prêtre avant un remorqueur.", contact=6))},
    # Quêtes : une seule fois, pour qui a gagné la confiance du client.
    "noms_de_pallas": {"nom": "Les voix de Pallas", "grade": 1, "credits": 800, "influence": 9, "client": "pallas", "contact": 15, "quete": "quete_pallas",
                       "ordre": "L'enregistreur de la station est retrouvé. Les familles ne le confieront ni à un réseau, ni à un drone, ni à l'ONU.",
                       "texte": "L'enregistreur contient 1 312 voix, et un nom de code que l'ONU utilise encore.", "choix": (
                           _c("Le remettre intact, et dire que vous savez", "« Alors vous êtes des nôtres. » On vous montre un hangar fermé depuis quatre ans.", eclat=True, contact=10, drapeau="quete_pallas"),
                           _c("Le remettre intact, sans un mot", "On vous remercie. On a compris que vous aviez écouté.", contact=5, drapeau="quete_pallas"),
                           _c("En garder une copie pour l'ONU", "L'ONU vous félicite à voix basse.", contact=-30, rel={"ONU": 12}, confiance_tous=-20))},
    "essai_moteur": {"nom": "Essai d'un moteur", "grade": 1, "credits": 2600, "influence": 4, "client": "usines", "contact": 12, "quete": "quete_tharsis",
                     "ordre": "Un moteur trop neuf pour les pilotes de la maison. On vous le prête pour un trajet.",
                     "texte": "À pleine poussée, une vibration monte. Les ingénieurs, par radio, demandent dix secondes de plus.", "choix": (
                         _c("Donner les dix secondes", "La vibration passe un palier, puis disparaît. Ils crient de joie avec onze minutes de retard.", eclat=True, choc=500, contact=10, drapeau="quete_tharsis"),
                         _c("Couper à la limite prévue", "Les données suffiront. Le moteur sera prêt un an plus tard que promis.", contact=4, drapeau="quete_tharsis"),
                         _c("Couper tout de suite", "On vous reprend le moteur sans un mot.", contact=-8))},
    "flotte_blanche": {"nom": "La flotte blanche", "grade": 1, "credits": 500, "influence": 12, "client": "frontieres", "contact": 15, "quete": "quete_blanche",
                       "ordre": "Le navire-hôpital doit repartir. Il manque un capitaine que tous les ports laisseraient passer.",
                       "texte": "En route, trois appels arrivent en même temps. Vous ne pouvez répondre qu'à deux.", "choix": (
                           _c("Répondre aux trois, en se séparant", "Une navette, un canot, et vous. Tout le monde rentre, sauf votre sommeil.", eclat=True, exige="navette", contact=12, drapeau="quete_blanche"),
                           _c("Choisir les deux plus proches", "Le troisième se tait au matin. Vous apprenez son nom.", jours=2, contact=8, drapeau="quete_blanche"),
                           _c("Suivre la route prévue", "Les trois appels s'éteignent dans l'ordre.", contact=-10, confiance_tous=-30))},
}


def contact(c, o):
    return c.contacts.get(o, 0)


def lier(c, o, points):
    """Un client satisfait devient un contact. Ses pires ennemis le remarquent."""
    c.contacts[o] = max(-100, min(100, contact(c, o) + points))
    if points > 0:
        vivants = c.societe["orgs"]  # une organisation peut disparaître pendant la mission
        for x in [x for x in c.contacts if x in vivants and o in vivants]:
            if x != o and SO.entente(c.societe, o, x) <= -50:
                c.contacts[x] = max(-100, c.contacts[x] - 2)


def _tirage(c, *cles):
    return H.tirage(c.graine, "offre", c.lieu, c.jour - c.quai, *cles)


def _genre(c, o):
    g = O.org(c.societe, o).genre
    return "etat" if g == "cite" else g  # une cité devenue indépendante commande comme un État


def _habitat(c, type_, client, vers):
    """Une mission sur deux passe par un habitat de la région du port d'arrivée, celui du client s'il en a un. Les Confins sont loin : on en revient par la Ceinture."""
    if _tirage(c, type_, "habitat") % 2:
        return None
    regions = (vers, "Confins") if vers == "Ceinture" and c.rang else (vers,)
    lieux = [h for h in B.escales(c.societe) if h["region"] in regions]
    lieux = [h for h in lieux if h["proprio"] == client] or lieux
    return lieux[_tirage(c, type_, "lequel") % len(lieux)] if lieux else None


def _clients(c, t):
    ici = [o for o in O.au(c.societe, c.lieu) if contact(c, o) > -15]
    if "client" in t:
        return [t["client"]] if t["client"] in ici and contact(c, t["client"]) >= t["contact"] and t["quete"] not in c.quetes else []
    return [o for o in ici if _genre(c, o) in t["clients"]]


def gains(type_, niveau, vers, de, ua=None):
    """(crédits, influence) d'une offre. Un long trajet paie plus ; la Lune, à côté, paie moins."""
    t, ua = TYPES[type_], ua or C.DISTANCES.get((de, vers)) or C.DISTANCES[vers, de]
    distance = 0.35 + 0.4 * min(2.8, ua) + 0.1 * max(0, ua - 2.8)
    proche = 0.5 if ua < 0.1 else 1  # d'un quai à l'autre, personne ne s'en souvient longtemps
    return round(t["credits"] * (1 + PAR_NIVEAU * niveau) * distance / 10) * 10, round(t["influence"] * (1 + PAR_NIVEAU * niveau / 2) * proche)


def _offre(c, type_, client):
    t = TYPES[type_]
    ports = [l for l in A.ouverts(c) if l != c.lieu]
    vers = ports[_tirage(c, type_, "vers") % len(ports)]
    niveau = max(t["grade"], c.rang - _tirage(c, type_, "niveau") % 2)
    h = _habitat(c, type_, client, vers)
    troncons = [max(0.003, B.trajet(c.societe, a, b, c.monde["mois"])) for a, b in ((c.lieu, h["id"]), (h["id"], vers))] if h else None
    portee = min(c.autonomie(), c.vaisseau.bilan()["ergols"])
    if h and (c.trajet({"troncons": troncons}) or 999) > portee:
        h = None  # trop loin pour ce vaisseau : on ne lui propose pas ce détour
    credits_, influence = gains(type_, niveau, vers, c.lieu, sum(troncons) if h else None)
    choix = []
    for x in t["choix"]:
        e = dict(x["effets"])
        if "choc" in e:
            e["choc"] = round(e["choc"] * (1 + 0.25 * niveau))
        if "butin" in e:
            e["butin"] = round(e["butin"] * (1 + PAR_NIVEAU * niveau))
        e["service"] = 5 + 2 * niveau if e.get("eclat") else 2
        choix.append({**x, "effets": e})
    nom = O.org(c.societe, client).nom
    detour, ou = {}, ""
    chef = c.societe["ames"].get(c.societe["orgs"][client]["dirigeant"])
    if chef:
        nom += f", par la voix de {chef['nom']}"
    if h:
        astre = B.lieu(B.generer(c.societe["graine"])[h["corps"]], h["nature"])
        detour = {"etape": {"id": h["id"], "nom": h["nom"]}, "troncons": troncons}
        ou = f" Arrêt prévu {O.a_ville(h['nom'])}, {B.NATURES[h['nature']].nom} {astre}."
    return {"id": "contrat", **detour, "type": type_, "client": client, "niveau": niveau, "titre": t["nom"], "de": c.lieu, "vers": vers, "delai": 60,
            "indemnite": round(credits_ * c.statut()["indemnite"]), "influence": influence, **({"passagers": t["passagers"]} if "passagers" in t else {}),
            "ordre": f"Client : {nom}.{ou} {t['ordre']}", "etapes": [{"moment": "route", "texte": t["texte"], "choix": choix}]}


def offres(c):
    """Les missions que ce port propose aujourd'hui, les quêtes d'abord. Elles changent à chaque escale."""
    if c.mission or not A.ouverts(c):
        return []
    possibles = []
    for k, t in TYPES.items():
        if c.rang < t["grade"] or not (c.onu or c.allegeance["statut"] == "service" or t.get("libre") or "quete" in t):
            continue
        if "rare" in t and _tirage(c, k, "rare") % t["rare"]:
            continue
        clients = _clients(c, t)
        if clients:
            client = max(clients, key=lambda o: (contact(c, o) // 5 + _tirage(c, k, o) % 10, o))  # un contact pense à vous plus souvent
            possibles.append(("quete" not in t, -t["grade"] if _tirage(c, k) % 2 else 0, _tirage(c, k, "ordre"), k, client))
    return [_offre(c, k, client) for *_, k, client in sorted(possibles)[:OFFRES]]


def terminer(c, m):
    """Ce que l'on gagne à l'arrivée, en plus de l'indemnité. Renvoie l'influence obtenue par faction."""
    part = max(0, 1 - c.mission.get("manque", 0))
    f, servi = O.FACTION[O.org(c.societe, m["client"]).lieu], A.servi(c)
    n = round(m["influence"] * min(1, part))
    recu = {f: n}
    if servi != f:
        recu[servi] = (n + 1) // 2
    for k, v in recu.items():
        c.relations[k] += v
    lier(c, m["client"], CONTACT if part > 0.5 else -CONTACT)
    q = TYPES[m["type"]].get("quete")
    if q:
        c.quetes.append(q)
    return {k: v for k, v in recu.items() if v}
