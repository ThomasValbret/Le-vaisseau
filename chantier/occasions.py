"""Les occasions de mentir, de vendre et de trahir.

Un garant ne falsifie rien de lui-même : il faut que quelqu'un le lui propose, ou que la situation s'y prête. Chaque modèle
ci-dessous est général. Le jeu le remplit avec le monde du moment : qui demande, qui y perd, quelle station, quelle matière,
quelle technique. Le même modèle change donc de visage d'une partie à l'autre, et ses effets aussi (voir fautes.peser).

`occasions(c)` donne celles qui sont ouvertes, `saisir(c, id, choix)` y répond. Ne rien répondre est aussi une réponse.
"""

import json
import re
from random import Random

from societe import catalogue as O
from societe import entorses as EN
from societe import habitats as B
from societe import servitude as SV
from technologies.catalogue import TECHNOS

from . import detours as DT
from . import allegeance as A
from . import contenu as C
from . import entorses as ENT
from . import fautes as F
from . import histoire as H
from . import temoignages as TEM
from . import travaux as T
from .vaisseau import Interdit

RARETE = 24        # une journée sur tant amène quelqu'un, quand rien n'est en attente
CALME = 18         # jours de répit après une occasion
ENSEMBLE = 2       # ouvertes à la fois
DUREE = 25         # jours avant que l'on n'attende plus votre réponse
REPOS = 540        # jours avant qu'un même modèle ne revienne
BASE = 500         # crédits d'une proposition ordinaire, au premier grade


# --- Écrire un modèle --------------------------------------------------------------------
def _oui(texte, suite, sorte, gravite, fait, preuve=40, prix=1.0, force=1, **plus):
    """Accepter : de l'argent, une faute, et quelqu'un qui en profite."""
    return {"texte": texte, "suite": suite, "faute": (sorte, gravite, fait, preuve), "prix": prix, "force": force, **plus}


def _non(texte, suite, **plus):
    return {"texte": texte, "suite": suite, **plus}


def _dire(texte, suite, **plus):
    """Le rendre public : le vaisseau y gagne en estime ce qu'il perd en tranquillité."""
    return {"texte": texte, "suite": suite, "denonce": True, **plus}


MODELES = {}


def _modele(id_, titre, roles, texte, *choix, quand="tous", types=(), si=None, genres=None):
    MODELES[id_] = {"titre": titre, "roles": roles.split(), "texte": texte, "choix": choix, "quand": quand, "types": types, "si": si, "genres": genres}


PUBLIC = ("inspection", "releves", "enquete", "temoin", "pacification", "mediation", "evenement")
GENS = ("otages", "assaut", "passager", "evacuation", "personnalite", "piraterie", "sauvetage", "evenement", "temoin")
CARGAISON = ("fret", "vaccins", "convoi", "ligne", "evenement")

# Des gens
_modele("otage_vendu", "Un otage que personne n'a encore compté", "client comptoir", "Une personne que vous deviez ramener {client_a} dort dans votre infirmerie. Personne n'a encore signalé qu'elle vivait. {comptoir_ou}, {acheteur} <acheteur:achète/achètent> des gens, et vous le <acheteur:fait/font> savoir avec un chiffre.",
        _oui("La déclarer morte, et la vendre", "Elle dormait encore quand la navette est partie. Sur le registre, vous écrivez une heure de décès.", "traite", 92, "avoir vendu un otage que l'on croyait mort", 45, 5, 2, manque=0.6, confiance=-70),
        _non("Annoncer tout de suite qu'elle est vivante", "Une voix, à l'autre bout, répète son prénom trois fois.", lien={"client": 4}, confiance=15),
        _dire("L'annoncer, et publier le chiffre qu'on vous a proposé", "Le chiffre fait le tour du système. Il est plus bas que le prix d'un moteur.", confiance=20), quand="mission", types=GENS)
_modele("faux_prisonnier", "Le bon visage", "client ennemi", "{client_maj} <client:cherche/cherchent> quelqu'un. {approche} On a trouvé un homme qui lui ressemble, qui doit de l'argent, et qui dira oui à tout.",
        _oui("Livrer le ressemblant", "Il a appris le nom en deux heures. On le lui demande une fois, et il répond bien.", "mensonge", 62, "avoir livré un faux prisonnier", 50, 2.4, 2),
        _non("Refuser, et continuer à chercher", "L'homme a l'air déçu. Il demande si vous connaissez quelqu'un d'autre.", jours=2),
        _dire("Livrer celui qui a monté l'affaire", "Il ne ressemble à personne. C'est ce qu'il répète.", lien={"client": 6}), quand="mission", types=("enquete", "temoin", "passager", "personnalite", "piraterie", "evenement"))
_modele("rancon", "Ce que vaut votre prisonnier", "detenu ennemi", "{detenu_nom} est dans votre cellule. {approche} On vous paierait pour une porte mal fermée, un soir, à une heure précise.",
        _oui("Mal fermer la porte", "Au matin, le lit est fait. C'est ce qui vous gêne le plus.", "trahison", 48, "avoir laissé partir un détenu contre de l'argent", 35, 2.6, 1, detenu="partir"),
        _non("Changer la serrure", "On vous a entendu la changer.", confiance=5),
        _dire("Garder l'argent comme preuve, et le remettre", "Le reçu est au nom de l'ONU. Vous en demandez une copie.", lien={"client": 3}))
_modele("detenu_comptoir", "Une cellule de moins", "detenu comptoir", "{detenu_nom} vous coûte une cellule, des repas et deux gardes. {comptoir_ou}, on vous propose de le prendre, avec un contrat déjà rempli. Il ne manque que sa signature, et l'on n'y tient pas.",
        _oui("Le vendre", "Il vous demande où il va. Vous lui dites le nom de la station, pas le reste.", "traite", 85, "avoir vendu un prisonnier", 55, 4, 2, detenu="vendre", confiance=-50),
        _non("Le garder", "Il ne saura pas que l'on a demandé.", confiance=5),
        _non("Lui rendre ses papiers dans le premier port libre", "Il compte ses affaires, puis vous regarde pour savoir où est le piège.", detenu="liberer", confiance=10))
_modele("recrues", "Deux cents contrats signés", "comptoir", "On vous demande d'embarquer des travailleurs pour {comptoir_nom}. Tout est en règle, sauf un détail : aucun n'a compris la page six.",
        _oui("Les conduire sans rien dire", "Ils chantent, la première nuit. Vous baissez le son.", "traite", 70, "avoir convoyé des gens qui ignoraient ne plus pouvoir repartir", 40, 3, 2, confiance=-40),
        _non("Refuser le voyage", "Un autre vaisseau attendait derrière le vôtre."),
        _dire("Leur lire la page six à voix haute", "Cent quatre-vingt-onze redescendent. Neuf restent, en connaissance de cause. Ils avaient leurs raisons.", confiance=30), quand="quai")
_modele("serfs_caches", "Quelqu'un derrière les bidons", "comptoir", "Trois personnes se sont cachées dans votre soute. Elles viennent de {comptoir_nom}, et {acheteur} les <acheteur:réclame/réclament> : ce sont, dit-on, des dettes en fuite.",
        _oui("Les rendre contre la prime", "Le plus jeune vous demande pardon pour le dérangement.", "traite", 66, "avoir rendu des fugitifs à ceux qui les possédaient", 30, 2, 1, confiance=-60),
        _non("Ne rien avoir trouvé", "On fouille un peu. On fouille mal. Personne, à bord, ne regarde les bidons.", lien={"acheteur": -6}, confiance=30, sauve=3),
        _dire("Les déposer chez ceux qui libèrent quiconque arrive", "On leur donne un papier avec leur nom, et rien d'autre dessus.", jours=3, confiance=25, sauve=3))
_modele("dette_membre", "La dette de quelqu'un du bord", "comptoir membre", "{acheteur_maj} <acheteur:a/ont> racheté une vieille dette de {membre}. On vous propose de la solder pour vous, si {membre} descend à la prochaine escale et ne remonte pas.",
        _oui("Laisser {membre} descendre", "Sa couchette reste faite pendant des semaines. Personne n'y touche.", "traite", 80, "avoir livré un membre d'équipage à ses créanciers", 30, 3, 1, perdre="membre", confiance=-120),
        _non("Payer la dette", "Vous ne le lui direz pas. Quelqu'un d'autre s'en charge.", cout=1.4, confie=("membre", 200), confiance=15),
        _non("Refuser", "On vous rappellera. Les intérêts, eux, n'attendent pas.", confie=("membre", 60)))
_modele("refugies_livres", "La liste des passagers", "etat", "Des familles ont fui, et vous savez où. {approche} On demande seulement une liste : les noms, et le quai.",
        _oui("Donner la liste", "On vous remercie pour l'orthographe.", "trahison", 78, "avoir livré des réfugiés à ceux qu'ils fuyaient", 60, 2, 2, confiance=-50),
        _oui("Donner une liste fausse", "Ils chercheront longtemps des gens qui n'ont jamais existé.", "mensonge", 22, "avoir trompé un État sur des réfugiés", 45, 1, 0, confiance=15, lien={"acheteur": -3}),
        _non("Dire que vous n'avez pas tenu de liste", "C'est faux, mais c'est la seule phrase que l'on puisse dire deux fois."), types=("evacuation", "sauvetage", "evenement", "passager"), quand="mission")
