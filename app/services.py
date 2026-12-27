import secrets
from datetime import datetime, timedelta
from uuid import uuid4
from sqlalchemy import func, select, update
from .constraints import DomainError, eta_minutes, validate_dish
from .models import Cart, CartItem, Confirmation, Dish, Order, Restaurant

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "madras": "Chennai",
    "chennai": "Chennai",
    "hyderabad": "Hyderabad",
    "pune": "Pune",
}


def normalize_city(city: str) -> str:
    cleaned = (city or "").strip()
    return CITY_ALIASES.get(cleaned.lower(), cleaned)


class CatalogueService:
    def __init__(self, db): self.db = db
    def city_center(self, city):
        city = normalize_city(city)
        lat, lng = self.db.execute(select(func.avg(Restaurant.lat), func.avg(Restaurant.lng)).where(Restaurant.city == city)).one()
        if lat is None: raise DomainError("NOT_FOUND", "Unknown delivery city", {"city": city}, 404)
        return float(lat), float(lng)
    def dish_data(self, dish):
        return {"id": dish.id, "name": dish.name, "veg_type": dish.veg_type, "jain_friendly": dish.jain_friendly, "allergens": dish.allergens, "price": dish.price, "prep_minutes": dish.prep_minutes, "rating": dish.rating, "spice_level": dish.spice_level}
    def search(self, profile, city=None, cuisine=None, query=None, min_rating=None, max_price=None, max_eta=None, min_spice=None, max_spice=None, include_closed=False):
        city = normalize_city(city or profile.city)
        if (min_spice is not None and not 0 <= min_spice <= 5) or (max_spice is not None and not 0 <= max_spice <= 5) or (min_spice is not None and max_spice is not None and min_spice > max_spice): raise DomainError("INVALID_INPUT", "Spice limits must be between 0 and 5 with min_spice <= max_spice")
        center = self.city_center(city); results = []
        q_lower = query.lower().strip() if query else None
        for restaurant in self.db.scalars(select(Restaurant).where(Restaurant.city == city).order_by(Restaurant.id)):
            if (not include_closed and not restaurant.is_open) or (cuisine and restaurant.cuisine.lower() != cuisine.lower()) or (min_rating is not None and restaurant.rating < min_rating): continue
            rest_matches_query = not q_lower or (q_lower in (restaurant.name + " " + restaurant.cuisine).lower())
            candidates = []
            for dish in self.db.scalars(select(Dish).where(Dish.restaurant_id == restaurant.id).order_by(Dish.id)):
                if not rest_matches_query and q_lower not in dish.name.lower():
                    continue
                try: validate_dish(dish, profile)
                except DomainError: continue
                eta = eta_minutes(restaurant.lat, restaurant.lng, *center, dish.prep_minutes)
                if (max_price is None or dish.price <= max_price) and (max_eta is None or eta <= max_eta) and (min_spice is None or dish.spice_level >= min_spice) and (max_spice is None or dish.spice_level <= max_spice): candidates.append((dish, eta))
            if candidates: results.append({"id": restaurant.id, "name": restaurant.name, "city": restaurant.city, "cuisine": restaurant.cuisine, "rating": restaurant.rating, "is_open": restaurant.is_open, "open_hours": restaurant.open_hours, "candidate_dish_ids": [dish.id for dish, _ in candidates], "minimum_price": min(dish.price for dish, _ in candidates), "minimum_eta_minutes": min(eta for _, eta in candidates), "eta_model": "simulated city-center at 25 km/h"})
        return {"restaurants": results}
    def menu(self, profile, restaurant_id):
        restaurant = self.db.get(Restaurant, restaurant_id)
        if not restaurant: raise DomainError("NOT_FOUND", "Restaurant not found", status=404)
        items = []
        for dish in self.db.scalars(select(Dish).where(Dish.restaurant_id == restaurant.id).order_by(Dish.id)):
            try: validate_dish(dish, profile); items.append(self.dish_data(dish))
            except DomainError: continue
        return {"restaurant": {"id": restaurant.id, "name": restaurant.name, "city": restaurant.city, "is_open": restaurant.is_open, "open_hours": restaurant.open_hours}, "items": items, "restriction_scope": "Items shown satisfy authenticated profile diet and declared allergens."}

