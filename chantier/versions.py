"""Les versions d'un moteur ou d'un réacteur : on choisit ses composants, et la physique dit ce que l'ensemble donne.

Chaque axe est un choix : l'ergol, la grille, les aimants, la pompe… La première option est la plus basse, celle que tout chantier sait faire.
Les autres demandent une technologie, ou se paient autrement. Une option change les nombres que lit le modèle du moteur (modeles_moteurs.py),
jamais sa poussée directement : un ergol plus léger fait un jet plus rapide et un rendement plus bas, parce que chaque ion coûte la même énergie.

Une ligne d'axe :  = nom de l'axe | procédés concernés, ou rien pour tous
Une ligne d'option :  id | nom | technologie ou - | nombres du modèle | autres effets, en % | ce qui change
« T=2750 » remplace, « T*1.04 » multiplie. PLAFONDS retient ce qu'aucune version ne dépasse.
"""
from dataclasses import dataclass, replace
from functools import lru_cache
from inspect import Parameter, signature
from unicodedata import normalize

from . import modeles_moteurs as MM

ALIMENTATION = """
= alimentation
transformateurs | Transformateurs refroidis à l'eau | - | |  | lourds, sûrs, connus de tous
supra | Câbles supraconducteurs | aimants_haute_temperature | chaine*1.05 | usure+10 | presque rien ne se perd entre le réacteur et le moteur
tampon | Bobine de réserve | stockage_smes | courant*1.15 allumage*0.3 | | le courant attend dans un anneau : le moteur part d'un coup et encaisse des pointes
directe | Branchement direct sur le réacteur | conversion_directe | chaine*1.08 courant*1.25 | usure+15 | la tension du réacteur est celle du moteur, sans rien entre les deux
"""
AIMANTS_FUSION = """
= aimants
niobium | Bobines au niobium | - | |  | il faut les tenir à quatre degrés du zéro absolu
haute_temperature | Bobines à haute température | aimants_haute_temperature | par_tonne*1.25 entretien*0.7 | | un champ plus fort, un cryostat plus léger
nues | Bobines sans isolant | bobines_nues | par_tonne*1.5 entretien*0.55 | | elles se réparent seules quand un point chauffe
ambiantes | Bobines sans froid | supraconducteur_ambiant | par_tonne*1.9 entretien*0.4 | usure-20 | plus de cryostat du tout
= pilotage
automates | Automates à seuils | - | |  | ils coupent dès que le plasma tremble
prevision | Plasma prévu par une IA | fusion_pilotee_ia | entretien*0.6 allumage*0.6 | usure-20 | elle rattrape l'instabilité avant qu'elle naisse
sondes | Sondes dans le plasma | sondes_plasma | entretien*0.8 | usure+10 | on voit ce que l'on tient, au prix de sondes à changer
"""
ECRAN = """
= écran
acier_bore | Acier au bore | - | |  | épais et lourd
polyethylene | Couches de polyéthylène | polyethylene | blindage*0.8 | resistance-10 | l'hydrogène du plastique arrête mieux les neutrons, mais il fond
gradue | Écran gradué | blindage_gradue | blindage*0.5 | rayonnement-30 | chaque couche arrête ce que la précédente laisse passer
"""
FAISCEAU = """
= tenue
aluminium | Film d'aluminium | - | |  | il supporte un émetteur, pas deux
diamant | Couches de carbone diamant | carbone_diamant | emetteurs=2 | | deux émetteurs du port peuvent viser ensemble
metamateriau | Surface dessinée | metamateriaux | emetteurs=1.5 | | elle ne garde presque rien de ce qu'elle renvoie
= monture
mats | Mâts dépliants | - | |  | ils se déploient en deux heures
cables | Câbles en rotation | nanotubes | allumage*1.5 par_tonne*1.4 | | la rotation tend tout, sans rien qui plie
memoire | Mâts à mémoire de forme | materiaux_memoire | allumage*0.4 | | un peu de chaleur, et tout se redresse
"""
CHALEUR = """
= radiateurs
plaques | Panneaux rigides | - | |  | la chaleur limite tout
gouttelettes | Pluie de gouttelettes | gouttelettes | par_tonne*1.3 | usure+15 | des gouttes de métal refroidissent au vide, puis on les rattrape
ruban | Ruban qui défile | radiateur_ruban | par_tonne*1.6 | usure+10 | un ruban sort brûlant et rentre froid
nappe | Nappe de plasma tenue | nappe_magnetique | par_tonne*2 | | rien à percer, tout à tenir
"""

