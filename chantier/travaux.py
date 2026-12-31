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
from . import personnes as PE
from . import propulsions as PR
from . import voix as VO
from .conversions import version
from .conversions import choix as _c

ECLAT = 8          # service gagné en un seul choix : à partir de là, c'est une action d'éclat
OFFRES = 6         # par port, en plus de l'ordre en cours
FAISABLES = 2      # au moins, à la portée du vaisseau, quand il y en a
AU_MOINS = 2       # quand le monde ne demande rien
PAR_NIVEAU = 0.5   # gain de plus par niveau
CONTACT = 5        # ce que rapporte une mission tenue ; un abandon coûte autant


# grade : à partir duquel on la propose. credits, influence : au niveau 0, pour un trajet moyen.
# clients : genres d'organisations. libre : proposée aussi à un vaisseau sans l'ONU. quete : unique, laisse ce souvenir.
# requis : tuiles sans lesquelles on ne part pas. suites : étapes de plus, quand il faut décider plusieurs fois.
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
    "repris": {"nom": "Vaisseau volé à reprendre", "grade": 1, "credits": 2200, "influence": 4, "clients": ("corporation", "etat", "onu", "syndicat"), "libre": True, "rare": 3,
               "ordre": "On a volé un vaisseau, et l'on sait où il dort. Rapportez-le, sans demander comment il a été perdu.",
               "texte": "Il est à quai dans un port sans nom, avec une peinture fraîche. Une seule personne le garde, et elle dort.", "choix": (
                   _c("Entrer, réveiller le garde, et partir avec", "Il vous demande un reçu. Vous en écrivez un.", eclat=True, exige="sas", jours=2, contact=6),
                   _c("Racheter le vaisseau aux voleurs", "Ils comptent deux fois. Le client rembourse, en partie.", manque=0.5, contact=3),
                   _c("Le reprendre, et le garder", "Au client, vous direz que vous êtes arrivé trop tard.", exige="sas", jours=2, prise=True, manque=1, contact=-15, confiance_tous=-15),
                   _c("Repartir sans lui", "La peinture était encore humide.", manque=0.9, contact=-4))},
    # Guerre, secours et maintien de la paix. L'ordre met des minutes ou des heures à venir : on décide sans lui.
    "mine": {"nom": "Galerie effondrée", "grade": 0, "credits": 600, "influence": 6, "clients": ("syndicat", "corporation", "ong", "onu"), "libre": True,
             "ordre": "Des mineurs sont coincés sous la glace. Les robots de secours attendent une autorisation qui ne vient pas.",
             "texte": "Vingt-six personnes, quatre heures d'air. Le robot de forage refuse de creuser : son modèle prévoit deux morts, et il lui faut un humain pour signer.", "choix": (
                 _c("Signer, et descendre avec le robot", "Il creuse à l'endroit que vous montrez. Vingt-six remontent. Vous relisez longtemps votre signature.", eclat=True, choc=200, confiance_tous=30, contact=8),
                 _c("Percer d'abord un conduit d'air", "Cela prend deux jours, et tout le monde respire.", exige="atelier", jours=2, contact=5),
                 _c("Attendre l'autorisation", "Elle arrive au bout de cinq heures. Elle est complète, et bien écrite.", manque=0.7, contact=-8, confiance_tous=-30))},
    "otages": {"nom": "Prise d'otages", "grade": 1, "credits": 1500, "influence": 9, "clients": ("onu", "etat", "corporation"), "libre": True,
               "ordre": "Un équipage tient sa propre station, et ses passagers avec. On veut quelqu'un qui puisse parler sans délai de transmission.",
               "suite": {"otages": True, "cible": "la station"},
               "texte": "Une voix fatiguée répond. Elle demande de l'air, un avocat et des excuses. Derrière elle, un enfant chante.", "choix": (
                   _c("Donner l'air tout de suite, sans rien demander", "Deux bouteilles dans le sas. Six passagers sortent en échange, sans qu'on l'ait demandé.", contact=2, confiance_tous=10),
                   _c("Faire traîner, le temps d'écouter les cloisons", "On sait désormais où sont les gens, et qui dort.", poste="renseignement", jours=1),
                   _c("Poser un ultimatum", "La voix se tait. L'enfant aussi.", contact=-2, confiance_tous=-10)),
               "suites": (("Un coup de feu. La liaison est bonne, l'ordre d'intervenir est à trente minutes-lumière. Vous avez environ une minute.", (
                   _c("Entrer, tout de suite", "Quarante secondes, trois portes. Le coup était parti tout seul, et l'homme pleurait déjà.", eclat=True, exige="sas", poste="securite", combat="assaut", choc=150, contact=8),
                   _c("Rester en ligne, et parler", "Vous parlez du chant de l'enfant. Au bout d'une heure, la porte s'ouvre de l'intérieur.", eclat=True, poste="transmissions", contact=6),
                   _c("Attendre l'ordre", "L'ordre est d'intervenir. Il a une heure de retard.", manque=0.6, contact=-6, confiance_tous=-30))),)},
    "pacification": {"nom": "Maintien de la paix", "grade": 1, "credits": 1200, "influence": 10, "clients": ("onu", "ong", "etat"), "libre": True,
                     "ordre": "Un cessez-le-feu tient depuis neuf jours. Il faut quelqu'un entre les deux lignes, et que ce quelqu'un ne soit pas une machine.",
                     "texte": "Au matin, chaque camp accuse l'autre d'avoir déplacé une balise de quarante mètres.", "choix": (
                         _c("Mesurer vous-même, à pied, avec un délégué de chaque camp", "Onze mètres. Une erreur de cadastre. On rit, puis on se souvient qu'on ne se parle pas.", jours=1, contact=4),
                         _c("Trancher d'après l'archive", "Les deux cartes sont justes : elles n'ont pas la même année.", exige="archive", contact=3),
                         _c("Donner raison au plus fort", "Le calme dure le temps de le dire.", contact=-4)),
                     "suites": (("La nuit, un groupe armé avance vers la ligne. Ils sont jeunes, et ne savent pas que vous les voyez.", (
                         _c("Allumer tous vos feux, et marcher vers eux", "Ils s'arrêtent. Un seul homme, bras levés, c'est plus difficile à viser qu'un vaisseau.", eclat=True, choc=200, confiance_tous=20, contact=8),
                         _c("Tirer un coup de semonce", "Ils courent. L'autre camp a tout entendu, et double ses gardes.", exige="arme", contact=1),
                         _c("Ne rien voir", "Au matin, il manque deux balises et un homme.", manque=0.5, contact=-7, confiance_tous=-20))),)},
    "ligne": {"nom": "Tenir une ligne", "grade": 2, "credits": 3000, "influence": 9, "clients": ("onu", "etat"), "requis": ("antimissile",),
              "ordre": "Une flotte de machines avance. Les vôtres aussi. Les états-majors sont à une heure-lumière, et veulent un humain sur place pour dire quand.",
              "texte": "Vos machines demandent la permission de tirer les premières. Elles donnent soixante et onze chances sur cent, et onze secondes pour répondre.", "choix": (
                  _c("Refuser : tant que personne n'a tiré, rien n'est commencé", "Onze secondes passent. En face, quelqu'un a répondu la même chose.", choc=200, contact=2),
                  _c("Accorder la permission", "La première salve part avant la fin de votre phrase.", choc=350, confiance_tous=-10),
                  _c("Demander confirmation à l'état-major", "Deux heures. La question n'a plus de sens quand la réponse arrive.", choc=600, manque=0.3, contact=-4)),
              "suites": (("Un transport civil traverse la ligne, transpondeur allumé. Votre système le classe comme un leurre. Votre veilleur dit avoir vu quelqu'un au hublot.", (
                  _c("Croire votre veilleur, et couvrir le transport", "Quatre cents personnes passent sous votre ventre. Aucune ne saura ce que cela a coûté.", eclat=True, choc=450, confiance_tous=30, contact=6),
                  _c("Le faire suivre par vos drones", "C'était bien un transport. L'un des drones y a laissé une aile.", exige="hangar", contact=4),
                  _c("Croire le système", "Ce n'était pas un leurre.", manque=0.5, contact=-10, confiance_tous=-60))),)},
    "assaut": {"nom": "Assaut d'une station", "grade": 3, "credits": 5200, "influence": 11, "clients": ("etat", "onu", "corporation"), "requis": ("arme", "sas"),
               "etape": {"cible": "la station"}, "suite": {"scene": "reddition"},
               "ordre": "Une station armée ferme un couloir entier. Elle abrite des soldats, et ceux qui leur font la cuisine.",
               "texte": "La station vous accroche avec quatre radars. Son commandant vous donne le nombre de civils à bord. Vous n'avez aucun moyen de vérifier.", "choix": (
                   _c("Lui laisser une heure pour évacuer", "Neuf navettes sortent. Il en profite pour réparer une tourelle.", choc=300, contact=2, confiance_tous=10),
                   _c("Viser les radars et les tourelles, rien d'autre", "La station est aveugle, et entière.", exige="arme", combat="assaut", choc=400, contact=4),
                   _c("Tirer avant qu'elle ne soit prête", "Elle ne le sera jamais.", choc=150, confiance_tous=-50, contact=-2)),
               "suites": (("La station ne tire plus. Un sas s'ouvre. On vous fait signe, ou l'on vous tend un piège. L'ordre est à quarante minutes.", (
                   _c("Entrer, arme basse", "Le commandant vous tend une liste : les noms de tous ceux qui sont encore en vie. Elle est exacte.", eclat=True, choc=250, contact=8),
                   _c("Exiger qu'ils sortent un par un", "Cela prend trois jours. Personne ne tire.", jours=3, contact=4),
                   _c("Vous retirer", "Le couloir reste fermé.", manque=0.7, contact=-8))),)},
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