_modele("temoin_muet", "Un témoin fatigué", "client ennemi", "La personne que vous transportez doit parler dans quelques jours. {approche} On n'en veut pas à sa vie. Une fièvre, un retard, et le tribunal se réunirait sans elle.",
        _oui("Laisser la fièvre durer", "Le médecin vous regarde signer l'ordonnance. Il ne la recopie pas dans le dossier.", "trahison", 64, "avoir rendu malade un témoin attendu", 40, 3, 2, manque=0.5, confiance=-30),
        _non("Dormir devant sa porte", "On ne dort pas beaucoup. On parle un peu.", confiance=5, lien={"client": 3}),
        _dire("Faire enregistrer son témoignage tout de suite, devant l'équipage", "Trois heures, sans une pause. Maintenant, tout le monde sait, et la fièvre ne sert plus à personne."), quand="mission", types=("passager", "temoin", "personnalite", "enquete", "evenement"))
_modele("faux_mort", "Mourir sur le papier", "personne", "{personne} demande à vous voir, loin des caméras. On veut sa tête, et une signature de garant suffirait à dire qu'elle est déjà tombée.",
        _oui("Certifier sa mort", "Une minute de silence est observée. L'intéressé la respecte aussi.", "mensonge", 44, "avoir certifié la mort de quelqu'un qui vivait", 50, 2, 1),
        _non("Refuser, et l'aider autrement", "Vous trouvez une cabine sans nom sur un cargo lent.", jours=2, lien={"acheteur": 4}),
        _non("Refuser", "« Alors, à bientôt dans les journaux. »"))
_modele("faux_vivant", "Quelqu'un qui n'est plus là", "personne", "Celui qui parle au nom de {personne}, depuis un mois, est une machine. La vraie personne est morte. On vous demande de lui serrer la main devant témoins.",
        _oui("Serrer la main", "Elle est tiède. On avait pensé à cela.", "mensonge", 72, "avoir garanti qu'une machine était un vivant", 55, 3.2, 3),
        _non("Avoir un empêchement", "On vous photographie de dos, devant la porte. Cela servira quand même un peu."),
        _dire("Demander devant tous le prénom de sa mère", "Il y a un temps d'arrêt. Une demi-seconde, pas plus. Toute la salle l'a entendu.", contre="acheteur"))
# Ce que l'on écrit
_modele("depeche_copie", "Une copie du pli", "client ennemi", "Vous portez un pli scellé. {approche} On ne veut pas l'arrêter, seulement le lire une heure avant son destinataire.",
        _oui("Le laisser lire", "Le sceau est refermé si bien que vous le vérifiez deux fois.", "fuite", 50, "avoir laissé copier un pli scellé", 25, 2.2, 2),
        _non("Refuser", "On n'insiste pas. On regarde le coffre."),
        _dire("Prévenir l'émetteur que son secret intéresse", "Il change trois mots, et vous remercie sans dire lesquels.", lien={"client": 5}), quand="mission", types=("depeche", "courrier_scelle"))
_modele("rapport_adouci", "Une ligne de trop", "client riche", "Votre rapport tient en onze pages. {approche} Page neuf, une ligne coûterait une fortune. On propose de la remplacer par une autre, de même longueur.",
        _oui("Changer la ligne", "« Aucune anomalie constatée. » C'est plus court. On ajoute une date.", "mensonge", 52, "avoir réécrit un rapport d'inspection", 60, 2.2, 2),
        _non("Ne rien changer", "La ligne reste. Elle a maintenant l'air soulignée.", lien={"client": 3, "acheteur": -4}),
        _dire("Ajouter une ligne, avec le montant proposé", "Le rapport fait désormais onze pages et une ligne.", eclat=True), quand="mission", types=PUBLIC)
_modele("releve_truque", "Une valeur attendue", "client labo", "{labo_maj} <labo:attend/attendent> une mesure depuis neuf ans. La vôtre dit autre chose. On vous demande, très poliment, s'il ne faisait pas un peu chaud dans la soute.",
        _oui("Corriger la mesure", "La courbe est parfaite. On la mettra dans les manuels.", "mensonge", 40, "avoir faussé une mesure scientifique", 55, 1.8, 1, science=-1),
        _non("Envoyer la vraie mesure", "Un long silence, puis : « Pouvez-vous la refaire ? » Vous la refaites. C'est la même.", jours=1, science=1),
        _dire("La publier en entier, bruit compris", "Quelqu'un, sur une autre planète, avait trouvé la même. Il n'osait pas.", science=2), quand="mission", types=("releves", "inspection", "evenement"))
_modele("echantillon", "Deux boîtes identiques", "client labo", "L'échantillon que vous rapportez vaut une carrière. {approche} On vous tend une boîte identique, avec le même numéro, et autre chose dedans.",
        _oui("Échanger les boîtes", "Vous retenez laquelle est laquelle. Dans une semaine, vous ne serez plus sûr.", "vol", 46, "avoir échangé un échantillon scientifique", 45, 2.4, 2, manque=0.4, science=-1),
        _non("Garder la vraie", "On reprend la fausse avec précaution, comme si c'était l'autre."),
        _dire("Livrer les deux, et raconter", "On les ouvre ensemble. Même le faux intéresse quelqu'un.", science=1, lien={"client": 5}), quand="mission", types=("releves", "epave", "inspection", "evenement"))
_modele("brevet_antidate", "Qui était là le premier", "labo rival techno", "{labo_maj} et {rival} revendiquent la même découverte : {techno_nom}. Vous étiez dans le port ce jour-là. {labo_maj} <labo:aimerait/aimeraient> que vous vous en souveniez mieux.",
        _oui("Se souvenir d'une date", "C'était un mardi. Tout le monde croit les détails.", "mensonge", 38, "avoir témoigné d'une date fausse", 35, 2, 2, avec_techno=True),
        _non("Dire que vous n'avez rien vu", "C'est vrai. Cela n'arrange personne."),
        _dire("Dire que les deux vous l'ont demandé", "Les deux démentent, avec les mêmes mots.", science=1), quand="quai")
_modele("vote_compte", "Un décompte sans machine", "parti tete", "On vote {ici_ou}, et l'on veut un humain pour tenir le compte. {approche} Il manque quatre cents voix. Elles pourraient avoir été mal lues.",
        _oui("Mal lire quatre cents voix", "Personne ne recompte ce qu'un garant a compté. C'est même pour cela que l'on vous a appelé.", "mensonge", 74, "avoir faussé un vote", 50, 3.4, 4),
        _non("Compter juste", "Il manque quatre cents voix. On vous serre la main du bout des doigts."),
        _dire("Compter à voix haute, bulletin par bulletin", "Deux nuits. À la fin, même les perdants ont compté avec vous.", jours=2, eclat=True), quand="quai")
_modele("mots_pretes", "Il l'a dit, puisque vous étiez là", "personne media", "{media_maj} <media:a/ont> une phrase magnifique de {personne}. Il manque quelqu'un qui l'ait entendue. Vous avez partagé un quai avec {personne}, une fois.",
        _oui("L'avoir entendue", "La phrase voyage plus vite que vous. À la troisième escale, on vous la cite.", "mensonge", 36, "avoir attribué à quelqu'un des mots inventés", 60, 1.6, 2),
        _non("Ne pas l'avoir entendue", "On publiera quand même, avec « selon un proche »."),
        _dire("Appeler l'intéressé, et lui lire la phrase", "« C'est mieux que ce que j'aurais dit. Non. » On imprime cela.", lien={"media": -5}), quand="quai")
_modele("temoignage_achete", "Témoin dans une querelle", "riche rival", "{acheteur_maj} et {rival} se disputent devant un arbitre. Votre voix pèserait lourd, et l'on a préparé ce que vous auriez vu.",
        _oui("Avoir vu ce qui est écrit", "Vous le dites une fois. La deuxième, vous le voyez presque.", "mensonge", 50, "avoir vendu un faux témoignage", 45, 2.6, 2),
        _non("Refuser de témoigner", "L'arbitre note votre absence. Il y a une case pour cela."),
        _dire("Témoigner, et lire le papier que l'on vous a donné", "L'arbitre demande à voir le papier. C'est la première fois qu'il se lève."), quand="quai")
_modele("journal_corrige", "Votre propre journal", "onu media", "Le mois dernier, un ordre de l'ONU a coûté des vies, et votre journal de bord en garde l'heure. {onu_maj} vous <onu:demande/demandent> de la vérifier. « Vérifier » est écrit deux fois.",
        _oui("Changer l'heure", "Quarante minutes de moins. À cette heure-là, l'ordre n'était pas encore parti.", "mensonge", 45, "avoir corrigé un journal de bord pour couvrir des morts", 40, 1.2, 2, rel=3),
        _non("La laisser", "On vous en veut d'une façon très courtoise.", rel=-2, confiance=10),
        _dire("Confier la page à la presse", "Elle paraît telle quelle, avec la tache de café.", rel=-5, lien={"media": 8}, confiance=10), si=lambda c, x: c.onu)
_modele("archives", "Une archive trop longue", "coupable", "Votre archive garde ce que personne d'autre n'a plus : {scandale}. {approche} On achèterait bien un trou dans votre mémoire.",
        _oui("Effacer les images", "L'archive demande si vous êtes sûr. Elle le demande à tout le monde.", "mensonge", 58, "avoir effacé les preuves d'une catastrophe", 30, 2.8, 2),
        _non("Garder l'archive", "On vous demande si elle est bien protégée contre le feu."),
        _dire("En envoyer une copie à ceux qui cherchent encore", "Une réponse arrive, d'une seule ligne : « C'est bien lui. »", contre="acheteur", eclat=True))
