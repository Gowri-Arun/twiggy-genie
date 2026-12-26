import json, os, zipfile
from pathlib import Path
from sqlalchemy import select
from .models import Restaurant, Dish

ARCHIVE = Path(os.getenv("DATASET_ARCHIVE", Path(__file__).parents[1] / "1797832421911-twiggy_genie_v1.zip"))
def seed_catalogue(db):
    if not ARCHIVE.exists(): raise RuntimeError("Dataset archive is required and was not found")
    with zipfile.ZipFile(ARCHIVE) as z:
        root = next(n.rsplit("/", 1)[0] for n in z.namelist() if n.endswith("restaurants.json"))
        restaurants = json.loads(z.read(f"{root}/restaurants.json")); dishes = json.loads(z.read(f"{root}/dishes.json"))
    if len(restaurants) != 120 or len(dishes) != 3000 or len({x['id'] for x in restaurants}) != 120 or len({x['id'] for x in dishes}) != 3000: raise RuntimeError("Dataset integrity check failed")
    existing_r = set(db.scalars(select(Restaurant.id)).all()); existing_d = set(db.scalars(select(Dish.id)).all())
    for item in restaurants:
        if item["id"] not in existing_r: db.add(Restaurant(**item))
    # Keep parent and child inserts in one transaction while making FK ordering explicit.
    db.flush()
    for item in dishes:
        if item["id"] not in existing_d: db.add(Dish(**item))
    db.commit()
