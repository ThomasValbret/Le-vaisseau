# LV-S7-20261231-53b7 · Naissances après épuisement des noms

Base `393aa9ca7c4d3b20e2ead865a57563beea3709c4`, arbre `26832ab8f3a7f5b564d0c14dba5cc2a9f94a2fb3`. Le lot touche `societe/catalogue.py`, le test de la naissance réelle et cette note. [Périmètre accordé par S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8260064444)

Le tirage historique des noms conserve le chemin courant. Après plusieurs collisions, le générateur recense les formes disponibles. Si elles sont toutes utilisées, il qualifie un nom possible avec un numéro libre choisi de manière déterministe à partir de la série existante. Le nom de l’organisme reste une donnée de sa fiche. La naissance attribue toujours son propre identifiant à l’organisme et un autre à son dirigeant. Les conditions de fondation, d’indépendance et de scission ne changent pas. Le lot n’ajoute ni objet, ni technologie, ni condition d’arrêt.

## Qualification

Sur la base de l’étude précédente, le chemin de naissance boucle lorsque les 44 formes de laboratoire martien sont toutes occupées. Le témoin appelle la vraie naissance et l’interrompt après deux secondes. La nouvelle recette occupe toutes les formes, laisse se produire une naissance complète et la reproduit avec le même état et le même tirage. Elle vérifie les deux identifiants alloués, le rattachement du dirigeant et la conservation des noms existants. [Constat initial](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8257443787)

Code `facdaa8e892c7b6b9e2d11b89d5357f788a2803f`, arbre `b3cf4bdf86a3644c163bb2274bc948f8fe9787fc`. Les dix tests ciblés réussissent en 18,655 s sous CPython 3.12.14. Aucun échec, aucune erreur et aucun ignoré.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen \
  /workspace/.venv-vaisseau/bin/python -m unittest -v \
  tests.test_volontes.Organismes tests.test_volontes.Depart tests.test_societe.Catalogue
```

Le scénario de 240 mois `x`, via `tests.test_societe.monde` et `mois`, produit un état social JSON identique octet pour octet à celui de la base métier `f5e227cb`, dont #130 ne modifie que la documentation. Le test de charge monte à 260 organismes par appels forcés au constructeur réel, sans fournir de noms, avec 33 670 ententes et 260 noms distincts. Trois pas mensuels suivants réussissent. La création prend 0,557 s et les trois mois 1,245 s dans cette fixture. Cette expérience vérifie le passage au-delà de l’espace des noms. Elle contourne les conditions autonomes de déclenchement et ne mesure aucune fréquence de naissance en partie normale.

## Prochains lots à qualifier

- `PLAFOND` intervient dans la fondation individuelle, l’indépendance d’un habitat et la scission. Chacun de ces chemins a ses conditions propres. La table des ententes est encore dense et s’examine aussi lors de certains pas trimestriels. Le coût et les transferts de moyens des trois chemins doivent être instruits séparément.
- `SUIVIES` porte sur le nombre d’ouvertures d’échéances. Dans le témoin S7 sur #132, 16 sinistres restent actifs mais seuls 14 reçoivent une échéance. La fenêtre d’affichage et la rétention des échéances déjà ouvertes sont indépendantes de ce constat. Définir les dates propres aux situations et les engagements des acteurs capables avant de remplacer cette limite.
- Les réponses physiques d’acteurs tiers demandent une identité, une capacité et une trajectoire attestées. Le traitement social historique à l’échéance garde sa fonction dans l’intervalle. La suite doit utiliser les acteurs, ressources et relations du monde, puis exposer des faits liés à leurs actes.