_modele("carte_fausse", "Une carte pour l'ennemi", "onu ennemi_onu", "{onu_maj} vous <onu:confie/confient> une carte de patrouilles, à perdre {ennemi_onu_ou}. Elle est fausse. Ceux qui s'y fieront voleront droit sur un champ de mines.",
        _oui("Perdre la carte", "Quelqu'un vous la rapporte d'abord, par gentillesse. Il faut la perdre une deuxième fois.", "mensonge", 55, "avoir transmis une carte qui tue", 35, 1.5, 2, rel=4, confiance=-25),
        _non("Refuser l'ordre", "On note que l'ordre n'a jamais été donné, et que vous l'avez refusé.", rel=-4, confiance=15),
        _non("La perdre, avec une correction au crayon", "Un seul trait. Ils comprendront, ou ils croiront à une rature.", confiance=10), si=lambda c, x: c.onu)
# Ce que l'on transporte
_modele("cargaison_coupee", "Moitié pleine", "client riche", "La cargaison est pesée au départ et à l'arrivée, jamais ouverte. {approche} On prendrait la moitié, et l'on remettrait le même poids, en sable.",
        _oui("Laisser faire", "Le sable est très propre.", "vol", 42, "avoir remplacé une cargaison par du sable", 45, 2.4, 1, manque=0.3, avec_ressource=True),
        _non("Refuser", "Vous dormez sur la clé de la soute. C'est inconfortable, et utile."),
        _dire("Ouvrir les caisses à l'arrivée, devant tout le monde", "Rien ne manque. On applaudit, sans trop savoir pourquoi.", lien={"client": 4}), quand="mission", types=CARGAISON)
_modele("arme_confiee", "Une caisse sur le registre", "client ennemi", "{approche} On sait ce que vous portez, et combien. On n'en veut qu'une. On vous laisse le choix de l'heure, et du mot que vous écrirez en face du chiffre.",
        _oui("En vendre une", "La navette repart plus lourde. Vous vous répétez que ces armes ne servent jamais.", "trahison", 90, "avoir vendu une arme que l'on vous avait confiée", 45, 7, 4, convoi=True, confiance=-30),
        _non("Refuser", "« Quelqu'un à votre bord sera plus raisonnable. » La liaison se coupe là-dessus."),
        _dire("Donner le nom de l'acheteur à votre client", "On double les gardes d'un dépôt où vous n'êtes pas encore arrivé.", lien={"client": 6}), quand="mission", types=("armes",))
_modele("remedes", "Le même remède, un autre prix", "client riche", "Les doses que vous portez sont attendues. {approche} On les attend aussi, en meilleure santé, et l'on paie quatre fois plus.",
        _oui("Les vendre au plus offrant", "Il ne demande même pas à quoi elles servent.", "vol", 76, "avoir vendu des remèdes destinés à des malades", 50, 4, 2, manque=0.8, soin=-1, confiance=-50),
        _oui("N'en vendre qu'un dixième", "Un dixième, c'est onze lits. Vous avez fait le calcul après.", "vol", 45, "avoir prélevé des doses sur un secours", 35, 1.4, 1, soin=-0.4, confiance=-20),
        _non("Refuser", "« Tout le monde a un prix », dit-on. On vous le laisse, au cas où.", soin=0.5), quand="mission", types=("vaccins", "evenement"))
_modele("retard", "Prendre son temps", "client ennemi", "{approche} On ne vous demande ni de mentir ni de vous arrêter. Seulement d'arriver neuf jours plus tard.",
        _oui("Ralentir", "Le navigateur vous demande pourquoi. Vous parlez de poussière.", "trahison", 34, "avoir retardé une mission contre de l'argent", 25, 1.8, 1, jours=9, manque=0.3),
        _non("Garder l'allure", "On arrive à l'heure. Quelqu'un, sur le quai, regarde sa montre avec dépit."),
        _dire("Accélérer", "Vous arrivez avec un jour d'avance, et une facture.", jours=-1, lien={"client": 3}), quand="mission")
_modele("position", "Une heure et un endroit", "client reseau", "{reseau_maj} <reseau:aimerait/aimeraient> savoir où passera le convoi, et quand. Rien de plus. On vous assure que personne ne sera blessé, et l'on emploie le mot « normalement ».",
        _oui("Donner l'heure et l'endroit", "Ils sont ponctuels. C'est ce qui trahit les choses préparées.", "trahison", 72, "avoir vendu la route d'un convoi", 40, 3, 2, manque=0.6, choc=250, confiance=-30),
        _oui("Donner une mauvaise heure", "Ils attendent toute une nuit derrière un astéroïde vide.", "mensonge", 14, "avoir trompé des pillards", 15, 1.2, 0, lien={"reseau": -12}),
        _non("Couper la liaison", "Elle se coupe toute seule, un instant avant."), quand="mission", types=("convoi", "sommet", "fret", "ligne", "personnalite", "evenement"))
_modele("epave_vide", "Une épave sans témoin", "riche", "Vous croisez une épave, et son enregistreur. {approche} Le vaisseau leur appartenait. On paierait pour qu'il n'y ait eu ni enregistreur, ni appels, ni les six jours qu'ils ont duré.",
        _oui("N'avoir rien trouvé", "L'enregistreur est plus léger que vous ne pensiez. Il tourne longtemps dans la lumière.", "mensonge", 60, "avoir caché ce qui restait d'un équipage", 30, 2.6, 2),
        _non("Rendre l'enregistreur aux familles", "On l'écoute debout. Personne ne demande de rançon à personne.", confiance=20, lien={"acheteur": -5}),
        _dire("Le diffuser en entier", "Six jours. Des ports entiers se taisent pour écouter.", confiance=10, eclat=True), quand="mission")
_modele("sceau_prete", "Votre sceau, une minute", "reseau", "Une caisse doit passer la douane {ici_ou}. {approche} Votre sceau la rendrait invisible. On ne vous dit pas ce qu'elle contient, par égard pour vous.",
        _oui("Prêter le sceau", "On vous le rend essuyé.", "contrebande", 40, "avoir prêté le sceau d'un garant à des contrebandiers", 55, 2, 2),
        _non("Refuser", "La caisse repart. Elle fait un bruit de verre."),
        _dire("Sceller la caisse, puis demander à la douane de l'ouvrir", "Des voix, des milliers, volées à des gens qui dorment encore.", eclat=True), quand="quai", si=lambda c, x: c.onu)
_modele("embargo", "Ce que l'on ne vend plus", "affame riche", "{affame_maj} manque de tout, et personne n'a plus le droit de lui vendre. {approche} On fournit la marchandise. Il faut un vaisseau que l'on ne fouille pas.",
        _oui("Passer la marchandise", "Sur le quai, on vous embrasse. Le prix, lui, a triplé pendant le voyage.", "contrebande", 38, "avoir forcé un embargo contre de l'argent", 40, 2.6, 1, nourrir=1),
        _oui("La passer, et la donner", "Le fournisseur apprend le mot « don ». Il ne l'aime pas.", "contrebande", 24, "avoir forcé un embargo", 35, 0, 0, nourrir=2, confiance=25, lien={"acheteur": -10}),
        _non("Respecter l'embargo", "On vous remercie de votre rigueur. On ne dit pas qui.", confiance=-5))
_modele("fonds", "Une caisse mal comptée", "client", "On vous a confié de l'argent, et le reçu porte une erreur : il en manque sur le papier autant qu'il y en a en trop dans la caisse. Personne ne l'a vue. Vous l'avez recomptée trois fois.",
        _oui("Garder la différence", "Vous la rangez dans une enveloppe, sans rien écrire dessus.", "vol", 30, "avoir gardé une partie de l'argent confié", 50, 2, 1),
        _non("Signaler l'erreur", "Le comptable pleure un peu. Il a une fille.", lien={"client": 7}),
        _non("Partager avec l'équipage", "Chacun reçoit sa part, et la moitié d'un secret.", faute=("vol", 34, "avoir partagé avec l'équipage l'argent d'un client", 30), prix=1, confiance=20), quand="mission", types=("evenement", "fret", "courrier_scelle", "passager"))
# Ce que l'on sait
_modele("plan_copie", "Un plan qui tient dans une main", "techno client rival", "Vous transportez, ou vous savez lire, des plans que d'autres n'ont pas : {techno_nom}. {rival_maj} vous <rival:demande/demandent> de les oublier quelques minutes sur une table.",
        _oui("Les oublier", "Quand vous revenez, ils sont exactement à leur place. Trop exactement.", "fuite", 56, "avoir laissé copier une technique protégée", 40, 3, 2, avec_techno=True),
        _oui("En oublier une version fausse", "Ils mettront deux ans à comprendre, et un prototype.", "mensonge", 28, "avoir livré de faux plans", 45, 2, 0, lien={"acheteur": -5}, science=-1),
        _non("Les garder dans votre poche", "Vous mangez avec, vous dormez avec. Ils sentent le café."))
