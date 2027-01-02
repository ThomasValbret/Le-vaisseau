#!/bin/sh
cd "$(dirname "$0")" || exit 1
for python in python3.12 python3; do
    if "$python" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null; then
        exec "$python" outils/lancer_qt.py "$@"
    fi
done
echo 'Installez Python 3.12 puis relancez Le Vaisseau.'
exit 1