TABLES = {
    "moteur_chimique": """
= ergols | methane detonation
methane | Méthane et oxygène | - | |  | faciles à garder
hydrogene | Hydrogène et oxygène | moteur_hydrogene | energie=13.4 par_tonne*0.75 | usure+20 | un jet plus rapide, des réservoirs bien plus gros
monergol | Un seul liquide, sans poison | monergol_propre | energie=6.5 rendement*0.95 allumage*0.2 | usure-40 | une seule cuve, une seule vanne
= chambre
cuivre | Cuivre refroidi | - | |  | il fond si le refroidissement hésite
refractaire | Alliage réfractaire | alliage_refractaire | rendement*1.02 duree*1.5 | usure-20 | la paroi tient plus chaud
gradue | Composite gradué | composites_gradues | par_tonne*1.2 duree*2 | usure-40 | plus de pression pour le même poids
= tuyère
cloche | Cloche | - | |  | elle ne détend pas tout le gaz
noyau | Noyau central | tuyere_noyau | rendement*1.03 | | le vide lui-même sert de paroi
depliante | Cloche dépliante | materiaux_memoire | rendement*1.07 par_tonne*0.95 | resistance-20 | très longue une fois dépliée
= pompes
turbines | Turbopompes à gaz | - | |  | puissantes, capricieuses
electriques | Pompes électriques | pompes_electriques | allumage*0.5 par_tonne*0.85 | usure-40 | elles partent d'un interrupteur
verre | Roues en verre métallique | verre_metallique | par_tonne*1.15 | usure-10 | elles tournent plus vite sans se fendre
""",
    "propulseur_solide": """
= grain
etoile | Canal en étoile | - | |  | tout brûle vite et fort
lent | Combustion lente | propergol_pilotable | par_tonne*0.33 duree*3 | | moins de choc, plus longtemps
billes | Blocs coulés en couches | chimie_robotisee | par_tonne*1.3 duree*0.75 | | une surface de feu dessinée par couches
= liant
caoutchouc | Caoutchouc et aluminium | - | |  | robuste et sale
energetique | Liant qui brûle aussi | conception_materiaux | energie*1.15 | | même la colle pousse
hydrures | Hydrures de métal | hydrures | energie*1.25 | | de l'hydrogène caché dans la poudre
= enveloppe
acier | Acier | - | |  | simple et lourde
tressee | Fibre tressée | reservoirs_tresses | rendement*1.05 | | plus de pression, donc plus de vitesse
nanotubes | Nanotubes | nanotubes | rendement*1.08 par_tonne*1.15 | | l'enveloppe ne pèse presque rien
""",
    "moteur_nucleaire": """
= gaine | solide postcombustion deux_usages cermet carbure particules
niobium | Gaines au niobium | - | |  | l'hydrogène chaud les ronge
zirconium | Carbure de zirconium | alliage_refractaire | T*1.05 | usure-10 | elles gagnent plus de cent degrés
hafnium | Tantale et hafnium | composites_gradues | T*1.12 | usure+20 | ce qui fond le plus tard au monde
= cavité | liquide ampoule gazeux
ecoulement | Gaz qui tourne | - | |  | un tourbillon garde l'uranium au centre
sondes | Tourbillon surveillé | sondes_plasma | T*1.08 | rayonnement-10 | on corrige le tourbillon avant qu'il fuie
champ | Uranium tenu par un champ | aimants_haute_temperature | T*1.2 | rayonnement-40 | l'uranium ionisé suit le champ, l'hydrogène passe
= réflecteur
beryllium | Béryllium | - | |  | il renvoie les neutrons vers le cœur
dessine | Réflecteur dessiné | metamateriaux | critique*0.8 | | il renvoie mieux, là où il faut
actinides | Cœur aux actinides | reacteur_surcritique_actinides | critique*0.5 | rayonnement+30 | un combustible rare qui réagit bien plus tôt
= canaux
droits | Canaux droits | - | |  | le gaz en sort encore tiède au milieu
mousse | Mousse de métal | mousse_metallique | par_tonne*1.25 | usure+10 | dix fois plus de surface
calcules | Canaux calculés | conception_materiaux | par_tonne*1.4 | | aucun n'est droit, aucun n'est inutile
""" + ECRAN,
    "moteur_ionique": """
= grilles
molybdene | Molybdène | - | |  | les ions les creusent
refractaire | Alliage réfractaire | alliage_refractaire | courant*1.25 | usure-20 | elles laissent passer plus de courant
carbone | Graphène empilé | graphene | vitesses*1.1 | usure-50 | elles tiennent une tension plus forte
diamant | Carbone diamant | carbone_diamant | courant*1.5 vitesses*1.1 | usure-70 | presque rien ne les creuse
= gaz | grilles deux_etages
xenon | Xénon | - | |  | lourd, donc économe ; rare, donc cher
mercure | Mercure | - | masse=200.6 cout=150 vitesses*0.82 | usure+60 | les premiers moteurs volaient avec : lourd et facile à ioniser, mais il empoisonne
krypton | Krypton | gaz_communs | masse=83.8 cout=230 vitesses*1.25 | | plus léger : jet plus rapide, rendement plus bas
iode | Iode solide | iode_solide | masse=126.9 cout=190 | usure+30 | il se garde solide, sans pression, et ronge un peu tout
""" + ALIMENTATION,
    "moteur_hall": """
= canal
nitrure | Nitrure de bore | - | |  | le plasma le mange en quelques années
ecran | Parois à l'ombre du champ | ecran_magnetique_moteur | chaine*1.01 | usure-80 | le champ écarte le plasma des parois
emboites | Canaux emboîtés | conception_materiaux | courant*1.4 | usure+10 | trois anneaux dans la place d'un
diamant | Parois de diamant | carbone_diamant | courant*1.6 chaine*1.03 | usure-60 | elles conduisent la chaleur au lieu de fondre
= cathode
creuse | Cathode creuse | - | |  | elle finit toujours par lâcher la première
durable | Cathode durable | cathodes_durables | allumage*0.5 | usure-30 | elle s'allume sans chauffer
nanotubes | Pointes de nanotubes | nanotubes | chaine*1.03 allumage*0.2 | | des milliards de pointes froides
""" + ALIMENTATION,
    "moteur_magnetoplasma": """
= aimants
refroidis | Bobines refroidies | - | |  | il en faut un mégawatt avant que le champ tienne tout seul
haute_temperature | Bobines à haute température | aimants_haute_temperature | seuil*0.5 froid*0.6 chaine*1.04 | | le champ ne coûte presque plus rien
ambiantes | Bobines sans froid | supraconducteur_ambiant | seuil*0.3 froid*0.2 chaine*1.07 | usure-20 | plus rien à refroidir
= récupération
aucune | Aucune | - | |  | la chaleur des électrodes ou des antennes part au radiateur
gaz | Gaz préchauffé | - | chaine*1.04 | usure+15 | l'ergol refroidit les électrodes ou les antennes avant d'entrer : cette chaleur-là finit dans le jet
froide | Ionisation froide | plasma_non_thermique | cout*0.6 | | des impulsions très courtes arrachent les électrons sans chauffer le reste
sillage | Courant repris dans le jet | conversion_mhd | chaine*1.09 cout*0.8 | usure+10 | des électrodes en aval reprennent ce que le jet n'a pas mis en vitesse
= cathode | arc arc_chaud
tungstene | Tungstène | - | |  | elle s'évapore lentement
durable | Cathode durable | cathodes_durables | allumage*0.6 | usure-30 | elle s'use trois fois moins
lithium | Lithium coulant | fluides_vide | cout*0.85 chaine*1.03 | usure-50 | l'usure se remplit toute seule
""" + ALIMENTATION,
    "moteur": """
= combustible | tore plasma_inverse striction
deuterium | Deutérium et tritium | - | |  | la plus facile, et la plus riche en neutrons
helium3 | Deutérium et hélium 3 | fusion_d_he3 | par_tonne*1.1 | rayonnement-50 chaleur-15 | presque tout sort chargé, donc dans le jet
catalysee | Fusion catalysée | fusion_catalysee | entretien*0.6 | | on allume plus froid
= divertor
tungstene | Tungstène | - | |  | il blanchit et s'effrite
lithium | Lithium coulant | fluides_vide | chaude*0.8 | usure-40 | la paroi se refait d'elle-même
nappe | Nappe magnétique | nappe_magnetique | chaude*0.5 | chaleur-30 usure-50 | le plasma ne touche plus rien
""" + AIMANTS_FUSION,
    "moteur_plasma": """
= chauffage
ondes | Antennes radio | - | |  | elles chauffent aussi les parois
froid | Impulsions courtes | plasma_non_thermique | par_tonne*1.1 | chaleur-10 | l'énergie va aux ions, pas au reste
neutres | Faisceaux de neutres | accelerateurs_compacts | par_tonne*1.2 allumage*0.7 | energie+15 | des atomes lancés au cœur du plasma
= divertor
tungstene | Tungstène | - | |  | il blanchit et s'effrite
lithium | Lithium coulant | fluides_vide | chaude*0.8 | usure-40 | la paroi se refait d'elle-même
nappe | Nappe magnétique | nappe_magnetique | chaude*0.5 | chaleur-30 usure-50 | le plasma ne touche plus rien
""" + AIMANTS_FUSION,
    "moteur_pulse": """
= allumeur
diodes | Lasers à diodes | - | |  | lourds, et gourmands
ions | Faisceaux d'ions | accelerateurs_compacts | par_tonne*1.1 allumage*0.7 | | ils portent mieux l'énergie dans la bille
ultraviolet | Laser ultraviolet | laser_ultraviolet | par_tonne*1.2 | | il pénètre mieux avant d'être renvoyé
rayons_x | Laser à rayons X | laser_rayons_x | par_tonne*1.5 | rayonnement+10 | la bille s'écrase d'un seul coup
= bille
glace | Glace de deutérium et tritium | - | |  | le moindre défaut la fait rater
parfaite | Billes de série | cibles_fusion | par_tonne*1.15 | | toutes pareilles, au micron
helium3 | Deutérium et hélium 3 | fusion_d_he3 | par_tonne*1.05 | rayonnement-50 chaleur-20 | moins de neutrons, plus de jet
""" + AIMANTS_FUSION,
    "moteur_fragments": """
= confinement
grilles | Grilles sous tension | - | |  | la moitié des éclats se perd dans les parois
aimants | Bobines à haute température | aimants_haute_temperature | rendement*1.4 | | plus d'éclats sortent par le bon bout
ambiantes | Bobines sans froid | supraconducteur_ambiant | rendement*2 | usure-10 | un champ si long que presque aucun éclat ne touche
= combustible
uranium | Poussière d'uranium | - | |  | il en faut beaucoup avant que cela réagisse
americium | Poussière d'américium | reacteur_surcritique_actinides | critique*0.35 | rayonnement+30 | trois fois moins de cœur pour réagir
fine | Poussière plus fine | nanofabrication | rendement*1.2 | | les éclats la quittent sans la chauffer
= modérateur
graphite | Graphite | - | |  | lourd, mais il ne brûle pas dans le vide
dessine | Modérateur dessiné | metamateriaux | critique*0.8 | | chaque neutron repasse par la poussière
""" + CHALEUR,
    "moteur_sel": """
= enrichissement
vingt | Uranium à 20 % | - | |  | un millième seulement de l'uranium se fend
cinquante | Uranium à 50 % | convertisseurs_rapides | ejection*4 duree*2 par_tonne*0.5 | rayonnement+20 | la détonation tient plus longtemps
quatre_vingt_dix | Uranium à 90 % | reacteur_surcritique_actinides | ejection*20 duree*4 par_tonne*0.15 | rayonnement+50 | Zubrin en espérait trois fois plus encore, sur le papier
= paroi
eau | Film d'eau | - | |  | la chambre ne tient que mouillée
lithium | Film de lithium | fluides_vide | par_tonne*1.15 | usure-20 | il encaisse plus de chaleur
champ | Champ magnétique | aimants_haute_temperature | par_tonne*1.4 | usure-40 | le plasma ne touche plus la paroi
= structure
acier | Acier forgé | - | |  | elle fixe la poussée
composite | Composite gradué | composites_gradues | par_tonne*1.3 | resistance+10 | plus légère à force égale
nanotubes | Nanotubes | nanotubes | par_tonne*1.7 | resistance+20 | plus légère encore
""",
    "voile_fragments": """
= toile
carbone | Tissu de carbone | - | |  | elle boit une part des éclats
graphene | Graphène | graphene | par_tonne*1.6 | | presque transparente aux éclats
nanotubes | Nanotubes | nanotubes | par_tonne*2.2 | | fine et solide
= uranium
mince | Couche mince | - | |  | la moitié des éclats part du mauvais côté
grains | Grains ordonnés | nanofabrication | part*1.5 ejection*1.22 | | plus d'éclats partent droit
actinides | Actinides | reacteur_surcritique_actinides | part*1.8 ejection*1.34 | rayonnement+20 | chaque antiproton casse plus de noyaux
= pièges
penning | Pièges à champ croisé | - | |  | on perd des antiprotons chaque jour
denses | Pièges denses | piegeage_antimatiere | par_tonne*1.5 | | plus d'antiprotons par seconde
autonomes | Antiprotons faits à bord | usine_antimatiere_autonome | par_tonne*2 | energie+50 | un accélérateur en refait en route
""",
    "voile_solaire": """
= film
polyimide | Polyimide aluminé | - | |  | il vieillit au soleil
graphene | Graphène métallisé | graphene | grammes*0.6 | | presque plus rien à porter
nanotubes | Résille de nanotubes | nanotubes | grammes*0.4 | | un voile qui se répare en se repliant
= monture
mats | Mâts dépliants | - | |  | ils pèsent autant que la toile
rotation | Voile qui tourne | controle_vibrations | grammes*0.75 allumage*2 | | la rotation tend tout, sans mât
memoire | Mâts à mémoire de forme | materiaux_memoire | grammes*0.9 allumage*0.4 | | un peu de soleil, et tout se redresse
= surface
simple | Face simple | - | |  | elle renvoie neuf dixièmes de ce qu'elle reçoit
diffractive | Réseau qui dévie la lumière | voile_diffractive | pression*1.06 | servants-30 | on barre sans pencher la voile
emissive | Dos qui rayonne | peinture_emissive | pression*1.04 | | plus fraîche, elle s'approche du Soleil
""",
    "voile_laser": """
= rebonds
un | Un seul rebond | - | |  | la lumière repart et se perd
trois | Trois rebonds | optique_puissance | passages=3 | | le port la renvoie vers vous
dix | Dix rebonds | photons_recycles | passages=10 | servants+20 | il faut viser le port au centimètre
""" + FAISCEAU,
    "miroir_photons": """
= miroir
soixante | Soixante allers-retours | - | |  | la moindre poussière compte
cent_cinquante | Cent cinquante allers-retours | optique_quantique | passages=150 | usure+15 | un miroir poli à l'atome
cinq_cents | Cinq cents allers-retours | metamateriaux | passages=500 | usure+30 | le record des laboratoires, sur cent mètres
""" + FAISCEAU,
    "magnetovoile": """
= boucle
simple | Une boucle | - | |  | le faisceau la contourne
double | Deux boucles | aimants_haute_temperature | passages=1.5 | | la seconde prend ce que la première laisse
vaste | Boucle sans froid | supraconducteur_ambiant | passages=1.9 | | plus vaste que le faisceau
""" + FAISCEAU,
    "anneau_projectiles": """
= anneau
aimants | Aimants pulsés | - | |  | le plasma repart de travers
haute_temperature | Bobines à haute température | aimants_haute_temperature | passages=1.4 | | il repart presque droit
smes | Anneau de réserve | stockage_smes | passages=1.25 allumage*0.3 | | chaque projectile recharge le suivant
""" + FAISCEAU,
    "ramasseur": """
= cueillette
entonnoir | Entonnoir | - | |  | il manque un paquet sur trois
guidee | Paquets qui se guident | guidage_autonome | passages=1.35 | | chaque paquet vient à l'entonnoir
champ | Entonnoir magnétique | aimants_haute_temperature | passages=1.45 | energie+20 | le champ attire ce que l'on manquait
""" + FAISCEAU,
    "moteur_antimatiere": """
= bouteille
aimants | Bobines au niobium | - | |  | un dixième de la chaleur touche la paroi
haute_temperature | Bobines à haute température | aimants_haute_temperature | par_tonne*1.4 | | le plasma reste au centre
ambiantes | Bobines sans froid | supraconducteur_ambiant | par_tonne*2 | usure-20 | plus de cryostat à blinder
= écran
tungstene | Tungstène | - | |  | il arrête les rayons gamma, et pèse tout le reste
gradue | Écran gradué | blindage_gradue | par_tonne*1.3 | rayonnement-30 | chaque couche arrête ce que la précédente laisse passer
diamant | Carbone diamant et tungstène | carbone_diamant | par_tonne*1.5 | rayonnement-10 | il évacue la chaleur aussi vite qu'il la reçoit
= dosage
microgrammes | Bouffées d'un microgramme | - | |  | le plus prudent
continu | Filet continu | piegeage_antimatiere | par_tonne*1.2 allumage*0.5 | | plus de secousses, plus de marge non plus
muons | Noyaux bien choisis | source_muons | par_tonne*1.1 | usure-20 | l'uranium garde plus d'énergie des débris que l'hydrogène
""",
    "miroir_annihilation": """
= miroir
plasma | Miroir de plasma | - | |  | il perce s'il refroidit
dense | Plasma plus dense | plasma_non_thermique | par_tonne*1.4 | energie+10 | il renvoie mieux les rayons gamma
cristal | Cristal d'électrons | superradiance | par_tonne*2 | | aucun laboratoire n'en a tenu un gramme
= écran
tungstene | Tungstène | - | |  | il fond avant le miroir
gradue | Écran gradué | blindage_gradue | par_tonne*1.3 | rayonnement-30 | chaque couche arrête ce que la précédente laisse passer
diamant | Carbone diamant et tungstène | carbone_diamant | par_tonne*1.5 | rayonnement-10 | il évacue la chaleur aussi vite qu'il la reçoit
""" + CHALEUR.replace("la chaleur limite tout", "ils rougissent sans arrêt"),
    "plateau_impulsion": """
= charge
origine | Fission, comme en 1962 | - | | | un kilotonne pour cent soixante-six kilos, sur une plaque
chimique | Explosif chimique | - | energie=6e6 charge*20 | rayonnement-100 | permis partout ; même parfait, jamais plus vite qu'un moteur chimique
metallique | Hydrogène métallique | hydrogene_metallique | energie=2.16e8 charge*10 | rayonnement-100 | sans rien de nucléaire ; il faut tout récupérer pour rejoindre les bombes de 1962
fission_legere | Fission allégée | simulation_multiphysique | energie*8 | | l'enveloppe ne pèse presque plus rien
thermonucleaire | Fission et fusion | fusion_inertielle | energie=4e12 kt_mini=20 | rayonnement-20 | elle n'existe pas en petit : vingt kilotonnes au moins
microfusion | Bille de fusion pure | cibles_fusion | energie=1e14 | rayonnement-60 | plus d'amorce à fission, et plus de taille minimale
antiprotons | Fusion allumée par antiprotons | microfission_antiprotons | energie=2e14 | rayonnement-40 | un millionième de gramme d'antimatière allume tout
annihilation | Annihilation sous écran opaque | piegeage_antimatiere | energie=9e15 | rayonnement+50 | sans l'écran, quatre dixièmes de l'énergie partiraient en rayons gamma ; il pèse neuf fois l'antimatière et sa matière
= récupération
simple | Ce qui tombe sur le plateau | - | | | le reste part dans le vide
dirigee | Charges dirigées | simulation_multiphysique | recup*3 | | elles soufflent surtout vers le plateau
lentille | Lentille magnétique | aimants_haute_temperature | recup*8 plaque=1000 | | un champ rassemble le plasma, qui ne touche plus la surface
miroir | Miroir magnétique et écran opaque | conversion_mhd | recup=0.6 plaque=100000 | | l'écran change la lumière en plasma, le champ renvoie le plasma
bulle | Bulle magnétique fermée | supraconducteur_ambiant | recup=0.9 plaque=1000000 | | neuf dixièmes de l'énergie : la limite que personne n'a passée, même sur le papier
= amortisseurs
acier | Pistons d'acier | - | | | un étage de gaz, un étage d'huile
gradues | Composite gradué | composites_gradues | structure*1.5 chaleur*1.3 | resistance+10 | plus légers à force égale
magnetiques | Course magnétique | roulements_magnetiques | structure*1.2 allumage*0.5 | usure-40 | rien ne frotte
nanotubes | Câbles de nanotubes | nanotubes | structure*3 chaleur*1.5 | resistance+20 | une course de cent mètres
= surface
huile | Film d'huile | - | | | un film se change en fumée à chaque coup, et protège le métal
evaporation | Paroi qui transpire | refroidissement_sacrificiel | chaleur*1.5 plaque*1.3 | usure-20 | elle emporte la chaleur en s'évaporant
nappe | Nappe de plasma tenue | nappe_magnetique | chaleur*4 plaque*3 | usure-50 | la paroi ne voit plus le feu
""",
    # --- Les réacteurs : ils ne poussent pas, ils font du courant. Voir generateur() plus bas.
    "reacteur": """
= combustible
tritium | Deutérium et tritium | - | |  | la plus facile ; quatre cinquièmes de l'énergie partent en neutrons
deuterium | Deutérium seul | fusion_compacte | densite*0.85 charges=0.6 | rayonnement-20 | l'eau de mer suffit, mais il faut chauffer davantage
helium3 | Deutérium et hélium 3 | fusion_d_he3 | densite*0.9 charges=0.95 | rayonnement-60 | presque plus de neutrons : on peut prendre le courant sans turbine
bore | Proton et bore | fusion_p_bore | densite*0.7 charges=1 entretien*1.6 | rayonnement-90 | aucun neutron, et le plasma le plus difficile à tenir
= conversion
turbine | Turbine à vapeur | - | |  | deux tiers de la chaleur vont aux radiateurs
gaz | Turbine à gaz en circuit fermé | cycle_brayton | thermique=0.42 | | plus chaude, donc meilleure
potassium | Turbine au potassium | turbine_potassium | thermique=0.45 | | un métal liquide au lieu de l'eau
plasma | Courant pris au plasma | conversion_mhd | thermique=0.5 directe=0.6 | | sans pièce mobile
directe | Conversion directe | conversion_directe | directe=0.8 | | les ions remontent une tension et la chargent ; les neutrons gardent leur turbine
= aimants
niobium | Bobines au niobium | - | |  | il faut les tenir à quatre degrés du zéro absolu
haute_temperature | Bobines à haute température | aimants_haute_temperature | densite*1.4 entretien*0.7 | | un champ plus fort, un cryostat plus léger
nues | Bobines sans isolant | bobines_nues | densite*1.7 entretien*0.55 | | elles se réparent seules quand un point chauffe
ambiantes | Bobines sans froid | supraconducteur_ambiant | densite*2.2 entretien*0.4 | | plus de cryostat du tout
= pilotage
automates | Automates à seuils | - | |  | ils coupent dès que le plasma tremble
prevision | Plasma prévu par une IA | fusion_pilotee_ia | entretien*0.6 | | elle rattrape l'instabilité avant qu'elle naisse
""",
    "reacteur_fission": """
= cœur
barreaux | Barreaux d'uranium | - | |  | on les connaît depuis deux siècles
caloducs | Cœur à caloducs | reacteur_caloducs | densite*0.9 | | aucune pompe : il ne peut pas perdre son refroidissement
rapide | Cœur rapide aux actinides | reacteur_surcritique_actinides | densite*1.4 | rayonnement+20 | plus petit, et il brûle les déchets des autres
vapeur | Cœur en vapeur d'uranium | coeur_vapeur | densite*2.2 | rayonnement+30 | si chaud que le combustible est un gaz
= conversion
thermocouples | Turbine à vapeur | - | |  | quatre cinquièmes de la chaleur vont aux radiateurs
gaz | Turbine à gaz en circuit fermé | cycle_brayton | thermique=0.29 | | plus chaude, donc meilleure
potassium | Turbine au potassium | turbine_potassium | thermique=0.32 | | un métal liquide au lieu de l'eau
ceramique | Turbine en céramique | turbine_ceramique | thermique=0.36 | | ses aubes rougissent sans plier
plasma | Courant pris au plasma | conversion_mhd | thermique=0.45 | | sans pièce mobile
""" + ECRAN.replace("blindage*0.8", "densite*1.08").replace("blindage*0.5", "densite*1.2"),
}
TABLES["centrale"] = TABLES["reacteur_fission"]


