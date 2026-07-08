from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone
from pydantic import BaseModel, EmailStr
from typing import Optional

from app.database import get_db
from app.api.deps import get_current_user
from app.core.security import verify_token
from app.models import User
from app.schemas.user import UserRead
from app.services.audit import create_audit_log

router = APIRouter()
bearer_scheme = HTTPBearer()


class RegisterRequest(BaseModel):
    """Only user-supplied fields accepted at registration time.

    auth0_id and email are extracted from the verified JWT — never
    trusted from the request body — to prevent pre-registration attacks.
    """
    full_name: Optional[str] = None


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    """Create a local user record after Auth0 signup.

    The JWT must be valid. auth0_id (sub) and email come from the
    verified token, not from the request body.
    """
    token_data = await verify_token(credentials.credentials)

    auth0_id = token_data.get("sub")
    if not auth0_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token: missing sub claim")

    # Auth0 includes email when the 'openid email' scope is granted.
    email = token_data.get("email") or token_data.get(f"{token_data.get('iss', '')}email")
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email not present in token; ensure 'email' scope is requested")

    existing = await db.execute(select(User).where(User.auth0_id == auth0_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="User already registered")

    user = User(
        auth0_id=auth0_id,
        email=email,
        full_name=payload.full_name,
    )
    db.add(user)
    try:
        await db.commit()
        await db.refresh(user)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="User already registered")
    return user


@router.post("/login")
async def login(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        update(User)
        .where(User.id == current_user.id)
        .values(last_login_at=datetime.now(timezone.utc))
    )
    await db.commit()
    return {"user_id": str(current_user.id), "email": current_user.email, "role": current_user.role}


@router.get("/me", response_model=UserRead)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
