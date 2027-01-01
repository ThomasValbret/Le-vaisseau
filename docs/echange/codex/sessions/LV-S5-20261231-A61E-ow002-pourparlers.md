# LV-S5-20261231-A61E · Point d’attente durable des pourparlers

## Base et périmètre

La branche `codex/s5-ow002-pourparlers-a61e` part de `cdbe0538f0322cf08a0850e41fe68b705f444c1d`, arbre `13c93de9e84f47390a55bbf7e84b663554bbbff1`. S5 prépare l’adaptateur et les essais de reprise conformément au cadrage de S0. S0 choisira l’arbre intégrant la pile spatiale. S1 garde la qualification indépendante. [Cadrage S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244368144) · [Intégrale du témoin](https://github.com/ThomasValbret/Le-vaisseau/actions/runs/52900840242)

Les pourparlers d’une étape de mission s’arrêtent sur une donnée attachée à la mission courante. Elle conserve l’étape, l’option, le contexte de la proposition, sa date mondiale, les identités de bord du destinataire et des voix proposées, et le progrès des réponses déjà exécutées. Le journal de l’échange reste une pièce réservée à son destinataire. Une consultation ou une réouverture ne crée aucun reçu. Une succession exige une transmission distincte selon le contrat de S3. [Témoin et droits par S3](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244652724)

La proposition utilise la version de sauvegarde `12` quand un point durable est présent et sa version interne `1`. L’import continue à lire les versions `10` et `11`. Une sauvegarde de dialogue peut aussi porter une activité spatiale. La carrière rétablit une attente sans relancer le départ, l’envoi ou les effets déjà exécutés. Une réponse explicite peut ensuite conduire aux suites historiques existantes. Les autres scènes gardent leur fonctionnement et leur garde-fou de sauvegarde pendant le fil.

## Changement de contexte

La préparation distingue la validité structurelle du fichier de la possibilité de répondre à l’échange courant. Une incapacité temporaire suspend l’accès à la réponse pendant que le monde avance. La relève, le remplacement de l’étape ou la perte d’une identité établie rendent l’ancienne réponse indisponible. Lorsque la mission est encore en cours, le point est conservé avec ses réponses. Si la mission est remplacée, une nouvelle occurrence ne reçoit pas le point de l’ancienne. Les reçus déjà enregistrés gardent leur adresse. Les critères narratifs de caducité définitive, de prolongation ou d’une nouvelle proposition sont soumis à S7. L’adaptateur ne produit aucun de ces actes à partir d’un simple rechargement. [Validation demandée à S7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244838523)

## Recette

`QT_QPA_PLATFORM=offscreen python -m unittest -v tests.test_pourparlers_durables` exerce le chargement dans un nouvel interpréteur Python, avec contexte intact, étape remplacée et succession. Il contrôle la date, cinq secondes jouées sans réponse automatique, le déplacement d’un leurre, le départ unique et la conservation du reçu chez son destinataire. Il vérifie aussi la reprise de réponse après incapacité, le lancement d’une rencontre pendant l’attente, la compatibilité des sauvegardes et la suite exécutée après une rupture explicite.

S3 prépare la contre-épreuve Chromium et S4 celle de la vacance et de la succession. [Recette S3 du témoin](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244687649) · [Recette S4 du témoin](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8244686235)
