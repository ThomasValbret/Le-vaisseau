"""Missions écrites au service de l'ONU : quatre pour le premier acte, puis l'escorte de l'Aurore. Ensuite, des courriers.

Effets d'un choix : rel (crédits relationnels par faction), service (avancement),
credits, jours (retard), choc (force d'un impact), drapeau (souvenir pour la suite).
« exige » nomme une tuile en état de marche ; « poste » un officier en poste ; « si » un drapeau déjà acquis.
"""

MISSIONS = (
    {
        "id": "premiere_parole", "titre": "Première parole", "de": "Terre", "vers": "Lune", "delai": 40, "indemnite": 600,
        "ordre": "Portez à la Lune les noms des 1 312 morts de Pallas. La liste officielle en compte 1 300. "
                 "L'ONU admet enfin l'erreur et veut que vous le disiez en personne.",
        "etapes": ({
            "moment": "arrivee",
            "texte": "Le préfet lunaire vous reçoit seul. « Douze morts de plus, à la veille d'un vote… "
                     "Lisez l'ancienne liste. Je saurai m'en souvenir. »",
            "choix": (
                {"texte": "Lire les 1 312 noms devant tous", "effets": {"rel": {"ONU": 6, "Lune": 3}, "service": 12, "drapeau": "parole_tenue"},
                 "suite": "La lecture dure deux heures. À la fin, des familles viennent toucher la coque."},
                {"texte": "Lire l'ancienne liste", "effets": {"rel": {"Lune": 9, "ONU": -2}, "service": 4, "drapeau": "liste_tronquee"},
                 "suite": "Le préfet vous serre la main trop longtemps. Tomas a gardé une copie de la vraie liste."},
                {"texte": "Remettre la vraie liste au préfet, sans la lire", "effets": {"rel": {"ONU": 2, "Lune": 4}, "service": 7},
                 "suite": "Vous avez obéi à la lettre. Awa vous demande si cela suffit."},
            )},),
    },
    {
        "id": "la_passagere", "titre": "La passagère", "de": "Lune", "vers": "Mars", "delai": 40, "indemnite": 1600, "passagers": 1,
        "ordre": "Conduisez la médiatrice Inès Okonkwo à Mars. Elle doit y signer un accord sur l'eau. "
                 "Trois personnes seulement connaissent son trajet, vous compris.",
        "etapes": (
            {"moment": "route", "si": "liste_tronquee",
             "texte": "La médiatrice a lu la copie de Tomas. « Douze noms manquaient à votre lecture. Pourquoi vous croirait-on sur Mars ? »",
             "choix": (
                {"texte": "Avouer, et lui dire qui l'a demandé", "effets": {"rel": {"ONU": 3, "Lune": -5}, "service": 3, "drapeau": "aveu"},
                 "suite": "Elle note le nom du préfet. « Voilà une parole utile. »"},
                {"texte": "Se taire", "effets": {"rel": {"ONU": -2}}, "suite": "Elle prend désormais ses repas seule."})},
            {"moment": "route",
             "texte": "Elle s'effondre au dîner. Awa reconnaît un poison lent. Le remède existe sur Mars, mais il faut tenir jusque-là.",
             "choix": (
                {"texte": "La maintenir en vie sur le lit médical", "exige": "medical", "poste": "medecin", "effets": {"rel": {"ONU": 4, "Mars": 3}, "service": 6, "drapeau": "mediatrice_sauve"},
                 "suite": "Awa ne quitte pas son chevet. À l'approche de Mars, la médiatrice ouvre les yeux."},
                {"texte": "Demander le remède par radio, au risque de révéler sa présence", "exige": "transmissions",
                 "effets": {"rel": {"Mars": 4}, "service": 3, "choc": 700, "drapeau": "mediatrice_sauve"},
                 "suite": "La réponse arrive, un drone aussi. Il explose contre la coque, mais elle vivra."},
                {"texte": "Ne rien faire et consigner les faits", "effets": {"rel": {"ONU": -6, "Mars": -4}, "drapeau": "mediatrice_morte"},
                 "suite": "Elle meurt au vingtième jour. Personne ne parle à table."})},
            {"moment": "arrivee",
             "texte": "Mars exige de savoir qui, à bord, a pu l'empoisonner. Jun a servi le repas. Rien d'autre ne l'accuse.",
             "choix": (
                {"texte": "Refuser de livrer Jun sans preuve", "effets": {"rel": {"Mars": -2, "ONU": 2}, "service": 6, "drapeau": "jun_defendu"},
                 "suite": "Jun ne dit pas merci. Le lendemain, tous les outils de l'atelier sont rangés."},
                {"texte": "Laisser Mars l'interroger", "effets": {"rel": {"Mars": 5}, "service": 3, "jours": 4},
                 "suite": "Il revient au bout de quatre jours, innocent et silencieux."})},
        ),
    },
    {
        "id": "deux_versions", "titre": "Deux versions", "de": "Mars", "vers": "Ceinture", "delai": 50, "indemnite": 2000, "grade": 1,
        "ordre": "Annoncez à la Ceinture que la Terre lui rend le contrôle de ses ports. Le texte est scellé.",
        "etapes": (
            {"moment": "route",
             "texte": "Un second message arrive, avec la bonne signature : l'ONU aurait changé d'avis, les ports resteraient à la Terre. "
                      "À cette distance, demander confirmation prend du temps.",
             "choix": (
                {"texte": "Comparer les sceaux avec l'archive du bord", "exige": "archive", "effets": {"jours": 2, "service": 5, "drapeau": "faux_prouve"},
                 "suite": "Le sceau est presque parfait. Il date d'avant l'Incident : c'est un faux."},
                {"texte": "Attendre une confirmation de la Terre", "exige": "transmissions", "effets": {"jours": 6, "service": 2, "drapeau": "faux_prouve"},
                 "suite": "« Nous n'avons rien envoyé. » Quelqu'un connaît votre route."},
                {"texte": "Croire le second message", "effets": {"drapeau": "faux_cru"}, "suite": "Vous réécrivez l'annonce dans la nuit."})},
            {"moment": "arrivee", "si": "faux_prouve",
             "texte": "Dix mille mineurs écoutent. Vous détenez l'annonce, et la preuve d'une manipulation venue de Vénus.",
             "choix": (
                {"texte": "Annoncer l'accord et révéler le faux", "effets": {"rel": {"Ceinture": 9, "ONU": 5, "Vénus": -6}, "service": 18},
                 "suite": "La nouvelle fera le tour du système, portée par des gens qui vous ont vu la dire."},
                {"texte": "Annoncer l'accord et taire le faux", "effets": {"rel": {"Ceinture": 7, "ONU": 7, "Vénus": 4}, "service": 14, "drapeau": "secret_venus"},
                 "suite": "Vénus apprend votre silence. Elle vous doit quelque chose."})},
            {"moment": "arrivee", "si": "faux_cru",
             "texte": "Dix mille mineurs écoutent. Au premier rang, une femme tient un drapeau aux couleurs de la Ceinture.",
             "choix": (
                {"texte": "Annoncer que les ports restent à la Terre", "effets": {"rel": {"Ceinture": -8, "ONU": -6}, "service": 2, "choc": 500},
                 "suite": "Une émeute éclate au quai. Trois jours plus tard, vous apprenez que vous avez menti sans le savoir."},
                {"texte": "Avouer que vous avez deux versions et que vous doutez", "effets": {"rel": {"Ceinture": 5, "ONU": -1}, "service": 9, "jours": 5},
                 "suite": "Un silence, puis quelqu'un dit : « Alors, attendons ensemble. » La vérité arrive cinq jours après."})},
        ),
    },
    {
        "id": "le_temoin", "titre": "Le témoin", "de": "Ceinture", "vers": "Terre", "delai": 60, "indemnite": 3000, "passagers": 1, "grade": 1,
        "ordre": "Ramenez à la Terre Oskar Brandt, technicien de Pallas. Il était là le jour de l'Incident et accepte de parler.",
        "etapes": (
            {"moment": "route",
             "texte": "Un vaisseau sans nom s'aligne sur votre route. Il ne répond pas, et il accélère.",
             "choix": (
                {"texte": "Abattre ses missiles", "exige": "antimissile", "effets": {"service": 8, "rel": {"ONU": 4}, "choc": 300},
                 "suite": "Trois éclairs, puis plus rien. Un éclat a passé."},
                {"texte": "Tourner le flanc de la soute et tenir le cap", "effets": {"service": 6, "choc": 1600},
                 "suite": "Le choc court dans toute la coque. Maud est déjà en route avec ses plaques."},
                {"texte": "Leur parler du faux que vous avez tu", "si": "secret_venus", "effets": {"service": 6, "rel": {"Vénus": -4}},
                 "suite": "Le vaisseau coupe ses moteurs. Votre silence valait donc une vie."})},
            {"moment": "arrivee",
             "texte": "Brandt avoue avant l'audience : il a cru l'ordre, et c'est lui qui a ouvert le premier sas. L'ONU préférerait un héros.",
             "choix": (
                {"texte": "Le laisser tout dire", "effets": {"rel": {"ONU": 5, "Ceinture": 4}, "service": 16, "drapeau": "verite_pallas"},
                 "suite": "Il parle quarante minutes. Personne ne l'applaudit, et personne ne le condamne."},
                {"texte": "Lui conseiller de taire son geste", "effets": {"rel": {"ONU": 11}, "service": 10, "drapeau": "heros_pallas"},
                 "suite": "On lui remet une médaille. Il vous la donne le soir même."})},
        ),
    },
    {
        # Un aller-retour : « ua » est la distance de la limite, l'orbite de Neptune.
        "id": "escorte_aurore", "titre": "Jusqu'au bord", "de": "Terre", "vers": "Terre", "ua": 30, "limite": "l'orbite de Neptune",
        "delai": 150, "indemnite": 8000, "grade": 2, "reportable": True, "ravitaille": True,
        "ordre": "L'Aurore part pour Alpha du Centaure. À bord, neuf mille personnes, dont aucune ne reviendra. Escortez-la jusqu'à "
                 "l'orbite de Neptune, puis revenez dire à la Terre ce que vous avez vu. Elle vous ravitaille à l'aller ; le retour est à votre charge.",
        "etapes": (
            {"moment": "depart",
             "texte": "Au quai, le manifeste de l'Aurore porte 9 000 noms. Solène en compte 9 001. Quelqu'un est monté sans le dire.",
             "choix": (
                {"texte": "Prévenir l'Aurore et l'ONU", "effets": {"service": 6, "rel": {"ONU": 3}},
                 "suite": "C'est un père de Pallas, refusé à la sélection. On le débarque devant les caméras."},
                {"texte": "Chercher qui c'est, puis vous taire", "effets": {"service": 3, "rel": {"Ceinture": 5}, "drapeau": "passager_tu"},
                 "suite": "Un père de Pallas, refusé à la sélection. Il vous remercie d'un signe, et disparaît dans la foule."})},
            {"moment": "route",
             "texte": "Orbite de Neptune. Le Soleil n'est plus qu'une étoile trop vive. L'Aurore a encore une place. "
                      "Lin la demande : elle est à elle si vous signez, et c'est un départ sans retour.",
             "choix": (
                {"texte": "Signer", "effets": {"service": 6, "rel": {"ONU": 3}, "debarque": "Lin", "drapeau": "lin_partie"},
                 "suite": "Lin laisse ses outils à Jun, étiquetés un par un."},
                {"texte": "Refuser : le bord a besoin de Lin", "effets": {"service": 6, "drapeau": "lin_retenue"},
                 "suite": "Lin retourne à son poste sans un mot. Personne ne s'assied à côté de vous ce soir-là."})},
            {"moment": "route",
             "texte": "L'Aurore allume son moteur principal. Avant de se taire, son capitaine vous transmet une mesure : "
                      "un réservoir fuit, l'arrivée pourrait prendre dix ans de plus. Il vous laisse juge de ce qu'il faut en dire.",
             "choix": (
                {"texte": "Lui céder vos pièces de rechange", "exige": "atelier", "effets": {"service": 12, "credits": -1500, "rel": {"ONU": 4}, "drapeau": "aurore_reparee"},
                 "suite": "Six jours de travail à deux équipages, puis la fuite s'arrête. Idriss a gravé vos noms à l'intérieur.", },
                {"texte": "Promettre de tout dire à la Terre", "effets": {"service": 6, "drapeau": "fuite_connue"},
                 "suite": "« Merci. Qu'ils sachent, même s'ils ne peuvent rien. »"},
                {"texte": "Promettre de n'en parler à personne", "effets": {"service": 3, "drapeau": "fuite_tue"},
                 "suite": "« Laissez-leur le départ qu'ils ont payé. » La lumière du moteur met une heure à faiblir."})},
            {"moment": "arrivee",
             "texte": "Sur Terre, des milliards de gens attendent. Des images du départ circulent déjà, presque toutes fabriquées. On vous tend le micro.",
             "choix": (
                {"texte": "Dire tout ce que vous avez vu", "effets": {"service": 16, "rel": {"ONU": 2, "Lune": 4, "Mars": 4, "Ceinture": 4}, "drapeau": "depart_vrai"},
                 "suite": "On vous croit. Dans quarante-cinq ans, il faudra quelqu'un pour s'en souvenir."},
                {"texte": "Dire seulement que le départ fut beau", "effets": {"service": 12, "rel": {"ONU": 9}, "drapeau": "depart_beau"},
                 "suite": "C'est vrai aussi. Le reste vous appartient désormais."})},
        ),
    },
)

COURRIERS = (
    "Un jugement que la famille du condamné ne croira que d'une bouche humaine.",
    "Le résultat d'une élection contestée.",
    "Un avis de fin de quarantaine.",
    "La mort d'un ambassadeur, et ses dernières volontés.",
    "Les vrais chiffres d'une récolte.",
)
