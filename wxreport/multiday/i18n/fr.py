"""Les mots du relevé sur plusieurs jours, en français. Mêmes clés que en.py (tests/test_i18n.py le vérifie).
Jamais « certificat » ni « officiel » pour notre relevé : il reprend des données publiques."""
MESSAGES = {
    "decimal": ",",
    "months": "janvier,février,mars,avril,mai,juin,juillet,août,septembre,octobre,novembre,décembre",
    "months_short": "janv.,févr.,mars,avr.,mai,juin,juil.,août,sept.,oct.,nov.,déc.",
    "weekdays": "lun.,mar.,mer.,jeu.,ven.,sam.,dim.",
    "date": "{day} {month} {year}",
    "date_short": "{day} {month}",
    "compass": "N,NNE,NE,ENE,E,ESE,SE,SSE,S,SSO,SO,OSO,O,ONO,NO,NNO",
    "missing": "—",
    "partial": "≥ {value}",
    "unavailable": "indisponible",
    "period": "du {start} au {end}",
    "days": "{n} jours",
    "one_day": "1 jour",

    "title": "Météo sur plusieurs jours",
    "product": "Relevé Weather Evidence sur plusieurs jours",
    "footer": "{product} · {domain} — Page {page} sur {total} — Réf. : {report_id}",
    "cover.address": "Adresse",
    "cover.matched": "Localisée comme",
    "cover.period": "Période",
    "cover.days": "Jours",
    "cover.days_value": "{n}, chacun un jour calendaire local ({tz})",
    "cover.id": "Référence",
    "cover.intro": "Ce que les stations météo publiques les plus proches ont mesuré chaque jour de la période : "
                   "température la plus basse et la plus haute, pluie et rafale la plus forte. Chaque valeur nomme la "
                   "station qui l'a mesurée et sa position par rapport à l'adresse.",

    "sum.heading": "La période en un coup d'œil",
    "sum.col.what": "Nombre de jours",
    "sum.col.n": "Jours",
    "sum.col.which": "Lesquels",
    "sum.rain_low": "Pluie de {amount} ou plus",
    "sum.rain_high": "Pluie de {amount} ou plus",
    "sum.frost": "Température la plus basse sous {temp}",
    "sum.gust_low": "Rafale de {speed} ou plus",
    "sum.gust_high": "Rafale de {speed} ou plus",
    "sum.no_data": "pas de mesure",
    "sum.none": "aucun",
    "sum.missing_days": "{n} des {total} jours n'ont pas de mesure à cette station : ils ne sont pas comptés.",
    "sum.facts": "Totaux et extrêmes",
    "sum.total_rain": "Pluie sur la période",
    "sum.wettest": "Jour le plus pluvieux",
    "sum.strongest": "Rafale la plus forte",
    "sum.coldest": "Nuit la plus froide",
    "sum.warmest": "Jour le plus chaud",
    "sum.at": "{value} le {day}",
    "sum.at_time": "{value} le {day} à {time}",
    "sum.no_station": "Aucune station à portée n'a relevé cette grandeur pendant la période.",

    "ref.heading": "Stations de référence",
    "ref.intro": "Chaque grandeur est lue à la station la plus proche qui la mesure. Un jour que cette station n'a "
                 "pas publié reste vide : le relevé ne le complète jamais avec une autre station.",
    "ref.col.what": "Grandeur",
    "ref.col.station": "Station",
    "ref.col.where": "Depuis l'adresse",
    "ref.col.days": "Jours publiés",
    "ref.temp": "Température",
    "ref.precip": "Pluie",
    "ref.gust": "Rafales",

    "daily.heading": "Jour par jour",
    "daily.intro": "Température à {temp} ; pluie à {precip} ; rafales à {gust}. « ≥ » signale un cumul qui ne compte "
                   "pas des heures que la station n'a pas publiées : la vraie hauteur est au moins celle-là.",
    "daily.col.date": "Date",
    "daily.col.low": "Min.",
    "daily.col.high": "Max.",
    "daily.col.precip": "Pluie",
    "daily.col.gust": "Rafale max.",
    "daily.col.marks": "Seuils",
    "daily.none": "aucune station",
    "mark.rain": "pluie",
    "mark.heavy": "forte pluie",
    "mark.frost": "gel",
    "mark.wind": "vent",
    "mark.storm": "tempête",

    "stations.heading": "Chaque station, jour par jour",
    "stations.intro": "Les stations autour de l'adresse, de la plus proche à la plus éloignée, chacune avec ses "
                      "propres mesures.",
    "stations.title": "{name} · {distance} {direction} · {network}",
    "stations.col.wind": "Vent max.",
    "stations.no_report": "Cette station n'a publié aucune observation pour la période.",
    "stations.none": "Aucune station à portée n'a publié d'observation pour la période.",

    "warnings.heading": "Vigilances et alertes de la période",
    "warnings.col.name": "Vigilance",
    "warnings.col.issuer": "Émise par",
    "warnings.col.from": "Du",
    "warnings.col.to": "Au",
    "warnings.none": "Aucune vigilance ni alerte ne couvrait l'adresse pendant la période.",
    "warnings.not_read": "Ce relevé ne reprend pas les alertes pour ce pays.",

    "limits.heading": "Ce que ce relevé peut dire, et ce qu'il ne dit pas",
    "limits.text": "Une station mesure le temps là où elle se trouve, pas à l'adresse ; plus elle est proche, plus "
                   "ses valeurs sont proches de ce qui s'est passé à l'adresse. Une valeur absente du registre d'une "
                   "station est indiquée comme absente, jamais comme zéro, et un jour sans mesure n'est jamais compté "
                   "comme un jour sec ou calme. Les seuils sont des repères courants, pas les clauses d'un contrat ou "
                   "d'une police : comparez chaque jour aux conditions qui s'appliquent à vous. Ce relevé reprend ce "
                   "que des sources publiques ont enregistré ; ce n'est ni une expertise du site ni un avis sur la "
                   "cause d'un sinistre ou d'un retard.",

    "sources.heading": "Sources",
    "sources.col.name": "Source",
    "sources.col.licence": "Licence",
    "sources.col.status": "État",
    "sources.ok": "lue",
    "sources.notes": "Non lu lors de la constitution du relevé : {notes}",

    "name": "Plusieurs jours",
    "menu": "Chaque jour d'une date à une autre, jusqu'à 31 jours",
    "page.title": "Relevé météo sur plusieurs jours pour une adresse — {price}",
    "page.description": "Chaque jour d'une date à une autre, jusqu'à 31 jours, aux stations météo les plus proches "
                        "d'une adresse : températures, pluie, rafale max. {price} de 1 à 31 jours.",
    "page.eyebrow": "Météo sur plusieurs jours",
    "page.h1": "Chaque jour d'une période, à votre adresse.",
    "page.lede": "Choisissez un premier et un dernier jour, jusqu'à 31 jours. Le relevé donne pour chaque jour les "
                 "températures, la pluie et la rafale la plus forte aux stations les plus proches, et compte les "
                 "jours au-dessus des seuils courants. {price} pour toute la période, quelle que "
                 "soit sa durée.",
    "page.points": "Jusqu'à 31 jours|Un seul prix, {price}|PDF en quelques minutes",
    "page.form_title": "Adresse et période",
    "page.uses_title": "À quoi il sert",
    "page.uses": "Retards de chantier|Comptez les jours de pluie, de gel ou de vent qu'un constructeur invoque, ou "
                 "vérifiez-les, jour par jour à la station la plus proche.##Dégâts qui se sont accumulés|Une fuite, de "
                 "l'humidité ou une toiture qui a cédé après une période pluvieuse ou de gel : toute la période, pas "
                 "seulement le jour de la découverte.##Une tempête sur plusieurs jours|Rafales et pluie du premier au "
                 "dernier jour.##Date incertaine|Les semaines autour du sinistre, pour "
                 "retrouver le bon jour.",
    "page.inside_title": "Ce que contient le relevé",
    "page.inside": "Un résumé de la période : jours de pluie, de gel et de fortes rafales, et les extrêmes|Un tableau "
                   "jour par jour aux stations de référence, avec la distance et la direction de chaque station|Les "
                   "jours de chaque station voisine|Sources, licences et limites",
    "page.inside_warnings": "Les vigilances et alertes de la période",
    "page.preview_title": "Un tableau jour par jour, comme celui-ci",
    "page.preview_note": "Lignes d'exemple. Votre relevé donne les valeurs mesurées pour votre adresse et vos dates.",
    "page.compare_title": "Un jour ou plusieurs ?",
    "page.compare": "Pour une date de sinistre, le relevé standard ({single}) détaille la journée heure par heure. "
                    "Pour une suite de jours, ce relevé met chaque jour côte à côte.",
    "page.faq_title": "Questions",
    "page.faq": "Le prix est-il le même pour 2 jours et pour 31 ?|Oui : {price} pour toute période de 1 à 31 jours.##"
                "Jusqu'à quand puis-je remonter ?|Depuis {min_year}, jusqu'à hier.##Quelles stations ?|Les stations "
                "météo publiques les plus proches qui ont publié pendant la période. Chaque valeur nomme sa station, "
                "avec sa distance et sa direction depuis l'adresse.##Et si une station a manqué un jour ?|Ce jour "
                "reste vide. Le relevé ne comble jamais un trou avec la valeur d'une autre station et ne le compte "
                "pas comme un jour sec.",
    "form.address": "Adresse",
    "form.address_ph": "Commencez à taper l'adresse",
    "form.map_hint": "Ou cliquez sur la carte. L'adresse et le point restent synchronisés.",
    "form.pinned": "Point placé",
    "form.map_note": "Tapez l'adresse ci-dessus ou cliquez sur le lieu sur la carte.",
    "form.lat": "Latitude",
    "form.lon": "Longitude",
    "form.start": "Premier jour",
    "form.end": "Dernier jour",
    "form.span": "Jusqu'à 31 jours, bornes comprises. Dates du {min} à hier.",
    "form.report_lang": "Langue du relevé",
    "form.email": "E-mail de réception",
    "form.email_ph": "vous@exemple.fr",
    "form.continue": "Continuer",
    "form.fine": "Vous verrez ensuite l'emplacement exact et la période avant de payer {price}.",
    "form.count": "{n} jours",

    "err.email": "Indiquez une adresse e-mail valide : le relevé y est envoyé.",
    "err.start": "Indiquez le premier jour.",
    "err.end": "Indiquez le dernier jour.",
    "err.order": "Le dernier jour est avant le premier. Inversez-les ou choisissez à nouveau les dates.",
    "err.too_long": "Cela fait {n} jours. Choisissez 31 jours au plus.",
    "err.too_old": "Les relevés couvrent les dates à partir du {min}.",
    "err.not_over": "Le dernier jour n'est pas encore terminé à cette adresse. Les relevés portent sur des jours "
                    "passés.",
    "err.coords": "La latitude et la longitude doivent être des nombres.",
    "err.both": "Indiquez la latitude et la longitude, ou aucune des deux.",
    "err.no_address": "Indiquez l'adresse, ou placez un point sur la carte.",
    "err.not_found": "Adresse introuvable. Choisissez une suggestion, ajoutez le code postal et la commune, ou placez "
                     "un point sur la carte.",
    "err.down": "Le service d'adresses n'a pas répondu. Réessayez dans une minute, ou placez un point sur la carte.",
    "err.outside": "Ce lieu est en dehors de la zone couverte par ce site.",
    "err.title": "Vérifiez vos informations",

    "confirm.title": "Vérifiez votre commande",
    "confirm.step": "Étape 2 sur 3",
    "confirm.location": "Emplacement",
    "confirm.report": "Relevé",
    "confirm.report_value": "Météo sur plusieurs jours : température, pluie et rafales, jour par jour",
    "confirm.period": "Période",
    "confirm.lang": "Langue",
    "confirm.to": "Envoi à",
    "confirm.price": "Prix",
    "confirm.price_note": "pour toute la période · un relevé, sans abonnement",
    "confirm.vat": "TVA comprise",
    "confirm.pay": "Commander et payer {price}",
    "confirm.edit": "Modifier",
    "confirm.pin": "Le relevé est centré sur le point affiché. Si ce n'est pas le bon lieu, choisissez Modifier et "
                   "déplacez le point.",
    "confirm.not_ready": "Le paiement n'est pas encore configuré sur ce serveur.",
    "confirm.map": "Carte de l'emplacement du relevé",
    "confirm.how_pin": "point sur la carte {lat}, {lon}",
    "confirm.how_address": "adresse trouvée",
    "status.step": "Étape 3 sur 3",
    "status.heading": "Votre relevé météo",
    "status.wait.title": "En attente du paiement",
    "status.wait.head": "En attente de la confirmation du paiement…",
    "status.wait.text": "Cette page se met à jour toute seule. Si vous avez fermé la page de paiement sans payer, "
                        "rien n'a été débité.",
    "status.building.title": "Production du relevé",
    "status.building.head": "Paiement reçu : production de votre relevé",
    "status.building.text": "Lecture des mesures de chaque station sur les {n} jours. Cela prend en général quelques "
                            "minutes. Cette page se met à jour toute seule, et le relevé est aussi envoyé à {email}.",
    "status.ready.title": "Votre relevé est prêt",
    "status.ready.id": "Référence",
    "status.ready.download": "Télécharger le PDF",
    "status.ready.keep": "Ajoutez cette page à vos favoris pour le retélécharger.",
    "status.ready.sent": "Une copie a été envoyée à {email}.",
    "status.ready.sending": "Nous envoyons une copie à {email}.",
    "status.refunded": "Cette commande a été remboursée",
    "status.failed.title": "Nous nous en occupons",
    "status.failed.head": "Votre paiement est en sécurité, mais la production du relevé a échoué",
    "status.failed.text": "Nous avons été prévenus et écrirons à {email} avec le relevé ou un remboursement.",
    "status.unavailable.title": "Paiement indisponible",
    "status.unavailable.text": "La page de paiement n'a pas pu s'ouvrir. Rien n'a été débité. Réessayez dans une "
                               "minute.",
    "status.unavailable.retry": "Réessayer",

    "mail.subject": "Votre relevé météo {period} — {report_id}",
    "mail.ready": "Votre relevé météo sur plusieurs jours est prêt.",
    "mail.download": "Télécharger le relevé (PDF)",
    "mail.attached": "le PDF est aussi joint à ce message.",
    "mail.id": "Référence",
    "mail.about": "Le relevé reprend des données météo publiques ({sources}). Ce n'est ni un document délivré par un "
                  "organisme public ni une expertise. Conservez la référence : elle désigne toujours le même fichier.",
    "mail.waiver": "Avant de payer, vous avez demandé la fourniture immédiate de ce contenu numérique et reconnu perdre votre droit de rétractation dès sa livraison.",
    "mail.help": "Une question ou un problème ? Répondez à ce message ou écrivez à",
}
