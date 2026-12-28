# Rapatriement des décisions nutrition et santé

Rapprochement du 28 décembre 2026. Document de provenance, pas une nouvelle adoption de règles ni une validation du code.

## Sources et destination

- Source : `ThomasValbret/Le-vaisseau:thomas-codex`, commit `2962ea62e9335794fb3d36f8b7275255ed34f5e4`.
- [Décisions sources](https://github.com/ThomasValbret/Le-vaisseau/blob/2962ea62e9335794fb3d36f8b7275255ed34f5e4/docs/echange/codex/decisions.md).
- [Messages sources](https://github.com/ThomasValbret/Le-vaisseau/blob/2962ea62e9335794fb3d36f8b7275255ed34f5e4/docs/echange/codex/messages.md).
- Base d'intégration examinée : `ThomasValbret/Le-vaisseau:main`, commit `2c8c8e8bdd7d8ca3315fa384b6032c83c4362d24`.

La comparaison Git donne neuf commits propres à `thomas-codex` et 489 propres à cette base. Les trois chemins proposés depuis l'ancêtre commun sont les décisions, les messages et `en-cours.md` du dossier Codex ; ce n'est pas neuf commits de moteur manquants.

## Identifiants : conserver les deux provenances

Le registre de `main` utilise déjà **X-D21** pour la construction au demi-mètre. La source `thomas-codex` utilise **X-D21** pour les urgences et la nutrition. De même, **X-M27** désigne la construction dans `main`, mais la préparation du moteur nutritionnel dans la source.

Les identifiants ci-dessous sont donc exclusivement ceux de **`thomas-codex@2962ea62`**. Ils ne remplacent ni ne renumérotent le registre actuel. Toute citation doit préciser cette provenance. Ce rapatriement n'arbitre pas une contradiction de conception et ne réactive pas les anciennes instructions de travail.

## Les cinq décisions absentes du registre courant

Transcription du tableau « Décidé par notre responsable » de la source ; leur statut est celui déclaré par cette source, pas une nouvelle validation du 28 décembre.

| Identifiant dans la source | Décision transcrite | Rapprochement consigné dans la source |
|---|---|---|
| X-D21 | Pendant une urgence, les personnes mobilisées ne respectent pas les créneaux collectifs et peuvent sauter leurs repas. Chaque personne a un suivi individuel des nutriments et des vitamines ; les carences spécifiques exigent un diagnostic puis un traitement nutritionnel. Les besoins dépendent de la sous-nutrition et du travail réellement accompli, notamment physique. | X-T6, C-D73 à C-D75 et C-D100 |
| X-D22 | Réaligner `thomas-codex-repas` en intégrant `main` dans cette branche, sans modifier `main`, et conserver la version nutritionnelle du chantier. | X-T6, X-D10 et X-D17 |
| X-D23 | Construire sur `thomas-kimi-santé` un système de santé inspiré de RimWorld et Dwarf Fortress, mais plus complet et rigoureux scientifiquement. Distinguer anatomie, mécanisme lésionnel, profondeur, tissus atteints, fonctions, lésions cérébrales et traitements étiologiques ou symptomatiques. Préserver les soins existants pendant la conception. | X-T7, C-D71, C-D75 et C-D96 à C-D100 |
| X-D24 | Étendre X-T7 avant livraison : une étiologie n’est pas un mécanisme (`avc` → `ischémie` → déficit), les expositions précisent substance, dose, voie et temps, et leurs symptômes dépendent de la dose. Ajouter intoxications alimentaires, médicamenteuses, substances et agents chimiques, interactions toxiques et entre maladies. L’accès aux diagnostics dépend du consentement, de l’éthique, de l’automatisation et des compromissions informatiques. | X-T7, C-D98 à C-D100 |
| X-D25 | La conception distingue le corps réel, le dossier médical limité aux examens et le rapport opérationnel transmis selon l’éthique. Les capacités physiques ne se confondent pas avec l’utilité professionnelle. Le service médical complet, le raccord nutritionnel progressif et les prothèses ou régénérations avancées restent des développements ultérieurs ; aucune fatigue alimentaire ne doit être comptée deux fois. | X-T7, X-D23, X-D24 et C-M49 |

X-D22 est une opération historique de réalignement, pas une opération à relancer. Les développements qualifiés d'ultérieurs dans X-D25 doivent être confrontés à la PR santé actuelle, et non présumés absents.

## Messages associés, datés du 25 décembre dans la source

Les résumés suivants servent à retrouver les livraisons. Le texte complet et ses résultats déclarés restent accessibles au commit source ci-dessus.

| Identifiant source | Contenu utile | Référence de livraison déclarée |
|---|---|---|
| X-M27 | Périmètre nutritionnel : urgences nominatives, effort physique, diagnostics, suppléments et absence de seconde fatigue alimentaire. | Préparation de X-T6 ; ne remplace pas le X-M27 de construction dans `main`. |
| X-M28 | Interfaces de mobilisation, effort, diagnostic, prescription et fournisseur de suppléments ; compatibilité des pas temporels annoncée. | `thomas-codex-repas`, `13ac3ea` ; résultats historiques, non relancés ici. |
| X-M29 | Réalignement de la branche repas, limité aux trois fichiers repas. | `thomas-codex-repas`, `58b78e86716ed2a19bd413689ebcc209940cc47b`. |
| X-M30 | Extension de la conception santé : étiologie, mécanismes, expositions dose-dépendantes et confidentialité. | Socle annoncé à `f7a0791` ; état historique. |
| X-M31 | Livraison autonome santé ; séparation corps/dossier/rapport, sans raccord aux soins ni aux interfaces à cette date. La source ne déclarait pas la suite complète verte. | `thomas-kimi-santé`, `19c00f6b16d0ff2c2adbec201f8e56fd7b8a6c6b`. |

## État actuel à ne pas confondre avec ces messages

Les branches `thomas-codex-repas`, `thomas-codex-froid` et `thomas-codex-rangements` sont déjà des ancêtres de la base `2c8c8e8b`. Aucun nouvel import de leur code n'est nécessaire sur cette base.

La suite santé actuelle est déjà proposée vers `ThomasValbret/Le-vaisseau:main` dans la [PR 94](https://github.com/ThomasValbret/Le-vaisseau/pull/94), branche `thomas-codex-sante-integration`, tête examinée `08c4ddfa13fe08243cf65d2b92f93c3fc94dd8d0`. Au relevé, elle compte 27 commits propres et 12 commits de retard par rapport à `2c8c8e8b`, et reste en brouillon. Ses déclarations de tests ne remplacent pas une validation de la combinaison avec le dernier `main`.

La branche historique `thomas-kimi-santé` ne doit pas être importée en bloc sur le moteur actuel : les fichiers santé existent déjà, et le fichier `tests/test_sante.py` a exactement le même blob Git dans la source et dans la base (`5520ef427faa6d53c0c777a42f8f314b590d6d3f`). Cette égalité ne prouve pas à elle seule la parité complète du moteur santé.

Le fichier source `en-cours.md` n'est pas rétabli : il annoncerait comme courantes des tâches historiques. Les fichiers actuels `decisions.md` et `messages.md` ne sont pas remplacés.

## Portée de cette contribution

Un seul document ajouté. Aucun code, catalogue, test, workflow, registre existant ou paramètre de jeu modifié. Aucune fusion dans `main` ni modification de Notion. Vérifications : lectures GitHub, comparaison des branches et comparaison des identifiants. Aucun résultat de test du jeu n'est revendiqué par ce rapatriement documentaire.
