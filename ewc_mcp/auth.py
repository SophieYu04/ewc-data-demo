import asyncio
import logging
from uuid import UUID

import jwt
from jwt import PyJWKClient, PyJWKClientError
from mcp.server.auth.provider import AccessToken

logger = logging.getLogger(__name__)


class EntraTokenVerifier:
    def __init__(self, tenant_id: str, audience: str, scope: str):
        self.tenant_id = str(UUID(tenant_id))
        self.audience = audience
        self.scope = scope
        self.issuer = f"https://login.microsoftonline.com/{self.tenant_id}/v2.0"
        self.keys = PyJWKClient(
            f"https://login.microsoftonline.com/{self.tenant_id}/discovery/v2.0/keys",
            timeout=10,
        )

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            signing_key = await asyncio.to_thread(self.keys.get_signing_key_from_jwt, token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self.audience,
                issuer=self.issuer,
                options={"require": ["iss", "aud", "exp", "nbf", "iat", "tid", "oid", "scp", "ver"]},
            )
            if claims["tid"] != self.tenant_id or claims["ver"] != "2.0":
                return None
            oid = str(UUID(claims["oid"]))
            scopes = claims["scp"].split()
            if self.scope not in scopes:
                return None
            return AccessToken(
                token=token,
                client_id=claims.get("azp", ""),
                scopes=scopes,
                expires_at=claims["exp"],
                subject=oid,
            )
        except (jwt.PyJWTError, PyJWKClientError, ValueError, TypeError, KeyError, AttributeError) as exc:
            logger.warning("Bearer token validation failed: %s", type(exc).__name__)
            return None
