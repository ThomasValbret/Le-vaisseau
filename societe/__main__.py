"""Observer le système solaire sans vaisseau : python3 -m societe [graine] [années] [commande]

python3 -m societe 7 5                      les organisations après 5 ans
python3 -m societe 7 5 organisations Mars   celles d'un lieu
python3 -m societe 7 5 organisation Miroir  une fiche
python3 -m societe 7 5 personnalites Mars   capitaines d'industrie, savants, élus ; puis personnalite NOM
python3 -m societe 7 5 astres               le système solaire et ses gisements ; puis astre NOM
python3 -m societe 7 5 habitats             où l'on vit, et chez qui ; puis habitat NOM
python3 -m societe 7 5 factions Ceinture    qui tient chaque lieu et ce qu'il a en réserve ; puis faction NOM
python3 -m societe 7 5 trafic Lune         ce qui va et vient : lignes courtes, longues routes, convois
python3 -m societe 7 5 flux Ceinture        ressources, humains et fiabilité, vus d'un lieu
python3 -m societe 7 5 ondes                qui sature les réseaux, et ce qui passe entre les mondes
python3 -m societe 7 5 depeches Mars        ce qui y attend un garant humain
python3 -m societe 7 5 enjeux               ce qui compte en ce moment, et jusqu'à quand on peut agir
python3 -m societe 7 5 evenements Mars      ce qui s'y passe, qui paierait, et qui s'y oppose
python3 -m societe 7 5 populations Mars     comment vont les gens : santé, confiance, colère
python3 -m societe 7 5 politiques Mars      lois et mesures en place ; puis politique [NOM] pour les deux arbres
python3 -m societe 7 5 doctrines Mars        la ligne de qui gouverne ; puis doctrine [NOM] pour savoir qui se tient où
python3 -m societe 7 5 querelles            les techniques qui divisent
python3 -m societe 7 5 communautes          ceux qui sont partis vivre selon leurs principes
python3 -m societe 7 5 arsenaux             les armes qu'aucun marchand ne suffit à vendre, et qui en détient
python3 -m societe 7 5 recherche            ce qui presse ou freine les découvertes
python3 -m societe 7 5 concevoir Compagnies extraire Cérès 80   un habitat sur mesure
python3 -m societe 7 5 chronique Mars       tout ce qui s'est passé, et ce que Mars en a entendu
"""

import sys

from chantier import histoire as H
from technologies.monde import Monde
from technologies.partie import Arbre

from . import ecrans as E
from . import reseau as R
from .catalogue import LIEUX


def principal(args):
    graine, annees, commande, *reste = args + ["1", "5", "organisations"][len(args):]
    mots = " ".join(reste)
    lieu = mots if mots in LIEUX else None
    if not annees.isdigit() or int(annees) > 100 or commande not in (*E.LISTES, *E.FICHES, "flux", "chronique") or mots and commande not in E.FICHES and not lieu:
        sys.exit(__doc__)
    m, monde = H.nouveau(graine), Monde(Arbre(graine))
    s = R.nouveau(m, monde)
    for _ in range(12 * int(annees)):
        monde.avancer()
        H.entrer_dans_l_ere(m, monde.effets())
        H.avancer(m)
        entendu = R.avancer(s, m, monde, lieu or "Terre")
        if commande == "chronique":
            faits = [n for n in m["faits"] if n["mois"] == m["mois"]]
            if faits or entendu:
                print(H.date(m["mois"]).upper())
            for n in faits:
                print(f"  fait [{n['id']}] {H.texte(m, n)}")
            for _, texte in entendu:
                print(f"  entendu · {texte}")
    if commande != "chronique":
        print(E.flux(s, m, lieu or "Terre") if commande == "flux" else E.ecran(s, m, commande, mots))


if __name__ == "__main__":
    principal(sys.argv[1:])
