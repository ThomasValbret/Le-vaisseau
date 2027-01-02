# S4 · Contact clinique après la livraison C

Session LV-S4-695ef9c1, 2 janvier 2027. Proposition sur `codex/s4-695ef9c1-contact-clinique`. [S0 garde la composition, S2 le contrat commun](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295626772). Le premier secours n'est pas encore corrigé par ce lot seul.

## Base et provenance

[Qualification](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8295575544) sur `49c19ecc6288661da3e41222bab817a9b447764b`, main publié `7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb`. Même arbre `c8206b2698801cb57aa5f379317b1ff16b79f935` et mêmes parents. Aucun changement S4 à recopier. À partir du SHA publié, `python outils/distribution_c.py 7b93ff7e5f9fb0f7c926a9303e9924ccf5ca35bb ../147-fusion.zip` reproduit les 25 627 395 octets et le SHA-256 `8664e42f2104d464b297ccb55c59f2e878d36ab868967995f46eb920d03acf30`. Les 866 empreintes du manifeste, les blobs GitHub et les fichiers de la copie concordent. Le manifeste identifie la fusion, d'où la différence avec le ZIP de contrôle. Le lot suivant est extérieur au colis.

## Portée et commande de reproduction

- `aa4e4d0d1088a0a4d5a7b269b79e8316c2aaf538` / `f0a56c8573a6ffde616a5e4ee2afd44bc1649d47`, ajout de `tests/test_contact_clinique.py`. Avant correction, exécution sur le code de main avec ce fichier supplémentaire, trois méthodes en échec, quatre assertions dont deux variantes de reprise.
- `e6f502324c7cb9fd0939c3640ae8decea525856e` / `16120c9cf5bf5706800e5a4be8d227c8ee8cced8`, modification de `chantier/medecine_bord.py`. Le démarrage et la poursuite de la procédure exigent deux corps présents et vivants, la même case accessible ou une face libre sans porte fermée en volume. Le contrôle des aptitudes subsiste. Le chemin sans volume garde sa distance de contact. La rupture libère l'appareil, inscrit une interruption et ne redémarre pas le soin à la réouverture. Ni effet sur l'horloge ni changement de format de sauvegarde.

Depuis une copie propre à la tête de code, CPython 3.12.14, sans modification du gel ni lancement d'intégrale.

```bash
export PYTHONPATH=$PWD PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen
py=/workspace/.venv-vaisseau/bin/python
"$py" -m unittest -v tests.test_contact_clinique tests.test_sante_procedures tests.test_sante_p1 tests.test_medecine_env_regression tests.test_interventions_alerte tests.test_organisation_bord
pilote=$(mktemp)
git show 692ffc31b8e5c596de093041f891b2c6c01ed6f0:docs/echange/codex/sessions/LV-S4-695ef9c1-sas-secours.py > "$pilote"
"$py" -u "$pilote"
```

59/59 ciblés réussis en 90,949 s. Les trois nouvelles méthodes maintiennent la disponibilité de l'appareil par une doublure pour isoler le contact. Elles utilisent le volume du jeu, une position préparée, le vrai cycle de procédure et la sauvegarde par Jeu. L'interruption est vérifiée avant connexion, en continu et après reprise dans le même processus. La survenue naturelle d'une personne dans la cellule fermée reste à établir.

Le [pilote externe de secours](https://github.com/ThomasValbret/Le-vaisseau/blob/692ffc31b8e5c596de093041f891b2c6c01ed6f0/docs/echange/codex/sessions/LV-S4-695ef9c1-sas-secours.py) est sur la branche de preuves à 692ffc31. Sur la tête clinique seule, sortie 1, un cas sur quatre échoue. Le contrôle clinique refuse désormais le contact au sas fermé mais `quarts._executer` applique encore la compression au premier geste, en direct et après reprise. Le portage reste bloqué. Les deux gestes restent possibles porte ouverte.

## À composer avec S2

Réutiliser la primitive de contact fournie par S2 dès sa publication pour remplacer le contrôle géométrique local de cette proposition. Vérifier ensemble première intervention, absence de réservation, interruption et reprise, même case, face libre et fermeture. Ne pas cumuler deux critères de contact. Conserver à part la commande intérieure et les droits suivis par S7. La lecture de l'annuaire, le focus, le règlement d'escale, les écarts en vol et le courrier de S3 sont indépendants. S1 garde le contrôle du raccord avant qualification.
