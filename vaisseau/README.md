# Jouer la carrière — clients intégrés

La carrière de La Parole débute avec la mission Première parole. Le navigateur et les deux clients Qt commandent la même carrière. [Choisir le client, identifier la branche et distinguer les bancs](../docs/clients-graphiques.md). L'ancien scénario de cargo freiné vers Cérès n'est pas le lancement de carrière actuel.

## Lancer

Utilisez Python 3.12 et installez `requirements-desktop.txt` pour les clients Qt. Depuis la racine du dépôt :

```sh
python3 -m vaisseau              # accueil de la carrière
python3 -m vaisseau --graine 2   # graine reproductible de carrière
python3 -m vaisseau --jouer partie.json   # joue la carrière à bord, en tuiles
python3 -m vaisseau --desktop             # vue 3D de la même carrière
python3 -m vaisseau.desktop               # client Qt 2D de la même carrière
python3 -m chantier partie.json           # client clavier de la même carrière
python3 -m vaisseau --plan       # visite La Parole, le vaisseau en tuiles
python3 -m vaisseau --combat     # exercice de combat dans le terminal
```

La page s'ouvre dans votre navigateur, à une adresse visible de votre seul ordinateur. Ctrl+C dans le terminal arrête le jeu. Sous Windows, remplacez `python3` par `py`.


## Commander

L'onglet Commandement donne un ordre à tout le vaisseau, ou par un officier. À la voix du capitaine, tout le monde y va, même ceux qui dorment. Un officier n'engage que les siens, laisse dormir ceux qui ne sont pas de quart, sauf au feu, et n'envoie réparer que ses deux meilleurs.

Un dossier montre les formations validées et une appréciation. Aucune note, aucun chiffre de compétence.

En combat, seul un officier nommé peut décider seul à son pupitre. Sans lui, l'IA tient le pupitre si elle en est capable ; sinon, celui qui s'y trouve propose et le capitaine valide.

## Les caméras du bord

Le capitaine ne voit de l'intérieur que ce que montrent les caméras, et ce qu'il a sous les yeux. Ailleurs, le plan garde la dernière image de chacun, avec son heure. Les murs, les portes et la fumée arrêtent le regard. Une caméra thermique voit à travers la fumée, mais ne reconnaît personne. Un plan connu n'est pas un diagnostic actuel. Une alarme incendie n'est plus créée à partir de tous les feux cachés ; dans ce lot elle exige une observation accessible. Les comptes rendus sont reçus d'un interlocuteur et datés, pas recalculés à chaque consultation. Appeler quelqu'un à l'intercom dit où il est.

Les types viennent de `objets/` : certaines voient dans le noir, dans la fumée ou à travers une cloison, tiennent sans courant, se logent dans une machine, ou suivent quelqu'un.

Le constructeur ne filme que les locaux de travail. L'onglet Caméras permet d'en poser et d'en déposer à quai, de les tourner et de les couper partout. Filmer un lieu privé, où l'on dort, se lave ou se soigne, coûte la confiance de l'équipage. Sur un vaisseau militaire (l'ONU, ou au service d'un camp), filmer un lieu collectif ne gêne personne. Un équipage corsaire ou pirate le prend mal, moitié moins qu'un lieu privé, et le bord réagit le jour où il change de pavillon. Sans courant, ou sans passerelle ni transmissions, il n'y a plus d'images. Pendant un abordage, seuls les locaux filmés annoncent les automates.

### Commander ses gens

À quai, l'onglet Recruter montre le vivier du port : les formations, une appréciation et le prix, en influence ou en crédits. Le dossier de chacun permet de l'entraîner, de lui confier un poste que votre grade ouvre, de le punir ou de le renvoyer. L'appeler ou aller le voir, c'est lui parler : il peut alors se confier, et ce qu'il dit s'ajoute au dossier. L'onglet Commandement montre votre grade, le suivant, ce qui reste à punir et qui relaie vos ordres. Les règles sont dans [docs/equipage_et_commandement.md](../docs/equipage_et_commandement.md), l'affichage dans `passerelle.py` et `passerelle.js`.

### Radio et occasions