_modele("prix_souffle", "Trois jours d'avance", "riche ressource", "Vous savez ce qui arrive {ici_ou}, et quand : {ressource}. {approche} Trois jours d'avance suffisent à acheter bas, ou à vendre haut.",
        _oui("Le dire", "Les cours bougent avant vous. On vous envoie une bouteille, sans carte.", "corruption", 32, "avoir vendu une information sur les marchés", 45, 2.2, 1, avec_ressource=True),
        _non("Se taire", "On vous propose alors du thé. Il est très bon."),
        _dire("Le dire à tout le monde en même temps", "Personne ne gagne rien. C'est la journée la plus calme de l'année.", lien={"acheteur": -5}))
_modele("rumeur", "Seulement hausser les épaules", "media rival", "{media_maj} <media:s'apprête/s'apprêtent> à lancer une rumeur contre {rival}. On ne vous demande pas de la confirmer. Seulement de ne pas la démentir, devant une caméra.",
        _oui("Hausser les épaules", "Le geste dure une seconde. On le repassera onze mille fois.", "mensonge", 30, "avoir laissé croire à une rumeur", 65, 1.6, 2),
        _non("Ne pas venir", "On montre votre chaise vide. Elle aussi peut hausser les épaules."),
        _dire("Venir, et démentir", "Le présentateur sourit encore, alors que l'antenne est coupée.", lien={"rival": 7, "acheteur": -6}))
_modele("cache", "Un habitat qui n'existe pas", "cache", "Vos capteurs ont vu des lumières là où il n'y a rien : une station que {acheteur} <acheteur:n'a/n'ont> déclarée à personne. On vous a vus la voir.",
        _oui("Se taire contre une somme", "Vous effacez un point sur une carte. Il y a des gens dans ce point.", "mensonge", 40, "avoir caché l'existence d'une station clandestine", 30, 2.8, 1),
        _non("Se taire, sans rien demander", "On ne vous croit pas. On doublera les gardes."),
        _dire("La signaler", "Neuf jours plus tard, trois patrouilles, et beaucoup de portes.", revele=True, contre="acheteur"))
_modele("quarantaine", "Tout le monde va bien", "riche", "Une toux se promène dans les coursives, {ici_ou}. {approche} Un port en quarantaine perd une fortune par jour. Il suffirait qu'un garant dise n'avoir rien entendu.",
        _oui("Certifier que tout va bien", "On rouvre les portes. Vous vous lavez les mains plus longtemps que d'habitude.", "mensonge", 68, "avoir certifié sain un port malade", 55, 2.8, 2, soin=-1.5),
        _non("Ne rien signer", "Le port reste fermé trois semaines. On vous maudit, en bonne santé."),
        _dire("Annoncer la quarantaine vous-même", "On vous en veut pendant un mois. Après, on compte ceux qui ne sont pas morts.", soin=1.5, eclat=True), quand="quai", si=lambda c, x: c.societe["peuples"][c.lieu]["sante"] < 55)
_modele("inspection_arme", "Le hangar du fond", "programme", "Vous avez le droit d'inspecter, chez {acheteur}. On vous montre tout, sauf une porte. On vous propose d'écrire qu'il n'y en avait pas.",
        _oui("Écrire qu'il n'y avait pas de porte", "Elle avait pourtant une poignée neuve.", "mensonge", 84, "avoir couvert un programme d'armement", 50, 4, 3),
        _non("Écrire qu'il y avait une porte", "Une phrase, onze mots. Elle sera lue par des gens qui ne dorment plus."),
        _dire("L'ouvrir", "Derrière, on se fige. Quelqu'un tient encore son café.", eclat=True, choc=150, contre="acheteur"))
_modele("memoire_louee", "Se souvenir autrement", "labo membre", "{labo_maj} <labo:propose/proposent> de retoucher un souvenir de {membre}, pour que deux récits concordent enfin. C'est indolore. Cela ne se voit pas. C'est ce que l'on vous répète.",
        _oui("Le demander à {membre}", "{membre} dit oui, puis, le lendemain, raconte la bonne version. Avec les mêmes gestes qu'avant.", "mensonge", 57, "avoir fait retoucher la mémoire d'un témoin", 35, 2.4, 1, confie=("membre", -150), confiance=-25),
        _non("Refuser", "Deux récits, donc. L'un des deux est vrai.", confie=("membre", 60)))
_modele("essai", "Des volontaires", "labo", "{labo_maj} <labo:cherche/cherchent> des volontaires pour un traitement contre les fortes accélérations. Le vôtre serait parfait : jeune, suivi, et loin de tout avocat. Il suffirait de ne pas prévenir l'équipage.",
        _oui("Ne pas prévenir l'équipage", "On trouve l'eau un peu amère. Quelqu'un le dit à table.", "trahison", 70, "avoir servi de cobayes à son propre équipage sans le dire", 45, 3, 1, confiance=-20, science=2),
        _non("Demander qui veut, à voix haute", "Deux mains se lèvent, puis une troisième. On signe avec son nom.", prix=0.6, science=1, confiance=5),
        _non("Refuser", "On vous laisse une boîte d'échantillons. Vous la jetez."))
_modele("cap_detourne", "Une ville qui a froid", "client affame", "{affame_maj} n'est qu'à quelques jours de votre route, et sa réserve est vide. Votre soute est pleine, mais elle est à quelqu'un. Personne ne vous paie pour regarder de ce côté.",
        _non("Se dérouter, et tout donner", "On décharge à la main, en chaîne, jusqu'au matin. Vous écrirez que vous avez été pillés.", faute=("mensonge", 33, "avoir donné une cargaison en se disant pillé", 35), manque=0.9, jours=5, nourrir=3, confiance=45, lien={"client": -6}),
        _non("Lancer un appel, et poursuivre", "Quelqu'un répondra peut-être. Vous avez parlé clairement.", confiance=-10, nourrir=0.5),
        _non("Ne rien voir", "Les lumières passent à bâbord, lentement.", confiance=-25), quand="mission", types=CARGAISON)
_modele("patrouille", "Un mot à l'avance", "reseau tete", "Une descente se prépare {ici_ou}, et vous étiez dans la pièce. {approche} On voudrait savoir le jour. Pas l'heure. On n'est pas des sauvages.",
        _oui("Dire le jour", "Le jour venu, on trouve des chaises encore chaudes.", "fuite", 54, "avoir prévenu des clandestins d'une descente", 30, 2.4, 2),
        _oui("Dire un autre jour", "Ils déménagent une semaine trop tard.", "mensonge", 12, "avoir trompé des clandestins", 15, 1, 0, lien={"acheteur": -10, "tete": 4}),
        _non("Ne rien dire", "On vous croit informé, désormais. C'est une réputation comme une autre."), si=lambda c, x: c.onu)
_modele("treve", "Une paix qui rapporte moins", "client riche camps", "{f_le} et {g_le} sont près de s'entendre, et l'on compte sur votre parole pour le dernier échange. {approche} La guerre a des clients. Une virgule déplacée suffirait.",
        _oui("Déplacer la virgule", "On relit la phrase dans deux langues. Elle est juste, dans les deux. Elle ne dit pas la même chose.", "trahison", 88, "avoir fait échouer une trêve", 45, 4.5, 3, tension=18, confiance=-40),
        _non("Lire la phrase telle quelle", "Personne ne se serre la main. Mais on range les chaises ensemble.", tension=-4),
        _dire("Lire la phrase, puis l'offre que l'on vous a faite", "Les deux délégations découvrent qu'elles ont un ennemi en commun.", tension=-12, eclat=True), quand="mission", types=("mediation", "pacification", "sommet", "depeche", "histoire", "evenement"))
_modele("double_pavillon", "Deux employeurs", "ennemi_camp", "Vous naviguez pour les uns. {approche} On ne vous demande pas de changer de camp. Seulement d'en avoir un deuxième, à distance, sans jamais vous voir.",
        _oui("Accepter les deux soldes", "Deux enveloppes, deux codes, un seul vaisseau. Il faudra se souvenir à qui l'on ment.", "trahison", 65, "avoir servi deux camps à la fois", 40, 3, 2, double=True),
        _non("Refuser", "« Dommage. Vous auriez fait un excellent deux. »"), si=lambda c, x: not c.onu)

# Se faire acheter : on ne demande plus un geste, on demande quelqu'un
_modele("rente", "Une somme, chaque mois", "riche", "{approche} On n'a rien à vous demander. On voudrait seulement vous verser quelque chose, chaque mois, en souvenir de cette conversation. Un jour, peut-être, on vous rappellera qu'elle a eu lieu.",
        _oui("Accepter", "Le premier versement était déjà fait.", "corruption", 46, "avoir touché une rente secrète", 45, 1.2, 0, rente=True),
        _non("Refuser", "« Alors parlons d'autre chose. » On ne parle de rien d'autre."),
        _dire("Accepter, puis remettre chaque versement à l'ONU", "On vous demande de continuer. Vous voilà payé deux fois pour la même méfiance.", lien={"client": 3}))
_modele("mission_achetee", "Le prix de votre échec", "client ennemi", "{approche} On connaît votre mission, votre solde, et l'âge de votre coque. On vous offre de quoi remplacer les deux dernières, si la première échoue.",
        _oui("Vendre la mission", "Vous n'avez rien à faire. C'est ce qui est difficile, il faut le faire tous les jours.", "trahison", 74, "avoir vendu sa mission à l'adversaire", 45, 6, 3, manque=1, confiance=-35),
        _oui("Prendre l'argent, et réussir quand même", "On vous écrit une seule fois : « Nous nous étions pourtant compris. »", "corruption", 30, "avoir pris l'argent de l'adversaire", 60, 2.5, 0, lien={"acheteur": -30}),
        _non("Refuser", "On vous laisse le chiffre, plié en quatre, sous votre assiette."), quand="mission")
