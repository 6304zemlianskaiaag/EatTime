# app/grpc_client/client.py
import os
import grpc
from datetime import datetime

from app.grpc_service.generated import slots_pb2
from app.grpc_service.generated import slots_pb2_grpc

GRPC_HOST = os.getenv("GRPC_HOST", "localhost")
GRPC_PORT = os.getenv("GRPC_PORT", "50051")


def get_alternatives_via_grpc(restaurant_id: int, start: datetime, end: datetime, guests: int) -> list:
    target = f"{GRPC_HOST}:{GRPC_PORT}"
    with grpc.insecure_channel(target) as channel:
        stub = slots_pb2_grpc.SlotFinderStub(channel)

        request = slots_pb2.FindSlotsRequest(
            restaurant_id=restaurant_id,
            desired_start=start.isoformat(),
            desired_end=end.isoformat(),
            guests_count=guests
        )

        try:
            response_stream = stub.FindAlternativeSlots(request, timeout=5.0)
            print(type(response_stream))
            result = []
            for s in response_stream:
                dict_slot = {
                    "place_id": s.place_id,
                    "seats": s.seats,
                    "location": s.location,
                    "start_time": s.start_time,
                    "end_time": s.end_time
                }

                result.append(dict_slot)
                type(response_stream)

            return result
        except grpc.RpcError as e:
            print(f"[gRPC Client Error] {e.code()} - {e.details()}")
            return []