# --- La difficulté --------------------------------------------------------------------
# Une offre qui n'est pas de l'ONU ignore qui vous êtes : trop simple, juste, ou hors de portée.
ECARTS = (-2, -1, -1, 0, 0, 1, 2)
NIVEAU_MAX = 5
EQUIPAGES = (0, 11, 18, 40, 90, 140)  # à bord, pour une offre au-dessus de votre grade


def niveau(c, type_, onu, plancher=0):
    n = _tirage(c, type_, "niveau")
    return max(plancher, c.rang - n % 2 if onu else min(NIVEAU_MAX, c.rang + ECARTS[n % len(ECARTS)]))


def exiger(c, m):
    """Au-dessus de votre grade, le client veut du monde à bord."""
    if m["niveau"] > c.rang:
        m["personnes"] = EQUIPAGES[m["niveau"]]
    return m


_vols = {}   # pendant que l'on compose les offres d'un port, rien ne bouge : dix missions vers Mars, un seul calcul


def _vol(c, m):
    cle = (m["de"], m["vers"], str(m.get("troncons")), (m.get("etape") or {}).get("id"), m.get("passagers", 0), m.get("ua"), m.get("ravitaille"))
    if "bord" not in _vols or _vols["bord"] is not c:
        return PR.plan(c, m, etapes=False)   # ce qu'un port propose ne dépend pas des détours que l'on s'impose
    if cle not in _vols:
        _vols[cle] = PR.plan(c, m, etapes=False)
    return _vols[cle]


