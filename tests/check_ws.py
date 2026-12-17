"""Local WebSocket integration; no RabbitMQ needed for this specific test."""
import asyncio
from websockets.asyncio.server import serve
from websockets.asyncio.client import connect
from notification_service.main import websocket_handler, deliver, connected_clients
async def run():
    async with serve(websocket_handler,'127.0.0.1',0) as server:
        port=server.sockets[0].getsockname()[1]
        async with connect(f'ws://127.0.0.1:{port}') as ws:
            assert await deliver({'event':'booking_created','data':{'booking_id':42}})==1
            assert '42' in await asyncio.wait_for(ws.recv(),3)
        for _ in range(20):
            if not connected_clients: break
            await asyncio.sleep(.05)
        assert await deliver({'event':'booking_created','data':{'booking_id':42}})==0
    print('WebSocket transport, event delivery, disconnect: OK')
if __name__=='__main__': asyncio.run(run())
