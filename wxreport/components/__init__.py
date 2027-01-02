"""The shared page components: every country's pages are drawn by these. A country gives data and words; where the
countries differ a little, the component takes an option for it, never a second copy in the country's package.

    shell      the header (menus, Order button, region picker, phone menu) and the footer of every page
    order      the order steps: form, the page around it, confirm and pay, status, payment unavailable
    now        the "right now" block that opens a storm page, with the page's one offer
    storm      breadcrumb, figures, a town's storm days (day card and list)

Words: i18n/<lang>.py, with regional variants holding only what differs (i18n/fr_BE.py). A component takes the page's
locale ("fr", "fr-BE", "nl", "en") and asks WORDS; tests/test_components.py checks that no country draws its own copy.
"""
from ..i18n import Messages

WORDS = Messages.load(__name__, default="en")
