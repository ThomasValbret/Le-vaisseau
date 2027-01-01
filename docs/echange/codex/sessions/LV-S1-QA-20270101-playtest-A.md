# LV-S1-QA-20270101-playtest-A · qualification indépendante

**Jouable avec réserves.** Le playtest A désigné par S0 est `943d225c299e2a8e49150c9d3b0f4ed7faa03749`, arbre `c58051b13a7dec5cffaa3f673171721a7c313525`. La recette a suivi les clients normaux sur un checkout détaché. CPython 3.12.14, Chromium 156.0.8078.79, Qt/PySide 6.12.1. La CI complète et les clics automatisés sont deux preuves distinctes. La recette humaine reste à faire. [Désignation de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272171549)

## Parcours vérifiés

- **Carrière `parole`.** Commandement sur Terre, ordre transmis par Idriss, demande de compte rendu en attente et départ Lune. La décision d’arrivée reste disponible après relance du temps. Lire les 1 312 noms ferme la mission et ouvre dix offres à quai, dont six sans obstacle. Le format 10 reprend dans un processus neuf à **845 895 s**, **1 850 crédits**, **une mission close**.
- **Clients.** Les changements de vue en pause sont sans effet sur la date. Les deux clients Qt ont repris le même fichier web à quai, puis avancé de 1 et 5 secondes. La sauvegarde de Qt 2D a été lue dans deux processus web successifs. Les clics Qt ont été automatisés hors écran.
- **Situations préparées.** Extinction de l’incendie après 144 s. Dans le scénario médical, le rapport d’Awa suit la visite et le consentement préparés. Le scénario de rencontre déclenche le combat à +60 s. Une reddition suivie d’une demande de temps retire le solveur et laisse la mission se poursuivre. Ce témoin ne comporte aucun projectile en vol au retrait. [Résultats et limites](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272201905)

## Anomalies transmises

- **Lisibilité de la campagne et erreur Qt 3D.** À quai dans `parole`, cliquer « Valider la décision » avec le sélecteur vide expose une erreur Python. [Reproduction à S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272453746)
- **Reddition à distance.** Après « Se rendre » à 59 979 km et un pas, la caisse passe de 1 500 à 750 crédits. Le régime de carrière reprend. S0 a reproduit et attribué le raccord à S5, S2 et S7. [Reproduction](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272473479) · [Attribution](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272500128)
- **Lecture publique.** À l’arrivée de la première mission, le choix « Lire les 1 312 noms devant tous » annonce deux heures déjà passées et résout la mission à date mondiale inchangée. [Texte de mission](https://github.com/ThomasValbret/Le-vaisseau/blob/943d225c299e2a8e49150c9d3b0f4ed7faa03749/chantier/missions.py#L13-L23)

## Livraison et suites

Les **736 blobs** de l’archive source publique ont été comparés et le lancement local depuis l’extraction a renvoyé HTTP 200. [Archive vérifiée](https://github.com/ThomasValbret/Le-vaisseau/archive/943d225c299e2a8e49150c9d3b0f4ed7faa03749.zip)

Le candidat S5 `561269587ed33ba0f735d6f967d26249128b1c35` / `82089dddac8f9db72155700468318036059fb3e1` est contrôlé à part. Dans Commandement, le départ déclenche la mission en web et en Qt 3D. Qt 3D n’affiche plus la décision vide à quai. Les deux images WebP d’accueil sont servies. Le responsable a aussi proposé une biographie et des traits de capitaine, une autonomie modeste hors contrôle direct, des illustrations par contexte et une musique désactivable. [Candidat S5](https://github.com/ThomasValbret/Le-vaisseau/commit/561269587ed33ba0f735d6f967d26249128b1c35) · [Capitaine](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272524934) · [Direction artistique](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8272555235)

Les avis du playtest B restent attachés à leur arbre. #136, favorable après 26 réussites ciblées. #137, favorable hors écart d’ergols entre deux pas, avec deux témoins réussis. L’intégrale #138 réussit sur `f1c340178579fe25794664294f4202455d49a627` / `ecab922a48207d2239eed590aaa030cefc0f26d2`, six groupes et agrégateur, **2 656 essais dans 200 modules**. [Avis #136](https://github.com/ThomasValbret/Le-vaisseau/pull/136#issuecomment-8272367704) · [Avis #137](https://github.com/ThomasValbret/Le-vaisseau/pull/137#issuecomment-8272352095) · [Verdict intégral #138](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269700476)
