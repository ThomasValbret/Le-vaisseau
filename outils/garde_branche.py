"""Contrôle ponctuel et en lecture seule des sources d'une session d'agent.

À exécuter avant/après un lot de tests et avant publication. Une identité
textuelle n'autorise jamais un SHA inattendu. Ce n'est ni une signature
cryptographique, ni un verrou serveur, ni un historique de tous les push.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys


class Divergence(RuntimeError):
    """Les sources ne correspondent plus aux références examinées."""


def _git(racine: Path, *args: str) -> str:
    try:
        retour = subprocess.run(
            ['git', '-C', str(racine), *args], capture_output=True,
            text=True, timeout=30, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Divergence('Git inaccessible : contrôle impossible, ne pas publier.') from exc
    if retour.returncode:
        # Ne pas recopier stderr : une URL distante peut contenir un secret.
        raise Divergence(f'Git {args[0]} a échoué ({retour.returncode}) : ne pas publier.')
    return retour.stdout.strip()


def _sha(valeur: str) -> None:
    if not re.fullmatch(r'[0-9a-f]{40}', valeur):
        raise Divergence('Une empreinte Git SHA-1 complète est requise.')


def controler(racine: Path, branche: str, attendu: str, arbre: str,
              *, session: str, distant: str = 'origin',
              base_attendue: str | None = None) -> dict:
    """Exiger un arbre local propre et des têtes distantes exactes.

    ``attendu`` est la tête distante examinée, pas nécessairement HEAD :
    le commit local à publier peut en être un descendant. Le reçu indique
    séparément commit local, arbre testé et références distantes.
    """
    _sha(attendu)
    _sha(arbre)
    if not session.strip() or not distant or distant.startswith('-'):
        raise Divergence('Session ou distant invalide.')
    ref = 'refs/heads/' + branche
    _git(racine, 'check-ref-format', ref)
    cibles = {ref: attendu}
    if base_attendue is not None:
        _sha(base_attendue)
        if ref == 'refs/heads/main' and attendu != base_attendue:
            raise Divergence('Deux valeurs attendues différentes pour main.')
        cibles['refs/heads/main'] = base_attendue
    if _git(racine, 'status', '--porcelain', '--untracked-files=normal'):
        raise Divergence('Copie de travail modifiée ou fichiers non suivis : ne pas publier.')
    commit = _git(racine, 'rev-parse', 'HEAD')
    if _git(racine, 'rev-parse', 'HEAD^{tree}') != arbre:
        raise Divergence('Arbre local différent de l’arbre testé : ne pas publier.')
    texte = _git(racine, 'ls-remote', '--refs', '--exit-code', distant, *cibles)
    vues = {}
    for ligne in texte.splitlines():
        morceaux = ligne.split()
        if len(morceaux) != 2 or morceaux[1] in vues:
            raise Divergence('Réponse distante ambiguë : ne pas publier.')
        sha, nom = morceaux
        _sha(sha)
        vues[nom] = sha
    if vues != cibles:
        raise Divergence('Référence distante absente ou modifiée : examiner les nouveaux commits, ne pas publier.')
    # Contrôler aussi les modifications locales survenues pendant la lecture réseau.
    if (_git(racine, 'rev-parse', 'HEAD') != commit
            or _git(racine, 'status', '--porcelain', '--untracked-files=normal')):
        raise Divergence('Sources locales modifiées pendant le contrôle : ne pas publier.')
    return {
        'session': session, 'date_utc': datetime.now(timezone.utc).isoformat(),
        'commit_local': commit, 'arbre_local': arbre, 'references_distantes': vues,
        'resultat': 'identique_aux_attentes',
        'portee': 'contrôle ponctuel ; aucune authentification des auteurs ni verrou serveur',
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--racine', type=Path, default=Path('.'))
    p.add_argument('--branche', required=True)
    p.add_argument('--attendu', required=True)
    p.add_argument('--arbre', required=True)
    p.add_argument('--session', required=True)
    p.add_argument('--distant', default='origin')
    p.add_argument('--base-attendue')
    p.add_argument('--recu', type=Path, help='Nouveau reçu JSON hors de la copie de travail.')
    args = p.parse_args(argv)
    try:
        racine = Path(_git(args.racine, 'rev-parse', '--show-toplevel')).resolve()
        if args.recu and args.recu.resolve().is_relative_to(racine):
            raise Divergence('Le reçu doit rester hors de la copie de travail contrôlée.')
        preuve = controler(racine, args.branche, args.attendu, args.arbre,
                           session=args.session, distant=args.distant,
                           base_attendue=args.base_attendue)
        texte = json.dumps(preuve, ensure_ascii=False, indent=2) + '\n'
        if args.recu:
            # Ne jamais écraser un reçu antérieur, même quand les SHA sont identiques.
            with args.recu.open('x', encoding='utf-8') as sortie:
                sortie.write(texte)
        print(texte, end='')
        return 0
    except (Divergence, OSError) as exc:
        print(f'ARRÊT : {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
