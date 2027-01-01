"""Rapport de développement sur une carrière générée, hors des vues du capitaine."""
import json
from argparse import ArgumentParser
from copy import deepcopy
from unittest.mock import patch

from chantier import histoire as H, passes as P, temoignages as TEM
from chantier import personnalites as PN, identifiants as IDS
from chantier import enfance as EN, familles as F, quarts as Q, parcours_familiaux as PF
from chantier.carriere import Carriere


def effet_du_fait(c, nom, fait):
    """Contre-épreuve limitée aux entrées du profil. Monde et fiche intacts."""
    fiche = c.equipage[nom]
    def recalculer():
        copie = deepcopy(fiche)
        copie.pop(PN.CLE)
        return PN.initialiser(c, nom, copie, P.histoires(c, nom))
    initial = recalculer()
    # La formation S3 suit la création du profil. Ne pas confondre ces étapes.
    assert initial["influences"] == fiche[PN.CLE]["influences"][:len(initial["influences"])]
    avec = initial["valeurs"]
    contexte = PN.contexte
    def sans_fait(*args, **kw):
        return [x for x in contexte(*args, **kw) if x["id"] != fait]
    with patch.object(PN, "contexte", sans_fait):
        sans = recalculer()["valeurs"]
    return tuple(avec[k] - sans[k] for k in ("solidarite", "equite"))


def etudes(c, nom):
    if not hasattr(PN, "souvenirs"):
        return
    for _, souvenir in PN.souvenirs(c.equipage[nom]):
        source = souvenir["source"]
        if souvenir["genre"] != "etudie" or "extrait" not in source:
            continue
        fait = H.fait(c.monde, int(source["reference"].split(":")[1]))
        assert not fait.get("secret") and H.texte(c.monde, fait) == source["extrait"]
        assert c.equipage[nom]["naissance"] < H.annee(fait["mois"]) < souvenir["annee"]
        print(f"**Étude** · {source['ecole']}, promotion {souvenir['annee']}. "
              f"Archive de formation · {H.date(fait['mois'])} · `{source['reference']}`. "
              f"« {source['extrait']} » Lecture privée — « {souvenir['lecture']} »\n")


def meme_archive():
    autre = Carriere(10)
    print("## Deux lectures de la pénurie de Vénus\n")
    print("Autre carrière, graine `10`. Les références sont locales à cette carrière. "
          "Pavel et Lin ont étudié la même archive. Leur présence sur les lieux reste inconnue.\n")
    lectures = set()
    for nom in ("Pavel", "Lin"):
        fiche = autre.equipage[nom]
        dossier, = (x for _, x in PN.souvenirs(fiche) if x["source"]["reference"] == "monde:3")
        assert dossier["genre"] == "etudie"
        source = dossier["source"]
        assert H.texte(autre.monde, H.fait(autre.monde, 3)) == source["extrait"]
        lectures.add(dossier["lecture"])
        print(f"**{nom}** · {source['ecole']}, promotion {dossier['annee']} · `monde:3` · "
              f"{source['extrait']} « {dossier['lecture']} »\n")
        assert dossier["lecture"] not in str(autre.dossier(nom))
    assert len(lectures) == 2 and not TEM.documents_prives(autre, "confidences")
    print("Le capitaine n’a reçu aucune de ces deux interprétations.")



def partance(c):
    from importlib.util import find_spec
    if find_spec("societe.origines") is None:
        return
    from societe import origines, ames
    source = origines.contextes
    avant = deepcopy(c.societe)
    contexte = source(c.societe, c.monde, debut=136, fin=137, habitat="h260", institution="o37")
    signature, travaux = contexte
    assert [x["reference"] for x in contexte] == ["monde:84", "monde:87"]
    assert signature["fait"] in travaux["causes"] and not travaux["signataires"]
    assert travaux["occurrence"] == {"cle": "f87", "numero": 1}
    print("## Deux signataires de la convention de Partance\n")
    for x in contexte:
        assert H.texte(c.monde, H.fait(c.monde, x["fait"])) == x["texte"]
        print(f"**{H.date(x['mois'])}** · `{x['reference']}` · {x['texte']}\n")
    print("Les signataires ont en commun une décision. Leurs priorités privées diffèrent.\n")
    signataires = signature["signataires"]
    assert len(set(signataires)) == 2
    for ident in signataires:
        personne = c.societe["ames"][ident]
        age = ames.age(personne, signature["mois"])
        assert age >= 0
        assert any(m == signature["mois"] and "[84]" in texte for m, texte in personne["vecu"])
        intentions = " et de ".join(personne["directions"])
        convictions = " · ".join(ames.portrait(personne))
        print(f"**{personne['nom']}** · `{ident}` · {personne['metier']}, {age} ans à la signature. "
              f"Ses priorités actuelles sont de {intentions}. Repères privés — {convictions}.\n")
    print("Aucune présence individuelle aux travaux n’est établie. Une signature ne prouve "
          "ni une participation à l’atelier ni la réception d’un compte rendu à bord.\n")
    assert c.societe == avant
    autre = Carriere.importer(json.loads(json.dumps(c.exporter())))
    assert contexte == source(autre.societe, autre.monde, debut=136, fin=137, habitat="h260", institution="o37")
    for ident in signataires:
        assert autre.societe["ames"][ident] == c.societe["ames"][ident]