L'onglet Radio liste ceux que l'on peut joindre, leur humeur et le délai de la lumière. On choisit quelqu'un, puis ce que l'on dit. La réponse n'arrive qu'après ce délai, à l'heure du bord, et le temps s'arrête quand elle arrive. L'onglet Occasions montre ce que l'on vous propose, ce que vous cachez et ce qui s'est su ; une nouvelle proposition arrête aussi le temps. Les règles sont dans [docs/communications_et_fautes.md](../docs/communications_et_fautes.md), l'affichage dans `ondes.py` et `ondes.js`.

### Carte du système

La carte se regarde en trois dimensions. Le bouton gauche la fait glisser, le bouton droit la fait tourner, la molette rapproche. Trois boutons donnent la vue de dessus, inclinée ou de côté. Les traits verticaux relient chaque astre et chaque vaisseau au plan de l'écliptique. `carte.js` lit `z`, `orbite.i` et `orbite.noeud` ; ce qui manque vaut 0.

Les règles sont dans `chantier/cameras.py` et ne dépendent d'aucun affichage. L'état public donne `gens[].vu` (heure de la dernière image, ou rien si la personne est en vue), `cameras` et `objets.alarmes`.

## Jouer à bord

`--jouer partie.json` reprend la partie, ou la commence si le fichier n'existe pas. Sans nom de fichier, la partie n'est pas gardée. « Sauvegarder » écrit le fichier.

Le temps avance minute par minute. **Espace** met en pause, `1` à `6` règlent l'allure. On donne ses ordres en pause ou en marche. La partie s'arrête seule quand une décision vous attend.

- **Équipage** : tout le monde, avec sa place, ce qu'il fait et ses résultats académiques. Son vrai caractère ne s'affiche jamais : on le devine à ses actes.
- **Dossier et ordres** : aller, travailler, réparer, soigner, étudier, dormir, parler. Les ordres s'ajoutent à une file que vous réordonnez.
- **Travail** : qui fait quoi, dans quel ordre, et à quel quart. Sans affectation, personne ne travaille. Le second peut proposer une répartition ; elle ne vaut qu'après votre accord.
- **Le capitaine** se déplace comme les autres, ou appelle par l'intercom. Si les transmissions sont en panne, l'ordre part à pied et met du temps.
- **Mission** ou **Port** : partir, choisir, réparer, réunir l'équipage.

### Le temps

Six vitesses, d'une minute à trois jours par seconde, et la pause à tout moment (espace). Un an de voyage tient
en deux à six minutes. Quand les heures défilent, le jeu compte par demi-heures ce que chacun a fait ; les gens,
eux, marchent toujours à leur pas à l'écran, et l'on ne voit qu'une partie de leurs trajets. Un feu ou un blessé
que l'on porte ramène le calcul à la minute, et tout évènement qui demande le capitaine arrête le temps. Un
combat se joue en temps réel, seconde par seconde ; on ne l'accélère qu'en le demandant.

### La carte du système

« Carte du système » montre les astres sur leurs orbites, les ports, les habitats, les vaisseaux connus et votre
route, à l'heure du bord. « Prévoir » montre où ils seront dans quelques mois. On ne voit que ce que le vaisseau
sait : une flèche creuse vient d'un transpondeur, qui peut mentir ; une flèche pleine, de vos capteurs ou d'un allié.
Le cercle autour de vous est la portée de vos capteurs. Les règles sont dans [docs/carte.md](../docs/carte.md).

### Les besoins de chacun

Boire, manger, se laver, aller aux toilettes, voir du monde, être seul ou à deux : quand l'envie presse, on y va.
Une douche ou une alcôve sert à une personne à la fois, ou à un couple ; les autres attendent leur tour. Au travail
et la nuit, on ne se lève que pour l'essentiel. Un ordre passe avant tout. Au-delà de dix minutes par pas, on ne
suit plus ces gestes : les journées se comptent d'un bloc, avec les mêmes conséquences. L'onglet Équipage dit ce
qui manque aux gens, et la Cale ce qu'il y a de déchets, que l'on peut larguer en route.

### Les gens, l'infirmerie

Chacun a son visage, sa tenue de métier et sa couchette. Libre, on flâne, on bavarde, on bricole. Un lit
médical soigne une personne, pas deux ; il ne sert plus s'il est abîmé ou si la pièce perd son air. Les autres
guérissent sur leur couchette, ou par terre s'il n'y en a pas : moins vite, et leurs plaies s'infectent plus.
Au-delà de six jours de repos on ne marche plus, il faut être porté. Le médecin fait sa tournée seul ; le
capitaine choisit qui garde un lit, et peut envoyer n'importe qui soigner. Une infection laissée sans soin tue.

