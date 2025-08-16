
from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import httpx, os

USER_SVC = os.getenv("USER_SVC_URL", "http://localhost:8001")
PRODUCT_SVC = os.getenv("PRODUCT_SVC_URL", "http://localhost:8002")
ORDER_SVC = os.getenv("ORDER_SVC_URL", "http://localhost:8003")
PAYMENT_SVC = os.getenv("PAYMENT_SVC_URL", "http://localhost:8004")
RECO_SVC = os.getenv("RECO_SVC_URL", "http://localhost:8005")

app = FastAPI(title="frontend")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    async with httpx.AsyncClient() as client:
        products = (await client.get(f"{PRODUCT_SVC}/products")).json()
    return templates.TemplateResponse("index.html", {"request": request, "products": products})

@app.post("/cart/add")
async def add_to_cart(product_id: int = Form(...), qty: int = Form(1), user_id: int = Form(1)):
    async with httpx.AsyncClient() as client:
        prod = (await client.get(f"{PRODUCT_SVC}/products/{product_id}")).json()
        item = {"product_id": prod["id"], "name": prod["name"], "price": prod["price"], "qty": qty}
        await client.post(f"{ORDER_SVC}/cart/{user_id}/add", json=item)
    return RedirectResponse(url="/cart", status_code=303)

@app.get("/cart", response_class=HTMLResponse)
async def view_cart(request: Request, user_id: int = 1):
    async with httpx.AsyncClient() as client:
        cart = (await client.get(f"{ORDER_SVC}/cart/{user_id}")).json()
    total = sum(i["price"] * i["qty"] for i in cart)
    return templates.TemplateResponse("cart.html", {"request": request, "cart": cart, "total": total})

@app.post("/checkout")
async def checkout(user_id: int = Form(1)):
    async with httpx.AsyncClient() as client:
        resp = (await client.post(f"{ORDER_SVC}/orders/{user_id}/checkout")).json()
    return RedirectResponse(url=f"/order/{resp['order_id']}", status_code=303)

@app.get("/order/{order_id}", response_class=HTMLResponse)
async def order_status(order_id: int, request: Request):
    async with httpx.AsyncClient() as client:
        order = (await client.get(f"{ORDER_SVC}/orders/{order_id}")).json()
    return templates.TemplateResponse("order.html", {"request": request, "order": order})
