# S3 · Lecteur des versions effectivement reçues

Session `LV-TEMOIGNAGES-20261229-6f3c91a2`, lot OW‑012. Branche
`codex/s3-ow012-receptions-6f3c91a2` sur `main@393aa9ca7c4d3b20e2ead865a57563beea3709c4`,
arbre de base `26832ab8f3a7f5b564d0c14dba5cc2a9f94a2fb3`. Le lot repart de
#131 et reprend #130, qui modifie uniquement le guide des technologies.

## Contrat pour S5

`chantier.receptions_evenements.versions_recues(c, *, lieu=None, fait=None)`
renvoie une liste de pièces accessibles, dans l’ordre des dates de réception.
Sans pièce accessible, le résultat est `[]`. Le filtre `lieu` porte sur le
lieu rapporté et `fait` sur l’identifiant du fait cité par la nouvelle. Une
controverse sélectionnée par le monde peut donner zéro, une ou plusieurs
versions accessibles.

```python
[{
    "reference": {"nouvelle": 42, "fait": 99, "lieu": "Mars", "reception": 21600},
    "contenu": "Tout serait faux : « Sinistre du témoin de réception ».",
    "provenance": {"source": "arsia", "canal": "à quai"},
    "date_reception": 21600,
    "destinataire": "bord:coque-bord-1",
    "contredit": [],
}]
```

Le numéro de nouvelle et le numéro de fait de cet exemple sont illustratifs.
Le texte, la source et la date sont des instantanés enregistrés au retour de
`societe.reseau.avancer` dans `Carriere._un_jour`, lorsque `_a_bord`
vient d’attester la réception. Une consultation sept secondes plus tard garde
`21600`. Le bord archive les versions successives et le contenu initial
subsiste après leur contradiction ou l’expiration de la nouvelle en circulation.

La référence institutionnelle est liée à la coque actuelle. Après relève,
son nouveau titulaire apte peut consulter ces pièces. Pour une remise privée
attestée, appeler `temoignages.recevoir_document_prive` avec le fournisseur
`receptions_evenements.FOURNISSEUR`, la nature
`receptions_evenements.NATURE` et une référence de la même forme. Le registre
personnel applique les droits du destinataire persistant. Pour une copie remise,
`reference.reception` désigne la réception de la version de référence et
`date_reception` date la remise individuelle. Une réception institutionnelle
ne déclenche aucune remise individuelle.

Un démenti reçu comme tel peut porter les références qu’il contredit dans
`contredit`. Il reste une pièce datée et attribuée. Un démenti interne au
monde, ou son existence dans une nouvelle jamais parvenue à bord, ne change
pas la projection. Une remise textuelle individuelle apporte les métadonnées
que son fournisseur a effectivement enregistrées.

Le lot couvre les nouvelles qui citent un fait et les remises individuelles
enregistrées par ce fournisseur. L’ancien cache du réseau reste utilisable
pour ses lecteurs historiques. Une trace au mois sans pièce datée ne permet
pas de restituer un reçu à la seconde. La lecture aboutit uniquement sur des
pièces présentes dans le registre. Aucun journal, rapport ou reçu n’est écrit
au moment de la consultation.

## Recette

```sh
PYTHONHASHSEED=42 QT_QPA_PLATFORM=offscreen python -m unittest -v tests.test_receptions_evenements
```

Les témoins reprennent les cas S0/S5 avec trois controverses et une seule
version reçue. Le test du raccord mensuel isole l’avancement social et appelle
le vrai `_a_bord`. Les autres tests contrôlent le lecteur avant réception,
après sept secondes, après relève et après export/import, ainsi que l’arrivée
d’une seconde version et d’un démenti. Le témoin privé crée une remise explicite
comme le témoin S0. Les résultats d’affichage de `evenements Mars` relèvent du
raccord S5.

## Passation

S5 peut remplacer les récits dérivés de la controverse par les résultats du
lecteur, en conservant la date portée par la pièce. Dans une fixture qui appelle
`_a_bord` directement, traiter son retour par `attester_reception`, comme
le fait la carrière au retour de `reseau.avancer`. S0 tient la composition.
Le moteur social, le registre d’occurrences, le stockage S7, le contrôleur
et les notices de consultation restent hors de ce delta.

[Contrat transmis sur #7](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8269467815) · [Critères de réception S0](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8262684322) · [Contre-épreuve S5](https://github.com/ThomasValbret/Le-vaisseau/pull/7#issuecomment-8263301962)
