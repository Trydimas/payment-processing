from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any
from enum import Enum


class PaymentStatus(str, Enum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Currency(str, Enum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"


class PaymentCreate(BaseModel):
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    currency: Currency
    description: str = Field(..., min_length=1, max_length=500)
    payment_metadata: Optional[Dict[str, Any]] = None
    webhook_url: str = Field(..., min_length=1)


class PaymentResponse(BaseModel):
    id: UUID
    status: PaymentStatus
    created_at: datetime
    amount: Decimal
    currency: Currency
    description: str
    payment_metadata: Optional[Dict[str, Any]] = None
    webhook_url: str
    processed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PaymentDetailResponse(PaymentResponse):
    idempotency_key: str


class PaymentEvent(BaseModel):
    payment_id: UUID
    idempotency_key: str
    amount: Decimal
    currency: str
    description: str
    webhook_url: str
    payment_metadata: Optional[Dict[str, Any]] = None


