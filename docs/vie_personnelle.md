# La vie personnelle

Complète [Carrière et chantier](carriere_et_chantier.md), [Le commandement](commandement.md) et [Évolution](evolution.md). Cette page décrit ce qui est **déjà jouable** dans `chantier/personnel.py`.

Servir dans l'espace paie très bien. Reste à savoir ce que l'on en fait : du matériel, un autre corps, un toit, des études.

## 1. Qui est concerné

- **Vous** jouez le capitaine : ses achats sont vos choix.
- **L'équipage** suit les mêmes règles avec sa propre épargne. À chaque escale, quelqu'un avance dans son projet : étudier, se faire poser un implant, acheter un toit, s'équiper ou aider les siens.

L'épargne d'une personne et la caisse du vaisseau ne se mélangent pas. Un crédit vaut environ 1 000 euros d'aujourd'hui.

Tout suit la personne. Si Maud devient capitaine, vous héritez de son corps, de ses diplômes et de ses murs. Investir dans l'équipage, c'est donc préparer la suite.

## 2. Le matériel

Quatre places : **corps, main, poche, cabine**, et un seul objet par place. C'est la place qui coûte, pas seulement le prix.

| Place | Exemples | Prix | Effet |
|---|---|---|---|
| Corps | scaphandre ajusté, exosquelette | 25 à 60 | moins de blessures dehors, ou plus de travail |
| Main | trousse d'outils, outil de précision | 3 à 18 | plus de travail |
| Poche | carnet de papier, montre mécanique, secours | 4 à 15 | parole, quart du capitaine, guérison |
| Cabine | bibliothèque, instrument, couchette silencieuse | 6 à 20 | études, moral du bord, repos |

Chaque port a sa boutique. Acheter pour quelqu'un d'autre est un cadeau : il touche, mais une fois tous les 90 jours au plus.

Un objet garde son histoire : où il fut acheté, et à qui il a appartenu.

## 3. Les implants

Les quinze implants sont des technologies du champ « Corps modifiés » de [l'arbre](technologies.md). Deux voies :

- **une clinique**, dans un port qui maîtrise la technique à cette date ;
- **à bord**, 40 % moins cher, si l'équipage comprend la technique, avec un lit médical et un médecin en poste.

| Exemple | Prix | Par mois | Apporte | Parole perdue |
|---|---|---|---|---|
| Capteurs sur la peau | 8 | 0 | guérison | 0 |
| Sommeil réduit | 90 | 1 | travail +20 %, quart +3 h, humeur en baisse | 2 |
| Rétine artificielle | 80 | 1 | sécurité dehors | 20 |
| Implant cortical | 160 | 2 | études +30 % | 20 |
| Mémoire assistée | 280 | 3 | études +60 %, encadre 3 personnes | 45 |
| Lien direct avec l'IA | 420 | 4 | travail +25 %, quart +4 h | 35 |

**La parole** va de 0 à 100. À l'arrivée, un capitaine dont la parole vaut moins de 80 n'est plus cru. Quelqu'un d'intact à bord doit témoigner à sa place. Si personne ne le peut, la mission rapporte moins. Cela ne compte que sous l'ONU, qui paie pour être crue. Un carnet de papier ou l'école du témoin rattrapent au plus la moitié de la perte.

**Le consentement.** Vous pouvez proposer un implant, jamais l'imposer. Un tiers de l'équipage refuse par principe, les autres selon leur confiance en vous.

**Les réactions.** Ceux qui admirent les corps modifiés vous estiment plus, ceux qui les rejettent moins. Pour un capitaine dont l'esprit passe par une machine, l'ONU, la Lune et Mars se méfient ; Vénus et la Ceinture approuvent.

**L'entretien.** Impayé, un implant s'arrête, mais la parole ne revient pas.

**Le retrait** est possible dans certains ports. Un quart de la parole perdue ne revient jamais.

**Les prothèses.** Une blessure sur quatre pendant une sortie coûte l'usage d'une main. La personne travaille moins jusqu'à la prothèse.

## 4. Le logement

| Logement | Prix sur Terre | Par mois | Invités par escale |
|---|---|---|---|
| Chambre louée | 0 | 2 | 2 |
| Appartement | 300 | 1 | 5 |
| Maison | 900 | 2 | 12 |
| Domaine avec jardin | 3 000 | 6 | 30 |

La Lune est plus chère, la Ceinture moins. Un embargo fait chuter la valeur des murs.

Quand le vaisseau fait escale chez vous, vous recevez ceux dont la confiance est la plus basse. Un propriétaire gagne aussi un peu l'estime de la faction locale. Trois mois impayés, et le logement est perdu.

## 5. Les études

| Formation | Jours | Prix | À distance | Apporte |
|---|---|---|---|---|
| Brevet supérieur | 180 | 20 | oui | 40 % de la compétence qui manque |
| Pratique du chantier | 120 | 12 | non | 45 % de l'habileté qui manque |
| École de commandement | 240 | 45 | oui | encadre 5 personnes de plus |
| Droit de l'espace | 200 | 30 | oui | indemnités +8 % |
| Secours en espace clos | 60 | 6 | non | tout le bord guérit plus vite |
| École du témoin | 120 | 25 | non | parole +15 |

**À distance.** On garde son poste. C'est deux fois plus long, on travaille 20 % de moins, et il faut des transmissions en état de marche.

**Sur place.** La personne quitte le bord et **son poste devient vacant**. Le vaisseau ne repart pas avant d'avoir recruté quelqu'un de sa spécialité. Diplômée, elle attend un an dans ce port : `rappeler NOM`. Au-delà, elle s'engage ailleurs.

**Le capitaine** ne quitte pas son vaisseau. Il suit les cours sur place tant qu'il reste à quai, et l'ONU s'impatiente.

Les demandes viennent aussi de l'équipage. Accorder, proposer la distance ou refuser devient un choix pendant le voyage. Si l'absent devait jouer un rôle dans une mission écrite, quelqu'un d'autre prend sa place.

## 6. Quand le capitaine meurt

| Bien | Avec `testament NOM` | Sans testament |
|---|---|---|
| Épargne | à l'héritier, moins 30 % de droits | à sa famille, à terre |
| Logement | à l'héritier | à sa famille |
| Objets | au coffre du bord | au coffre du bord |
| Implants, diplômes | perdus | perdus |

L'héritier peut être votre successeur ou non. Les officiers que vous n'avez pas nommés s'en souviennent. Un renvoi ou une mutinerie se règle comme une mort. Quand un membre d'équipage meurt, ses objets vont aussi au coffre.

## 7. Limites actuelles

- Il n'y a pas d'arme ni de protection personnelle : le combat ne les lirait pas encore.
- Un implant ne peut pas encore être piraté.
- Les objets ne s'usent pas.
- La confiance est la seule réaction de l'équipage ; les familles à terre n'ont pas encore de nom.
