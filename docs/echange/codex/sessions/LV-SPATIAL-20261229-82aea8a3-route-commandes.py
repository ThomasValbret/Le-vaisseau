"""Comparer aussi les deux découpages publics, avec et sans reprise à +1 s."""
from pathlib import Path
from runpy import run_path

mesure = run_path(str(Path(__file__).with_name("LV-SPATIAL-20261229-82aea8a3-route-mesure.py")))
source = mesure["partir"]("garant")
mesurer, comparer = mesure["mesurer"], mesure["comparer"]
direct = mesurer(source, None, False, False)
coupe = mesurer(source, None, True, False)
reprise = mesurer(source, None, True, True)
print("Commande entière contre coupure à +1 s")
comparer(direct, coupe)
print("Coupure avec reprise contre même coupure sans reprise")
comparer(reprise, coupe)
