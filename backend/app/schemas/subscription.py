import uuid
from datetime import datetime
from pydantic import BaseModel
from typing import Optional


class SubscriptionRead(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    plan: str
    status: str
    trial_ends_at: Optional[datetime]
    current_period_end: Optional[datetime]
    cancel_at_period_end: bool
    amount_cents: int
    created_at: datetime

    model_config = {"from_attributes": True}
