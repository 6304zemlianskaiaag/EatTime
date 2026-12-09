import asyncio
import json
import os
import aio_pika
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://eattime:eattime_demo@localhost/")
WS_HOST = os.getenv("WS_HOST", "0.0.0.0")
WS_PORT = int(os.getenv("WS_PORT", "8765"))

connected_clients = set()
has_clients_event = asyncio.Event()


async def websocket_handler(websocket):
    connected_clients.add(websocket)
    has_clients_event.set()
    try:
        async for _ in websocket:
            pass
    except ConnectionClosed:
        pass
    finally:
        connected_clients.discard(websocket)
        if not connected_clients:
            has_clients_event.clear()


async def deliver(body: dict) -> int:
    text = f"Уведомление: {body['event']} (ID брони: {body['data']['booking_id']})"
    delivered = 0
    for client in list(connected_clients):
        try:
            await client.send(text)
            delivered += 1
        except ConnectionClosed:
            connected_clients.discard(client)
            if not connected_clients:
                has_clients_event.clear()
    print(f"[WS] {text} | доставлено клиентам: {delivered}", flush=True)
    return delivered


async def rabbitmq_listener(queue):
    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            print(
                f"[RMQ] получено сообщение delivery_tag={message.delivery_tag}: {message.body!r}",
                flush=True,
            )
            try:
                body = json.loads(message.body)
                # Проверка структуры до ожидания клиентов, чтобы сразу отсеять битый JSON
                _ = body["event"], body["data"]["booking_id"]
            except (ValueError, KeyError, TypeError):
                await message.reject(requeue=False)
                continue

            # Ждем, пока появится хотя бы один активный клиент, вместо спама nack
            while True:
                await has_clients_event.wait()
                if await deliver(body) > 0:
                    await message.ack()
                    break


async def main():
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        queue = await channel.declare_queue("notifications", durable=True)

        async with serve(websocket_handler, WS_HOST, WS_PORT):
            print(f"Notification Service: ws://{WS_HOST}:{WS_PORT}", flush=True)
            await rabbitmq_listener(queue)


if __name__ == "__main__":
    asyncio.run(main())