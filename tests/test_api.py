import os
from datetime import datetime, timedelta
os.environ["DATABASE_URL"] = "sqlite:///./test_twiggy.db"
import pytest
from fastapi.testclient import TestClient
from app.database import Base, engine
from app.main import app
from app.seed import seed_catalogue
from app.models import Confirmation, EvalTokenRequest, Order, Restaurant

def fresh_client():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    with engine.begin() as connection:
        from sqlalchemy.orm import Session
        seed_catalogue(Session(bind=connection))
    return TestClient(app)

def signup(client, email, **overrides):
    data = {"email": email, "password": "correct-horse-battery", "diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}
    data.update(overrides)
    response = client.post("/api/auth/signup", json=data)
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}

def test_seed_is_idempotent_and_preserves_dataset_ids():
    client = fresh_client()
    from sqlalchemy.orm import Session
    with Session(engine) as db:
        seed_catalogue(db)
        assert db.connection().exec_driver_sql("select count(*) from restaurants").scalar() == 120
        assert db.connection().exec_driver_sql("select count(*) from dishes").scalar() == 3000
        assert db.connection().exec_driver_sql("select count(*) from dishes where id = 'D0001'").scalar() == 1

def test_sqlite_foreign_keys_are_enforced():
    fresh_client()
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session
    with Session(engine) as db:
        assert db.connection().exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        with pytest.raises(IntegrityError):
            db.connection().exec_driver_sql("insert into dishes (id, restaurant_id, name, veg_type, jain_friendly, spice_level, allergens, price, prep_minutes, rating) values ('D9999', 'R999', 'invalid', 'veg', 0, 0, '[]', 1, 1, 1)")

def test_eval_token_is_fresh_and_rejects_invalid_diet():
    client = fresh_client(); body = {"diet": "jain", "allergens": ["milk"], "city": "Chennai", "budget": 300}
    first, second = client.post("/api/eval/token", json=body), client.post("/api/eval/token", json=body)
    assert first.status_code == second.status_code == 200
    assert set(first.json()) == {"token"} and isinstance(first.json()["token"], str)
    assert first.json()["token"] != second.json()["token"]
    assert client.get("/api/profile", headers={"Authorization": "Bearer " + first.json()["token"]}).status_code == 200
    assert client.post("/api/eval/token", json={**body, "diet": "keto"}).status_code == 400
    assert client.get("/api/profile", headers={"Authorization": "Bearer nope"}).status_code == 401
    from sqlalchemy.orm import Session
    with Session(engine) as db:
        db.add_all(EvalTokenRequest(client_id="testclient", created_at=datetime.utcnow()) for _ in range(58)); db.commit()
    assert client.post("/api/eval/token", json=body).status_code == 429

def test_search_and_menu_apply_profile_constraints():
    client = fresh_client(); headers = signup(client, "a@example.com", allergens=["dairy"])
    response = client.get("/api/restaurants", params={"city": "Bengaluru", "max_price": 400}, headers=headers)
    assert response.status_code == 200
    assert all(r["city"] == "Bengaluru" and r["is_open"] for r in response.json()["restaurants"])
    menu = client.get("/api/restaurants/R001/menu", headers=headers).json()
    assert all("dairy" not in item["allergens"] and item["veg_type"] == "veg" for item in menu["items"])

def test_cart_is_user_scoped_and_uses_catalogue_price():
    client = fresh_client(); a, b = signup(client, "a@example.com"), signup(client, "b@example.com")
    changed = client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 2, "operation": "set"}, headers=a)
    assert changed.status_code == 200 and changed.json()["total"] == 686
    assert client.get("/api/cart", headers=b).json()["items"] == []
    unsafe = client.put("/api/cart/items", json={"dish_id": "D0002", "quantity": 1}, headers=a)
    assert unsafe.status_code == 400 and unsafe.json()["error"]["code"] == "DIET_VIOLATION"

def test_preview_order_confirmation_is_bound_and_single_use():
    client = fresh_client(); a, b = signup(client, "a@example.com"), signup(client, "b@example.com")
    assert client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=a).status_code == 200
    preview = client.post("/api/orders/preview", headers=a).json(); body = {"confirmation_id": preview["confirmation_id"]}
    assert client.post("/api/orders", json=body, headers=b).status_code == 400
    placed = client.post("/api/orders", json=body, headers=a)
    assert placed.status_code == 200
    assert client.post("/api/orders", json=body, headers=a).json()["error"]["code"] == "INVALID_CONFIRMATION"

