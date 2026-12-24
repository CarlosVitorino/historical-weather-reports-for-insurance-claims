"""What every market's report holds, in one shape and in SI units, so the standard sections are written once.

model.py    the report: place, stations with their hours, warnings, sources (metres, m/s, mm, °C, UTC)
sources.py  the contract a data source meets, and the rule that a source which could not be read is "unavailable",
            never zero
sections.py the standard sections every market's report can print from the model
i18n/       their words, one table per language

A market keeps its own gather and its own extra sections; it fills a Report from what it gathered
(markets/<code>/standard.py) and the standard sections print it.
"""
