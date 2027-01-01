# LV-S0-20270101-playtest-B — Raccord de campagne

Le responsable souhaite jouer depuis la passerelle dans un seul monde. S0 porte le menu et la composition. Référence initiale de #137 `c3681d2bb558036daeb7ac7582b2f2f769a73aa2`, arbre `ff863e9be7e65c4de999945f908cb7cd8b13d484`. La recette finale et les éventuels changements de base sont consignés sur #7 et la PR de cette branche. Une qualification partielle ne vaut pas accord de fusion.

## Provenance

- S5 et S7, composition `c4062640` de la passerelle, de la première sauvegarde protégée et des histoires de carrière. Illustrations, ponts et libellés S5 jusqu’à `f28f8463`. La précision de mandat dans les décisions Codex provient de S5.
- S7, #133 `f485bbc2` et #135 `d94afd78` pour le soutien politique et les noms d’organismes. S4, delta de #94 `ebc1ebc6` depuis #131. S2, `24dd5858` puis `6c7d6e0a` pour la poussée et les liaisons entre tiers. Les commits de reprise conservent les SHA sources et leurs bases. Ne pas rejouer ensuite les mêmes diffs.
- Les missions du port utilisent déjà `Carriere.offres`, les obstacles du bâtiment et le numéro interprété par la commande existante. Aucun catalogue supplémentaire. La proposition de mission diffère de la possibilité de partir, et la durée du trajet diffère du délai à quai. #136 concerne les technologies génériques.
- S0, accueil et lancement local, accès direct aux offres et aux postes sans ordre automatique, musique selon la situation connue. Portrait d’accueil créé pour cette interface et trois compositions instrumentales originales produites avec Sound. Les pistes et les préférences sont locales. Le son n’interroge ni le registre physique ni le calendrier.
- La génération exige une confirmation. Le monde présenté est réutilisé au premier départ. Les fichiers restent intacts. Le menu expose les seules archives publiques antérieures à la prise de commandement, distinctes des rapports de campagne. Les exercices restent séparés du départ ordinaire.

## Recette reproductible

Python 3.12. Dans le dossier du jeu, exécuter `python3.12 -m unittest -v tests.test_playtest_b tests.test_playtest.Accueil tests.test_sauvegarde_accueil tests.test_registre_combat tests.test_entrees_carriere tests.test_temoignages_monde tests.test_temoignages_consultation tests.test_temoignages_mensonges tests.test_sante_connaissance tests.test_veille_monde`. Conserver les résultats, le SHA et l’arbre de chaque passage séparément.

Dans Chromium, suivre [le guide](../../../../PLAYTEST.md). Vérifier que les vues, le dossier et les rapports ne changent pas la date. Sur la graine `parole`, prendre le premier choix à la Lune et tenter le contrat « Actes d’état civil » s’il est disponible. Relancer le serveur et comparer le titulaire, le bâtiment, l’équipage, l’instant, le solde et l’ordre à chaque étape, avant acceptation, après acceptation puis en route. Vérifier séparément le départ préparé « Combat spatial », le changement musical et le silence d’une piste perdue. Ne pas compter cet essai comme une rencontre spontanée.

Le contrôle préparatoire des contributions avec #136, avant le menu, a donné 180 réussites sous CPython 3.12.14 sur le commit local `48bf48e2d5b1484fffb9bdec9b4458fa38c83cee`, arbre `51ab44b72e71bfafa1ad549bb9bb176a97c59393`. Commande `python -m unittest -v tests.test_sante_p1 tests.test_sauvegarde_accueil tests.test_histoires_carriere tests.test_volontes tests.test_populations tests.test_liaisons_salves tests.test_simulation3d tests.test_espace tests.test_registre_combat tests.test_technologies.Catalogue tests.test_technologies.Tirage.test_les_extensions_preservent_les_tirages_existants tests.test_parite_carriere`. Cette sélection ne qualifie ni l’interface ni le paquet final.

La reddition à distance, la qualification humaine et l’exhaustivité des restitutions de connaissances restent ouvertes. Aucun retrait d’une possibilité de combat et aucune modification du workflow ou de la protection. S1 garde l’avis indépendant.