### Ce qu'il y a à bord

Vivres, médicaments, pièces, outils, extincteurs, livres et linge sont des piles posées sur des cases. Chacune
pèse, prend de la place (600 litres et 500 kg par soute, un casier ailleurs), s'use ou se gâte hors de sa place, et brûle plus ou moins bien.
On va chercher ses outils avant de réparer et un médicament avant de soigner ; sans eux on fait moins bien. Qui
n'a rien à faire range ce qui traîne. En route on mange une ration par jour et par personne ; le port complète.

Une machine sous la moitié de son état peut prendre feu. Le feu grandit avec ce qu'il trouve, gagne les cases
voisines et abîme tout. Les plus proches courent l'éteindre ; le capitaine peut aussi vider la pièce de son air,
une fois tout le monde sorti. Les caractéristiques viennent d'`objets/physique.py`, les règles de rangement
passent par `peut_ranger` dans `chantier/objets_bord.py`.

## Le combat spatial

Il se joue seconde par seconde, en kilomètres. Rien ne freine sans poussée : on décide surtout de la distance à laquelle on se croise.

- **Pupitres** : manœuvre, tir, défense, électronique, machines, drones. L'officier nommé prend son poste et propose. Vous validez, refusez, ou donnez votre propre ordre, qui prime une minute.
- **Qui commande** : pour chaque pupitre, l'officier demande votre accord, agit seul, ou laisse la main à l'IA ou à vous. L'IA ne tient que les pupitres que sa technologie permet. Isolée, elle les rend.
- **Missiles** : en sprint ils arrivent vite mais n'ont plus de réserve pour corriger. En croisière ils suivent une cible qui esquive. À froid ils attendent, pour partir avec la salve suivante et saturer la défense.
- **Armes à vue** : un obus manque une cible lointaine qui manœuvre, un laser non, mais il s'étale avec la distance. Chaque arme sert à l'attaque ou contre les missiles.
- **Chaleur** : tout tir chauffe. Rentrer les radiateurs les protège et empêche de refroidir.
- **Accélération** : l'IA de bord retient les moteurs à 0,8 fois ce qu'une personne moyenne supporte. Chaque g de plus demande votre accord ; la page dit d'abord qui ne tiendrait pas et ce qui s'arracherait. Qui faiblit tient moins bien son pupitre. Si vous perdez connaissance, l'IA revient à sa limite et vos officiers décident sans vous. En vol, le même accord se donne dans l'onglet Mission. Le vaisseau de départ n'a pas des moteurs assez forts pour que la question se pose.
- **Drones poussés à fond** : l'IA d'un drone s'arrête à 0,9 fois ce que supporte sa pièce la plus fragile ; une pièce abîmée tient moins bien. Vous pouvez forcer un drone à passer outre. Il ne casse pas tout de suite : l'effort s'accumule, puis une pièce se fissure, puis s'arrache. Un drone qui pense seul ne reçoit cet ordre qu'avant son départ.
- **Voir et se cacher** : on ne tire que sur ce que l'on suit. « Faire silence » coupe les moteurs, rentre les radiateurs et se tait : on nous voit de bien moins loin, mais la chaleur monte. Tirer nous trahit. Une cible perdue continue tout droit sur la carte, et les missiles la cherchent là. Ces règles arrivent peu à peu avec vos technologies : d'abord voir et être vu, puis la discrétion, le choix des détecteurs, les leurres, enfin l'IA adverse qui apprend à les trier.
- **Capteurs** : un passif se tait et ne donne qu'une direction, un radar donne la distance et votre adresse. Choisissez qui lit quoi, et à quoi servent les canaux de suivi ([détail](../docs/combat-spatial.md)).
- **Ce que l'on sait** : les échos ne sont pas tous vrais. L'état et la portée adverses restent inconnus tant que les capteurs ne les ont pas lus.

Les abordages et les assauts se jouent sur le plan, avec un brouillard : vous donnez les objectifs, les officiers conduisent leurs groupes.

## La page graphique

