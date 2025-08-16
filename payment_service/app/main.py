
from fastapi import FastAPI
from sqlalchemy import create_engine, text
import os, json, threading, time, pika

DATABASE_URL = os.getenv("DATABASE_URL")
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672//")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
app = FastAPI(title="payment_service")

def process_message(ch, method, properties, body):
    data = json.loads(body.decode())
    order_id = data["order_id"]
    time.sleep(0.5)  # simulate payment
    with engine.begin() as conn:
        conn.execute(text("UPDATE orders SET status='paid' WHERE id=:oid"), {"oid": order_id})
    ch.basic_ack(delivery_tag=method.delivery_tag)

def consumer_thread():
    params = pika.URLParameters(RABBITMQ_URL)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue='order_created', durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='order_created', on_message_callback=process_message)
    channel.start_consuming()

@app.on_event("startup")
def start_consumer():
    t = threading.Thread(target=consumer_thread, daemon=True)
    t.start()

@app.get("/health")
def health(): return {"ok": True}
