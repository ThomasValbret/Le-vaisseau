"""La même mission, ailleurs : ce qui arrive à un vaisseau peut arriver à un habitat, et l'inverse.

CADRE dit où se passe la version de `travaux.py`. AUTRE en donne l'autre version. Ce qui n'y est pas
répété (gains, clients, grade, choix parfois) reste celui de la mission d'origine ; « remplace » y change quelques mots.
"""
import json


def choix(texte, suite, eclat=False, exige=None, poste=None, combat=None, **effets):
    r = {"texte": texte, "suite": suite, "effets": ({"eclat": True} if eclat else {}) | effets}
    return r | ({"exige": exige} if exige else {}) | ({"poste": poste} if poste else {}) | ({"combat": combat} if combat else {})


def version(cle, t, cadre):
    """La mission t, dans ce cadre si elle s'y prête."""
    if CADRE.get(cle, cadre) == cadre or cle not in AUTRE:
        return t
    x = AUTRE[cle]
    texte = json.dumps({k: t[k] for k in ("choix", "suites") if k in t}, ensure_ascii=False)
    for avant, apres in x.get("remplace", ()):
        texte = texte.replace(avant, apres)
    return {**t, **json.loads(texte), **x}


CADRE = {k: "vaisseau" for k in ("fret", "courrier_scelle", "passager", "vaccins", "sauvetage", "convoi", "reparation", "piraterie", "sommet", "epave", "ligne", "repris")} | {
    k: "habitat" for k in ("temoin", "releves", "inspection", "enquete", "evacuation", "mediation", "blocus", "mine", "otages", "pacification", "assaut")}

