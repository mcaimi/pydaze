# Test modules.
# No actual API interactions, only synthetic data

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydaze.models import (
    RechargeSession,
    _parse_datetime,
    _safe_float,
)


# Synthetic data

# a completed charging session
COMPLETED_SESSION: dict[str, Any] = {
    "sessionUid": "sess-001",
    "startDate": "2026-05-01T14:00:00Z",
    "endDate": "2026-05-01T16:30:00Z",
    "energyInWh": 15000,
    "totalCost": 3.75,
    "currency": "EUR",
    "status": "completed",
    "evseSerialNumber": "DAZE-12345",
}

# an in-progress charging session
IN_PROGRESS_SESSION: dict[str, Any] = {
    "sessionUid": "sess-002",
    "startDate": "2026-05-18T10:00:00Z",
    "endDate": None,
    "energyInWh": 8000,
    "totalCost": None,
    "currency": "EUR",
    "status": "charging",
    "evseSerialNumber": "DAZE-12345",
}

EMPTY_DICT: dict[str, Any] = {}

PARTIAL_DICT: dict[str, Any] = {
    "sessionUid": "sess-003",
}

TIMESTAMP_INT_DICT: dict[str, Any] = {
    "sessionUid": "sess-004",
    "startDate": 1715000000,
    "endDate": 1715010000,
    "energyInWh": 10000,
    "totalCost": 2.50,
    "currency": "EUR",
    "status": "completed",
}

# completed charging session (v4 API)
V4_COMPLETED_SESSION: dict[str, Any] = {
    "id": "e47b1c3a-6f29-4d8e-b5a1-9c3d7e2f8a04",
    "evseName": "Colonnina P1",
    "serialNumber": "99XZ0402185",
    "socketSerialNumber": "99XZ0402185",
    "sessionId": 1790823951000,
    "totEnergy": 1163,
    "averagePow": 3460,
    "chargeTime": "00:20:10",
    "user": "Test User",
    "email": "test@example.com",
    "authenticationStatus": 1,
    "sessionType": 4,
    "networkName": "P1",
    "rfidSerialNumber": "",
    "startDate": "2026-08-24T08:34:07Z",
    "endDate": "2026-08-24T08:54:34Z",
    "telemetryDate": "2026-08-24T08:34:18.739406Z",
    "computedEnergyCostMulByThousand": 348900,
    "computedEnergyCost": 0.3489,
    "currency": {"code": "EUR", "symbol": "€"},
    "smartTariffSession": None,
    "isAveragePowValid": True,
    "priceMulByThousand": 0,
    "price": 0,
    "isAdmin": True,
    "timezone": "Europe/Berlin",
    "stripeSessionId": None,
}

# in progress charging session (v3 API)
V4_IN_PROGRESS_SESSION: dict[str, Any] = {
    "id": "b83d5f17-a42c-49e6-8d0b-1e7f6c9a3b52",
    "serialNumber": "99XZ0402185",
    "socketSerialNumber": "99XZ0402185",
    "totEnergy": 5000,
    "averagePow": 3200,
    "chargeTime": "01:30:00",
    "user": "Test User",
    "email": "test@example.com",
    "startDate": "2026-08-24T10:00:00Z",
    "endDate": None,
    "computedEnergyCost": None,
    "currency": {"code": "EUR", "symbol": "€"},
    "isAveragePowValid": True,
    "timezone": "Europe/Berlin",
}


# Tests

class TestRechargeSessionFromDict:
    """Verify RechargeSession.from_dict parsing."""

    def test_completed_session(self) -> None:
        session = RechargeSession.from_dict(COMPLETED_SESSION)
        assert session.session_uid == "sess-001"
        assert session.energy_wh == 15000
        assert session.cost == 3.75
        assert session.currency == "EUR"
        assert session.evse_serial == "DAZE-12345"
        assert session.is_in_progress is False

    def test_in_progress_session(self) -> None:
        session = RechargeSession.from_dict(IN_PROGRESS_SESSION)
        assert session.session_uid == "sess-002"
        assert session.energy_wh == 8000
        assert session.cost is None
        assert session.end_time is None
        assert session.is_in_progress is True

    def test_empty_dict(self) -> None:
        session = RechargeSession.from_dict(EMPTY_DICT)
        assert session.session_uid == ""
        assert session.energy_wh is None
        assert session.cost is None
        assert session.start_time is None
        assert session.end_time is None
        assert session.is_in_progress is True

    def test_partial_data(self) -> None:
        session = RechargeSession.from_dict(PARTIAL_DICT)
        assert session.session_uid == "sess-003"
        assert session.energy_wh is None
        assert session.cost is None

    def test_timestamp_integers(self) -> None:
        session = RechargeSession.from_dict(TIMESTAMP_INT_DICT)
        assert session.session_uid == "sess-004"
        assert isinstance(session.start_time, datetime)
        assert isinstance(session.end_time, datetime)
        assert session.energy_wh == 10000.0

    def test_raw_data_preserved(self) -> None:
        session = RechargeSession.from_dict(COMPLETED_SESSION)
        assert session.raw == COMPLETED_SESSION

    def test_from_dict_never_raises(self) -> None:
        for raw in [COMPLETED_SESSION, IN_PROGRESS_SESSION, EMPTY_DICT,
                     PARTIAL_DICT, TIMESTAMP_INT_DICT, {}, {"strange": "data"}]:
            session = RechargeSession.from_dict(raw)
            assert isinstance(session, RechargeSession)


