"""Les organisations et les flux, en texte. Partagé par la partie et par python3 -m societe."""

from chantier import histoire as H
from technologies.catalogue import TECHNOS
from technologies.principes import PRINCIPES, heurts

from . import ames as A
from . import arsenal as W
from . import communautes as C
from . import depeches as D
from . import habitats as B
from . import enjeux as J
from . import entorses as EN
from . import evenements as V
from . import factions as FA
from . import ondes as O
from . import doctrines as DO
from . import politiques as P
from . import programmes as PG
from . import servitude as SV
from . import trafic as TR
from . import querelles as Q
from . import recherche as K
from . import reseau as R
from .catalogue import DEPUIS, FACTION, GENRES, LIEUX, OU, au, chercher, de, distance, jours, minutes, org, trouver
from .pieces import ACTIVITES, EQUIPEMENTS, MACHINES, PIECES, TRAVAIL, USURES, acces, equipements_voulus, pieces_d_installation
from .plans import DEFENSES, OBJECTIFS, concevoir, force
from .systeme import generer, lieu as sur


def _duree(mn):
    return "immédiat" if not mn else f"{mn * 60:.1f} s".replace(".", ",") if mn < 1 else f"{mn:.0f} min"


def organisations(s, lieu=None):
    lignes = []
    for l in [lieu] if lieu else LIEUX:
        lignes.append(f"{l.upper()} : {len(au(s, l))} organisations")
        gouverne = s["pouvoir"].get(FACTION.get(l))
        for o in sorted(au(s, l), key=lambda o: -s["orgs"][o]["influence"])[:None if lieu else 6]:
            x = org(s, o)
            lignes.append(f"  {s['orgs'][o]['influence']:3.0f}  {H.maj(x.nom):38} {GENRES[x.genre].nom:20} {x.camp}{'   au pouvoir' if o == gouverne else ''}")
    return "\n".join(["Influence de 0 à 100. Détail : organisations LIEU, organisation NOM.", *lignes])


def _gens(milliers):
    n = milliers * 1000
    return f"{n / 1e6:.1f} millions d'habitants".replace(".", ",") if n >= 2e6 else f"{round(n):_} habitants".replace("_", " ")


def _penche(valeurs):
    """Ce qui est respecté, et ce qui ne l'est pas."""
    groupes = {}
    for v, x in valeurs.items():
        groupes.setdefault(A.degre(x), []).append(A.VALEURS[v][0])
    return [f"    {d:12} {', '.join(groupes[d])}" for d in ("beaucoup", "assez", "peu", "pas du tout") if d in groupes]


# Qui peut entrer, quand ce n'est pas tout le monde.
ENTREE = {"libre": "", "scaphandre": "   [en scaphandre]", "trappe": "   [par une trappe, pour réparer]", "machines": "   [machines seulement]"}


def _machines(auto):
    return "entièrement automatique" if auto >= 95 else "surtout tenu par des machines" if auto >= 60 else "tenu par des humains et des machines" if auto >= 25 else "tenu par des humains"


def _site(s, g):
    fini, total = sum(g["bati"].values()) + sum(g["rate"].values()), sum(g["besoin"].values())
    nom, a = B.NATURES[g["nature"]].nom, B.nom_de(s, g["proprio"])
    if g["phase"] == "équipe":
        return f"{nom}, pour {a} : une équipe humaine vérifie et répare avant l'accueil"
    if g["doctrine"] == "mains":
        return f"{nom}, pour {a} : des pionniers bâtissent à la main, {fini} pièces sur {total}"
    return f"{nom}, pour {a} : les machines annoncent {fini} pièces sur {total}, non vérifiées. Consigne : {B.DOCTRINES[g['doctrine']][0]}"


def _connus(s):
    """Les habitats dont l'existence est publique."""
    return [h for h in s["habitats"].values() if not h.get("secret")]


def _biens(s, a):
    """Tout ce que possède quelqu'un, une ligne par astre."""
    corps, par = generer(s["graine"]), {}
    for h in _connus(s):
        if h["proprio"] == a:
            par.setdefault(h["corps"], []).append(f"{h['nom']} ({B.NATURES[h['nature']].nom})")
    for i in s["infras"].values():
        if i["proprio"] == a:
            par.setdefault(i["corps"], []).append(B.nommer(i))
    for g in s["sites"].values():
        if g["proprio"] == a and not g.get("secret"):
            par.setdefault(g["corps"], []).append("un site en cours d'aménagement")
    for p in s["chantiers"]:
        if p["proprio"] == a and p.get("objectif") != "cacher":
            par.setdefault(p["corps"], []).append(f"{_projet(p)} en chantier jusqu'en {H.date(p['fin'])}")
    return [f"    {sur(corps[c])} : {', '.join(x)}" for c, x in par.items()]


def _projet(p):
    if p["quoi"] == "infra":
        return B.nommer({"type": p["type"], "ressource": p["ressource"]})
    return {"installer": "agrandissement d'une installation", "agrandir": "nouveau quartier", "habitat": "nouvelle ville"}[p["quoi"]]


