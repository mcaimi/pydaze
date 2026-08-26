"""Daze Wallbox API constants."""

# AMAZON COGNITO
COGNITO_REGION = "eu-central-1"
COGNITO_BASE_URL = f"https://daze.auth.{COGNITO_REGION}.amazoncognito.com"
COGNITO_IDP_URL = f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com"
CLIENT_ID = "4m0rp7oqarbrc3hn67ivvonba8"

# Daze API backend
API_BASE_URL = "https://webapi.dazeservice.com"
REDIRECT_URI = "https://webportal.dazeservice.com/authentication/callback"

# Default token validity
DEFAULT_TOKEN_EXPIRY_BUFFER = 60
