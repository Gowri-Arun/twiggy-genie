import math

ALLERGEN_ALIASES = {"milk": "dairy", "nuts": "tree_nut", "tree nuts": "tree_nut", "peanuts": "peanut", "eggs": "egg"}
DIETS = {"veg", "jain", "eggetarian", "nonveg"}

class DomainError(Exception):
    def __init__(self, code, message, details=None, status=400): self.code, self.message, self.details, self.status = code, message, details or {}, status

def canonical_allergens(values):
    return {ALLERGEN_ALIASES.get(str(v).strip().lower(), str(v).strip().lower()) for v in (values or []) if str(v).strip()}

def validate_dish(dish, profile):
    allowed = {"veg"} if profile.diet == "veg" else {"veg"} if profile.diet == "jain" else {"veg", "egg"} if profile.diet == "eggetarian" else {"veg", "egg", "nonveg"}
    if dish.veg_type not in allowed or (profile.diet == "jain" and not dish.jain_friendly):
        raise DomainError("DIET_VIOLATION", "Dish does not meet dietary restriction", {"dish_id": dish.id, "diet": profile.diet})
    overlap = canonical_allergens(dish.allergens) & canonical_allergens(profile.allergens)
    if overlap: raise DomainError("ALLERGEN_VIOLATION", "Dish has a declared allergen", {"dish_id": dish.id, "allergens": sorted(overlap)})

def eta_minutes(lat1, lng1, lat2, lng2, prep):
    r = 6371; p = math.pi / 180
    a = math.sin((lat2-lat1)*p/2)**2 + math.cos(lat1*p)*math.cos(lat2*p)*math.sin((lng2-lng1)*p/2)**2
    return prep + math.ceil((2*r*math.asin(math.sqrt(a)) / 25) * 60)