def organisation(s, m, mots):
    o = chercher(s, mots)
    if o in s["ames"]:
        return personnalite(s, m, o)
    if not o:
        return "Aucune organisation, ou plusieurs, ne correspondent. Tapez organisations."
    x, e = org(s, o), s["orgs"][o]
    liens = sorted(((R.entente(s, o, b), org(s, b).nom) for b in s["orgs"] if b != o), reverse=True)
    fiable = "élevée" if e["franchise"] >= 70 else "moyenne" if e["franchise"] >= 45 else "faible"
    lignes = [f"{H.maj(x.nom)}, {GENRES[x.genre].nom} {OU[x.lieu]}, camp : {x.camp}.", f"  But : {x.but}.", f"  Influence {e['influence']:.0f}, réputation de franchise {fiable}, opinion publique {e['opinion']:.0f} sur 100."]
    chef = s["ames"].get(e["dirigeant"])
    if chef:
        entente = "d'accord sur l'essentiel" if (n := A.accord(e["culture"], chef["valeurs"])) > 0.4 else "avec des réserves en interne" if n > -0.1 else "contre l'avis de beaucoup des siens"
        lignes.append(f"  Dirigeant : {chef['nom']}, {entente}. Cohésion {e['cohesion']:.0f} sur 100.")
    tenue, pression = A.conduite(s, m, o), A.pression(s, m, o)
    lignes += [f"  Cherche en ce moment à {e['volonte']}.", "  Ce qu'on y respecte, dans les faits :", *_penche(tenue)]
    renie = [A.VALEURS[v][0] for v in A.SOUS_PRESSION if A.degre(tenue[v]) != A.degre(e["culture"][v]) and tenue[v] < e["culture"][v]]
    if renie:
        lignes.append(f"    Sous pression ({pression:.0f} sur 100), elle fait moins de cas de ses principes sur {', '.join(renie)}.")
    if x.vend:
        lignes.append("  Vend : " + ", ".join(x.vend) + ".")
    if biens := _biens(s, o):
        lignes += ["  Possède :", *biens]
    if e.get("politiques"):
        lignes += ["  Politiques :", *(f"    {P.POLITIQUES[p].nom} : {P.POLITIQUES[p].texte}" for p in e["politiques"])]
    if DO.lignes_de(s, o):
        lignes += ["  Sa ligne" + (f" (régime {DO.regime(s, o)})" if DO.regime(s, o) else "") + " :", *DO.fiche(s, o)]
    if tient := Q.principes(s, o):
        lignes.append("  Ne cède pas sur : " + ", ".join(PRINCIPES[p]["nom"][0].lower() + PRINCIPES[p]["nom"][1:] for p in tient) + ".")
    for q in s["querelles"].values():
        if o in (q["pour"], q["contre"]):
            lignes.append(f"  En querelle avec {org(s, q['contre'] if o == q['pour'] else q['pour']).nom} à propos d'une technique : {TECHNOS[q['techno']].nom}.")
    lignes.append("  S'entend avec : " + ", ".join(f"{n} ({v:+d})" for v, n in liens[:3]) + ".")
    return "\n".join([*lignes, "  Se méfie de : " + ", ".join(f"{n} ({v:+d})" for v, n in liens[:-4:-1]) + "."])


def personnalites(s, lieu=None):
    lignes = ["Renom de 0 à 100. Détail : personnalites LIEU, personnalite NOM."]
    for l in [lieu] if lieu else LIEUX:
        siens = sorted((p for p in s["ames"].values() if p["lieu"] == l), key=lambda p: -p["renom"])
        lignes.append(f"{l.upper()} : {len(siens)} personnalités")
        for p in siens[:None if lieu else 5]:
            tete = p["org"] in s["orgs"] and s["ames"].get(s["orgs"][p["org"]]["dirigeant"]) is p
            lignes.append(f"  {p['renom']:3.0f}  {p['nom']:22} {A.TITRES[p['metier']]:24} {' et '.join(p['directions']):44} {'dirige ' if tete else ''}{org(s, p['org']).nom}")
    return "\n".join(lignes)


def personnalite(s, m, mots):
    i = trouver({k: p["nom"] for k, p in s["ames"].items()}, mots)
    if not i:
        return "Aucune personnalité, ou plusieurs, ne correspondent. Tapez personnalites."
    p = s["ames"][i]
    tete = p["org"] in s["orgs"] and s["orgs"][p["org"]]["dirigeant"] == i
    lignes = [f"{p['nom']}, {A.age(p, m['mois'])} ans, {A.TITRES[p['metier']]} {OU[p['lieu']]}. {'Dirige' if tete else 'Avec'} : {org(s, p['org']).nom}.", f"  Veut {' et '.join(p['directions'])}. Renom {p['renom']:.0f}, fortune {p['fortune']:.0f}."]
    if idees := A.portrait(p):
        lignes.append("  Croit que : " + " ; ".join(idees) + ".")
    traits = {"audace": ("audace", "prudence"), "empathie": ("empathie", "froideur"), "orgueil": ("orgueil", "modestie"), "constance": ("constance", "humeur changeante"), "mefiance": ("méfiance", "confiance facile")}
    marques = sorted((t for t in traits if abs(p["traits"][t] - 50) >= 14), key=lambda t: -abs(p["traits"][t] - 50))[:2]
    manque = min(p["besoins"], key=p["besoins"].get)
    noms = {"reconnaissance": "de reconnaissance", "securite": "de sécurité", "pouvoir": "de pouvoir", "sens": "de sens", "attache": "d'attaches"}
    lignes.append("  " + (f"On note : {', '.join(traits[t][p['traits'][t] < 50] for t in marques)}. " if marques else "") + f"Manque surtout {noms[manque]}.")
    sujets = [TECHNOS[t].nom for t, q in s["recherches"].items() if q == i]
    if sujets:
        lignes.append(f"  Cherche : {', '.join(sujets)}.")
    if p["rival"] and (p["rival"] in s["orgs"] or p["rival"] in s["ames"]):
        lignes.append(f"  En veut à : {B.nom_de(s, p['rival'])}.")
    if p["vecu"]:
        lignes += ["  A vécu :", *(f"    {H.date(quand)} : {texte}" for quand, texte in p["vecu"])]
    if biens := _biens(s, i):
        lignes += ["  Possède en son nom :", *biens]
    return "\n".join(lignes)


