"""Binance USDT-M Futures Testnet client wrapper."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from bot.logging_config import get_logger

logger = get_logger("client")

# Spec default — classic Futures Testnet host.
DEFAULT_FUTURES_BASE_URL = "https://testnet.binancefuture.com"

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class CredentialsError(RuntimeError):
    """Raised when API credentials are missing or rejected."""


class NetworkError(RuntimeError):
    """Raised when a network / connectivity failure occurs."""


class BinanceClientError(RuntimeError):
    """Raised for other Binance client failures with a readable message."""


def _load_env() -> None:
    """Load ``.env`` from the project root if present."""
    env_path = _PROJECT_ROOT / ".env"
    load_dotenv(dotenv_path=env_path, override=False)


def _require_credentials() -> tuple[str, str]:
    """Read API key/secret from the environment."""
    api_key = (os.getenv("BINANCE_API_KEY") or "").strip()
    api_secret = (
        os.getenv("BINANCE_SECRET_KEY")
        or os.getenv("BINANCE_API_SECRET")
        or ""
    ).strip()

    if not api_key or not api_secret:
        raise CredentialsError(
            "Missing Binance credentials. Set BINANCE_API_KEY and "
            "BINANCE_SECRET_KEY in a .env file (see .env.example)."
        )

    if api_key.startswith("your_") or api_secret.startswith("your_"):
        raise CredentialsError(
            "Placeholder credentials detected. Replace the values in .env "
            "with your Futures Testnet API key and secret."
        )

    return api_key, api_secret


def _futures_base_url() -> str:
    """Return the configured Futures base URL (no trailing slash)."""
    raw = (
        os.getenv("BINANCE_FUTURES_BASE_URL") or DEFAULT_FUTURES_BASE_URL
    ).strip().rstrip("/")
    return raw


def create_futures_client(*, ping: bool = True) -> Client:
    """Create a python-binance Client bound to Futures Testnet only.

    Credentials are read from ``.env``. The client is forced onto the Futures
    testnet/demo host via URL overrides so requests never hit production.

    Args:
        ping: If True, verify connectivity with ``futures_ping``.

    Returns:
        Configured ``binance.client.Client`` instance.

    Raises:
        CredentialsError: Missing or placeholder credentials / auth failures.
        NetworkError: DNS, timeout, or connection failures.
        BinanceClientError: Unexpected API failures during setup.
    """
    _load_env()
    api_key, api_secret = _require_credentials()
    base_url = _futures_base_url()
    futures_api_root = f"{base_url}/fapi"

    logger.info("Initializing Binance Futures client (base_url=%s)", base_url)

    try:
        # testnet=True selects testnet endpoints inside python-binance.
        client = Client(api_key, api_secret, testnet=True)

        # Explicit overrides: python-binance may still point FUTURES_TESTNET_URL
        # at a stale host depending on version; pin both attributes.
        client.FUTURES_URL = futures_api_root
        client.FUTURES_TESTNET_URL = futures_api_root

        # Avoid accidental spot/mainnet usage for this bot.
        if hasattr(client, "API_URL"):
            logger.debug("Spot API_URL left untouched; bot uses futures_* only.")

    except (BinanceAPIException, BinanceRequestException) as exc:
        logger.error("Failed to construct Binance client: %s", exc)
        raise BinanceClientError(_format_binance_error(exc)) from exc
    except Exception as exc:  # noqa: BLE001 — surface unexpected init errors
        logger.exception("Unexpected error creating Binance client")
        raise BinanceClientError(f"Failed to create Binance client: {exc}") from exc

    if ping:
        _verify_connectivity(client)

    logger.info("Binance Futures Testnet client ready")
    return client


def _verify_connectivity(client: Client) -> None:
    """Ping Futures and fail fast on auth/network problems."""
    try:
        logger.info("Request: futures_ping")
        client.futures_ping()
        logger.info("Response: futures_ping OK")
    except BinanceAPIException as exc:
        logger.error("futures_ping API error: %s", exc)
        if getattr(exc, "code", None) in {-2014, -2015, -1022}:
            raise CredentialsError(
                "Invalid Binance credentials or signature. "
                "Confirm your Testnet API key/secret and that they belong to "
                f"the host configured in BINANCE_FUTURES_BASE_URL ({_futures_base_url()})."
            ) from exc
        raise BinanceClientError(_format_binance_error(exc)) from exc
    except BinanceRequestException as exc:
        logger.error("futures_ping request error: %s", exc)
        raise NetworkError(
            f"Network failure talking to Binance Futures ({_futures_base_url()}): {exc}"
        ) from exc
    except (ConnectionError, TimeoutError, OSError) as exc:
        logger.error("futures_ping network error: %s", exc)
        raise NetworkError(
            f"Network failure talking to Binance Futures ({_futures_base_url()}): {exc}"
        ) from exc


def _format_binance_error(exc: Exception) -> str:
    """Build a readable error string from a Binance exception."""
    code = getattr(exc, "code", None)
    message = getattr(exc, "message", None) or str(exc)
    if code is not None:
        return f"Binance API error [{code}]: {message}"
    return f"Binance error: {message}"


def safe_call(description: str, func: Any, **kwargs: Any) -> Any:
    """Execute a Binance API callable with uniform logging and error mapping.

    Args:
        description: Short label for logs (e.g. ``futures_create_order``).
        func: Bound client method.
        **kwargs: Arguments forwarded to ``func``.

    Returns:
        API response (typically a dict).
    """
    # Redact nothing sensitive here — order params only.
    logger.info("Request: %s | params=%s", description, kwargs)
    try:
        response = func(**kwargs)
        logger.info("Response: %s | body=%s", description, response)
        return response
    except BinanceAPIException as exc:
        logger.error("API error on %s: %s", description, exc)
        if getattr(exc, "code", None) in {-2014, -2015, -1022}:
            raise CredentialsError(
                "Invalid Binance credentials or signature for this request."
            ) from exc
        raise BinanceClientError(_format_binance_error(exc)) from exc
    except BinanceRequestException as exc:
        logger.error("Request error on %s: %s", description, exc)
        raise NetworkError(f"Network failure during {description}: {exc}") from exc
    except (ConnectionError, TimeoutError, OSError) as exc:
        logger.error("Network error on %s: %s", description, exc)
        raise NetworkError(f"Network failure during {description}: {exc}") from exc
