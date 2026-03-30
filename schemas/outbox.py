import enum
from uuid import UUID
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class OutboxStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSED = "processed"
    FAILED = "failed"


class OutboxSchema(BaseModel):
    event_type: str
    payload: dict
    status: OutboxStatus = OutboxStatus.PENDING
    retry_count: int = 1
    error_message: str = ""