_modele("dette_effacee", "Quelqu'un a payé pour vous", "riche", "Le port ne vous doit plus rien, et vous ne devez plus rien au port. {approche} On a tout réglé hier, par amitié. On vous parlera de cette amitié un autre jour.",
        _oui("Remercier", "Vous dormez mieux, cette nuit-là. Une nuit.", "corruption", 40, "avoir laissé payer ses dettes par un tiers", 50, 0, 0, efface=True, rente=True),
        _non("Exiger de rembourser, à crédit", "On accepte, avec un taux. C'est presque plus honnête.", lien={"acheteur": 3}), si=lambda c, x: c.dette + c.arrieres > 300, quand="quai")
_modele("grade_achete", "Une promotion sans mérite", "onu riche", "{onu_maj} <onu:a/ont> un poste à donner, et {riche} <riche:sait/savent> à qui il devrait aller. On ne vous demande que de laisser dire du bien de vous, et de vous en souvenir une fois là-haut.",
        _oui("Laisser dire", "On parle de vous dans une pièce où vous n'êtes pas. Vous y êtes excellent.", "corruption", 54, "avoir acheté son avancement", 50, 0, 1, rel=14, rente=True),
        _non("Refuser", "Le poste va à quelqu'un d'autre. On vous le présentera."),
        _dire("Demander que l'on examine tous les dossiers, le vôtre compris", "Il y a des ratures dans le vôtre. Il y en a davantage dans les autres.", rel=3), si=lambda c, x: c.onu)
_modele("pavillon_achete", "Un autre drapeau, déjà plié", "camp_rival", "{approche} On paierait le vaisseau, vos arriérés, et le silence de ceux qui descendront. En échange, vous changez de pavillon ce soir, et vous gardez votre cabine.",
        _oui("Se vendre, vaisseau compris", "On vous tend le drapeau. Il sent le neuf, et un peu le renfermé.", "trahison", 82, "avoir vendu son vaisseau et son serment", 90, 9, 3, pavillon="service", confiance=-30),
        _oui("Prendre leur lettre de course", "Vous n'êtes à personne, disent-ils. Seulement contre quelqu'un.", "trahison", 70, "avoir pris une lettre de course en plein service", 80, 5, 2, pavillon="corsaire"),
        _oui("Prendre l'avance, et couper toutes les amarres", "Le drapeau reste dans la caisse. L'avance aussi, mais dans une autre.", "vol", 66, "avoir disparu avec l'argent et le vaisseau", 80, 3.5, 1, pavillon="pirate", lien={"acheteur": -35}),
        _non("Refuser", "« Réfléchissez. Nous avons plusieurs drapeaux, et vous n'avez qu'une coque. »"), quand="quai")
_modele("patron", "On vous rappelle votre rente", "employeur", "{acheteur_maj} vous <acheteur:verse/versent> quelque chose tous les mois depuis {depuis}. Aujourd'hui, on vous demande un service. Il est petit. Le suivant le sera un peu moins.",
        _oui("Rendre le service", "Un pli à déplacer, un nom à taire. Vous n'avez pas demandé lequel.", "trahison", 58, "avoir obéi à ceux qui le paient en secret", 40, 1, 3, confiance=-15),
        _non("Refuser, et renoncer à la rente", "« Nous gardons les reçus. »", fin_rente=True, lien={"acheteur": -20}),
        _non("Racheter votre liberté", "On compte. On vous rend une enveloppe, avec tous les reçus. Vous espérez qu'ils y sont tous.", cout=4, fin_rente=True, efface_rente=True))
_modele("cadeau", "Une cale déjà réservée", "riche", "{approche} Un chantier vous attend, demain, à six heures : coque refaite, pièces neuves, et pas de facture. On aime voir de beaux vaisseaux, dit-on.",
        _oui("Entrer en cale", "Les soudures sont parfaites. Quelqu'un y a glissé un émetteur. Vous le trouverez dans un mois.", "corruption", 36, "avoir fait refaire son vaisseau aux frais d'un tiers", 70, 0, 1, refait=True, rente=True),
        _non("Payer votre part", "On insiste, puis on encaisse.", cout=1.2, refait=True),
        _non("Refuser", "La cale reste vide toute la journée. On la voit de votre cabine."), quand="quai", si=lambda c, x: any(t["etat"] < 800 for _, t in c.vaisseau.tuiles()))


# --- Remplir un modèle avec le monde ------------------------------------------------------
APPROCHES = {
    "etat": ("Un attaché {de} vous invite à marcher un moment.", "Une voix officielle {de} parle sur un canal qui ne l'est pas."), "cite": ("Une adjointe {de} vous attend, sans badge.",), "parti": ("Une permanente {de} connaît votre prénom.", "On vous salue, de la part {de}, comme un ami."),
    "corporation": ("Le service des relations {de} vous offre à dîner.", "Une directrice {de} parle vite, et raccourcit ses phrases à mesure que le chiffre monte."), "banque": ("Un conseiller {de} vous trouve trop pauvre pour votre talent.",), "syndicat": ("Un délégué {de} ferme la porte derrière lui.",),
    "media": ("Une rédactrice {de} pose son micro sur la table, éteint, pour que vous le voyiez.",), "laboratoire": ("Un chercheur {de} commence par s'excuser.",), "reseau": ("Un message sans expéditeur s'affiche, puis se corrige : il vient {de}.", "Quelqu'un s'assied en face de vous. Il parle au nom {de}."),
    "ong": ("Une volontaire {de}, qui n'a pas dormi, vous prend par la manche.",), "culte": ("Un officiant {de} vous bénit d'abord.",), "onu": ("Un collègue {de} vous appelle par votre grade, puis par votre prénom.",),
}


A_DISTANCE = ("Un message chiffré {de} arrive sur votre canal privé.", "On vous appelle en pleine nuit, de la part {de}. La liaison est trop bonne pour être officielle.", "Un appel {de}, en différé : on a pris soin de répondre d'avance à vos questions.",
              "Quelqu'un {de} vous écrit sur l'ancienne adresse de votre mère.")


# Une entorse demandée par ceux qui vous emploient. Les deux modèles se présentent de la même façon : l'un vient vraiment d'en haut, l'autre non.
def _ordre(id_, suite, **plus):
    _modele(id_, "Un ordre que personne ne signe", "patron entorse", "{approche} {patron_maj} vous <patron:demande/demandent> de {entorse}. La loi le défend. On vous dit que tout est arrangé, et l'on ne vous dit pas avec qui.",
            _oui("Obéir", "Rien n'est écrit. Si cela se sait, personne ne se souviendra de vous l'avoir demandé.", "contrebande", 44, "avoir exécuté un ordre que la loi défendait", 35, 1.6, 1, rel=2, confiance=-10),
            _non("Refuser", "« Je n'ai rien demandé », dit-on. C'est la première phrase exacte de la conversation.", rel=-1, confiance=5),
            _non("Demander confirmation, plus haut", suite, **plus))


_ordre("ordre_d_en_haut", "La réponse arrive en une heure, sans signature : « Faites ce que l'on vous a demandé, et cessez de poser des questions. » Vous n'en faites rien.", rel=-3, lien={"patron": -4}, confiance=10)
_ordre("ordre_dans_le_dos", "Plus haut, personne n'était au courant. Celui qui vous a parlé ne répond plus à ce nom, ni à aucun autre.", rel=4, lien={"patron": 5}, confiance=10)
_modele("secret_du_bord", "Ce que l'on faisait dans votre dos", "fautif geste", "Un officier ferme la porte avant de parler. Depuis des semaines, {fautif} se sert de votre vaisseau pour {geste}. Personne d'autre ne le sait encore.",
        _non("Fermer les yeux", "{fautif} comprend que vous savez, et que vous n'avez rien dit. L'officier aussi.", faute=("contrebande", 26, "avoir couvert la faute d'un membre d'équipage", 25), confie=("fautif", 120), confiance=-5),
        _non("Y mettre fin, entre vous et la personne", "{fautif} ne discute pas. Le lendemain, il ne reste rien dans la soute qui ne soit pas sur la liste.", confie=("fautif", -60), confiance=5),
        _non("Prévenir le port", "On vous remercie de votre franchise. À table, une place reste vide de chaque côté de {fautif}.", rel=2, confie=("fautif", -250), confiance=-10))


def _dire_mots(c, texte, x, mots):
    """Remplit un texte : {rôle} pour un nom, <rôle:singulier/pluriel> pour un accord."""
    def accord(z):
        o = x.get(z[1])
        return z[3] if o in c.societe["orgs"] and O.pluriel(O.org(c.societe, o)) else z[2]
    return re.sub(r"<(\w+):([^/>]+)/([^>]+)>", accord, texte).format(**mots)


def _choisir(r, liste):
    return r.choice(liste) if liste else None


def _du_genre(*genres):
    def trouver(c, r, x):
        s = c.societe
        siens = [o for o in s["orgs"] if O.org(s, o).genre in genres and o not in x.values() and s["orgs"][o]["caisse"] > 8]
        pres = [o for o in siens if O.org(s, o).lieu == c.lieu]  # on parle plus volontiers à un voisin
        return _choisir(r, pres if pres and r.random() < 0.7 else siens)
    return trouver


