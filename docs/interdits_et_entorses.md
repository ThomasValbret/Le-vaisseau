# Les interdits et les entorses

Qu'une chose soit interdite et qu'on ne la fasse pas sont deux choses différentes. Aucun interdit du jeu n'arrête quelqu'un : il rend un acte plus rare, plus cher et secret.

La règle commune est dans `societe/entorses.py`, le bord dans `chantier/entorses.py`.

## 1. Qui passe outre

| Chemin | Ce qui se passe |
|---|---|
| Les chefs décident | la direction s'accorde une exception, parfois à sa propre loi |
| Dans le dos des chefs | quelqu'un de la maison agit sans leur dire |
| Les chefs couvrent | ils ont découvert la chose, et se taisent |

La chance dépend de ce à quoi l'on tient, de ce que l'on y gagne, du risque d'être vu et de la loyauté. Chaque interdit nomme les valeurs qui en retiennent : la vie pour une arme chimique, l'écologie pour un sol protégé. On peut aussi l'enfreindre par conviction, comme un journal imprimé malgré la censure. La chance n'est jamais nulle, ni certaine.

Une maison pressée par l'argent ou la guerre a moins de scrupules. Une maison qui se défait n'est plus obéie.

## 2. Ce qui est défendu

| Interdit | Ce que change une entorse |
|---|---|
| Technique interdite dans une région | elle s'y trouve sous le comptoir |
| Armes nucléaires, chimiques, biologiques et autres, sous traité ou bannies | un programme secret, chez n'importe quelle organisation |
| Vols à explosions nucléaires | un vol de nuit, vu presque aussitôt |
| Embargo | un vendeur ordinaire livre quand même, un peu |
| Loi d'une région (doctrine à un cran extrême) | de l'argent, et un effet sur les gens du lieu |
| Mesure en place, de l'État ou d'une maison | la même chose |

Sur quatre mondes de 25 ans, on compte deux entorses nouvelles par an environ, et trois à huit en même temps, pour cent quinze organisations.

## 3. Qui le sait

Une entorse reste secrète tant que personne ne parle. Celui qui l'apprend se tait si le fautif est son ami, même quand la loi est la sienne. Un réseau clandestin se fait payer. Les autres finissent parfois par parler.

Quand cela se sait, des chefs qui savaient perdent bien plus que des chefs trompés. Celui qui faisait la règle et la brisait paie davantage, et sa loi peut tomber. Celui qui savait et se taisait paie aussi.

`interdits [LIEU]` montre ce qui est défendu et les entorses connues, jamais les secrètes. Celles-là se cherchent par [le renseignement](renseignement.md), qui peut se tromper ou mentir, et se vendent comme un autre secret.

## 4. À bord

- **Le commandant** peut acheter une technique là où elle est interdite. C'est une faute secrète, comme les autres (voir [Communications et fautes](communications_et_fautes.md)).
- **Ses patrons** lui demandent parfois une chose que la loi défend. L'ordre vient d'en haut, ou de quelqu'un qui agit dans leur dos : on ne le sait qu'en demandant confirmation, ce qui peut déplaire.
- **L'équipage** peut se servir du vaisseau dans le dos du commandant, selon ses idées, son caractère et sa confiance. Un officier de sécurité le découvre plus vite. Sinon, un port peut l'apprendre d'abord, et le reprocher au vaisseau.

## 5. Pour les autres systèmes

- `societe.entorses.penchant(valeurs, ethique, tentation, risque, loyaute)` : une chance entre 0 et 1, sans rien écrire.
- `societe.entorses.ose(s, m, organisme, ethique, tentation, risque, r)` : `None`, `"tete"` ou `"dos"`.
- `chantier.entorses.ose(c, nom, ethique, tentation, risque, cle)` : la même question pour un membre d'équipage.
- `societe.entorses.enfreint(s, organisme, sorte, ref)` : l'entorse secrète en cours. C'est la vérité, à ne pas afficher.

Pour ajouter un interdit, on complète `SORTES`, ou une ligne de `LIGNES` ou de `MESURES`. Il devient aussitôt transgressable et sujet de renseignement.