def obstacles(c, m):
    """Ce qui met une mission hors de portée du vaisseau tel qu'il est, même en parfait état."""
    p = []
    cabines = m.get("passagers", 0) - c.vaisseau.somme("passagers")
    if cabines > 0:
        p.append(f"il manque {cabines} cabine(s)")
    if m.get("personnes", 0) > c.personnes():
        p.append(f"il faut {m['personnes']} personnes à bord")
    p += [f"il faut : {C.TUILES[x]['nom'].lower()}" for x in m.get("requis", ()) if not c.vaisseau.nombre(x)]
    if A.arme_refusee(c, m["vers"]):
        p.append(f"{m['vers']} refuse ce que vous avez en soute")
    vol = _vol(c, m)
    if not vol or vol["refus"]:
        p.append("trop loin pour vos réserves")
    return p


def difficulte(c, m):
    if obstacles(c, m):
        return "hors de portée"
    ecart = m["niveau"] - c.rang
    return "ambitieuse" if ecart > 0 else "à votre mesure" if ecart > -2 else "très simple"


def _tirage(c, *cles):
    return H.tirage(c.graine, "offre", c.lieu, c.jour - c.quai, *cles)


def _genre(c, o):
    g = O.org(c.societe, o).genre
    return "etat" if g == "cite" else g  # une cité devenue indépendante commande comme un État


def _habitat(c, type_, client, vers, cadre):
    """Une mission en vol sur deux, et toute mission d'habitat, passe par un habitat de la région du port d'arrivée, celui du client s'il en a un. Les Confins sont loin : on en revient par la Ceinture."""
    if cadre != "habitat" and _tirage(c, type_, "habitat") % 2:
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
    """(crédits, influence) d'une offre."""
    return gain(TYPES[type_]["credits"], TYPES[type_]["influence"], niveau, ua or C.DISTANCES.get((de, vers)) or C.DISTANCES[vers, de])


def gain(credits_, influence, niveau, ua):
    """Un long trajet paie plus ; la Lune, à côté, paie moins."""
    distance = 0.35 + 0.4 * min(2.8, ua) + 0.1 * max(0, ua - 2.8)
    proche = 0.5 if ua < 0.1 else 1  # d'un quai à l'autre, personne ne s'en souvient longtemps
    return round(credits_ * (1 + PAR_NIVEAU * niveau) * distance / 10) * 10, round(influence * (1 + PAR_NIVEAU * niveau / 2) * proche)


