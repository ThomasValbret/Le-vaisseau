# Effectifs et justice à bord

Code : `chantier/effectifs.py`. Essais : `tests/test_effectifs.py`. Tout se fait dans la page (onglets Commandement et Recruter, dossier de chacun) ou par commandes.

**Règle générale : aucune façon d'écarter quelqu'un n'est gratuite.** Le capitaine nomme et tranche. Il ne gère pas le détail.

## 1. L'effectif, sous un drapeau

Vaut à l'ONU, au service d'un camp, et sous le masque de l'ONU. Un corsaire déclaré, un pirate ou un vaisseau libre n'a ni plancher ni plafond, sauf ce que son vaisseau demande.

| | Règle | Conséquence |
|---|---|---|
| **Minimum** | 7 personnes, ou davantage si le vaisseau en demande plus | il se voit : on ne part pas, et chaque arrivée en sous-effectif coûte de l'influence |
| **Maximum** | l'effectif payé à ce grade | il se cache : on peut partir, mais chaque escale peut être un contrôle |

- `completer` : le port désigne d'office ceux qui manquent. Ils sont peu qualifiés et ne vous aiment pas.
- `derogation N` : 2 crédits relationnels par personne, pour un an.
- Le risque d'un contrôle monte avec le nombre d'hommes en trop, dans un port de votre drapeau et si des mécontents parlent. Un bon intendant le réduit. La Ceinture ne compte personne.
- Pris, on est sanctionné et retenu à quai jusqu'à une dérogation, un renvoi ou `delester` : le port débarque les derniers montés.

## 2. Ceux qui s'en vont

Chacun a signé pour un temps. Quatre mois avant la fin, il signe pour trois ans de plus, ou annonce son départ. La confiance, le caractère et le poste décident. **Un officier breveté laissé sans poste part plus volontiers.** À partir de 55 ans, on se retire.

- Le départ a lieu au port, jamais en route.
- `retenir NOM prime` : six mois de paie, refusés par qui ne vous fait plus confiance.
- `retenir NOM ordre` : un an de plus, contre 3 crédits relationnels et beaucoup de confiance.
- Un départ coïncide souvent avec une arrivée, dans ce port ou dans un autre.

## 3. Les rendez-vous

Un candidat attend à un endroit, pendant quelques jours. On ne sait qui il est qu'en y allant. **Passé la date, il a signé ailleurs**, et cela coûte un crédit relationnel. Seul un officier des transmissions vous le rappelle.

`demander SPECIALITE` : 3 crédits relationnels pour qu'on vous cherche quelqu'un, meilleur que la moyenne. Deux recherches à la fois au plus.

## 4. Se séparer de quelqu'un

| Voie | Prix | Danger |
|---|---|---|
| **Renvoyer** (`renvoyer`) | peu d'influence, une indemnité | sans motif grave, tout le bord vous en veut |
| **Faire muter** (`muter`) | bien plus d'influence | personne ne vous en veut, mais des témoins savent ; si cela se sait, c'est pire qu'un renvoi |
| **Tribunal militaire** (`poursuivre`, puis `audience`) | 1 crédit relationnel, et votre présence | acquittement, ou accusé qui raconte vos propres fautes |
| **Loi du bord** (`loi NOM fers`, `abandon` ou `mort`) | rien | la peur, les amis de la victime, et une faute grave sous un drapeau |

**Le tribunal** exige une faute grave (ivresse, bagarre, vol, mutinerie) et siège au port du drapeau, du 15e au 240e jour. La faute, les preuves et votre crédit pèsent contre l'accusé ; ses amis à bord et ses appuis le protègent. Ne pas venir classe l'affaire et abîme la discipline.

**La loi du bord** se rend seul ou par un vote (`vote` à la fin). Le vote partage la responsabilité, mais il vous lie : si le bord refuse, l'affaire est close. Hors des drapeaux, elle est le seul recours et n'est pas une faute. Sans motif, c'est de la tyrannie.

## 5. La discipline

De 0 à 100, elle change maintenant la fréquence des écarts de conduite : une fois et demie plus à 0, deux fois moins à 100. Les peines justes, les condamnations et la peur la font monter. Les fautes laissées passer, les peines injustes et les acquittements la font baisser. Elle ne remplace pas la confiance : un bord terrorisé obéit, et peut quand même se soulever.

Après une mutinerie matée, ceux qui ont suivi restent à bord. On peut les punir, les poursuivre ou laisser passer.

## 6. Limites actuelles

- L'audience se règle en une fois, sans plaidoirie à jouer.
- Aucun évènement ne suit encore les gens abandonnés ou condamnés.
- L'équité, l'envie, le vol réel et l'intendance sont traités à part.
- Ces écrans sont dans la page 2D, pas dans la vue Qt.
