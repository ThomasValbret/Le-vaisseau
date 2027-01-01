"""Les missions que le monde provoque : une grève, une pénurie, une faillite, une élection.

Rien n'est écrit d'avance. Une mission est l'assemblage de quatre choses :
- un évènement en cours (`societe/evenements.py`), avec celui qui paie et celui qui veut l'inverse ;
- un besoin, le geste que l'on vous demande (GESTES) ;
- un cadre, un vaisseau ou un habitat, qui change la scène ;
- une complication, qui vient de la famille de l'évènement (SUITES).
Le résultat retourne au monde : les stocks, les caisses et les rancunes en tiennent compte.
"""

from societe import catalogue as O
from societe import evenements as E
from societe import habitats as B

from . import allegeance as A
from . import contenu as C
from . import travaux as T
from .conversions import choix as _c

PAR_PORT = 4

# besoin : (titre, crédits, influence, {cadre: (scène, choix)}, plus). Les crédits sont ceux du niveau 0, trajet moyen.
GESTES = {
    "livrer": ("Livrer", 1300, 4, {
        "vaisseau": ("Un cargo automatique devait prendre la suite. Il refuse la cargaison : son assureur a changé d'avis ce matin.", (
            _c("Garder la cargaison, et finir le trajet vous-mêmes", "Deux jours de plus. On vous attendait avec des chariots, et des enfants.", jours=2, contact=3),
            _c("Convaincre la machine", "Votre pilote lui trouve une clause. Elle s'excuse.", poste="transmissions", eclat=True, contact=4),
            _c("Transborder de force", "La machine se laisse faire, puis envoie une facture.", choc=120))),
        "habitat": ("Au dépôt, la file fait trois coursives. Le responsable propose de servir d'abord ceux qui paient.", (
            _c("Distribuer vous-mêmes, dans l'ordre de la file", "Huit heures debout. Il en reste assez pour la dernière.", eclat=True, jours=1, confiance_tous=15, contact=3),
            _c("Remettre la cargaison au responsable", "Il signe. La file ne bouge pas."),
            _c("Vendre une part au plus offrant", "Il n'y a pas de reçu.", butin=700, contact=-6, confiance_tous=-25)))}),
    "escorter": ("Escorter", 2000, 4, {
        "vaisseau": ("Un point s'approche du convoi, sans répondre. Il freine quand vous freinez.", (
            _c("Vous placer entre lui et le convoi", "Il tire une fois, pour voir. Il a vu.", combat="interception", eclat=True, choc=300, contact=5),
            _c("Changer de route avec tout le convoi", "Un détour, et des plaintes par radio.", detour=[1.5, "la route de contournement"], contact=1),
            _c("Laisser le dernier cargo en arrière", "Le point s'arrête à sa hauteur.", manque=0.35, contact=-4))),
        "habitat": ("Votre protégé doit traverser la place à pied. Quelqu'un a ouvert une fenêtre au troisième étage.", (
            _c("Passer devant, et lever les yeux", "Vous regardez la fenêtre. La fenêtre se referme.", eclat=True, choc=80, contact=5),
            _c("Faire vider l'étage", "On y trouve un trépied, et personne.", poste="securite", contact=3),
            _c("Annuler la traversée", "On dira que votre protégé a eu peur.", manque=0.4, contact=-3)))}),
    "evacuer": ("Évacuer", 1300, 8, {
        "vaisseau": ("Le vaisseau à évacuer n'a plus de sas en état. On vous fait signe derrière une vitre.", (
            _c("Découper la coque et souder votre sas", "Quatre heures. Ils passent en se tenant par la ceinture.", exige="sas", eclat=True, choc=250, confiance_tous=20, contact=7),
            _c("Les faire sortir en combinaison, dix par dix", "Il n'y a que dix combinaisons. Cela prend deux jours.", jours=2, contact=4),
            _c("Prendre ceux qui savent sortir seuls", "Les autres agitent encore la main.", manque=0.5, confiance_tous=-30, contact=-4))),
        "habitat": ("Tout le monde est prêt, sauf un couloir entier. Ils disent que c'est chez eux.", (
            _c("Vous asseoir dans leur couloir, et écouter", "Une nuit. Au matin, une vieille femme prend son manteau, et les autres suivent.", jours=1, eclat=True, contact=6),
            _c("Emmener les enfants d'abord", "Les parents suivent, sans vous parler.", contact=2, confiance_tous=-10),
            _c("Partir sans eux", "Vous laissez de l'air pour douze jours.", manque=0.4, contact=-3, confiance_tous=-20)))}),
    "soigner": ("Soigner", 900, 7, {
        "vaisseau": ("L'équipage malade s'est réparti les quarts selon la fièvre. Le pilote voit double.", (
            _c("Prendre leur vaisseau en remorque et soigner en route", "On ne perd personne. Votre infirmerie sent l'orange.", exige="medical", eclat=True, jours=2, contact=6),
            _c("Prêter vos soignants", "Ils reviennent changés, et contents.", poste="medecin", contact=4),
            _c("Laisser des remèdes et une notice", "Quelqu'un, là-bas, sait encore lire.", manque=0.3))),
        "habitat": ("Le dispensaire a six lits et quarante malades. L'algorithme de tri a déjà rendu sa liste.", (
            _c("Refaire la liste, à la main, avec le médecin du bord", "Vous changez onze noms. Personne ne saura lesquels.", poste="medecin", eclat=True, contact=6),
            _c("Ouvrir votre infirmerie", "Les coursives se remplissent de couvertures.", exige="medical", jours=2, contact=4),
            _c("Suivre la liste", "Elle était exacte à deux près.", confiance_tous=-10)))}),
    "enqueter": ("Enquêter", 1300, 6, {
        "vaisseau": ("Le journal de bord a été effacé, proprement. Trop proprement pour l'équipage que vous avez en face.", (
            _c("Interroger le mousse avant l'officier", "Il a tout noté, au dos d'un carnet de dessins.", jours=1, eclat=True, contact=5),
            _c("Faire parler la machine", "Votre hacker lui demande ce qu'elle n'a pas le droit de dire. Elle répond par ce qu'elle a le droit de taire.", poste="hacker", contact=5),
            _c("Conclure à une panne", "Tout le monde signe avec soulagement.", manque=0.4, contact=-4))),
        "habitat": ("Quinze témoins racontent la même chose, avec les mêmes mots.", (
            _c("Loger chez l'habitant, quelques jours", "Le quatrième soir, quelqu'un raconte autre chose.", jours=4, eclat=True, contact=5),
            _c("Comparer avec l'archive du bord", "Les mots viennent d'un communiqué. Il est daté de la veille des faits.", exige="archive", jours=1, contact=5),
            _c("Noter les quinze récits", "Le rapport est long, et rond.", manque=0.2)))}),
    "negocier": ("Négocier", 1200, 9, {
        "vaisseau": ("On négocie à votre table, parce qu'elle bouge et n'est à personne. L'un des deux refuse de s'asseoir le premier.", (
            _c("Vous asseoir par terre", "Un silence, puis des rires. On finit la nuit sur la moquette, avec un accord.", eclat=True, jours=1, contact=6),
            _c("Faire porter les messages d'une cabine à l'autre", "Quarante allers et retours. Vos jambes s'en souviennent, l'accord aussi.", poste="transmissions", jours=3, contact=5),
            _c("Lire tout haut ce que coûterait un échec", "Un accord court et froid.", contact=1))),
        "habitat": ("La salle est prête, et la foule dehors aussi. Les deux camps ont chacun leur traduction du même texte.", (
            _c("Relire le texte mot à mot, devant la foule", "Il manquait une négation. On la remet, et l'on respire.", eclat=True, contact=6, jours=1),
            _c("Négocier à huis clos", "On signe à l'aube. Dehors, personne n'y croit tout à fait.", contact=3),
            _c("Choisir la traduction de votre client", "L'autre camp se lève.", manque=0.4, contact=1, rel={"ONU": -2})))}),
    "transporter": ("Conduire", 1200, 4, {
        "vaisseau": ("Vos passagers se sont enfermés dans la soute. Ils ont compris où vous les emmenez.", (
            _c("Leur dire la vérité à travers la porte", "Elle s'ouvre. On parle toute la nuit, et l'on repart dans la même direction.", eclat=True, contact=4),
            _c("Attendre qu'ils aient faim", "Deux jours. Ils sortent sans vous regarder.", jours=2),
            _c("Forcer la porte", "Un bras cassé, et un procès.", poste="securite", contact=-2, confiance_tous=-15))),
        "habitat": ("Au contrôle, on refuse la moitié de vos passagers : leurs papiers viennent d'un État qui n'existe plus.", (
            _c("Vous porter garant de chacun, par son nom", "Trente et un noms. Au dernier, le fonctionnaire ne regarde plus les papiers.", eclat=True, contact=5),
            _c("Payer la taxe d'exception", "Elle a un guichet, et un tarif.", credits=-600, contact=2),
            _c("Laisser cette moitié au quai", "L'autre moitié n'avance plus.", manque=0.5, confiance_tous=-25)))}),
    "inspecter": ("Inspecter", 1000, 7, {
        "vaisseau": ("Tout est en règle à bord. Mais la soute est plus courte dedans que dehors.", (
            _c("Mesurer la cloison, et la faire ouvrir", "Derrière, il y a ce que l'on cherchait, et deux personnes endormies.", eclat=True, contact=5),
            _c("Lancer un drone le long de la coque", "Il trouve la trappe en neuf minutes.", exige="hangar", contact=5),
            _c("Signer", "Le commandant vous tient la porte.", contact=-3, manque=0.2))),
        "habitat": ("Le directeur a fait repeindre le hall. Il insiste pour vous le montrer longuement.", (
            _c("Demander à voir les cuisines", "Elles disent tout. Elles disent toujours tout.", eclat=True, jours=1, contact=5),
            _c("Dépouiller les registres", "Trois années en une nuit. Une page a été arrachée, puis remplacée.", poste="intendance", contact=4),
            _c("Admirer le hall", "Il est vraiment très beau.", butin=500, contact=-5, confiance_tous=-10)))}),
    "proteger": ("Protéger", 2300, 7, {
        "vaisseau": ("La nuit de l'attaque, tout est calme. Puis les étoiles disparaissent une à une derrière quelque chose de gros.", (
            _c("Tenir la position, tourelles froides", "Il compte vos canons, et renonce.", combat="interception", eclat=True, choc=350, contact=6),
            _c("Allumer tous les feux, et appeler par radio", "On n'attaque pas quelqu'un qui raconte tout.", exige="transmissions", contact=3, choc=100),
            _c("Prévenir votre client, et vous écarter", "Il prend cela très mal, tant qu'il peut.", manque=0.7, contact=-8))),
        "habitat": ("Ils arrivent par les conduits. Les habitants ont empilé des lits contre les portes.", (
            _c("Tenir le sas principal avec eux", "On se relaie toute la nuit. Au matin, on remet les lits en place.", combat="abordage", poste="securite", eclat=True, choc=200, confiance_tous=15, contact=7),
            _c("Couper l'air des conduits", "Cela tousse, puis cela recule.", jours=1, contact=3),
            _c("Négocier ce qu'ils sont venus prendre", "Ils prennent la moitié, poliment.", manque=0.5, contact=-3)))}),
    "attaquer": ("Frapper", 3600, 6, {
        "vaisseau": ("La cible est là, moteurs chauds. Elle vous a vus en premier, et elle attend.", (
            _c("L'engager", "Quatre minutes. La cible ne répond plus, et demande de l'aide.", combat="arraisonner", exige="arme", eclat=True, choc=400, contact=5),
            _c("La suivre jusqu'à ce qu'elle manque d'ergols", "Neuf jours de patience. Elle se rend par radio, d'une voix fatiguée.", jours=9, contact=4),
            _c("La laisser partir", "On vous demandera pourquoi, plusieurs fois.", manque=0.8, contact=-6))),
        "habitat": ("Vous êtes devant leur sas. Derrière, il y a ceux que l'on vous a décrits, et ceux dont on ne vous a rien dit.", (
            _c("Entrer", "On désarme sans tirer, sauf une fois.", combat="assaut", poste="securite", eclat=True, choc=350, contact=6),
            _c("Couper leur énergie, et attendre", "Six jours. Ils sortent avec des couvertures.", jours=6, contact=3),
            _c("Renoncer", "Vous dites ce que l'on ne vous avait pas dit.", manque=0.8, contact=-6, confiance_tous=15)))}),
    "saboter": ("Saboter", 2800, 1, {
        "vaisseau": ("Il suffit d'une pièce, dans le bon moteur. Le mécanicien de quart a l'âge de vos plus jeunes.", (
            _c("Attendre qu'il aille dormir", "La pièce casse au milieu de nulle part, comme prévu. Personne n'est blessé, cette fois.", contact=5, confiance_tous=-15),
            _c("Le faire à distance", "Votre hacker laisse une signature qui n'est pas la vôtre.", poste="hacker", contact=6, confiance_tous=-10),
            _c("Prévenir le mécanicien", "Il vous regarde longtemps. Vous rendez l'avance.", manque=1, contact=-12, confiance_tous=25))),
        "habitat": ("La machine à arrêter fait vivre le quartier que vous traversez pour l'atteindre.", (
            _c("L'arrêter proprement, réparable en un mois", "Votre client voulait un an. Il paie quand même.", contact=2, confiance_tous=-10),
            _c("La détruire", "Le quartier s'éteint par la gauche.", choc=150, contact=7, confiance_tous=-40),
            _c("Repartir, et tout raconter au quartier", "On ne vous applaudit pas. On vous croit.", manque=1, contact=-12, eclat=True, confiance_tous=20)))}),
    "convoyer_fonds": ("Convoyer des fonds", 2600, 3, {
        "vaisseau": ("Un second vaisseau se présente au rendez-vous, avec les bons codes. Il est en avance de quatre heures.", (
            _c("Attendre le vrai rendez-vous, soutes fermées", "À l'heure dite, un autre arrive. Le premier est déjà loin.", eclat=True, jours=1, contact=5),
            _c("Lui demander ce que seul le client peut savoir", "Il se trompe d'un chiffre.", poste="renseignement", contact=5),
            _c("Livrer", "Les codes étaient bons. C'est tout ce qui était bon.", manque=1, contact=-15))),
        "habitat": ("La banque a fermé ses grilles. Dehors, trois cents personnes savent ce que vous portez.", (
            _c("Entrer par la porte, et le dire à la foule", "« Il y en aura pour tout le monde. » C'est presque vrai, et cela suffit.", eclat=True, contact=5),
            _c("Passer par les coursives de service", "La foule l'apprend une heure plus tard. Les grilles ne tiennent pas longtemps.", jours=1, manque=0.2),
            _c("Repartir avec les fonds", "Le client les récupère. La banque, non.", manque=0.7, contact=-5)))}),
    "reparer": ("Réparer", 1800, 4, {
        "vaisseau": ("La panne vient d'une pièce que l'on ne fabrique plus. Celle de votre propre bord irait très bien.", (
            _c("La refaire à l'atelier", "Deux jours, et une copie meilleure que l'original.", exige="atelier", eclat=True, jours=2, contact=5),
            _c("Donner la vôtre", "Vous rentrerez avec un moteur qui tousse.", choc=250, contact=5),
            _c("Bricoler", "Cela tiendra jusqu'au port, si le port n'est pas loin.", manque=0.3))),
        "habitat": ("La réparation demande de couper le chauffage pendant trois jours. Le gérant voudrait que ce soit votre idée.", (
            _c("L'annoncer vous-même, étage par étage", "On vous prête des couvertures. On vous en prête même trop.", jours=3, eclat=True, contact=5),
            _c("Travailler à chaud", "Deux brûlés légers, et une fierté certaine.", choc=150, contact=4, confiance_tous=-10),
            _c("Réparer à moitié", "Le gérant annonce une réussite.", manque=0.4, contact=-2)))}),
}

