import os
import pickle
import aio_pika

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost/")


async def publish_event(event_type: str, data: dict):
    connection = await aio_pika.connect(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()

        payload = {"event": event_type, "data": data}

        await channel.default_exchange.publish(
            aio_pika.Message(
                body=pickle.dumps(payload)
            ),
            routing_key="notifications",
        )
    print(f"[RabbitMQ] Событие '{event_type}' отправлено в очередь")