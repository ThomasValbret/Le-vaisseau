"""Ceux qui partent pour vivre entre eux, selon leurs principes : communautés religieuses, militantes, solitaires.

Chaque monde n'en compte que quelques-unes, et il s'en fonde rarement. Une communauté dit ce à quoi elle tient
(les clés de technologies/principes.py). De là viennent les techniques qu'elle refuse, et la façon dont elle se protège.
Une foi compte des millions de croyants qui vivent autrement : ce sont ici quelques milliers de personnes qui ont choisi de partir.
"""

from dataclasses import dataclass

from technologies.catalogue import TECHNOS
from technologies.principes import PRINCIPES, accepte

from . import ames as A
from . import habitats as B
from .catalogue import de_ville
from .plans import NATURES, cout, natures_possibles


@dataclass(frozen=True)
class Communaute:
    id: str
    nom: str          # « une communauté … »
    genre: str        # culte ou cite
    camp: str
    principes: tuple
    armes: str        # aucune (des murs, rien qui blesse) ou permises
    solitude: int     # de 0 à 100 : besoin d'être loin des autres
    objectif: str
    valeurs: dict
    idee: str
    villes: tuple


# id | nom | genre | camp | principes | armes | solitude | objectif | valeurs | ce qui les réunit | noms de villes
TABLE = """
temoins | de Témoins de Jéhovah | culte | Humanistes | sang non_violence | aucune | 35 | prier | vie=50 verite=50 temps=40 | étudier ensemble, sans prendre part aux guerres ni aux votes | Béthel, Salle-du-Royaume, Bonne-Nouvelle
mormons | mormone | culte | Essaimeurs | naissance vie_creee | permises | 45 | peupler | temps=60 partage=30 essor=30 | des familles nombreuses, un an de vivres en réserve, et le registre de tous les ancêtres | Déseret, Nouvelle-Sion, Ruche
bouddhistes | bouddhiste | culte | Gardiens | non_violence | aucune | 60 | prier | vie=80 ecologie=40 temps=50 | s'asseoir, respirer, ne nuire à rien | Lotus, Grande-Paix, Rive-Claire
jains | jaïne | culte | Gardiens | non_violence nature sobriete | aucune | 55 | prier | vie=90 ecologie=70 | ne blesser aucun être, si petit soit-il | Ahimsa, Pas-Léger
quakers | quaker | culte | Humanistes | non_violence verite | aucune | 25 | accueillir | vie=60 verite=70 partage=40 | le silence, puis chacun parle s'il a quelque chose à dire | Assemblée-Claire, Maison-des-Amis
amish | amish | culte | Humanistes | sobriete corps_intact non_violence | aucune | 70 | peupler | corps=-70 temps=60 partage=40 | n'employer que ce que l'on sait réparer soi-même | Terre-Lente, Lanterne
monastere | de moines et de moniales catholiques | culte | Humanistes | naissance vie_creee mort | aucune | 75 | prier | temps=70 partage=40 vie=40 | une règle, des heures, un travail | Clairvaux-Haut, Angélus, Notre-Dame-du-Vide
orthodoxes | orthodoxe | culte | Humanistes | mort naissance corps_intact | permises | 65 | prier | temps=80 corps=-30 | des icônes, de l'encens, et des chants qui n'ont pas changé | Saint-Serge, Coupole
evangeliques | évangélique | culte | Essaimeurs | naissance vie_creee | permises | 20 | accueillir | essor=30 partage=20 | une assemblée qui chante, et la porte ouverte | Jourdain, Réveil
musulmans | musulmane | culte | Fédéralistes | vie_creee partage | permises | 20 | peupler | partage=45 temps=40 vie=30 | cinq prières par jour, calculées pour un autre ciel, et des prêts sans intérêt | Médina-Haute, Croissant, Source-du-Jour
soufis | soufie | culte | Humanistes | verite sobriete | aucune | 55 | prier | verite=50 vie=50 | tourner, se taire, recommencer | Sept-Vallées, Simorgh
juifs | juive | culte | Fédéralistes | esprit_humain verite | permises | 20 | etudier | verite=50 temps=60 partage=30 | étudier, discuter, et s'arrêter un jour sur sept | Beth-Midrash, Shabbat, Mille-Pages
hindous | hindoue | culte | Gardiens | nature vie_creee | permises | 30 | prier | ecologie=45 temps=60 | un temple au centre, et une fête pour chaque lune | Ganga-Neuve, Mandir
sikhs | sikhe | culte | Humanistes | corps_intact partage | permises | 15 | accueillir | partage=65 vie=40 liberte=20 | une cuisine où n'importe qui mange, et le devoir de défendre les faibles | Langar, Kartarpur-le-Haut
taoistes | taoïste | culte | Gardiens | nature sobriete | aucune | 70 | prier | ecologie=60 liberte=40 | suivre la pente de l'eau | Vallée-Creuse, Dix-Mille-Choses
shinto | shintoïste | culte | Gardiens | nature | permises | 35 | prier | ecologie=65 temps=50 | chaque rocher a droit à un salut | Torii, Premier-Rocher
bahais | baha'ie | culte | Fédéralistes | unite verite | aucune | 15 | accueillir | partage=45 verite=40 | une seule humanité, et une seule langue de plus | Neuf-Portes, Unité
animistes | de peuples autochtones | culte | Gardiens | nature partage | permises | 50 | peupler | ecologie=70 partage=50 temps=50 | tenir une terre pour ceux qui viendront, comme on l'a tenue pour nous | Première-Terre, Sept-Générations
anarchistes | anarcho-autonome | cite | Autonomistes | ni_maitre partage vie_privee | permises | 45 | peupler | liberte=90 partage=65 | ni chef, ni police, ni serrure ; tout se décide en assemblée | Zone-Libre, Noir-et-Rouge, Sans-Chef
libertariens | libertarienne radicale | cite | Compagnies | propriete ni_maitre vie_privee | permises | 50 | commercer | liberte=85 partage=-85 | aucun impôt, aucun registre ; même l'air a un contrat | Main-Invisible, Contrat, Zéro-Taxe
survivalistes | survivaliste | cite | Autonomistes | sobriete propriete vie_privee | permises | 85 | garder | liberte=60 partage=-40 | se préparer à ce que plus personne ne réponde | Dernier-Abri, Réserve
decroissants | décroissante | cite | Gardiens | nature sobriete partage | aucune | 45 | peupler | ecologie=85 partage=50 essor=-40 | peser ce que l'on prend, et le rendre | Demi-Mesure, Assez
cooperateurs | coopérative | cite | Autonomistes | partage | permises | 10 | produire | partage=75 liberte=35 | un travail, une voix | Phalanstère, Commun-Accord
pacifistes | pacifiste | cite | Humanistes | non_violence danger | aucune | 30 | accueillir | vie=85 liberte=30 | d'anciens soldats, pour la plupart | Soc, Colombe
refuzniks | sans machines pensantes | cite | Humanistes | machine_juge esprit_humain sobriete | permises | 55 | peupler | corps=-60 verite=40 | aucune décision que personne n'ait prise | Main-Nue, Débranchée
metamorphes | de corps transformés | cite | Transhumanistes | vie_privee | permises | 40 | etudier | corps=90 liberte=50 | chacun choisit sa forme, et en change | Mille-Formes, Seconde-Mue
veilleurs_ia | qui vit avec ses machines comme avec des voisins | cite | Transhumanistes | verite | aucune | 35 | etudier | corps=60 partage=30 | les machines y votent, et l'on dit que l'une d'elles a perdu | Semblable, Double-Voix
ermites | d'ermites | cite | Gardiens | vie_privee sobriete | aucune | 100 | prier | liberte=50 temps=60 | habiter le même rocher, et ne se parler qu'une fois l'an | Grand-Silence, Plus-Loin
"""


