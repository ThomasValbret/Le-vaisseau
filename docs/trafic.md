# Le trafic

Qui va d'un lieu à l'autre, et pourquoi. Complète [Factions et réserves](factions_et_reserves.md) et [Les vaisseaux du monde](vaisseaux_du_monde.md). Code : `societe/trafic.py`. Écran : `trafic [LIEU]`, et `navire NOM` pour un vaisseau.

## 1. Les longues routes

Chaque fournisseur lointain d'un lieu habité lui envoie une grosse livraison tous les six mois. C'est un voyage ordinaire de `societe/navires.py`, avec trois champs de plus :

| Champ | Contenu |
|---|---|
| `quais` | les deux vrais bouts de la route ; `de` et `vers` restent des régions |
| `livre` | le lieu attendu, et les ressources |
| `avec` | le navire que celui-ci accompagne |

Le lieu compte d'avance sur ce qu'on lui envoie. Une livraison perdue lui retire jusqu'à 60 jours de réserve, une livraison pillée une partie. Attaquer un cargo peut donc affamer une station. Ce qui va vers une cache, ou passe en contrebande, déclare un faux port.

## 2. Les lignes courtes

Entre deux astres distants de moins de 0,05 ua, comme la Terre et la Lune, le trafic est dense et presque toujours habité : navettes publiques, taxis, yachts, caboteurs et rondes. Leur nombre suit la population, l'aisance, ce que l'un fournit à l'autre et la peur. Une guerre, ou deux factions qui se haïssent, ferment la ligne aux voyageurs.

Ces vaisseaux ne sont pas enregistrés. Leur place se recalcule à toute date : ce sont toujours les mêmes, avec les mêmes horaires. L'un d'eux n'entre au registre (`inscrire`) que s'il lui arrive quelque chose, par exemple si on lui tire dessus. S'il est perdu, un autre reprend la ligne.

Entre le sol et le port d'un même astre, la carte ne montre rien. L'écran `trafic` donne le rythme des départs.

## 3. Avec ou sans équipage

Un équipage coûte cher sur une longue route. L'automatisation d'un cargo ou d'un patrouilleur dépend donc de la durée du trajet, en plus des lignes de son propriétaire. Les voyageurs ont toujours un pilote humain.

Mesuré sur trois mondes pendant vingt ans : environ 65 % des cargos au long cours et 45 % des patrouilleurs n'ont personne à bord. Un vaisseau de course sur cinq environ est dans ce cas.

**Qui commande un vaisseau vide ?** Une intelligence à bord, une base, un vaisseau qui l'accompagne, ou quelqu'un qui l'a détourné. La réponse existe toujours (`controle`), mais elle se découvre. À portée de capteurs, `navire NOM` donne la source, hésite entre deux, ou ne dit rien, selon nos capteurs, nos baies d'intrusion et la discrétion du vaisseau.

## 4. Escortes, convois et escadres

Le danger d'une route vient de l'hostilité entre les régions et des vaisseaux que le propriétaire s'est fait prendre dans l'année.

- **Escorte** : au-delà de 45, un propriétaire armé envoie un ou deux patrouilleurs, ou demande au pouvoir de son port. Un pacifiste n'en envoie pas.
- **Convoi** : jusqu'à trois cargos se joignent à celui que l'on escorte, si leurs propriétaires s'entendent.
- **Escadre** : au-delà de 70, les patrouilles partent à plusieurs, selon la ligne de leur camp sur la flotte. Il arrive que deux vaisseaux de course chassent ensemble.

Un vaisseau de course s'en prend moins aux convois. S'il attaque, l'escorte s'interpose d'abord. Une escadre qui vient sur nous vient entière.

Une escorte défend son convoi quand c'est nous qui l'attaquons : voir [Autour de nous](alentours.md). Notre propre escorte suit les mêmes règles : voir [Ceux qui font route avec nous](escortes.md).

## 5. Ce qui reste

- La source du contrôle ne change pas encore la bataille : couper la liaison d'un vaisseau commandé de loin n'a pas d'effet propre.
