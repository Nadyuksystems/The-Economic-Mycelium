"""Test-suite safety net: block any real outbound network connection for the
duration of the test run, so a future test can never accidentally hit a live
external API (e.g. FRED). This module runs once, at package import time,
before `unittest discover` collects any test module.

httpx.MockTransport and FastAPI's TestClient are both fully in-process and
never open a real socket, so this guard has no effect on legitimate test
infrastructure — it only fires if code under test tries to actually reach
the network.
"""

import socket

_ORIGINAL_CONNECT = socket.socket.connect
_LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}


def _blocked_connect(self, address):
    # Loopback connections are allowed: FastAPI's TestClient and asyncio's
    # own event-loop internals (e.g. Windows ProactorEventLoop's self-pipe)
    # use real loopback sockets even for fully in-process test traffic.
    # Only a connection to a non-loopback host is a genuine live network
    # call and gets blocked.
    host = address[0] if isinstance(address, tuple) else address
    if isinstance(host, str) and host in _LOOPBACK_HOSTS:
        return _ORIGINAL_CONNECT(self, address)

    raise RuntimeError(
        f"Blocked outbound network connection attempt to {address!r} during "
        "the test suite. Tests must not make real network calls — use "
        "httpx.MockTransport or an injected fake client instead."
    )


socket.socket.connect = _blocked_connect