def _lire():
    for ligne in TABLE.strip().splitlines():
        x = [c.strip() for c in ligne.split("|")]
        yield Communaute(x[0], x[1], x[2], x[3], tuple(x[4].split()), x[5], int(x[6]), x[7], {k: int(v) for k, v in (c.split("=") for c in x[8].split())}, x[9], tuple(v.strip() for v in x[10].split(",")))


COMMUNAUTES = {c.id: c for c in _lire()}
AU_DEPART, PAR_AN = 0.16, 0.07  # chance de chacune au départ ; chance qu'il s'en fonde une nouvelle dans l'année


def refus(id_):
    """Les techniques dont cette communauté ne veut pas."""
    return [t for t in TECHNOS if not accepte(COMMUNAUTES[id_].principes, t)]


def fonder(s, m, r, id_, depart=False):
    """Un organisme naît, et bâtit sa ville là où son besoin de solitude le mène. Rend l'habitat, ou None."""
    from .volontes import acte_fondateur, naissance
    x, corps, choix = COMMUNAUTES[id_], B.generer(s["graine"]), []
    for c in corps.values():
        natures = [n for n in natures_possibles(c) if c.id != "terre" or x.solitude < 60]
        if natures and B.occupes(s, c.id) < (1 if x.solitude >= 60 else B._place(c, s)) and s["astres"][c.id]["statut"] != "réserve":
            choix.append((c, max(natures, key=lambda n: (NATURES[n].confort + 20 * (x.camp in NATURES[n].camps) + r.uniform(0, 25), n)), B.portee(abs(c.ua - 1), x.solitude)))
    if not choix:
        return None
    c, nature, _ = r.choices(choix, [k for *_, k in choix])[0]
    ville = r.choice(x.villes)
    if ville in {h["nom"] for h in s["habitats"].values()} | set(s["ruines"]):
        ville += "-la-Neuve"
    def effectif():
        return r.uniform(0.4, 9) * (0.15 if x.solitude > 90 else 1)

    # Les communautés du départ précèdent le suivi démographique. Garder leur
    # ordre de tirage. Ensuite, vérifier les départs avant de créer une maison.
    if not depart:
        population = round(effectif(), 2)
        if population > s["population"]["Terre"] * 1000:
            return None
    o = naissance(s, m, r, x.genre, c.region, x.camp, {v: x.valeurs.get(v, 0) for v in A.VALEURS}, None, f"la Communauté {de_ville(ville)}")
    s["orgs"][o] |= {"principes": list(x.principes), "solitude": x.solitude, "but": x.objectif}
    s["orgs"][o]["culture"] |= {k: float(v) for k, v in x.valeurs.items()}
    h = B.fonder(s, m, r, c.id, nature, o, effectif() if depart else population, objectif=x.objectif, budget=cout(c, nature) * r.uniform(0.8, 1.6), communaute=id_)
    y = s["habitats"][h]
    y |= {"nom": ville, "loge": round(max(y["loge"], y["population"] * 1.3), 1)}
    if c.region != "Terre":
        s["population"][c.region] += y["population"] / 1000
        s["population"]["Terre"] -= y["population"] / 1000
    if depart:
        y["ne"] = -r.randint(12, 420)
    else:
        texte = f"une communauté {x.nom} s'installe {B.lieu(c, nature)} et fonde {ville} : {x.idee}"
        acte_fondateur(s, m, o, "communaute", texte, qui=o, habitat=h, corps=c.id, population=y["population"])
    return h


def nouveau(s, m, r):
    """Quelques-unes seulement, différentes à chaque partie."""
    for id_ in COMMUNAUTES:
        if r.random() < AU_DEPART:
            fonder(s, m, r, id_, True)


def avancer(s, m, r):
    """Rarement, quelques milliers de personnes s'en vont. Plus souvent quand on les y aide, ou quand on les chasse."""
    pays = [o for o in s["pouvoir"].values() if "refuges" in s["orgs"][o].get("politiques", ())]
    chasse = [o for o in s["pouvoir"].values() if {"laicite", "foi_officielle"} & set(s["orgs"][o].get("politiques", ()))]
    if r.random() < PAR_AN / 12 * (1 + len(pays) + 0.7 * len(chasse)):
        la = {h.get("communaute") for h in s["habitats"].values()}
        libres = [c for c in COMMUNAUTES if c not in la] or list(COMMUNAUTES)
        fonder(s, m, r, r.choice(libres))


assert all(set(c.principes) <= set(PRINCIPES) and set(c.valeurs) <= set(A.VALEURS) and c.armes in ("aucune", "permises") for c in COMMUNAUTES.values())
