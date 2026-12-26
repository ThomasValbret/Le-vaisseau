# Catalogue canonique

Les objets, montages et technologies restent ceux de `objets/`, `technologies/` et `chantier/contenu.py`.

La conversion 3D lit ces fiches. Elle ne crée pas un second catalogue.

Sur *La Parole*, en apesanteur, un montage `fixe` devient `sanglee` lorsque les sangles sont connues. Les autres vaisseaux gardent leur montage.

Les surfaces 3D lisent `coque`, `cloison` et `pont` dans `chantier/contenu.py`. Il n'y a pas de second catalogue.

Une tuile historique donne un volume pour une face de case de 4 m². L'épaisseur équivalente est ce volume divisé par 4 : 0,25 m pour une coque d'acier, soit 7,85 t et 1 962,5 kg/m². Une paroi se définit par sa surface, cette épaisseur, sa composition et sa masse surfacique. On ne choisit pas une autre épaisseur pour retrouver 861 t.

Les poignées `guide_fils` lisent `objets/donnees/14_pesanteur.txt` et `objets/donnees/physique.txt` : 30 kg, 60 L. Ce n'est pas une tuile du chantier. Le maintien est déclaré sur l'instance posée. Un objet d'un autre nom, avec `maintien`, aide le pas de la même façon.

Chaque famille de propulseurs déclare `regimes` et `famille`. La fusion et le plasma portent un régime de combat, repris du facteur historique 30 comme référence de migration. Les autres familles déclarent la route seulement. Une tuile nouvelle entre dans une famille en déclarant `famille`, `jet` ou `poussee`, `ejection` et `carburant`.

Les lois lisent les capacités de la fiche : `poussee`, `jet`, `lateral`, `evacue`, `maintien`, `detection`, `arme`, `missiles`, `antimissile`, `bouclier`, `drones`, `pilote`, `regime`, `famille`, `carburant`, `tonnes`. Une capacité inconnue est refusée. Le nom de catalogue reste utile à l'affichage, à la pose et à la migration des fiches qui n'ont pas encore le champ.

Approximations encore en place : l'attitude de voyage tourne à taux borné ; l'inertie du vol de carrière est celle d'un parallélépipède ; le régime de combat n'est pas une loi universelle.
