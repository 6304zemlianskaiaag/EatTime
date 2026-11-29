# notification_service.py
import asyncio
import os
import pickle
import aio_pika
import websockets

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost/")
WS_HOST = os.getenv("WS_HOST", "0.0.0.0")
WS_PORT = int(os.getenv("WS_PORT", "8765"))

connected_clients = set()


async def websocket_handler(websocket):
    print(f"[WS] Клиент подключился: {websocket.remote_address}")
    connected_clients.add(websocket)
    try:
        async for message in websocket:
            pass
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        connected_clients.remove(websocket)
        print(f"[WS] Клиент отключился: {websocket.remote_address}")


async def rabbitmq_listener():
    connection = await aio_pika.connect(RABBITMQ_URL)
    channel = await connection.channel()
    queue = await channel.declare_queue("notifications", durable=True)

    print("[RabbitMQ] Ожидание сообщений...")

    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            async with message.process():
                body = pickle.loads(message.body)
                print(f"[RabbitMQ] Получено событие: {body}")

                if connected_clients:
                    text = f"Уведомление: {body['event']} (ID брони: {body['data']['booking_id']})"
                    for client in list(connected_clients):
                        await client.send(text)


async def main():
    ws_server = await websockets.serve(websocket_handler, WS_HOST, WS_PORT)
    print(f"Notification Service запущен на ws://{WS_HOST}:{WS_PORT}")
    await rabbitmq_listener()
    await ws_server.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())