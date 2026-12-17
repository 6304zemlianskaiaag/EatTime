"""Real local gRPC transport; fake DB session, not a PostgreSQL integration test."""
import os
os.environ['DATABASE_URL']='sqlite://'
from concurrent import futures
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import grpc
from grpc_service.server import SlotFinderServicer
from shared.proto import slots_pb2, slots_pb2_grpc
from shared.models import TableLocation, Base
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects.postgresql import dialect
configure_mappers()
for table in Base.metadata.sorted_tables:
    str(CreateTable(table).compile(dialect=dialect()))
print(f'ORM mapping and PostgreSQL DDL: {len(Base.metadata.tables)} tables OK')
session=MagicMock()
session.scalars.return_value.all.return_value=[SimpleNamespace(id=42, table_type=SimpleNamespace(seats=4,location=TableLocation.hall)),SimpleNamespace(id=43,table_type=SimpleNamespace(seats=4,location=TableLocation.hall))]
session.scalar.side_effect=[None,object()]
server=grpc.server(futures.ThreadPoolExecutor(max_workers=2))
slots_pb2_grpc.add_SlotFinderServicer_to_server(SlotFinderServicer(),server)
port=server.add_insecure_port('127.0.0.1:0'); server.start()
try:
    with patch('grpc_service.server.SessionLocal',return_value=session), patch('grpc_service.server.time.sleep'):
        with grpc.insecure_channel(f'127.0.0.1:{port}') as channel:
            stub=slots_pb2_grpc.SlotFinderStub(channel)
            response=list(stub.FindAlternativeSlots(slots_pb2.FindSlotsRequest(restaurant_id=1,desired_start='2030-01-01T12:00:00',desired_end='2030-01-01T13:00:00',guests_count=2),timeout=5))
            assert len(response)==1 and response[0].place_id==42
            session.close.assert_called_once()
    print('gRPC streaming, filtering occupied place, session cleanup: OK (mock DB)')
finally: server.stop(0).wait()
