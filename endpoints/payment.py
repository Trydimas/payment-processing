from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from database import get_db
from utils.verify import verify_api_key
from schemas.payments import PaymentCreate, PaymentResponse, PaymentDetailResponse
from services.payment_service import PaymentService
from models.payments import Payment

router = APIRouter(prefix="/api/v1/payments", tags=["payments"])


@router.post("/", status_code=status.HTTP_202_ACCEPTED, response_model=PaymentResponse)
async def create_payment(
        payment_data: PaymentCreate,
        idempotency_key: str = Header(..., alias="Idempotency-Key"),
        db: AsyncSession = Depends(get_db),
        api_key: str = Depends(verify_api_key)
):
    payment_service = PaymentService(db)
    existing_payment = await payment_service.get_by_idempotency_key(idempotency_key)
    if existing_payment:
        return existing_payment

    payment = await payment_service.create_payment(payment_data, idempotency_key)
    return payment


@router.get("/{payment_id}", response_model=PaymentDetailResponse)
async def get_payment(
        payment_id: UUID,
        db: AsyncSession = Depends(get_db),
        api_key: str = Depends(verify_api_key)
):
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id)
    )
    payment = result.scalar_one_or_none()

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )

    return payment