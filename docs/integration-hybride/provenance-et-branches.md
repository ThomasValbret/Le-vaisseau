# Provenance

- Socle : `origin/archive/moteur-2d` (`ac622ed`). Le `main` 3D n'a pas été pris pour référence : il avait retiré la carrière du lancement.
- PR 33, 34, 36, 35 intégrées dans cet ordre sur `cursor/integration-hybride-complete-ec88`.
- Moteur `spatial3d` / `simulation3d` et client Qt repris du travail 3D, puis branchés sur la carrière. `Partie3D` reste un banc.
- `vaisseau/desktop_vues.py` manquait à la copie initiale du client ; il vient de `origin/main`.
- `origin/main` (`2a2eb22`, PR 39) a été réuni ensuite. Les conflits de lancement ont été tranchés pour la carrière : `--jouer` reste la page, `--desktop` la vue 3D du même bord. Le client Qt 2D de `main` est conservé sous `python3 -m vaisseau.desktop` ; son ancien `main()` renvoyait au banc 3D.
- `thomas-kimi-santé` non fusionnée.
- Branche TypeScript `claude/gifted-brown-w0lj5n` non fusionnée : lien non décidé.
