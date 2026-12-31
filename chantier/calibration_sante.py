"""Références et paramètres traçables. Un indice de jeu n'est pas une mesure clinique."""
JOUR=1440
# Bornes observées sur os porteurs, pas l’ensemble du squelette.
PERTE_OS_MOIS=(.010,.015)
PERTE_OS_JOUR=1000*sum(PERTE_OS_MOIS)/2/30.4375
# RAD MSL, croisière dans le vaisseau, dose absorbée (mGy/j), non dose équivalente.
RAD_CROISIERE=.48
RAD_INCERTITUDE=.08
# NASA BVAD : condensat latent corps, kg/personne/jour ; métabolique ~0,35.
EAU_LATENTE_JOUR=2.27
EAU_METABOLIQUE_JOUR=.35
# NASA-STD-3001 V2 : enveloppe température-humidité, pas seuils pathologiques.
HR_REFERENCE=.40
HR_BASSE=.25
HR_HAUTE=.75
# Paramètres restés non identifiables (indices abstraits, à calibrer par playtest).
PROVENANCE={
 "os":{"source":"https://doi.org/10.1002/jbmr.1948","statut":"intervalle observe"},
 "rad":{"source":"https://pubmed.ncbi.nlm.nih.gov/23723233/","statut":"mesure embarquee"},
 "eau":{"source":"https://ntrs.nasa.gov/citations/20210015725","statut":"reference ECLSS"},
 "humidite":{"source":"https://www.nasa.gov/reference/6-0-natural-and-induced-environments-vol-2/","statut":"enveloppe de conception"},
 "sommeil":{"source":"https://pubmed.ncbi.nlm.nih.gov/12683469/","statut":"dose-reponse qualitative"},
 "organes":{"statut":"indice de reserve, non biomarqueur"},
 "compensation":{"statut":"parametre de jeu"},
 "ceintures":{"statut":"enveloppes radiales scenarisees, pas AP9/AE9 ou GIRE"},
 "fragmentation":{"statut":"approximation phenomenologique non validee"},
}
