import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional


class UserCreate(BaseModel):
    auth0_id: str
    email: EmailStr
    full_name: Optional[str] = None


class UserRead(BaseModel):
    id: uuid.UUID
    auth0_id: str
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    organization_id: Optional[uuid.UUID]
    created_at: datetime

    model_config = {"from_attributes": True}