def _ennemi_de(role):
    def trouver(c, r, x):
        s, a = c.societe, x.get(role)
        if a not in s["orgs"]:
            return None
        pires = sorted((o for o in s["orgs"] if o != a and o not in x.values()), key=lambda o: (s["ententes"].get(H.paire(a, o), 0), o))[:5]
        return _choisir(r, [o for o in pires if s["ententes"].get(H.paire(a, o), 0) < -5])
    return trouver


def _client(c, r, x):
    o = c.mission["contenu"].get("client") if c.mission else None
    if o not in c.societe["orgs"]:
        o = c.societe["pouvoir"]["ONU" if c.onu else c.allegeance["camp"] or "Ceinture"]
    return o


def _comptoir(c, r, x):
    h = _choisir(r, SV.comptoirs(c.societe)[:6])
    if h:
        x["acheteur"] = B.maison(c.societe, c.societe["habitats"][h]["proprio"])
    return h


def _techno(c, r, x):
    s = c.societe
    libres = sorted(t for t, qui in s["savoirs"].items() if TECHNOS[t].palier >= 2 and any(k >= 90 for o, k in qui.items() if o in s["orgs"]) and len(qui) < len(s["orgs"]) / 2)
    return _choisir(r, libres)


def _coupable(c, r, x):
    s = c.societe
    n = _choisir(r, [n for n in c.monde["faits"][-150:] if n["type"] in ("catastrophe", "ecart", "silence", "epidemie", "traite_humaine", "revolte_serfs") and n.get("qui") in s["orgs"]])
    if n:
        x["fait"] = n["id"]
    return n and n["qui"]


def _cache(c, r, x):
    s = c.societe
    h = _choisir(r, [h for h, y in s["habitats"].items() if y.get("secret") and B.maison(s, y["proprio"]) in s["orgs"]])
    if h:
        x["acheteur"] = B.maison(s, s["habitats"][h]["proprio"])
    return h


def _camps(c, r, x):
    f, g = _choisir(r, sorted(H.LIEU[f] and [f, g] for f in H.LIEU for g in H.LIEU if f < g and c.monde["hostilite"][H.paire(f, g)] > 25)) or (None, None)
    x["f"], x["g"] = f, g
    return f


def _affame(c, r, x):
    s = c.societe
    return min((f for f in H.LIEU if H.LIEU[f] != "Terre" and (f in c.monde["embargos"] or c.monde["factions"][f]["reserve"] < 32)), key=lambda f: (c.monde["factions"][f]["reserve"], f), default=None) if s else None


def _ressource(c, r, x):
    stock = c.societe["stocks"][c.lieu]
    return min(stock, key=lambda q: (stock[q], q))


def _personne(c, r, x):
    s = c.societe
    p = _choisir(r, sorted((p for p, y in s["ames"].items() if y["org"] in s["orgs"]), key=lambda p: (-s["ames"][p]["renom"], p))[:25])
    if p:
        x["acheteur"] = s["ames"][p]["org"]
    return p


def _detenu(c, r, x):
    d = _choisir(r, F.etat(c)["detenus"])
    if d:
        x["client"] = d["pour"] if d["pour"] in c.societe["orgs"] else _client(c, r, x)
    return d and d["id"]


def _patron(c, r, x):
    """Ceux qui vous donnent des ordres : un service de l'ONU, ou le gouvernement de votre camp."""
    s = c.societe
    o = _du_genre("onu")(c, r, x) if c.onu else s["pouvoir"].get(c.allegeance["camp"])
    if o:
        x["acheteur"] = o
    return o


def _entorse(c, r, x):
    """Un interdit du moment, tel qu'un vaisseau peut l'enfreindre."""
    y = _choisir(r, EN.pour_un_vaisseau(c.societe, c.monde))
    return y and y[2]


ROLES = {
    "patron": _patron, "entorse": _entorse, "fautif": lambda c, r, x: (y := ENT.trouve(c)) and y["nom"], "geste": lambda c, r, x: (y := ENT.trouve(c)) and ENT.ACTES[y["acte"]][0],
    "client": _client, "ennemi": _ennemi_de("client"), "rival": lambda c, r, x: (_ennemi_de("labo") if "labo" in x else _ennemi_de("media") if "media" in x else _ennemi_de("acheteur") if "acheteur" in x else _ennemi_de("client"))(c, r, x),
    "riche": _du_genre("corporation", "banque"), "labo": _du_genre("laboratoire"), "media": _du_genre("media"), "reseau": _du_genre("reseau"), "etat": _du_genre("etat", "cite"), "parti": _du_genre("parti", "etat"), "onu": _du_genre("onu"),
    "tete": lambda c, r, x: c.societe["pouvoir"].get(C.LIEUX[c.lieu]["faction"]), "comptoir": _comptoir, "techno": _techno, "coupable": _coupable, "cache": _cache, "camps": _camps, "affame": _affame, "ressource": _ressource, "personne": _personne, "detenu": _detenu,
    "membre": lambda c, r, x: _choisir(r, sorted(c.equipage)) if len(c.equipage) > 5 else None, "programme": lambda c, r, x: _choisir(r, _programmes(c)),
    "ennemi_onu": lambda c, r, x: _choisir(r, [f for f in H.LIEU if f != "ONU" and c.monde["hostilite"][H.paire("ONU", f)] > 35]),
    "employeur": lambda c, r, x: _choisir(r, sorted(o for o, d in F.etat(c).get("rentes", {}).items() if o in c.societe["orgs"] and c.jour - d["jour"] > 90)),
    "camp_rival": lambda c, r, x: _choisir(r, [o for f, o in c.societe["pouvoir"].items() if f != "ONU" and f != c.allegeance["camp"] and f == C.LIEUX[c.lieu]["faction"]]),
    "ennemi_camp": lambda c, r, x: _choisir(r, [o for f, o in c.societe["pouvoir"].items() if f != c.allegeance["camp"]]),
}
QUI_PAIE = ("ennemi", "riche", "reseau", "etat", "parti", "coupable", "programme", "labo", "media", "ennemi_camp", "camp_rival", "employeur", "onu")  # le premier de ces rôles qui existe est celui qui demande


def _programmes(c):
    """Ceux qui préparent une arme politique."""
    return sorted({k.split("|")[0] for k in c.societe["armes"]["programmes"]} & set(c.societe["orgs"]))


def remplir(c, id_, r):
    """Les rôles du modèle, pris dans le monde ; None si quelqu'un manque."""
    x, t = {}, MODELES[id_]
    for role in t["roles"]:
        v = ROLES[role](c, r, x)
        if v is None:
            return None
        x[role] = v
        if role in QUI_PAIE and "acheteur" not in x:
            x["acheteur"] = v
    if "rival" in t["roles"] and id_ == "plan_copie":
        x["acheteur"] = x["rival"]
    x.setdefault("acheteur", None)  # personne ne demande rien : la tentation suffit
    x.setdefault("lese", next((x[k] for k in ("client", "rival", "tete") if k in x and x[k] != x["acheteur"]), c.societe["pouvoir"].get(C.LIEUX[c.lieu]["faction"])))
    if x["lese"] == x["acheteur"]:
        x["lese"] = c.societe["pouvoir"]["ONU"] if c.societe["pouvoir"]["ONU"] != x["acheteur"] else None
    if t["si"] and not t["si"](c, x):
        return None
    return x


def _mots(c, x, r):
    """Tout ce qu'un texte peut citer."""
    s, m = c.societe, {"ici_ou": O.OU[c.lieu], "ici": c.lieu}
    for k, v in x.items():
        if v in s["orgs"]:
            m |= {k: O.org(s, v).nom, f"{k}_maj": H.maj(O.org(s, v).nom), f"{k}_de": B.de_qui(s, v), f"{k}_a": B.a_qui(s, v)}
        elif isinstance(v, str):
            m[k] = v
    if "comptoir" in x:
        y = s["habitats"][x["comptoir"]]
        m |= {"comptoir_nom": y["nom"], "comptoir_ou": H.maj(O.a_ville(y["nom"]))}
    if "personne" in x:
        m["personne"] = s["ames"][x["personne"]]["nom"]
    if "techno" in x:
        m["techno_nom"] = f"« {TECHNOS[x['techno']].nom} »"
    if "fait" in x:
        n = next(n for n in c.monde["faits"] if n["id"] == x["fait"])
        m["scandale"] = n["texte"].split(" ; ")[0]
    if "employeur" in x:
        m["depuis"] = H.date(c.mois(F.etat(c)["rentes"][x["employeur"]]["jour"]))
    if "affame" in x:
        m["affame_maj"] = H.maj(H.LE[x["affame"]])
    if "ennemi_onu" in x:
        m["ennemi_onu_ou"] = H.SUR[x["ennemi_onu"]]
    if x.get("f"):
        m |= {"f_le": H.maj(H.LE[x["f"]]), "g_le": H.LE[x["g"]]}
    if "detenu" in x:
        m["detenu_nom"] = next(d["nom"] for d in F.etat(c)["detenus"] if d["id"] == x["detenu"])
    if x["acheteur"] in s["orgs"]:
        genre = O.org(s, x["acheteur"]).genre
        m["approche"] = r.choice(A_DISTANCE if c.mission else APPROCHES.get(genre, APPROCHES["reseau"])).format(de=B.de_qui(s, x["acheteur"]))
    return m


