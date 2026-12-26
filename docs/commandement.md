# Le commandement : pavillons, révoltes et succession

La partie suit le vaisseau et son équipage, pas une seule personne. On peut changer de camp, perdre le commandement ou mourir : elle continue.

## 1. Pour qui l'on navigue

| Pavillon | Paies | Budget | Vivres et ergols | Revenus |
|---|---|---|---|---|
| **ONU** | payées, dans la limite du grade | entier, plus une refonte à chaque promotion | fournis | indemnités |
| **Au service d'un camp** | à moitié | à moitié | fournis | indemnités une fois et demie plus élevées |
| **Corsaire** | à votre charge | aucun | à votre charge | butins, dont 20 % pour le camp |
| **Pirate** | à votre charge | aucun | à votre charge, pièces 40 % plus chères | butins |

Un butin se partage : 30 % vont à l'équipage. Hors de l'ONU, une cale plus grande s'achète avec `agrandir`. Un port que vous avez trop lésé se ferme. La Ceinture ne refuse personne.

## 2. Comment on quitte l'ONU

On ne change pas de camp dans un menu. Il faut l'une de ces deux raisons.

**Le renvoi.** À -5 crédits relationnels, l'ONU avertit. À -15, deux officiers montent à bord. Vous pouvez rendre le commandement et jouer votre successeur, ou refuser et partir avec le vaisseau.

**La mutinerie.** Elle naît de ce que la partie a retenu :

- des paies en retard ;
- des choix qui ont blessé quelqu'un, ou des morts sous vos ordres ;
- un tort fait au pays d'où viennent certains membres du bord ;
- les liens : un mécontent entraîne ses proches.

Il faut un quart de l'équipage, et au moins trois personnes. Le meneur lit vos torts, puis demande ce qui lui ressemble : servir son pays, prendre une lettre de course, ou ne plus servir personne si les paies manquent. On peut payer, céder, rendre le commandement ou résister. Résister réussit plus souvent si les autres vous font confiance.

**La révolte en route.** Un long trajet peut aussi soulever le bord. Personne ne prend la passerelle sans que vous ayez été prévenu :

1. **L'alerte.** Quand ils sont assez nombreux, le second demande à vous parler. S'il est avec eux, un autre le fait, ou un mot sans signature. Il dit ce qui revient (faim, eau, sommeil, paies, travaux à l'abandon) et ne nomme personne.
2. **Le sursis.** Vous avez 25 jours, et un dernier rappel 7 jours avant la fin. Écouter le bord rend de la confiance, de moins en moins à chaque fois. Répartir les quarts, travailler soi-même, donner du repos, restreindre l'eau ou payer change ce que l'on endure. Si le mal baisse de 30 %, on attend de voir, et le compte s'arrête.
3. **La révolte.** Sinon la passerelle se ferme en plein vol, avec les mêmes choix que plus haut. Une passerelle gardée depuis l'alerte aide à résister. Le trajet reprend ensuite, sous votre commandement ou sous celui d'un autre.

**À l'arrivée**, l'équipage raconte son voyage. S'il est prêt à se soulever, une part de l'indemnité est retenue, jusqu'à la moitié, et la mission ne compte pas comme une action d'éclat.

Le seuil et les délais sont en tête de `chantier/allegeance.py` : `MECONTENT`, `ENTRAINE`, `BANDE`, `PART`, `SURSIS`, `RAPPEL`, `ESPOIR`, `PATIENCE`, `ECOUTE`, `RETENUE` et `REPIT`.

**Revenir.** Après dix crédits relationnels regagnés, `rallier onu` est possible dans un port. Les autres camps se rallient chez eux.

## 3. Quand le capitaine disparaît

Le capitaine peut mourir d'une brèche, d'une mutinerie, d'un combat ou de vieillesse. Le second prend sa place ; à défaut, le plus gradé, puis le plus compétent. **Vous jouez cette personne.**

- Elle garde son nom, son âge, ses économies et ses liens.
- Chacun lui fait plus ou moins confiance selon ce qu'ils ont vécu ensemble.
- Le grade du vaisseau reste, mais l'avancement dans ce grade repart de zéro.
- Les crédits relationnels baissent de 40 %.

L'équipage prend sa retraite à 67 ans au plus tard, souvent plus tôt : voir [Effectifs et justice](effectifs_et_justice.md). Si plus personne n'est à bord, à quai, et seulement si l'on peut monter à bord, le port envoie quelqu'un, et vous recrutez. En vol, ou si le vaisseau n'a plus d'air, aucun capitaine n'apparaît.

## 4. Commandes

`capitaine`, `camp`, `rallier`, `verser` et `agrandir`.

## 5. Limites actuelles

- Les prises et les poursuites se règlent par des choix. Elles n'ouvrent pas encore le mode Combat.
- Une dette envers les ports se rembourse sur les recettes, mais personne ne vient encore la réclamer.
- Un remplaçant dans une mission écrite garde les phrases prévues pour la personne d'origine.
- Le monde retient le changement de camp, mais n'envoie pas encore de flotte.
