
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Order
import os, json
import redis as redis_lib
import pika

DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672//")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base.metadata.create_all(engine)
r = redis_lib.Redis.from_url(REDIS_URL)

params = pika.URLParameters(RABBITMQ_URL)
connection = pika.BlockingConnection(params)
channel = connection.channel()
channel.queue_declare(queue='order_created', durable=True)

app = FastAPI(title="order_service")

class CartItem(BaseModel):
    product_id: int
    name: str
    price: float
    qty: int

def cart_key(user_id: int) -> str: return f"cart:{user_id}"

@app.post("/cart/{user_id}/add")
def cart_add(user_id: int, item: CartItem):
    key = cart_key(user_id)
    cart = json.loads(r.get(key) or "[]")
    cart.append(item.model_dump())
    r.set(key, json.dumps(cart), ex=3600)
    return {"count": len(cart)}

@app.get("/cart/{user_id}")
def cart_get(user_id: int):
    key = cart_key(user_id)
    cart = json.loads(r.get(key) or "[]")
    return cart

@app.post("/orders/{user_id}/checkout")
def checkout(user_id: int):
    key = cart_key(user_id)
    cart = json.loads(r.get(key) or "[]")
    if not cart: raise HTTPException(400, "Cart empty")
    total = sum(i["price"] * i["qty"] for i in cart)
    db = SessionLocal()
    order = Order(user_id=user_id, items=json.dumps(cart), total=total, status="pending")
    db.add(order); db.commit(); db.refresh(order)
    payload = {"order_id": order.id, "user_id": user_id, "total": total}
    channel.basic_publish(exchange="", routing_key="order_created",
        body=json.dumps(payload).encode(),
        properties=pika.BasicProperties(delivery_mode=2))
    r.delete(key)
    return {"order_id": order.id, "status": order.status}

@app.get("/orders/{order_id}")
def get_order(order_id: int):
    db = SessionLocal()
    o = db.query(Order).get(order_id)
    if not o: raise HTTPException(404, "Not found")
    return {"id": o.id, "user_id": o.user_id, "total": o.total, "status": o.status, "items": json.loads(o.items)}

@app.get("/health")
def health(): return {"ok": True}