class TestParseDatetime:
    """Verify _parse_datetime helper."""

    def test_iso_string(self) -> None:
        result = _parse_datetime("2026-05-01T14:00:00Z")
        assert isinstance(result, datetime)
        assert result.year == 2026
        assert result.month == 5
        assert result.day == 1

    def test_none_returns_none(self) -> None:
        assert _parse_datetime(None) is None

    def test_integer_timestamp(self) -> None:
        result = _parse_datetime(1715000000)
        assert isinstance(result, datetime)

    def test_float_timestamp(self) -> None:
        result = _parse_datetime(1715000000.0)
        assert isinstance(result, datetime)

    def test_already_datetime(self) -> None:
        now = datetime.now(timezone.utc)
        result = _parse_datetime(now)
        assert result is now

    def test_invalid_string_returns_none(self) -> None:
        assert _parse_datetime("not-a-date") is None

    def test_bad_type_returns_none(self) -> None:
        assert _parse_datetime([]) is None


class TestSafeFloat:
    """Verify _safe_float helper."""

    def test_int_to_float(self) -> None:
        assert _safe_float(42) == 42.0

    def test_float_passthrough(self) -> None:
        assert _safe_float(3.14) == 3.14

    def test_string_number(self) -> None:
        assert _safe_float("3.14") == 3.14

    def test_none_returns_none(self) -> None:
        assert _safe_float(None) is None

    def test_bad_type_returns_none(self) -> None:
        assert _safe_float("not-a-number") is None
        assert _safe_float([]) is None


class TestRechargeSessionFromDictV4:
    """Verify RechargeSession.from_dict with v4 API shapes."""

    def test_v4_completed_session(self) -> None:
        session = RechargeSession.from_dict(V4_COMPLETED_SESSION)
        assert session.session_uid == "e47b1c3a-6f29-4d8e-b5a1-9c3d7e2f8a04"
        assert session.energy_wh == 1163.0
        assert session.cost == 0.3489
        assert session.currency == "EUR"
        assert session.currency_symbol == "€"
        assert session.evse_serial == "99XZ0402185"
        assert session.is_in_progress is False
        assert session.average_power == 3460.0
        assert session.charge_time == "00:20:10"

    def test_v4_in_progress_session(self) -> None:
        session = RechargeSession.from_dict(V4_IN_PROGRESS_SESSION)
        assert session.session_uid == "b83d5f17-a42c-49e6-8d0b-1e7f6c9a3b52"
        assert session.energy_wh == 5000.0
        assert session.cost is None
        assert session.end_time is None
        assert session.is_in_progress is True

    def test_v4_currency_dict_extraction(self) -> None:
        session = RechargeSession.from_dict(V4_COMPLETED_SESSION)
        assert session.currency == "EUR"
        assert session.currency_symbol == "€"

    def test_v4_session_uid_uses_id_field(self) -> None:
        session = RechargeSession.from_dict({"id": "uuid-v4", "sessionUid": "uuid-v3"})
        assert session.session_uid == "uuid-v4"

    def test_v4_energy_uses_tot_energy(self) -> None:
        session = RechargeSession.from_dict(
            {"id": "x", "totEnergy": 999, "energyInWh": 111}
        )
        assert session.energy_wh == 999.0

    def test_v4_cost_uses_computed_energy_cost(self) -> None:
        session = RechargeSession.from_dict(
            {"id": "x", "computedEnergyCost": 1.23, "totalCost": 9.99}
        )
        assert session.cost == 1.23
