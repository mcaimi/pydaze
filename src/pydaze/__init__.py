# pyDAZE library module

# local imports
try:
    from .auth import AuthError, DazeAuthClient
    from .client import ApiAuthError, ApiError, DazeApiClient
    from .cognito_auth import CognitoAuthError, DazeCognitoAuthClient
    from .const import (
        API_BASE_URL,
        CLIENT_ID,
        COGNITO_BASE_URL,
        COGNITO_IDP_URL,
        COGNITO_REGION,
        DEFAULT_TOKEN_EXPIRY_BUFFER,
        REDIRECT_URI,
    )
    from .models import (
        Evse,
        Network,
        RechargeSession,
        SetEcoModeRequest,
        SetMaxChargingCurrentRequest,
        SocketRemoteInfo,
    )
except ImportError as e:
    raise ImportError(f"pyDAZE Import Error: {e}")

# export symbols from library
__all__ = [
    "ApiAuthError",
    "ApiError",
    "AuthError",
    "CognitoAuthError",
    "DazeApiClient",
    "DazeAuthClient",
    "DazeCognitoAuthClient",
    "API_BASE_URL",
    "CLIENT_ID",
    "COGNITO_BASE_URL",
    "COGNITO_IDP_URL",
    "COGNITO_REGION",
    "DEFAULT_TOKEN_EXPIRY_BUFFER",
    "REDIRECT_URI",
    "Evse",
    "Network",
    "RechargeSession",
    "SetEcoModeRequest",
    "SetMaxChargingCurrentRequest",
    "SocketRemoteInfo",
]