AUTRE = {
    "fret": {"nom": "Entrepôt à vider", "ordre": "Un entrepôt d'habitat ferme ce soir. Tout ce qui n'en sort pas sera fondu.",
             "texte": "Le monte-charge s'arrête entre deux niveaux, avec six tonnes et un docker dessus.", "choix": (
                 choix("Faire descendre le docker, puis la charge", "Une demi-journée de treuil. Le docker vous offre un café qui n'en est pas.", jours=1),
                 choix("Tout descendre d'un coup, frein lâché", "Le frein tient, presque. Votre sas s'en souviendra.", choc=150, confiance_tous=10),
                 choix("Laisser la charge", "On sort l'homme. Un tiers de la cargaison reste là-haut.", manque=0.35, contact=-3))},
    "passager": {"nom": "Témoin à faire sortir", "ordre": "Quelqu'un se cache dans un habitat. Il faut l'en faire sortir vivant, et sans cortège.",
                 "texte": "Dans la coursive du marché, votre témoin s'arrête. Quelqu'un vient de prononcer son vrai nom.", "choix": (
                     choix("Continuer à marcher, sans se retourner", "Quarante mètres. Personne ne court, et tout le monde respire au sas."),
                     choix("Passer par les conduits de service", "Quatre heures à ramper. Il ne se plaint pas une seule fois.", jours=1, contact=2),
                     choix("Placer la sécurité dans la foule", "Deux hommes sont retenus poliment. L'un d'eux avait une seringue.", eclat=True, poste="securite", contact=5))},
    "vaccins": {"nom": "Quarantaine", "ordre": "Un habitat s'est enfermé lui-même. Il manque de remèdes, et de quelqu'un qui accepte d'entrer.",
                "texte": "Derrière la vitre du sas, une médecin tient une pancarte : « Laissez les caisses. N'entrez pas. »", "choix": (
                    choix("Entrer, et rester le temps qu'il faut", "Onze jours. Vous connaissez maintenant tous les prénoms du niveau trois.", eclat=True, jours=11, confiance_tous=-10, contact=6),
                    choix("Former leurs soignants par la vitre", "On répète les gestes des deux côtés du verre.", poste="medecin", jours=2, contact=4),
                    choix("Laisser les caisses", "La pancarte se retourne : « Merci. » La moitié des doses seront mal conservées.", manque=0.3))},
    "sauvetage": {"nom": "Habitat à la dérive", "ordre": "Un petit habitat a perdu sa rotation et son orbite. Il appelle depuis hier, toujours la même phrase.",
                  "texte": "L'anneau tourne de travers. À l'intérieur, dix-sept personnes tiennent les cloisons à la main.", "choix": (
                      choix("S'amarrer à l'anneau et le freiner avec vos moteurs", "Il ralentit en gémissant. Les dix-sept sortent, et l'un d'eux embrasse votre coque.", eclat=True, exige="sas", choc=450, confiance_tous=30, contact=6),
                      choix("Attendre que l'anneau s'arrête seul", "Deux jours. Ils sont quinze.", jours=2, contact=2),
                      choix("Leur lancer de l'air et des vivres", "Un remorqueur passera dans neuf jours. On ne saura pas.", manque=0.5, confiance_tous=-20))},
    "convoi": {"nom": "Garde d'un chantier orbital", "ordre": "On construit un habitat, et quelqu'un vole ses pièces. Restez à quai jusqu'à la pose du toit.",
               "texte": "Des drones sans marque se posent sur la charpente. Ils dévissent, méthodiquement.", "choix": (
                   choix("Les abattre un par un", "Neuf éclairs. La charpente n'a pas une rayure.", eclat=True, exige="antimissile", choc=150, contact=5),
                   choix("Poster l'équipage sur la charpente", "Une machine ne dévisse pas ce qu'un humain tient. Pas encore.", choc=300, jours=2, contact=3),
                   choix("Les laisser finir", "Ils n'ont pris qu'une travée. Le toit attendra le mois prochain.", manque=0.4, contact=-3))},
    "reparation": {"nom": "Régulateur d'air", "ordre": "Le régulateur d'un habitat hésite. Quand il hésite trop longtemps, six cents personnes ont mal à la tête.",
                   "texte": "La panne est derrière une cloison d'habitation. Il faut entrer chez quelqu'un, et tout casser.", "choix": (
                       choix("Refaire la pièce à l'atelier, et ne rien casser", "Une journée de copeaux. La famille vous garde une part de gâteau.", eclat=True, exige="atelier", jours=2, contact=5),
                       choix("Ouvrir la cloison", "Elle tiendra un an. Les enfants ont dessiné sur la plaque neuve."),
                       choix("Conseiller d'ouvrir les portes entre niveaux", "Cela suffit, tant que personne ne tombe malade.", manque=0.6, contact=-4))},
    "piraterie": {"nom": "Repaire de pirates", "ordre": "On a trouvé d'où ils partent : un habitat rayé des cartes, avec une école.",
                  "texte": "Le repaire a deux cents habitants. Une trentaine sont pirates. Les autres font le pain.", "choix": (
                      choix("Entrer avec un détachement, et ne prendre que les trente", "Vingt-six sont arrêtés. On vous montre soi-même la porte des quatre derniers.", eclat=True, poste="securite", combat="assaut", choc=250, contact=5),
                      choix("Négocier le départ des trente", "Ils partent à l'aube, sur une seule nef, désarmée.", jours=3, contact=3),
                      choix("Repartir, et donner la position", "D'autres viendront, qui ne compteront pas les boulangers.", contact=2, confiance_tous=-30))},
    "sommet": {"nom": "Sommet sous dôme", "ordre": "Quatre dirigeants se verront dans un habitat neutre. On vous demande d'en être le garant.",
               "texte": "La lumière du dôme s'éteint. Dans le noir, quatre gardes ont la main à la ceinture.", "choix": (
                   choix("Parler, seul, jusqu'au retour de la lumière", "Vous racontez votre premier vol. À la lumière, tout le monde est assis.", eclat=True, contact=10),
                   choix("Faire fermer les portes par la sécurité", "On compte les gens, puis les armes. L'accord sera moins ambitieux.", poste="securite", contact=4),
                   choix("Évacuer tout le monde", "Chacun rentre avec sa version.", manque=0.5, contact=-8))},
    "epave": {"nom": "Habitat abandonné", "ordre": "Un habitat vide, que ses propriétaires ont cessé de payer. Un vaisseau y est encore à quai.",
              "texte": "Les lumières s'allument devant vous, pièce après pièce. Au bout du quai, il y a une nef endormie.", "choix": (
                  choix("Remorquer la nef", "Elle vous suit au bout d'un câble. Derrière vous, les lumières s'éteignent.", exige="sas", jours=8, epave=True, confiance_tous=10),
                  choix("Démonter ce qui se vend", "Trois jours de clés et de lampes frontales.", jours=3, butin=2200),
                  choix("Relever les noms sur les portes, et repartir", "Le client les lira à voix haute, une fois.", contact=6))},
    "repris": {"nom": "Coque volée au chantier", "ordre": "Un habitat a racheté un vaisseau volé, de bonne foi ou presque. Le propriétaire voudrait le revoir.",
               "texte": "Le vaisseau est dans leur hangar. Ils en ont fait une école : il y a des dessins sur les cloisons.", "remplace": (
                   ("Entrer, réveiller le garde, et partir avec", "Le reprendre de nuit, après la classe"), ("Il vous demande un reçu. Vous en écrivez un.", "Vous avez laissé les dessins sur la table, bien à plat."),
                   ("Racheter le vaisseau aux voleurs", "Le leur racheter"), ("Ils comptent deux fois.", "Ils achèteront une vraie école."), ("La peinture était encore humide.", "On vous donne un dessin."))},
    "ligne": {"nom": "Tenir un port", "ordre": "Un port attend l'attaque. Ses défenses sont automatiques, et demandent un humain pour dire quand.",
              "texte": "Les batteries du port demandent la permission de tirer. Elles donnent soixante et onze chances sur cent, et onze secondes pour répondre."},
    "temoin": {"nom": "Boîte noire", "ordre": "Un vaisseau est rentré sans son équipage. Trois récits circulent. On veut quelqu'un qui monte à bord.",
               "texte": "Vous avez vu le bord, et lu le journal. Ce n'est ni un accident, ni ce que votre client espère entendre."},
    "releves": {"nom": "Vol d'essai scientifique", "ordre": "Un laboratoire veut mesurer ce que votre propre coque fait au vent solaire. Il faut voler droit, longtemps.",
                "texte": "L'instrument donne une valeur impossible. La retrouver demande de tenir le cap dans une éruption."},
    "inspection": {"nom": "Contrôle en vol", "ordre": "Un paquebot jure que tout va bien à bord. Il a dit la même chose avant ses deux derniers incidents.",
                   "texte": "Les registres d'air sont parfaits. Trop. Le commandant vous invite à sa table, et il y a une enveloppe sous l'assiette."},
    "enquete": {"nom": "Transpondeur volé", "ordre": "Deux vaisseaux volent sous le même nom. L'un des deux a vidé un entrepôt.",
                "texte": "La piste mène à trois signatures de vol. Deux sont fausses. La troisième appartient à un ami du client."},
    "evacuation": {"nom": "Paquebot en perdition", "ordre": "Un paquebot perd sa pression au milieu de nulle part. On cherche tout ce qui a une coque et un pilote.",
                   "texte": "Il reste cent dix passagers et quarante minutes. Vous pouvez en prendre soixante sans risque."},
    "mediation": {"nom": "Mutinerie à juger", "ordre": "Un équipage a enfermé son capitaine. Les deux parties acceptent un arbitre, à condition qu'il commande lui aussi.",
                  "texte": "Le deuxième soir, le capitaine demande à parler seul avec vous. L'équipage regarde.", "remplace": (("Laisser partir la délégation", "Laisser repartir chacun de son côté"),)},
    "blocus": {"nom": "Couloir fermé", "ordre": "Une escadre interdit un couloir de vol depuis onze semaines. On vous demande d'y passer le premier, au vu de tous.", "remplace": (("Le port se rouvre", "Le couloir se rouvre"),)},
    "mine": {"nom": "Équipage prisonnier", "ordre": "Un cargo s'est encastré dans la glace. Les robots de secours attendent une autorisation qui ne vient pas.",
             "texte": "Vingt-six personnes, quatre heures d'air. Le robot refuse de découper la coque : son modèle prévoit deux morts, et il lui faut un humain pour signer."},
    "otages": {"nom": "Vaisseau détourné", "ordre": "Un équipage a pris son propre paquebot, et ses passagers avec. On veut quelqu'un qui puisse parler sans délai de transmission.",
               "suite": {"otages": True, "cible": "le paquebot"}},
    "pacification": {"nom": "Escorte de trêve", "ordre": "Deux flottes rentrent chez elles par le même couloir. Il faut quelqu'un entre les deux, et que ce quelqu'un ne soit pas une machine.",
                     "texte": "Au matin, chaque flotte accuse l'autre d'avoir quitté sa route de quarante mètres.", "choix": (
                         choix("Mesurer vous-même, avec un pilote de chaque camp", "Onze mètres. Une erreur de calage. On rit, puis on se souvient qu'on ne se parle pas.", jours=1, contact=4),
                         choix("Trancher d'après l'archive", "Les deux cartes sont justes : elles n'ont pas la même année.", exige="archive", contact=3),
                         choix("Donner raison à la plus grosse flotte", "Le calme dure le temps de le dire.", contact=-4)),
                     "suites": (("Une navette sans feux passe d'une flotte à l'autre. À bord, des gens très jeunes, qui ne savent pas que vous les voyez.", (
                         choix("Vous placer devant, tous feux allumés", "Elle freine. On agite une main derrière la vitre. Elle rentre.", eclat=True, choc=200, confiance_tous=20, contact=8),
                         choix("Tirer un coup de semonce", "Elle fait demi-tour. L'autre flotte a tout vu, et arme ses tourelles.", exige="arme", contact=1),
                         choix("Ne rien voir", "Au matin, une tourelle a sauté, et il manque un homme.", manque=0.5, contact=-7, confiance_tous=-20))),)},
    "assaut": {"nom": "Forteresse volante", "ordre": "Un cuirassé rebelle ferme un couloir entier. Il abrite des soldats, et les familles qu'ils n'ont pas voulu laisser.",
               "texte": "Le cuirassé vous accroche avec quatre radars. Son commandant vous donne le nombre de familles à bord. Vous n'avez aucun moyen de vérifier.",
               "etape": {"cible": "le cuirassé"}, "remplace": (("La station est aveugle, et entière.", "Le cuirassé est aveugle, et entier."), ("qu'elle ne soit prête", "qu'il ne soit prêt"),
                                                               ("Elle ne le sera jamais.", "Il ne le sera jamais."), ("La station ne tire plus.", "Le cuirassé ne tire plus."))},
}
