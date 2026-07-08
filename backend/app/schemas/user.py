import uuid
from datetime import datetime
from pydantic import BaseModel
from typing import Optional


class UserRead(BaseModel):
    id: uuid.UUID
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    organization_id: Optional[uuid.UUID]
    created_at: datetime

    model_config = {"from_attributes": True}
