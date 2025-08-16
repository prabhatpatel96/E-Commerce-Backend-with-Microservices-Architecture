
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Base, Product
import os, json, redis as redis_lib

DATABASE_URL = os.getenv("DATABASE_URL")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base.metadata.create_all(engine)
r = redis_lib.Redis.from_url(REDIS_URL)
app = FastAPI(title="product_service")

class ProductIn(BaseModel):
    name: str
    description: str = ""
    price: float
    stock: int = 0

@app.post("/products")
def create_product(p: ProductIn):
    db = SessionLocal()
    prod = Product(**p.model_dump())
    db.add(prod); db.commit(); db.refresh(prod)
    r.delete("products:list")
    return {"id": prod.id}

@app.get("/products")
def list_products():
    cached = r.get("products:list")
    if cached: return json.loads(cached)
    db = SessionLocal()
    items = db.query(Product).all()
    data = [{"id": i.id, "name": i.name, "price": i.price, "stock": i.stock, "description": i.description} for i in items]
    r.set("products:list", json.dumps(data), ex=30)
    return data

@app.get("/products/{pid}")
def get_product(pid: int):
    db = SessionLocal()
    i = db.query(Product).get(pid)
    if not i: raise HTTPException(404, "Not found")
    return {"id": i.id, "name": i.name, "price": i.price, "stock": i.stock, "description": i.description}

@app.patch("/products/{pid}/stock/{delta}")
def change_stock(pid: int, delta: int):
    db = SessionLocal()
    i = db.query(Product).get(pid)
    if not i: raise HTTPException(404, "Not found")
    i.stock = max(0, i.stock + delta)
    db.commit()
    r.delete("products:list")
    return {"id": i.id, "stock": i.stock}

@app.get("/health")
def health(): return {"ok": True}
