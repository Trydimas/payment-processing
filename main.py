import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from endpoints import payment
from database import engine, AsyncSessionLocal
from faststream.rabbit import RabbitBroker
from config import settings
from services.outbox_service import OutboxService
from producers.payment_producer import PaymentProducer

logger = logging.getLogger(__name__)

# Global broker and producer instances
broker = RabbitBroker(settings.rabbitmq_url)
producer = PaymentProducer(broker)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown events"""
    # Startup
    await broker.connect()
    logger.info("Connected to RabbitMQ as producer")

    # Start outbox publisher task
    outbox_task = asyncio.create_task(run_outbox_publisher())

    yield

    # Shutdown
    outbox_task.cancel()
    await broker.close()
    await engine.dispose()
    logger.info("Shutdown complete")


async def run_outbox_publisher():
    """Background task to publish outbox events"""

    while True:
        try:
            async with AsyncSessionLocal() as session:
                outbox_service = OutboxService(session, producer)
                await outbox_service.publish_pending_events()
                await outbox_service.retry_failed_events()
        except Exception as e:
            logger.error(f"Outbox publisher error: {e}")

        await asyncio.sleep(5)  # Check every 5 seconds


app = FastAPI(
    title="Payment Service",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(payment.router)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}