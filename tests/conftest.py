"""Compatibility shim for aioresponses 0.7.9 on aiohttp 3.14.

aiohttp 3.14 made ``stream_writer`` a required argument of ``ClientResponse``.
aioresponses 0.7.9 does not pass it, so its ``ClientResponse`` subclass fails
to construct. Supplying a mock keeps both APIs usable in the same test run.
"""

from unittest.mock import Mock

import aiohttp
import aioresponses.core


class _CompatClientResponse(aiohttp.ClientResponse):
    def __init__(self, method, url, **kwargs):
        kwargs.setdefault("stream_writer", Mock())
        super().__init__(method, url, **kwargs)


aioresponses.core.ClientResponse = _CompatClientResponse
