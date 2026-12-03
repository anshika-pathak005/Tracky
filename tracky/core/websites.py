"""Browser identity and privacy-preserving address normalization."""
import ntpath
import re
from urllib.parse import urlsplit

BROWSERS = {'chrome.exe', 'msedge.exe', 'brave.exe'}
UNKNOWN = 'Unknown website'


def is_browser(path):
    return bool(path and ntpath.basename(path).lower() in BROWSERS)


def domain_from_address(address):
    """Return a hostname (and local development port), never a full URL."""
    if not isinstance(address, str):
        return UNKNOWN
    address = address.strip()
    if not address or any(c.isspace() for c in address):
        return UNKNOWN
    try:
        if address.startswith(('chrome://', 'edge://', 'brave://', 'about:', 'file:')):
            return UNKNOWN
        parsed = urlsplit(address if '://' in address else 'https://' + address)
        host = parsed.hostname
        if parsed.scheme not in ('http', 'https') or not host or parsed.username or parsed.password:
            return UNKNOWN
        host = host.lower().rstrip('.')
        if host.startswith('www.'):
            host = host[4:]
        if not re.fullmatch(r'[a-z0-9.-]+', host) or ('.' not in host and host != 'localhost'):
            return UNKNOWN
        if host in ('localhost', '127.0.0.1') and parsed.port:
            return f'{host}:{parsed.port}'
        return host
    except ValueError:
        return UNKNOWN
