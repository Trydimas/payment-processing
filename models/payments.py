from sqlalchemy import (
    Column, String, Numeric, DateTime,
    JSON, Enum, Text, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

import uuid
import enum
from database import Base


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Payment(Base):
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    idempotency_key = Column(String(255), unique=True, nullable=False, index=True)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), nullable=False)
    description = Column(Text, nullable=False)
    payment_metadata = Column(JSON, nullable=True)
    webhook_url = Column(String(500), nullable=False)
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    processed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_payments_status", "status"),
    )