def _etape(texte, choix, niveau, force=None, **plus):
    """Les chocs, les butins et le service grandissent avec le niveau."""
    r = []
    for x in choix:
        e = dict(x["effets"])
        if "choc" in e:
            e["choc"] = round(e["choc"] * (1 + 0.25 * niveau))
        if "butin" in e:
            e["butin"] = round(e["butin"] * (1 + PAR_NIVEAU * niveau))
        e["service"] = 5 + 2 * niveau if e.get("eclat") else 2
        v = VO.lire(texte, x["texte"])       # ce qu'en pense l'équipage : voir passes.py
        r.append({**x, "effets": e, **({"pour": v[0], "demande": v[1]} if v else {})})
    if any("combat" in x for x in r):
        plus = {"but": "voler", "force": min(3, niveau) if force is None else force, **plus}
    return {"moment": "route", "texte": texte, "choix": r, **plus}


def force(c, niveau, onu):
    """De 0 à 3, pour un combat. L'ONU tient compte de ceux que vous avez à bord."""
    return min(3, niveau, *([0 if c.personnes() < 15 else 1 if c.personnes() < 40 else 2 if c.personnes() < 80 else 3] if onu else []))




def _a_portee(c):
    """Les ports où ce vaisseau peut aller. Sans affaire qui impose le trajet, on ne lui demande rien d'autre."""
    return [l for l in A.ouverts(c) if l != c.lieu and not (_vol(c, {"de": c.lieu, "vers": l, "etapes": []}) or {"refus": True})["refus"]]


def _offre(c, type_, client, d=None, ports=None):
    """d : ce que le monde demande (demandes.py). Sans lui, la destination et le lieu sont tirés au sort."""
    t, onu = TYPES[type_], _genre(c, client) == "onu"
    cadre = "habitat" if d and d["habitat"] else ("vaisseau", "habitat")[_tirage(c, type_, "cadre") % 2]
    t = version(type_, t, cadre)
    ports = ports or [l for l in A.ouverts(c) if l != c.lieu]
    vers = d["vers"] if d else ports[_tirage(c, type_, "vers") % len(ports)]
    rang = d["niveau"] if d else niveau(c, type_, onu or "quete" in t, t["grade"])
    h = next((h for h in B.escales(c.societe) if h["id"] == d["habitat"]), None) if d and d["habitat"] else _habitat(c, type_, client, vers, cadre)
    troncons = [max(0.003, B.trajet(c.societe, a, b, c.monde["mois"])) for a, b in ((c.lieu, h["id"]), (h["id"], vers))] if h else None
    vol = _vol(c, {"de": c.lieu, "vers": vers, "troncons": troncons, "etape": {"id": h["id"]}, **{k: t[k] for k in ("passagers",) if k in t}}) if h else None
    if h and (not vol or vol["refus"]):
        h = None  # trop loin pour ce vaisseau : on ne lui propose pas ce détour
    credits_, influence = gains(type_, rang, vers, c.lieu, sum(troncons) if h else None)
    nom, f = O.org(c.societe, client).nom, force(c, rang, onu)
    detour, ou = {}, ""
    chef = c.societe["ames"].get(c.societe["orgs"][client]["dirigeant"])
    if chef:
        nom += f", par la voix de {chef['nom']}"
    if h:
        astre = B.lieu(B.generer(c.societe["graine"])[h["corps"]], h["nature"])
        detour = {"etape": {"id": h["id"], "nom": h["nom"]}, "troncons": troncons}
        ou = f" Arrêt prévu {O.a_ville(h['nom'])}, {B.NATURES[h['nature']].nom} {astre}."
    ordre, plus = t["ordre"], {}
    if d:
        ordre = f"{d['raison']} {DE.DEMANDES[d['besoin']]}"
        plus = {"cause": d["fait"], "objet": d["raison"], "delai": max(5, min(60, d["jour_limite"] - c.jour + c.quai)), **{k: d[k] for k in ("raison", "jour_limite", "evenement", "occurrence", "besoin", "camp", "sujet")}}
    return exiger(c, {"id": "contrat", **detour, "type": type_, "client": client, "niveau": rang, "titre": t["nom"], "de": c.lieu, "vers": vers, "delai": 60,
            "indemnite": round(credits_ * c.statut()["indemnite"]), "influence": influence, **{k: t[k] for k in ("passagers", "requis") if k in t},
            "ordre": f"Client : {nom}.{ou} {ordre}", **plus, "etapes": [_etape(t["texte"], t["choix"], rang, f, **t.get("etape", {})), *(_etape(x, choix, rang, f, **t.get("suite", {})) for x, choix in t.get("suites", ()))]})


