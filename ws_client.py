# ws_client.py
import asyncio
import os
import websockets

async def listen():
    uri = os.getenv("WS_URL", "ws://127.0.0.1:8765")
    print(f"Подключение к {uri}...")

    async with websockets.connect(uri) as websocket:
        print("Подключено! Ожидание уведомлений...")
        while True:
            try:
                message = await websocket.recv()
                print(f"\n {message}")
            except websockets.exceptions.ConnectionClosed:
                print("Соединение закрыто")
                break


if __name__ == "__main__":
    asyncio.run(listen())