def _gisements(s, id_):
    dits = sorted(s["astres"][id_]["annonce"].items(), key=lambda x: -x[1])
    return ", ".join(f"{k} {v}" for k, v in dits) or "jamais sondé"


def astres(s, lieu=None):
    """Les astres où il se passe quelque chose, et le compte de ceux où il ne se passe rien."""
    lignes = ["Gisements annoncés, de 0 à 100. Une annonce peut être fausse. Détail : astres LIEU, astre NOM."]
    for l in [lieu] if lieu else LIEUX:
        siens = [c for c in generer(s["graine"]).values() if c.region == l]
        n = {c.id: (sum(h["corps"] == c.id for h in _connus(s)), sum(i["corps"] == c.id for i in s["infras"].values())) for c in siens}
        vus = sorted((c for c in siens if any(n[c.id]) or c.rayon > 100 or lieu and s["astres"][c.id]["annonce"]), key=lambda c: (-n[c.id][0], -c.rayon))
        lignes.append(f"{l.upper()} : {len(siens)} astre{'s' * (len(siens) > 1)}, {sum(n[c.id][0] > 0 for c in siens)} habité(s)")
        for c in vus:
            h, i = n[c.id]
            lignes.append(f"  {H.maj(c.nom):18} {c.genre:10} {f'{h} habitat(s)' if h else 'désert':13} {f'{i} installation(s)' if i else '':18} {_gisements(s, c.id)}{'   RÉSERVE' if s['astres'][c.id]['statut'] == 'réserve' else ''}")
        if len(siens) > len(vus):
            lignes.append(f"  et {len(siens) - len(vus)} petits corps que personne n'occupe.")
    return "\n".join(lignes)


