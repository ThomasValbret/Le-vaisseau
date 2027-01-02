#!/bin/sh
cd "$(dirname "$0")" || exit 1
if [ -z "$VAISSEAU_CHROMIUM" ]; then
    for chrome in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "/Applications/Chromium.app/Contents/MacOS/Chromium"; do
        if [ -x "$chrome" ]; then
            export VAISSEAU_CHROMIUM="$chrome"
            break
        fi
    done
fi
exec sh ./Lancer.command --client bureau --port 0 "$@"
