from uuid import UUID
from pydantic import BaseModel
from schemas.payments import PaymentStatus
import decimal
from typing import Optional
from datetime import datetime

class WebhookPayload(BaseModel):
    payment_id: UUID
    status: PaymentStatus
    amount: decimal.Decimal
    currency: str
    description: str
    processed_at: Optional[datetime] = None
    error: Optional[str] = None