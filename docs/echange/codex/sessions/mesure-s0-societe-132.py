import json
import sys
import unittest
from unittest.mock import patch

from tests.test_societe import Flux


def mesure(societe):
    rendu = json.dumps(societe)
    enjeux = societe["enjeux"]
    tailles = sorted(
        ((len(json.dumps(valeur)), cle) for cle, valeur in societe.items()),
        reverse=True,
    )
    print(
        f"graine={societe['graine']} total={len(rendu)} "
        f"enjeux={len(json.dumps(enjeux))} "
        f"occurrences={len(enjeux.get('occurrences', {}))} "
        f"postes={tailles[:7]}",
        flush=True,
    )
    return rendu


# Le test et son seuil restent intacts. On ajoute la mesure des postes sérialisés.
with patch("tests.test_societe.json", dumps=mesure):
    test = Flux("test_vingt_ans_sans_blocage")
    resultat = unittest.TextTestRunner(verbosity=2).run(
        unittest.TestSuite([test])
    )
sys.exit(not resultat.wasSuccessful())
