import secrets
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from uuid import uuid4
from fastapi import Depends, FastAPI, Header, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session
from .constraints import DIETS, DomainError, canonical_allergens
from .database import engine, get_db
from .models import EvalTokenRequest, Profile, SessionToken, User
from .security import hash_token, new_token, pwd
from .seed import seed_catalogue
from .services import CatalogueService, CartService, OrderService
from .mcp_server import mcp, mcp_asgi_app
from .genie import Genie


@asynccontextmanager
async def lifespan(_):
    with Session(engine) as db:
        seed_catalogue(db)
    # Mounted Starlette applications do not run their own lifespan handlers.
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Genie Phase 2", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[origin.strip() for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173").split(",") if origin.strip()], allow_credentials=False, allow_methods=["GET", "POST", "PUT"], allow_headers=["Authorization", "Content-Type", "Accept"])
genie = Genie()

@app.exception_handler(DomainError)
def domain_error(_, exc): return JSONResponse(status_code=exc.status, content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}})

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}

def current_user(authorization: str | None = Header(None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "): raise DomainError("AUTH_REQUIRED", "A valid bearer token is required", status=401)
    token = db.get(SessionToken, hash_token(authorization[7:]))
    if not token or token.expires_at <= datetime.utcnow(): raise DomainError("AUTH_REQUIRED", "A valid bearer token is required", status=401)
    return db.get(User, token.user_id)

def profile_for(user, db):
    profile = db.get(Profile, user.id)
    if not profile: raise DomainError("NOT_FOUND", "User profile is missing", status=404)
    return profile

class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254); password: str = Field(min_length=8, max_length=128)
class ProfileInput(BaseModel):
    diet: str = "nonveg"; allergens: list[str] = []; city: str; budget: int = Field(default=2000, ge=1, le=100000)
class EvalInput(ProfileInput): pass
class SignupInput(Credentials, ProfileInput): pass
class CartInput(BaseModel):
    dish_id: str; quantity: int = Field(ge=0, le=20); operation: str = "set"
class PlaceInput(BaseModel):
    confirmation_id: str; high_value_acknowledged: bool = False
class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=128)

def validate_profile(data):
    if data.diet not in DIETS: raise DomainError("INVALID_INPUT", "Invalid diet", {"accepted": sorted(DIETS)})
    if not data.city.strip(): raise DomainError("INVALID_INPUT", "City is required")

def issue_auth(db, user):
    token = new_token(db, user.id); db.commit(); return {"access_token": token, "token_type": "bearer"}

@app.post("/api/auth/signup", status_code=201)
def signup(data: SignupInput, db: Session = Depends(get_db)):
    validate_profile(data)
    if db.scalar(select(User).where(User.email == data.email.lower())): raise DomainError("CONFLICT", "Email already registered", status=409)
    user = User(email=data.email.lower(), password_hash=pwd.hash(data.password)); db.add(user); db.flush()
    db.add(Profile(user_id=user.id, diet=data.diet, allergens=sorted(canonical_allergens(data.allergens)), city=data.city.strip(), budget=data.budget))
    return issue_auth(db, user)

@app.post("/api/auth/login")
def login(credentials: Credentials, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == credentials.email.lower()))
    if not user or not pwd.verify(credentials.password, user.password_hash): raise DomainError("AUTH_REQUIRED", "Invalid email or password", status=401)
    return issue_auth(db, user)

@app.get("/api/profile")
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = profile_for(user, db); return {"diet": p.diet, "allergens": p.allergens, "city": p.city, "budget": p.budget, "version": p.version}

