# S2 · Repérage des salves froides

Session `LV-SPATIAL-20261229-82aea8a3`, PR #123, branche `codex/s2-aud007-82aea8a3`. Correction préparée sur `f841c155b48b026894023683921d414350717462`, arbre `2b460833dfb8bf5a968e017ab67c8bef7d922f6a`, avec `main@39713589e5147f61e915a2831ef88d8a2d4df4b0` après #122. S0 a suspendu #123 et #126 après la contre-épreuve de la salve froide au pas 21690. [Décision de coordination](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8243022415)

Le balayage d'une salve froide sortante intervient toutes les 30 secondes du monde. Le navire visé peut acquérir un écho déterministe selon la portée, la discrétion du projectile, ses capteurs utilisables et son régime de veille. Les positions physiques alimentent seulement le modèle d'acquisition et la collision. L'écho bruité, daté et attribué est conservé dans les pistes spatiales communes, au nom du navire qui l'a reçu. Le lecteur de défense rapprochée utilise l'estimation de position. Un contre-missile requiert une estimation de vitesse, acquise au deuxième écho. Après 90 secondes sans mesure, la piste ne permet plus ces décisions. Un ancien drapeau `reperee` sans provenance ne vaut pas une piste. La restitution des salves mondiales n'affiche pas ce drapeau au capitaine.

Le pas de vol de `chantier/projectiles.py` produit la mesure dans les deux régimes. `chantier/salves.py` partage le réglage de portée avec le banc historique. `vaisseau/melee.py`, `vaisseau/espace.py` et `vaisseau/contres_registre.py` consomment la piste pour la sélection, la visée et le lancement. Le registre de pistes, le stock et la cadence de défense restent ceux du monde.

La recette `tests.test_impacts_monde.ImpactsMonde.test_salve_froide_relevee_par_le_defenseur_seulement` vérifie la cadence, l'absence de vitesse au premier relevé, les salves hors portée et neutralisées, le drapeau sans preuve, l'absence de divulgation et le lancement effectif après le second relevé avec le débit correspondant. Elle compare la même trajectoire avec le lecteur, sans lecteur à pas demandé différent et après une sauvegarde JSON entre les deux relevés. Commande locale sous CPython 3.12.14 et Qt hors écran.

```sh
QT_QPA_PLATFORM=offscreen PYTHONHASHSEED=42 python -m unittest -v tests.test_impacts_monde.ImpactsMonde.test_salve_froide_relevee_par_le_defenseur_seulement
```

Cette correction couvre le repérage des salves froides sortantes par le navire visé et le raccord à sa défense existante. Les capteurs du tiers emploient sa veille stratégique et les équipements en état, sans modélisation de l'opérateur individuel. Le déclenchement général des défenses de tiers hors calcul historique reste à extraire, ainsi que l'acquisition instrumentale des autres types de salves. La réception avec délai lumineux du programme de guidage reste portée par #126. Le contrôle intégral requis et la contre-épreuve S1 portent sur le nouvel arbre d'intégration. S0 conserve la responsabilité des fusions.
