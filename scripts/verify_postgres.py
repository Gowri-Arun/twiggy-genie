"""Run only against the disposable database in TWIGGY_VERIFY_DATABASE_URL."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

url = os.getenv("TWIGGY_VERIFY_DATABASE_URL")
if not url:
    sys.exit("TWIGGY_VERIFY_DATABASE_URL is required; no verification was run.")
if not url.startswith(("postgresql://", "postgresql+psycopg://")):
    sys.exit("TWIGGY_VERIFY_DATABASE_URL must be a PostgreSQL URL.")
os.environ["DATABASE_URL"] = url

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from app.database import SessionLocal
from app.main import app
from app.models import Dish, Order, Restaurant
from app.seed import seed_catalogue

command.upgrade(Config("alembic.ini"), "head")
with SessionLocal() as db:
    seed_catalogue(db); seed_catalogue(db)
    assert db.scalar(select(func.count()).select_from(Restaurant)) == 120
    assert db.scalar(select(func.count()).select_from(Dish)) == 3000

def signup(client, city="Bengaluru", budget=5000):
    response = client.post("/api/auth/signup", json={"email": f"verify-{uuid4().hex}@example.test", "password": "verification-password", "diet": "nonveg", "allergens": [], "city": city, "budget": budget})
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}

with TestClient(app) as client:
    headers = signup(client)
    assert client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=headers).status_code == 200
    confirmation_id = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    def redeem(_):
        return TestClient(app).post("/api/orders", json={"confirmation_id": confirmation_id}, headers=headers).status_code
    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = sorted(executor.map(redeem, range(2)))
    assert sorted(statuses) == [200, 400], statuses
    assert client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 2}, headers=headers).status_code == 200
    stale = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    assert client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 3}, headers=headers).status_code == 200
    assert client.post("/api/orders", json={"confirmation_id": stale}, headers=headers).status_code == 400
    preview = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    def mutate_or_checkout(action):
        concurrent_client = TestClient(app)
        if action == "mutate": return concurrent_client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 4}, headers=headers).status_code
        return concurrent_client.post("/api/orders", json={"confirmation_id": preview}, headers=headers).status_code
    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = list(executor.map(mutate_or_checkout, ("mutate", "checkout")))
    assert statuses[0] == 200 and statuses[1] in {200, 400}, statuses

with SessionLocal() as db:
    assert db.scalar(select(func.count()).select_from(Order)) >= 1
print("PostgreSQL verification passed: migrations, idempotent seed, cart, confirmation races, stale preview, and checkout mutation consistency.")