# Ce qui se complique, selon l'origine de l'évènement. S'y ajoute AVEU : l'offre de celui qui veut l'inverse.
SUITES = {
    "politique": (
        ("Le pouvoir a changé pendant votre trajet. Le nouveau conseil dit que votre mission n'a jamais existé.", (
            _c("Terminer, et rendre compte à l'ancien et au nouveau", "Les deux vous en veulent un peu. Le travail est fait.", contact=1),
            _c("Attendre que le conseil se prononce", "Cinq jours, trois votes. On vous confirme à une voix.", jours=5, contact=3),
            _c("Rentrer", "Une mission qui n'existe pas ne se paie pas.", manque=0.8, contact=-5))),
        ("Une caméra vous attend. On voudrait vous entendre dire que l'un des deux camps a raison.", (
            _c("Raconter ce que vous avez fait, et rien d'autre", "Le montage est honnête. Cela surprend tout le monde.", contact=1),
            _c("Soutenir votre client", "Il vous serre la main devant l'objectif.", contact=6, rel={"ONU": -3}),
            _c("Refuser de parler", "On filme votre dos.")))),
    "financier": (
        ("Le cours a bougé. Votre client ne peut plus payer que la moitié, et vous le dit avant, ce qui est rare.", (
            _c("Finir quand même", "Il s'en souviendra le jour où il sera riche.", manque=0.5, contact=12),
            _c("Prendre des parts à la place", "Le papier est beau.", poste="intendance", manque=0.3, contact=4),
            _c("Exiger la somme entière", "Il la trouve. Vous ne demandez pas où.", contact=-8))),
        ("Un inconnu vous propose le double pour arriver en retard. Il ne demande rien d'autre.", (
            _c("Arriver à l'heure", "L'inconnu perd beaucoup d'argent ce jour-là.", contact=4),
            _c("Arriver en retard", "Deux jours à regarder un quai de loin.", jours=2, butin=1200, contact=-8, confiance_tous=-10),
            _c("Prévenir votre client", "Il gagne ce que l'inconnu allait gagner. Vous n'êtes pas certain d'avoir bien fait.", contact=8, confiance_tous=-5)))),
    "matiere": (
        ("On manque de tout sur votre route, et cela se sait. Un petit habitat vous demande un peu de ce que vous portez.", (
            _c("Donner de vos propres réserves", "Votre cuisinier fait des miracles, puis des soupes.", confiance_tous=10, contact=2),
            _c("Leur laisser un dixième de la cargaison", "Le client n'aime pas, puis vérifie, puis se tait.", manque=0.1, confiance_tous=10),
            _c("Refuser", "Ils vous remercient d'avoir répondu.", confiance_tous=-15))),
        ("Le prix a doublé pendant le trajet. Un courtier vous attend au quai, avant le client.", (
            _c("Livrer au prix convenu", "Le client avait préparé un discours pour vous retenir. Il le garde.", contact=7),
            _c("Renégocier avec le client", "Il paie, en comptant lentement.", manque=-0.3, contact=-5),
            _c("Vendre au courtier", "C'est légal dans trois ports sur cinq.", butin=1500, manque=0.6, contact=-12)))),
    "industriel": (
        ("Les ouvriers du site ont cessé le travail. Votre intervention, disent-ils, brise leur grève.", (
            _c("Ne faire que ce qui protège des vies", "Une ligne à la craie, au sol. Personne ne la franchit.", manque=0.2, contact=1, confiance_tous=10),
            _c("Porter leurs demandes au client", "Il en accepte une sur trois. C'est plus que d'habitude.", poste="transmissions", contact=3, eclat=True),
            _c("Passer", "On s'écarte, et l'on retient vos visages.", contact=3, confiance_tous=-20))),
        ("Les machines du site proposent de finir sans vous, plus vite. Elles demandent seulement que vous signiez pour elles.", (
            _c("Rester jusqu'à la fin", "Elles avaient oublié une chose. Elles vous en remercient.", jours=2, contact=4),
            _c("Signer", "C'est fini en une heure. Vous ne saurez pas ce que vous avez signé.", contact=1, confiance_tous=-5),
            _c("Les arrêter", "Le client perd une semaine.", contact=-4)))),
    "militaire": (
        ("Une patrouille vous réquisitionne, sur ordre d'un état-major qui se trouve à cinquante minutes-lumière.", (
            _c("Refuser, en montrant l'ordre de mission", "L'officier le lit deux fois. Il cherchait une raison de vous laisser passer.", contact=2),
            _c("Les aider une journée", "Vous portez des blessés dans les deux sens.", jours=1, confiance_tous=10),
            _c("Forcer le passage", "On tire à côté, exprès.", choc=250, contact=2))),
        ("On vous tire dessus sans prévenir, puis on s'excuse : la machine a cru reconnaître quelqu'un.", (
            _c("Encaisser, et continuer", "L'excuse est très bien écrite.", choc=250, contact=3),
            _c("Changer de route", "Plus long, et plus calme.", detour=[1.5, "la route de contournement"]),
            _c("Exiger réparation", "Une somme arrive, d'un compte sans nom.", choc=250, butin=800)))),
    "social": (
        ("Quelqu'un est monté à bord sans le dire. Quinze ans, un sac, et une adresse.", (
            _c("Conduire l'enfant à cette adresse", "La porte s'ouvre. Vous n'entendez pas ce qui se dit.", jours=1, confiance_tous=20),
            _c("Prévenir les parents", "Ils pleurent, puis demandent s'il est encore temps de payer le billet.", confiance_tous=5),
            _c("Remettre l'enfant au port", "On vous donne un reçu.", confiance_tous=-20))),
        ("Une foule bloque le quai. Elle n'est pas contre vous, dit-elle. Elle est contre tout ce qui part.", (
            _c("Descendre, et écouter", "On vous confie onze lettres. Le quai se libère.", jours=1, contact=3),
            _c("Attendre la nuit", "On part sans feux, un peu honteux."),
            _c("Faire dégager le quai", "C'est rapide. Quelqu'un filme.", poste="securite", contact=-3, confiance_tous=-20)))),
}
AVEU = _c("Accepter l'offre {contre}, et renoncer", "Votre client l'apprendra par d'autres.", butin=1400, manque=1, contact=-15, confiance_tous=-20)
DEFENSES = 250   # points de défense d'un habitat pour un point de force
AU_MOINS = 2     # par port : au-delà des clients présents, d'autres écrivent


