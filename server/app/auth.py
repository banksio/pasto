import logging
import httpx
import jwt
from jwt.exceptions import PyJWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings

logger = logging.getLogger("pasto")

# HTTPBearer security scheme
security = HTTPBearer()


class OIDCValidator:
    def __init__(self) -> None:
        self.jwks: dict | None = None
        self.issuer = settings.oidc_issuer
        self.audience = settings.oidc_client_id
        self.verify_ssl = settings.oidc_verify_ssl

    def _fetch_jwks(self) -> dict:
        if self.jwks is not None:
            logger.debug("Using cached JWKS keys.")
            return self.jwks

        discovery_url = f"{self.issuer}/.well-known/openid-configuration"
        logger.info("Fetching OIDC discovery configuration from: %s", discovery_url)
        try:
            # Configure httpx client to respect SSL verification configuration
            # (verify=False bypasses TLS certificate errors for local Caddy dev certificates)
            with httpx.Client(verify=self.verify_ssl) as client:
                # 1. Query the OIDC Discovery endpoint
                resp = client.get(discovery_url)
                resp.raise_for_status()
                jwks_uri = resp.json()["jwks_uri"]
                logger.info("Fetching JWKS from URI: %s", jwks_uri)

                # 2. Fetch the JSON Web Key Set (JWKS)
                jwks_resp = client.get(jwks_uri)
                jwks_resp.raise_for_status()
                self.jwks = jwks_resp.json()
                logger.info("JWKS keys successfully fetched and cached.")
                return self.jwks
        except Exception as e:
            logger.error(
                "Failed to fetch OIDC configuration from %s: %s",
                discovery_url,
                str(e),
                exc_info=True,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to fetch OIDC configuration from {discovery_url}: {str(e)}",
            )

    def validate_token(
        self, credentials: HTTPAuthorizationCredentials = Depends(security)
    ) -> dict:
        token = credentials.credentials
        logger.debug("Validating incoming authorization token...")

        try:
            # 1. Fetch JWKS keys
            jwks_dict = self._fetch_jwks()
            jwk_set = jwt.PyJWKSet.from_dict(jwks_dict)

            # 2. Extract key ID (kid) from token header
            unverified_header = jwt.get_unverified_header(token)
            kid = unverified_header.get("kid")
            if not kid:
                logger.warning(
                    "Token validation failed: 'kid' claim is missing from header."
                )
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token header: 'kid' claim is missing",
                )

            # 3. Find matching key in JWKS
            signing_key = None
            for key in jwk_set.keys:
                if key.key_id == kid:
                    signing_key = key
                    break

            if not signing_key:
                # If not found, clear cache and retry once
                logger.info(
                    "JWK key ID '%s' not found in cache. Clearing JWKS cache and retrying.",
                    kid,
                )
                self.jwks = None
                jwks_dict = self._fetch_jwks()
                jwk_set = jwt.PyJWKSet.from_dict(jwks_dict)
                for key in jwk_set.keys:
                    if key.key_id == kid:
                        signing_key = key
                        break

            if not signing_key:
                logger.warning(
                    "Token validation failed: OIDC signing key with kid '%s' not found in JWKS.",
                    kid,
                )
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="OIDC signing key not found in JWKS",
                )

            # 4. Verify token claims and signature
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.audience,
                issuer=self.issuer,
            )
            logger.debug(
                "Token verified successfully. Subject (sub): %s", payload.get("sub")
            )
            return payload

        except PyJWTError as e:
            logger.warning("Token validation failed: %s", str(e))
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token validation failed: {str(e)}",
            )


validator = OIDCValidator()


def get_current_user(payload: dict = Depends(validator.validate_token)) -> dict:
    """
    FastAPI dependency that returns the authenticated Pocket ID user profile.
    """
    user_id = payload.get("sub")
    if not user_id:
        logger.warning("Token validation failed: claims missing 'sub' identifier.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token claims missing 'sub' identifier",
        )
    user_profile = {
        "id": user_id,
        "email": payload.get("email"),
        "name": payload.get("name"),
    }
    logger.debug("Authenticated user profile resolved: %s", user_profile)
    return user_profile


optional_security = HTTPBearer(auto_error=False)


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_security),
) -> dict | None:
    """
    FastAPI dependency that returns the authenticated user profile if token is provided and valid,
    or None if unauthenticated/invalid.
    """
    if not credentials:
        return None
    try:
        payload = validator.validate_token(credentials)
        user_id = payload.get("sub")
        if not user_id:
            return None
        return {
            "id": user_id,
            "email": payload.get("email"),
            "name": payload.get("name"),
        }
    except Exception as e:
        logger.debug("Optional authentication token check failed: %s", e)
        return None