- Cliquez sur une personne, sur le plan ou dans la liste, puis sur un ordre. Elle s'y rend.
- Cliquez sur une salle pour ne voir que les ordres qui s'y donnent.
- Molette, `+` et `-` zooment. Faites glisser le plan pour vous déplacer, ou utilisez les flèches. « Tout voir » recadre.
- Le bouton en haut change de style : **léché**, ou **tuiles** à la Dwarf Fortress. Ce sont les mêmes tuiles, dessinées autrement.
- Les tuiles abîmées et la lumière d'une salle suivent l'état réel du module.

## Voir un vaisseau construit

`python3 -m vaisseau --plan partie.json` dessine un vaisseau sauvegardé depuis le chantier (`python3 -m chantier`, puis `sauver partie.json`). Le fichier est relu toutes les deux secondes : gardez la page ouverte, sauvez, le plan change.

Survolez une tuile pour lire son matériau et son état. Cliquez sur un compartiment pour le cadrer. La liste d'équipage se filtre par nom, grade, spécialité ou poste. Cette page montre le vaisseau, elle ne permet pas encore de le construire.

## Banc historique de Cérès

Lancez `python3 -m vaisseau.texte` pour cet exercice borné. Sa page historique peut aussi servir de banc dans les essais du serveur. Pour jouer la carrière au clavier, lancez `python3 -m chantier` et tapez `temps SECONDES` pour avancer l’horloge commune.

1. Lisez l'écran. `->` indique la valeur prévue à la fin du quart avec vos ordres actuels.
2. Donnez vos ordres. Chaque ordre affiche aussitôt son effet : `1 reparer vie`.
3. Tapez `fin`. Le rapport dit ce que chacun a réellement fait, et pourquoi.

| Commande | Effet |
|---|---|
| `1 reparer vie` | Maud répare la survie. Modules : `reacteur`, `vie`, `passerelle`, `com`, `infirmerie` |
| `1 reparer vie piece` | pareil, avec une des trois pièces de rechange |
| `3 tenir passerelle` | Solène pilote, le freinage avance plus vite |
| `5 soigner 2` | Awa soigne Idriss |
| `4 verifier` | Tomas contrôle le message : immédiat, mais il peut se tromper |
| `4 confirmer` | Tomas interroge le vrai expéditeur : sûr, réponse deux quarts plus tard |
| `2 repos` | Idriss dort |
| `suivre`, `ignorer`, `attendre` | votre décision sur le message, modifiable jusqu'à `fin` |
| `fin`, `aide`, `quitter` | |

Raccourcis : `r`, `t`, `v`, `c`, `s`, `d` (dormir). Exemple : `1 r vie p`. Les accents sont facultatifs. Les ordres restent d'un quart à l'autre, sauf la pièce de rechange. Il n'y a pas de sauvegarde.

## Issues du banc historique

- **Arrivée** : le freinage est terminé avant la fin du quart 10.
- **Dérive** : le quart 10 s'achève trop tôt, Cérès est manquée.
- **Silence** : tout l'équipage est mort.

L'épilogue révèle si le message était vrai. Il rejoue aussi vos mêmes ordres avec la décision inverse, pour comparer les deux issues.

## Ce qu'il faut savoir

- **Air.** Il dépend de la survie, qui a besoin du réacteur. Sous 25 %, on suffoque. À zéro, on meurt en un quart.
- **Panne.** Le module perd 9 % par quart tant qu'il n'est pas remonté à 60 %.
- **Fatigue.** Elle réduit le travail. À 85 %, la personne refuse et va dormir.
- **Confiance.** Sous 40 %, le travail est bâclé. Sous 20 %, vos ordres sont refusés.
- **Attentes.** Chacun attend quelque chose avant une date. La tenir ou la décevoir change la confiance.
- **Liens.** Deux personnes en froid qui réparent le même module se disputent et avancent moins vite, mais finissent par vider leur querelle. Deux proches travaillent mieux ensemble. Un proche quitte son poste pour veiller un blessé grave.
- **Message.** L'écran sépare ce qu'une personne *déclare*, avec sa fiabilité, et ce qui est *confirmé*. Attendre augmente le freinage à faire si vous suivez ensuite. Sans décision à la fin du quart 4, le message est ignoré.
- **Mensonge.** Un faux a toujours un auteur, un mobile, une occasion et un calcul, fixés avant l'envoi et révélés après votre décision.

## Le combat

Les combats sont rares, et la plupart des vaisseaux de guerre n'ont personne à bord. Le banc historique et `--combat` proposent un exercice sur une copie, avec des tableaux et des pas de deux minutes.