def offres(c, sauf=()):
    """Les missions que ce port propose aujourd'hui : les quêtes, puis ce que le monde demande. Le hasard ne remplit que les ports où il ne se passe rien.
    sauf : évènements pour lesquels on cherche déjà un vaisseau autrement (evenements.py)."""
    if c.mission or not A.ouverts(c):
        return []
    _vols["bord"] = c
    try:
        return _composer(c, sauf)
    finally:
        _vols.clear()


def _composer(c, sauf):
    monde = [m for d in DE.besoins_du_monde(c, sauf) for m in [_offre(c, d["type"], d["client"], d)] if _genre(c, d["client"]) != "onu" or not obstacles(c, m)][:OFFRES]
    hasard = _au_hasard(c)
    quetes = [m for m in hasard if "quete" in TYPES[m["type"]]]
    autres = [m for m in hasard if m not in quetes and m["type"] not in {x["type"] for x in monde}]
    r = quetes + monde + autres[:max(0, AU_MOINS - len(monde))]
    # Un capitaine doit pouvoir choisir : assez d'offres à sa portée, à la place des dernières qui ne le sont pas.
    trop = [m for m in r if obstacles(c, m)]
    manquent = FAISABLES - (len(r) - len(trop))
    for m in [m for m in autres if m not in r and not obstacles(c, m)][:max(0, manquent)]:
        if len(r) >= OFFRES and trop:
            r.remove(trop.pop())
        r.append(m)
    return r


def _au_hasard(c):
    possibles = []
    for k, t in TYPES.items():
        if c.rang + max(ECARTS) < t["grade"] or not (c.onu or c.allegeance["statut"] == "service" or t.get("libre") or "quete" in t):
            continue
        if "rare" in t and _tirage(c, k, "rare") % t["rare"]:
            continue
        clients = [o for o in _clients(c, t) if c.rang >= t["grade"] or "client" not in t and _genre(c, o) != "onu"]
        if clients:
            client = max(clients, key=lambda o: (contact(c, o) // 5 + _tirage(c, k, o) % 10, o))  # un contact pense à vous plus souvent
            possibles.append(("quete" not in t, -t["grade"] if _tirage(c, k) % 2 else 0, _tirage(c, k, "ordre"), k, client))
    ports = _a_portee(c)
    r, reste = [], [_offre(c, k, client, ports=ports) for *_, k, client in sorted(possibles)]
    for m in reste:
        if _genre(c, m["client"]) == "onu" and obstacles(c, m):
            continue  # l'ONU ne demande que ce que ce vaisseau peut faire
        r.append(m)
    return r


def manque(c):
    """La part du gain perdue en route. Un assaut manqué ne vaut presque rien."""
    n = c.mission.get("manque", 0)
    return max(0.8, n) if c.mission.get("assaut") in ("repoussee", "abandonnee") else n


def terminer(c, m):
    """Ce que l'on gagne à l'arrivée, en plus de l'indemnité. Renvoie l'influence obtenue par faction."""
    part = max(0, 1 - manque(c))
    civils = c.mission.get("civils", 0)
    if civils:
        lier(c, m["client"], -min(20, civils))
        for p in c.equipage.values():
            p["confiance"] = max(0, p["confiance"] - min(150, 5 * civils))
        c.noter(f"{civils} civils sont morts. À bord, on connaît le chiffre exact.")
    f, servi = O.FACTION.get(O.org(c.societe, m["client"]).lieu, "ONU"), A.servi(c)
    n = round(m["influence"] * min(1, part) * (0.9 + 0.2 * PE.aptitude(c, "politique")))
    recu = {f: n}
    if servi != f:
        recu[servi] = (n + 1) // 2
    for k, v in recu.items():
        c.relations[k] += v
    lier(c, m["client"], CONTACT if part > 0.5 else -CONTACT)
    q = TYPES.get(m["type"], {}).get("quete")
    if q:
        c.quetes.append(q)
    if "raison" in m:
        c.noter(DE.issue_mission(c, m, part >= 0.5) or "Cette affaire s'était réglée sans vous.")
    return {k: v for k, v in recu.items() if v}


from . import demandes as DE  # noqa: E402 : il lit TYPES
