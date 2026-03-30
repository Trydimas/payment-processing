import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta
from producers.payment_producer import PaymentProducer
from schemas.payments import PaymentEvent
from uuid import UUID

from models.outbox import Outbox, OutboxStatus

logger = logging.getLogger(__name__)


class OutboxService:
    def __init__(self, db: AsyncSession, producer: PaymentProducer):
        self.db = db
        self.producer = producer

    async def publish_pending_events(self):
        try:
            cutoff_time = datetime.utcnow() - timedelta(seconds=1)

            result = await self.db.execute(
                select(Outbox)
                .where(Outbox.status == OutboxStatus.PENDING)
                .where(Outbox.created_at <= cutoff_time)
                .limit(100)
            )

            events = result.scalars().all()

            for event in events:
                try:
                    payment_event = PaymentEvent(
                        payment_id=UUID(event.payload["payment_id"]),
                        idempotency_key=event.payload["idempotency_key"],
                        amount=event.payload["amount"],
                        currency=event.payload["currency"],
                        description=event.payload["description"],
                        webhook_url=event.payload["webhook_url"],
                        payment_metadata=event.payload.get("payment_metadata")
                    )

                    success = await self.producer.publish_payment_created(payment_event)

                    if success:
                        event.status = OutboxStatus.PROCESSED
                        event.processed_at = datetime.utcnow()
                        await self.db.commit()
                        logger.info(f"Published event {event.id} to RabbitMQ via producer")
                    else:
                        event.retry_count += 1
                        event.error_message = "Failed to publish to RabbitMQ"

                        if event.retry_count >= 3:
                            event.status = OutboxStatus.FAILED

                        await self.db.commit()
                        logger.warning(f"Failed to publish event {event.id}, retry {event.retry_count}/3")

                except Exception as e:
                    logger.error(f"Failed to process event {event.id}: {e}")
                    event.retry_count += 1
                    event.error_message = str(e)

                    if event.retry_count >= 3:
                        event.status = OutboxStatus.FAILED

                    await self.db.commit()

        except Exception as e:
            logger.error(f"Error in outbox publisher: {e}")
            await self.db.rollback()

    async def retry_failed_events(self):
        try:
            result = await self.db.execute(
                select(Outbox)
                .where(Outbox.status == OutboxStatus.FAILED)
                .where(Outbox.retry_count < 3)
                .limit(50)
            )

            failed_events = result.scalars().all()

            for event in failed_events:
                event.status = OutboxStatus.PENDING
                await self.db.commit()
                logger.info(f"Scheduled failed event {event.id} for retry")

        except Exception as e:
            logger.error(f"Error retrying failed events: {e}")
            await self.db.rollback()