def portraits(exiger_evolution):
    c = Carriere("famille-test")
    noms = ("Maud", "Tomas", "Lin", "Awa")
    choix = [{"texte": t} for t in (
        "La maintenir en vie sur le lit médical",
        "Demander le remède par radio, au risque de révéler sa présence",
        "Ne rien faire et consigner les faits")]
    print("# Quatre trajectoires autour de la demande d’asile de 2152\n")
    print("Lecture de développement · Graine `famille-test` · Première journée de la carrière. "
          "Ces portraits réunissent les faits privés du jeu pour contrôler le modèle. "
          "Seules les confidences effectivement reçues sont destinées au capitaine.\n")
    print("## Le fil des événements\n")
    for ligne in reversed(H.pourquoi(c.monde, 67)):
        if "[" in ligne:
            print("-", ligne[ligne.index("["):].replace(" ; auteur", ". Auteur").replace(" : ", " — "))
    print("\nLe fait `monde:67` figure dans le contexte des quatre personnes. Leur affiliation régionale "
          "ne permet de dire ni où elles se trouvaient alors ni si elles ont entendu parler de cet exode. "
          "Le dossier ne relie aucun de leurs proches à ces familles.\n")
    print("## Ce que chacun garde pour soi\n")
    print("Une personne a besoin d’un remède. Pour comparer les réactions, le moteur évalue les mêmes options de secours. "
          "C’est une comparaison des avis privés, sans lancement de mission ni déclaration publique.\n")
    print("Pour isoler l’influence de l’exode, on recalcule chaque profil sur une copie de la fiche, "
          "en retirant uniquement le fait 67 des contextes publics. Les écarts indiquent l’effet de sa "
          "présence à la création du profil. Ils ne mesurent aucun souvenir.\n")
    effets = set()
    avis = set()
    for nom in noms:
        f = c.equipage[nom]
        profil = f[PN.CLE]
        assert any(x["id"] == 67 for x in profil["contextes"])
        metier = f["specialite"].replace("medecine", "médecine")
        print(f"### {nom} · {metier} · année de naissance {f['naissance']}\n")
        print(f"{profil['origine']['region']} · `{IDS.personne(c, nom)}`\n")
        for cle in P.histoires(c, nom):
            souvenir = P.HISTOIRES[cle]["resume"]
            if souvenir.startswith("A "):
                souvenir = nom + " a " + souvenir[2:]
            print(souvenir, f"(`passes/{cle}`)\n")
        etudes(c, nom)
        traits = [p[1].split(" : ")[-1].rstrip(".") for sujet in ("dispositions", "valeurs")
                  if (p := PN.propos(f, sujet))]
        print(f"{nom} " + " et ".join(traits).replace("parle volontiers de soi", "parle volontiers de sa vie") + ".\n")
        s, eq = effet_du_fait(c, nom, 67)
        effets.add((s, eq))
        ecarts = ", ".join(f"{axe} {v:+d}" if v else f"{axe} inchangée"
                           for axe, v in (("solidarité", s), ("équité", eq)))
        print(f"Effet du fait 67 · {ecarts}.\n")
        indice, _, motif = P.avis(c, nom, choix)
        avis.add(indice)
        print(f"**Avis calculé** — {choix[indice]['texte']}.")
        if motif:
            print(f"Le moteur rattache cet avis au souvenir `{motif}`.")
        print()
    # Ce témoin illustre une divergence possible, sans règle de désaccord obligatoire.
    assert len(effets) > 1 and len(avis) > 1
    print("## Ce que le capitaine reçoit\n")
    for nom in noms:
        assert not P.connues(c, nom)
        P.se_raconter(c, nom)
    recus = TEM.documents_prives(c, "confidences")
    assert [d["donnees"]["source"] for d in recus] == ["Tomas"]
    for d in recus:
        a = d["donnees"]
        print(f"**{a['source']}**, {a['canal']}, seconde {d['date']} — « {a['texte']} »\n")
    print("Aucun lien avec l’exode n’est établi par cet entretien. Les autres souvenirs restent privés.\n")
    partance(c)
    print("## Un parcours familial en situation d’essai\n")
    print("Le scénario suivant prépare une gestation, avance la date jusqu’au terme et place "
          "les adultes auprès du nouveau-né. Il isole les gestes du moteur. Il ne prétend pas "
          "que cette famille s’est formée spontanément pendant le premier jour.\n")
    Q.activer(c)
    if not F.debut_grossesse(c, "Maud", "Tomas"):
        raise ValueError("Gestation du témoin indisponible")
    g = F.etat(c)["grossesses"]["Maud"]
    c.jour = g["terme"]
    valeurs = {n: dict(c.equipage[n][PN.CLE]["valeurs"]) for n in noms}
    nom = F.naissance(c, g)
    assert all(c.equipage[n][PN.CLE]["valeurs"] == valeurs[n] for n in noms)
    e = F.enfants(c)[nom]
    print(f"**{nom}** · `{e['personne_id']}` · naissance à bord le jour {e['jour_naissance']}. "
          "La filiation est établie pour Maud et Tomas. Elle ne prouve aucun souvenir du nouveau-né.\n")
    evolutions = {}
    for adulte in ("Maud", "Tomas", "Awa"):
        plan = Q.Plan(c)
        poste = c.vie["quarts"]["gens"][adulte]
        poste["case"] = list(e["case"])
        avant = dict(c.equipage[adulte][PN.CLE]["valeurs"])
        for _ in range(10 if adulte == "Awa" else 1):
            c.vie["quarts"]["minute"] += 1
            if not EN.occuper_aidant(c, plan, adulte, poste, "travailler" if adulte == "Awa" else "libre"):
                raise ValueError("Geste du témoin indisponible")
        apres = c.equipage[adulte][PN.CLE]["valeurs"]
        assert avant == valeurs[adulte]
        if avant != apres:
            evolutions[adulte] = dict(apres)
        for axe in avant:
            if avant[axe] != apres[axe]:
                print(f"- {adulte} · conviction `{axe}` après le geste, de {avant[axe]} à {apres[axe]}.")
    assert all(c.equipage[n][PN.CLE]["valeurs"] == valeurs[n] for n in ("Awa", "Lin"))
    if exiger_evolution:
        assert {"Maud", "Tomas"} <= evolutions.keys(), "Raccord de conviction S3 absent ou inactif"
    if not evolutions:
        print("Sur le lot S4 seul, les gestes sont attestés. Aucune conviction n’a encore changé.\n")
    parcours = PF.parcours(c, e["personne_id"])
    assert [a["type"] for a in parcours] == ["naissance", "accompagnement", "accompagnement", "examen"]
    for acte in parcours:
        if "observation" in acte:
            piece = c.vie[TEM.CLE]["observations"][acte["observation"] - 1]
            assert piece["observateur"] == acte["participants"].get("aidant", acte["participants"].get("soignant"))
            assert piece["fondement"] == acte["reference"]
        print(f"- {acte['date']} s · {acte['type']} sur `{acte['coque']}` · `{acte['reference']}`")
    assert not TEM.vue_connaissances(c)
    print("\nChaque adulte dispose de l’observation de son propre geste. "
          "Le commandement n’a reçu aucun de ces comptes rendus. La déclaration de naissance "
          "ne communique ni le détail des soins ni un diagnostic.")
    c.succeder("Solène", "relève de contrôle")
    c = Carriere.importer(json.loads(json.dumps(c.exporter())))
    assert not TEM.documents_prives(c, "confidences")
    assert not TEM.vue_connaissances(c)
    assert PF.parcours(c, e["personne_id"]) == parcours
    for adulte, attendues in evolutions.items():
        fiche = c.equipage[adulte]
        assert fiche[PN.CLE]["valeurs"] == attendues
        souvenirs = [x for _, x in PN.souvenirs(fiche) if x["source"].get("enfant") == e["personne_id"]]
        souvenir, = souvenirs
        assert souvenir["genre"] == "vecu"
        soin, = (x for x in parcours if x["participants"].get("aidant") == fiche["personne_id"])
        assert souvenir["source"]["reference"] == soin["reference"]
        assert souvenir["date"] == soin["date"]
    print("\nAprès relève et rechargement, les quatre faits subsistent. "
          "La nouvelle titulaire ne reçoit pas les confidences de son prédécesseur.")

    if exiger_evolution:
        c.vie["quarts"]["minute"] += 2
        poste = c.vie["quarts"]["gens"]["Tomas"]
        poste["case"] = list(F.enfants(c)[nom]["case"])
        assert EN.occuper_aidant(c, Q.Plan(c), "Tomas", poste, "libre")
        second = PF.parcours(c, e["personne_id"])[-1]
        assert second["type"] == "accompagnement" and second["reference"] != parcours[2]["reference"]
        assert c.equipage["Tomas"][PN.CLE]["valeurs"] == evolutions["Tomas"]
        assert not TEM.vue_connaissances(c)
        print("\nAprès reprise, Tomas s’occupe de nouveau de l’enfant. "
              "Cette visite laisse une nouvelle trace sans répéter l’effet du premier geste.")

    if hasattr(PN, "souvenirs"):
        print()
        meme_archive()


if __name__ == "__main__":
    arguments = ArgumentParser()
    arguments.add_argument("--exiger-evolution", action="store_true", help="Pour la composition avec S3")
    portraits(arguments.parse_args().exiger_evolution)
