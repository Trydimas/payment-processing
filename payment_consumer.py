import asyncio
import logging
import random
from datetime import datetime
from uuid import UUID

from faststream.rabbit import RabbitBroker, RabbitQueue
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select

from config import settings
from models.payments import Payment, PaymentStatus
from services.webhook_service import WebhookService

logger = logging.getLogger(__name__)


class PaymentConsumer:
    def __init__(self):
        self.engine = create_async_engine(settings.database_url, echo=False)
        self.async_session = async_sessionmaker(self.engine, expire_on_commit=False)
        self.broker = RabbitBroker(settings.rabbitmq_url)
        self.webhook_service = WebhookService()

        self.main_queue = RabbitQueue(
            "payments.new",
            durable=True,
            arguments={
                "x-dead-letter-exchange": "",
                "x-dead-letter-routing-key": "payments.new.dlq",
                "x-max-retries": 3,
                "x-message-ttl": 60000  # 60 seconds TTL for retry
            }
        )

        self.dlq = RabbitQueue("payments.new.dlq", durable=True)

        self.retry_queue = RabbitQueue(
            "payments.new.retry",
            durable=True,
            arguments={
                "x-dead-letter-exchange": "",
                "x-dead-letter-routing-key": "payments.new",
                "x-message-ttl": 5000  # 5 seconds delay before retry
            }
        )

    async def process_payment(self, message: dict):
        payment_id = None
        try:
            payment_id = UUID(message.get("payment_id"))
            logger.info(f"Processing payment {payment_id}")

            async with self.async_session() as session:
                result = await session.execute(
                    select(Payment).where(Payment.id == payment_id)
                )
                payment = result.scalar_one_or_none()

                if not payment:
                    logger.error(f"Payment {payment_id} not found")
                    return

                processing_time = random.uniform(2, 5)
                await asyncio.sleep(processing_time)

                success = random.random() < 0.9

                payment.status = PaymentStatus.SUCCEEDED if success else PaymentStatus.FAILED
                payment.processed_at = datetime.utcnow()

                await session.commit()

                try:
                    await self.webhook_service.send_webhook_with_retry(
                        webhook_url=payment.webhook_url,
                        payment_id=payment.id,
                        status=payment.status,
                        amount=payment.amount,
                        currency=payment.currency,
                        description=payment.description,
                        error=None if success else "Payment processing failed"
                    )
                except Exception as e:
                    logger.error(f"Webhook failed after all retries for payment {payment_id}: {e}")

                logger.info(f"Payment {payment_id} processed with status {payment.status}")

        except Exception as e:
            logger.error(f"Failed to process payment {payment_id}: {e}")
            raise

    async def handle_dlq_message(self, message: dict):
        payment_id = message.get("payment_id")
        logger.error(
            f"Message for payment {payment_id} moved to DLQ after all retries. "
            f"Message: {message}"
        )

        if payment_id:
            try:
                async with self.async_session() as session:
                    result = await session.execute(
                        select(Payment).where(Payment.id == UUID(payment_id))
                    )
                    payment = result.scalar_one_or_none()

                    if payment and payment.status == PaymentStatus.PENDING:
                        payment.status = PaymentStatus.FAILED
                        payment.processed_at = datetime.utcnow()
                        await session.commit()
                        logger.info(f"Updated payment {payment_id} status to failed due to DLQ")

            except Exception as e:
                logger.error(f"Failed to update payment {payment_id} status: {e}")

    async def start(self):
        await self.broker.connect()
        logger.info("Connected to RabbitMQ as consumer")

        @self.broker.subscriber(self.main_queue)
        async def on_payment(message: dict):
            try:
                await self.process_payment(message)
                return True
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                raise

        @self.broker.subscriber(self.dlq)
        async def on_dlq(message: dict):
            await self.handle_dlq_message(message)
            return True

        logger.info("Payment consumer started")
        await self.broker.start()

    async def stop(self):
        """Stop consumer"""
        await self.webhook_service.close()
        await self.broker.close()
        await self.engine.dispose()


async def main():
    consumer = PaymentConsumer()
    try:
        await consumer.start()
        await asyncio.Event().wait()  # Keep running
    except KeyboardInterrupt:
        logger.info("Stopping consumer...")
        await consumer.stop()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    asyncio.run(main())