En carrière, le terminal, le navigateur et les clients Qt utilisent le même contrôleur. `temps SECONDES` peut atteindre une rencontre dans le terminal. `tactique` affiche les informations accessibles et `sauver FICHIER` conserve le calcul spatial et sa suite lorsqu’ils sont sérialisables. Les conséquences et les décisions de mission restent dans la carrière.

**Trois missions du port se règlent en combat**, dès qu'on y retient un choix marqué `[combat]`. L'issue décide de la paie, de la confiance du client et de l'action d'éclat ; les dégâts restent.

| Mission | Choix | Pour réussir avec éclat |
|---|---|---|
| Escorte de convoi | abattre les drones, ou se placer au milieu | ne perdre aucun des quatre cargos ; au milieu, vous prenez l'essentiel des coups |
| Chasse aux pirates | désarmer d'un tir | le faire céder sans le détruire : tirez avec mesure, puis `appeler` |
| Levée de blocus | avancer sans tirer | n'ouvrir le feu à aucun moment, et garder ses modules à 70 % en moyenne |
| Levée de blocus | percer | lui prendre la moitié de ses moyens |

Chaque cargo perdu retire un cinquième du gain. À moitié du gain ou moins, le client juge la mission ratée. Le niveau de l'offre renforce l'adversaire. Une IA militaire conseille de tirer, même quand la mission l'interdit. Les autres choix de ces missions évitent le combat.

**Les places fortes.** Un contrat qui passe par un habitat du monde se heurte à ce que cet habitat possède : ses canons, ses mines, son bouclier, ses drones, leur entretien, et l'IA qui les dirige ou non. Ce que vous détruisez reste détruit, et son propriétaire s'en souvient. L'ONU, elle, n'envoie que là où l'on peut réussir.

**Les interceptions et les abordages.** Tout le monde sait ce que vous portez avant votre arrivée. Une étape de dépêche peut ouvrir une interception par un chasseur sans équipage : tenez jusqu'à ce que les trajectoires s'écartent. Un vaisseau désemparé est abordé. Un corsaire qui vous désempare aborde aussi, pour vider la soute.

L'abordage se joue par minutes, dans votre vaisseau : ses compartiments, ses portes et son sas viennent du chantier. Les assaillants sont des automates. Ils veulent `detruire`, `voler` ou `changer` la dépêche, ou `prendre` la passerelle. Ils réussissent s'ils restent seuls sur place une à trois minutes.

**Vous ne conduisez pas les équipes : vous donnez des objectifs.** Avant le départ, `nommer abordage Nour` désigne qui mène ces moments-là, officier ou non. Le chef répartit ses équipes, chacune suit son propre chef, et tous décident d'après ce qu'ils ont vu.

- `A proteger`, `A tenir 3`, `A nettoyer`, `A porter 5` ou `A reculer` : l'objectif du groupe A. `porter` emporte la dépêche ; son sceau émet, les automates la suivent.
- `A prudent`, `A normal`, `A coute` : quand une équipe touchée a le droit de se retirer.
- `diviser A Nour` forme un second groupe, `confier A Nour` change de chef, `reunir B` les rassemble.
- **Le chef compte.** Au-dessus de 50 % en commandement, il garde ses équipes groupées ; en dessous, elles courent au bruit. Un bon chef mène plus d'équipes, est suivi plus vite et fait mieux tirer. Métier, grade, confiance et combats vécus s'additionnent. S'il tombe, un autre prend sa place après une minute de flottement.
- **Le brouillard.** On ne sait que ce que quelqu'un, un robot ou une caméra a vu, et cela vieillit.
- **Une armurerie** donne deux robots d'exploration, qui passent devant, deux robots de combat, qui prennent des coups, des charges pour les portes et des boucliers. Un soignant remet les blessés debout, et peut retenir une vie.
- **Des combattants** : `recruter combat 2`, puis `promouvoir`, puis `nommer section`. Soldat, sergent, lieutenant.
- `verrouiller 3`, `ouvrir 3` et `brouiller 3` sont des ordres du poste central : un seul par minute. Brouiller demande un hacker, verrouiller des transmissions en marche. Sans elles, on ne voit plus que ce que les équipes voient.
- `detruire` brûle la dépêche, `rendre` arrête le combat, `fin` joue une minute.