@dataclass(frozen=True)
class Option:
    id: str
    nom: str
    techno: str | None
    nombres: tuple      # ((paramètre, « * » ou « = », valeur), ...)
    autres: tuple       # ((effet, %), ...)
    texte: str


def _morceaux(texte, signes):
    r = []
    for mot in texte.split():
        i = next(i for i, x in enumerate(mot) if x in signes)
        r.append((mot[:i], mot[i], mot[i + 1:]))
    return tuple(r)


def simple(mot):
    """« Récupération » -> « recuperation » : ce que l'on tape."""
    return normalize("NFD", mot.lower().replace("œ", "oe")).encode("ascii", "ignore").decode()


def _lire(table):
    axes, axe = {}, None
    for ligne in filter(None, map(str.strip, table.splitlines())):
        if ligne.startswith("="):
            nom, _, pour = ligne[1:].partition("|")
            axe = axes[simple(nom.strip())] = {"nom": nom.strip(), "pour": tuple(pour.split()), "options": {}}
            continue
        id_, nom, techno, nombres, autres, texte = (x.strip() for x in ligne.split("|"))
        axe["options"][id_] = Option(id_, nom, None if techno == "-" else techno, tuple((k, s, float(n)) for k, s, n in _morceaux(nombres, "*=")),
                                     tuple((k, float(s + n)) for k, s, n in _morceaux(autres, "+-")), texte)
    return axes