def astre(s, m, mots):
    corps = generer(s["graine"])
    id_ = trouver({k: c.nom for k, c in corps.items()}, mots)
    if not id_:
        return "Aucun astre, ou plusieurs, ne correspondent. Tapez astres."
    c, x = corps[id_], s["astres"][id_]
    rayon = f"{c.rayon:_.0f}".replace("_", " ") if c.rayon >= 2 else f"{c.rayon:.2f}".replace(".", ",")
    air = "pas d'air" if c.pression < 0.0001 else f"pression {c.pression:g} bar".replace(".", ",")
    rayons = "radiations mortelles" if c.radiation >= 80 else "radiations fortes" if c.radiation >= 40 else "radiations à couvrir" if c.radiation > 10 else "peu de radiations"
    lignes = [f"{H.maj(c.nom)}, {c.genre}, à {c.ua:.2f} unités astronomiques du Soleil.".replace(".", ",", 1), f"  Rayon {rayon} km, pesanteur {'infime' if c.g < 0.005 else f'{c.g:.2f} fois celle de la Terre'.replace('.', ',')}, {c.t} degrés, {air}, {rayons}.",
              f"  Gisements annoncés : {_gisements(s, id_)}." + (f" Sondé par {org(s, x['auteur']).nom}." if x["auteur"] else ""), f"  Intact à {x['intact']:.0f} %." + (" Réserve intégrale : on n'y creuse plus." if x["statut"] == "réserve" else "") + (" Une vie y est possible, ou l'a été." if "vivant" in c.traits and id_ != "terre" else "")]
    possibles = B.natures_possibles(c)
    lignes.append("  On peut y vivre ainsi : " + ", ".join(B.NATURES[n].nom for n in possibles) + "." if possibles else "  On ne peut pas y vivre.")
    ici = [h for h in _connus(s) if h["corps"] == id_]
    if ici:
        lignes += ["  Habitats :", *(_ligne_habitat(s, h, "    ") for h in sorted(ici, key=lambda h: -h["population"]))]
    if infras := [i for i in s["infras"].values() if i["corps"] == id_]:
        lignes += ["  Installations :", *(f"    {B.nommer(i):28} taille {i['taille']}, état {i['etat']:3.0f} %, {B.a_qui(s, i['proprio'])}, {_machines(i['auto'])}" for i in infras)]
        lignes.append("  Ce qu'elles contiennent :")
        for k, i in {(i["type"], i["auto"] // 35): i for i in infras if i["type"] not in ("reserve", "relais")}.items():
            lignes.append(f"    {B.INFRAS[k[0]][0]}, {_machines(i['auto'])} : " + ", ".join(f"{(PIECES.get(p) or MACHINES[p]).nom}{ENTREE[acces(p)].replace('   ', ' ')}" for p in pieces_d_installation(i["type"], i["auto"])))
    if sites := [g for g in s["sites"].values() if g["corps"] == id_ and not g.get("secret")]:
        lignes += ["  En cours d'aménagement :", *("    " + _site(s, g) for g in sites)]
    if chantiers := [p for p in s["chantiers"] if p["corps"] == id_ and p.get("objectif") != "cacher"]:
        lignes += ["  Chantiers :", *(f"    {_projet(p):34} fini en {H.date(p['fin'])}, pour {B.nom_de(s, p['proprio'])}" for p in chantiers)]
    return "\n".join(lignes)


def _ligne_habitat(s, h, marge="  "):
    return f"{marge}{h['nom']:22} {B.NATURES[h['nature']].nom:28} {_gens(h['population']):26} {B.a_qui(s, h['proprio'])}"


def habitats(s, lieu=None):
    corps, lignes = generer(s["graine"]), ["Détail : habitats LIEU, habitat NOM."]
    for l in [lieu] if lieu else LIEUX:
        siens = sorted((h for h in _connus(s) if h["region"] == l), key=lambda h: -h["population"])
        lignes.append(f"{l.upper()} : {len(siens)} habitats" + (" bâtis hors des villes anciennes" if l == "Terre" else ""))
        lignes += [_ligne_habitat(s, h) + f", {sur(corps[h['corps']], h['nature'])}" for h in siens[:None if lieu else 5]]
    return "\n".join(lignes)


def _budget(h):
    return f"Mise {h['budget']:.0f} : " + ", ".join(f"{nom} {h['parts'][k]:.0f}" for k, nom in (("logement", "logement"), ("travail", "travail"), ("sejour", "long séjour"), ("defense", "défense")))


def _defense(d):
    gens = [f"{x['nombre']} × {x['nom']}" for x in d["defenses"]] + [f"{d[k]} {nom}" for k, nom in (("drones", "drones"), ("automates", "automates"), ("garnison", "gens d'armes")) if d[k]]
    return ", ".join(gens) or "presque rien"


def concevoir_un_habitat(s, m, mots):
    """concevoir CAMP OBJECTIF ASTRE BUDGET : un plan, sans rien bâtir."""
    aide = f"concevoir CAMP OBJECTIF ASTRE BUDGET. Camps : {', '.join(A.CAMP)}. Objectifs : {', '.join(OBJECTIFS)}. Budget de 20 à 200."
    morceaux = mots.split()
    if len(morceaux) < 4 or not morceaux[-1].isdigit() or not 20 <= int(morceaux[-1]) <= 200:
        return aide
    camp, but = trouver({c: c for c in A.CAMP}, morceaux[0]), trouver({o: o for o in OBJECTIFS}, morceaux[1])
    corps = generer(s["graine"])
    id_ = trouver({k: c.nom for k, c in corps.items()}, " ".join(morceaux[2:-1]))
    if not (camp and but and id_):
        return aide
    c, valeurs = corps[id_], {v: A.CAMP[camp].get(v, 0) for v in A.VALEURS}
    genre = "reseau" if but == "cacher" else (OBJECTIFS[but].genres or ("corporation",))[0]
    machines = camp != "Humanistes"
    p = concevoir(A.generateur(s, "plan", mots), c, but, int(morceaux[-1]), camp, genre, valeurs, None, B.menace(m, c.region), 60 if machines else 5, machines, B.activites(s, id_))
    if p is None:
        return f"Rien de vivable {sur(c)} à ce prix."
    d = {"defenses": [{"nom": DEFENSES[k].nom, "nombre": n} for k, n in p["defenses"].items()], **{k: p[k] for k in ("drones", "automates", "garnison")}}
    return "\n".join([f"{H.maj(OBJECTIFS[but].nom)}, {B.NATURES[p['nature']].nom} {sur(c, p['nature'])}, pour {OBJECTIFS[but].idee}.", f"  {_budget(p)}.", f"  Places : {_gens(p['loge'])}.",
                      f"  Pièces : {', '.join(f'{n} {(PIECES.get(k) or MACHINES[k]).nom}' for k, n in p['pieces'].items())}.", f"  Équipements : {', '.join(EQUIPEMENTS[k].nom for k in p['equipements'])}.",
                      f"  Défense {force(p['defenses'], p['drones'], p['automates'], p['garnison'])} sur 1000 : {_defense(d)}."])


def evenements(s, lieu=None, m=None):
    """Ce dont une mission peut naître."""
    lignes = []
    for f, nom in V.FAMILLES.items():
        siens = [e for e in V.en_cours(s, m, lieu) if e["famille"] == f]
        if siens:
            lignes.append(nom.upper())
        for e in siens[:None if lieu else 5]:
            lignes.append(f"  {e['gravite']:3}  {e['texte']}")
            lignes.append(f"       {H.maj(org(s, e['pour']).nom)} {A.verbe(s, e['pour'], 'cherche', 'cherchent')} un vaisseau pour {', '.join(V.BESOINS[b] for b in e['besoins'])}." + (f" En face : {org(s, e['contre']).nom}." if e["contre"] else ""))
    return "\n".join(["Gravité de 0 à 100.", *lignes])


def _mesures(p):
    return "  ".join(f"{nom} {p[cle]:.0f}" for cle, nom, *_ in P.STATS.values())


def populations(s, lieu=None):
    """Comment vont les gens, région par région, puis ville par ville."""
    lignes = ["De 0 à 100. Pour la répression et les inégalités, plus bas vaut mieux. Au-delà de 65 de colère, il finit par se passer quelque chose."]
    for l in [lieu] if lieu else LIEUX:
        p = s["peuples"][l]
        lignes += [f"{l.upper()} : colère {p['colere']:.0f}", "  " + _mesures(p)]
        marques = sorted(P.STATS.values(), key=lambda x: -abs(p[x[0]] - 50))[:2]
        lignes.append("  " + H.maj(" ; ".join(haut if p[cle] >= 50 else bas for cle, _, haut, bas in marques)) + ".")
        villes = sorted((h for h in _connus(s) if h["region"] == l and "peuple" in h), key=lambda h: -h["peuple"]["colere"])
        for h in villes[:None if lieu else 2]:
            lignes.append(f"    {h['nom']:22} colère {h['peuple']['colere']:.0f}" + (f"   {_mesures(h['peuple'])}" if lieu else ""))
    return "\n".join(lignes)


def politiques(s, lieu=None):
    """Ce que décident ceux qui gouvernent, puis ceux qui emploient."""
    lignes = ["Détail et arbre : politique NOM."]
    for l in [lieu] if lieu else LIEUX:
        lignes.append(l.upper())
        siens = sorted((o for o in au(s, l) if s["orgs"][o].get("politiques")), key=lambda o: (s["pouvoir"].get(FACTION.get(l)) != o, not P.gouverne(s, o), -s["orgs"][o]["influence"]))
        for o in siens[:None if lieu else 4]:
            lignes.append(f"  {H.maj(org(s, o).nom)}{' (au pouvoir)' if s['pouvoir'].get(FACTION.get(l)) == o else ''} : " + ", ".join(P.POLITIQUES[p].nom for p in s["orgs"][o]["politiques"]))
        if s["interdits"].get(l):
            lignes.append("  Techniques interdites : " + ", ".join(TECHNOS[t].nom for t in s["interdits"][l]))
    return "\n".join(lignes)


def politique(s, m, mots):
    """Une politique, ce qu'elle suppose, ce qu'elle ouvre, et qui l'applique. Sans nom : les deux arbres."""
    if not mots:
        lignes = []
        for privee, titre in ((False, "POLITIQUES PUBLIQUES"), (True, "POLITIQUES D'ENTREPRISE")):
            lignes.append(titre)
            branche = None
            for p in P.POLITIQUES.values():
                if p.privee == privee:
                    lignes += [f"  {p.branche}"] if p.branche != branche else []
                    branche = p.branche
                    lignes.append("  " + "  " * P.palier(p.id) + p.nom)
        return "\n".join(lignes)
    i = trouver({k: p.nom for k, p in P.POLITIQUES.items()}, mots)
    if not i:
        return "Aucune politique, ou plusieurs, ne correspondent. Tapez politique."
    p = P.POLITIQUES[i]
    suites, exclus = [q.nom for q in P.POLITIQUES.values() if q.requis == i], sorted({*p.exclut, *(q.id for q in P.POLITIQUES.values() if i in q.exclut)})
    lignes = [f"{H.maj(p.nom)} ({p.branche}) : {p.texte}.", "  Effets : " + ", ".join(f"{P.STATS[k][1]} {n:+d}" for k, n in p.effets.items()) + "."]
    lignes += [f"  Suppose : {P.POLITIQUES[p.requis].nom}."] if p.requis else []
    lignes += [f"  Attend une découverte : {TECHNOS[P.TECHNIQUES[i]].nom}{'' if P.TECHNIQUES[i] not in s['sues'] else ', déjà faite'}."] if i in P.TECHNIQUES else []
    lignes += [f"  Ouvre : {', '.join(suites)}."] if suites else []
    lignes += [f"  Impossible avec : {', '.join(P.POLITIQUES[q].nom for q in exclus)}."] if exclus else []
    qui = [org(s, o).nom for o in s["orgs"] if i in s["orgs"][o].get("politiques", ())]
    return "\n".join([*lignes, f"  Appliquée par : {', '.join(qui) or 'personne'}."])


def doctrine(s, m, mots):
    """Un axe et qui se tient où ; sans nom, la liste des axes."""
    if not mots:
        return "\n".join(f"  {f} : " + ", ".join(a.nom for a in DO.AXES.values() if a.famille == f) for f in dict.fromkeys(a.famille for a in DO.AXES.values()))
    i = trouver({k: a.nom for k, a in DO.AXES.items()}, mots)
    return DO.detail(s, i) if i else "Aucun sujet, ou plusieurs, ne correspondent. Tapez doctrine."


def querelles(s, lieu=None):
    """Les techniques qui divisent en ce moment."""
    lignes = ["Techniques qui divisent. Tension de 0 à 100."]
    for t, q in sorted(s["querelles"].items(), key=lambda x: -x[1]["tension"]):
        if lieu in (None, q["lieu"], org(s, q["pour"]).lieu):
            lignes.append(f"  {q['tension']:3.0f}  {TECHNOS[t].nom} : {org(s, q['pour']).nom} contre {org(s, q['contre']).nom}. {PRINCIPES[q['principe']]['nom']} : {PRINCIPES[q['principe']]['texte']}.")
    for l in [lieu] if lieu else LIEUX:
        if s["interdits"].get(l):
            lignes.append(f"  Interdit {OU[l]} : " + ", ".join(TECHNOS[t].nom for t in s["interdits"][l]) + ".")
    return "\n".join(lignes if len(lignes) > 1 else [*lignes, "  Rien pour l'instant."])


def arsenaux(s, lieu=None):
    """Qui détient ce qu'aucun marchand ne suffit à vendre. Les secrets n'y sont pas."""
    lignes = ["Ces armes demandent un titre, en plus d'une technique et d'un vendeur. On ne voit ici que ce qui est connu."]
    for g, (nom, *_) in W.REGIMES.items():
        signes = [org(s, o).nom for o in s["armes"]["traites"].get(g, ()) if o in s["orgs"]]
        lignes.append(f"{nom.upper()} : " + (f"traité signé par {', '.join(signes)}" if signes else "aucun traité"))
        for o in W.detenteurs(s, g):
            x = W.titre(s, o, g)
            if lieu in (None, W._lieu(s, o)):
                fermes = W.ports_fermes(s, o)
                lignes.append(f"  {H.maj(W._nom(s, o))} ({W._lieu(s, o)}) : {W.DIT[x['voie']]}, depuis {H.date(x['depuis'])}" + (f" ; ports fermés : {', '.join(fermes)}" if fermes else ""))
        for cle, p in s["armes"]["programmes"].items():
            o, regime = cle.split("|")
            if p["connu"] and regime == g and o in s["orgs"] and lieu in (None, org(s, o).lieu):
                lignes.append(f"  {H.maj(org(s, o).nom)} : programme en cours")
    return "\n".join(lignes)


def au_complet(s, lieu=None):
    return [o for o in s["orgs"] if lieu in (None, org(s, o).lieu)]


def recherche(s, lieu=None):
    """Ce qui presse ou freine les découvertes."""
    x = s["recherche"]
    lignes = [f"On découvre à {x['vitesse']:.0%} de l'allure ordinaire. " + ", ".join(f"{k} {v:.0%}" for k, v in x["causes"].items()) + ("  Un krach récent vide les laboratoires." if x["krach"] else "")]
    total = {d: v["part"] for d, v in x["domaines"].items()}
    ordre = sorted(total, key=lambda d: -total[d])
    for titre, liste in (("LES PLUS POUSSÉS", ordre[:8]), ("LES PLUS FREINÉS", ordre[:-7:-1])):
        lignes.append(titre)
        lignes += [f"  {K.NOMS[d]:26} {total[d]:5.0%}   " + ", ".join(f"{k} {v:.0%}" for k, v in x["domaines"][d].items() if k != "part") for d in liste]
    force = sum(x["lieux"].values()) or 1
    lignes.append("OÙ L'ON TROUVE : " + ", ".join(f"{l} {n / force:.0%}" for l, n in sorted(x["lieux"].items(), key=lambda y: -y[1])))
    for l in [lieu] if lieu in x["budgets"] else x["budgets"]:
        b, tout = x["budgets"][l], x["lieux"][l] or 1
        siens = sorted(b, key=lambda d: -b[d])[:8 if lieu else 3]
        lignes.append(f"  {l:9} " + ", ".join(f"{K.NOMS[d]} {b[d] / tout:.0%}" for d in siens))
    if lieu in x["budgets"]:
        regles = ", ".join(f"{DO.AXES[a].nom} : {DO.AXES[a].crans[DO.ici(s, lieu, a)]}" for a in ("bioethique", "technoethique", "ia", "recherche"))
        lignes.append(f"  La règle {OU[lieu]} : {regles}.")
    if any(K._sans_scrupules(s, o) for o in au_complet(s, lieu)):
        lignes.append("  On dit que certains cherchent sans le déclarer, là où personne ne regarde.")
    lignes.append("QUI PAIE LES IDÉES : " + ", ".join(f"{c} {n:.0%}" for c, n in sorted(x["camps"].items(), key=lambda y: -y[1])[:4]))
    portes = [f"  {s['ames'][q]['nom']} : {TECHNOS[t].nom}" for t, q in s["recherches"].items() if q in s["ames"] and lieu in (None, s["ames"][q]["lieu"])]
    return "\n".join(lignes + (["ILS CHERCHENT", *portes] if portes else []) + PG.ecran(s, lieu))


def communautes(s, lieu=None):
    """Ceux qui sont partis vivre entre eux."""
    corps, lignes = generer(s["graine"]), ["Ceux qui sont partis vivre selon leurs principes. Détail : habitat NOM."]
    for h in _connus(s):
        if h.get("communaute") and lieu in (None, h["region"]):
            c = C.COMMUNAUTES[h["communaute"]]
            lignes.append(f"  {h['nom']:20} communauté {c.nom}, {sur(corps[h['corps']], h['nature'])}, {_gens(h['population'])} : {c.idee}")
    return "\n".join(lignes if len(lignes) > 1 else [*lignes, "  Personne pour l'instant."])


def habitat(s, m, mots):
    i = trouver({h["id"]: h["nom"] for h in _connus(s)}, mots)
    if not i:
        return "Aucun habitat, ou plusieurs, ne correspondent. Tapez habitats."
    h = s["habitats"][i]
    n, c = B.NATURES[h["nature"]], generer(s["graine"])[h["corps"]]
    humeur = "veut décider seule" if h["autonomie"] >= 70 else "discute les ordres" if h["autonomie"] >= 40 else "suit sans discuter"
    but, d = OBJECTIFS[h["objectif"]], B.defense(s, i)
    lignes = [f"{h['nom']}, {n.nom} {sur(c, h['nature'])} : {n.idees}.", f"  Fondée en {H.date(h['ne'])} par {h['fondateur']}. Appartient {B.a_qui(s, h['proprio'])}, et {humeur}.",
              f"  {_gens(h['population'])} pour {_gens(h['loge']).split(' habitants')[0].split(' d')[0]} places. État {h['etat']:.0f} %, confort {n.confort} sur 100.", f"  Règles : {' ; '.join(B.regles(h))}.", "  Pièces :"]
    voulus = equipements_voulus(c, h["nature"], h["pieces"], B.activites(s, h["corps"]))
    for p, combien in sorted(h["pieces"].items(), key=lambda x: (x[0] in MACHINES or not PIECES[x[0]].vitale, x[0] in MACHINES, -x[1])):
        x = PIECES.get(p) or MACHINES[p]
        lignes.append(f"    {f'{combien:_}'.replace('_', ' '):>6} {x.nom:30} {x.usage}{'   (vitale)' if x.vitale else ''}{ENTREE[acces(p)]}")
        for k in voulus:
            if EQUIPEMENTS[k].piece == p:
                e, etat = EQUIPEMENTS[k], h["equipements"].get(k)
                lignes.append(f"             {e.nom}, {e.usage} ({ACTIVITES[e.sert] if k in TRAVAIL else 'séjour : ' + USURES[e.sert][0]}) {'ABSENT' if etat is None else f'{etat} %'}")
    vie = "on y vit bien toute une vie" if h["sante"] >= 70 else "on y tient quelques années" if h["sante"] >= 45 else "on s'y abîme"
    lignes.insert(3, f"  Santé de ceux qui restent : {h['sante']:.0f} sur 100, {vie}. Ce qui les use le plus : {USURES[h['use']][0]}.")
    lignes.insert(4, f"  Travail : {_machines(h['auto'])}." + (" Ici, on refuse que des machines décident." if h["auto"] < 25 else ""))
    lignes.insert(5, f"  {H.maj(but.nom)}, pour {but.idee}. Origine : {h['origine']['camp']}{', en rupture avec ses fondateurs' if h['origine'].get('statut') == 'rebelle' else ', clandestine' if h['origine'].get('statut') == 'clandestin' else ''}. " + _budget(h))
    lignes.insert(6, f"  Défense {d['force']} sur 1000 : {_defense(d)}.")
    if "peuple" in h:
        lignes.insert(7, f"  Les gens : {_mesures(h['peuple'])}. Colère {h['peuple']['colere']:.0f}.")
    lignes[1:1] = FA.lignes_du_lieu(s, m, i)
    if h.get("communaute"):
        c = C.COMMUNAUTES[h["communaute"]]
        refus = sorted((t for t in C.refus(h["communaute"]) if TECHNOS[t].palier <= 2), key=lambda t: -max(heurts(t).values()))
        lignes.insert(1, f"  Communauté {c.nom} : {c.idee}. " + ("Rien ici ne peut blesser : ni armes, ni drones, ni gardes. " if "non_violence" in c.principes else "") + (f"On y refuse : {', '.join(TECHNOS[t].nom[0].lower() + TECHNOS[t].nom[1:] for t in refus[:5])}{', entre autres' if len(refus) > 5 else ''}." if refus else ""))
    if h.get("branche"):
        lignes.insert(1, f"  Branche longtemps cachée {B.de_qui(s, h['proprio'])} : {B.BRANCHES[h['branche']['but']]}" + (f", sur commande {de(org(s, h['branche']['contrat']))}" if h["branche"]["contrat"] in s["orgs"] else "") + ".")
    if "livraison" in h:
        x = h["livraison"]
        lignes.insert(5, f"  Livrée avec {x['promis']} pièces promises" + (f", dont {sum(x['manque'].values())} jamais finies." if x["avoue"] and x["manque"] else ", déclarées conformes."))
    if h["manque"]:
        lignes.append(f"  Manque : {PIECES[h['manque']].nom}. Tout le reste s'use plus vite.")
    return "\n".join(lignes)


def faction(s, m, mots):
    f = trouver(FA.noms_connus(s), mots)
    return FA.fiche(s, m, f) if f else "Aucune faction, ou plusieurs, ne correspondent. Tapez factions."


def flux(s, m, lieu="Terre"):
    lignes = [f"INFORMATION reçue {OU[lieu]} (fiabilité moyenne sans témoin, délai, voyage)"]
    for l in LIEUX:
        ua = distance(l, lieu, m["mois"])
        lignes.append(f"  {'depuis ' + ('le même lieu' if l == lieu else DEPUIS[l].replace('de la ', 'la ').replace('des ', 'les ').replace('de ', '')):22} {R.liaison(s, m, l, lieu):4.0%}   {_duree(minutes(ua)):9} "
                      + (f"{R.ceil(jours(ua))} jours, témoins {R.temoins(s, l, lieu):.0%}" if ua else ""))
    lignes.append("RESSOURCES du mois")
    for c in s["cargaisons"]:
        lignes.append(f"  {c['tonnes']:6.1f} kt {c['quoi']:12} {c['depuis']} vers {c['vers']}, par {org(s, c['de']).nom}{' (contrebande)' if c['clandestin'] else ''}")
    manques = [f"{r} {OU[l]}" for l, x in s["stocks"].items() for r, v in x.items() if v < 25]
    if manques:
        lignes.append("  Au bord de la rupture : " + ", ".join(manques) + ".")
    lignes.append("HUMAINS du mois, en milliers")
    for motif, a, b, n in sorted(s["voyages"], key=lambda x: (x[0] != "exil", -x[3]))[:8]:
        lignes.append(f"  {n:7.2f} {motif:8} {a} vers {b}")
    greves = [OU[l] for l, fin in s["greves"].items() if fin > m["mois"]]
    return "\n".join(lignes + ([f"Grève en cours {', '.join(greves)} : on y charge deux fois moins."] if greves else []))


def nouvelles(s, m):
    v = R.entendues(s, m)
    lignes = [f"  {H.date(mois)}, {fiab:2} %, par {org(s, par).nom if par != R.BORD else 'nos propres yeux'} : {texte}" for mois, texte, fiab, par in v[:15]]
    return "\n".join(["Ce que le bord a entendu, avec sa fiabilité. Une version peu sûre peut être fausse : rien ne le dit, il faut aller voir.", *(lignes or ["  Rien encore."])])


def ondes(s, lieu=None):
    """La saturation de chaque monde, puis l'état des lignes entre eux. Sans dire qui écoute : on ne fait que s'en douter."""
    o = s["ondes"]
    lignes = ["Charge : ce que l'on veut transmettre, pour une capacité de 1. Au-delà, il faut choisir ce qui passe.", "SUR PLACE"]
    for l in [lieu] if lieu else LIEUX:
        x = o["lieux"][l]
        total = sum(x[k] for k in O.SOURCES)
        lignes.append(f"  {l:9} {x['charge']:5.2f}   " + ", ".join(f"{nom} {x[k] / total:.0%}" for k, nom in O.SOURCES.items()) + (f". Relais : {org(s, o['relais'][l]).nom}" if o["relais"].get(l) in s["orgs"] else ""))
    lignes.append("ENTRE LES MONDES")
    for cle, l in o["liens"].items():
        a, b = cle.split("|")
        if lieu in (None, a, b):
            notes = [{"soleil": "le Soleil est sur la ligne", "tempête": "tempête solaire"}[l["coupure"]]] if l["coupure"] else []
            notes += ["on soupçonne une écoute"] if l["pirate"] and l["pirate"]["doute"] else []
            notes += ["des messages n'arrivent pas à ceux qu'ils visent"] if l["detour"] and l["detour"]["doute"] else []
            lignes.append(f"  {a + ' et ' + b:20} {l['charge']:6.1f}   un message choisi sur {1 / l['passe']:.1f} arrive".replace(".", ",") + (f" ; {', '.join(notes)}" if notes else ""))
    return "\n".join(lignes)


def depeches(s, lieu=None):
    """Ce qui attend un garant humain."""
    lignes = ["Ce qui n'a de valeur que dit par un garant. Rien n'assure que ce soit vrai."]
    for l in [lieu] if lieu else FACTION:
        lignes.append(f"DEPUIS {l.upper()}")
        for d in sorted((d for d in s["depeches"].values() if d["de"] == l and d["etat"] == "attend"), key=lambda d: -d["enjeu"]):
            su = "déjà sur toutes les lèvres" if d["connue"] >= 65 else "des bruits courent" if d["connue"] >= 35 else "encore presque secrète"
            lignes.append(f"  {D.FAMILLES[d['famille']]:22} pour {d['vers']:9} enjeu {d['enjeu']:3}   {d['objet']} ({su})")
    return "\n".join(lignes)


# Ce que la partie et python3 -m societe savent montrer.
LISTES = {"organisations": organisations, "factions": FA.ecran, "trafic": None, "personnalites": personnalites, "astres": astres, "habitats": habitats, "ondes": ondes, "depeches": depeches, "evenements": evenements, "populations": populations, "politiques": politiques, "doctrines": lambda s, l=None: DO.ecran(s, l), "querelles": querelles, "communautes": communautes, "arsenaux": arsenaux, "recherche": recherche, "enjeux": None, "servitude": lambda s, l=None: SV.ecran(s), "interdits": None}
FICHES = {"organisation": organisation, "personnalite": personnalite, "astre": astre, "habitat": habitat, "faction": faction, "concevoir": concevoir_un_habitat, "politique": politique, "doctrine": doctrine}


def ecran(s, m, commande, mots):
    """Une liste, d'un lieu ou de tout le système, ou la fiche demandée. ValueError si le lieu n'existe pas."""
    if commande in FICHES:
        return FICHES[commande](s, m, mots)
    l = trouver({l: l for l in LIEUX}, mots) if mots else None
    if mots and not l:
        raise ValueError("Lieux : " + ", ".join(LIEUX) + ".")
    return evenements(s, l, m) if commande == "evenements" else FA.ecran(s, l, m) if commande == "factions" else TR.ecran(s, l, m) if commande == "trafic" else J.ecran(s, m, l) if commande == "enjeux" else EN.ecran(s, m, l) if commande == "interdits" else LISTES[commande](s, l)
