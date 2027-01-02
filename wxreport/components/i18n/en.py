"""The shared components' words in English."""
MESSAGES = {
    # -- the "right now" block (components/now.py) -------------------------------------------------------------------
    "now.now": "Right now",
    "now.today": "Today",
    "now.yesterday": "Yesterday",
    "now.coming": "Coming up",
    "now.tomorrow": "tomorrow",
    "now.midnight": "midnight",
    "now.midnight_tomorrow": "midnight tomorrow",
    "now.at": "{c} {d}",                    # a time on another day: "6:00 AM tomorrow"
    "now.stamp": "{c}, {d}",                # when we read the warnings: "2:59 PM CST, January 2"
    "now.kicker_day": "{w}, {d}",           # "Yesterday, December 31"
    "now.until": "until {b}",
    "now.from": "from {a} to {b}",
    "now.on_day": "{d}, {s}",
    "now.over": "Ended at {b}",
    # No warning: said of our own reading at its time (it can be minutes old, and a warning can start since), with the
    # issuer's live page beside it; the line above gives the date
    "now.calm_check": "No warning at our {c} check",
    "now.calm_bulletin": "No warning in the {c} bulletin",
    "now.live": "Warnings as they are issued: {src}",
    "now.do_now": "What to do now",
    "now.do": "What to do",
    "now.damage": "Damage at your home?",
    "now.check": "Check my address",
    # -- header and footer (components/shell.py) ---------------------------------------------------------------
    'shell.reports': 'Reports',
    'shell.resources': 'Resources',
    'shell.all_reports': 'All reports',
    'shell.order': 'Order',
    'shell.menu': 'Menu',
    'shell.contact': 'Contact:',
}
