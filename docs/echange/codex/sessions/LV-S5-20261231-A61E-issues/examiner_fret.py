"""Comparer les trois départs depuis la décision commune et contrôler les traces de relecture."""

import json
from pathlib import Path

from bilan import csvf

base = Path(__file__).parent
traces = [
    [json.loads(x) for x in (base / f"fret{i}.log").read_text(encoding="utf-8").splitlines()] for i in range(4)
]
assert len({tr[0]["pid"] for tr in traces}) == 4
rows = []
for i, tr in enumerate(traces[1:], 1):
    a = tr[0]
    b = tr[-1]
    cles = [
        "instant",
        "lieu",
        "decision",
        "vol",
        "argent",
        "service",
        "courriers",
        "contact",
        "journal",
        "confiance",
    ]
    assert all(a[k] == traces[0][-1][k] and b[k] == tr[-2][k] for k in cles)
    assert a["instant"] == 345600 and a["decision"] and not b["vol"] and not b["decision"] and b["courriers"] == 1
    assert b["lieu"] == "Lune" and any("promu" in t for _, t in b["journal"])
    assert b["argent"] - a["argent"] == [490, 490, 318][i - 1]
    assert b["contact"] == {"o48": [5, 5, 2][i - 1]}
    assert sum("Impact en " in t for _, t in tr[2]["journal"]) == int(i == 2)
    rows.append(
        [
            i,
            tr[1]["texte"],
            a["instant"],
            b["instant"],
            b["argent"] - a["argent"],
            b["argent"],
            b["contact"]["o48"],
            b["service"],
            b["courriers"],
        ]
    )
print("Écart choix 1 et 2 en secondes", rows[0][3] - rows[1][3])
csvf(
    "fret.csv",
    rows,
    [
        "N°",
        "Action",
        "Instant de décision",
        "Instant final",
        "Indemnité",
        "Solde",
        "Contact",
        "Service",
        "Courriers",
    ],
)