Portes découpées, coque percée, blessés et morts restent dans la partie. Une dépêche changée ne se voit pas tout de suite. Pour s'exercer : `python3 -m vaisseau --abordage voler --force 1`, avec `--vaisseau partie.json` pour votre propre vaisseau.

**L'assaut.** Pour prendre une station ou libérer des otages, c'est votre équipage qui entre, après trois temps.

1. **Parler.** `voix Tomas` ou `voix capitaine` choisit qui parle ; un poste de négociateur existe à partir de dix personnes. La même règle vaut pour tous. `promettre`, `prouver` ou `menacer` : l'un touche leur chef, l'autre le heurte, et un bon négociateur l'entend. Trois échanges : il se rend, met les civils dans les canots, ou coupe.
2. **Battre les drones à distance**, dès la force 1. C'est le combat ordinaire, face à des drones armés de missiles, de faisceaux, d'un essaim ou de brouilleurs. Ceux qui restent rentrent défendre la station.
3. **Passer les défenses.** Chacune ne couvre qu'un côté : `tourner est` cherche l'angle mort, `avancer` encaisse, `tirer` détruit. Trop attendre renforce la garnison.

| Défense | Ce qu'elle fait | Ce qui marche |
|---|---|---|
| canon | tire dès 20 000 km | esquiver, escorter avec des drones |
| laser | tire de près, rien ne l'esquive | le frapper avec des drones, plutôt qu'avec des missiles |
| lance-missiles | porte partout | vos antimissiles |
| brouilleur | ne tire pas, soutient tous les autres | le frapper |
| mines | n'attaquent que ce qui bouge | les faire sauter par des drones |

**La guerre électronique joue dans les deux sens.** Un hacker peut `brouiller` une défense deux minutes, ou la `pirater` pour de bon si une IA la dirige. Celles que des gens servent à la main ne se piratent pas. En face, on retourne vos drones et l'on vous montre des côtés vides qui ne le sont pas : un côté « libre ? » n'a été vu que par vos capteurs. Avec des drones : `armer frappe` avant de les lancer, puis `drones eclairer`, `frapper`, `brouiller` ou `escorter`.

Vient l'assaut lui-même. Il faut tenir seuls la centrale deux minutes, avant que l'air ne manque au bout de quatorze.

- La coursive est coupée de portes verrouillées : deux minutes de découpe chacune, ou `pirater 4` avec un hacker. Passer par les quartiers évite une porte, mais on s'y bat au milieu des gens. Vos équipes n'y vont que sur ordre.
- **Des questions se posent pendant l'assaut**, et la Terre est trop loin pour répondre : une trêve, un technicien prêt à trahir, un ordre parti avant que tout ne change, une reddition. `repondre 1` ou `repondre 2`, en deux minutes de jeu au plus. Se taire vaut un refus.
- Aucun civil mort : c'est une action d'éclat. Sinon, l'équipage s'en souvient. `replier` ramène tout le monde.

Pour s'exercer : `python3 -m vaisseau --assaut station --force 1`, ou `--assaut otages`.

Remplissez les cases encadrées, ou tapez une commande : `missiles 6`, `antimissiles 8`, `leurres 1`, `laser oui`, `bouclier oui`, `radiateurs rentres`, `flanc infirmerie`, `reparer reacteur`, `drones interception`, `piratage proteger`. `ia` recopie les ordres proposés, `brut` fait calculer l'équipage sans l'IA, `appeler` négocie, `rendre` se rend, `fin` joue deux minutes.

**L'adversaire** (`--adversaire`) est un `chasseur` sans équipage, plus vif, qui ne négocie pas mais dont on peut prendre le contrôle, ou un `corsaire` habité, plus rare, qui peut renoncer et reprend la main si on le pirate. On peut aussi s'exercer contre ceux des missions : `drones`, `pirate` et `barrage`, armés autrement avec `--armes faisceaux`, `essaim` ou `brouilleurs`.

**Vos quatre drones** partent en mission : `eclairage` améliore vos mesures au pas suivant, `interception` vise des missiles, `attaque` occupe sa défense, `brouillage` détourne une part de ses missiles. Leur profil compte : attaque, interception, esquive, blindage, protection. Dehors, leur liaison peut être piratée. À 100 % d'intrusion, ils se retournent contre vous et votre IA est isolée. L'équipage garde toujours les commandes : c'est l'intérêt d'un vaisseau habité. `drones bord` coupe la liaison.

