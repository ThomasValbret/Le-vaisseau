#!/bin/sh
# Linux, profil de test distinct. Le serveur du jeu choisit lui-même l'URL de --app.
set -eu
: "${PROFIL_S5:?profil de recette vide requis}"
exec "${CHROMIUM:-chromium}" --headless --disable-dev-shm-usage --no-first-run \
    --window-size=1600,1000 --user-data-dir="$PROFIL_S5" --remote-debugging-port=0 "$@"
