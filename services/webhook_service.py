import asyncio
import logging
import httpx
from typing import Optional
from decimal import Decimal
from uuid import UUID

from schemas.webhook import WebhookPayload, PaymentStatus
from config import settings

logger = logging.getLogger(__name__)


class WebhookService:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=10.0)

    async def send_webhook_with_retry(
            self,
            webhook_url: str,
            payment_id: UUID,
            status: PaymentStatus,
            amount: Decimal,
            currency: str,
            description: str,
            error: Optional[str] = None
    ):
        payload = WebhookPayload(
            payment_id=payment_id,
            status=status,
            amount=amount,
            currency=currency,
            description=description,
            error=error
        )

        for attempt in range(settings.webhook_retry_attempts):
            try:
                response = await self.client.post(
                    webhook_url,
                    json=payload.model_dump(mode='json'),
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
                logger.info(f"Webhook sent successfully to {webhook_url}")
                return

            except Exception as e:
                logger.warning(f"Webhook attempt {attempt + 1} failed: {e}")

                if attempt < settings.webhook_retry_attempts - 1:
                    delay = settings.webhook_retry_delay * (2 ** attempt)
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"Webhook failed after {settings.webhook_retry_attempts} attempts")
                    raise

    async def close(self):
        await self.client.aclose()