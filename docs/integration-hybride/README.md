# Intégration hybride

Le jeu jouable est la carrière historique. Le moteur 3D en est la physique : plan, air, énergie, chaleur, feu, portes et vol. La page 2D et la vue 3D lisent le même état.

**Référence de lancement et classement des branches : [Clients graphiques de carrière](../clients-graphiques.md).** Le « Socle » ci-dessous retrace une intégration passée, pas une instruction de revenir à une ancienne branche.

## Lancer

Ouvrez **Le Vaisseau.cmd** sous Windows ou **Le Vaisseau.command** sous macOS et Linux avec Python 3.12. La commande équivalente est `python -m vaisseau`.

Choisissez **Jouer dans le navigateur** ou **Jouer sur le bureau · Qt**. La première ouverture sur le bureau propose l’installation locale de Qt WebEngine si nécessaire. Pour changer le choix mémorisé, ouvrez **Accueil → Paramètres → Au prochain lancement** ou relancez avec `--choisir`.

Les deux modes partagent le panneau de commandement, les vues 2D, 3D, tactique et stellaire et les mêmes sauvegardes. Sauvegardez puis quittez depuis l’accueil avant de changer de mode.

Les documents de portage de ce dossier décrivent le travail historique. La [référence de lancement](../clients-graphiques.md) prévaut.

## Socle

La branche part de `archive/moteur-2d` (`ac622ed`), pas du `main` 3D qui avait retiré la carrière du lancement. Les PR 33, 34, 36 et 35 y sont réunies. Le moteur `spatial3d` / `simulation3d` est ensuite branché par `chantier/bord3d.py`.

`Partie3D` reste un banc du moteur 3D, ouvert seulement par les essais. Ce n'est pas la partie du joueur. L'ancienne partie au clavier reste un exercice d'essai, hors du lancement.

Le vol, la pesanteur et le plan en trois dimensions sont des services. La carrière ne se construit pas dessus : elle les appelle quand le volume est ouvert. Un propulseur se pose par sa fiche, sans réécrire le moteur. Un autre système de force se déclare comme un effort, à la main ou par une fiche `effort` ; le vol l'additionne.

## Pages

- [architecture](architecture.md)
- [arbitrages](arbitrages.md)
- [non intégrés](non-integres.md)
- [commandes](commandes.md)
- [inventaire](inventaire-fonctionnel.md)
- [matrice de portage](matrice-portage.md)
- [provenance](provenance-et-branches.md)
- [validation](validation-qa.md)
- [protocole de playtest](protocole-playtest.md)
- [anomalies](anomalies.md)
- [ce qui peut manquer à bord](enjeux-de-survie.md)
- [passation](passation.md)
- [raccordements](raccordements.md)
- [protection](protection.md)
- [composition](composition.md)
- [adoption](adoption.md)

