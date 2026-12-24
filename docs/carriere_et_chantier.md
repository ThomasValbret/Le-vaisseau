# Carrière et chantier

Complète les [règles du jeu](regles.md). Cette page décrit ce qui est **déjà jouable** dans `chantier/`.

```sh
python3 -m chantier
```

Il faut Python 3.11 ou plus récent, et rien d'autre. Tapez `aide` pour la liste des commandes.

## 1. Le point de départ

En 2151, un faux ordre d'évacuation, parfaitement signé, tue 1 312 personnes sur la station Pallas. C'est **l'Incident**. Depuis, l'ONU ne confie plus certaines nouvelles à un signal : elle les fait porter, et dire, par des humains.

Le premier vaisseau est imposé : **La Parole**, garant de la transmission de ces nouvelles et bâtiment d'escorte de personnalités. Le capitaine sert d'abord l'ONU, avec des missions écrites.

*Le nom du vaisseau, celui de la station et le détail de l'Incident sont des propositions.*

## 2. Des tuiles

Une tuile couvre 2 m sur 2 m. Elle a un type, un matériau et un état. On pose d'abord la structure (coque, cloison, porte, sas, pont), puis un équipement dessus, ou dehors contre la coque.

Trois conditions pour poser une tuile :

| Condition | Exemple |
|---|---|
| **Matériau** | un réacteur se fait en acier ou en titane, pas en aluminium |
| **Capacité de construction** | la Terre bâtit tout ; la Ceinture ne sait pas monter un moteur |
| **Technologie** | le titane doit être acquis, puis compris par l'équipage |

**Le matériau change le vaisseau.** Une coque légère raccourcit les voyages. Une coque résistante évite qu'un impact ouvre un compartiment.

| Matériau | Atout | Défaut |
|---|---|---|
| Acier | bon marché, solide | lourd |
| Aluminium | léger, évacue bien la chaleur | fragile |
| Régolithe fritté | presque gratuit sur la Lune | fragile, isole |
| Titane | très résistant | cher, technologie requise |
| Composite carbone | très léger, solide | très cher, technologie requise |

**Le vaisseau doit rester viable.** Pour quitter le quai, il lui faut : aucune fuite, un accès à chaque local, assez d'énergie, de radiateurs, d'air, de couchages, de vivres et d'ergols, et son archive scellée. Le jeu dit toujours ce qui manque.

## 3. Le chantier en station

L'équipage bâtit lui-même, à quai. Chacun travaille huit heures par jour selon sa compétence, à deux au plus par tuile, et progresse en travaillant. Démonter rend la moitié du matériau. Si l'on traîne trop, l'ONU s'impatiente.

Une technologie passe par trois états utiles : **utilisée** (chantier de niveau 3 obligatoire, deux fois plus long), **comprise** après étude, puis **maîtrisée** après quatre poses (un quart plus rapide). L'étude avance aussi en route.

## 4. Deux monnaies

| | Crédits | Crédits relationnels |
|---|---|---|
| **Origine** | la solde, versée chaque jour de mission, et l'indemnité | les missions et les choix, faction par faction |
| **Usage** | matériaux et composants | technologies, dotations d'acier de l'ONU |
| **Peut baisser ?** | seulement en dépensant | oui, si l'on déçoit |

## 5. Les grades

Le **service** mesure l'avancement. Il ne se dépense pas.

| Grade | Service | Solde par jour | Ouvre |
|---|---|---|---|
| Capitaine de liaison | 0 | 8 | titane, serre |
| Capitaine garant | 20 | 12 | antimissiles, composites, missions 3 et 4 |
| Capitaine d'escorte | 50 | 18 | bouclier magnétique, plasma dense |
| Commodore de la Parole | 100 | 28 | dotations d'acier doublées |

## 6. Le premier acte

Quatre missions écrites, avec des choix qui se répondent : *Première parole* (Terre, Lune), *La passagère* (Lune, Mars), *Deux versions* (Mars, Ceinture) et *Le témoin* (Ceinture, Terre). Entre elles, ou ensuite, des courriers scellés permettent de gagner du service et des crédits.

Certains choix demandent un équipement en état de marche. Bâtir le vaisseau ouvre donc aussi des issues.

## 7. Limites actuelles

- Les impacts remplacent le combat, qui n'est pas encore relié.
- Le vaisseau s'affiche en lettres. La vue graphique lira le même plan, fourni par `Vaisseau.exporter()`.
- Les personnalités, les liens et les besoins de l'équipage ne jouent pas encore sur le chantier.
- Les prix et les gains n'ont été essayés que par des parties automatiques. L'argent devient sans doute trop facile après le premier acte.

## 8. Pour développer

- `chantier/contenu.py` : matériaux, tuiles, technologies, lieux, grades, plan de départ.
- `chantier/missions.py` : les missions et leurs choix.
- `chantier/vaisseau.py` : la grille, l'étanchéité et les bilans, sans affichage.
- `chantier/carriere.py` : le chantier, les monnaies, les missions, la sauvegarde.

```sh
python3 -m unittest
```