@app.put("/api/profile")
def update_profile(data: ProfileInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    validate_profile(data); p = profile_for(user, db)
    p.diet, p.allergens, p.city, p.budget, p.version = data.diet, sorted(canonical_allergens(data.allergens)), data.city.strip(), data.budget, p.version + 1
    db.commit(); return get_profile(user, db)

@app.post("/api/eval/token")
def eval_token(data: EvalInput, request: Request, db: Session = Depends(get_db)):
    """Demo-only: each request creates a separate, ordinary authenticated user."""
    now = datetime.utcnow(); client_id = request.client.host if request.client else "unknown"
    db.execute(delete(EvalTokenRequest).where(EvalTokenRequest.created_at < now - timedelta(minutes=1)))
    if db.scalar(select(func.count()).select_from(EvalTokenRequest).where(EvalTokenRequest.client_id == client_id)) >= 60:
        raise DomainError("RATE_LIMITED", "Too many demo token requests; retry shortly", status=429)
    validate_profile(data); email = f"eval-{uuid4().hex}@eval.local"; user = User(email=email, password_hash=pwd.hash(secrets.token_urlsafe(24)))
    db.add(EvalTokenRequest(client_id=client_id, created_at=now))
    db.add(user); db.flush(); db.add(Profile(user_id=user.id, diet=data.diet, allergens=sorted(canonical_allergens(data.allergens)), city=data.city.strip(), budget=data.budget))
    result = issue_auth(db, user); return {"token": result["access_token"]}

@app.get("/api/restaurants")
def search_restaurants(city: str | None = None, cuisine: str | None = None, query: str | None = None, min_rating: float | None = None, max_price: int | None = None, max_eta: int | None = None, min_spice: int | None = None, max_spice: int | None = None, include_closed: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return CatalogueService(db).search(profile_for(user, db), city, cuisine, query, min_rating, max_price, max_eta, min_spice, max_spice, include_closed)

@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return CatalogueService(db).menu(profile_for(user, db), restaurant_id)

@app.get("/api/cart")
def view_cart(user: User = Depends(current_user), db: Session = Depends(get_db)):
    catalogue = CatalogueService(db); cart = CartService(db, catalogue); return cart.snapshot(cart.for_user(user.id), profile_for(user, db))

@app.put("/api/cart/items")
def change_cart(data: CartInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    catalogue = CatalogueService(db); return CartService(db, catalogue).change(user.id, profile_for(user, db), data.dish_id, data.quantity, data.operation)

@app.post("/api/orders/preview")
def preview_order(user: User = Depends(current_user), db: Session = Depends(get_db)):
    catalogue = CatalogueService(db); return OrderService(db, CartService(db, catalogue)).preview(user.id, profile_for(user, db))

@app.post("/api/orders")
def place_order(data: PlaceInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    catalogue = CatalogueService(db); return OrderService(db, CartService(db, catalogue)).place(user.id, profile_for(user, db), data.confirmation_id, data.high_value_acknowledged)

@app.get("/api/orders/{order_id}")
def track_order(order_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return OrderService(db, CartService(db, CatalogueService(db))).track(user.id, order_id)

@app.post("/api/orders/{order_id}/cancel")
def cancel_order(order_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return OrderService(db, CartService(db, CatalogueService(db))).cancel(user.id, order_id)

async def genie_response(data, user, authorization, db):
    if not authorization or not authorization.startswith("Bearer ") or not authorization[7:]:
        raise DomainError("AUTH_REQUIRED", "A valid bearer token is required", status=401)
    try:
        return await genie.chat(user.id, profile_for(user, db), authorization[7:], data.message, data.conversation_id)
    except RuntimeError as exc:
        return {"error": {"code": str(exc).split(":", 1)[0], "message": str(exc)}}

@app.post("/api/genie/chat")
async def genie_chat(data: ChatInput, authorization: str | None = Header(None), user: User = Depends(current_user), db: Session = Depends(get_db)):
    return await genie_response(data, user, authorization, db)

@app.post("/api/genie/chat/stream")
async def genie_stream(data: ChatInput, authorization: str | None = Header(None), user: User = Depends(current_user), db: Session = Depends(get_db)):
    async def events():
        result = await genie_response(data, user, authorization, db)
        for event in result.get("events", []):
            yield f"event: tool_call\ndata: {__import__('json').dumps(event)}\n\n"
        yield f"event: response\ndata: {__import__('json').dumps(result)}\n\n"
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

# Mount last so existing FastAPI routes keep their normal routing precedence.
app.mount("/", mcp_asgi_app())
