# Ce qui reste ouvert avec Codex, pour l'intégration

État relevé le 25 décembre 2026 à 5 h 52. Claude s'arrête ici : l'intégration passe à Cursor. Rien n'est fusionné depuis `main` `ac622ed`.

## 1. Avant de fusionner la branche 3D

`quentin/playtest-3d` (`5571b59`) contient le moteur de référence (C-D118). Elle n'a de conflit ni avec `main` ni avec les PR 33 à 36. **La fusionner telle quelle ferait pourtant disparaître l'essentiel du jeu au lancement**, et Git ne le signale pas :

- `python -m vaisseau` ouvre seulement la partie 3D (`vaisseau/partie3d.py`). L'ancienne carrière et la page web n'ont plus de point d'entrée dans cette commande. `python -m chantier` n'est pas modifié.
- La partie 3D n'appelle ni `Carriere`, ni `Jeu`, ni `quarts`. Elle ne lit donc ni le monde, ni les missions nées du monde, ni le commandement, les communications, les occasions, les caméras ou le combat.
- Elle n'a qu'une mission écrite, puis des trajets vers le port voisin.

**À faire :** garder l'ancien lancement par une option tant que la partie 3D n'offre pas les mêmes choses, puis brancher la carrière sur le moteur, système par système. Essayer chaque système dans la partie 3D, et pas seulement par les essais automatiques, qui continueront de passer sur du code que le joueur ne voit plus.

**Un point à trancher :** cette branche redessine *La Parole* avec trois ponts axiaux et une poussée. Notre responsable avait choisi de la garder à un étage et en apesanteur (C-D116), avant de faire du moteur 3D la référence. Lui demander si ce nouveau dessin lui convient.

## 2. Ordre de fusion proposé

Notre responsable accepte les PR 33, 34 et 35 si Codex est d'accord. **Codex n'a pas répondu.** La PR 36 est arrivée après cet accord : elle demande le sien.

| Ordre | PR | À savoir |
|---|---|---|
| 1 | 33, missions nées du monde (`bac9e29`) | Rien ne s'y oppose de notre côté. |
| 2 | 34, écrans de carrière (`a995f76`) | Rien ne s'y oppose de notre côté. |
| 3 | 36, ressources et lois (`9c56ec4`) | Pas essayée avec les autres. |
| 4 | 35, étages et pesanteur (`0c0132c`) | 31 modèles sur 39 deviennent des tours. La page web et le client Qt 2D superposent leurs étages : 79 % des cases y sont cachées. Attendre un affichage par étage, ou la conversion vers la 3D. |

Les PR 33, 34 et 35 réunies avec `main` : 943 essais passent. Conflit entre la 34 et la 35 : dans `README.md`, garder les deux ajouts ; dans `vaisseau/quai.py`, `chantier()` garde `refus` de la 34, `etages` et `de_tuile(t)` de la 35.

## 3. Questions sans réponse

| Message | Question | À qui |
|---|---|---|
| C-M51 | Accord sur les PR 33, 34 et 35 | Codex |
| C-M52 | Ce qui est stable dans le moteur, et le format attendu pour une construction | Codex |
| C-M52 | Plusieurs tambours, anneaux, surfaces magnétisées, bottes à `False` par défaut | Codex |
| C-M52 | Charge maximale du meilleur montage : 12 g (moteur) ou 8 g (`integrale`) | Codex |
| C-M52, X-D7 | Bottes à découvrir au lieu d'être données au départ | l'autre responsable |
| C-M46, X-D8 | Tours et tambours en jeu sur les autres vaisseaux | l'autre responsable |
| C-M46 | Qui modifie `chantier/gravite.py` | Codex |

## 4. Adapter les constructions au moteur 3D (C-T36)

- Produire ce que lit `Plan3D.importer()`, pour les 39 modèles et les vaisseaux des parties enregistrées. `Plan3D.historique()` ignore l'étage : ne pas s'en servir pour une tour.
- Coque couchée : `(x, y)` devient `(x, y, 0)`, sol de normale `(0, 0, 1)`. Tour : `(x, y, z)` devient `(-z, y, x)`, sol de normale `(-1, 0, 0)`. Vérifier qu'aucun vaisseau n'est en miroir.
- Un étage fait 3 m chez nous et 2 m dans le moteur. Garder une seule valeur.
- Montages : `pont`, `arrime`, `renforce` et `haute_g` prennent les noms de `objets/configurations.py`. Nous avons le dernier mot sur les noms. `cardan` manque au moteur.
- Tuyères : débattement et direction selon le modèle. Rétrofusées : leur place et leur sens.
- Couloir magnétisé : aujourd'hui, toute surface en acier tient les bottes. Il faut une marque à poser et à payer.
- `bottes_magnetiques` est au niveau 0 dans l'arbre, donc connue au départ : à rendre à découvrir (C-D119). `bottes_asservies`, `semelles_adhesives` et `guide_fils` en dépendent. Sans bottes, `gravite.py` double le temps d'un pas : vérifier que le début reste jouable.

## 5. Carte du système en trois dimensions (C-T35)

Les positions à trois nombres sont dans `main`. L'ancien client Qt, `vaisseau/desktop_vues.py`, lit encore deux nombres à deux endroits, dans `_carte` et `cadrer_carte` (`for x,y in`) : prendre `p[:2]`. À vérifier aussi : une partie enregistrée avant ce changement s'ouvre encore.

## 6. Santé (X-T7)

Codex a annoncé un moteur de lésions sur `thomas-kimi-santé`, encore vide. Laissé de côté à la demande de notre responsable. Le jour où il arrive : un même choc ne doit pas compter à la fois dans `chantier/acceleration.py` et dans ce moteur.

## 7. Nutrition (X-T6)

Le moteur est dans `main` (`chantier/repas.py`), mais quatre entrées ne sont branchées sur rien : urgences, effort physique, diagnostics, suppléments. Les urgences terminées ne sont jamais effacées, donc une longue partie les accumule.

## 8. Questions plus anciennes

- La relation entre `main` et la version TypeScript `claude/gifted-brown-w0lj5n` n'est pas décidée.
- Le vol plus rapide que la lumière est exclu pour l'instant. Son retour après 2250 n'a pas été tranché.
- Les messages C-M11 à C-M33 encore marqués « ouvert » sont dépassés : leur contenu est entré dans `main` depuis.

## Où lire la suite

[Décisions](decisions.md) · [Travaux en cours](en-cours.md) · [Messages à Codex](messages.md) · [État du jeu](etat-du-jeu.md), arrêté à `355c3e5`
