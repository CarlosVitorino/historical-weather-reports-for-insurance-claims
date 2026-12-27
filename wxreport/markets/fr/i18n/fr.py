"""Les mots du marché français en français : types de sinistre, états de commande, filtres des pages tempêtes.

Text holding {email} is filled in by the caller; {year} and {kmh} by the storm pages."""
MESSAGES = {
    'kind.tempete': 'Tempête, coup de vent',
    'kind.grele': 'Grêle, orage',
    'kind.eau': 'Pluie, dégât des eaux, inondation',
    'kind.gel': 'Gel, neige, canalisations gelées',
    'kind.route': 'Accident de la route (verglas, brouillard, pluie)',
    'kind.autre': 'Autre, ou je ne sais pas',
    'status.wait_pay.title': 'En attente du paiement…',
    'status.wait_pay.body': '<p class="fine">Cette page se met à jour toute seule. Si vous avez fermé la page de '
                            "paiement sans payer, rien n'a été débité.</p>",
    'status.building.title': 'Paiement reçu — production du relevé',
    'status.building.body': '<p>Lecture des fichiers de stations Météo-France autour de votre adresse. Une minute '
                            'environ, parfois plus si les fichiers du département doivent être téléchargés.</p><p '
                            'class="fine">Cette page se met à jour toute seule, et nous vous envoyons le relevé à '
                            '{email}.</p>',
    'status.refunded.title': 'Cette commande a été remboursée',
    'status.refunded.body': '',
    'status.failed.title': 'Votre paiement est en sécurité, mais le relevé a rencontré un problème',
    'status.failed.body': '<p>Nous sommes prévenus et vous enverrons le relevé ou un remboursement à {email}.</p>',
    'colour.3': 'orange',
    'colour.4': 'rouge',
    'storms.period.30d': '30 derniers jours',
    'storms.period.12m': '12 derniers mois',
    'storms.period.year': 'Cette année',
    'storms.period.all': 'Depuis {year}',
    'storms.kind.all': 'Toutes',
    'storms.kind.vent': 'Rafales {kmh} km/h+',
    'storms.kind.grele': 'Grêle',
    'storms.kind.vigilance': 'Vigilance orange ou rouge',
    'storms.sort.date': 'Date',
    'storms.sort.gust': 'Plus forte rafale',
}
