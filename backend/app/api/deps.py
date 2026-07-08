from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.core.security import verify_token
from app.models import User

bearer_scheme = HTTPBearer()

_INVALID_TOKEN = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
_INACTIVE = HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account deactivated")
_ADMIN_REQUIRED = HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = await verify_token(credentials.credentials)

    auth0_id = payload.get("sub")
    if not auth0_id:
        raise _INVALID_TOKEN

    result = await db.execute(select(User).where(User.auth0_id == auth0_id))
    user = result.scalar_one_or_none()

    # Return 401, not 404, so callers can't distinguish "bad token" from "unknown user".
    if not user:
        raise _INVALID_TOKEN
    if not user.is_active:
        raise _INACTIVE
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in ("owner", "admin"):
        raise _ADMIN_REQUIRED
    return current_user
