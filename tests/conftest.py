import pytest
import os
import sys

# Add the project root directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


# Address returned for any hostname the fake resolver doesn't special-case.
# Must be a public address, or the SSRF check would block every test host.
FAKE_PUBLIC_IP = '93.184.215.14'


def fake_getaddrinfo(host, port, *args, **kwargs):
    """Hermetic stand-in for socket.getaddrinfo.

    IP literals resolve to themselves, 'localhost' to loopback, and every
    other name to FAKE_PUBLIC_IP, so the per-request SSRF check never
    touches real DNS.
    """
    import ipaddress
    try:
        ip = str(ipaddress.ip_address(host))
    except ValueError:
        ip = '127.0.0.1' if host == 'localhost' else FAKE_PUBLIC_IP
    family = 10 if ':' in ip else 2
    return [(family, 1, 6, '', (ip, port or 0))]


@pytest.fixture(autouse=True)
def hermetic_dns(monkeypatch):
    """Keep SSRF resolution off the network for every test."""
    monkeypatch.setattr('sitewalker.crawler.socket.getaddrinfo', fake_getaddrinfo)
