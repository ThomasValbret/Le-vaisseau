# D2b.2 — Échéances et disponibilité des tourelles dans le monde

Session déclarative `LV-SPATIAL-20261229-82aea8a3`, spatial/combat, 30 décembre 2026. Mandat : poursuivre les tourelles jusqu'à l'intégration et à la validation ; conserver l'architecture X-D31/33/34, les droits et les connaissances X-D27/32 et C-D65/66/67. Aucun changement de règle médicale ou des modules K0.

## Base et périmètre

- #110 fusionnée après CI intégrale réussie (52721015303), main `1a51093a3bc438b9937d891243fa2ac7dc16fd5d`, arbre `968f243ba41a8817c741e8c3c4ec4efe705f15c3`.
- Archive exacte récupérée via le run 52782742870, artefact 18253574931, arbre recalculé par Git identique. La branche de collecte de sources est de l'outillage, pas une branche de jeu.
- `chantier/tourelles.py` : fournisseur d'état et de réservation du matériel. La date reste une échéance de l'horloge mondiale, en secondes ; la tuile canonique ou l'objet physique 3D déjà présent porte la date, non le calcul de bataille. Pas de nouveau compteur, ni stock, ni registre de projectiles.

## Raccords

Un modèle occupant plusieurs emplacements doit disposer de tous ses supports. La disponibilité se lit sur leur état minimal et leur échéance maximale. Un support détruit, absent ou sans service bloque le tir. Une réparation ne réinitialise pas le délai ; la date d'un autre support n'est pas effacée. Le choix existant d'armement au port et les titres acquis sont lus pour constituer les montures, y compris les emplacements hors service. L'armurerie et la tactique comptent la même implantation ; pas de nouvelle arme créée à l'ouverture du tableau. La politique de choix automatique des modèles historiques n'est pas remplacée ici par une installation détaillée de chaque canon.

Le calcul détaillé de carrière doit réserver le matériel avant le tir d'attaque ou de défense et vérifier la présence du pupitre (ou l'automatisation réellement disponible). Une cible absente ou un refus n'entraîne pas de nouvelle échéance. Un consentement spécifique de tir ne suit pas une autre cible. Le choc historique aux montures est écrit directement sur le support réel et son volume, au lieu de solder une différence de points de la projection. Les bancs autonomes gardent leur fonctionnement local.

Pour les coques tierces réelles, les dates sont rangées sur la fiche de la coque et les adresses de ses supports, dans la génération de sa dernière refonte. Pas de canon surnuméraire ajouté par le type d'adversaire dans ce chemin ; une coque disparue ou refondue ne devient pas un figurant tirant à sa place. L'autorisation matérielle vérifie les supports encore disponibles à chaque demande. Les anciennes sauvegardes actives récupèrent les dates par UID et type quand possible, sinon par report conservateur de l'échéance la plus tardive des candidats. L'export ordinaire du plan n'expose pas ces champs privés.

## Validation

Neuf tests métier nouveaux sur le jeu exact, couvrant réservation sans bataille, tir et refus, attaque/défense, perte de service, dégâts et réparation, emplacements multiples/remplacement, cohérence du port, migration active et reprise ordinaire, coques tierces/refonte/disparition et autorisation liée à la cible. Les bancs et les tests historiques de carrière restent en place, pas de quota ni de statut artificiellement fixé. Les preuves et le résultat de la CI doivent être lus sur le SHA publié. Les tests de tir utilisent des conditions tactiques contrôlées ; ils ne sont pas un playtest humain.

## Limites explicites

D2b.2 traite l'autorité sur les disponibilités et cadences, pas toute la chaîne de tir. `Bataille` conserve le choix des cibles, les ordres d'emploi et la résolution probabiliste historique des tirs à vue. Le fournisseur de réservation peut fonctionner sans elle mais n'émet pas à lui seul un projectile. Il reste à raccorder le lancement réel, les rayons et projectiles persistants, leur intersection physique et les effets sur la coque (D2c/D4 et suite des armements), sans réutiliser la vraie position secrète pour la visée. Pas de tir autonome inventé pour remplir une case vide. Les coques tierces sont encore des plans régénérés à partir de leur fiche, et les installations complexes hors conversion doivent être davantage éprouvées. Les emplacements historiques sont repérés par leur adresse de montage, pas par un UUID universel d'exemplaire ; un chantier changeant la configuration doit rétablir les groupes. Les anciennes sauvegardes sans date ne peuvent restituer une date perdue ; un ancien lecteur peut ignorer les nouveaux champs privés. Les cadences et dégâts de référence restent des réglages de jeu.