def _somme(c, x, prix):
    """Ce que l'on offre : selon votre grade, la bourse de celui qui paie, et votre façon de négocier."""
    s = c.societe
    bourse = s["orgs"][x["acheteur"]]["caisse"] if x["acheteur"] in s["orgs"] else 40
    n = BASE * prix * (1 + 0.5 * c.rang) * (0.6 + bourse / 90) * (0.8 + 0.5 * F.aptitude(c, "negociation"))
    return round(n / 10) * 10


def possibles(c):
    """Les modèles qui ont un sens aujourd'hui."""
    m, vues = c.mission and c.mission["contenu"], F.etat(c)["vues"]
    type_ = m and (m.get("type") or m.get("id"))
    return [k for k, t in MODELES.items() if c.jour - vues.get(k, -REPOS) >= REPOS and (t["quand"] == "tous" or (t["quand"] == "mission") == bool(m)) and (not m or not t["types"] or type_ in t["types"])]


def proposer(c, id_, graine=None):
    """Ouvre une occasion de ce modèle. Rend sa fiche, ou None si le monde ne s'y prête pas."""
    r = Random(f"{c.graine}|occasion|{id_}|{c.jour if graine is None else graine}")
    x = remplir(c, id_, r)
    if x is None:
        return None
    t, mots = MODELES[id_], _mots(c, x, r)
    choix = []
    for y in t["choix"]:
        n = _somme(c, x, y["prix"]) if y.get("prix") else 0
        choix.append({**y, "texte": _dire_mots(c, y["texte"], x, mots), "suite": _dire_mots(c, y["suite"], x, mots), "somme": n, "cout": _somme(c, x, y["cout"]) if y.get("cout") else 0})
    o = {"id": F.numero(c), "modele": id_, "titre": t["titre"], "texte": _dire_mots(c, t["texte"], x, mots), "choix": choix, "roles": x, "jour": c.jour, "fin": c.jour + DUREE, "mission": bool(c.mission)}
    F.etat(c)["occasions"].append(json_simple(o))
    F.etat(c)["vues"][id_] = c.jour
    # Une proposition existante est une occasion, pas un acte commis.
    TEM.fait(c, "occasions", o["id"], "proposition",
             {"modele": id_, "titre": o["titre"], "texte": o["texte"],
              "roles": o["roles"], "capitaine": c.capitaine["nom"], "fin": o["fin"],
              "offres": [{"choix": y["texte"], "somme": y["somme"], "cout": y["cout"]}
                         for y in choix]})
    return F.etat(c)["occasions"][-1]


def json_simple(o):
    return json.loads(json.dumps(o))


def jour(c):
    """Chaque jour : les occasions trop vieilles se referment, et parfois quelqu'un vient. Rend une phrase, ou None."""
    e = F.etat(c)
    detenus = {d["id"] for d in e["detenus"]}
    e["occasions"] = [o for o in e["occasions"] if c.jour <= o["fin"] and (not o["mission"] or c.mission) and o["roles"].get("detenu", next(iter(detenus), 0)) in detenus | {0} and o["roles"].get("membre") in (None, *c.equipage)]
    if len(e["occasions"]) >= ENSEMBLE or c.jour < e["calme"] or H.tirage(c.graine, "tentation", c.jour) % RARETE:
        return None
    liste = possibles(c)
    r = Random(f"{c.graine}|tentation|{c.jour}")
    r.shuffle(liste)
    propres = [k for k in liste if MODELES[k]["types"] or "detenu" in MODELES[k]["roles"]]  # ce qui tient à la mission en cours passe d'abord
    for k in [*propres, *(k for k in liste if k not in propres)] if r.random() < 0.7 else liste:
        o = proposer(c, k)
        if o:
            e["calme"] = c.jour + CALME
            return f"On vous propose quelque chose : {o['titre'].lower()}. Tapez occasions."
    return None


# --- Répondre ----------------------------------------------------------------------------
def _refus(c, y):
    return f"il faut {y['cout']} crédits" if y["cout"] > c.credits else ""


def _devine(c, o):
    """Ce que le capitaine peut supposer, sans que le risque soit donné."""
    s, x = c.societe, o["roles"]
    r = []
    if x["acheteur"] in s["orgs"]:
        f = s["orgs"][x["acheteur"]]["franchise"]
        r.append("Ils ont la réputation de tout finir par dire." if f > 65 else "Ils savent tenir leur langue." if f < 40 else "Personne ne sait ce que vaut leur silence.")
    if x.get("lese") in s["orgs"]:
        n = s["orgs"][x["lese"]]["influence"]
        r.append(f"Si cela se savait, {O.org(s, x['lese']).nom} {'auraient' if O.pluriel(O.org(s, x['lese'])) else 'aurait'} " + ("de quoi vous briser." if n > 55 else "de quoi vous nuire." if n > 25 else "peu de moyens de vous atteindre."))
    decus = sum(p["confiance"] < F.DECU for p in c.equipage.values())
    r.append("À bord, plusieurs personnes ne vous protégeraient pas." if decus > len(c.equipage) / 4 else "Le bord vous suivrait sans doute.")
    return " ".join(r)


def occasions(c):
    """Celles qui sont ouvertes : [{id, titre, texte, devine, reste, choix: [{cle, nom, texte, refus}]}]."""
    return [{"id": o["id"], "titre": o["titre"], "texte": o["texte"], "devine": _devine(c, o), "reste": o["fin"] - c.jour,
             "choix": [{"cle": str(i), "nom": y["texte"], "texte": f"{y['somme']} crédits" if y["somme"] else f"vous coûte {y['cout']} crédits" if y["cout"] else "", "refus": _refus(c, y)} for i, y in enumerate(o["choix"], 1)]} for o in F.etat(c)["occasions"]]


def saisir(c, id_, choix):
    """Répond à une occasion. Rend {reponse, suites}."""
    e = F.etat(c)
    o = next((o for o in e["occasions"] if o["id"] == int(id_)), None)
    if not o:
        raise Interdit("Cette occasion est passée. Tapez occasions.")
    if not str(choix).isdigit() or not 1 <= int(choix) <= len(o["choix"]):
        raise Interdit("Cette réponse n'existe pas.")
    y = o["choix"][int(choix) - 1]
    if _refus(c, y):
        raise Interdit(f"Impossible : {_refus(c, y)}.")
    # La décision et les mobiles proposés précèdent ses effets réels.
    TEM.fait(c, "occasions", o["id"], "decision",
             {"acteur": c.capitaine["nom"], "modele": o["modele"],
              "choix": y["texte"], "roles": o["roles"],
              "somme_proposee": y["somme"], "cout_propose": y["cout"]})
    e["occasions"] = [z for z in e["occasions"] if z is not o]
    suites = _appliquer(c, o, y)
    TEM.recevoir_document_prive(c, "occasions", o["id"], "reponse",
                               f"{o['titre']} : {y['texte']}. {y['suite']}",
                               o["roles"].get("acheteur") or "interlocuteur", "occasion traitée")
    c.noter(f"{o['titre']} : {y['texte'][0].lower() + y['texte'][1:]}.")
    return {"reponse": y["suite"], "suites": suites}


def _appliquer(c, o, y):
    s, x, r = c.societe, o["roles"], []
    acheteur, lese = (k if k in s["orgs"] else None for k in (x["acheteur"], x.get("lese")))
    if y["cout"]:
        c.credits -= y["cout"]
    if y["somme"]:
        c.encaisser(y["somme"])
        r.append(f"{y['somme']} crédits, sans reçu." if "faute" in y else f"{y['somme']} crédits.")
        if acheteur:
            B.bourse(s, acheteur, -min(6, y["somme"] / 1500))
    techno, ressource = x.get("techno") if y.get("avec_techno") else None, None
    if y.get("avec_ressource"):
        ressource = x.get("ressource") or _ressource(c, None, x)
    if y.get("force"):
        r += F.peser(c, acheteur, lese, y["force"], techno, ressource, c.lieu)
    if "faute" in y:
        sorte, gravite, fait, preuve = y["faute"]
        poids = s["orgs"][lese]["influence"] if lese else 30
        f = F.commettre(c, sorte, gravite + (poids - 40) / 8, fait, envers=lese, complice=acheteur, preuve=preuve)  # on pardonne moins à qui trompe un puissant
        TEM.fait(c, "occasions", o["id"], "faute_commise", {"faute": f["id"]})
        if acheteur and y.get("force"):
            T.lier(c, acheteur, 4)
    if y.get("denonce"):
        r += _denoncer(c, o, y, acheteur, lese)
    for role, n in y.get("lien", {}).items():
        if x.get(role) in s["orgs"]:
            T.lier(c, x[role], n)
    c.relations["ONU"] += y.get("rel", 0) if c.onu else 0
    for p in c.equipage.values():
        p["confiance"] = min(1000, max(0, p["confiance"] + y.get("confiance", 0)))
    if "confie" in y and x.get(y["confie"][0]) in c.equipage:
        p = c.equipage[x[y["confie"][0]]]
        p["confiance"] = min(1000, max(0, p["confiance"] + y["confie"][1]))
    if "perdre" in y and x.get(y["perdre"]) in c.equipage:
        c._quitter(x[y["perdre"]])
    if y.get("convoi"):
        from . import convoitises as CV  # il a besoin de fautes et de travaux, comme ce fichier
        r += CV.ceder(c, acheteur)
    r += _sur_la_mission(c, y) + _sur_le_monde(c, x, y) + _achat(c, x, y, acheteur)
    return r


