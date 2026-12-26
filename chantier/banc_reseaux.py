"""Banc hors carrière : un réservoir, une vanne, un consommateur.

N'importe ni *La Parole*, ni la carrière, ni Qt.
"""

from .reseaux import Reseau


def exemple_reservoir_vanne():
    reseau = Reseau()
    cuve = reseau.ajouter_port("cuve", "liquide", debit_max=2.0)
    vanne_e = reseau.ajouter_port("vanne", "liquide", debit_max=2.0)
    vanne_s = reseau.ajouter_port("vanne", "liquide", debit_max=2.0)
    machine = reseau.ajouter_port("machine", "liquide", debit_max=2.0)
    reseau.ajouter_segment("conduite", "liquide", cuve, vanne_e, 1.5, 0.04, 3.2, materiau="acier", debit_max=1.5)
    lien = reseau.relier(vanne_e, vanne_s)
    reseau.ajouter_segment("conduite", "liquide", vanne_s, machine, 0.8, 0.04, 1.7, materiau="acier", debit_max=1.5)
    stocks = {cuve: 10.0, machine: 0.0, machine + ":capacite": 4.0}
    pris = reseau.transferer(cuve, machine, 3.0, stocks)
    reseau.ouvrir(lien, False)
    bloque = reseau.transferer(cuve, machine, 1.0, stocks)
    return {
        "reseau": reseau,
        "stocks": stocks,
        "pris": pris,
        "bloque": bloque,
        "masse_kg": reseau.masse_kg(),
    }


def exemple_treuil_conteneur():
    """Un treuil déplace un conteneur. La réaction reste sur le support : l'ensemble fermé n'accélère pas."""
    force = 200.0
    masse_conteneur = 400.0
    masse_support = 1000.0
    return {
        "force_conteneur": force,
        "force_support": -force,
        "acceleration_conteneur": force / masse_conteneur,
        "acceleration_ensemble": (force - force) / (masse_conteneur + masse_support),
    }


def exemple_consommateur_alimente():
    reseau = Reseau()
    source = reseau.ajouter_port("source", "electricite", debit_max=10.0)
    charge = reseau.ajouter_port("charge", "electricite", debit_max=10.0)
    cable = reseau.ajouter_segment("cable", "electricite", source, charge, 2.0, 0.008, 0.4, materiau="cuivre", debit_max=8.0)
    avant = reseau.relies(source, charge)
    reseau.detruire_segment(cable)
    apres = reseau.relies(source, charge)
    return {"avant": avant, "apres": apres, "diametre_m": 0.008}
