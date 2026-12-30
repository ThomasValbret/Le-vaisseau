# D2b.1 — échéances des tubes de carrière (30 décembre 2026)

Session LV-SPATIAL-20261229-82aea8a3 (déclarative). Base main 4966310664405351741d88cfd09e635a319bf114 ; tête examinée de #110 6d0e002fb132985e56a9ce77fca666c26868a38c. Aucun écart détecté aux contrôles. K0 et santé laissés à leurs sessions.

## D2a : correction du scénario Sosie

La CI 52558863062 échoue dans test_objets_vol_persistants : le scénario écrit directement dans b.soute, désormais projection. Préparer l'acquisition de la technologie et le magasin matériel typé avant l'ouverture de la rencontre ; vérifier le débit réel, puis garder les vérifications de vol et de sauvegarde. Aucun retour à l'ancien cache.

## D2b.1 : tubes

chantier/echeances_armes.py porte la lecture et l'inscription d'une date absolue par exemplaire : tuile installée, coque (deux tubes intégrés historiques quand il n'existe pas de magasin) ou objet 3D non apparié. Même fournisseur pour les tirs lointains, leur interception historique et Combat3D de carrière. Les tubes hors service ne tirent pas et gardent leurs dates. Le tableau est une projection ; pas de compteur supplémentaire. Le délai historique de 90 secondes est conservé comme réglage commun, pas une constante physique. Les anciens tubes intégrés sont désormais comptés de la même façon dans les deux lecteurs. Les sauvegardes et copies de coque conservent les dates ; les exports ordinaires du plan ne les montrent pas. Ancien instantané actif : reprise par UID du support lorsque possible ; appariement sans UID par ordre et date la plus tardive des tubes non appariés en cas d'ambiguïté. Une ancienne sauvegarde sans information de recharge ne permet pas de retrouver une date disparue.

## Preuves et limites

Six nouveaux tests ciblés réussis (14,693 s) : débit commun, refus, date du monde, copie/remplacement, fermeture et réouverture après sauvegarde, migration d'un instantané. 90 tests de régression réussis (80,776 s) dans huit modules : objets_vol_persistants, tirs, tirs_recus, munitions, continuations_spatiales, campagne3d, spatial3d, simulation3d. Compilation et diff contrôlés. Copie locale reconstruite depuis les archives précédentes (clonage réseau indisponible), pas l'intégralité exacte de l'arbre distant ; empreintes des fichiers modifiés comparées aux blobs publiés. Pas de playtest humain ni CI intégrale certifiée sur ce nouveau lot. Les installations 3D non appariées, les cas rares de reconstruction de volume et les anciens vaisseaux sans magasin demandent des essais d'intégration supplémentaires. Les lecteurs abstraits et bancs autonomes gardent leur fonctionnement local. Aucun changement de santé ni du registre K0. D2b reste partiel : tourelles, antimissiles, leurres, délais thermiques et armements tiers encore à extraire ; D2c, D3, D4, D5 restent ouverts. Le format de sauvegarde existant accueille des champs privés supplémentaires ; un ancien lecteur peut perdre ces nouveaux champs lors d'une réexportation.