# --- Proposer -------------------------------------------------------------------------------
def _cadre(c, e, besoin):
    """Un évènement qui touche un habitat s'y joue. Les autres se jouent en vol ou dans un habitat."""
    return "habitat" if e.get("habitat") else ("vaisseau", "habitat")[T._tirage(c, e["id"], besoin) % 2]


def _force(c, e, niveau, onu):
    """Celle du lieu, si c'est un habitat : ses armes, leur entretien, ses machines et ses soldats."""
    dur = B.defense(c.societe, e["habitat"])["force"] // DEFENSES if e["habitat"] in c.societe["habitats"] else 3
    return min(T.force(c, niveau, onu), dur)


def _mission(c, e, camp, client, besoin):
    titre, credits_, influence, cadres = GESTES[besoin]
    cadre, onu = _cadre(c, e, besoin), T._genre(c, client) == "onu"
    ports = [l for l in A.ouverts(c) if l != c.lieu]
    region = "Ceinture" if e["lieu"] == "Confins" else e["lieu"]  # on revient des Confins par la Ceinture
    vers = region if region in ports else ports[T._tirage(c, e["id"], "vers") % len(ports)]
    niveau = max(T.niveau(c, e["id"], onu), min(c.rang, e["gravite"] // 30))
    detour = {}
    h = next((h for h in B.escales(c.societe) if h["id"] == e.get("habitat")), None)
    if h:
        detour = {"etape": {"id": h["id"], "nom": h["nom"]}, "troncons": [max(0.003, B.trajet(c.societe, a, b, c.monde["mois"])) for a, b in ((c.lieu, h["id"]), (h["id"], vers))]}
    ua = sum(detour["troncons"]) if h else C.DISTANCES.get((c.lieu, vers)) or C.DISTANCES[vers, c.lieu]
    argent, credit = T.gain(credits_ * (0.8 + e["gravite"] / 200), influence, niveau, ua)
    scene, choix = cadres[cadre]
    autre = e["contre"] if camp == "pour" else e["pour"]
    suites = SUITES[e["famille"]]
    texte, choix2 = suites[T._tirage(c, e["id"], besoin, "suite") % len(suites)]
    if autre in c.societe["orgs"] and autre != client:
        choix2 = (*choix2, {**AVEU, "texte": AVEU["texte"].format(contre=O.de(O.org(c.societe, autre)))})
    f = _force(c, e, niveau, onu)
    cible = {"cible": h["nom"] if h else "la cible"} if besoin == "attaquer" else {}
    m = {"id": "contrat", "type": "evenement", "evenement": e["id"], "occurrence": e.get("occurrence"), "besoin": besoin, "camp": camp, "cadre": cadre, **detour, "client": client, "adverse": autre, "niveau": niveau,
         "titre": f"{titre} : {NOMS.get(e['type'], E.FAMILLES[e['famille']].lower())}", "de": c.lieu, "vers": vers, "delai": 60, "indemnite": round(argent * c.statut()["indemnite"]), "influence": credit,
         "ordre": f"Client : {O.org(c.societe, client).nom}. {e['texte'].rstrip('.')}. {DEMANDES[besoin]}", "objet": e["texte"].rstrip(".") + ".",
         "etapes": [T._etape(scene, choix, niveau, f, **cible), T._etape(texte, choix2, niveau, f)]}
    if besoin == "attaquer":
        m["requis"] = ["arme"] if cadre == "vaisseau" else ["sas"]
    return T.exiger(c, m)


DEMANDES = {
    "livrer": "On vous demande d'apporter ce qui manque.", "escorter": "On vous demande de rester à côté, jusqu'au bout.", "evacuer": "On vous demande de faire sortir les gens.",
    "soigner": "On vous demande des soins, vite.", "enqueter": "On vous demande de découvrir ce qui s'est passé.", "negocier": "On vous demande d'obtenir un accord.",
    "transporter": "On vous confie des passagers.", "inspecter": "On vous demande d'aller vérifier.", "proteger": "On vous demande de tenir la nuit.", "attaquer": "On vous demande d'y mettre fin, par la force s'il le faut.",
    "saboter": "On vous demande quelque chose qui ne s'écrit pas.", "convoyer_fonds": "On vous confie de l'argent, et le silence qui va avec.", "reparer": "On vous demande de remettre en marche ce qui s'est arrêté.",
}
NOMS = {  # ce que dit le titre, selon le type d'évènement
    "election": "élection", "majorite": "changement de majorité", "chute": "gouvernement tombé", "traite": "traité", "accusation": "accusation", "embargo": "embargo", "independance": "indépendance",
    "renversement": "direction renversée", "saisie": "saisie", "opposition": "opposition", "revelation": "révélation", "agitation": "habitat rétif", "krach": "krach", "fin": "faillite", "rachat": "rachat",
    "accaparement": "accaparement", "dette": "dette", "epuisement": "gisement épuisé", "gisement": "nouveau gisement", "mirage": "gisement douteux", "penurie": "pénurie", "surplus": "surplus",
    "germe": "premier module", "fondation": "fondation", "ecart": "accident caché", "silence": "habitat muet", "catastrophe": "catastrophe", "accident": "accident", "chantier": "grand chantier",
    "raid": "raid", "cache": "cache", "piratage": "piratage", "garde": "défenses à refaire", "greve": "grève", "refugies": "réfugiés", "usure": "habitat usé", "abandon": "habitat abandonné",
    "deuil": "deuil", "detresse": "habitat en détresse", "faim": "réserves vides", "disette": "réserves vides",
    "loi": "nouvelle loi", "mesure": "mesure d'exception", "abrogation": "loi abrogée", "interdiction": "interdiction", "querelle": "querelle technique", "attentat": "attentat", "soulevement": "soulèvement",
    "emeute": "émeute", "purge": "purge", "epidemie": "épidémie", "exode": "exode", "panique": "panique", "fuite_cerveaux": "départ des savants", "renouveau": "renouveau", "communaute": "communauté",
    "traite_humaine": "traite", "revolte_serfs": "révolte", "affranchissement": "affranchissement",
    "tension": "deux camps qui s'arment", "servitude": "gens sans contrat de retour", "versions": "deux récits", "pirates": "pirates", "scandale": "scandale", "entorse": "entorse à la loi", "colere": "colère",
}


def offres(c):
    """Ce que les évènements du moment font naître dans ce port, du plus grave au moins grave."""
    if c.mission or len(A.ouverts(c)) < 2:
        return []
    ici, r, loin = set(O.au(c.societe, c.lieu)), [], []
    libre = c.onu or c.allegeance["statut"] == "service"
    for e in sorted(E.en_cours(c.societe, c.monde), key=lambda e: (-e["gravite"], e["id"])):
        for camp in ("pour", "contre"):
            if not e[camp]:
                continue
            client, besoins = e[camp], e["besoins"] if camp == "pour" else e["besoins_contre"]
            besoins = [b for b in besoins if b in GESTES and not (c.onu and b == "saboter" and T._genre(c, client) == "onu")]
            if not besoins or T.contact(c, client) <= -15 or not libre and T._genre(c, client) == "onu":
                continue
            m = _mission(c, e, camp, client, besoins[T._tirage(c, e["id"], camp, "besoin") % len(besoins)])
            if T._genre(c, client) == "onu" and T.obstacles(c, m):
                continue
            (r if client in ici else loin).append(m)
    return r[:PAR_PORT] if len(r) >= AU_MOINS else (r + loin)[:AU_MOINS]


def terminer(c, m):
    """Le monde apprend ce qui a été fait, ou pas. Renvoie une phrase pour le journal, ou None."""
    if m.get("type") == "evenement":
        return E.resoudre_contrat(c.societe, c.monde, m, T.manque(c) <= 0.5)


def lire_occurrence(c, contrat):
    """Point de lecture métier pour la mission et ses dialogues. Aucune projection de connaissance."""
    return E.lire_occurrence(c.societe, c.monde, contrat.get("occurrence"))


def enregistrer_contrat(c, contrat):
    E.enregistrer_contrat(c.societe, c.monde, contrat)


def reprendre(c):
    """Conserve les contrats anciens dont la cible ne peut être déterminée."""
    from societe import enjeux as J
    J.reprendre(c.societe, c.monde)
    for contrat in (c.choisie, c.mission and c.mission["contenu"]):
        if contrat:
            E.reprendre_contrat(c.societe, c.monde, contrat)