class CartService:
    def __init__(self, db, catalogue): self.db, self.catalogue = db, catalogue
    def for_user(self, user_id):
        cart = self.db.scalar(select(Cart).where(Cart.user_id == user_id))
        if not cart: cart = Cart(user_id=user_id); self.db.add(cart); self.db.flush()
        return cart
    def snapshot(self, cart, profile):
        rows = self.db.execute(select(CartItem, Dish, Restaurant).join(Dish, CartItem.dish_id == Dish.id).join(Restaurant, Dish.restaurant_id == Restaurant.id).where(CartItem.cart_id == cart.id).order_by(Dish.id)).all()
        if not rows: return {"items": [], "total": 0, "restaurant_id": None, "eta_minutes": None, "version": cart.version}
        center = self.catalogue.city_center(profile.city); items = []; total = 0; etas = []
        for item, dish, restaurant in rows:
            validate_dish(dish, profile)
            if not restaurant.is_open: raise DomainError("RESTAURANT_CLOSED", "Restaurant is closed", {"restaurant_id": restaurant.id})
            if restaurant.city != profile.city: raise DomainError("INVALID_INPUT", "Restaurant is outside delivery city", {"restaurant_id": restaurant.id})
            total += dish.price * item.quantity; etas.append(eta_minutes(restaurant.lat, restaurant.lng, *center, dish.prep_minutes)); items.append({**self.catalogue.dish_data(dish), "quantity": item.quantity, "line_total": dish.price * item.quantity})
        return {"items": items, "total": total, "restaurant_id": cart.restaurant_id, "eta_minutes": max(etas), "version": cart.version, "eta_model": "max preparation plus simulated city-center travel at 25 km/h"}
    def change(self, user_id, profile, dish_id, quantity, operation):
        if operation not in {"set", "add", "remove"}: raise DomainError("INVALID_INPUT", "operation must be set, add, or remove")
        cart = self.for_user(user_id); dish = self.db.get(Dish, dish_id)
        if not dish: raise DomainError("NOT_FOUND", "Dish not found", status=404)
        restaurant = self.db.get(Restaurant, dish.restaurant_id); validate_dish(dish, profile)
        if not restaurant.is_open: raise DomainError("RESTAURANT_CLOSED", "Restaurant is closed", {"restaurant_id": restaurant.id})
        if restaurant.city != profile.city: raise DomainError("INVALID_INPUT", "Restaurant is outside delivery city", {"restaurant_id": restaurant.id})
        if cart.restaurant_id and cart.restaurant_id != restaurant.id: raise DomainError("INVALID_INPUT", "A cart can contain one restaurant only", {"restaurant_id": cart.restaurant_id})
        item = self.db.scalar(select(CartItem).where(CartItem.cart_id == cart.id, CartItem.dish_id == dish.id)); new_quantity = 0 if operation == "remove" else quantity if operation == "set" else (item.quantity if item else 0) + quantity
        if new_quantity > 20: raise DomainError("INVALID_INPUT", "Maximum quantity is 20")
        if new_quantity == 0:
            if item: self.db.delete(item)
        elif item: item.quantity = new_quantity
        else: self.db.add(CartItem(cart_id=cart.id, dish_id=dish.id, quantity=new_quantity)); cart.restaurant_id = restaurant.id
        self.db.flush()
        if not self.db.scalar(select(CartItem).where(CartItem.cart_id == cart.id)): cart.restaurant_id = None
        cart.version += 1; self.db.commit(); return self.snapshot(cart, profile)

class OrderService:
    def __init__(self, db, cart): self.db, self.cart = db, cart
    def preview(self, user_id, profile):
        cart = self.cart.for_user(user_id); snapshot = self.cart.snapshot(cart, profile)
        if not snapshot["items"]: raise DomainError("INVALID_INPUT", "Cart is empty")
        if snapshot["total"] > profile.budget: raise DomainError("BUDGET_EXCEEDED", "Cart exceeds profile budget", {"total": snapshot["total"], "budget": profile.budget})
        confirmation = Confirmation(id=secrets.token_urlsafe(32), user_id=user_id, cart_version=cart.version, profile_version=profile.version, total=snapshot["total"], snapshot=snapshot, expires_at=datetime.utcnow() + timedelta(minutes=5))
        self.db.add(confirmation); self.db.commit(); return {"confirmation_id": confirmation.id, "expires_at": confirmation.expires_at.isoformat()+"Z", "snapshot": snapshot, "high_value_confirmation_required": snapshot["total"] > 2000}
    def place(self, user_id, profile, confirmation_id, high_value_acknowledged):
        confirmation = self.db.get(Confirmation, confirmation_id)
        if not confirmation or confirmation.user_id != user_id or confirmation.used_at or confirmation.expires_at <= datetime.utcnow(): raise DomainError("INVALID_CONFIRMATION", "Confirmation is invalid, used, expired, or not yours")
        cart = self.cart.for_user(user_id)
        if confirmation.cart_version != cart.version or confirmation.profile_version != profile.version or confirmation.total != self.cart.snapshot(cart, profile)["total"]: raise DomainError("CART_CHANGED", "Cart or profile changed; create a new preview")
        if confirmation.total > 2000 and not high_value_acknowledged: raise DomainError("HIGH_VALUE_CONFIRMATION_REQUIRED", "Explicit acknowledgement is required for orders above 2000")
        consumed = self.db.execute(update(Confirmation).where(Confirmation.id == confirmation.id, Confirmation.user_id == user_id, Confirmation.used_at.is_(None), Confirmation.expires_at > datetime.utcnow()).values(used_at=datetime.utcnow()))
        if consumed.rowcount != 1: raise DomainError("INVALID_CONFIRMATION", "Confirmation has already been used or expired")
        order = Order(id=str(uuid4()), user_id=user_id, snapshot=confirmation.snapshot, total=confirmation.total); self.db.add(order); self.db.commit(); return self.order_data(order)
    def order_data(self, order):
        if order.cancelled_at: status = "CANCELLED"
        else:
            seconds = (datetime.utcnow() - order.created_at).total_seconds(); status = "PLACED" if seconds < 30 else "ACCEPTED" if seconds < 120 else "PREPARING" if seconds < 600 else "OUT_FOR_DELIVERY" if seconds < 1500 else "DELIVERED"
        return {"id": order.id, "status": status, "created_at": order.created_at.isoformat()+"Z", "total": order.total, "snapshot": order.snapshot}
    def track(self, user_id, order_id):
        order = self.db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user_id))
        if not order: raise DomainError("NOT_FOUND", "Order not found", status=404)
        return self.order_data(order)
    def cancel(self, user_id, order_id):
        order = self.db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user_id))
        if not order: raise DomainError("NOT_FOUND", "Order not found", status=404)
        if self.order_data(order)["status"] not in {"PLACED", "ACCEPTED"}: raise DomainError("INVALID_INPUT", "Only newly placed or accepted orders can be cancelled")
        order.cancelled_at = datetime.utcnow(); self.db.commit(); return self.order_data(order)
