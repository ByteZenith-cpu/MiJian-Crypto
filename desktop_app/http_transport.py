"""Shared HTTP redirect policy for application network clients."""
from urllib.request import HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    """Reject redirects so API clients only trust their configured endpoint."""

    def redirect_request(self, request, file, code, message, headers, new_url):
        return None


def open_request(request, timeout):
    """Open one request without following redirects; preserve urllib errors."""
    return build_opener(NoRedirect()).open(request, timeout=timeout)
