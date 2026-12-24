"""Les organisations et les flux, en texte. Partagé par la partie et par python3 -m societe."""

from chantier import histoire as H

from . import reseau as R
from .catalogue import AU, DEPUIS, FACTION, GENRES, LIEUX, ORGS, OU, chercher, distance, jours, minutes


def _duree(mn):
    return "immédiat" if not mn else f"{mn * 60:.1f} s".replace(".", ",") if mn < 1 else f"{mn:.0f} min"


def organisations(s, lieu=None):
    lignes = []
    for l in [lieu] if lieu else LIEUX:
        lignes.append(f"{l.upper()} : {len(AU[l])} organisations")
        gouverne = s["pouvoir"].get(FACTION.get(l))
        for o in sorted(AU[l], key=lambda o: -s["orgs"][o]["influence"])[:None if lieu else 6]:
            x = ORGS[o]
            lignes.append(f"  {s['orgs'][o]['influence']:3.0f}  {H.maj(x.nom):38} {GENRES[x.genre].nom:20} {x.camp}{'   au pouvoir' if o == gouverne else ''}")
    return "\n".join(["Influence de 0 à 100. Détail : organisations LIEU, organisation NOM.", *lignes])


def organisation(s, m, mots):
    o = chercher(mots)
    if not o:
        return "Aucune organisation, ou plusieurs, ne correspondent. Tapez organisations."
    x, e = ORGS[o], s["orgs"][o]
    liens = sorted(((R.entente(s, o, b), ORGS[b].nom) for b in ORGS if b != o), reverse=True)
    fiable = "élevée" if e["franchise"] >= 70 else "moyenne" if e["franchise"] >= 45 else "faible"
    lignes = [f"{H.maj(x.nom)}, {GENRES[x.genre].nom} {OU[x.lieu]}, camp : {x.camp}.", f"  But : {x.but}.", f"  Influence {e['influence']:.0f}, réputation de franchise {fiable}."]
    if x.vend:
        lignes.append("  Vend : " + ", ".join(x.vend) + ".")
    lignes.append("  S'entend avec : " + ", ".join(f"{n} ({v:+d})" for v, n in liens[:3]) + ".")
    return "\n".join([*lignes, "  Se méfie de : " + ", ".join(f"{n} ({v:+d})" for v, n in liens[:-4:-1]) + "."])


def flux(s, m, lieu="Terre"):
    lignes = [f"INFORMATION reçue {OU[lieu]} (fiabilité moyenne sans témoin, délai, voyage)"]
    for l in LIEUX:
        ua = distance(l, lieu, m["mois"])
        lignes.append(f"  {'depuis ' + ('le même lieu' if l == lieu else DEPUIS[l].replace('de la ', 'la ').replace('des ', 'les ').replace('de ', '')):22} {R.liaison(s, m, l, lieu):4.0%}   {_duree(minutes(ua)):9} "
                      + (f"{R.ceil(jours(ua))} jours, témoins {R.temoins(s, l, lieu):.0%}" if ua else ""))
    lignes.append("RESSOURCES du mois")
    for c in s["cargaisons"]:
        lignes.append(f"  {c['tonnes']:6.1f} kt {c['quoi']:12} {ORGS[c['de']].lieu} vers {c['vers']}, par {ORGS[c['de']].nom}{' (contrebande)' if c['clandestin'] else ''}")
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
    lignes = [f"  {H.date(mois)}, {fiab:2} %, par {ORGS[par].nom if par in ORGS else 'nos propres yeux'} : {texte}" for mois, texte, fiab, par in v[:15]]
    return "\n".join(["Ce que le bord a entendu, avec sa fiabilité. Une version peu sûre peut être fausse : rien ne le dit, il faut aller voir.", *(lignes or ["  Rien encore."])])
