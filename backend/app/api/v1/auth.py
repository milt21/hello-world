from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from datetime import datetime, timezone

from app.database import get_db
from app.api.deps import get_current_user
from app.models import User
from app.schemas.user import UserCreate, UserRead

router = APIRouter()


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, db: AsyncSession = Depends(get_db)):
    """Called after Auth0 signup to create the local user record."""
    existing = await db.execute(select(User).where(User.auth0_id == payload.auth0_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="User already registered")

    user = User(**payload.model_dump())
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login")
async def login(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Records last login timestamp; returns current user info."""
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
