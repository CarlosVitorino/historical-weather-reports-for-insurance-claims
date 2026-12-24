"""Les mots du rapport standard en français. Mêmes clés que en.py (tests/test_i18n.py le vérifie)."""
MESSAGES = {
    "title": "Relevé météo historique",
    "product": "Relevé météo Weather Evidence",
    "footer": "{product} · {domain} — Page {page} sur {total} — Réf. : {report_id}",
    "decimal": ",",
    "months": "janvier,février,mars,avril,mai,juin,juillet,août,septembre,octobre,novembre,décembre",
    "date": "{day} {month} {year}",
    "compass": "N,NNE,NE,ENE,E,ESE,SE,SSE,S,SSO,SO,OSO,O,ONO,NO,NNO",
    "missing": "—",
    "partial": "au moins {value}",
    "unavailable": "indisponible",

    "cover.address": "Adresse",
    "cover.matched": "Localisée comme",
    "cover.date": "Date du sinistre",
    "cover.tz": "Journée locale, {tz}",
    "cover.id": "Référence",

    "short.heading": "En bref",
    "short.gust": "Rafale la plus forte mesurée : {speed} à {station}, à {distance} au {direction} de l'adresse, "
                  "à {time}.",
    "short.no_gust": "Aucune station à portée n'a mesuré de rafale à cette date.",
    "short.precip": "Précipitations à {station} ({distance} {direction}) : {amount}.",
    "short.no_precip": "Aucune station proche n'a relevé de hauteur de précipitations à cette date.",
    "short.temp": "Température à {station} : minimale {low}, maximale {high}.",
    "short.warnings": "{n} vigilance(s) officielle(s) couvrai(en)t l'adresse pendant la journée.",
    "short.no_warnings": "Aucune vigilance officielle ne couvrait l'adresse pendant la journée.",

    "stations.heading": "Les stations et ce qu'elles ont mesuré",
    "stations.intro": "Chaque valeur nomme la station qui l'a mesurée et sa position par rapport à l'adresse.",
    "stations.col.station": "Station",
    "stations.col.where": "Distance",
    "stations.col.gust": "Rafale max.",
    "stations.col.wind": "Vent moyen max.",
    "stations.col.temp": "Min. / max.",
    "stations.col.precip": "Précipitations",
    "stations.partial": "« au moins » : la station n'a pas transmis toutes les heures, son cumul est un minimum.",
    "stations.none": "Aucune station n'a transmis de mesure à cette date.",

    "warnings.heading": "Vigilances officielles",
    "warnings.col.name": "Vigilance",
    "warnings.col.issuer": "Émise par",
    "warnings.col.from": "Du",
    "warnings.col.to": "Au",
    "warnings.none": "Aucune en vigueur à l'adresse pendant la journée.",

    "limits.heading": "Ce que ce relevé peut dire, et ce qu'il ne dit pas",
    "limits.text": "Une station mesure le temps là où elle se trouve, pas à l'adresse ; plus elle est proche, plus "
                   "ses valeurs approchent ce qui s'est passé à l'adresse. Une valeur absente des relevés d'une "
                   "station est indiquée comme absente, jamais comme zéro. Ce relevé rapporte ce que les sources "
                   "publiques officielles ont enregistré ; ce n'est ni une expertise du bien ni un avis sur la cause "
                   "d'un sinistre.",

    "sources.heading": "Sources",
    "sources.col.name": "Source",
    "sources.col.licence": "Licence",
    "sources.col.status": "État",
    "sources.ok": "lue",
}