def _achat(c, x, y, acheteur):
    """Ce qui lie le capitaine à celui qui paie, au-delà d'un geste."""
    e, r = F.etat(c), []
    rentes = e.setdefault("rentes", {})
    if y.get("efface"):
        c.dette = 0
        c.credits += c.arrieres  # la prochaine paie réglera les retards
        r.append("Vos dettes sont payées.")
    if y.get("refait"):
        for _, t in c.vaisseau.tuiles():
            t["etat"] = max(t["etat"], 980)
        r.append("Toutes les tuiles abîmées sont comme neuves.")
    if y.get("rente") and acheteur:
        rentes[acheteur] = {"solde": round(_somme(c, x, 0.3)), "jour": c.jour}
        r.append(f"Désormais, {O.org(c.societe, acheteur).nom} vous {'versent' if O.pluriel(O.org(c.societe, acheteur)) else 'verse'} {rentes[acheteur]['solde']} crédits par mois.")
    if y.get("fin_rente"):
        rentes.pop(acheteur, None)
    if y.get("efface_rente"):
        for f in e["fautes"]:
            if f["complice"] == acheteur and f["sorte"] == "corruption" and f["sue"] is None:
                TEM.reprendre_faute(c, f)
                TEM.archiver_faute(c, f, "retrait_du_dossier_actif")
        e["fautes"] = [f for f in e["fautes"] if not (f["complice"] == acheteur and f["sorte"] == "corruption" and f["sue"] is None)]
    if y.get("pavillon"):
        camp = next((f for f, o in c.societe["pouvoir"].items() if o == acheteur), None)
        r += A.changer(c, y["pavillon"], None if y["pavillon"] == "pirate" else camp)
    return r


def rentes(c):
    """Chaque mois, l'argent de ceux qui vous tiennent. Une trace de plus, aussi. Rend des phrases."""
    r, s = [], c.societe
    for o, d in list(F.etat(c).get("rentes", {}).items()):
        if o not in s["orgs"] or s["orgs"][o]["caisse"] < 5:
            del F.etat(c)["rentes"][o]
            r.append("Une enveloppe n'est pas arrivée. Elle n'arrivera plus.")
            continue
        c.encaisser(d["solde"])
        for f in F.etat(c)["fautes"]:
            if f["complice"] == o and f["sorte"] == "corruption" and f["sue"] is None:
                TEM.reprendre_faute(c, f)
                f["preuve"], f["gravite"] = min(100, f["preuve"] + 1), min(75, f["gravite"] + 1)
                TEM.archiver_faute(c, f, "versement_rente")
    return r


def _denoncer(c, o, y, acheteur, lese):
    """Dire tout haut ce que l'on vous a proposé tout bas."""
    s, r = c.societe, []
    if acheteur:
        T.lier(c, acheteur, -14)
        e = s["orgs"][acheteur]
        e["opinion"], e["influence"] = max(0, e["opinion"] - 4), max(1, e["influence"] - 1.5)
        B.fait(s, c.monde, "offre_refusee", O.org(s, acheteur).lieu, f"La Parole rend publique une offre {O.de(O.org(s, acheteur))} : {o['titre'][0].lower() + o['titre'][1:]}", qui=acheteur, du_bord=True)
        r.append(f"{H.maj(O.org(s, acheteur).nom)} ne vous {'pardonneront' if O.pluriel(O.org(s, acheteur)) else 'pardonnera'} pas.")
    if lese and lese != acheteur:
        T.lier(c, lese, 5)
    c.service += 5
    if c.onu:
        c.relations["ONU"] += 1
    return r


def _sur_la_mission(c, y):
    if not c.mission:
        return []
    r = []
    if "manque" in y:
        c.mission["manque"] = max(c.mission.get("manque", 0), y["manque"])
    if y.get("jours"):
        n, cout = abs(y["jours"]), DT.retarder(c, y["jours"])
        r.append(cout or f"{n} jour{'s' if n > 1 else ''} de {'plus' if y['jours'] > 0 else 'moins'}.")
    if y.get("eclat"):
        c.mission["eclat"] = True
    if y.get("choc"):
        r += c._choc(y["choc"])
    return r


def _sur_le_monde(c, x, y):
    s, m, r = c.societe, c.monde, []
    peuple = s["peuples"][c.lieu]
    if y.get("soin"):
        peuple["sante"] = F._borne(peuple["sante"] + 3 * y["soin"])
        if y["soin"] < -0.5:
            r.append(f"{H.maj(O.OU[c.lieu])}, des gens en mourront sans savoir pourquoi.")
    if y.get("science"):
        for l in ("Terre", c.lieu):
            s["peuples"][l]["technique"] = F._borne(s["peuples"][l]["technique"] + y["science"])
        r.append("Une vérité de plus circule dans les laboratoires." if y["science"] > 0 else "Des gens sérieux chercheront longtemps dans la mauvaise direction.")
    if y.get("nourrir") and x.get("affame"):
        H.modifier(m, f"{x['affame']}.reserve", round(6 * y["nourrir"]))
        c.relations[x["affame"]] += round(2 * y["nourrir"])
        r.append(f"{H.maj(H.SUR[x['affame']])}, on mangera quelques semaines de plus.")
    if y.get("tension") and x.get("f"):
        H.modifier(m, H.paire(x["f"], x["g"]), y["tension"])
    if y.get("revele") and x.get("cache") in s["habitats"]:
        B.reveler_la_cache(s, m, x["cache"])
    if y.get("sauve"):
        s["peuples"][c.lieu]["espoir"] = F._borne(s["peuples"][c.lieu]["espoir"] + 1)
        c.service += y["sauve"]
    if y.get("double"):
        F.etat(c)["double"] = x["acheteur"]
        r.append("Vous parlerez désormais à ce camp à distance, sous un autre nom.")
    if "detenu" in y:
        e = F.etat(c)
        d = next((d for d in e["detenus"] if d["id"] == x.get("detenu")), None)
        e["detenus"] = [z for z in e["detenus"] if z is not d]
    return r


# --- Ne mentir que si l'on y est poussé ----------------------------------------------------
def preparer(c, m):
    """À l'ONU, une nouvelle officielle ne se change pas de soi-même : ce choix n'existe que si quelqu'un l'a demandé la veille."""
    if not c.onu or m.get("id") != "histoire":
        return m
    etapes = []
    for e in m["etapes"]:
        faux = [y for y in e.get("choix", ()) if y["effets"].get("parole", {}).get("type") == "mensonge"]
        if faux:
            s, r = c.societe, Random(f"{c.graine}|veille|{m['fait']}")
            qui = _choisir(r, [o for o in O.au(s, m["vers"]) if O.org(s, o).genre in ("etat", "cite", "parti", "corporation", "media", "banque")]) if r.random() < 0.6 else None
            if qui:
                e = {**e, "texte": f"{e['texte']} La veille, on vous a fait dire, de la part {B.de_qui(s, qui)}, quelle version serait la bienvenue."}
                e["choix"] = [y if y not in faux else {**y, "effets": {**y["effets"], "tente": qui}} for y in e["choix"]]
            else:
                e = {**e, "choix": [y for y in e["choix"] if y not in faux]}
        etapes.append(e)
    return {**m, "etapes": etapes}


def apres_choix(c, effets):
    """Ce qu'un choix de mission a de fautif, et que personne ne sait encore."""
    if effets.get("parole", {}).get("type") == "mensonge":
        n = next((n for n in reversed(c.monde["faits"]) if n["type"] == "mensonge" and n["f"] == H.PAROLE), None)
        f = effets["parole"]["g"]
        F.commettre(c, "mensonge", 40, f"avoir menti {H.A[f]} sur une nouvelle officielle", envers=c.societe["pouvoir"].get(f), complice=effets.get("tente"), fait=n and n["id"])
    if effets.get("livrer") and effets["livrer"][0] == "changee" and effets.get("tenir"):
        F.commettre(c, "mensonge", 55, "avoir changé les mots d'une dépêche scellée", envers=c.mission["contenu"].get("client"), complice=effets["livrer"][1], preuve=55)


AIDE = """\
OCCASIONS occasions | saisir N CHOIX          ce que l'on vous propose à voix basse, et votre réponse"""


def ecran(c):
    lignes = []
    for o in occasions(c):
        lignes += [f"{o['id']}. {o['titre']} (encore {o['reste']} jours)", f"  {o['texte']}", f"  {o['devine']}"]
        lignes += [f"    {y['cle']}. {y['nom']}" + (f" : {y['texte']}" if y["texte"] else "") + (f"  [{y['refus']}]" if y["refus"] else "") for y in o["choix"]]
    return "\n".join(lignes + ["Répondre : saisir N CHOIX. Se taire est aussi une réponse."]) if lignes else "Personne ne vous propose rien, en ce moment. Cela viendra."


def commande(c, cmd, args):
    if cmd not in ("occasions", "saisir"):
        return None
    if cmd == "occasions":
        return ecran(c)
    if len(args) != 2 or not all(a.isdigit() for a in args):
        raise Interdit("Exemple : saisir 4 2, pour la deuxième réponse à l'occasion 4.")
    r = saisir(c, int(args[0]), args[1])
    return "\n".join([r["reponse"], *r["suites"]])
