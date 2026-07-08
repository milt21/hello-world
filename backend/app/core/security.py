import asyncio
import time
import httpx
from jose import jwt, JWTError
from fastapi import HTTPException, status
from .config import settings

# JWKS cache: refreshed every 12 hours so Auth0 key rotation is picked up.
_jwks_cache: dict = {}
_jwks_fetched_at: float = 0.0
_JWKS_TTL = 43200  # 12 hours in seconds
_jwks_lock: asyncio.Lock | None = None


def _get_lock() -> asyncio.Lock:
    global _jwks_lock
    if _jwks_lock is None:
        _jwks_lock = asyncio.Lock()
    return _jwks_lock


async def _get_jwks() -> dict:
    global _jwks_cache, _jwks_fetched_at
    # Lock prevents concurrent cache-miss refreshes from all firing simultaneous
    # HTTP requests to Auth0 when the 12-hour TTL expires under load.
    async with _get_lock():
        if not _jwks_cache or (time.monotonic() - _jwks_fetched_at) > _JWKS_TTL:
            url = f"https://{settings.AUTH0_DOMAIN}/.well-known/jwks.json"
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=10)
                response.raise_for_status()
            _jwks_cache = response.json()
            _jwks_fetched_at = time.monotonic()
    return _jwks_cache


async def verify_token(token: str) -> dict:
    # Generic error message prevents callers from fingerprinting token structure.
    _bad_token = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
    )
    try:
        jwks = await _get_jwks()
        unverified_header = jwt.get_unverified_header(token)
        rsa_key = next(
            (
                {
                    "kty": key["kty"],
                    "kid": key["kid"],
                    "use": key["use"],
                    "n": key["n"],
                    "e": key["e"],
                }
                for key in jwks["keys"]
                if key["kid"] == unverified_header.get("kid")
            ),
            None,
        )
        if not rsa_key:
            raise _bad_token

        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=settings.AUTH0_ALGORITHMS,
            audience=settings.AUTH0_API_AUDIENCE,
            issuer=f"https://{settings.AUTH0_DOMAIN}/",
        )
        return payload
    except HTTPException:
        raise
    except JWTError:
        raise _bad_token
    except Exception:
        raise _bad_token
