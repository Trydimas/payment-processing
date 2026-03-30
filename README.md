# Payment Processing Service
Асинхронный микросервис для обработки платежей с гарантированной доставкой событий через RabbitMQ и Outbox pattern.
## Технологии

- **FastAPI** - веб-фреймворк
- **SQLAlchemy** - асинхронный ORM
- **PostgreSQL** - основная база данных
- **RabbitMQ** - брокер сообщений
- **Alembic** - миграции базы данных
- **Docker Compose** - контейнеризация
- **Pydantic** - валидация данных

## Установка и запуск

```bash
git clone git@github.com:Trydimas/payment-processing.git
cd payment-processing

cp .env.example .env

docker-compose up -d

python -m venv venv
source venv/bin/activate  
# или
venv\Scripts\activate  

pip install -r requirements.txt

alembic upgrade head

uvicorn main:app --reload --port 8000
```

## Установка и запуск

**для содания используется** `POST /api/v1/payments`

* Заголовки:

`X-API-Key`: API ключ (обязательный)

`Idempotency-Key`: уникальный ключ для защиты от дублей (обязательный)

**Пример запроса**

 ```json
{
  "amount": 100.50,
  "currency": "RUB",
  "description": "Payment for order #123",
  "metadata": {
    "order_id": "order-123",
    "user_id": "user-456"
  },
  "webhook_url": "https://example.com/webhook"
}
```
**Пример Ответа**

```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "pending",
  "created_at": "2026-03-30T12:00:00Z",
  "amount": "100.50",
  "currency": "RUB",
  "description": "Payment for order #123",
  "metadata": {"order_id": "order-123"},
  "webhook_url": "https://example.com/webhook",
  "processed_at": null
}
```



**для просмотора используется** `GET /api/v1/payments/{payment_id}`

* Заголовки:

`X-API-Key`: API ключ (обязательный)

**Пример запроса**

 ```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "idempotency_key": "unique-key-123",
  "status": "succeeded",
  "created_at": "2026-03-30T12:00:00Z",
  "processed_at": "2026-03-30T12:00:05Z",
  "amount": "100.50",
  "currency": "RUB",
  "description": "Payment for order #123",
  "metadata": {"order_id": "order-123"},
  "webhook_url": "https://example.com/webhook"
}
```