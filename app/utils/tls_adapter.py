"""
This module defines a custom TLSAdapter for handling non-standard TLS
certificates used by Romanian government sites.
"""

from __future__ import annotations

import ssl
from typing import Any

import requests
from requests.adapters import (
    DEFAULT_POOLBLOCK,
    DEFAULT_POOLSIZE,
    DEFAULT_RETRIES,
    HTTPAdapter,
)
from urllib3.poolmanager import PoolManager
from urllib3.util.retry import Retry


class TLSAdapter(HTTPAdapter):
    """
    A custom HTTPAdapter that allows specifying a custom TLS security level
    for HTTPS connections.
    """

    def __init__(
        self,
        security_level: str,
        verify_ssl: bool = False,
        pool_connections: int = DEFAULT_POOLSIZE,
        pool_maxsize: int = DEFAULT_POOLSIZE,
        max_retries: int | Retry = DEFAULT_RETRIES,
        pool_block: bool = DEFAULT_POOLBLOCK,
    ) -> None:
        self.security_level = security_level
        self.verify_ssl = verify_ssl
        super().__init__(
            pool_connections=pool_connections,
            pool_maxsize=pool_maxsize,
            max_retries=max_retries,
            pool_block=pool_block,
        )

    def init_poolmanager(
        self,
        connections: int,
        maxsize: int,
        block: bool = DEFAULT_POOLBLOCK,
        **pool_kwargs: Any,
    ) -> None:
        """Initialize the urllib3 PoolManager with a custom SSL context."""
        ctx = ssl.create_default_context()
        ctx.set_ciphers(self.security_level)

        if not self.verify_ssl:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

        pool_kwargs["ssl_context"] = ctx

        self.poolmanager = PoolManager(
            num_pools=connections,
            maxsize=maxsize,
            block=block,
            **pool_kwargs,
        )


def create_tls_session(
    security_level: str,
    verify_ssl: bool = False,
) -> requests.Session:
    """
    Create a requests Session with the custom TLSAdapter for Romanian
    government sites.
    """
    session = requests.Session()
    session.mount(
        "https://",
        TLSAdapter(security_level=security_level, verify_ssl=verify_ssl),
    )
    session.verify = verify_ssl
    return session
