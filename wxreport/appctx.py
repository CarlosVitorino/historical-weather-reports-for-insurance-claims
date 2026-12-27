"""What web.create_app hands each market when it registers the market's routes."""
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass
class AppContext:
    cfg: Any                          # config.Settings
    store: Any                        # store.Store
    fulfiller: Any                    # fulfil.Fulfiller
    limiter: Any                      # ratelimit.Limiter
    warnings: Any                     # wxwarnings.Warnings: official warnings, shared by every market's pages
    log_view: Callable[..., None]     # log_view(request, kind="page_view"): a visit, for /admin's funnel
    order_or_404: Callable[[str, str], dict]   # the order with this id and token, or 404
    resources: dict = field(default_factory=dict)   # a market's own databases, given by tests (storm_db, wind_db)
    on_startup: list[Callable[[], Any]] = field(default_factory=list)   # background syncs to start with the server
    # () → (sitemap entries [(path, last change)], hreflang alternates {path: [(hreflang, absolute url)]})
    sitemap: list[Callable[[], tuple[list[tuple[str, date]], dict]]] = field(default_factory=list)
