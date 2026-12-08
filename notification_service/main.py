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

async def websocket_handler(websocket):
    connected_clients.add(websocket)
    try:
        async for _ in websocket:
            pass
    except ConnectionClosed:
        pass
    finally:
        connected_clients.discard(websocket)

async def deliver(body):
    text = f"Уведомление: {body['event']} (ID брони: {body['data']['booking_id']})"
    delivered = 0
    for client in list(connected_clients):
        try:
            await client.send(text)
            delivered += 1
        except ConnectionClosed:
            connected_clients.discard(client)
    return delivered

async def rabbitmq_listener(queue):
    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            try:
                body = json.loads(message.body)
                delivered = await deliver(body)
            except (ValueError, KeyError, TypeError):
                await message.reject(requeue=False)
                continue
            if delivered:
                await message.ack()
            else:
                await asyncio.sleep(1)
                await message.nack(requeue=True)

async def main():
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        queue = await channel.declare_queue("notifications", durable=True)
        async with serve(websocket_handler, WS_HOST, WS_PORT):
            print(f"Notification Service: ws://{WS_HOST}:{WS_PORT}")
            await rabbitmq_listener(queue)

if __name__ == "__main__":
    asyncio.run(main())