# Ce qu'il faut avoir le droit de porter pour chaque charge du plateau, et ce qu'un traité peut proscrire. Absent : rien.
TITRES = {"origine": "nucleaire", "fission_legere": "nucleaire", "thermonucleaire": "nucleaire", "microfusion": "nucleaire", "antiprotons": "nucleaire", "annihilation": "antimatiere"}


AXES = {tuile: _lire(t) for tuile, t in TABLES.items()}
PLAFONDS = {"rendement": 0.95, "chaine": 0.97, "part": 0.6, "thermique": 0.6}
FONTE_DU_COEUR = 3400   # K : aucun cœur solide ne tient au-delà
MIROIR_PARFAIT = 9.08    # µN par mètre carré, à la distance de la Terre


def axes(tuile, procede=None):
    """{axe: {option: Option}} de cette pièce, pour ce procédé."""
    return {a: x["options"] for a, x in AXES.get(tuile, {}).items() if not x["pour"] or procede is None or procede in x["pour"]}


def base(tuile, procede=None):
    """La version la plus basse : la première option de chaque axe."""
    return {a: next(iter(o)) for a, o in axes(tuile, procede).items()}


def completer(tuile, procede, choix):
    """Le choix de chaque axe ; ceux qui manquent ou n'existent plus prennent l'option de base."""
    siens = axes(tuile, procede)
    return {a: choix[a] if choix and choix.get(a) in o else next(iter(o)) for a, o in siens.items()}


