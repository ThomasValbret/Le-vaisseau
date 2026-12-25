# Ce qui compte, et les missions qui en naissent

Version 1, 25 décembre 2026. Code : `societe/enjeux.py`, `societe/evenements.py`, `chantier/demandes.py`.

Une mission n'est plus tirée au hasard. Quelque chose va mal quelque part, cela occupe quelqu'un dans ce port, et ce quelqu'un cherche un vaisseau.

## 1. Les sujets de l'heure

`enjeux` montre ce dont on parle, région par région : la guerre, ce que l'on peut croire, ceux qui ne sont pas libres, la colère, ce qui manque, ceux qui souffrent, qui gouverne, l'argent, ce que l'on découvre, ce que l'on bâtit. Chaque sujet a une force. Elle monte tant que des évènements la nourrissent, puis on oublie.

Quatre situations se lisent maintenant dans l'état du monde, sans attendre un fait :

- deux factions qui s'arment, dès que l'hostilité passe 48 ;
- deux récits du même fait, crus chacun par au moins trois organismes ;
- une station où des gens n'ont pas le droit de partir ;
- un réseau devenu assez fort pour prendre des cargos.

## 2. Qui s'en soucie

Le métier et les valeurs d'un organisme lui donnent ses soucis. Un média s'inquiète de la vérité, une banque de l'argent, une organisation libertaire des prisonniers. Il paie donc aussi pour des affaires qui se passent loin de chez lui.

## 3. Les échéances

Les quatorze situations les plus graves ont une date. Passé ce mois :

- soit un autre vaisseau s'en est chargé, 38 fois sur cent ;
- soit personne n'est venu, la situation empire, et l'on s'en souvient.

Un vaisseau déjà en route garde le droit d'arriver.

## 4. La mission

| Dans l'offre | D'où cela vient |
|---|---|
| le travail | ce que l'on demande (livrer, évacuer, négocier...) et le genre d'évènement |
| la raison | la phrase de l'évènement |
| le client | l'organisme du port le plus concerné |
| la destination | là où cela se passe ; si c'est ici, le port d'où viendra la solution |
| l'échéance | celle de la situation |

L'issue retourne au monde : le stock remonte, l'hostilité baisse, la vérité se sait, ou l'inverse.

Restent fixes les missions écrites, la première et celle de L'Aurore, et trois quêtes liées à un client. Les dépêches et les histoires venaient déjà du monde.

**Mesure**, sur quatre parties de douze ans et 560 escales : les offres tirées au hasard passent de 46 % à moins de 1 %.

## Pour le code

- `enjeux.principaux(s, m, lieu)`, `souci(s, o, sujet)`, `force(s, e)`, `limite(s, e)`.
- `demandes.besoins_du_monde(c)` : `[{type, client, vers, niveau, raison, fait, jour_limite, evenement, besoin, camp, habitat, sujet}]`.
- `demandes.issue_mission(c, m, reussie)`, appelé par `travaux.terminer`.
