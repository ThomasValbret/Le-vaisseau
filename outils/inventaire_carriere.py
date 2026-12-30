"""Inventaire de conception et de raccordement, réservé au développement.

python -m outils.inventaire_carriere --json /tmp/inventaire.json
python -m outils.inventaire_carriere --markdown /tmp/inventaire.md

Une entrée dans un catalogue ne certifie pas son comportement en partie. Les
raccords évalués et les limites sont enregistrés séparément. Ce module n'est
jamais importé par une interface joueur : il contient des récits non découverts.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
REGISTRE = RACINE / 'docs/integration-carriere/registre.json'
DOCUMENTS = ('docs/a-faire/02-moteur-3d.md', 'docs/a-faire/03-monde.md',
             'docs/a-faire/04-bord-et-carriere.md', 'docs/a-faire/05-idees.md')


def _propositions() -> list[dict[str, Any]]:
    resultat = []
    for chemin in DOCUMENTS:
        section = ''
        for numero, ligne in enumerate((RACINE / chemin).read_text(encoding='utf-8').splitlines(), 1):
            if ligne.startswith('##'):
                section = ligne.lstrip('# ')
            if re.match(r'^(- |\d+\. )', ligne) or (chemin.endswith('05-idees.md') and ligne.startswith('| ') and not ligne.startswith('| Découverte')):
                texte = re.sub(r'^(- |\d+\. )', '', ligne).strip()
                if texte.startswith('|---'):
                    continue
                if texte.startswith('|'):
                    texte = ' — '.join(x.strip() for x in texte.strip('|').split('|'))
                resultat.append({'id': f'{Path(chemin).stem}:{numero}', 'texte': texte,
                                 'section': section, 'source': f'{chemin}:{numero}',
                                 'statut': 'reserve_a_rapprocher' if chemin.endswith('05-idees.md') else 'historique_a_rapprocher'})
    return resultat


def _sources_catalogue(dossier: str) -> dict[str, str]:
    sources = {}
    for p in sorted((RACINE / dossier).glob('[0-9]*.txt')):
        for i, ligne in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            if not ligne.strip() or ligne.startswith('#') or '|' not in ligne:
                continue
            valeurs = [x.strip() for x in ligne.split('|')]
            cle = valeurs[1] if dossier.startswith('objets') else valeurs[0]
            sources[cle] = f'{p.relative_to(RACINE)}:{i}'
    return sources


def inventaire() -> dict[str, Any]:
    from technologies.catalogue import TECHNOS
    from objets.catalogue import OBJETS
    from chantier.missions import MISSIONS
    from chantier.passes import HISTOIRES, SITUATIONS, DEMANDES
    from chantier.occasions import MODELES
    suivi = json.loads(REGISTRE.read_text(encoding='utf-8'))
    st = _sources_catalogue('technologies/donnees')
    so = _sources_catalogue('objets/donnees')
    # Cette projection ne génère ni partie, ni stocks, ni connaissance du capitaine.
    technos = [{'id': k, 'nom': t.nom, 'arbre': t.domaine, 'prerequis': t.requis,
                'source': st.get(k, 'technologies/generiques.py'), 'statut': 'catalogue_present',
                'objets_ouverts': [o.id for o in OBJETS.values() if any(k in g for g in o.requis)],
                'objets_ameliores': [o.id for o in OBJETS.values() if k in o.aides]}
               for k, t in sorted(TECHNOS.items())]
    objets = [{'id': k, 'nom': o.nom, 'categorie': o.type, 'prerequis': o.requis,
               'source': so[k], 'statut': 'catalogue_present',
               'implantation': o.details.get('dans') or o.details.get('place') or o.details.get('sur'),
               'regime': o.details.get('politique'), 'prix_catalogue': o.prix,
               'lecteur_a_verifier': 'objets/catalogue.py → fournisseur spécialisé de la catégorie'}
              for k, o in sorted(OBJETS.items())]
    histoires = [{'id': m['id'], 'titre': m['titre'], 'type': 'mission_ecrite', 'source': 'chantier/missions.py',
                  'raccord': 'Carriere.mission_suivante → partir → choisir → _terminer',
                  'etapes': len(m['etapes']), 'statut': 'code_present_raccord_lu'} for m in MISSIONS]
    for type_, valeurs, raccord in (
        ('passe_personnel', HISTOIRES, 'passes.histoires → se_raconter / avis / marque'),
        ('situation_personnelle', SITUATIONS, 'passes.etape → Carriere.partir → choisir → passes.appliquer'),
        ('demande_personnelle', DEMANDES, 'passes.journee → demandes → repondre → _echeances'),
        ('occasion', MODELES, 'occasions.possibles → proposer / saisir → Carriere.choisir')):
        for k, v in valeurs.items():
            titre = v.get('titre', v.get('resume', k)) if isinstance(v, dict) else v[0]
            histoires.append({'id': k, 'titre': titre, 'type': type_, 'raccord': raccord,
                              'source': 'chantier/occasions.py' if type_ == 'occasion' else 'chantier/passes.py',
                              'statut': 'code_present_raccord_lu'})
    histoires += [{'id': k, 'titre': titre, 'type': 'affaire_bord', 'source': 'chantier/vie.py',
                   'raccord': 'vie.etape → Carriere.choisir → vie.appliquer_quarts → quarts.horaire',
                   'statut': 'raccord_teste'}
                  for k, titre in (('dispute', 'Séparer deux quarts'), ('amis', 'Réunir deux quarts'))]
    propositions = _propositions()
    externes = json.loads((REGISTRE.parent / 'propositions-100.json').read_text(encoding='utf-8'))
    return {'version': 1, 'avertissement': 'Inventaire de développement, non preuve de recette exhaustive ; aucune donnée de partie.',
            'reference_initiale': suivi['reference_initiale'], 'features': suivi['features'],
            'dependances': suivi.get('dependances', []),
            'correspondances_technologies_prevues': suivi['technologies_prevues'],
            'reprises_selectives': suivi['reprises_selectives'],
            'proposition_externe': externes,
            'technologies': technos, 'objets': objets, 'histoires_codees': histoires,
            'propositions': propositions,
            'comptes': {'technologies': len(technos), 'objets': len(objets), 'histoires_codees': len(histoires),
                        'propositions_relevees': len(propositions), 'features_suivies': len(suivi['features']),
                        'entrees_proposition_externe': len(externes['entrees'])}}


def markdown(d: dict[str, Any]) -> str:
    lignes = ['# Inventaire des raccords de carrière', '', d['avertissement'], '',
              '| Ensemble | Entrées |', '|---|---:|']
    lignes += [f'| {k} | {v} |' for k, v in d['comptes'].items()]
    lignes += ['', '## Fonctionnalités et limites', '', '| Fonction | Statut | Fournisseurs / limite |', '|---|---|---|']
    for f in d['features']:
        lignes.append(f"| {f['nom']} | {f['statut']} | {', '.join(f['sources'])} — {f['limite']} |")
    lignes += ['', '## Ordre des dépendances — critères limités, pas clôture générale', '',
               '| Lot | Dépend de | Statut | Critère et limite |', '|---|---|---|---|']
    for x in d.get('dependances', []):
        lignes.append(f"| {x['id']} — {x['nom']} | {', '.join(x['depend_de']) or 'aucun'} | {x['statut']} | {x['critere']} {x['limite']} |")
    lignes += ['', '## Technologies prévues : correspondances, pas doublons', '']
    for t in d['correspondances_technologies_prevues']:
        lignes.append(f"- **{t['idee']}** : {', '.join(t['technologies'])} — {t['limite']}")
    lignes += ['', '## Catalogue proposé dans la PR 100 — suivi de chaque entrée', '',
               'La présence ci-dessous ne signifie pas adoption. Les reprises adaptées et testées sont signalées par entrée ; les autres restent ouvertes ou incompatibles telles quelles.', '']
    for e in d['proposition_externe']['entrees']:
        lignes.append(f"- `{e['type']}:{e['id']}` — {e['nom']} ; `{e['cible_naturelle']}` ; **{e['statut']}**. {e['raison']} [Source]({e['source']}).")
    lignes += ['', '## Toutes les histoires du corpus de code relevé', '']
    for h in d['histoires_codees']:
        titre = str(h['titre']).replace('\n', ' ')
        lignes.append(f"- `{h['type']}:{h['id']}` — {titre}. Source : `{h['source']}`. {h['statut']}.")
    lignes += ['', '## Réserve et demandes historiques — pas un certificat d’absence actuelle', '']
    for p in d['propositions']:
        lignes.append(f"- `{p['id']}` [{p['statut']}] **{p['section']}** — {p['texte']} (`{p['source']}`).")
    lignes += ['', 'Le JSON contient chaque technologie, ses prérequis, ses objets associés et la catégorie/source de chaque objet.']
    return '\n'.join(lignes) + '\n'


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--json', type=Path)
    p.add_argument('--markdown', type=Path)
    a = p.parse_args(); d = inventaire()
    if a.json:
        a.json.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if a.markdown:
        a.markdown.write_text(markdown(d), encoding='utf-8')
    if not (a.json or a.markdown):
        print(json.dumps(d['comptes'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