**Le piratage** (`--cyber`) demande quelqu'un à bord : `aucun`, `hacker` ou `equipe_rouge`. `proteger` défend drones et IA. `attaquer` gêne l'adversaire dès 40 % de contrôle, et une équipe rouge peut retourner un chasseur entier, au prix d'une liaison ouverte vers vous.

**Avec votre vaisseau.** `python3 -m vaisseau --vaisseau partie.json` fait l'exercice avec une sauvegarde du chantier, sans jamais la modifier ; ajoutez `--combat` pour le terminal. L'état des tuiles, l'équipage, la fatigue, les hangars, tourelles, antimissiles et bouclier comptent, ainsi que les postes de hacker, d'équipe rouge (avec une baie d'intrusion) et d'armement. Les technologies installées améliorent tir, leurres, brouillage, armes à énergie, liaisons, discrétion, manœuvre et capteurs. Le vaisseau de départ n'a ni drones ni bouclier. Chaque vaisseau emporte 12 missiles, et 12 de plus par tuile `lance_missiles`.

**La technologie décide de ce que les tableaux contiennent** (`--techno`) : `optique` laisse des cases vides et des fourchettes larges, `fusion` resserre les mesures, `reseau` démasque les faux missiles.

**L'IA décide de ce qu'elle en fait** (`--ia`) :

| IA | Aide | Risque |
|---|---|---|
| `aucune` | rien | vous calculez vous-même |
| `militaire` | bonnes salves | pousse à l'affrontement, chauffe le vaisseau |
| `faction` | très sûre d'elle | sert aussi son donateur ; `brut` révèle l'écart |

Trois choses à savoir. L'adversaire arrête trois ou quatre missiles par salve : une salve maigre ne passe pas. La chaleur verrouille les armes à 100 %. Un équipage épuisé ou des transmissions abîmées visent moins bien.

## Pour développer

- `scenario.py` : équipage, liens, pannes, messages et réglages. C'est ici qu'on ajoute du contenu.
- `moteur.py` : les règles, sans affichage.
- `terminal.py` : le client clavier de carrière.
- `interface.py` : l'écran et les commandes du banc historique.
- `combat.py` : le combat et ses tableaux, communs au terminal et à la page.
- `abordage.py` : l'abordage, compartiment par compartiment.
- `section.py` : le commandement à bord : groupes, chefs, brouillard, robots et soins.
- `approche.py` : la négociation, puis les défenses d'une station.
- `materiel.py` : profils de drones, armements adverses et types de défenses. C'est ici que se branche le catalogue des technologies.
- `assaut.py` : l'assaut d'une station, ses plans et ses questions.
- `objectifs.py` : ce que chaque mission de combat demande, et ce que son issue rapporte.
- `plan.py` : le plan du pont, une lettre par tuile, traduit au format du chantier.
- `vue.py` : ce que la page a le droit de savoir.
- `pesee.py` : l'accélération pendant un combat : qui faiblit, ce qui s'arrache, ce que le capitaine valide. Les règles viennent de `chantier/acceleration.py`.
- `campagne.py` : rencontres, missions et abordages pendant la carrière du chantier, et ce qu'ils y laissent.
- `sauvegarde.py` : lit les sauvegardes du chantier.
- `serveur.py` sert `jeu.html` pour la carrière, `page.html` pour le banc historique et `plan.html` pour le banc du plan.
- `rendu.js` : dessine tout vaisseau au format `Vaisseau.exporter()`. Un nouvel équipement s'ajoute dans `EQUIPEMENTS` et `_meuble` ; sans cela, il apparaît comme une caisse.

```sh
python3 -m unittest
```

Même graine et mêmes ordres donnent la même partie. Les valeurs sont des conventions de jeu, pas des mesures.

**Origine.** Le besoin de repos, la capacité, le stress et le hasard reproductible sont adaptés de `worldfit/game_core.py` ; la séparation entre fait, déclaration et croyance vient de `worldfit/social_life.py`. Les deux fichiers sont dans [nimGen_pyGen](https://github.com/ThomasValbret/nimGen_pyGen), branche `product/lost-humanity`, licence MIT.

**Absent de ce prototype.** Le commerce, l'installation d'une technologie ou d'une IA en cours de partie, la page graphique pour les combats de la carrière, et un membre d'équipage qui ment. Un équipier peut se tromper, mais de bonne foi.
