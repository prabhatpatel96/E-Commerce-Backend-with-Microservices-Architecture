
from fastapi import FastAPI
from sqlalchemy import create_engine, text
import os, json
from collections import Counter

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
app = FastAPI(title="recommendation_service")

@app.get("/recommend/{product_id}")
def recommend(product_id: int):
    with engine.begin() as conn:
        rows = conn.execute(text("SELECT items FROM orders WHERE status='paid'")).fetchall()
    co = Counter()
    for (items_json,) in rows:
        items = json.loads(items_json)
        ids = [str(i["product_id"]) for i in items]
        if str(product_id) in ids:
            for pid in ids:
                if pid != str(product_id): co[pid] += 1
    top = [int(pid) for pid, _ in co.most_common(5)]
    return {"product_id": product_id, "recommendations": top}

@app.get("/health")
def health(): return {"ok": True}