def nombre(tuile):
    """Combien de versions différentes de cette pièce existent, tous procédés compris."""
    n = 0
    for p in MM.PROCEDES.get(tuile, {None: None}):
        k = 1
        for o in axes(tuile, p).values():
            k *= len(o)
        n += k
    return n


def _nombres(p):
    """Tous les nombres que lit le modèle de ce procédé, y compris ceux qu'il laisse à leur valeur ordinaire."""
    return {k: x.default for k, x in signature(p.calcul).parameters.items() if x.default is not Parameter.empty} | p.valeurs


def _modifier(valeurs, options):
    r = dict(valeurs)
    for o in options:
        for k, signe, n in o.nombres:
            if k not in r and signe == "*":
                continue                      # ce procédé n'a pas ce nombre : l'option n'y change rien
            r[k] = n if signe == "=" else tuple(round(x * n, 4) for x in r[k]) if isinstance(r[k], tuple) else r[k] * n
    for k, haut in PLAFONDS.items():
        if k in r and r[k] > haut and r[k] > valeurs.get(k, 0):
            r[k] = max(haut, valeurs.get(k, 0))
    if "T" in r and valeurs["T"] < 4000:
        r["T"] = min(r["T"], FONTE_DU_COEUR)
    if "grammes" in r and valeurs["pression"] < MIROIR_PARFAIT:
        r["pression"] = min(r["pression"], MIROIR_PARFAIT)
    if "vitesses" in r:
        r["vitesses"] = tuple(float(f"{x:.3g}") for x in r["vitesses"])
    return r