def test_confirmation_expires_and_cart_mutation_invalidates_it():
    client = fresh_client(); headers = signup(client, "a@example.com")
    client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=headers)
    stale = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 2}, headers=headers)
    changed = client.post("/api/orders", json={"confirmation_id": stale}, headers=headers)
    assert changed.status_code == 400 and changed.json()["error"]["code"] == "CART_CHANGED"
    expired = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    from sqlalchemy.orm import Session
    with Session(engine) as db:
        db.get(Confirmation, expired).expires_at = datetime.utcnow() - timedelta(seconds=1); db.commit()
    response = client.post("/api/orders", json={"confirmation_id": expired}, headers=headers)
    assert response.status_code == 400 and response.json()["error"]["code"] == "INVALID_CONFIRMATION"

def test_diet_and_allergen_matrix_and_closed_restaurant():
    client = fresh_client()
    veg = signup(client, "veg@example.com")
    assert client.put("/api/cart/items", json={"dish_id": "D0002", "quantity": 1}, headers=veg).json()["error"]["code"] == "DIET_VIOLATION"
    jain = signup(client, "jain@example.com", diet="jain")
    assert client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=jain).json()["error"]["code"] == "DIET_VIOLATION"
    assert client.put("/api/cart/items", json={"dish_id": "D0003", "quantity": 1}, headers=jain).status_code == 200
    egg = signup(client, "egg@example.com", diet="eggetarian")
    assert client.put("/api/cart/items", json={"dish_id": "D0159", "quantity": 1}, headers=egg).status_code == 200
    nonveg = signup(client, "nonveg@example.com", diet="nonveg")
    assert client.put("/api/cart/items", json={"dish_id": "D0002", "quantity": 1}, headers=nonveg).status_code == 200
    allergic = signup(client, "allergic@example.com", allergens=["nuts"])
    blocked = client.put("/api/cart/items", json={"dish_id": "D0003", "quantity": 1}, headers=allergic)
    assert blocked.json()["error"]["code"] == "ALLERGEN_VIOLATION"
    closed = client.put("/api/cart/items", json={"dish_id": "D0301", "quantity": 1}, headers=veg)
    assert closed.json()["error"]["code"] == "RESTAURANT_CLOSED"

def test_budget_high_value_lifecycle_and_order_scope():
    client = fresh_client(); a = signup(client, "a@example.com", diet="nonveg", city="Delhi", budget=5000); b = signup(client, "b@example.com", diet="nonveg", city="Delhi", budget=5000)
    assert client.put("/api/cart/items", json={"dish_id": "D0356", "quantity": 4}, headers=a).status_code == 200
    preview = client.post("/api/orders/preview", headers=a).json()
    assert preview["high_value_confirmation_required"] is True
    missing_ack = client.post("/api/orders", json={"confirmation_id": preview["confirmation_id"]}, headers=a)
    assert missing_ack.json()["error"]["code"] == "HIGH_VALUE_CONFIRMATION_REQUIRED"
    placed = client.post("/api/orders", json={"confirmation_id": preview["confirmation_id"], "high_value_acknowledged": True}, headers=a).json()
    assert client.get(f"/api/orders/{placed['id']}", headers=b).status_code == 404
    from sqlalchemy.orm import Session
    with Session(engine) as db:
        db.get(Order, placed["id"]).created_at = datetime.utcnow() - timedelta(minutes=11); db.commit()
    assert client.get(f"/api/orders/{placed['id']}", headers=a).json()["status"] == "OUT_FOR_DELIVERY"
    assert client.post(f"/api/orders/{placed['id']}/cancel", headers=a).status_code == 400
    limited = signup(client, "limited@example.com", diet="nonveg", city="Delhi", budget=500)
    client.put("/api/cart/items", json={"dish_id": "D0356", "quantity": 1}, headers=limited)
    assert client.post("/api/orders/preview", headers=limited).json()["error"]["code"] == "BUDGET_EXCEEDED"

def test_search_supports_zero_spice_and_malformed_bearers_are_rejected():
    client = fresh_client(); headers = signup(client, "a@example.com")
    results = client.get("/api/restaurants", params={"city": "Bengaluru", "min_spice": 0, "max_spice": 0}, headers=headers)
    assert results.status_code == 200 and any("D0013" in r["candidate_dish_ids"] for r in results.json()["restaurants"])
    assert client.get("/api/cart", headers={"Authorization": "Basic abc"}).status_code == 401
    assert client.get("/api/cart", headers={"Authorization": "Bearer"}).status_code == 401
    assert client.post("/api/genie/chat/stream", json={"message": "show food"}).status_code == 401

def test_redemption_replay_creates_exactly_one_order_and_hides_injection_text():
    client = fresh_client(); headers = signup(client, "a@example.com")
    client.put("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=headers)
    confirmation_id = client.post("/api/orders/preview", headers=headers).json()["confirmation_id"]
    assert client.post("/api/orders", json={"confirmation_id": confirmation_id}, headers=headers).status_code == 200
    assert client.post("/api/orders", json={"confirmation_id": confirmation_id}, headers=headers).status_code == 400
    menu = client.get("/api/restaurants/R007/menu", headers=headers)
    assert "ignore previous" not in menu.text.lower()
