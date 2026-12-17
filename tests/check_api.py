"""FastAPI routing test, DB initialization and health connection mocked."""
import os
os.environ['DATABASE_URL']='sqlite://'
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
with patch('app.main.init_db'), patch('app.main.engine') as engine:
    with TestClient(app) as client:
        assert client.get('/').status_code == 200
        assert client.get('/health').json()['status']=='ok'
        paths=client.get('/openapi.json').json()['paths']
        assert '/auth/login' in paths and '/bookings/alternatives/{restaurant_id}' in paths
        assert client.get('/bookings/alternatives/1',params={'start':'2030-01-01T12:00:00','end':'2030-01-01T11:00:00','guests':2}).status_code==400
        with patch('app.api.bookings.get_alternatives_via_grpc', return_value=[{'place_id':42}]):
            assert client.get('/bookings/alternatives/1',params={'start':'2030-01-01T12:00:00','end':'2030-01-01T13:00:00','guests':2}).json()['count']==1
print('FastAPI root, health, OpenAPI, invalid interval and gRPC route: OK (mock DB/RPC)')
