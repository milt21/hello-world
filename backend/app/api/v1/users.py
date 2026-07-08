import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Literal

from app.database import get_db
from app.api.deps import get_current_user, require_admin
from app.models import User
from app.schemas.user import UserRead
from app.services.audit import create_audit_log

router = APIRouter()


class UserRoleUpdate(BaseModel):
    role: Literal["admin", "member"]


@router.get("", response_model=list[UserRead])
async def list_users(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(User.organization_id == current_user.organization_id)
    )
    return result.scalars().all()


@router.get("/{user_id}", response_model=UserRead)
async def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.id != user_id and current_user.role not in ("owner", "admin"):
        raise HTTPException(status_code=403, detail="Forbidden")

    user = await db.get(User, user_id)
    if not user or user.organization_id != current_user.organization_id:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}/role")
async def update_user_role(
    user_id: uuid.UUID,
    payload: UserRoleUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    user = await db.get(User, user_id)
    if not user or user.organization_id != current_user.organization_id:
        raise HTTPException(status_code=404, detail="User not found")

    # Prevent non-owners from demoting the org owner, which would leave the
    # organization permanently unmanageable if the owner lost their own access.
    if user.role == "owner" and current_user.role != "owner":
        raise HTTPException(
            status_code=403,
            detail="Only the organization owner can change the owner's role",
        )

    old_role = user.role
    user.role = payload.role
    await create_audit_log(db, current_user.organization_id, current_user.id, "role_change", "user", str(user.id), {"from": old_role, "to": payload.role})
    await db.commit()
    return {"user_id": str(user.id), "role": user.role}
