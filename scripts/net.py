"""Network helpers shared by the HTTP and Kaggle source adapters."""

from __future__ import annotations

import urllib.request
from urllib.parse import urlparse

SENSITIVE_HEADERS = ("authorization", "proxy-authorization", "cookie")


def _drop_sensitive(headers: dict | None) -> None:
    if not headers:
        return
    for key in list(headers):
        if key.lower() in SENSITIVE_HEADERS:
            del headers[key]


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Strip credentials when a redirect leaves the original host.

    urllib copies request headers into the redirected request. Without this
    handler, a token sent to an API host would be forwarded to a storage or
    login host on a 302. Same-host redirects keep their headers.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is None:
            return None
        old_host = urlparse(req.full_url).netloc.lower()
        new_host = urlparse(newurl).netloc.lower()
        if old_host != new_host:
            _drop_sensitive(getattr(new, "headers", None))
            _drop_sensitive(getattr(new, "unredirected_hdrs", None))
        return new
