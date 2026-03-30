import logging
from faststream.rabbit import RabbitBroker
from schemas.payments import PaymentEvent

logger = logging.getLogger(__name__)


class PaymentProducer:

    def __init__(self, broker: RabbitBroker):
        self.broker = broker
        self.exchange = "payments"
        self.routing_key = "payments.new"

    async def publish_payment_created(self, payment_event: PaymentEvent) -> bool:

        try:
            message = payment_event.model_dump()

            await self.broker.publish(
                message,
                routing_key=self.routing_key,
                exchange=self.exchange,
                headers={
                    "event_type": "payment.created",
                    "payment_id": str(payment_event.payment_id),
                    "content_type": "application/json"
                }
            )

            logger.info(
                f"Published payment.created event for payment {payment_event.payment_id} "
                f"to exchange '{self.exchange}' with routing key '{self.routing_key}'"
            )
            return True

        except Exception as e:
            logger.error(
                f"Failed to publish payment.created event for payment {payment_event.payment_id}: {e}"
            )
            return False

    async def publish_batch(self, events: list[PaymentEvent]) -> dict:

        success_count = 0
        failed_count = 0

        for event in events:
            if await self.publish_payment_created(event):
                success_count += 1
            else:
                failed_count += 1

        return {
            "total": len(events),
            "success": success_count,
            "failed": failed_count
        }