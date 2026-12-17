FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY grpc_service/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY grpc_service ./grpc_service
COPY shared ./shared
EXPOSE 50051
CMD ["python", "-m", "grpc_service.server"]
