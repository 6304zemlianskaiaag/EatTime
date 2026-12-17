"""End-to-end test against running Compose. Creates then deletes a demo booking."""
import asyncio
import json
import os
from datetime import datetime, timedelta
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from websockets.asyncio.client import connect

BASE = os.getenv('API_URL', 'http://127.0.0.1:8000')
WS = os.getenv('WS_URL', 'ws://127.0.0.1:8765')

def call(path, method='GET', payload=None, token=None, form=False):
    headers={}
    if token: headers['Authorization']='Bearer '+token
    body=None
    if payload is not None:
        body=(urlencode(payload) if form else json.dumps(payload)).encode()
        headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
    with urlopen(Request(BASE+path, data=body, headers=headers, method=method),timeout=20) as response:
        raw=response.read()
        return json.loads(raw) if raw else None

async def main():
    assert call('/health')['status']=='ok'
    token=call('/auth/login','POST',{'username':'ivan@example.com','password':'EatTimeDemo123!'},form=True)['access_token']
    restaurants=call('/restaurants/')
    assert restaurants, 'Run scripts.seed_demo against empty database first'
    start=(datetime.now()+timedelta(days=30)).replace(hour=12,minute=0,second=0,microsecond=0)
    end=start+timedelta(hours=1)
    query=urlencode({'start':start.isoformat(),'end':end.isoformat(),'guests':2})
    slots=call(f'/bookings/alternatives/{restaurants[0]["id"]}?{query}')['slots']
    assert slots, 'No free slots for demo interval'
    booking=None
    try:
        async with connect(WS) as ws:
            booking=await asyncio.to_thread(call,'/bookings/','POST',{'place_id':slots[0]['place_id'],'start_time':start.isoformat(),'end_time':end.isoformat(),'guests_count':2,'comment':'Compose smoke test'},token)
            while True:
                msg=await asyncio.wait_for(ws.recv(),15)
                if f"ID брони: {booking['id']}" in msg and 'booking_created' in msg: break
            print('PostgreSQL + REST + JWT + gRPC + RabbitMQ + WebSocket: OK')
    finally:
        if booking:
            call(f'/bookings/{booking["id"]}','DELETE',token=token)
if __name__=='__main__': asyncio.run(main())
