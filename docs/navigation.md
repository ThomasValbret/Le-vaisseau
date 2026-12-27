# Tracer sa route, et ne pas suivre les ordres

Le commandant décide où l'on va et par où l'on passe. L'ordinateur dit ce que cela coûte, et si le vol est possible. Rien n'est interdit d'avance.

## 1. Qui établit la route

- **L'officier de navigation**, s'il y en a un et s'il est valide.
- **Sinon le commandant**, avec le meilleur pilote du bord et l'IA.
- **Sans pilote**, il reste le commandant et l'IA.

Tous calculent juste. Un bon officier reprend le calcul plus souvent, et trouve des routes un peu moins chères.

## 2. Les étapes

On ordonne jusqu'à quatre étapes, à quai comme en vol :

- **près d'un astre** : `route etape Terre 2500000 jours 4` ;
- **en un point quelconque** : `route etape 1.2 200 0.02`, soit la distance au Soleil en ua, l'angle sur la carte en degrés, et la hauteur au-dessus du plan. Sur la carte, on clique l'endroit, puis « Passer par ici ».

Sans durée, le vaisseau passe sans freiner. Avec une durée, il s'arrête. On ne reste pourtant pas immobile dans l'espace : à l'arrêt, le vaisseau accompagne la planète, ou tourne autour du Soleil comme le ferait un astre placé là.

`route` montre ensuite les routes possibles, pour chaque moteur du bord, au plus sobre et au plus vite : durée, ergols, date de passage à chaque étape. Quand aucune ne va, l'écran dit ce qui manque, par exemple « 650 t de gaz rares, la route la moins chère que l'on ait trouvée en demande environ 899 ». `route prendre N` choisit, et le pilote vole la route choisie.

Le calcul (`chantier/navigation.py`) suit de vraies orbites d'une étape à l'autre, vaisseau de plus en plus léger, attraction des planètes payée aux deux bouts. En vol, il part de l'endroit et de l'élan du moment, et de la poussée que les moteurs donnent vraiment : des réacteurs mal entretenus allongent la route.

Une route aux explosions nucléaires qui passe là où une loi les défend est marquée « PROSCRIT », avec les zones en cause : les deux ports, et chaque étape proche de la Terre, de la Lune ou de Mars. On peut la prendre quand même, et on le paie auprès de ceux qui ont voté la loi (`sillages`).

## 3. Ne pas suivre les ordres

`cap Mars` dit ce que coûterait d'aller à Mars plutôt qu'au port ordonné, et ce que chacun en pense. Demander ne coûte rien. `cap Mars confirmer` y va, au port comme en plein vol. `cap ordres` revient à l'ordre abandonné.

**Ce que pense le bord.** Presque personne ne veut devenir déserteur au milieu de l'espace. Au début, tout le monde s'y oppose. Chacun compte :

| Ce qui aide à vous suivre | Ce qui retient |
|---|---|
| la confiance en vous, et sa loyauté | être déjà en vol, sans pouvoir descendre |
| les missions faites ensemble | |
| des paies qui n'arrivent plus | |
| rentrer dans son pays, ou venir d'un pays que l'ONU fâche | |
| un ordre intenable : pas de route, ou pas assez de vivres | |
| avoir déjà déserté avec vous | |

**Ce que cela coûte.** Ceux qui s'y opposaient perdent confiance, tout de suite puis chaque mois. Quand ils sont assez nombreux, la [révolte](commandement.md) suit son cours habituel, avec une demande de plus : reprendre la route ordonnée. Céder ramène à l'ordre, et rend une partie de la confiance.

**Le terme.** L'ordre tient jusqu'à la date où l'on vous attendait, plus trente jours. Avant, on peut encore le reprendre, même depuis un autre port. Après, c'est une désertion connue, que l'ONU ou votre camp juge comme les [autres fautes](communications_et_fautes.md). Un trajet fait de son propre chef ne rapporte pas d'indemnité.

Un corsaire ou un pirate sans contrat n'a pas d'ordre : il va où il veut.

Les seuils sont en tête de `chantier/insoumission.py`.

## 4. Limites actuelles

- Une étape a une place, pas encore d'évènement : on y passe ou l'on y attend, sans rien y trouver.
- Les étapes se volent avec un seul moteur. Voiles, lanceurs restés au port et appoints ne savent pas les suivre.
- Tout près d'une planète, pendant une plongée, ou en route vers un détour, on ne peut pas changer de route.
- Le calcul cherche beaucoup de dates, pas toutes : une route un peu moins chère peut lui échapper.
