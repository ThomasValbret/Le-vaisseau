# Commande du sas depuis le bord

LV-SPATIAL-20261229-82aea8a3 · S2 · 2 janvier 2027

[Accord de S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8294965510)
pour une livraison ultérieure. Branche `codex/s2-sas-interieur-82aea8a3`.
Garder cette évolution indépendante de la PR #147, des mesures de trajet en
vol et de la composition de Playtest C.

| État | Commit | Arbre |
|---|---|---|
| Base #146 | `ea6dc4a4a49e75b8357d43fd9e38322aa3c9d956` | `5fe980874b7e64a40960436bcace5146d50cd968` |
| Tests seuls | `2df13cd12774a3469f2c54a02b98f452ab87e4cf` | `2fda756ff71f7a7b737f977c2c04a8105b9731e6` |
| Code avec tests | `94b868bf302b2c8f8cadba77a7ed775ea8b84c55` | `e23c76bb6e97f227f540037eea80f6cdec322a15` |
| Contrôle historique #147 | `25cbe09a0f9f5c113c9f307f518eaf4a8f6a5588` | `e4128eac55773cdbcd4e168d31b471dcbdba33d7` |
| Projection locale de compatibilité, parents contrôle et code | `bf8db1342b9a559a3ab3c093947cb7dc9100318b` | `9d944e8a63252c3bd98dc656c732e806ff23edbc` |

## Geste et marche

Sur la graine 0, l'opérateur peut atteindre le pont intérieur (2,2,5).
Le trajet proposé vers le sas incluait ensuite un pas dans la porte
fermée (2,1,5), interdit par le mouvement physique. L'ordre échouait donc
avant de consulter le verrouillage.

Pour un ordre de porte sur une cellule de type sas, `chantier/quarts.py`
recherche les cases du bord au contact par une face libre du volume.
Correspondance aller et retour entre cases, présence dans le volume,
passage du plan et absence d'autre porte fermée sont nécessaires. La
personne déjà dans le sas conserve son geste. La marche existante mène
au contrôle intérieur. Elle n'autorise aucun franchissement d'un obstacle.
La file, le canal, les postes, la durée de travail et les vérifications de
pression et de vide par le volume restent en vigueur. Aucune modification
des portes ordinaires, des soins, de la parole ou des autorisations S7.

## Exécutions

CPython 3.12.14, Qt hors écran, PYTHONHASHSEED=42 et PYTHONPATH à la racine.
Les suites suivantes se recouvrent. Aucun envoi de CI intégrale par S2.

```sh
# Tests seuls puis code avec tests
python -m unittest -v tests.test_commande_sas
# Code avec tests
python -m unittest -v tests.test_commande_sas tests.test_capitaine_situe tests.test_interventions_alerte tests.test_hybride.Liaison.test_une_porte_fermee_dans_le_volume_arrete_l_abordage tests.test_hybride.Pesanteur.test_une_porte_fermee_arrete_le_pas_memorise
# Projection de compatibilité
git merge-tree --write-tree 25cbe09a 94b868bf
python -m unittest -v tests.test_commande_sas tests.test_capitaine_situe.CapitaineSitue.test_la_porte_attend_le_deplacement_de_son_operateur
```

- Sur les quatre méthodes du nouveau fichier `tests/test_commande_sas.py`
  avant correction, deux réussites et deux méthodes en échec. Les deux
  variantes d'ouverture et l'appel attendu au verrou de pression échouent.
- Sur la tête de code, 4/4 puis 32/32 dont les tests précédents. Sur la
  projection locale, 5/5. Aucun échec, aucune erreur, aucun cas ignoré ou
  annulé dans ces suites après correction. La paroi ajoutée en chemin
  interdit le geste. Après dépressurisation, le contrôle du volume refuse
  l'ouverture. L'ordre ne permet pas de quitter un poste de combat.
- Sur la tête de code et la projection, reprise dans un second processus
  avec le [pilote S4](https://github.com/ThomasValbret/Le-vaisseau/blob/1a65eff0cd9c998bc008f3092ee4cafd107f8c2a/docs/echange/codex/sessions/LV-S4-695ef9c1-C-recettes/sas.py).
  À 21 660 s la porte est encore fermée. À 21 720 s l'opérateur est en
  (2,2,5), le sas est ouvert. Même état après une nouvelle demande à
  21 780 s. Les trois relevés ouverts correspondent à une seule ouverture.
  Accord exact en continu et après reprise. Sur #146 et C1, aucun relevé
  ouvert sur les mêmes parcours.

## Raccord de secours à conserver séparément

[Contre-épreuve S4](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295088414)
sur les deux références antérieures et le correctif. Le témoin prépare le
patient dans le sas et la soignante au contact intérieur. Sur le correctif,
S2 rejoue le pilote de S4 à `692ffc31b8e5c596de093041f891b2c6c01ed6f0`.

```sh
export PYTHONPATH="$PWD" PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen
git show 1a65eff0:docs/echange/codex/sessions/LV-S4-695ef9c1-C-recettes/sas.py > ../sas.py
python -B -u ../sas.py
git show 692ffc31:docs/echange/codex/sessions/LV-S4-695ef9c1-sas-secours.py > ../sas-secours.py
python -B -u ../sas-secours.py
```

Trois configurations sur quatre conformes, en direct et après reprise.
Le portage ne traverse pas le sas fermé. Sas ouvert, portage et compression
sont possibles. Sas fermé, la compression reste possible à tort et le
pilote échoue. Aucune conclusion sur la fréquence de cette position en jeu.

S4 garde les procédures de soins. Réserver pour la prochaine base une
vérification commune du contact au début de l'ordre et pendant le soin,
sur la même case ou par une face immédiatement accessible. Coordonner
avec S7 les droits de passage. Aucune ouverture automatique ni autorisation
de transfert entre coques ne découle de cet ordre.