@lru_cache(maxsize=8192)
def _monter(tuile, id_, cles):
    p, siens = MM.PROCEDES[tuile][id_], axes(tuile, id_)
    options = [siens[a][o] for a, o in cles]
    autres = dict(p.autres)
    for o in options:
        for k, n in o.autres:
            autres[k] = autres.get(k, 0) + n
    return replace(p, valeurs=_modifier(_nombres(p), options), autres=autres)


@lru_cache(maxsize=8192)
def _regimes(tuile, id_, cles, tonnes):
    return tuple(_monter(tuile, id_, cles).regimes(tonnes))


def regimes(tuile, id_, choix, tonnes):
    return _regimes(tuile, id_, tuple(completer(tuile, id_, choix).items()), tonnes)


def monter(tuile, id_, choix=None):
    """Le procédé tel que ses composants le font. Sans choix : la version la plus basse."""
    return _monter(tuile, id_, tuple(completer(tuile, id_, choix).items()))


# --- Les réacteurs ----------------------------------------------------------------------------
# densite : MW de chaleur par tonne. thermique : part de la chaleur qu'une turbine change en courant. charges : part de l'énergie que portent des
# particules chargées, les seules dont « directe » tire du courant sans turbine. entretien : part de la puissance qui sert à tenir le plasma.
REACTEURS = {
    "reacteur": {"densite": 1.2121, "thermique": 0.33, "charges": 0.2, "directe": 0.0, "entretien": 0.055},
    "reacteur_fission": {"densite": 1.85, "thermique": 0.20, "charges": 0.0, "directe": 0.0, "entretien": 0.0},
}
REACTEURS["centrale"] = REACTEURS["reacteur_fission"]


def generateur(tonnes, densite, thermique, charges, directe, entretien):
    """(MW de courant, MW de chaleur à rayonner) d'un réacteur."""
    brut = densite * tonnes
    sans_turbine = charges * directe
    part = sans_turbine + (1 - sans_turbine) * thermique - entretien
    return brut * part, brut * (1 - part)


@lru_cache(maxsize=4096)
def _reacteur(tuile, cles):
    options = [AXES[tuile][a]["options"][o] for a, o in cles]
    autres = {}
    for o in options:
        for k, n in o.autres:
            autres[k] = autres.get(k, 0) + n
    courant, chaleur = generateur(1.0, **_modifier(REACTEURS[tuile], options))
    c0, q0 = generateur(1.0, **REACTEURS[tuile])
    return courant / c0, chaleur / q0, autres


def reacteur(tuile, choix=None):
    """(courant, chaleur) de cette version, comparés à la plus basse, et ses autres effets."""
    return _reacteur(tuile, tuple(completer(tuile, None, choix).items()))
