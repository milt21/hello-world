import uuid
from datetime import datetime
from pydantic import BaseModel
from typing import Optional


class OrganizationCreate(BaseModel):
    name: str
    slug: str
    domain: Optional[str] = None


class OrganizationRead(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    domain: Optional[str]
    plan: str
    cert_limit: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
