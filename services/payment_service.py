from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.payments import Payment
from models.outbox import Outbox
from schemas.payments import PaymentCreate, PaymentResponse


class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_idempotency_key(self, idempotency_key: str) -> PaymentResponse | None:
        result = await self.db.execute(
            select(Payment).where(Payment.idempotency_key == idempotency_key)
        )
        payment = result.scalar_one_or_none()

        if payment:
            return PaymentResponse.model_validate(payment)
        return None

    async def create_payment(self, payment_data: PaymentCreate, idempotency_key: str) -> PaymentResponse:
        payment = Payment(
            idempotency_key=idempotency_key,
            amount=payment_data.amount,
            currency=payment_data.currency.value,
            description=payment_data.description,
            payment_metadata=payment_data.payment_metadata,
            webhook_url=payment_data.webhook_url
        )

        self.db.add(payment)

        outbox = Outbox(
            event_type="payment.created",
            payload={
                "payment_id": str(payment.id),
                "idempotency_key": idempotency_key,
                "amount": str(payment.amount),
                "currency": payment.currency,
                "description": payment.description,
                "webhook_url": payment.webhook_url,
                "payment_metadata": payment.payment_metadata
            }
        )

        self.db.add(outbox)
        await self.db.commit()
        await self.db.refresh(payment)

        return PaymentResponse.model_validate(payment)