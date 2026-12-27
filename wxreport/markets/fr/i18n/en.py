"""France's words in English: claim types, order states, storm page filters. Same keys as fr.py.

Text holding {email} is filled in by the caller; {year} and {kmh} by the storm pages."""
MESSAGES = {
    'kind.tempete': 'Storm, high wind',
    'kind.grele': 'Hail, thunderstorm',
    'kind.eau': 'Rain, water damage, flooding',
    'kind.gel': 'Frost, snow, frozen pipes',
    'kind.route': 'Road accident (ice, fog, rain)',
    'kind.autre': 'Other, or not sure',
    'status.wait_pay.title': 'Waiting for payment…',
    'status.wait_pay.body': '<p class="fine">This page updates by itself. If you closed the payment page without '
                            'paying, nothing was charged.</p>',
    'status.building.title': 'Payment received — building your report',
    'status.building.body': '<p>Reading the Météo-France station files around your address. About a minute, '
                            "sometimes more if the département's files must be downloaded first.</p><p "
                            'class="fine">This page updates by itself, and we email the report to {email}.</p>',
    'status.refunded.title': 'This order was refunded',
    'status.refunded.body': '',
    'status.failed.title': 'Your payment is safe, but the report ran into a problem',
    'status.failed.body': '<p>We have been alerted and will send the report or a refund to {email}.</p>',
    'colour.3': 'orange',
    'colour.4': 'red',
    'storms.period.30d': 'Last 30 days',
    'storms.period.12m': 'Last 12 months',
    'storms.period.year': 'This year',
    'storms.period.all': 'Since {year}',
    'storms.kind.all': 'All',
    'storms.kind.vent': 'Gusts {kmh} km/h+',
    'storms.kind.grele': 'Hail',
    'storms.kind.vigilance': 'Orange or red warning',
    'storms.sort.date': 'Date',
    'storms.sort.gust': 'Highest gust',
}
