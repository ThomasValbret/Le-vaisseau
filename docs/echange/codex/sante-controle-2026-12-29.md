# Contrôle sanitaire — 29 décembre 2026

Mandat : équipage militaire physiquement et mentalement sélectionné ; troubles préexistants non détectés exceptionnels. La prévalence initiale, l'introduction d'un agent, sa contagiosité conditionnelle et la gravité de ses effets sont quatre paramètres distincts. Aucune guérison rétroactive.

## Réalisations

- Génération des nouveaux personnages : affection préexistante historique ramenée de 40 % à 0,1 % (paramètre narratif), trouble psychique préexistant non détecté réduit d'un facteur cent. Les traits de personnalité et maladies acquises restent distincts.
- Norovirus : évolution autolimitée chez le sujet immunocompétent, symptômes digestifs et pertes hydriques, inflammation systémique distincte de la charge locale. Les autres agents gardent leur voie et profil ; leur calibration clinique quantitative reste ouverte.
- Hygiène : pas d'infection systémique bactérienne créée par la seule saleté ; une plaie peut être contaminée, un agent transmissible doit avoir une source. Introduction narrative exceptionnelle lors du retour d'une escale vécue ; classes de contagiosité en unités fictives, à valider en playtest, non paramètres épidémiologiques réels.
- Hémostase complète possible ; fermeture naturelle des petites lésions, disparition de la contamination résiduelle, récupération lente du volume sanguin lorsque la perte est maîtrisée. Capacités fonctionnelles nulles après décès.
- Sommeil : besoin individuel et récupération à quai ; vérifier la dette à phase comparable, pas à une heure arbitraire.
- Enfance : soins effectivement joués ou estimés au port seulement pour une journée non jouée ; mêmes réserves nutritionnelles, sans double distribution des repas. Besoin hydrique de grossesse pris sur le stock réel. Effet de l'irradiation maternelle sur croissance fœtale, proxy et non dosimétrie clinique.
- Temps personnel : lorsqu'une journée est jouée dans les quarts, une rencontre physique attestée pendant le temps libre est nécessaire. L'abstraction journalière reste utilisée hors quarts.
- Fusion de main 9cb346d dans la branche santé par cd080e7. Les horloges, registres de combat et projectiles de main restent maîtres ; raccord santé au pas commun, événements traumatiques dédupliqués. Aucun changement de main.

## Validation et limites

Version cd080e7 : essai rapide réussi ; 23 groupes santé terminés avec succès sur 24 au relevé, dernier en cours. Les changements ultérieurs déclenchent une nouvelle CI ; ne pas assimiler ces résultats à ceux de la tête finale. La simulation de propagation complète, le playtest de 30/90/400 jours après corrections, la calibration des autres agents et la sélection génétique clinique des nouvelles recrues restent à contrôler. Les coefficients sont des hypothèses de jeu, pas des données médicales réelles. Le recrutement de personnes ayant déjà un corps doit conserver leur histoire.

## Campagne de simulations — 29 décembre, commit 888f5b1

[Exécution](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52418313556) : 8/8 scénarios exécutés. Le succès du processus n'est pas une validation médicale.

- Trois carrières à quai, 10 personnes au départ chacune, 30/90/400 jours : aucune lésion, maladie, infection, carence ni grossesse observée sur les présents ; aucune divergence de minute. Effectifs présents finaux 10, 8 et 9 ; sorties à analyser (le premier rapport ne détaille pas les absents). Dette maximale 0,12 h.
- Banc à 1g, apports et sommeil prescrits, 6 adultes / 400 jours : aucune atteinte ni décès. Dette maximale 6,53 h, due à la troncature des minutes de sommeil.
- Sept petites coupures en sept jours puis sept jours de récupération : fermeture, aucun saignement résiduel, volume sanguin normal, pas de décès ni infection ; événements dupliqués rejetés.
- Deux foyers simulés de 8 personnes partageant un local, avec 1 cas initial : 8/8 personnes atteintes dans chaque foyer, 0 décès ; 20 et 24 épisodes cumulés dont 12 et 16 réinfections, 5 et 7 infections encore actives au jour 10. Les réinfections immédiates entretiennent artificiellement le foyer.
- 2/2000 antécédents générés ; 9 variants LDLR exprimables au sens de la règle actuelle (ne prouve pas une maladie clinique).

Correctifs issus du relevé : arrondi des durées de sommeil à la minute supérieure ; protection temporaire contre le même agent dans le modèle de jeu, sans immunité universelle ni modification des coefficients de transmission. Nouvelle campagne sur ces correctifs, ajout d'un vrai trajet de carrière et suivi des absents. Aucune prétention de calibration biologique réelle.

## P0 — audit du sommeil en voyage
La tête 940f9e2 a 24/24 groupes santé et 9/9 processus de playtest réussis. Voyage réel jusqu'au jour 9, dette maximale 6,73 h, aucun décès ni maladie. Ajout d'une télémétrie interne par minute vécue : sommeil prévu, réalisé, efficacité, activité empêchant le sommeil. Ne modifie pas les horaires, gestes, horloge ou connaissances du capitaine. La CI intégrale précédente reste à contrôler ; le relevé ne prouve pas une absence d'anomalie de sommeil.

## P1 — premier lot biologique et clinique
Modules immunologie, pharmacologie et metabolisme : réponses immunitaires dérivées des épisodes existants, profils digestifs autolimités, distinction inflammation/charge, maintien de la protection temporaire norovirus. Les traitements des kits conservent une concentration et un réservoir relatifs, clairance modulée par les organes, sans doses cliniques ni nouveau stock. Perte de masse érythrocytaire en cas de saignement, hémodilution lors du remplacement du volume, récupération limitée par les ressources nutritionnelles. Charges métaboliques bornées et neutralité du sujet sain. Orientations du médecin à partir des signes observés, indication antimicrobienne plus sélective, chirurgie seulement si saignement interne actif. Aucune nouvelle horloge. Les agents génériques historiques restent disponibles ; anciennes sauvegardes sans champs nouveaux gardent leur fonctionnement initial. Références cliniques de direction : CDC campylobacter clinical overview, salmonella clinical overview, shigella treatment, norovirus about. Les durées et indices sont des paramètres de jeu à vérifier en simulation. Non achevés : immunisation physique, souches, microbiote, résistances, pharmacologie par molécule, transfusion, réanimation et soins intensifs complets, quarantaine effective, médecine régénérative. Tests test_sante_p1.

## P0 sommeil et P1 urgence — suite
Le playtest 86d7383 a montré jusqu'à 472 minutes de loisir pendant les plages de sommeil prévues (Tomas), 3360 minutes dormies sur le trajet et 6,734 h de dette. La préparation du coucher commence maintenant pendant le dernier bloc libre avant la nuit, sans changement du calendrier ni attribution fictive de sommeil : _aller doit atteindre la couchette. Contre-test voyage à relever. En urgence : produits érythrocytaires ABO/Rh dans le catalogue unique, achetables avec crédits/rangement et qualité périssable ; groupage à l'analyseur avec échéance réelle, connaissance du médecin non transmise implicitement ; compatibilité, préparation/administration/surveillance sur le bloc réel avec médecin et poche consommée une fois. Le stock générique sang ne vaut pas une poche compatible. Pas de restauration de l'anatomie, pas de sang créé par un appareil. Réservation médicale ne doit plus écraser une procédure active. Les valeurs sont des conventions de jeu (notamment volume d'une unité et durée de conservation), non protocole transfusionnel. Don du sang, anticorps irréguliers, gestion complète des produits sanguins et soins intensifs spécialisés restent ouverts. Tests P1 étendus.
