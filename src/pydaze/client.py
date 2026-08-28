"""Async REST API client for the Daze Wallbox web API."""

from __future__ import annotations

import logging
from datetime import UTC
from typing import Any

from aiohttp import ClientSession
from aiohttp.client_exceptions import ClientError

from .auth import AuthError, DazeAuthClient
from .const import API_BASE_URL, COGNITO_BASE_URL
from .models import (
    Evse,
    Network,
    RechargeSession,
    SetEcoModeRequest,
    SetMaxChargingCurrentRequest,
    SocketRemoteInfo,
)

_LOGGER = logging.getLogger(__name__)


class ApiAuthError(Exception):
    """Raised when the API returns 401 after a token refresh attempt.

    This signals that the refresh token itself is invalid/expired,
    triggering the re-authentication flow.
    """


class ApiError(Exception):
    """Raised for non-auth API errors (4xx, 5xx, network issues)."""


class _Unauthorized(Exception):
    """Internal sentinel: the request returned HTTP 401."""


class DazeApiClient:
    """Async REST client for the Daze web API.

    Wraps all Daze REST endpoints, handles token refresh on 401, and
    classifies errors for the caller.
    """

    def __init__(
        self,
        auth_client: DazeAuthClient,
        session: ClientSession,
    ) -> None:
        self._auth = auth_client
        self._session = session

    @property
    def auth_client(self) -> DazeAuthClient:
        """Return the underlying auth client."""
        return self._auth

    async def _send(
        self,
        method: str,
        url: str,
        **kwargs: Any,
    ) -> Any:
        """Execute a single authenticated HTTP request."""
        headers = {**kwargs.pop("headers", {}), **self._auth.get_headers()}
        try:
            async with self._session.request(
                method, url, headers=headers, **kwargs
            ) as response:
                if response.status == 401:
                    raise _Unauthorized
                if response.status >= 400:
                    body = await response.text()
                    _LOGGER.warning(
                        "API error (HTTP %s) on %s %s: %s",
                        response.status,
                        method,
                        url,
                        body,
                    )
                    raise ApiError(
                        f"API {method} {url} failed with status "
                        f"{response.status}: {body}"
                    )
                data = await response.json()
                _LOGGER.debug("Daze API _request() RAW: %s", data)
                return data
        except ClientError as err:
            _LOGGER.warning("Network error on %s %s: %s", method, url, err)
            raise ApiError(f"Network error on {method} {url}: {err}") from err

    async def _request(
        self,
        method: str,
        url: str,
        **kwargs: Any,
    ) -> Any:
        """Make an authenticated HTTP request with automatic token refresh."""
        _LOGGER.debug("API request: %s %s", method, url)
        try:
            return await self._send(method, url, **kwargs)
        except _Unauthorized:
            _LOGGER.info(
                "Received 401 on %s %s — attempting token refresh",
                method,
                url,
            )

        try:
            await self._auth.async_refresh_access_token(self._session)
        except AuthError as err:
            _LOGGER.warning("Token refresh failed — triggering re-auth: %s", err)
            raise ApiAuthError(
                "Token refresh failed, re-authentication required"
            ) from err

        _LOGGER.debug("Retrying %s %s after token refresh", method, url)
        try:
            return await self._send(method, url, **kwargs)
        except _Unauthorized:
            raise ApiAuthError(
                "Authentication failed after token refresh, "
                "re-authentication required"
            )

    # ------------------------------------------------------------------
    # API endpoints
    # ------------------------------------------------------------------

    async def async_get_user_info(self) -> dict[str, Any]:
        """Fetch user info from the Cognito userInfo endpoint."""
        url = f"{COGNITO_BASE_URL}/oauth2/userInfo"
        return await self._request("GET", url)

    async def async_get_networks(self, email: str) -> list[Network]:
        """Fetch the list of networks (installations) for a user."""
        url = f"{API_BASE_URL}/v3/users/{email}/networks?includeStats=true"
        data = await self._request("GET", url)
        return [Network.from_dict(n) for n in data.get("data", [])]

    async def async_get_evses(self, network_uid: str) -> list[Evse]:
        """Fetch EVSEs (chargers) for a given network."""
        url = f"{API_BASE_URL}/v3/networks/{network_uid}/evses?includeEcoInfo=false"
        data = await self._request("GET", url)
        return [Evse.from_dict(e) for e in data.get("data", [])]

    async def async_get_socket_remote_info(self, serial: str) -> SocketRemoteInfo:
        """Fetch live socket remote info (metrics, state)."""
        url = (
            f"{API_BASE_URL}/v3/sockets/{serial}/remoteInfo"
            "?includeEcoInfo=true&includeNextSchedule=true"
        )
        data = await self._request("GET", url)
        return SocketRemoteInfo.from_dict(data.get("data", {}))

    async def async_set_max_charging_current(
        self, serial: str, current_ma: int
    ) -> dict[str, Any]:
        """Set the maximum charging current for a wallbox."""
        url = (
            f"{API_BASE_URL}/v3/evses/{serial}"
            "/configurations/maxExternalChargingCurrent"
        )
        payload = SetMaxChargingCurrentRequest(
            evse_serial_number=serial,
            max_external_charging_current_in_milli_amps=current_ma,
        )
        return await self._request("POST", url, json=payload.to_dict())

    async def async_set_eco_mode(
        self, serial: str, eco_mode_enabled: bool
    ) -> dict[str, Any]:
        """Enable or disable eco mode on a wallbox."""
        url = f"{API_BASE_URL}/v3/evses/{serial}/configurations/ecoMode"
        payload = SetEcoModeRequest(
            evse_serial_number=serial,
            eco_mode_enabled=eco_mode_enabled,
        )
        return await self._request("POST", url, json=payload.to_dict())

    async def async_start_charge(self, serial: str) -> dict[str, Any]:
        """Start charging on a wallbox."""
        url = f"{API_BASE_URL}/v3/sockets/{serial}/commands/playcharge"
        return await self._request("POST", url, json={})

    async def async_stop_charge(self, serial: str) -> dict[str, Any]:
        """Stop charging on a wallbox."""
        url = f"{API_BASE_URL}/v3/sockets/{serial}/commands/stopcharge"
        return await self._request("POST", url, json={})

    async def async_get_recharge_sessions(
        self, network_uid: str, limit: int = 1000
    ) -> list[RechargeSession]:
        """Fetch recharge session history for a network."""
        from datetime import datetime

        now = datetime.now(UTC)
        timestamp = now.isoformat(timespec="milliseconds").replace("+00:00", "Z")

        url = (
            f"{API_BASE_URL}/v4/networks/{network_uid}"
            f"/rechargeSessions?chargesEndDate={timestamp}&page=0&pageSize={limit}"
            "&includeTelemetries=false"
        )
        data = await self._request("GET", url)
        items = data.get("data", {}).get("items", [])
        return [RechargeSession.from_dict(s) for s in items]
