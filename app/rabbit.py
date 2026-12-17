import os
import json
import aio_pika

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://eattime:eattime_demo@localhost/")
QUEUE = "notifications"

async def publish_event(event_type: str, data: dict):
    connection = await aio_pika.connect(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        await channel.declare_queue(QUEUE, durable=True)
        await channel.default_exchange.publish(
            aio_pika.Message(body=json.dumps({"event": event_type, "data": data}, ensure_ascii=False).encode("utf-8"),
                             content_type="application/json", delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
            routing_key=QUEUE, mandatory=True,
        )
    print(f"[RabbitMQ] Событие {event_type} отправлено")
