from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

class Restaurant(Base):
    __tablename__ = "restaurants"
    id: Mapped[str] = mapped_column(String(8), primary_key=True)
    name: Mapped[str] = mapped_column(String(120)); city: Mapped[str] = mapped_column(String(40), index=True)
    cuisine: Mapped[str] = mapped_column(String(60)); description: Mapped[str] = mapped_column(Text)
    lat: Mapped[float]; lng: Mapped[float]; rating: Mapped[float]; open_hours: Mapped[str] = mapped_column(String(20))
    is_open: Mapped[bool] = mapped_column(Boolean, index=True); price_band: Mapped[int] = mapped_column(Integer)

class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[str] = mapped_column(String(8), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str] = mapped_column(String(120)); veg_type: Mapped[str] = mapped_column(String(10))
    jain_friendly: Mapped[bool] = mapped_column(Boolean); spice_level: Mapped[int]; allergens: Mapped[list] = mapped_column(JSON)
    price: Mapped[int]; prep_minutes: Mapped[int]; rating: Mapped[float]

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True); email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255)); created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Profile(Base):
    __tablename__ = "profiles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    diet: Mapped[str] = mapped_column(String(20), default="nonveg"); allergens: Mapped[list] = mapped_column(JSON, default=list)
    city: Mapped[str] = mapped_column(String(40)); budget: Mapped[int] = mapped_column(Integer, default=2000)
    version: Mapped[int] = mapped_column(Integer, default=1)

class SessionToken(Base):
    __tablename__ = "session_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True); user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)

class Cart(Base):
    __tablename__ = "carts"
    id: Mapped[int] = mapped_column(primary_key=True); user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    restaurant_id: Mapped[str | None] = mapped_column(ForeignKey("restaurants.id"), nullable=True); version: Mapped[int] = mapped_column(Integer, default=1)

class CartItem(Base):
    __tablename__ = "cart_items"; __table_args__ = (UniqueConstraint("cart_id", "dish_id"),)
    id: Mapped[int] = mapped_column(primary_key=True); cart_id: Mapped[int] = mapped_column(ForeignKey("carts.id"), index=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id")); quantity: Mapped[int] = mapped_column(Integer)

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[str] = mapped_column(String(36), primary_key=True); user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow); cancelled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    snapshot: Mapped[dict] = mapped_column(JSON); total: Mapped[int]; status: Mapped[str] = mapped_column(String(30), default="PLACED")

class Confirmation(Base):
    __tablename__ = "confirmations"
    id: Mapped[str] = mapped_column(String(48), primary_key=True); user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    cart_version: Mapped[int]; profile_version: Mapped[int]; total: Mapped[int]; snapshot: Mapped[dict] = mapped_column(JSON)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True); used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

class EvalTokenRequest(Base):
    __tablename__ = "eval_token_requests"
    id: Mapped[int] = mapped_column(primary_key=True); client_id: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
